"""Guarda en memoria lo que se arma de una tabla (Excel, PDF, HTML para imprimir) mientras la tabla no cambie.

Antes (17/12/2026) la app volvía a armar el Excel, el PDF y la página de imprimir de TODOS los registros en cada
toque de Trazabilidad (unos 6 s con 3.000 registros), aunque no hubiera cambiado nada. Ahora se arma una vez por
contenido: si la tabla o el título cambian, se arma de nuevo. No usa pickle ni toca st.session_state.
"""

import functools
import hashlib
import threading
from collections import OrderedDict

import pandas as pd


def _huella(df: pd.DataFrame) -> str:
    h = hashlib.sha1(repr(list(df.columns)).encode())
    h.update(pd.util.hash_pandas_object(df.astype(str), index=False).values.tobytes())
    return h.hexdigest()


def por_tabla(maximo: int = 6):
    """Decorador para funciones f(df, titulo, ...) que devuelven bytes o texto. Guarda las últimas `maximo`."""
    def decorar(func):
        guardado: OrderedDict = OrderedDict()
        candado = threading.Lock()

        @functools.wraps(func)
        def envoltura(df, titulo="", *args, **kwargs):
            try:
                clave = (_huella(df), str(titulo), args, tuple(sorted(kwargs.items())))
                hash(clave)
            except Exception:  # una tabla rara: se arma sin guardar
                return func(df, titulo, *args, **kwargs)
            with candado:
                if clave in guardado:
                    guardado.move_to_end(clave)
                    return guardado[clave]
            valor = func(df, titulo, *args, **kwargs)
            with candado:
                guardado[clave] = valor
                while len(guardado) > maximo:
                    guardado.popitem(last=False)
            return valor

        envoltura.limpiar = guardado.clear
        return envoltura

    return decorar
