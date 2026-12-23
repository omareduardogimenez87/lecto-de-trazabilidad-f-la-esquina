"""😊 Experiencia de los clientes (pedido de Edu, 23/12/2026).

En ?consulta-clientes, abajo del escáner, el cliente toca una de 5 caritas (enojada, triste, neutral, feliz,
encantada). Si toca una de las dos primeras puede contar qué pasó (opcional). No se pide nombre ni teléfono.
Omar ve el promedio y los comentarios en ✅ Validar (experiencia.mostrar).
"""
from __future__ import annotations

import html
from datetime import datetime

import pandas as pd
import streamlit as st

from lector import registro

CARITAS = {1: "😡", 2: "🙁", 3: "😐", 4: "🙂", 5: "😍"}
NOMBRES = {1: "Muy mal", 2: "Mal", 3: "Regular", 4: "Bien", 5: "Muy bien"}
PERIODOS = {"hoy": "📅 Hoy", "semana": "🗓️ 7 días", "mes": "🗓️ 30 días", "todo": "📚 Todo"}
DIAS = {"hoy": 0, "semana": 6, "mes": 29}

ESTILO = """<style>
.st-key-experiencia { margin: .6rem auto 0; max-width: 28rem; text-align: center; }
.st-key-experiencia .exp-t { font-family: Georgia, serif; font-weight: 700; color: #2f6b4f; font-size: 1.05rem; }
.st-key-experiencia button { font-size: 1.9rem !important; padding: .1rem .2rem !important; min-height: 3rem; }
.st-key-experiencia [data-testid='stHorizontalBlock'] { flex-wrap: nowrap !important; gap: .3rem; }
.st-key-experiencia [data-testid='stColumn'] { min-width: 0 !important; }
</style>"""


def _tocar(puntaje: int) -> None:
    st.session_state["_exp_puntaje"] = puntaje
    if puntaje >= 3:  # conforme: se anota al instante, sin preguntar nada más
        registro.anotar_experiencia(puntaje)
        olvidar()
        st.session_state["_exp_listo"] = True


def _enviar() -> None:
    registro.anotar_experiencia(st.session_state.get("_exp_puntaje", 1), st.session_state.get("_exp_comentario", ""))
    olvidar()
    st.session_state["_exp_listo"] = True


def _otra_vez() -> None:
    for k in ("_exp_puntaje", "_exp_listo", "_exp_comentario"):
        st.session_state.pop(k, None)


def pedir() -> None:
    """Las 5 caritas para el cliente."""
    st.markdown(ESTILO, unsafe_allow_html=True)
    with st.container(key="experiencia"):
        if st.session_state.get("_exp_listo"):
            st.markdown('<div class="exp-t">¡Gracias por tu opinión! 💚</div>', unsafe_allow_html=True)
            return
        puntaje = st.session_state.get("_exp_puntaje")
        if puntaje and puntaje < 3:
            st.markdown(f'<div class="exp-t">{CARITAS[puntaje]} Lamentamos eso. ¿Qué pasó? (opcional)</div>',
                        unsafe_allow_html=True)
            st.text_input("Comentario", key="_exp_comentario", max_chars=300, label_visibility="collapsed",
                          placeholder="Contanos con tus palabras (sin datos personales)")
            c1, c2 = st.columns(2)
            c1.button("Enviar", type="primary", key="exp_enviar", on_click=_enviar, use_container_width=True)
            c2.button("Cambiar", key="exp_cambiar", on_click=_otra_vez, use_container_width=True)
            return
        st.markdown('<div class="exp-t">¿Cómo fue tu experiencia hoy?</div>', unsafe_allow_html=True)
        cols = st.columns(5)
        for n, col in zip(CARITAS, cols):
            col.button(CARITAS[n], key=f"exp_{n}", on_click=_tocar, args=(n,), help=NOMBRES[n],
                       use_container_width=True)


# ------------------------------------------------------------------------------- para Omar
@st.cache_data(ttl=60, show_spinner=False)
def _leer() -> pd.DataFrame:
    try:
        return registro.leer_experiencia()
    except Exception:
        return pd.DataFrame(columns=registro.COLUMNAS_EXPERIENCIA)


def olvidar() -> None:
    _leer.clear()


def resumen(df: pd.DataFrame, periodo: str, hoy: datetime) -> dict:
    """Cantidad, promedio y cuántas hubo de cada carita en el período."""
    if df.empty:
        return {"cantidad": 0, "promedio": None, "por_puntaje": {n: 0 for n in CARITAS}, "comentarios": []}
    fechas = pd.to_datetime(df["fecha"], format=registro.FORMATO_FECHA, errors="coerce")
    if periodo in DIAS:
        desde = (hoy - pd.Timedelta(days=DIAS[periodo])).replace(hour=0, minute=0, second=0, microsecond=0)
        df = df[fechas >= desde]
        fechas = fechas[fechas >= desde]
    puntos = pd.to_numeric(df["puntaje"], errors="coerce").dropna().astype(int)
    por = {n: int((puntos == n).sum()) for n in CARITAS}
    com = [(f.strftime("%d/%m %H:%M"), int(p), c) for f, p, c in zip(fechas, df["puntaje"], df["comentario"])
           if str(c).strip() and pd.notna(f)]
    return {"cantidad": len(puntos), "promedio": (round(float(puntos.mean()), 1) if len(puntos) else None),
            "por_puntaje": por, "comentarios": list(reversed(com))}


def mostrar(donde: str) -> None:
    """Desplegable 😊 Experiencia de clientes, para Omar."""
    with st.expander("😊 Experiencia de clientes", key=f"experiencia_{donde}"):
        k = f"exp_periodo_{donde}"
        if not st.session_state.get(k):
            st.session_state[k] = "hoy"
        st.segmented_control("Período", list(PERIODOS), key=k, format_func=PERIODOS.get,
                             label_visibility="collapsed", width="stretch")
        r = resumen(_leer(), st.session_state.get(k) or "hoy", registro.ahora())
        if not r["cantidad"]:
            st.caption("Todavía no hay opiniones en este período.")
            return
        st.markdown(f"**{r['cantidad']} opiniones · promedio {str(r['promedio']).replace('.', ',')} de 5**")
        st.markdown("  ".join(f"{CARITAS[n]} **{r['por_puntaje'][n]}**" for n in CARITAS))
        if r["comentarios"]:
            st.markdown("**💬 Comentarios**")
            for cuando, p, c in r["comentarios"][:30]:
                st.markdown(f"- {CARITAS[p]} {html.escape(c)}  \n  <small>{cuando}</small>", unsafe_allow_html=True)
