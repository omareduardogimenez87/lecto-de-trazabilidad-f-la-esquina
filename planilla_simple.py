"""📋 Planilla simple para las farmacéuticas (pedido de Edu, 18/12/2026).

Link propio: la misma app con ?planilla-trazabilidad. Abre directo, sin contraseña, y muestra la lista de trazabilidad
pendiente (A Registrar): tocar el N° de serie lo copia, tildar y guardar lo pasa a Archivados.

19/12/2026 (Edu): nada pide clave (tampoco Archivados); el total de pendientes va bien grande; los pendientes se abren
de a 10; el total, "¿Quién sos?" y los títulos de columnas quedan fijos al desplazar; hay una barra de avance a la
derecha y, debajo de Guardar, 📷 Cámara y 🖼️ Galería para cargar códigos nuevos. El Asistente va fijo abajo (lo arma app.py).

19/12/2026 (Edu, 2.ª vuelta): "¿Quién sos?" es obligatorio y lleva el avatar de cada una (sin elegir no se activa nada: ni
tildar, ni guardar, ni cargar fotos); letras más grandes y en negrita; los pendientes se abren de a 5 y, al abrir otro
grupo, lo tildado se guarda solo y pasa a Archivados; 📷 Agregar / 🖼️ Subir N° de Trazabilidad van abajo, junto a
"Ver archivados". El mismo formato sirve para ?mostrador, con Silvia y Yessi (sin contraseña).
"""

from __future__ import annotations

import io

import streamlit as st
import streamlit.components.v1 as components

import perfiles

from lector import registro

QUIENES = ["Fernanda", "Claudia"]
# ?mostrador (Edu, 19/12/2026; Omar y las farmacéuticas se suman el 26/12/2026). Fernanda y Claudia ven acá su planilla completa.
QUIENES_MOSTRADOR = ["Silvia", "Yessi", "Heber", "Fernanda", "Claudia", "Omar"]
APP_PRINCIPAL = "https://trazabilidad-mitre.streamlit.app/"
POR_GRUPO = 5  # los pendientes se abren de a 5 (Edu, 19/12/2026)


def quienes() -> list[str]:
    import links_propios
    if links_propios.activo(links_propios.MOSTRADOR):
        import otros_temporales  # los nombres temporales de la semana (Edu, 26/12/2026)
        return QUIENES_MOSTRADOR + otros_temporales.nombres()
    return QUIENES

ESTILO = """<style>
.block-container { max-width: 720px; padding-top: 1.2rem; padding-right: 1.6rem !important; }
[class*="st-key-pl_"] [data-testid="stColumn"]:not(:first-child) { min-width: 0 !important; flex: 1 1 0 !important; width: auto !important; }
[class*="st-key-pl_"] pre { padding: .3rem .35rem !important; margin: 0 !important; font-size: .7rem; overflow-x: auto; }
[class*="st-key-pl_"] pre, [class*="st-key-pl_"] pre code, [class*="st-key-pl_"] [data-testid="stCode"] * { font-size: .7rem !important; white-space: pre; line-height: 1.3 !important; font-weight: 700 !important; }
.st-key-pl_cabecera [data-testid="stHorizontalBlock"] { flex-wrap: nowrap !important; }
.st-key-pl_cabecera [data-testid="stColumn"]:first-child { flex: 0 0 2rem !important; min-width: 2rem !important; }
.st-key-pl_cabecera [data-testid="stColumn"]:nth-child(2) { flex: 0 0 5.4rem !important; width: 5.4rem !important; }
.st-key-pl_cabecera [data-testid="stColumn"]:nth-child(3) { flex: 0 0 6.7rem !important; width: 6.7rem !important; }
.st-key-pl_cabecera [data-testid="stColumn"]:nth-child(4) { flex: 1 1 auto !important; }
.st-key-pl_cabecera p { white-space: nowrap; font-size: .8rem !important; font-weight: 900 !important; color: #5D4037; line-height: 1.1 !important; }
[class*="st-key-pl_"] [data-testid="stHorizontalBlock"] { flex-wrap: nowrap !important; align-items: center; gap: .3rem !important; }
[class*="st-key-pl_"] [data-testid="stColumn"]:first-child { flex: 0 0 2rem !important; min-width: 2rem !important; width: 2rem !important; }
[class*="st-key-pl_"] { padding: .35rem .5rem !important; gap: .2rem !important; }
.st-key-pl_barra { position: fixed !important; bottom: var(--pl-abajo, 0px); left: 0; right: 0; z-index: 1000; padding: .5rem .8rem;
  background: rgba(255, 241, 224, .97); box-shadow: 0 -2px 8px rgba(0,0,0,.18); }
.st-key-pl_barra > div { max-width: 720px; margin: 0 auto; }
.block-container { padding-bottom: 6rem !important; }
[class*="st-key-pl_"] [data-testid="stColumn"]:last-child p { font-size: .85rem; font-weight: 800; margin: 0; }
[class*="st-key-pl_"] [data-testid="stColumn"]:nth-child(2) { flex: 0 0 5.4rem !important; width: 5.4rem !important; }
[class*="st-key-pl_"] [data-testid="stColumn"]:nth-child(3) { flex: 0 0 6.7rem !important; width: 6.7rem !important; }
[class*="st-key-pl_"] [data-testid="stColumn"]:nth-child(4) { flex: 1 1 auto !important; }
[class*="st-key-pl_"] [data-testid="stColumn"] p { font-size: .8rem; margin: 0; line-height: 1.25; }
[class*="st-key-pl_"] [data-testid="stColumn"]:last-child p { font-size: .85rem; font-weight: 800; }
[data-testid="stCaptionContainer"], [data-testid="stRadio"] label { font-weight: 700; }
/* Fijo arriba al desplazar: el total, "¿Quién sos?" y los títulos de las columnas (Edu, 19/12/2026) */
:has(> .st-key-pl_fijo) { position: sticky; top: 3.5rem; z-index: 60; background: #FFF3E0; }
.st-key-pl_fijo { background: #FFF3E0; padding: .3rem .3rem .2rem !important; box-shadow: 0 4px 8px -6px rgba(0,0,0,.35); }
/* El número grande y su texto, alineados (Edu, 19/12/2026): el texto queda al lado, centrado, sin pisar "¿Quién sos?" */
.pl-total { display: flex; align-items: center; gap: .7rem; margin: 0 0 .5rem; }
.pl-total b { font-size: 3.4rem; line-height: 1; color: #BF360C; font-weight: 900; flex: 0 0 auto; }
.pl-total span { font-size: 1.05rem; font-weight: 800; color: #5D4037; line-height: 1.25; flex: 1 1 auto; }
/* ¿Quién sos? con los dibujos, grande y en negrita */
.st-key-quien_pl_quien { margin: 0 0 .4rem; }
.st-key-quien_pl_quien strong { font-size: 1.2rem; font-weight: 900; color: #5D4037; }
.st-key-quien_pl_quien [data-testid="stWidgetLabel"] { display: none; }
.st-key-quien_pl_quien [data-testid="stElementContainer"] { margin: 0 !important; }
.st-key-quien_pl_quien button p { font-size: .85rem !important; font-weight: 900 !important; letter-spacing: 0 !important; }
.st-key-quien_pl_quien button { min-height: 2.7rem; }
.st-key-quien_pl_quien button p::before { width: 1.7em !important; height: 1.7em !important; margin-right: .25em !important; }
.st-key-quien_pl_quien [data-testid="stButtonGroup"] > div:last-child { justify-content: flex-start !important; gap: .4rem; flex-wrap: wrap !important; }
.st-key-quien_pl_quien button { padding-left: .3rem !important; padding-right: .5rem !important; }
.pl-elegir { color: #B71C1C; font-weight: 900; font-size: 1.05rem; margin: .2rem 0; }
/* Grupos de a 5: un botón por grupo; el abierto muestra sus filas debajo */
[class*="st-key-grp_btn_"] button { justify-content: flex-start; background: #FFF8EE; border: 1px solid rgba(93,64,55,.35); min-height: 3rem; }
[class*="st-key-grp_btn_"] button p { font-size: 1.1rem; font-weight: 900; }
[class*="st-key-grp_btn_ab_"] button { background: #FFE0B2; border: 2px solid #BF360C; }
/* 📷 Cámara y 🖼️ Galería para cargar códigos nuevos (mismo aspecto que en Trazabilidad) */
.st-key-cargar_fotos [data-testid="stFileUploaderDropzoneInstructions"], .st-key-cargar_fotos [data-testid="stFileChip"],
.st-key-cargar_fotos [data-testid="stFileChips"] > div:not(:has(button[aria-label="Add files"])) { display: none !important; }
.st-key-cargar_fotos section { padding: 0; background: transparent; border: none; display: block; }
.st-key-cargar_fotos section > span, .st-key-cargar_fotos [data-testid="stFileChips"], .st-key-cargar_fotos [data-testid="stFileChips"] > *,
.st-key-cargar_fotos section button { display: block; width: 100%; max-width: none; }
.st-key-cargar_fotos section button { min-height: 4rem; font-size: 0 !important; border-radius: .75rem; border: 1px solid rgba(49,51,63,.25); }
.st-key-cargar_fotos section button * { display: none !important; }
.st-key-cargar_camara section button { background: #c62f3f; border-color: #c62f3f; }
.st-key-cargar_camara section button::before { content: "📷 Sacar foto a trazabilidad"; font-size: 1rem; color: #fff; white-space: normal; text-align: center; line-height: 1.2; }
.st-key-cargar_galeria section button { background: #fff; }
/* Sin elegir quién sos los botones quedan apagados, pero con letra bien legible (Edu, 19/12/2026) */
.st-key-cargar_camara section button:disabled { background: #8E2431; border-color: #8E2431; opacity: .75; }
.st-key-cargar_camara section button:disabled::before, .st-key-cargar_camara section button::before { color: #fff !important; font-weight: 800; }
.st-key-cargar_galeria section button:disabled { opacity: .75; }
.st-key-cargar_galeria section button::before { font-weight: 800; color: #31333f !important; }
.st-key-cargar_galeria section button::before { content: "🖼️ Subir N° de Trazabilidad"; font-size: 1rem; color: #31333f; white-space: normal; text-align: center; line-height: 1.2; }
.st-key-cargar_fotos [data-testid="stHorizontalBlock"] { flex-wrap: nowrap !important; gap: .5rem; }
.st-key-cargar_fotos [data-testid="stColumn"] { flex: 1 1 0 !important; min-width: 0 !important; width: auto !important; }
.st-key-cargar_camara, .st-key-cargar_galeria, .st-key-cargar_fotos [data-testid="stFileUploader"] { width: 100% !important; }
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
function aj() { d.querySelectorAll('.st-key-cargar_camara input[type=file]').forEach(i => {
  if (i.getAttribute('capture') !== 'environment') i.setAttribute('capture', 'environment'); i.setAttribute('accept', 'image/*'); }); }
aj(); new MutationObserver(aj).observe(d.body, {childList: true, subtree: true});
</script>"""


def _usuarios() -> dict[str, dict]:
    """Las personas que pueden usar esta planilla, con su dibujo (usuarios.json)."""
    import quien_sos
    todos = quien_sos.cargar_usuarios()
    usuarios = {n: todos[n] for n in quienes() if n in todos}
    import links_propios
    if links_propios.activo(links_propios.MOSTRADOR):  # "Otro" y los temporales de la semana (Edu, 26/12/2026)
        import otros_temporales
        usuarios.update(otros_temporales.usuarios_extra())
    return usuarios


def formulario_otro() -> None:
    """Si se tocó "Otro" (solo en ?mostrador), pide el nombre (otros_temporales)."""
    import links_propios
    if links_propios.activo(links_propios.MOSTRADOR):
        import otros_temporales
        otros_temporales.formulario(tuple(QUIENES_MOSTRADOR))


def _de_la_sesion() -> str | None:
    """La persona que ya entró (sesión) o la de la ficha de la compu; si no, None."""
    persona = st.session_state.get("persona_activa")
    if persona not in quienes():
        try:
            ficha = st.context.cookies.get("trz_ficha")
            if perfiles.leer_ficha(ficha, st.secrets.to_dict()):
                persona = perfiles.persona_de_ficha(ficha)
        except Exception:
            persona = None
    return persona if persona in quienes() else None


def quien_actual() -> str | None:
    """Quién es: la persona que se eligió acá, o la de la sesión; si no, nadie (hay que elegir)."""
    elegida = st.session_state.get("pl_quien")
    return elegida if elegida in quienes() else _de_la_sesion()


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
    quien = quien_actual()
    registro.marcar_revisados(claves, quien)
    registro.archivar_revisados()
    for k in [k for k in st.session_state if str(k).startswith("pl_t_")]:
        st.session_state.pop(k, None)
    st.session_state["pl_aviso"] = f"✅ Listo: {len(claves)} guardado(s) en Archivados."


def _cambiar_grupo(n_grupo: int) -> None:
    """Al abrir otro grupo, lo que quedó tildado se guarda solo y pasa a Archivados (Edu, 19/12/2026). Tocar el grupo
    que ya está abierto lo cierra (y también guarda lo tildado)."""
    mapa = st.session_state.get("pl_mapa", {})
    marcados = [par for k, par in mapa.items() if st.session_state.get(k)]
    if marcados and quien_actual():
        _guardar(marcados)
    st.session_state["pl_abierto"] = -1 if st.session_state.get("pl_abierto") == n_grupo else n_grupo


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
    """📷 Agregar y 🖼️ Subir N° de Trazabilidad, abajo, junto a Ver archivados (Edu, 19/12/2026)."""
    ronda = st.session_state.get("pl_ronda", 0)
    tipos = ["jpg", "jpeg", "png", "webp", "heic", "heif"]
    with st.container(key="cargar_fotos"):
        c_cam, c_gal = st.columns(2)
        with c_cam, st.container(key="cargar_camara"):
            de_camara = st.file_uploader("Cámara", type=tipos, accept_multiple_files=True, key=f"pl_cam_{ronda}",
                                         label_visibility="collapsed", disabled=not quien)
        with c_gal, st.container(key="cargar_galeria"):
            de_galeria = st.file_uploader("Galería", type=tipos, accept_multiple_files=True, key=f"pl_gal_{ronda}",
                                          label_visibility="collapsed", disabled=not quien)
    components.html(_CAMARA_TRASERA, height=0)
    archivos = list(de_camara or []) + list(de_galeria or [])
    if archivos:
        with st.spinner("Leyendo las fotos…"):
            _leer_fotos(archivos, quien)
        st.rerun()


def _preguntar_quien() -> str | None:
    """¿Quién sos? con el dibujo de cada una: obligatorio, sin elegir no se activa nada (Edu, 19/12/2026)."""
    import quien_sos

    usuarios = _usuarios()
    previa = _de_la_sesion()
    if previa in usuarios and st.session_state.get("pl_quien") not in usuarios:
        quien_sos._poner(usuarios, "pl_quien", previa)  # ya había entrado: queda elegida
    elegida = quien_actual()
    if elegida in usuarios:
        # Edu, 19/12/2026: ya elegida, los dibujos se pliegan en una tarjeta; al tocarla: ✏️ y 🔄 Cambiar de usuario.
        quien_sos.fila_de_avatares(elegida, usuarios, "pl_quien", "_pl", en_secciones=False, compacta=True,
                                   etiqueta=f"✅ Sos **{quien_sos.sos(elegida, usuarios)}**")
    else:
        quien_sos.botones(usuarios, "pl_quien", titulo="¿Quién sos? Tocá tu nombre")
        formulario_otro()
    return quien_actual()


def _mostrar_mostrador() -> None:
    """?mostrador (Edu, 19/12/2026): Silvia y Yessi solo eligen quién son y cargan códigos con 📷 / 🖼️. Nada de lo que
    es exclusivo de las farmacéuticas: ni la lista de pendientes, ni series y GTIN, ni Archivados."""
    st.markdown("## 📝 Trazabilidad")
    aviso = st.session_state.pop("pl_aviso", None)
    if aviso:
        st.success(aviso)
    with st.container(key="pl_fijo"):
        quien = _preguntar_quien()
        if not quien:
            st.markdown('<div class="pl-elegir">☝️ Primero tocá tu nombre para empezar</div>', unsafe_allow_html=True)
    _cargar_codigos(quien)


def mostrar() -> None:
    import links_propios
    links_propios.aplicar("planilla")  # fondo naranja suave y letra de máquina (Edu, 18/12/2026)
    st.markdown(ESTILO, unsafe_allow_html=True)
    # Edu, 26/12/2026: en ?mostrador, Fernanda y Claudia ven su planilla completa; el resto, solo cargar códigos.
    if links_propios.activo(links_propios.MOSTRADOR) and quien_actual() not in QUIENES:
        _mostrar_mostrador()
        return
    components.html(_BARRA_AVANCE, height=0)
    st.markdown("## 📝 Trazabilidad para revisar")
    aviso = st.session_state.pop("pl_aviso", None)
    if aviso:
        st.success(aviso)
    quien = quien_actual()
    try:
        pendientes = registro.leer().query("revisado_por == ''")
    except Exception:
        st.error("⏳ La planilla de Google está ocupada. Esperá unos segundos y tocá 🔄.")
        st.button("🔄 Actualizar")
        _cargar_codigos(quien)
        pendientes = None
    if pendientes is not None:
        pendientes = pendientes.sort_values("fecha_registro", ascending=False)
        if pendientes.empty:
            with st.container(key="pl_fijo"):
                quien = _preguntar_quien()
            _cargar_codigos(quien)  # Edu, 26/12/2026: 📷 Cámara y 🖼️ Galería arriba, no perdidos abajo
            st.success("🎉 No hay nada para revisar.")
        else:
            tildados = []
            with st.container(key="pl_fijo"):  # fijo arriba al desplazar: total, ¿Quién sos? y títulos de columnas
                st.markdown(f'<div class="pl-total"><b>{len(pendientes)}</b><span>para revisar · tocá un número para '
                            'copiarlo y tildá ✓ al terminar</span></div>', unsafe_allow_html=True)
                quien = _preguntar_quien()
                if not quien:
                    st.markdown('<div class="pl-elegir">☝️ Primero tocá tu nombre para empezar</div>', unsafe_allow_html=True)
                with st.container(key="pl_cabecera"):
                    h1, h2, h3, h4 = st.columns([1, 10, 14, 6], vertical_alignment="center")
                    h1.markdown(":green[**✓**]")
                    h2.markdown("**N° de serie**")
                    h3.markdown("**GTIN**")
                    h4.markdown("**Fecha**  \n**Subió**")
            _cargar_codigos(quien)  # Edu, 26/12/2026: 📷 Cámara y 🖼️ Galería arriba, antes de la lista
            filas = list(pendientes.itertuples())
            ultimo = (len(filas) - 1) // POR_GRUPO
            abierto = st.session_state.get("pl_abierto", 0)  # número de grupo abierto (-1: todos cerrados)
            grupo_abierto = min(abierto, ultimo) if abierto >= 0 else None
            mapa = {}
            for g in range(0, len(filas), POR_GRUPO):  # de a 5: 1 a 5, 6 a 10…
                n_grupo = g // POR_GRUPO
                esta = n_grupo == grupo_abierto
                etiqueta = f"{g + 1} a {min(g + POR_GRUPO, len(filas))}"
                st.button(etiqueta, key=f"grp_btn_{'ab_' if esta else ''}{n_grupo}", disabled=not quien,
                          icon=":material/expand_more:" if esta else ":material/chevron_right:",
                          on_click=_cambiar_grupo, args=(n_grupo,), width="stretch")
                if not esta:
                    continue
                for i, r in enumerate(filas[g:g + POR_GRUPO], start=g):
                    with st.container(border=True, key=f"pl_{i}"):
                        c1, c2, c3, c4 = st.columns([1, 10, 14, 6], vertical_alignment="center")
                        clave = f"pl_t_{i}_{r.gtin}_{r.serie}"
                        mapa[clave] = (r.gtin, r.serie)
                        if c1.checkbox("✔", key=clave, label_visibility="collapsed", disabled=not quien):
                            tildados.append((r.gtin, r.serie))
                        c2.code(r.serie or "—", language=None)
                        c3.code(r.gtin or "—", language=None)
                        c4.markdown(f"**{_fecha(r.fecha_foto)}**  \n**{_quien_subio(r.usuario)}**")
            st.session_state["pl_mapa"] = mapa
            with st.container(key="pl_barra"):  # pegado abajo: acompaña al deslizar (Edu, 18/12/2026)
                st.button(f"💾 Guardar los tildados ({len(tildados)})", type="primary", use_container_width=True,
                          disabled=not tildados or not quien, on_click=_guardar,
                          args=(tildados,), key="pl_guardar")
        st.button("🔄 Actualizar", key="pl_act")
    _archivados()
