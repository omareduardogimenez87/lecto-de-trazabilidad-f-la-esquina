"""Notas rápidas del reloj (Edu, 24/12/2026).

Cada nota es "🔒 Solo para mí" (personal, la ve solo quien la escribió) o "👥 Para el equipo" (la ve todo el equipo, con el
nombre de quien la escribió). Nace marcada "Solo para mí" para no compartir algo sin querer. Solo la puede borrar quien la
escribió. No hay notas en Auto Consultas Clientes (ahí no hay sesión). El autor sale siempre de la sesión en el servidor,
nunca de lo que mande el navegador.

El reloj es una pieza del navegador: para guardar o borrar le habla a una caja escondida de la app (key "nota_envio") con
un texto JSON; al cambiar, se anota en la planilla y se vuelve a dibujar el reloj con las notas al día.
"""
from __future__ import annotations

import datetime as dt
import json
import re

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


@st.cache_data(ttl=20, show_spinner=False)
def _leer_agenda() -> pd.DataFrame:
    try:
        return registro.leer_agenda_reloj()
    except Exception:
        return pd.DataFrame(columns=registro.COLUMNAS_AGENDA_RELOJ)


def olvidar() -> None:
    _leer.clear()
    _leer_agenda.clear()


# ---- Agenda del calendario (Edu, 26/12/2026): anotaciones por día, con hora y recordatorio opcionales ----
MAX_AGENDA = 300
DIAS_ATRAS = 45  # no se mandan al reloj las anotaciones más viejas que esto


def agenda_vigentes(df: pd.DataFrame, autor: str, hoy: dt.date | None = None) -> list[dict]:
    """Las anotaciones que puede ver `autor` (las suyas y las del equipo), sin las borradas ni las muy viejas."""
    if df is None or df.empty:
        return []
    hoy = hoy or dt.date.today()
    corte = (hoy - dt.timedelta(days=DIAS_ATRAS)).isoformat()
    borradas = set(df.loc[df["accion"] == "borrar", "id"])
    salida = []
    for f in df[df["accion"] == "nueva"].itertuples():
        if f.id in borradas or not f.texto.strip() or f.dia < corte:
            continue
        if f.alcance == "equipo" or f.autor == autor:
            salida.append({"id": f.id, "dia": f.dia, "hora": f.hora, "aviso": f.aviso == "1" and bool(f.hora),
                           "alcance": f.alcance, "autor": f.autor, "texto": f.texto, "mia": f.autor == autor})
    return salida[-MAX_AGENDA:]


def agenda_para_reloj(autor: str) -> str:
    return json.dumps(agenda_vigentes(_leer_agenda(), autor), ensure_ascii=False).replace("</", "<\\/")


def _dia_valido(dia) -> str | None:
    if not isinstance(dia, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", dia):
        return None
    try:
        dt.date.fromisoformat(dia)
    except ValueError:
        return None
    return dia


def _hora_valida(hora) -> str:
    return hora if isinstance(hora, str) and re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", hora) else ""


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
    elif orden.get("op") in ("agenda_add", "agenda_edit"):
        dia, texto = _dia_valido(orden.get("dia")), str(orden.get("texto", "")).strip()[:100]
        if dia and texto:
            if orden["op"] == "agenda_edit":  # solo edita quien la escribió
                mias = {a["id"] for a in agenda_vigentes(_leer_agenda(), autor) if a["mia"]}
                if str(orden.get("id")) not in mias:
                    return
                registro.borrar_agenda_reloj(str(orden["id"]), autor)
            hora = _hora_valida(orden.get("hora"))
            registro.anotar_agenda_reloj(autor, "equipo" if orden.get("alcance") == "equipo" else "personal", dia, hora,
                                         bool(orden.get("aviso")) and bool(hora), texto)
    elif orden.get("op") == "agenda_del":
        mias = {a["id"] for a in agenda_vigentes(_leer_agenda(), autor) if a["mia"]}
        if str(orden.get("id")) in mias:
            registro.borrar_agenda_reloj(str(orden["id"]), autor)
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
