"""📋 Planilla simple para las farmacéuticas (pedido de Edu, 18/12/2026).

Link propio: la misma app con ?planilla-trazabilidad. Abre directo, sin contraseña, y muestra la lista de trazabilidad
pendiente (A Registrar): tocar el N° de serie lo copia, tildar y guardar lo pasa a Archivados.

19/12/2026 (Edu): nada pide clave (tampoco Archivados); el total de pendientes va bien grande; los pendientes se abren
de a 10; el total, "¿Quién sos?" y los títulos de columnas quedan fijos al desplazar; hay una barra de avance a la
derecha y, debajo de Guardar, 📷 Cámara y 🖼️ Galería para cargar códigos nuevos. El Asistente va fijo abajo (lo arma app.py).
"""

from __future__ import annotations

import io

import streamlit as st
import streamlit.components.v1 as components

import perfiles

from lector import registro

QUIENES = ["Fernanda", "Claudia"]
APP_PRINCIPAL = "https://trazabilidad-mitre.streamlit.app/"
POR_GRUPO = 10  # los pendientes se abren de a 10 (Edu, 19/12/2026)

ESTILO = """<style>
.block-container { max-width: 720px; padding-top: 1.2rem; }
[class*="st-key-pl_"] [data-testid="stColumn"]:not(:first-child) { min-width: 0 !important; flex: 1 1 0 !important; width: auto !important; }
[class*="st-key-pl_"] pre { padding: .3rem .35rem !important; margin: 0 !important; font-size: .7rem; overflow-x: auto; }
[class*="st-key-pl_"] pre, [class*="st-key-pl_"] pre code, [class*="st-key-pl_"] [data-testid="stCode"] * { font-size: .7rem !important; white-space: pre; line-height: 1.3 !important; font-weight: 700 !important; }
.st-key-pl_cabecera [data-testid="stHorizontalBlock"] { flex-wrap: nowrap !important; }
.st-key-pl_cabecera [data-testid="stColumn"]:first-child { flex: 0 0 2rem !important; min-width: 2rem !important; }
.st-key-pl_cabecera [data-testid="stColumn"]:nth-child(2) { flex: 0 0 5.4rem !important; width: 5.4rem !important; }
.st-key-pl_cabecera [data-testid="stColumn"]:nth-child(3) { flex: 0 0 7.2rem !important; width: 7.2rem !important; }
.st-key-pl_cabecera [data-testid="stColumn"]:nth-child(4) { flex: 1 1 auto !important; }
.st-key-pl_cabecera p { white-space: nowrap; font-size: .72rem !important; }
[class*="st-key-pl_"] [data-testid="stHorizontalBlock"] { flex-wrap: nowrap !important; align-items: center; gap: .4rem !important; }
[class*="st-key-pl_"] [data-testid="stColumn"]:first-child { flex: 0 0 2rem !important; min-width: 2rem !important; width: 2rem !important; }
[class*="st-key-pl_"] { padding: .35rem .5rem !important; gap: .2rem !important; }
.st-key-pl_barra { position: fixed !important; bottom: var(--pl-abajo, 0px); left: 0; right: 0; z-index: 1000; padding: .5rem .8rem;
  background: rgba(255, 241, 224, .97); box-shadow: 0 -2px 8px rgba(0,0,0,.18); }
.st-key-pl_barra > div { max-width: 720px; margin: 0 auto; }
.block-container { padding-bottom: 6rem !important; }
[class*="st-key-pl_"] [data-testid="stColumn"]:last-child p { font-size: .85rem; margin: 0; }
[class*="st-key-pl_"] [data-testid="stColumn"]:nth-child(2) { flex: 0 0 5.4rem !important; width: 5.4rem !important; }
[class*="st-key-pl_"] [data-testid="stColumn"]:nth-child(3) { flex: 0 0 7.2rem !important; width: 7.2rem !important; }
[class*="st-key-pl_"] [data-testid="stColumn"]:nth-child(4) { flex: 1 1 auto !important; }
[class*="st-key-pl_"] [data-testid="stColumn"] p { font-size: .8rem; margin: 0; line-height: 1.25; }
[data-testid="stCaptionContainer"], [data-testid="stRadio"] label { font-weight: 700; }
/* Fijo arriba al desplazar: el total, "¿Quién sos?" y los títulos de las columnas (Edu, 19/12/2026) */
:has(> .st-key-pl_fijo) { position: sticky; top: 3.5rem; z-index: 60; background: #FFF3E0; }
.st-key-pl_fijo { background: #FFF3E0; padding: .3rem .3rem .2rem !important; box-shadow: 0 4px 8px -6px rgba(0,0,0,.35); }
.pl-total { display: flex; align-items: baseline; gap: .6rem; }
.pl-total b { font-size: 3.4rem; line-height: 1; color: #BF360C; font-weight: 900; }
.pl-total span { font-size: .95rem; font-weight: 800; color: #5D4037; line-height: 1.2; }
[class*="st-key-pl_grupo_"] summary p { font-size: 1.05rem; font-weight: 800; }
[class*="st-key-pl_grupo_"] [data-testid="stExpanderDetails"] { padding: .2rem .1rem !important; }
[class*="st-key-pl_grupo_"] [data-testid="stColumn"]:last-child p { white-space: nowrap; font-size: .8rem; }
[class*="st-key-pl_grupo_"] [class*="st-key-pl_"] { padding: .25rem .3rem !important; }
/* 📷 Cámara y 🖼️ Galería para cargar códigos nuevos (mismo aspecto que en Trazabilidad) */
.st-key-pl_cargar [data-testid="stFileUploaderDropzoneInstructions"], .st-key-pl_cargar [data-testid="stFileChip"],
.st-key-pl_cargar [data-testid="stFileChips"] > div:not(:has(button[aria-label="Add files"])) { display: none !important; }
.st-key-pl_cargar section { padding: 0; background: transparent; border: none; display: block; }
.st-key-pl_cargar section > span, .st-key-pl_cargar [data-testid="stFileChips"], .st-key-pl_cargar [data-testid="stFileChips"] > *,
.st-key-pl_cargar section button { display: block; width: 100%; max-width: none; }
.st-key-pl_cargar section button { min-height: 4rem; font-size: 0 !important; border-radius: .75rem; border: 1px solid rgba(49,51,63,.25); }
.st-key-pl_cargar section button * { display: none !important; }
.st-key-pl_camara section button { background: #c62f3f; border-color: #c62f3f; }
.st-key-pl_camara section button::before { content: "📷 Agregar N° de Trazabilidad"; font-size: 1rem; color: #fff; white-space: normal; text-align: center; line-height: 1.2; }
.st-key-pl_galeria section button { background: #fff; }
.st-key-pl_galeria section button::before { content: "🖼️ Subir N° de Trazabilidad"; font-size: 1rem; color: #31333f; white-space: normal; text-align: center; line-height: 1.2; }
.st-key-pl_cargar [data-testid="stHorizontalBlock"] { flex-wrap: nowrap !important; gap: .5rem; }
.st-key-pl_cargar [data-testid="stColumn"] { flex: 1 1 0 !important; min-width: 0 !important; width: auto !important; }
.st-key-pl_camara, .st-key-pl_galeria, .st-key-pl_cargar [data-testid="stFileUploader"] { width: 100% !important; }
</style>"""

# Barra de avance a la derecha (Edu, 19/12/2026): muestra cuánto se bajó o subió de la planilla; al tocarla o arrastrarla
# salta a ese lugar.
_BARRA_AVANCE = """<script>
const doc = window.parent.document, w = window.parent;
const area = () => doc.querySelector('[data-testid="stMain"]') || doc.scrollingElement;
let pista = doc.getElementById('pl-avance');
if (!pista) {
  pista = doc.createElement('div'); pista.id = 'pl-avance';
  pista.style.cssText = 'position:fixed;right:3px;top:5.5rem;bottom:6rem;width:12px;border-radius:8px;background:rgba(93,64,55,.18);z-index:99999;touch-action:none';
  const pulgar = doc.createElement('div'); pulgar.id = 'pl-pulgar';
  pulgar.style.cssText = 'position:absolute;left:0;right:0;top:0;height:40px;border-radius:8px;background:#BF360C;box-shadow:0 1px 4px rgba(0,0,0,.35)';
  const tag = doc.createElement('div'); tag.id = 'pl-pct';
  tag.style.cssText = 'position:absolute;right:16px;top:0;font:800 12px monospace;color:#fff;background:#BF360C;border-radius:6px;padding:1px 5px';
  pulgar.appendChild(tag); pista.appendChild(pulgar); doc.body.appendChild(pista);
  const ir = (e) => { const a = area(), r = pista.getBoundingClientRect(), f = Math.min(1, Math.max(0, (e.clientY - r.top) / r.height));
    a.scrollTo({top: f * (a.scrollHeight - a.clientHeight)}); };
  pista.addEventListener('pointerdown', (e) => { ir(e); pista.setPointerCapture(e.pointerId); pista.onpointermove = ir; });
  pista.addEventListener('pointerup', () => { pista.onpointermove = null; });
}
function poner() {
  const a = area(), p = doc.getElementById('pl-pulgar'), t = doc.getElementById('pl-pct'), pi = doc.getElementById('pl-avance');
  if (!a || !p) return;
  const total = a.scrollHeight - a.clientHeight, f = total > 0 ? a.scrollTop / total : 0;
  const alto = Math.max(30, pi.clientHeight * Math.min(1, a.clientHeight / a.scrollHeight));
  p.style.height = alto + 'px'; p.style.top = (f * (pi.clientHeight - alto)) + 'px';
  t.textContent = Math.round(f * 100) + '%';
  pi.style.display = total > 40 ? 'block' : 'none';
}
if (w.__pl_avance) clearInterval(w.__pl_avance);
w.__pl_avance = setInterval(poner, 250);
</script>"""

_CAMARA_TRASERA = """<script>
const d = window.parent.document;
function aj() { d.querySelectorAll('.st-key-pl_camara input[type=file]').forEach(i => {
  if (i.getAttribute('capture') !== 'environment') i.setAttribute('capture', 'environment'); i.setAttribute('accept', 'image/*'); }); }
aj(); new MutationObserver(aj).observe(d.body, {childList: true, subtree: true});
</script>"""


def _quien() -> str | None:
    """Quién es: la persona de la sesión (si ya entró), o la de la ficha de la compu; si no, la que elija."""
    persona = st.session_state.get("persona_activa")
    if persona not in QUIENES:
        try:
            ficha = st.context.cookies.get("trz_ficha")
            if perfiles.leer_ficha(ficha, st.secrets.to_dict()):
                persona = perfiles.persona_de_ficha(ficha)
        except Exception:
            persona = None
    return persona if persona in QUIENES else st.session_state.get("pl_quien")


def _fecha(texto: str) -> str:
    """Fecha en que se sacó la foto, sin hora ni año (dd/mm; entra en el celu). Vacía: un guion."""
    dia = str(texto or "").strip().split(" ")[0]
    partes = dia.split("/")
    if len(partes) == 3:
        dia = f"{partes[0]}/{partes[1]}"
    return dia or "—"


def _quien_subio(usuario: str) -> str:
    """Primer nombre de quien subió el registro (entra en el celu)."""
    return (str(usuario or "").strip().split(" ")[0]) or "—"


def _guardar(claves: list[tuple[str, str]]) -> None:
    quien = _quien()
    registro.marcar_revisados(claves, quien)
    registro.archivar_revisados()
    for k in [k for k in st.session_state if str(k).startswith("pl_t_")]:
        st.session_state.pop(k, None)
    st.session_state["pl_aviso"] = f"✅ Listo: {len(claves)} guardado(s) en Archivados."


def _archivados() -> None:
    """Ver archivados, sin clave (Edu, 19/12/2026: nada pide clave para ingresar)."""
    with st.expander("📦 Ver archivados"):
        meses = registro.meses_archivados()
        if not meses:
            st.caption("Todavía no hay archivados.")
            return
        mes = st.selectbox("Mes", meses, key="pl_mes")
        df = registro.leer_mes(mes)
        df = df.sort_values("revisado_el", ascending=False)
        st.caption(f"{len(df)} archivado(s)")
        st.dataframe(df[["serie", "gtin", "revisado_por", "revisado_el"]].rename(
            columns={"serie": "N° de serie", "gtin": "GTIN", "revisado_por": "Revisó", "revisado_el": "Cuándo"}),
            hide_index=True, use_container_width=True)


def _leer_fotos(archivos: list, quien: str | None) -> None:
    """Códigos nuevos desde la cámara o la galería (como en Trazabilidad): lo que se lee bien se guarda solo; lo repetido
    se descarta y avisa; lo que no se pudo leer pide otra foto. Quedan pendientes para revisar."""
    from lector.calidad import ESTADO_OK, ESTADO_OTRA_FOTO, estado, medir
    from lector.gs1 import gtin_es_valido
    from lector.imagen import abrir, analizar, fecha_de_la_foto

    guardadas = repetidas = ilegibles = 0
    for f in archivos:
        try:
            img = abrir(io.BytesIO(f.getvalue()))
            fecha, origen = fecha_de_la_foto(img, f.name)
            if fecha is None:
                fecha, origen = registro.ahora(), "fecha de carga (la foto no traía fecha)"
            calidad = medir(img)
            lecturas = analizar(img)
        except Exception:
            ilegibles += 1
            continue
        if not lecturas:
            ilegibles += 1
        for lectura in lecturas:
            est, motivos = estado(lectura, calidad)
            d = lectura.como_dict()
            gtin, serie = str(d.get("gtin") or "").strip().upper(), str(d.get("serie") or "").strip().upper()
            if est == ESTADO_OTRA_FOTO or not serie or not gtin_es_valido(gtin):
                ilegibles += 1
                continue
            if registro.buscar(gtin, serie):
                repetidas += 1
                continue
            registro.guardar([dict(gtin=gtin, serie=serie, lote=str(d.get("lote") or "").upper(),
                                   vencimiento=d.get("vencimiento") or "", elaboracion=d.get("elaboracion") or "",
                                   fecha_foto=fecha.strftime(registro.FORMATO_FECHA), origen_fecha_foto=origen,
                                   usuario=quien or "Planilla", rol="Farmacéutica", sucursal="Mitre",
                                   archivo_foto=f.name, fuente=d.get("fuente") or "",
                                   estado="Leído del DataMatrix" if est == ESTADO_OK else "Revisado por el usuario",
                                   gtin_valido=True, avisos=" · ".join(motivos))])
            guardadas += 1
    partes = []
    if guardadas:
        partes.append(f"✅ Se guardaron {guardadas} código(s) nuevo(s).")
    if repetidas:
        partes.append(f"♻️ {repetidas} ya estaba(n) cargado(s): se descartó.")
    if ilegibles:
        partes.append(f"📷 {ilegibles} no se pudo leer: sacá otra foto, de cerca, derecha y con buena luz.")
    st.session_state["pl_aviso"] = "  \n".join(partes) or "No se encontró ningún código en la foto."
    st.session_state["pl_ronda"] = st.session_state.get("pl_ronda", 0) + 1  # vacía las fotos cargadas


def _cargar_codigos(quien: str | None) -> None:
    """📷 Cámara y 🖼️ Galería, justo debajo de Guardar (Edu, 19/12/2026)."""
    ronda = st.session_state.get("pl_ronda", 0)
    tipos = ["jpg", "jpeg", "png", "webp", "heic", "heif"]
    with st.container(key="pl_cargar"):
        c_cam, c_gal = st.columns(2)
        with c_cam, st.container(key="pl_camara"):
            de_camara = st.file_uploader("Cámara", type=tipos, accept_multiple_files=True, key=f"pl_cam_{ronda}",
                                         label_visibility="collapsed")
        with c_gal, st.container(key="pl_galeria"):
            de_galeria = st.file_uploader("Galería", type=tipos, accept_multiple_files=True, key=f"pl_gal_{ronda}",
                                          label_visibility="collapsed")
    components.html(_CAMARA_TRASERA, height=0)
    archivos = list(de_camara or []) + list(de_galeria or [])
    if archivos:
        with st.spinner("Leyendo las fotos…"):
            _leer_fotos(archivos, quien)
        st.rerun()


def mostrar() -> None:
    import links_propios
    links_propios.aplicar("planilla")  # fondo naranja suave y letra de máquina (Edu, 18/12/2026)
    st.markdown(ESTILO, unsafe_allow_html=True)
    components.html(_BARRA_AVANCE, height=0)
    st.markdown("## 📝 Trazabilidad para revisar")
    aviso = st.session_state.pop("pl_aviso", None)
    if aviso:
        st.success(aviso)
    quien = _quien()
    try:
        pendientes = registro.leer().query("revisado_por == ''")
    except Exception:
        st.error("⏳ La planilla de Google está ocupada. Esperá unos segundos y tocá 🔄.")
        st.button("🔄 Actualizar")
        pendientes = None
    if pendientes is not None:
        pendientes = pendientes.sort_values("fecha_registro", ascending=False)
        if pendientes.empty:
            st.success("🎉 No hay nada para revisar.")
        else:
            tildados = []
            with st.container(key="pl_fijo"):  # fijo arriba al desplazar: total, ¿Quién sos? y títulos de columnas
                st.markdown(f'<div class="pl-total"><b>{len(pendientes)}</b><span>para revisar · tocá un número para '
                            'copiarlo y tildá ✓ al terminar</span></div>', unsafe_allow_html=True)
                if quien and st.session_state.get("pl_quien") is None:
                    st.caption(f"👤 Sos **{quien}**")
                else:
                    st.radio("¿Quién sos?", QUIENES, horizontal=True, index=None, key="pl_quien")
                    quien = _quien()
                with st.container(key="pl_cabecera"):
                    h1, h2, h3, h4 = st.columns([1, 10, 14, 6], vertical_alignment="center")
                    h1.markdown(":green[**✓**]")
                    h2.markdown("**N° de serie**")
                    h3.markdown("**GTIN**")
                    h4.markdown("**Fecha · Subió**")
            filas = list(pendientes.itertuples())
            for g in range(0, len(filas), POR_GRUPO):  # desplegables de a 10: 1 a 10, 11 a 20…
                with st.expander(f"📝 {g + 1} a {min(g + POR_GRUPO, len(filas))}", expanded=(g == 0), key=f"pl_grupo_{g}"):
                    for i, r in enumerate(filas[g:g + POR_GRUPO], start=g):
                        with st.container(border=True, key=f"pl_{i}"):
                            c1, c2, c3, c4 = st.columns([1, 10, 14, 6], vertical_alignment="center")
                            if c1.checkbox("✔", key=f"pl_t_{i}_{r.gtin}_{r.serie}", label_visibility="collapsed"):
                                tildados.append((r.gtin, r.serie))
                            c2.code(r.serie or "—", language=None)
                            c3.code(r.gtin or "—", language=None)
                            c4.markdown(f"**{_fecha(r.fecha_foto)}**  \n**{_quien_subio(r.usuario)}**")
            with st.container(key="pl_barra"):  # pegado abajo: acompaña al deslizar (Edu, 18/12/2026)
                st.button(f"💾 Guardar los tildados ({len(tildados)})", type="primary", use_container_width=True,
                          disabled=not tildados or not quien, on_click=_guardar,
                          args=(tildados,), key="pl_guardar")
            if tildados and not quien:
                st.caption("☝️ Elegí quién sos para poder guardar.")
        _cargar_codigos(quien)
        st.button("🔄 Actualizar", key="pl_act")
    _archivados()
