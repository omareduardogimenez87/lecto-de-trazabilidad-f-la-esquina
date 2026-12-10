"""❓ Los textos de ayuda de toda la app van escondidos detrás de un ❓ chico (regla de Omar, 4/12; 5/12/2026: en toda la app)."""

from __future__ import annotations

import streamlit as st


def ayuda_oculta(texto: str, lugar=None) -> None:
    """Un ❓ discreto que al tocarlo muestra el texto."""
    with (lugar or st).popover("❓", type="tertiary"):
        st.markdown(texto)


def titulo_con_ayuda(titulo: str, texto: str, clave: str) -> None:
    """Un título con su ❓ al lado, en el mismo renglón también en el celular (Edu, 7/12/2026)."""
    st.markdown(f"<style>.st-key-titulo_ayuda_{clave} [data-testid='stHorizontalBlock'] {{ flex-wrap: nowrap !important;"
                f" align-items: center; gap: .3rem; }} .st-key-titulo_ayuda_{clave} [data-testid='stColumn'] {{"
                f" width: auto !important; flex: 0 1 auto !important; min-width: 0 !important; }}</style>",
                unsafe_allow_html=True)
    with st.container(key=f"titulo_ayuda_{clave}"):
        c_titulo, c_ayuda = st.columns([6, 1], vertical_alignment="center")
        c_titulo.markdown(titulo)
        ayuda_oculta(texto, c_ayuda)
