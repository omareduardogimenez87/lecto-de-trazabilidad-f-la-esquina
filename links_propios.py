"""Nombres de los links propios de la app (Edu, 18/12/2026).

Nombres nuevos: ?consulta-clientes, ?consulta-precios, ?planilla-trazabilidad.
Los nombres viejos (?consulta, ?verificador, ?planilla) siguen andando, así los accesos guardados no se rompen.
"""
from __future__ import annotations

import streamlit as st

CLIENTES = ("consulta-clientes", "consulta")
PRECIOS = ("consulta-precios", "verificador")
PLANILLA = ("planilla-trazabilidad", "planilla")

LINK_CLIENTES = "?consulta-clientes"


def activo(nombres: tuple[str, ...]) -> bool:
    """True si el link abierto usa cualquiera de los nombres (nuevo o viejo)."""
    return any(n in st.query_params for n in nombres)


def sacar(nombres: tuple[str, ...]) -> None:
    for n in nombres:
        st.query_params.pop(n, None)
