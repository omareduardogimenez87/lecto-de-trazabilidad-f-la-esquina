"""❓ Los textos de ayuda de toda la app van escondidos detrás de un ❓ chico (regla de Omar, 4/12; 5/12/2026: en toda la app)."""

from __future__ import annotations

import streamlit as st


def ayuda_oculta(texto: str, lugar=None) -> None:
    """Un ❓ discreto que al tocarlo muestra el texto."""
    with (lugar or st).popover("❓", type="tertiary"):
        st.markdown(texto)
