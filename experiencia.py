"""😊 Experiencia de los clientes (pedido de Edu, 23/12/2026).

En ?consulta-clientes, abajo del escáner, el cliente toca una de 5 caritas (enojada, triste, neutral, feliz,
encantada). Después puede dejar una sugerencia y, si quiere, nombre y celular para que lo contacten (todo opcional, con aviso
de aceptación; lo escrito se borra al enviar, al cancelar o con 1 minuto sin tocar nada). Solo Omar lo ve.
Omar ve el promedio y los comentarios en ✅ Validar (experiencia.mostrar).
"""
from __future__ import annotations

import html
import unicodedata
from datetime import datetime

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from lector import registro

CARITAS = {1: "😡", 2: "🙁", 3: "😐", 4: "🙂", 5: "😍"}
NOMBRES = {1: "Muy mal", 2: "Mal", 3: "Regular", 4: "Bien", 5: "Muy bien"}
PERIODOS = {"hoy": "📅 Hoy", "semana": "🗓️ 7 días", "mes": "🗓️ 30 días", "todo": "📚 Todo"}
DIAS = {"hoy": 0, "3dias": 2, "semana": 6, "mes": 29}  # "3dias" no está en PERIODOS: lo usa el aviso de opiniones bajas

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
/* Estrellas (Edu, 24/12/2026): se pintan hasta la que tocás o señalás y aparece la carita de ese puntaje */
.st-key-experiencia .exp-prev { font-family: Georgia, serif; font-weight: 700; color: #37474f; min-height: clamp(3.2rem, 9vh, 4.6rem); display: flex;
  align-items: center; justify-content: center; gap: .6rem; font-size: 1.4rem; }
.st-key-experiencia .exp-prev .cara { font-size: clamp(2.6rem, 7vh, 3.6rem); line-height: 1; }
.st-key-exp_estrellas { touch-action: none; }
.st-key-experiencia .exp-cabeza { display: flex; flex-direction: column; }
@media (min-width: 900px) { .st-key-experiencia .exp-cabeza { flex-direction: row; align-items: center; justify-content: center; gap: 2rem; }
  .st-key-experiencia .exp-cabeza .exp-t { padding-bottom: .3rem; margin: 0; } }
.st-key-exp_estrellas button { background: transparent !important; border: 0 !important; box-shadow: none !important;
  min-height: clamp(3.2rem, min(12vw, 9vh), 5.6rem); touch-action: none; }
.st-key-exp_estrellas button p, .st-key-exp_estrellas button span { color: #b0bec5; font-size: clamp(2.6rem, min(11vw, 8vh), 4.8rem) !important; }
.st-key-exp_estrellas .on button p, .st-key-exp_estrellas .on button span { color: #f5b301; text-shadow: 0 0 10px rgba(245,179,1,.5); }
/* Encuesta a pantalla completa (Edu, 24/12/2026): ocupa el lugar del escáner, todo más grande */
.st-key-encuesta { margin: 1rem auto 0; max-width: 32rem; text-align: center; }
.st-key-encuesta .exp-t { font-family: Georgia, serif; font-weight: 700; color: #2f6b4f; font-size: 1.7rem; line-height: 1.4; padding: .6rem 0 1rem; }
.st-key-encuesta .exp-c { font-family: Georgia, serif; color: #37474f; font-size: 1.1rem; padding-bottom: .6rem; }
.st-key-encuesta button { min-height: 4.2rem; font-size: 1.25rem !important; font-family: Georgia, serif; }
.st-key-encuesta textarea { font-size: 1.2rem !important; }
.st-key-encuesta input { font-size: 1.2rem !important; min-height: 3.2rem; }
.st-key-exp_vencio, .st-key-exp_volver { position: absolute !important; width: 1px; height: 1px; overflow: hidden; opacity: 0; pointer-events: none; }
.st-key-encuesta label p { font-size: 1.1rem !important; }
/* Área de la reseña (Edu, 27/12/2026): cuatro botones grandes antes del texto; en celular, de a dos */
.st-key-encuesta .exp-c { padding-bottom: .3rem; text-align: left; }
.st-key-exp_areas [data-testid='stHorizontalBlock'] { flex-wrap: wrap !important; gap: .5rem; }
.st-key-exp_areas [data-testid='stColumn'] { min-width: 42% !important; flex: 1 1 42% !important; }
@media (min-width: 900px) { .st-key-exp_areas [data-testid='stColumn'] { min-width: 20% !important; flex: 1 1 20% !important; } }
.st-key-exp_areas button { min-height: 3.4rem; padding: .2rem .4rem; }
.st-key-exp_areas button p { font-size: .95rem !important; white-space: normal !important; overflow: visible !important; text-overflow: clip !important; line-height: 1.15; }
/* Motivos: botoncitos en fila que se acomodan solos, se pueden tocar varios */
.st-key-encuesta [data-testid='stButtonGroup'] { flex-wrap: wrap; justify-content: center; gap: .4rem; }
.st-key-encuesta [data-testid='stButtonGroup'] button { min-height: 2.6rem !important; width: auto !important; flex: 0 0 auto; padding: .2rem .9rem; font-size: 1.05rem !important; }
/* Sin el aviso en inglés "Press Ctrl+Enter to apply"; el texto de la casilla, alineado a la izquierda */
.st-key-encuesta [data-testid='InputInstructions'] > span:first-child, .st-key-encuesta [data-testid='stTextAreaInstructions'] { visibility: hidden; }
.st-key-encuesta [data-testid='stCheckbox'] label, .st-key-encuesta [data-testid='stCheckbox'] label p { text-align: left !important; justify-content: flex-start; }
/* Todo el formulario entra en la pantalla sin deslizar */
@media (min-width: 900px) { .st-key-encuesta { margin-top: .2rem; }
  .st-key-encuesta .exp-t { font-size: 1.4rem; padding: .2rem 0 .3rem; }
  .st-key-encuesta [data-testid='stVerticalBlock'] { gap: .5rem; }
  .st-key-encuesta input { min-height: 2.6rem; } .st-key-encuesta button { min-height: 3.2rem; } }
</style>"""

SEGUNDOS_INACTIVO = 60  # Edu, 24/12/2026: un minuto sin tocar ni escribir nada y vuelve solo el escáner
SEGUNDOS_RESPALDO = 300  # por si el aviso del navegador no llega: el servidor también la cierra
_CAMPOS = ("_exp_comentario", "_exp_celular", "_exp_nombre", "_exp_acepta", "_exp_area", "_exp_foco", "_exp_mot_alta", "_exp_mot_baja")
# Edu, 27/12/2026: antes de escribir, el cliente puede marcar sobre qué área es su reseña (opcional).
AREAS = ("Mostrador / Medicamentos", "Salón / Góndolas", "Caja", "Otro")
# Motivos para tocar, sin escribir (varios a la vez; distintos para nota alta y baja). Van en su propia columna "motivos".
MOTIVOS_ALTA = ("Buena atención", "Rapidez", "Buenos precios", "Encontré lo que buscaba", "Limpieza y orden")
MOTIVOS_BAJA = ("Mala atención", "Mucha espera", "No había lo que buscaba", "Precio", "Limpieza y orden")


def _motivos_de(ss) -> list[str]:
    return list(ss.get("_exp_mot_alta" if ss.get("_exp_puntaje", 3) >= 4 else "_exp_mot_baja") or [])


def _borrar_campos() -> None:
    for k in _CAMPOS + ("_exp_abierto", "_exp_error"):
        st.session_state.pop(k, None)


def activa() -> bool:
    """True mientras la encuesta está a pantalla completa (después de tocar una carita)."""
    return bool(st.session_state.get("_exp_listo")) and not st.session_state.get("_exp_gracias")


def agradeciendo() -> bool:
    """True durante los 10 segundos de "¡Gracias por responder!" (la pantalla normal, con el escáner listo)."""
    return bool(st.session_state.get("_exp_gracias"))


def cortar_gracias() -> None:
    """Alguien empezó a escanear el siguiente producto: el agradecimiento se corta y las caritas vuelven."""
    if agradeciendo():
        _limpiar()


def _limpiar() -> None:
    """Vuelve la pantalla normal con el escáner listo y las caritas para el próximo cliente."""
    _borrar_campos()
    for k in ("_exp_listo", "_exp_puntaje", "_exp_ultimo", "_exp_gracias"):
        st.session_state.pop(k, None)
    st.session_state.pop("_foco_inicial", None)  # el cursor vuelve a la caja de escanear


def _terminar(aviso: bool = True) -> None:
    """Con "Listo" o "Enviar" (aviso=True): 10 segundos de "¡Gracias por responder!" con reloj de arena, y vuelve.
    Con el minuto sin uso (aviso=False) nadie respondió: vuelve directo."""
    if aviso:
        _borrar_campos()
        st.session_state["_exp_gracias"] = True
        st.session_state.pop("_foco_inicial", None)  # el cursor vuelve ya a la caja de escanear
    else:
        _limpiar()


def _tocar(puntaje: int) -> None:
    """Se anota al toque (un solo toque alcanza). Lo demás es opcional."""
    import time

    registro.anotar_experiencia(puntaje, punto=st.session_state.get("_exp_punto", ""))
    olvidar()
    st.session_state["_exp_puntaje"] = puntaje
    st.session_state["_exp_listo"] = True
    st.session_state["_exp_ultimo"] = time.time()


def _abrir() -> None:
    st.session_state["_exp_abierto"] = True
    st.session_state["_exp_foco"] = True  # al tocar para escribir, el cursor queda solo en el recuadro


def _elegir_area(area: str) -> None:
    """Tocar el área la marca (de nuevo, la saca) y deja el cursor en el recuadro de la sugerencia."""
    ss = st.session_state
    ss["_exp_area"] = "" if ss.get("_exp_area") == area else area
    ss["_exp_foco"] = True


def _cancelar() -> None:
    _borrar_campos()


def _terminar_sin_aviso() -> None:
    _terminar(aviso=False)


def _volver() -> None:
    _limpiar()


def _validar(comentario: str, celular: str, nombre: str, acepta: bool, area: str = "", motivos=()) -> str:
    cel = "".join(c for c in celular if c.isdigit())
    if not (comentario.strip() or cel or nombre.strip() or area or motivos):
        return "Escribí algo o tocá Cancelar."
    if cel and not 8 <= len(cel) <= 13:
        return "Revisá el celular: parece que le faltan o le sobran números."
    if (cel or nombre.strip()) and not acepta:
        return "Para dejar tus datos tildá que aceptás que te contactemos."
    return ""


def _enviar() -> None:
    ss = st.session_state
    comentario = ss.get("_exp_comentario", "")
    acepta = bool(ss.get("_exp_acepta"))  # nombre y celular solo se piden (y se guardan) si tildó que quiere que lo contacten
    celular, nombre = (ss.get("_exp_celular", ""), ss.get("_exp_nombre", "")) if acepta else ("", "")
    motivos = _motivos_de(ss)
    error = _validar(comentario, celular, nombre, acepta, ss.get("_exp_area", ""), motivos)
    if error:
        ss["_exp_error"] = error
        return
    registro.anotar_experiencia(ss.get("_exp_puntaje", 3), comentario, celular, nombre,
                                bool(ss.get("_exp_acepta")) and bool("".join(c for c in celular if c.isdigit()) or nombre.strip()),
                                tipo="detalle", punto=ss.get("_exp_punto", ""), area=ss.get("_exp_area", ""), motivos=" | ".join(motivos))
    olvidar()
    _terminar()


_SCRIPT_ESTRELLAS = """<script>
const w = window.parent, d = w.document;
const CARAS = {1: ['😡', 'Muy mal'], 2: ['🙁', 'Mal'], 3: ['😐', 'Regular'], 4: ['🙂', 'Bien'], 5: ['😍', 'Muy bien']};
const AYUDA = 'Tocá o deslizá por las estrellas';
function estrella(n) { return d.querySelector('.st-key-exp_' + n); }
function pintar(n) {   // estrellas hasta n y la carita de ese puntaje (n = 0: nada elegido)
  for (let i = 1; i <= 5; i++) { const e = estrella(i); if (e) e.classList.toggle('on', i <= n); }
  const v = d.querySelector('.exp-prev');
  if (v) v.innerHTML = n ? '<span class="cara">' + CARAS[n][0] + '</span><span>' + CARAS[n][1] + '</span>' : AYUDA;
}
function cual(x, y) {  // qué estrella hay bajo ese punto (0 si ninguna)
  const el = d.elementFromPoint(x, y), e = el && el.closest ? el.closest('[class*="st-key-exp_"]') : null;
  const m = e && /st-key-exp_([1-5])(\s|$)/.exec(e.className);
  return m ? +m[1] : 0;
}
if (w.__exp_est) { for (const [t, f] of w.__exp_est) d.removeEventListener(t, f, true); }
let tactil = false, ultimo = 0, quitar = null;
const oyentes = [
  ['pointerover', (e) => { if (e.pointerType === 'mouse') { const n = cual(e.clientX, e.clientY); if (n) pintar(n); } }],
  ['pointerout', (e) => { if (e.pointerType === 'mouse' && !cual(e.clientX, e.clientY)) pintar(0); }],   // solo pasar el mouse no graba nada
  ['pointerdown', (e) => { if (e.pointerType !== 'mouse') { tactil = !!cual(e.clientX, e.clientY); ultimo = cual(e.clientX, e.clientY); if (ultimo) pintar(ultimo); } }],
  ['pointermove', (e) => { if (e.pointerType !== 'mouse' && tactil) { const n = cual(e.clientX, e.clientY); if (n) { ultimo = n; pintar(n); } } }],
  ['pointerup', (e) => {   // al soltar el dedo se graba la última estrella señalada
    if (e.pointerType !== 'mouse' && tactil) {
      tactil = false; const b = ultimo && estrella(ultimo) && estrella(ultimo).querySelector('button');
      quitar = Date.now(); if (b) b.click();
    }
  }],
  ['click', (e) => {     // el toque ya se grabó arriba: se descarta el clic nativo para no grabar dos veces
    if (quitar && Date.now() - quitar < 600 && cual(e.clientX, e.clientY)) { quitar = null; e.stopPropagation(); e.preventDefault(); }
  }],
];
for (const [t, f] of oyentes) d.addEventListener(t, f, true);
w.__exp_est = oyentes;
</script>"""


def pedir() -> None:
    """Las 5 estrellas (abajo del escáner). Al señalar o deslizar por una se ve la carita de ese puntaje; el toque graba."""
    st.markdown(ESTILO, unsafe_allow_html=True)
    with st.container(key="experiencia"):
        st.markdown('<div class="exp-cabeza"><div class="exp-t">¿Cómo fue tu experiencia hoy?</div>'
                    '<div class="exp-prev">Tocá o deslizá por las estrellas</div></div>', unsafe_allow_html=True)
        with st.container(key="exp_estrellas"):
            cols = st.columns(5)
            for n, col in zip(CARITAS, cols):
                col.button("★", key=f"exp_{n}", on_click=_tocar, args=(n,), help=f"{NOMBRES[n]} {CARITAS[n]}", use_container_width=True)
    components.html(_SCRIPT_ESTRELLAS, height=0)


@st.fragment(run_every=15)
def _vigilar() -> None:
    """Sin que nadie toque nada por unos minutos, vuelve la pantalla normal con el escáner."""
    import time

    if time.time() - st.session_state.get("_exp_ultimo", time.time()) > SEGUNDOS_RESPALDO:
        _limpiar()
        st.rerun()


SEGUNDOS_GRACIAS = 10
_ESTILO_GRACIAS = """<style>
.st-key-gracias { text-align: center; margin: .6rem auto 0; max-width: 30rem; font-family: Georgia, serif; color: #2f6b4f; }
.st-key-gracias .g-t { font-size: 1.6rem; font-weight: 700; margin-bottom: .6rem; }
.st-key-gracias #exp_n { font-size: 2.6rem; font-weight: 800; color: #156c76; line-height: 1; margin-top: .4rem; }
.st-key-gracias [data-testid='stMarkdownContainer'], .st-key-gracias .g-t, .st-key-gracias .g-h { text-align: center; }
.st-key-gracias .g-fila { display: flex; align-items: center; justify-content: center; gap: 1.2rem; }
.st-key-gracias .g-h { font-size: 1.1rem; color: #4b5b60; margin-top: .6rem; }
.st-key-gracias svg { width: 70px; height: 82px; animation: g-giro 5s ease-in-out infinite; }
.st-key-gracias svg .arr, .st-key-gracias svg .aba { transform-box: fill-box; transform-origin: 50% 100%; }
.st-key-gracias .arr { animation: g-sube 5s linear infinite; } .st-key-gracias .aba { animation: g-baja 5s linear infinite; }
.st-key-gracias .hilo { animation: g-cae 5s linear infinite; }
@keyframes g-giro { 0%, 88% { transform: rotate(0deg); } 100% { transform: rotate(180deg); } }
@keyframes g-sube { 0% { transform: scaleY(1); } 88%, 100% { transform: scaleY(0); } }
@keyframes g-baja { 0% { transform: scaleY(0); } 88%, 100% { transform: scaleY(1); } }
@keyframes g-cae { 0% { stroke-dashoffset: 0; opacity: 1; } 86% { stroke-dashoffset: -16; opacity: 1; } 88%, 100% { stroke-dashoffset: -16; opacity: 0; } }
</style>"""
_HTML_GRACIAS = """<div class="g-t">¡Gracias por responder!</div>
<div class="g-fila"><svg viewBox="0 0 24 28" aria-hidden="true">
<polygon class="arr" points="7.5,5 16.5,5 12,13" fill="#E8A33D"/><polygon class="aba" points="12,17 7,23.5 17,23.5" fill="#E8A33D"/>
<line class="hilo" x1="12" y1="13" x2="12" y2="23" stroke="#E8A33D" stroke-width="1.4" stroke-dasharray="2 2"/>
<path d="M5 3H19M5 25H19M6 4L12 14L6 24M18 4L12 14L18 24" fill="none" stroke="#C2570C" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></svg>
<div id="exp_n">__N__</div></div><div class="g-h">Podés escanear el siguiente producto</div>"""
_SCRIPT_GRACIAS = """<script>
const w = window.parent, d = w.document;
if (w.__exp_vigia) { clearInterval(w.__exp_vigia[0]); for (const e of w.__exp_vigia[2]) d.removeEventListener(e, w.__exp_vigia[1], true); w.__exp_vigia = null; }
if (w.__exp_gracias) clearInterval(w.__exp_gracias);
let falta = __N__, listo = false;
function volver() { if (listo) return; listo = true; clearInterval(w.__exp_gracias); const b = d.querySelector('.st-key-exp_volver button'); if (b) b.click(); }
w.__exp_gracias = setInterval(() => { falta -= 1; const n = d.getElementById('exp_n'); if (n) n.textContent = Math.max(falta, 0); if (falta <= 0) volver(); }, 1000);
setTimeout(() => { d.addEventListener('pointerdown', volver, {once: true, capture: true}); }, 600);  // un toque lo saltea
</script>"""


def agradecer() -> None:
    """Cuenta regresiva de 10 s con reloj de arena animado (Edu, 24/12/2026), en el lugar de las caritas y con el escáner
    ya listo. Escanear otro producto o tocar la pantalla la corta; al terminar vuelven las caritas."""
    n = str(SEGUNDOS_GRACIAS)
    st.markdown(ESTILO + _ESTILO_GRACIAS, unsafe_allow_html=True)
    with st.container(key="gracias"):
        st.markdown(_HTML_GRACIAS.replace("__N__", n), unsafe_allow_html=True)
        st.button("volver", key="exp_volver", on_click=_volver)
    components.html(_SCRIPT_GRACIAS.replace("__N__", n), height=0)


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
            st.markdown('<div class="exp-c">¿Sobre qué área es tu opinión? (opcional)</div>', unsafe_allow_html=True)
            with st.container(key="exp_areas"):
                cols = st.columns(len(AREAS))
                for i, (col, a) in enumerate(zip(cols, AREAS)):
                    col.button(a, key=f"exp_area_{i}", on_click=_elegir_area, args=(a,), use_container_width=True,
                               type="primary" if ss.get("_exp_area") == a else "secondary")
            alta = ss.get("_exp_puntaje", 3) >= 4
            st.pills("Motivos", MOTIVOS_ALTA if alta else MOTIVOS_BAJA, selection_mode="multi",
                     key="_exp_mot_alta" if alta else "_exp_mot_baja", label_visibility="collapsed")
            st.text_area("¿Qué fue lo que más te gustó?" if alta else "¿Qué pasó? Queremos mejorarlo", key="_exp_comentario",
                         max_chars=500, height=100,
                         placeholder="Tu comentario (opcional)" if alta else "Contanos qué pasó (opcional)")
            st.checkbox("Quiero que la farmacia use mis datos para contactarme por mi opinión. Solo los ve el equipo.", key="_exp_acepta")
            if ss.get("_exp_acepta"):
                n1, n2 = st.columns(2)
                n1.text_input("Tu nombre", key="_exp_nombre", max_chars=60)
                n2.text_input("Tu celular", key="_exp_celular", max_chars=15, placeholder="Ej: 385 1234567")
            if ss.get("_exp_error"):
                st.error(ss.pop("_exp_error"))
            c1, c2 = st.columns(2)
            c1.button("Enviar", type="primary", key="exp_enviar", on_click=_enviar, use_container_width=True)
            c2.button("Cancelar", key="exp_cancelar", on_click=_cancelar, use_container_width=True)
    if ss.pop("_exp_foco", False):  # cursor solo en la sugerencia, sin tocar el recuadro
        ss["_exp_foco_n"] = ss.get("_exp_foco_n", 0) + 1  # cambia el texto: así el navegador lo vuelve a ejecutar cada vez
        components.html(_SCRIPT_FOCO.replace("__N__", str(ss["_exp_foco_n"])), height=0)
    _vigilar()
    # Cada toque o tecla reinicia el minuto (escribir no avisa al servidor hasta soltar la caja, por eso se mide acá,
    # del lado del navegador). Al vencer, "aprieta" el botón escondido que cierra la encuesta y borra lo escrito.
    st.button("vencio", key="exp_vencio", on_click=_terminar_sin_aviso)
    components.html(_SCRIPT_INACTIVIDAD.replace("__MS__", str(SEGUNDOS_INACTIVO * 1000)), height=0)


_SCRIPT_FOCO = """<script>/*__N__*/
const d = window.parent.document; let n = 0;
const t = setInterval(() => { const a = d.querySelector('.st-key-encuesta textarea'); n += 1;
  if (a) { a.focus({preventScroll: true}); if (d.activeElement === a || n > 20) clearInterval(t); } else if (n > 20) clearInterval(t); }, 100);
</script>"""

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
        if pd.isna(f) or not (str(r["comentario"]).strip() or str(r["celular"]).strip() or str(r["nombre"]).strip() or str(r["area"]).strip() or str(r["motivos"]).strip()):
            continue
        com.append({"cuando": f.strftime("%d/%m %H:%M"), "puntaje": int(r["puntaje"] or 3), "texto": str(r["comentario"]).strip(),
                    "celular": str(r["celular"]).strip(), "nombre": str(r["nombre"]).strip(), "contactar": r["contactar"] == "SI",
                    "area": str(r.get("area", "")).strip(), "motivos": str(r.get("motivos", "")).strip()})
    por_punto = {}
    carita = df.loc[~es_detalle].copy()
    carita["_p"] = pd.to_numeric(carita["puntaje"], errors="coerce")
    for nombre_punto, g in carita[carita["punto"].astype(str).str.strip() != ""].groupby("punto"):
        v = g["_p"].dropna()
        if len(v):
            por_punto[str(nombre_punto)] = (len(v), round(float(v.mean()), 1))
    return {"cantidad": len(puntos), "promedio": (round(float(puntos.mean()), 1) if len(puntos) else None),
            "por_puntaje": por, "comentarios": list(reversed(com)), "por_punto": por_punto}


# ------------------------------------------------------------------------------- qué mejorar (sin IA)
# Edu, 24/12/2026: resumen de qué mejorar, con la ATENCIÓN como lo principal. Se arma con palabras clave: no usa IA.
# Cada tema lleva sus palabras (sin tildes, en minúscula); un comentario puede caer en más de un tema.
TEMAS_ATENCION = {
    "trato": ("🤝 Trato y amabilidad", ("atencion", "atendi", "atienden", "trato", "trataron", "amabl", "maltrat", "mala cara", "cara de",
                                         "educacion", "actitud", "grosero", "malhumor", "mal humor", "sonrisa", "simpatic", "ignor",
                                         "no saludaron", "saludo", "respeto", "empleado", "vendedor", "personal")),
    "espera": ("⏱️ Tiempo de espera", ("espera", "espere", "esperando", "cola", "fila", "demora", "demoraron", "tard", "lento", "lenta",
                                        "mucho tiempo", "minutos", "rapido", "apurar")),
    "asesoramiento": ("💬 Asesoramiento e información", ("asesor", "explic", "informacion", "informaron", "no sabia", "no sabian",
                                                        "orient", "consulta", "pregunt", "no me dijeron", "no supieron")),
}
TEMAS_OTROS = {
    "precios": ("💲 Precios y ofertas", ("precio", "caro ", "caros", "carisim", "muy cara", "es cara", "barato", "descuento", "oferta", "promo", "plata", "costo", "cobr")),
    "stock": ("📦 Stock y faltantes", ("stock", "no habia", "no tenian", "no tienen", "faltante", "falta ", "agotado", "no conseguia",
                                       "conseguir", "surtido", "variedad", "no encontr")),
    "local": ("🏪 El local", ("limpi", "sucio", "orden", "ambiente", "calor", "aire", "musica", "espacio", "baño", "estacionamiento", "luz")),
}


def _plano(texto: str) -> str:
    sin = "".join(c for c in unicodedata.normalize("NFD", str(texto).lower()) if unicodedata.category(c) != "Mn")
    return " " + sin + " "


def temas_de(texto: str) -> list[str]:
    """Claves de los temas que aparecen en un comentario (puede ser más de uno; vacío si no cae en ninguno)."""
    plano = _plano(texto)
    return [k for k, (_, palabras) in {**TEMAS_ATENCION, **TEMAS_OTROS}.items() if any(p in plano for p in palabras)]


def que_mejorar(r: dict) -> dict:
    """Resume `resumen()` en: cuántas caritas bajas hubo y los comentarios agrupados por tema. La atención va primero y,
    dentro de cada tema, las caritas bajas (😡🙁) antes que las altas."""
    por_tema: dict[str, list[dict]] = {k: [] for k in {**TEMAS_ATENCION, **TEMAS_OTROS}}
    sin_tema = []
    for c in r["comentarios"]:
        if not c["texto"].strip():
            continue
        claves = temas_de(c["texto"])
        for k in claves:
            por_tema[k].append(c)
        if not claves:
            sin_tema.append(c)

    def orden(lista):  # bajas primero, y adentro lo más nuevo primero (ya vienen del más nuevo al más viejo)
        return sorted(lista, key=lambda c: c["puntaje"] > 2)

    def armar(temas):
        filas = [{"clave": k, "titulo": titulo, "comentarios": orden(por_tema[k]),
                  "bajas": sum(c["puntaje"] <= 2 for c in por_tema[k])} for k, (titulo, _) in temas.items() if por_tema[k]]
        return sorted(filas, key=lambda f: (-f["bajas"], -len(f["comentarios"])))

    bajas = r["por_puntaje"][1] + r["por_puntaje"][2]
    return {"cantidad": r["cantidad"], "bajas": bajas,
            "pct_bajas": (round(100 * bajas / r["cantidad"]) if r["cantidad"] else 0),
            "atencion": armar(TEMAS_ATENCION), "otros": armar(TEMAS_OTROS), "sin_tema": orden(sin_tema)}


def _linea_comentario(c: dict, ver_contacto: bool = True) -> str:
    datos = " · ".join(x for x in (("📱 " + c["celular"]) if c["celular"] and ver_contacto else "",
                                   ("🙂 " + html.escape(c["nombre"])) if c["nombre"] and ver_contacto else "") if x)
    aviso = " · ✅ pidió que lo contacten" if c["contactar"] and ver_contacto else ""
    extra = " · ".join(x for x in (("📍 " + html.escape(c["area"])) if c.get("area") else "",
                                    ("🏷️ " + html.escape(c["motivos"].replace(" | ", ", "))) if c.get("motivos") else "") if x)
    if extra:
        datos = extra + (" · " + datos if datos else "")
    return (f"- {CARITAS[c['puntaje']]} {html.escape(c['texto'])}  \n  <small>{c['cuando']}"
            f"{' · ' + datos if datos else ''}{aviso}</small>")


def _mostrar_que_mejorar(r: dict, ver_contacto: bool = True) -> None:
    m = que_mejorar(r)
    st.markdown("### 🎯 Qué mejorar en la atención")
    if m["bajas"]:
        st.markdown(f"**{m['bajas']} de {m['cantidad']} calificaciones fueron bajas (😡🙁), el {m['pct_bajas']} %.**")
    else:
        st.markdown("**Ninguna calificación baja en este período. 👏**")
    if not m["atencion"]:
        st.caption("Todavía no hay sugerencias sobre la atención en este período.")
    for f in m["atencion"]:
        with st.expander(f"{f['titulo']} · {len(f['comentarios'])} " + ("comentario" if len(f["comentarios"]) == 1 else "comentarios")
                         + (f" ({f['bajas']} de caritas bajas)" if f["bajas"] else ""), expanded=bool(f["bajas"])):
            for c in f["comentarios"][:10]:
                st.markdown(_linea_comentario(c, ver_contacto), unsafe_allow_html=True)
    if m["otros"] or m["sin_tema"]:
        st.markdown("##### Otros temas")
        for f in m["otros"]:
            with st.expander(f"{f['titulo']} · {len(f['comentarios'])}" + (f" ({f['bajas']} bajas)" if f["bajas"] else "")):
                for c in f["comentarios"][:10]:
                    st.markdown(_linea_comentario(c, ver_contacto), unsafe_allow_html=True)
        if m["sin_tema"]:
            with st.expander(f"📝 Otras sugerencias · {len(m['sin_tema'])}"):
                for c in m["sin_tema"][:10]:
                    st.markdown(_linea_comentario(c, ver_contacto), unsafe_allow_html=True)


def _cartel_qr(donde: str) -> None:
    """Cartel con el QR para pegar en el salón (Edu, 24/12/2026). Cada punto lleva su propio QR."""
    import cartel_opinion

    with st.expander("🔳 QR para pegar en el salón"):
        st.caption("El cliente lo escanea con su celular y puntúa con estrellas. Si ponés un punto (ej: Mostrador, Entrada), "
                   "sabés dónde opinó.")
        k = f"exp_puntos_{donde}"
        if k not in st.session_state:
            st.session_state[k] = "Caja, Mostrador, Perfumería"
        puntos = st.text_input("Puntos del salón (separados por coma; podés cambiarlos o sumar)", key=k)
        lista = [""] + [x.strip() for x in puntos.split(",") if x.strip()]  # primero el QR general, sin punto
        st.caption("El PDF trae un cartel general y uno por punto. Link general: " + cartel_opinion.url(""))
        st.download_button("⬇️ Bajar carteles (PDF)", cartel_opinion.pdf(lista), file_name="qr_experiencia_clientes.pdf",
                           mime="application/pdf", key=f"exp_pdf_{donde}")


_ESTILO_PUBLICA = """<style>
[data-testid='stHeader'], [data-testid='stSidebar'], [data-testid='stToolbar'] { display: none !important; }
.stApp { background: #eef7f1; }
.block-container { max-width: 30rem !important; padding-top: 1.2rem !important; }
.pub-marca { text-align: center; font-family: Georgia, serif; color: #2f6b4f; font-weight: 700; font-size: 1.05rem; letter-spacing: .04em; }
.pub-sub { text-align: center; color: #4b5b60; font-size: .85rem; margin-bottom: .8rem; }
.pub-gracias { text-align: center; font-family: Georgia, serif; color: #2f6b4f; font-size: 1.7rem; font-weight: 700; padding: 2rem 0 .6rem; }
.pub-gracias small { display: block; font-size: 1rem; font-weight: 400; color: #4b5b60; margin-top: .6rem; }
</style>"""


def pagina_publica(punto: str = "") -> None:
    """Página para el celular del cliente (QR del salón, Edu 24/12/2026): sin ingreso, solo las estrellas y lo opcional."""
    ss = st.session_state
    ss["_exp_punto"] = " ".join(str(punto or "").split())[:40]
    st.markdown(_ESTILO_PUBLICA, unsafe_allow_html=True)
    st.markdown('<div class="pub-marca">FARMACIA LA ESQUINA</div><div class="pub-sub">Sucursal MITRE</div>', unsafe_allow_html=True)
    if ss.get("_exp_gracias"):
        st.markdown('<div class="pub-gracias">¡Gracias por responder! 💚<small>Tu opinión nos ayuda a mejorar.</small></div>',
                    unsafe_allow_html=True)
    elif activa():
        pantalla()
    else:
        pedir()


def abrir_y_mostrar(punto: str = "") -> None:
    """Conecta con la planilla de Google (igual que la app) y muestra la página pública del QR."""
    import json

    try:
        secretos = st.secrets.to_dict()
    except Exception:
        secretos = {}
    cuenta = secretos.get("gcp_service_account") or secretos.get("cuenta_google")
    url = secretos.get("planilla_url") or secretos.get("planilla", {}).get("url", "")
    if cuenta and url:
        try:
            if isinstance(cuenta, str):
                cuenta = json.loads(cuenta)
            registro.usar_planilla(_planilla(tuple(sorted(dict(cuenta).items())), url))
        except Exception:
            st.info("Estamos con un problema técnico. Probá de nuevo en un rato.")
            return
    pagina_publica(punto)


@st.cache_resource(show_spinner=False)
def _planilla(cuenta: tuple, url: str):
    import gspread

    return gspread.service_account_from_dict(dict(cuenta)).open_by_url(url).sheet1


# ------------------------------------------------------------------------------- aviso y resumen por área (Edu, 27/12/2026)
SIN_AREA = "Sin área"  # las respuestas viejas no tienen área
POCAS = 10  # con menos respuestas que esto, el resumen avisa que no se saquen conclusiones
COLUMNAS_RESUMEN = ["mes", "area", "respuestas", "promedio", "pct_bajas_1_2_estrellas", "motivos_principales"]


def bajas_recientes() -> tuple[str, ...]:
    """Opiniones de 1 o 2 estrellas de los últimos 3 días (para la campanita de Omar y Germán ROC). Solo ids: no lleva
    ningún dato del cliente."""
    df = _leer()
    if df.empty:
        return ()
    hoy = registro.ahora()
    fechas = pd.to_datetime(df["fecha"], format=registro.FORMATO_FECHA, errors="coerce")
    desde = (hoy - pd.Timedelta(days=DIAS["3dias"])).replace(hour=0, minute=0, second=0, microsecond=0)
    p = pd.to_numeric(df["puntaje"], errors="coerce")
    malas = df[(fechas >= desde) & (p <= 2) & (df["tipo"] != "detalle")]
    return tuple(f"baja:{f}" for f in malas["fecha"])


def _preparar(df: pd.DataFrame) -> pd.DataFrame:
    d = df.reindex(columns=registro.COLUMNAS_EXPERIENCIA, fill_value="").copy()
    d["_f"] = pd.to_datetime(d["fecha"], format=registro.FORMATO_FECHA, errors="coerce")
    d = d[d["_f"].notna()].copy()
    d["mes"] = d["_f"].dt.strftime("%Y-%m")
    d["_p"] = pd.to_numeric(d["puntaje"], errors="coerce")
    d["area"] = d["area"].astype(str).str.strip()
    d["motivos"] = d["motivos"].astype(str).str.strip()
    return d


def _lista_motivos(texto: str) -> list[str]:
    return [m.strip() for m in str(texto).split("|") if m.strip()]


def por_area(df: pd.DataFrame) -> pd.DataFrame:
    """Una fila por mes y área: respuestas, promedio de estrellas, % de bajas (1 o 2) y los motivos más repetidos.
    Cada opinión es una carita; el área viene del "detalle" que dejó ese cliente. Lo que no tiene área (todas las
    respuestas viejas y las que no la marcaron) va a "Sin área". Sin datos personales."""
    from collections import Counter

    d = _preparar(df)
    filas = []
    for mes, g in d.groupby("mes"):
        caritas = g[(g["tipo"] != "detalle") & g["_p"].notna()]
        det = g[(g["tipo"] == "detalle") & g["_p"].notna()]
        con_area = det[det["area"] != ""]
        cuentas = {a: (len(x), float(x["_p"].sum()), int((x["_p"] <= 2).sum())) for a, x in con_area.groupby("area")}
        n_res = len(caritas) - len(con_area)
        if n_res > 0:
            cuentas[SIN_AREA] = (n_res, float(caritas["_p"].sum() - con_area["_p"].sum()),
                                 int((caritas["_p"] <= 2).sum() - (con_area["_p"] <= 2).sum()))
        for area, (n, suma, bajas) in cuentas.items():
            origen = con_area[con_area["area"] == area] if area != SIN_AREA else det[det["area"] == ""]
            c = Counter(m for t in origen["motivos"] for m in _lista_motivos(t))
            filas.append({"mes": mes, "area": area, "respuestas": n, "promedio": round(suma / n, 2) if n else None,
                          "pct_bajas_1_2_estrellas": round(100 * max(bajas, 0) / n, 1) if n else None,
                          "motivos_principales": ", ".join(f"{m} ({k})" for m, k in c.most_common(3))})
    return pd.DataFrame(filas, columns=COLUMNAS_RESUMEN).sort_values(["mes", "area"]).reset_index(drop=True)


def motivos_por_area(df: pd.DataFrame) -> pd.DataFrame:
    """Formato largo (una fila por mes, área y motivo) para tablas dinámicas o Power BI."""
    d = _preparar(df)
    d = d[d["tipo"] == "detalle"]
    filas = []
    for _, r in d.iterrows():
        for m in _lista_motivos(r["motivos"]):
            filas.append({"mes": r["mes"], "area": r["area"] or SIN_AREA, "motivo": m})
    if not filas:
        return pd.DataFrame(columns=["mes", "area", "motivo", "cantidad"])
    return (pd.DataFrame(filas).groupby(["mes", "area", "motivo"]).size().reset_index(name="cantidad")
            .sort_values(["mes", "area", "cantidad"], ascending=[True, True, False]).reset_index(drop=True))


def respuestas_limpias(df: pd.DataFrame) -> pd.DataFrame:
    """Una fila por opinión (carita) SIN comentarios, nombres ni celulares: solo fecha, puntaje, punto, área y motivos."""
    d = _preparar(df)
    d = d[d["tipo"] != "detalle"]
    return pd.DataFrame({"fecha": d["_f"], "mes": d["mes"], "puntaje": d["_p"], "punto": d["punto"].astype(str).str.strip()}).reset_index(drop=True)


def excel_resumen(df: pd.DataFrame) -> bytes:
    """Excel en tablas limpias (encabezado en la fila 1, sin celdas combinadas), para Power BI: Resumen, Motivos y Respuestas."""
    import io

    from openpyxl.styles import Font
    from openpyxl.utils import get_column_letter
    from openpyxl.worksheet.table import Table, TableStyleInfo

    hojas = {"Resumen": por_area(df), "Motivos": motivos_por_area(df), "Respuestas": respuestas_limpias(df)}
    memoria = io.BytesIO()
    with pd.ExcelWriter(memoria, engine="openpyxl") as w:
        for nombre, t in hojas.items():
            t.to_excel(w, sheet_name=nombre, index=False)
            ws = w.sheets[nombre]
            for i, col in enumerate(t.columns, 1):
                ws.column_dimensions[get_column_letter(i)].width = max(12, min(60, int(max([len(str(col))] + [len(str(v)) for v in t[col].head(200)]) * 1.15)))
            if len(t):
                tabla = Table(displayName="t_" + nombre.lower(), ref=f"A1:{get_column_letter(len(t.columns))}{len(t) + 1}")
                tabla.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showRowStripes=True)
                ws.add_table(tabla)
            else:
                for c in ws[1]:
                    c.font = Font(bold=True)
            ws.freeze_panes = "A2"
    return memoria.getvalue()


def _mostrar_resumen_mensual(df: pd.DataFrame, donde: str) -> None:
    t = por_area(df)
    with st.expander("📅 Resumen mensual por área", key=f"exp_mensual_{donde}"):
        if t.empty:
            st.caption("Todavía no hay opiniones para armar el resumen.")
            return
        meses = sorted(t["mes"].unique())
        mes = st.selectbox("Mes", list(reversed(meses)), key=f"exp_mes_{donde}", label_visibility="collapsed")
        actual = t[t["mes"] == mes].copy()
        anterior = t[t["mes"] == meses[meses.index(mes) - 1]] if meses.index(mes) > 0 else t.iloc[0:0]
        previo = dict(zip(anterior["area"], anterior["promedio"]))
        actual["vs mes anterior"] = [("—" if a not in previo or previo[a] is None else f"{p - previo[a]:+.2f}".replace(".", ","))
                                     for a, p in zip(actual["area"], actual["promedio"])]
        actual["aviso"] = ["⚠️ pocas respuestas: no sacar conclusiones" if n < POCAS else "" for n in actual["respuestas"]]
        vista = actual.rename(columns={"area": "Área", "respuestas": "Respuestas", "promedio": "Promedio ★",
                                       "pct_bajas_1_2_estrellas": "% de 1 y 2 ★", "motivos_principales": "Motivos más repetidos",
                                       "aviso": "Aviso"}).drop(columns=["mes"])
        st.dataframe(vista, hide_index=True, width="stretch")
        st.caption(f"Con menos de {POCAS} respuestas en un área, una sola opinión mueve mucho el promedio. "
                   "Las respuestas viejas, o las que no marcaron área, cuentan como \"Sin área\".")
        if len(meses) >= 2:
            evol = t.pivot_table(index="mes", columns="area", values="promedio")
            st.markdown("**Cómo viene cada área (promedio por mes)**")
            st.line_chart(evol)
        else:
            st.caption("La evolución aparece cuando haya más de un mes de opiniones.")
        st.download_button("⬇️ Bajar Excel (tablas limpias para Power BI)", data=excel_resumen(df),
                           file_name="experiencia_clientes_por_area.xlsx", key=f"exp_excel_{donde}",
                           mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


def mostrar(donde: str, abierto: bool = False, ver_contacto: bool = True, resumen_primero: bool = False) -> None:
    """Resultados para Omar y Germán ROC: desplegable 😊 Experiencia de clientes (o a la vista, en su propia sección del ☰).
    Germán ROC ve lo mismo que Omar, con el nombre y celular de quien pidió que lo contacten (Edu, 27/12/2026)."""
    with st.expander("😊 Experiencia de clientes", key=f"experiencia_{donde}", expanded=abierto):
        k = f"exp_periodo_{donde}"
        if not st.session_state.get(k):
            st.session_state[k] = "hoy"
        # ⚠️ Opiniones de 1 o 2 estrellas de los últimos 3 días, arriba de todo (es lo que avisa la campanita)
        malas = [c for c in resumen(_leer(), "3dias", registro.ahora())["comentarios"] if c["puntaje"] <= 2]
        if malas:
            st.markdown(f"**⚠️ {len(malas)} " + ("opinión baja" if len(malas) == 1 else "opiniones bajas") + " (1 o 2 estrellas) en los últimos 3 días**")
            for c in malas[:10]:
                st.markdown(_linea_comentario(c, ver_contacto), unsafe_allow_html=True)
        if resumen_primero:  # Germán ROC: lo primero, las opiniones bajas y el resumen mensual
            _mostrar_resumen_mensual(_leer(), donde)
        st.segmented_control("Período", list(PERIODOS), key=k, format_func=PERIODOS.get,
                             label_visibility="collapsed", width="stretch")
        r = resumen(_leer(), st.session_state.get(k) or "hoy", registro.ahora())
        if not r["cantidad"]:
            st.caption("Todavía no hay opiniones en este período.")
            if not resumen_primero:
                _mostrar_resumen_mensual(_leer(), donde)
            return
        st.markdown(f"**{r['cantidad']} opiniones · promedio {str(r['promedio']).replace('.', ',')} de 5**")
        st.markdown("  ".join(f"{CARITAS[n]} **{r['por_puntaje'][n]}**" for n in CARITAS))
        if r.get("por_punto"):  # QR en distintos puntos del salón (Edu, 24/12/2026)
            st.markdown("**📍 Por punto del salón (QR)**")
            for nombre_punto, (cant, prom) in sorted(r["por_punto"].items(), key=lambda x: -x[1][0]):
                st.markdown(f"- {html.escape(nombre_punto)}: {cant} opiniones · promedio {str(prom).replace('.', ',')}")
        _mostrar_que_mejorar(r, ver_contacto)
        _cartel_qr(donde)
        if r["comentarios"]:
            with st.expander(f"💬 Todos los comentarios · {len(r['comentarios'])}"):
                for c in r["comentarios"][:30]:
                    st.markdown(_linea_comentario(c, ver_contacto), unsafe_allow_html=True)
        if not resumen_primero:
            _mostrar_resumen_mensual(_leer(), donde)
