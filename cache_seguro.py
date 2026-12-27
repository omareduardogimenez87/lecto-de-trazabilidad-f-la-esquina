"""Caché para listas de objetos propios (Oferta, Base, Item...) sin pickle.

Con st.cache_data, después de un merge podían quedar dos versiones de la misma clase y la app se caía con
UnserializableReturnValueError / PicklingError (bandeja de Germán y Gestión de Precios, 4/12/2026).
"""

import copy
import functools
import sys

import streamlit as st


_version = None


def renovar_version() -> None:
    """Se llama una vez por pantalla, después de recargar los módulos (app.py): así no se recorren todos los módulos
    en cada llamada a una caché (eran unas 300 por búsqueda, 27/12/2026)."""
    global _version
    _version = None
    _version = _version_de_las_clases()


def _version_de_las_clases() -> str:
    """Cambia cada vez que se vuelve a cargar alguna clase de lector (Oferta, Base, Item...)."""
    if _version is not None:
        return _version
    ids = []
    for nombre, mod in sorted(sys.modules.items()):
        if mod is not None and (nombre.startswith("lector.") or nombre in ("seccion_precios", "informe_precios")):
            ids += [f"{nombre}.{k}:{id(v)}" for k, v in vars(mod).items() if isinstance(v, type)]
    return str(hash(tuple(ids)))


_MUTABLES = ("list", "dict", "set")
_simples: dict[type, bool] = {}


def _es_simple(clase) -> bool:
    """True si la clase solo tiene datos que no se cambian por dentro (texto, números, fechas)."""
    if clase not in _simples:
        campos = getattr(clase, "__dataclass_fields__", None)
        _simples[clase] = bool(campos) and not any(any(m in str(f.type).lower() for m in _MUTABLES)
                                                   for f in campos.values())
    return _simples[clase]


def _copia(valor):
    """Copia lo que se entrega de la caché. Las listas de objetos con datos simples (texto, números, fechas: Oferta,
    Item...) se copian de a uno y superficialmente: es ~10 veces más rápido que deepcopy y, como esos datos no se
    pueden cambiar por dentro, es igual de seguro (15/12/2026: la búsqueda hacía unas 45 copias completas)."""
    if isinstance(valor, list):
        salida = []
        for o in valor:
            if _es_simple(type(o)):
                salida.append(copy.copy(o))
            else:
                salida.append(copy.deepcopy(o))
        return salida
    return copy.deepcopy(valor)


def cache_objetos(ttl=None):
    """Como st.cache_data, pero para listas de objetos propios (Oferta, Base, Item...): no los guarda con pickle.

    Con cache_data, después de un merge podían quedar dos versiones de la misma clase y la app se caía con
    UnserializableReturnValueError / PicklingError (Gestión de Precios y bandeja de Germán, 4/12/2026).
    Acá se guardan en memoria (cache_resource), se entrega una copia, y se vuelven a leer si cambia el
    archivo (los números de "modificado" sí cuentan) o si se recargó el código de alguna clase.
    """
    def decorar(func):
        def _guardado(nombre: str, version: str, args: tuple, kwargs: tuple):
            return func(*args, **dict(kwargs))

        # Cada función con su propio nombre: así Streamlit le da una caché aparte (con su ttl).
        _guardado.__module__ = func.__module__
        _guardado.__qualname__ = _guardado.__name__ = f"cache_objetos_{func.__qualname__}"
        _guardado = st.cache_resource(ttl=ttl, show_spinner=False)(_guardado)

        @functools.wraps(func)
        def envoltura(*args, **kwargs):
            return _copia(_guardado(f"{func.__module__}.{func.__qualname__}", _version_de_las_clases(), args,
                                           tuple(sorted(kwargs.items()))))

        def sin_copia(*args, **kwargs):
            """El objeto guardado, sin copiar: solo para leer, nunca para cambiarlo."""
            return _guardado(f"{func.__module__}.{func.__qualname__}", _version_de_las_clases(), args,
                             tuple(sorted(kwargs.items())))

        envoltura.sin_copia = sin_copia
        envoltura.clear = _guardado.clear
        return envoltura

    return decorar
