"""😊 Experiencia de los clientes (pedido de Edu, 23/12/2026).

En ?consulta-clientes, abajo del escáner, el cliente toca una de 5 caritas (enojada, triste, neutral, feliz,
encantada). Después puede dejar una sugerencia y, si quiere, celular y DNI para que lo contacten (todo opcional, con aviso
de aceptación; lo escrito se borra al enviar, al cancelar o a los 3 minutos). Solo Omar lo ve.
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


PEDIR_DNI = True  # Edu (23/12/2026): el DNI es opcional; poner False para dejar de pedirlo (alcanza con el celular)
SEGUNDOS_FORMULARIO = 180  # si el cliente se va sin terminar, lo escrito se borra solo
_CAMPOS = ("_exp_comentario", "_exp_celular", "_exp_dni", "_exp_acepta")


def _borrar_campos() -> None:
    for k in _CAMPOS + ("_exp_abierto",):
        st.session_state.pop(k, None)


def _tocar(puntaje: int) -> None:
    """Se anota al toque (un solo toque alcanza). Lo demás es opcional."""
    registro.anotar_experiencia(puntaje)
    olvidar()
    st.session_state["_exp_puntaje"] = puntaje
    st.session_state["_exp_listo"] = True


def _abrir() -> None:
    import time

    st.session_state["_exp_abierto"] = time.time()


def _cancelar() -> None:
    _borrar_campos()


def _validar(comentario: str, celular: str, dni: str, acepta: bool) -> str:
    cel, doc = "".join(c for c in celular if c.isdigit()), "".join(c for c in dni if c.isdigit())
    if not (comentario.strip() or cel or doc):
        return "Escribí algo o tocá Cancelar."
    if cel and not 8 <= len(cel) <= 13:
        return "Revisá el celular: parece que le faltan o le sobran números."
    if doc and not 6 <= len(doc) <= 9:
        return "Revisá el DNI: tiene que tener entre 6 y 9 números."
    if (cel or doc) and not acepta:
        return "Para dejar tus datos tildá que aceptás que te contactemos."
    return ""


def _enviar() -> None:
    ss = st.session_state
    comentario, celular, dni = ss.get("_exp_comentario", ""), ss.get("_exp_celular", ""), ss.get("_exp_dni", "") if PEDIR_DNI else ""
    error = _validar(comentario, celular, dni, bool(ss.get("_exp_acepta")))
    if error:
        ss["_exp_error"] = error
        return
    registro.anotar_experiencia(ss.get("_exp_puntaje", 3), comentario, celular, dni,
                                bool(ss.get("_exp_acepta")) and bool("".join(c for c in celular + dni if c.isdigit())),
                                tipo="detalle")
    olvidar()
    _borrar_campos()
    ss["_exp_enviado"] = True


def pedir() -> None:
    """Las 5 caritas para el cliente; después, opcional, una sugerencia y datos de contacto."""
    import time

    st.markdown(ESTILO, unsafe_allow_html=True)
    ss = st.session_state
    if ss.get("_exp_abierto") and time.time() - ss["_exp_abierto"] > SEGUNDOS_FORMULARIO:
        _borrar_campos()  # se fue sin terminar: nada de lo escrito queda
    with st.container(key="experiencia"):
        if not ss.get("_exp_listo"):
            st.markdown('<div class="exp-t">¿Cómo fue tu experiencia hoy?</div>', unsafe_allow_html=True)
            cols = st.columns(5)
            for n, col in zip(CARITAS, cols):
                col.button(CARITAS[n], key=f"exp_{n}", on_click=_tocar, args=(n,), help=NOMBRES[n],
                           use_container_width=True)
            return
        if ss.get("_exp_enviado"):
            st.markdown('<div class="exp-t">¡Gracias! Lo leemos con atención 💚</div>', unsafe_allow_html=True)
            return
        st.markdown(f'<div class="exp-t">{CARITAS[ss.get("_exp_puntaje", 3)]} ¡Gracias por tu opinión!</div>',
                    unsafe_allow_html=True)
        if not ss.get("_exp_abierto"):
            st.button("💬 Dejar una sugerencia (opcional)", key="exp_abrir", on_click=_abrir, use_container_width=True)
            return
        st.text_area("¿En qué podemos mejorar?", key="_exp_comentario", max_chars=500, height=90,
                     placeholder="Tu sugerencia o lo que quieras contarnos")
        st.caption("Si querés que te contactemos, dejá tu celular. Es opcional.")
        st.text_input("Celular", key="_exp_celular", max_chars=15, placeholder="Ej: 385 1234567")
        if PEDIR_DNI:
            st.text_input("DNI (opcional)", key="_exp_dni", max_chars=10, placeholder="Solo números")
        st.checkbox("Acepto que la farmacia me contacte por este mensaje. Mis datos solo los ve el equipo.",
                    key="_exp_acepta")
        if ss.get("_exp_error"):
            st.error(ss.pop("_exp_error"))
        c1, c2 = st.columns(2)
        c1.button("Enviar", type="primary", key="exp_enviar", on_click=_enviar, use_container_width=True)
        c2.button("Cancelar", key="exp_cancelar", on_click=_cancelar, use_container_width=True)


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
    """Cantidad, promedio y cuántas hubo de cada carita en el período. Los "detalle" (sugerencia y contacto) no
    suman como opinión; se listan aparte con su celular y DNI."""
    if df.empty:
        return {"cantidad": 0, "promedio": None, "por_puntaje": {n: 0 for n in CARITAS}, "comentarios": []}
    fechas = pd.to_datetime(df["fecha"], format=registro.FORMATO_FECHA, errors="coerce")
    if periodo in DIAS:
        desde = (hoy - pd.Timedelta(days=DIAS[periodo])).replace(hour=0, minute=0, second=0, microsecond=0)
        df = df[fechas >= desde]
        fechas = fechas[fechas >= desde]
    df = df.reindex(columns=registro.COLUMNAS_EXPERIENCIA, fill_value="")
    es_detalle = df["tipo"] == "detalle"
    puntos = pd.to_numeric(df.loc[~es_detalle, "puntaje"], errors="coerce").dropna().astype(int)
    por = {n: int((puntos == n).sum()) for n in CARITAS}
    com = []
    for (_, f), (_, r) in zip(fechas.items(), df.iterrows()):
        if pd.isna(f) or not (str(r["comentario"]).strip() or str(r["celular"]).strip() or str(r["dni"]).strip()):
            continue
        com.append({"cuando": f.strftime("%d/%m %H:%M"), "puntaje": int(r["puntaje"] or 3), "texto": str(r["comentario"]).strip(),
                    "celular": str(r["celular"]).strip(), "dni": str(r["dni"]).strip(), "contactar": r["contactar"] == "SI"})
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
            for c in r["comentarios"][:30]:
                datos = " · ".join(x for x in (("📱 " + c["celular"]) if c["celular"] else "",
                                               ("🪪 DNI " + c["dni"]) if c["dni"] else "") if x)
                aviso = " · ✅ pidió que lo contacten" if c["contactar"] else ""
                st.markdown(f"- {CARITAS[c['puntaje']]} {html.escape(c['texto'])}  \n  <small>{c['cuando']}"
                            f"{' · ' + datos if datos else ''}{aviso}</small>", unsafe_allow_html=True)
