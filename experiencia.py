"""😊 Experiencia de los clientes (pedido de Edu, 23/12/2026).

En ?consulta-clientes, abajo del escáner, el cliente toca una de 5 caritas (enojada, triste, neutral, feliz,
encantada). Después puede dejar una sugerencia y, si quiere, nombre y celular para que lo contacten (todo opcional, con aviso
de aceptación; lo escrito se borra al enviar, al cancelar o con 1 minuto sin tocar nada). Solo Omar lo ve.
Omar ve el promedio y los comentarios en ✅ Validar (experiencia.mostrar).
"""
from __future__ import annotations

import html
from datetime import datetime

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from lector import registro

CARITAS = {1: "😡", 2: "🙁", 3: "😐", 4: "🙂", 5: "😍"}
NOMBRES = {1: "Muy mal", 2: "Mal", 3: "Regular", 4: "Bien", 5: "Muy bien"}
PERIODOS = {"hoy": "📅 Hoy", "semana": "🗓️ 7 días", "mes": "🗓️ 30 días", "todo": "📚 Todo"}
DIAS = {"hoy": 0, "semana": 6, "mes": 29}

ESTILO = """<style>
.st-key-experiencia { margin: .6rem auto 0; max-width: 28rem; text-align: center; }
.st-key-experiencia .exp-t { font-family: Georgia, serif; font-weight: 700; color: #2f6b4f; font-size: 1.25rem;
  line-height: 1.6; padding: .3rem 0 .9rem; margin-bottom: .3rem; overflow: visible; }
.st-key-experiencia [data-testid='stHorizontalBlock'] { flex-wrap: nowrap !important; gap: .3rem; }
.st-key-experiencia [data-testid='stColumn'] { min-width: 0 !important; }
.st-key-experiencia { max-width: 44rem; }
.st-key-experiencia button { padding: .1rem .2rem !important; min-height: clamp(5rem, 14vw, 7rem); }
.st-key-experiencia button p, .st-key-experiencia button span { font-size: clamp(2.6rem, 9vw, 4.6rem) !important; line-height: 1.1 !important; }
.st-key-experiencia [data-testid='stVerticalBlock'] { gap: .8rem; }
/* Encuesta a pantalla completa (Edu, 24/12/2026): ocupa el lugar del escáner, todo más grande */
.st-key-encuesta { margin: 1rem auto 0; max-width: 32rem; text-align: center; }
.st-key-encuesta .exp-t { font-family: Georgia, serif; font-weight: 700; color: #2f6b4f; font-size: 1.7rem; line-height: 1.4; padding: .6rem 0 1rem; }
.st-key-encuesta .exp-c { font-family: Georgia, serif; color: #37474f; font-size: 1.1rem; padding-bottom: .6rem; }
.st-key-encuesta button { min-height: 4.2rem; font-size: 1.25rem !important; font-family: Georgia, serif; }
.st-key-encuesta textarea { font-size: 1.2rem !important; }
.st-key-encuesta input { font-size: 1.2rem !important; min-height: 3.2rem; }
.st-key-exp_vencio { position: absolute !important; width: 1px; height: 1px; overflow: hidden; opacity: 0; pointer-events: none; }
.st-key-encuesta label p { font-size: 1.1rem !important; }
</style>"""

SEGUNDOS_INACTIVO = 60  # Edu, 24/12/2026: un minuto sin tocar ni escribir nada y vuelve solo el escáner
SEGUNDOS_RESPALDO = 300  # por si el aviso del navegador no llega: el servidor también la cierra
_CAMPOS = ("_exp_comentario", "_exp_celular", "_exp_nombre", "_exp_acepta")


def _borrar_campos() -> None:
    for k in _CAMPOS + ("_exp_abierto", "_exp_error"):
        st.session_state.pop(k, None)


def activa() -> bool:
    """True mientras la encuesta está a pantalla completa (después de tocar una carita)."""
    return bool(st.session_state.get("_exp_listo"))


def _terminar(aviso: bool = True) -> None:
    """Vuelve la pantalla normal con el escáner listo."""
    _borrar_campos()
    for k in ("_exp_listo", "_exp_puntaje", "_exp_ultimo"):
        st.session_state.pop(k, None)
    st.session_state.pop("_foco_inicial", None)  # el cursor vuelve a la caja de escanear
    if aviso:
        st.toast("¡Gracias por tu opinión! 💚")


def _tocar(puntaje: int) -> None:
    """Se anota al toque (un solo toque alcanza). Lo demás es opcional."""
    import time

    registro.anotar_experiencia(puntaje)
    olvidar()
    st.session_state["_exp_puntaje"] = puntaje
    st.session_state["_exp_listo"] = True
    st.session_state["_exp_ultimo"] = time.time()


def _abrir() -> None:
    st.session_state["_exp_abierto"] = True


def _cancelar() -> None:
    _borrar_campos()


def _terminar_sin_aviso() -> None:
    _terminar(aviso=False)


def _validar(comentario: str, celular: str, nombre: str, acepta: bool) -> str:
    cel = "".join(c for c in celular if c.isdigit())
    if not (comentario.strip() or cel or nombre.strip()):
        return "Escribí algo o tocá Cancelar."
    if cel and not 8 <= len(cel) <= 13:
        return "Revisá el celular: parece que le faltan o le sobran números."
    if (cel or nombre.strip()) and not acepta:
        return "Para dejar tus datos tildá que aceptás que te contactemos."
    return ""


def _enviar() -> None:
    ss = st.session_state
    comentario, celular, nombre = ss.get("_exp_comentario", ""), ss.get("_exp_celular", ""), ss.get("_exp_nombre", "")
    error = _validar(comentario, celular, nombre, bool(ss.get("_exp_acepta")))
    if error:
        ss["_exp_error"] = error
        return
    registro.anotar_experiencia(ss.get("_exp_puntaje", 3), comentario, celular, nombre,
                                bool(ss.get("_exp_acepta")) and bool("".join(c for c in celular if c.isdigit()) or nombre.strip()),
                                tipo="detalle")
    olvidar()
    _terminar()


def pedir() -> None:
    """Las 5 caritas, en la pantalla normal (abajo del escáner)."""
    st.markdown(ESTILO, unsafe_allow_html=True)
    with st.container(key="experiencia"):
        st.markdown('<div class="exp-t">¿Cómo fue tu experiencia hoy?</div>', unsafe_allow_html=True)
        cols = st.columns(5)
        for n, col in zip(CARITAS, cols):
            col.button(CARITAS[n], key=f"exp_{n}", on_click=_tocar, args=(n,), help=NOMBRES[n], use_container_width=True)


@st.fragment(run_every=15)
def _vigilar() -> None:
    """Sin que nadie toque nada por unos minutos, vuelve la pantalla normal con el escáner."""
    import time

    if time.time() - st.session_state.get("_exp_ultimo", time.time()) > SEGUNDOS_RESPALDO:
        _terminar(aviso=False)
        st.rerun()


def pantalla() -> None:
    """La encuesta a pantalla completa: ocupa el lugar del escáner y las caritas."""
    import time

    ss = st.session_state
    ss["_exp_ultimo"] = time.time()  # cada toque renueva el tiempo
    st.markdown(ESTILO, unsafe_allow_html=True)
    with st.container(key="encuesta"):
        st.markdown(f'<div class="exp-t">{CARITAS[ss.get("_exp_puntaje", 3)]} ¡Gracias por tu opinión!</div>',
                    unsafe_allow_html=True)
        if not ss.get("_exp_abierto"):
            st.button("💬 Dejar una sugerencia (opcional)", key="exp_abrir", on_click=_abrir, use_container_width=True)
            st.button("✅ Listo", key="exp_listo", type="primary", on_click=_terminar, use_container_width=True)
        else:
            st.markdown('<div class="exp-c">Contanos en qué podemos mejorar. Si querés que te contactemos, dejá tu celular.</div>',
                        unsafe_allow_html=True)
            st.text_area("¿En qué podemos mejorar?", key="_exp_comentario", max_chars=500, height=150,
                         placeholder="Tu sugerencia o lo que quieras contarnos")
            st.text_input("Tu nombre (opcional)", key="_exp_nombre", max_chars=60)
            st.text_input("Celular (opcional)", key="_exp_celular", max_chars=15, placeholder="Ej: 385 1234567")
            st.checkbox("Acepto que la farmacia me contacte por este mensaje. Mis datos solo los ve el equipo.",
                        key="_exp_acepta")
            if ss.get("_exp_error"):
                st.error(ss.pop("_exp_error"))
            c1, c2 = st.columns(2)
            c1.button("Enviar", type="primary", key="exp_enviar", on_click=_enviar, use_container_width=True)
            c2.button("Cancelar", key="exp_cancelar", on_click=_cancelar, use_container_width=True)
    _vigilar()
    # Cada toque o tecla reinicia el minuto (escribir no avisa al servidor hasta soltar la caja, por eso se mide acá,
    # del lado del navegador). Al vencer, "aprieta" el botón escondido que cierra la encuesta y borra lo escrito.
    st.button("vencio", key="exp_vencio", on_click=_terminar_sin_aviso)
    components.html(_SCRIPT_INACTIVIDAD.replace("__MS__", str(SEGUNDOS_INACTIVO * 1000)), height=0)


_SCRIPT_INACTIVIDAD = """<script>
const w = window.parent, d = w.document;
if (w.__exp_vigia) { clearInterval(w.__exp_vigia[0]); for (const e of w.__exp_vigia[2]) d.removeEventListener(e, w.__exp_vigia[1], true); }
let ultimo = Date.now();
const mover = () => { ultimo = Date.now(); };
const eventos = ['keydown', 'input', 'pointerdown', 'touchstart', 'click', 'scroll'];
for (const e of eventos) d.addEventListener(e, mover, true);
const t = setInterval(() => {
  if (Date.now() - ultimo >= __MS__) {
    clearInterval(t);
    const b = d.querySelector('.st-key-exp_vencio button');
    if (b) b.click();
  }
}, 2000);
w.__exp_vigia = [t, mover, eventos];
</script>"""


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
        if pd.isna(f) or not (str(r["comentario"]).strip() or str(r["celular"]).strip() or str(r["nombre"]).strip()):
            continue
        com.append({"cuando": f.strftime("%d/%m %H:%M"), "puntaje": int(r["puntaje"] or 3), "texto": str(r["comentario"]).strip(),
                    "celular": str(r["celular"]).strip(), "nombre": str(r["nombre"]).strip(), "contactar": r["contactar"] == "SI"})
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
                                               ("🙂 " + html.escape(c["nombre"])) if c["nombre"] else "") if x)
                aviso = " · ✅ pidió que lo contacten" if c["contactar"] else ""
                st.markdown(f"- {CARITAS[c['puntaje']]} {html.escape(c['texto'])}  \n  <small>{c['cuando']}"
                            f"{' · ' + datos if datos else ''}{aviso}</small>", unsafe_allow_html=True)
