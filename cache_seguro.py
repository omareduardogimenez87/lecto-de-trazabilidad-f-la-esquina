"""Caché para listas de objetos propios (Oferta, Base, Item...) sin pickle.

Con st.cache_data, después de un merge podían quedar dos versiones de la misma clase y la app se caía con
UnserializableReturnValueError / PicklingError (bandeja de Germán y Gestión de Precios, 4/12/2026).
"""

import copy
import functools
import sys

import streamlit as st


def _version_de_las_clases() -> str:
    """Cambia cada vez que se vuelve a cargar alguna clase de lector (Oferta, Base, Item...)."""
    ids = []
    for nombre, mod in sorted(sys.modules.items()):
        if mod is not None and (nombre.startswith("lector.") or nombre in ("seccion_precios", "informe_precios")):
            ids += [f"{nombre}.{k}:{id(v)}" for k, v in vars(mod).items() if isinstance(v, type)]
    return str(hash(tuple(ids)))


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
            return copy.deepcopy(_guardado(f"{func.__module__}.{func.__qualname__}", _version_de_las_clases(), args,
                                           tuple(sorted(kwargs.items()))))

        envoltura.clear = _guardado.clear
        return envoltura

    return decorar
