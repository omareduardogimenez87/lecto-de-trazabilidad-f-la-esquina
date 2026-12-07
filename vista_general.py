"""📋 Lo que comparten todas las "Vista general" de la app (pedido de Omar, 7/12/2026).

`buscador(tabla, columnas, clave)`: una caja "🔎 Buscar en esta lista" arriba de la lista que filtra los renglones
mientras se escribe. Busca en las columnas que se le pasan, sin importar mayúsculas ni acentos, y si se escriben
varias palabras tienen que estar todas (en cualquier orden). Se usa en la bandeja de Germán, en A Registrar y en
cualquier vista general nueva.
"""

from __future__ import annotations

import unicodedata

import pandas as pd
import streamlit as st


def _normal(texto) -> str:
    sin_acentos = unicodedata.normalize("NFKD", str(texto or "")).encode("ascii", "ignore").decode()
    return sin_acentos.lower()


def filtrar(tabla: pd.DataFrame, columnas: list[str], texto: str) -> pd.DataFrame:
    """Los renglones de `tabla` donde están todas las palabras de `texto` (en alguna de `columnas`)."""
    palabras = _normal(texto).split()
    if not palabras or tabla.empty:
        return tabla
    presentes = [c for c in columnas if c in tabla.columns]
    juntos = tabla[presentes].astype(str).agg(" ".join, axis=1).map(_normal)
    return tabla[juntos.map(lambda t: all(p in t for p in palabras))]


def buscador(tabla: pd.DataFrame, columnas: list[str], clave: str, ejemplo: str = "") -> pd.DataFrame:
    """Dibuja la caja de búsqueda y devuelve la tabla filtrada. Si no se encuentra nada, lo avisa."""
    texto = st.text_input("🔎 Buscar en esta lista", key=f"buscar_vg_{clave}",
                          placeholder="🔎 Buscar en esta lista" + (f" (ej.: {ejemplo})" if ejemplo else ""),
                          label_visibility="collapsed")
    encontrados = filtrar(tabla, columnas, texto)
    if texto.strip():
        if encontrados.empty:
            st.warning(f"🔎 No hay nada con «{texto.strip()}» en esta lista.")
        else:
            st.caption(f"🔎 {len(encontrados)} de {len(tabla)} con «{texto.strip()}»")
    return encontrados
