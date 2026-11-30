"""Sección "📬 Pedidos para Germán" (pedido de Edu, 30/11/2026).

- Cualquiera del equipo le manda a Germán (Repo/Carga) un faltante, un pedido de reposición,
  una sugerencia o una incidencia. Se guarda con la fecha y quién lo mandó.
- Germán entra a su bandeja con su contraseña (clave_german en Secrets) y puede tildar
  como hecho, archivar y eliminar, como las farmacéuticas con Registros y Revisados.

Los datos se guardan con lector/registro.py (pestaña "Pedidos Germán" de la planilla).
"""

from __future__ import annotations

import hmac

import streamlit as st

from lector import personal, registro

TIPOS = ["🚫 Faltante", "📦 Pedido de reposición", "💡 Sugerencia", "⚠️ Incidencia", "📝 Otro"]


def _fecha_corta(fecha: str) -> str:
    """'30/11/2026 10:15:00' → '30/11 10:15'."""
    return f"{fecha[:5]} {fecha[11:16]}".strip() if len(fecha) >= 16 else fecha


# ------------------------------------------------------------ mandar un pedido (todo el equipo)

def elegir_persona(key: str, titulo: str = "¿Quién lo manda?", desde_app: str = "") -> dict | None:
    """Lista del personal (personal.json): se busca escribiendo el nombre de pila, el nombre completo
    o el sobrenombre. Devuelve la persona elegida ({nombre, sobrenombres, puesto}) o None."""
    lista = personal.cargar()
    por_etiqueta = {personal.etiqueta(p): p for p in lista}
    if desde_app:  # el nombre tocado arriba en la app ("Yessi") ya deja elegida a la persona
        p = personal.buscar(desde_app, lista)
        if p:
            st.session_state[key] = personal.etiqueta(p)
    if st.session_state.get(key) not in por_etiqueta:
        st.session_state.pop(key, None)
    elegida = st.selectbox(titulo, list(por_etiqueta), index=None, key=key,
                           placeholder="Escribí tu nombre o sobrenombre (ej. Yesi, Gasti, Flor)")
    return por_etiqueta.get(elegida)


def mandar(usuarios: dict | None = None) -> None:
    st.caption("Un faltante, un pedido de reposición, una sugerencia o una incidencia: le llega a Germán "
               "con tu nombre, tu puesto y la fecha.")
    persona = elegir_persona("pedido_de", desde_app=st.session_state.pop("pedido_de_app", "") or "")
    quien = persona["nombre"] if persona else None
    tipo = st.pills("¿Qué es?", TIPOS, selection_mode="single", key="pedido_tipo")
    st.text_area("Mensaje", key="pedido_texto", placeholder="Ej.: no hay más Ibupirac 600 x 10, quedan 2 cajas")

    def enviar():
        texto = st.session_state.get("pedido_texto", "").strip()
        registro.guardar_pedido(persona["nombre"], st.session_state["pedido_tipo"], texto, persona["puesto"])
        st.session_state["pedido_texto"] = ""
        st.session_state["pedido_tipo"] = None
        st.session_state["pedido_enviado"] = True

    falta = ("elegí tu nombre" if not quien else "elegí qué es" if not tipo
             else "escribí el mensaje" if not st.session_state.get("pedido_texto", "").strip() else "")
    st.button("📨 Mandar a Germán", type="primary", use_container_width=True, key="btn_pedido",
              on_click=enviar, disabled=bool(falta))
    if falta:
        st.caption(f"Para mandarlo: {falta}.")
    if st.session_state.pop("pedido_enviado", False):
        st.success("¡Listo! Germán ya lo tiene en su bandeja.")

    if quien:
        mios = registro.leer_pedidos()
        mios = mios[mios["usuario"] == quien].iloc[::-1].head(10)
        if not mios.empty:
            st.write(f"**Lo último que mandaste, {quien.split()[0]}:**")
            for p in mios.itertuples():
                estado = {"nuevo": "🆕 sin ver", "hecho": "✅ hecho", "archivado": "✅ hecho y archivado"}.get(p.estado, p.estado)
                st.markdown(f"- {p.tipo} · {_fecha_corta(p.fecha)} · **{estado}**  \n  {p.mensaje}")


# ------------------------------------------------------------ bandeja de Germán (con contraseña)

def pedir_clave(clave: str) -> bool:
    """La contraseña de la bandeja (clave_german en Secrets), una vez por sesión."""
    if st.session_state.get("german_ok"):
        return True
    if not clave:
        st.warning("🔒 La bandeja todavía no tiene contraseña. Hay que cargar **clave_german** en Secrets "
                   "(Streamlit → Settings → Secrets).")
        return False
    with st.form("form_clave_german", border=True):
        st.markdown("🔒 **Bandeja de Germán:** ingresá la contraseña")
        escrita = st.text_input("Contraseña", type="password", key="clave_german_txt")
        if st.form_submit_button("Entrar", type="primary", use_container_width=True):
            # Sin distinguir mayúsculas: el celular a veces pone la primera letra en mayúscula.
            if hmac.compare_digest(escrita.strip().lower().encode(), clave.strip().lower().encode()):
                st.session_state["german_ok"] = True
                st.rerun()
            st.error("Contraseña incorrecta.")
    return False


def _confirmar_y_borrar(clave: str, etiqueta: str, ids: list[str], aviso: str) -> None:
    """Botón de eliminar que pregunta antes (se borra para siempre)."""
    if not st.session_state.get(f"seguro_{clave}"):
        if st.button(etiqueta, key=f"{clave}_0", use_container_width=True):
            st.session_state[f"seguro_{clave}"] = True
            st.rerun()
        return
    st.error("¿Eliminar? Se borra para siempre y **no se puede deshacer**.")
    c1, c2 = st.columns(2)
    if c1.button("🗑️ Sí, eliminar", key=f"{clave}_si", type="primary", use_container_width=True):
        n = registro.eliminar_pedidos(ids)
        st.session_state.pop(f"seguro_{clave}", None)
        st.session_state["aviso_german"] = aviso.format(n=n)
        st.rerun()
    if c2.button("Cancelar", key=f"{clave}_no", use_container_width=True):
        st.session_state.pop(f"seguro_{clave}", None)
        st.rerun()


def _tarjeta(p, archivado: bool) -> None:
    hecho = p.estado == registro.HECHO
    with st.container(border=True):
        marca = "📦" if archivado else "✅" if hecho else "🆕"
        puesto = f" ({p.puesto})" if p.puesto else ""
        st.markdown(f"{marca} **{p.tipo}** · de **{p.usuario}**{puesto} · {_fecha_corta(p.fecha)}")
        st.markdown(f"~~{p.mensaje}~~" if hecho and not archivado else p.mensaje)
        if p.hecho_el:
            st.caption(f"Hecho el {_fecha_corta(p.hecho_el)}"
                       + (f" · archivado el {_fecha_corta(p.archivado_el)}" if p.archivado_el else ""))
        c1, c2, c3 = st.columns(3)
        if archivado:
            if c1.button("↩️ A la bandeja", key=f"volver_{p.id}", use_container_width=True):
                registro.cambiar_pedidos([p.id], registro.HECHO if p.hecho_el else registro.NUEVO)
                st.rerun()
        elif c1.button("↩️ No hecho" if hecho else "✅ Hecho", key=f"hecho_{p.id}", use_container_width=True,
                       type="secondary" if hecho else "primary"):
            registro.cambiar_pedidos([p.id], registro.NUEVO if hecho else registro.HECHO)
            st.rerun()
        if not archivado and c2.button("📦 Archivar", key=f"archivar_{p.id}", use_container_width=True):
            registro.cambiar_pedidos([p.id], registro.ARCHIVADO)
            st.rerun()
        with c3:
            _confirmar_y_borrar(f"borrar_{p.id}", "🗑️ Eliminar", [p.id], "🗑️ Pedido eliminado.")


def _filtrar(df, clave: str):
    c1, c2 = st.columns(2)
    tipos = c1.multiselect("Qué es", [t for t in TIPOS if t in set(df["tipo"])], key=f"tipo_{clave}", placeholder="Todos")
    quienes = c2.multiselect("Quién lo mandó", sorted(u for u in df["usuario"].unique() if u), key=f"quien_{clave}",
                             placeholder="Todos")
    if tipos:
        df = df[df["tipo"].isin(tipos)]
    if quienes:
        df = df[df["usuario"].isin(quienes)]
    return df


def _excel(df, nombre: str, clave: str) -> None:
    tabla = df[["fecha", "usuario", "puesto", "tipo", "mensaje", "estado", "hecho_el", "archivado_el"]].rename(columns={
        "fecha": "Mandado el", "usuario": "De", "puesto": "Puesto", "tipo": "Qué es", "mensaje": "Mensaje", "estado": "Estado",
        "hecho_el": "Hecho el", "archivado_el": "Archivado el"})
    rango = registro.rango_de_fechas(tabla["Mandado el"])
    titulo = f"{nombre} {rango}".strip()
    st.download_button("⬇️ Descargar Excel", registro.a_excel(tabla, titulo), f"{titulo.replace('/', '-')}.xlsx",
                       "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", key=f"xlsx_{clave}")


def bandeja(clave: str) -> None:
    if not pedir_clave(clave):
        return
    aviso = st.session_state.pop("aviso_german", None)
    if aviso:
        st.info(aviso)
    todos = registro.leer_pedidos().iloc[::-1]  # lo más nuevo arriba
    activos = todos[todos["estado"] != registro.ARCHIVADO]
    archivados = todos[todos["estado"] == registro.ARCHIVADO]
    nuevos = activos[activos["estado"] == registro.NUEVO]
    hechos = activos[activos["estado"] == registro.HECHO]

    tab_bandeja, tab_archivo = st.tabs([f"📥 Bandeja ({len(nuevos)} sin hacer)", f"📦 Archivados ({len(archivados)})"])
    with tab_bandeja:
        if activos.empty:
            st.info("No hay pedidos ni novedades en la bandeja. 🎉")
        else:
            st.caption("Tocá **✅ Hecho** cuando lo resuelvas. Los hechos se pueden archivar para que la bandeja quede limpia.")
            vista = _filtrar(activos, "bandeja")
            # Primero los que faltan hacer, después los hechos.
            vista = vista.sort_values("estado", key=lambda s: s != registro.NUEVO, kind="stable")
            for p in vista.itertuples():
                _tarjeta(p, archivado=False)
            if not hechos.empty and st.button(f"📦 Archivar los {len(hechos)} hechos", key="archivar_hechos",
                                              use_container_width=True):
                n = registro.cambiar_pedidos(list(hechos["id"]), registro.ARCHIVADO)
                st.session_state["aviso_german"] = f"📦 Se archivaron {n} pedido(s)."
                st.rerun()
            _excel(vista, "Pedidos y novedades para Germán", "bandeja")
    with tab_archivo:
        if archivados.empty:
            st.info("No hay pedidos archivados.")
        else:
            vista = _filtrar(archivados, "archivo")
            for p in vista.itertuples():
                _tarjeta(p, archivado=True)
            _excel(vista, "Pedidos archivados de Germán", "archivo")
            with st.expander(f"🗑️ Eliminar los {len(archivados)} archivados"):
                st.warning("Borra **para siempre** todos los archivados. Si los querés guardar, bajá antes el Excel.")
                _confirmar_y_borrar("borrar_archivados", f"🗑️ Eliminar {len(archivados)} archivados",
                                    list(archivados["id"]), "🗑️ Se eliminaron {n} pedido(s) archivados.")


def mostrar(usuarios: dict, clave: str, abrir_bandeja: bool = False) -> None:
    st.subheader("📬 Pedidos y novedades para Germán")
    nombres = ["✉️ Mandar a Germán", "🔒 Bandeja de Germán"]
    try:
        tab_mandar, tab_bandeja = st.tabs(nombres, default=nombres[1] if abrir_bandeja else nombres[0])
    except TypeError:  # Streamlit viejo, sin "default"
        tab_mandar, tab_bandeja = st.tabs(nombres)
    with tab_mandar:
        mandar(usuarios)
    with tab_bandeja:
        bandeja(clave)
