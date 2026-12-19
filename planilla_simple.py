"""📋 Planilla simple para las farmacéuticas (pedido de Edu, 18/12/2026).

Link propio: la misma app con ?planilla (como ?seccion=precios). Abre directo, sin contraseña, y muestra SOLO la
lista de trazabilidad pendiente (A Registrar): tocar el N° de serie lo copia, tildar y guardar lo pasa a Archivados.
Edu decidió que la lista pendiente queda abierta (el link solo lo tienen ellas). Ver Archivados pide una clave
(Secret `clave_archivados`; Edu la carga, no va en el código). Abajo, un botón lleva a la app principal.
"""

from __future__ import annotations

import streamlit as st

import perfiles

from lector import registro

QUIENES = ["Fernanda", "Claudia"]
APP_PRINCIPAL = "https://trazabilidad-mitre.streamlit.app/"

ESTILO = """<style>
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"] { display: none; }
.block-container { max-width: 720px; padding-top: 1.2rem; }
[class*="st-key-pl_"] [data-testid="stColumn"]:not(:first-child) { min-width: 0 !important; flex: 1 1 0 !important; width: auto !important; }
[class*="st-key-pl_"] pre { padding: .3rem .35rem !important; margin: 0 !important; font-size: .7rem; overflow-x: auto; }
[class*="st-key-pl_"] pre, [class*="st-key-pl_"] pre code, [class*="st-key-pl_"] [data-testid="stCode"] * { font-size: .7rem !important; white-space: pre; line-height: 1.3 !important; font-weight: 700 !important; }
.st-key-pl_cabecera [data-testid="stHorizontalBlock"] { flex-wrap: nowrap !important; }
.st-key-pl_cabecera [data-testid="stColumn"]:first-child { flex: 0 0 2rem !important; min-width: 2rem !important; }
.st-key-pl_cabecera [data-testid="stColumn"]:not(:first-child) { flex: 1 1 0 !important; min-width: 0 !important; }
[class*="st-key-pl_"] [data-testid="stHorizontalBlock"] { flex-wrap: nowrap !important; align-items: center; gap: .4rem !important; }
[class*="st-key-pl_"] [data-testid="stColumn"]:first-child { flex: 0 0 2rem !important; min-width: 2rem !important; width: 2rem !important; }
[class*="st-key-pl_"] { padding: .35rem .5rem !important; gap: .2rem !important; }
.st-key-pl_barra { position: fixed !important; bottom: 0; left: 0; right: 0; z-index: 1000; padding: .5rem .8rem;
  background: rgba(255, 241, 224, .97); box-shadow: 0 -2px 8px rgba(0,0,0,.18); }
.st-key-pl_barra > div { max-width: 720px; margin: 0 auto; }
.block-container { padding-bottom: 6rem !important; }
[class*="st-key-pl_"] [data-testid="stColumn"]:last-child p { font-size: .85rem; margin: 0; }
[class*="st-key-pl_"] [data-testid="stColumn"]:nth-child(2) { flex: 0 0 5.4rem !important; width: 5.4rem !important; }
[class*="st-key-pl_"] [data-testid="stColumn"]:nth-child(3) { flex: 0 0 7.2rem !important; width: 7.2rem !important; }
[class*="st-key-pl_"] [data-testid="stColumn"]:nth-child(4) { flex: 1 1 auto !important; }
[class*="st-key-pl_"] [data-testid="stColumn"] p { font-size: .8rem; margin: 0; line-height: 1.25; }
[data-testid="stCaptionContainer"], [data-testid="stRadio"] label { font-weight: 700; }
</style>"""


def _secreto(nombre: str) -> str:
    try:
        return str(st.secrets.get(nombre, "") or "").strip()
    except Exception:
        return ""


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
    clave = _secreto("clave_archivados")
    with st.expander("📦 Ver archivados (con clave)"):
        if not clave:
            st.info("Falta cargar la clave de archivados. Avisale a Omar.")
            return
        if st.session_state.get("pl_arch_ok") is not True:
            ingresada = st.text_input("Clave", type="password", key="pl_arch_clave")
            if ingresada and ingresada.strip() == clave:
                st.session_state["pl_arch_ok"] = True
                st.rerun()
            elif ingresada:
                st.error("Clave incorrecta.")
            return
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


def mostrar() -> None:
    import links_propios
    links_propios.aplicar("planilla")  # fondo naranja suave y letra de máquina (Edu, 18/12/2026)
    st.markdown(ESTILO, unsafe_allow_html=True)
    st.markdown("## 📝 Trazabilidad para revisar")
    aviso = st.session_state.pop("pl_aviso", None)
    if aviso:
        st.success(aviso)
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
            st.markdown(f"**{len(pendientes)} para revisar. Tocá un número para copiarlo. Tildá :green[**✓**] al terminar.**")
            quien = _quien()
            if quien and st.session_state.get("pl_quien") is None:
                st.caption(f"👤 Sos **{quien}**")
            else:
                st.radio("¿Quién sos?", QUIENES, horizontal=True, index=None, key="pl_quien")
                quien = _quien()
            tildados = []
            with st.container(key="pl_cabecera"):  # títulos de las columnas, una sola vez
                h1, h2, h3, h4 = st.columns([1, 10, 14, 6], vertical_alignment="center")
                h1.markdown(":green[**✓**]")
                h2.markdown("**N° de serie**")
                h3.markdown("**GTIN**")
                h4.markdown("**Fecha · Subió**")
            for i, r in enumerate(pendientes.itertuples()):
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
        st.button("🔄 Actualizar", key="pl_act")
    _archivados()
    st.link_button("🏠 Ir a la aplicación principal", APP_PRINCIPAL, use_container_width=True)
