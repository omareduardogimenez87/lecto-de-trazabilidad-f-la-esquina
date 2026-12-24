"""Notas rápidas del reloj (Edu, 24/12/2026).

Cada nota es "🔒 Solo para mí" (personal, la ve solo quien la escribió) o "👥 Para el equipo" (la ve todo el equipo, con el
nombre de quien la escribió). Nace marcada "Solo para mí" para no compartir algo sin querer. Solo la puede borrar quien la
escribió. No hay notas en Auto Consultas Clientes (ahí no hay sesión). El autor sale siempre de la sesión en el servidor,
nunca de lo que mande el navegador.

El reloj es una pieza del navegador: para guardar o borrar le habla a una caja escondida de la app (key "nota_envio") con
un texto JSON; al cambiar, se anota en la planilla y se vuelve a dibujar el reloj con las notas al día.
"""
from __future__ import annotations

import json

import pandas as pd
import streamlit as st

from lector import registro

MAX_TEXTO = 300
MAX_NOTAS = 40  # las más nuevas que se muestran

ESTILO_CAJA = ("<style>.st-key-nota_envio { position: absolute !important; width: 1px; height: 1px; overflow: hidden; "
               "opacity: 0; pointer-events: none; }</style>")


@st.cache_data(ttl=20, show_spinner=False)
def _leer() -> pd.DataFrame:
    try:
        return registro.leer_notas_reloj()
    except Exception:
        return pd.DataFrame(columns=registro.COLUMNAS_NOTAS_RELOJ)


def olvidar() -> None:
    _leer.clear()


def vigentes(df: pd.DataFrame, autor: str) -> list[dict]:
    """Las notas que puede ver `autor`: las suyas y las del equipo, sin las borradas, la más nueva primero."""
    if df is None or df.empty:
        return []
    borradas = set(df.loc[df["accion"] == "borrar", "id"])
    vistas = []
    for f in df[df["accion"] == "nueva"].itertuples():
        if f.id in borradas or not f.texto.strip():
            continue
        if f.alcance == "equipo" or f.autor == autor:
            vistas.append({"id": f.id, "fecha": f.fecha[:16], "autor": f.autor, "alcance": f.alcance, "texto": f.texto,
                           "mia": f.autor == autor})
    return vistas[::-1][:MAX_NOTAS]


def para_reloj(autor: str) -> str:
    """JSON listo para meter en la página del reloj (se protege el cierre de la etiqueta script)."""
    return json.dumps(vigentes(_leer(), autor), ensure_ascii=False).replace("</", "<\\/")


def _recibir(autor: str) -> None:
    ss = st.session_state
    crudo = str(ss.get("nota_envio", "") or "")
    ss["nota_envio"] = ""
    if not crudo or not autor:
        return
    try:
        orden = json.loads(crudo.rsplit("#", 1)[0])
    except ValueError:
        return
    if not isinstance(orden, dict):
        return
    if orden.get("op") == "add":
        texto = str(orden.get("texto", "")).strip()[:MAX_TEXTO]
        if texto:
            registro.anotar_nota_reloj(autor, "equipo" if orden.get("alcance") == "equipo" else "personal", texto)
    elif orden.get("op") == "del":
        mias = {n["id"] for n in vigentes(_leer(), autor) if n["mia"]}
        if str(orden.get("id")) in mias:  # solo borra quien la escribió
            registro.borrar_nota_reloj(str(orden["id"]), autor)
    olvidar()


def caja_oculta(autor: str) -> None:
    """La caja escondida por la que el reloj manda lo que se escribe."""
    st.markdown(ESTILO_CAJA, unsafe_allow_html=True)
    st.text_input("nota_envio", key="nota_envio", label_visibility="collapsed", max_chars=800,
                  on_change=_recibir, args=(autor,))
