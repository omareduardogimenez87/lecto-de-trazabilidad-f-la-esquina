"""Papá Noel en el celular (Edu, 23/12/2026): videollamada de Navidad con Papá Noel.

Para sacarlo después de las fiestas: poner PAPA_NOEL = False (o borrar esta carpeta y static/papa_noel/).
Los videos y sonidos (13 MB) son archivos aparte en static/papa_noel/: se bajan recién cuando alguien abre la
videollamada, nunca con la app. La página es liviana y se muestra en un marco a pantalla completa.
"""
from __future__ import annotations

from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

PAPA_NOEL = True  # False = sin botón en el ☰ ni link ?papa-noel
NOMBRES = ("papa-noel",)
CARPETA_URL = "app/static/papa_noel"
_HTML = Path(__file__).with_name("papa_noel.html")


def activo() -> bool:
    return PAPA_NOEL and any(n in st.query_params for n in NOMBRES)


def pagina() -> None:
    """Muestra solo la videollamada (sin menú ni nada de la app) y corta ahí: es lo más liviano posible."""
    st.markdown(
        "<style>[data-testid='stHeader'],[data-testid='stSidebar'],[data-testid='stSidebarCollapsedControl'],footer,"
        "[data-testid='stToolbar'],[data-testid='stDecoration']{display:none!important}"
        "[data-testid='stApp'],[data-testid='stMain'],.block-container{background:#35193f!important;padding:0!important;"
        "margin:0!important;max-width:100%!important}"
        "iframe[title='st.iframe'],[data-testid='stCustomComponentV1'] iframe,[data-testid='stIFrame'] iframe,"
        "iframe{position:fixed!important;inset:0!important;width:100vw!important;height:100dvh!important;border:0!important;"
        "z-index:999999!important}</style>", unsafe_allow_html=True)
    # Sin barra "/" delante: la dirección se arma con la de la app (funciona también en /~/+/).
    html = _HTML.read_text(encoding="utf-8")
    components.html(html.replace("__PN__", "/" + CARPETA_URL), height=700)
    st.stop()
