"""Pantalla 👤 Mi perfil (Edu, 27/12/2026). Reglas y cuidados en perfil_personal.py."""
from __future__ import annotations

import datetime as dt

import pandas as pd
import streamlit as st

import perfil_personal as pp

ESTILO = """<style>
.st-key-cuerpo_perfil label, .st-key-cuerpo_perfil label p, .st-key-cuerpo_perfil [data-testid="stCaptionContainer"] p,
.st-key-cuerpo_perfil [data-testid="stWidgetLabel"] p { font-size: 1rem !important; }
.st-key-cuerpo_perfil input, .st-key-cuerpo_perfil [data-baseweb="select"] div { font-size: 1rem !important; }
.st-key-cuerpo_perfil table { font-size: 1rem !important; }
.st-key-cuerpo_perfil .aviso-datos { background:#eef2ff; border-radius:12px; padding:12px 14px; font-size:1rem; line-height:1.45; }
.st-key-cuerpo_perfil .cartel-ejemplo { background:#fff3cd; color:#7a5200; border-radius:10px; padding:8px 12px; font-weight:800; font-size:1rem; }
</style>"""


def _datos(usuario: str) -> dict:
    """Lo guardado de esta persona, leído una sola vez por sesión (se actualiza al guardar o borrar)."""
    clave = f"_perfil_{usuario}"
    if clave not in st.session_state:
        try:
            st.session_state[clave] = pp.leer(usuario)
        except Exception:  # sin mostrar datos en el error
            st.session_state[clave] = {}
            st.session_state["_perfil_error"] = True
    return st.session_state[clave]


def _fecha_guardada(d: dict) -> dt.date | None:
    return pp._fecha(d.get("nacimiento", ""))


def _mis_datos(usuario: str, nombre_completo: str) -> None:
    d = _datos(usuario)
    ya_acepto = bool(d.get("acepto_el"))
    msg = st.session_state.pop("_perfil_msg", None)
    if msg:
        (st.success if msg[0] else st.error)(msg[1])
    st.markdown(f'<div class="aviso-datos">🔒 {pp.AVISO}</div>', unsafe_allow_html=True)
    if pp.sin_donde_guardar():  # en la nube sin planilla de perfiles: no se aceptan datos que se perderían al reiniciar
        st.warning("Falta conectar la planilla de perfiles. Por ahora no se pueden guardar datos.")
        return
    with st.form("perfil_form", border=False):
        nombre = st.text_input("Nombre y apellido", value=d.get("nombre") or nombre_completo)
        sucursal = st.text_input("Sucursal donde trabajo ahora", value=d.get("sucursal") or "Mitre")
        telefono = st.text_input("Teléfono (con característica)", value=d.get("telefono", ""), placeholder="Ej: 385 000-0000")
        direccion = st.text_input("Dirección (calle, número, piso o depto)", value=d.get("direccion", ""))
        localidad = st.text_input("Barrio y localidad", value=d.get("localidad", ""))
        nac = st.date_input("Fecha de nacimiento", value=_fecha_guardada(d), min_value=dt.date(1940, 1, 1),
                            max_value=pp.ahora().date(), format="DD/MM/YYYY")
        e = pp.edad(nac.isoformat(), pp.ahora().date()) if nac else None
        if e is not None:
            st.caption(f"Edad: {e} años (se calcula sola, no se muestra a nadie más).")
        talle = st.selectbox("Talle de remera o camisa (uniforme)", pp.TALLES,
                             index=pp.TALLES.index(d["talle"]) if d.get("talle") in pp.TALLES else 0,
                             format_func=lambda t: t or "— elegí —")
        cuil = st.text_input("CUIL (para la ART)", value=d.get("cuil", ""), placeholder="11 números")
        emergencia = st.text_input("En caso de emergencia, avisar a (nombre y teléfono)", value=d.get("emergencia", ""))
        c1, c2 = st.columns(2)
        altura = c1.text_input("Altura en cm (opcional)", value=d.get("altura_cm", ""))
        peso = c2.text_input("Peso en kg (opcional)", value=d.get("peso_kg", ""))
        muestra = st.checkbox("Que el equipo vea mi cumpleaños (solo día y mes)", value=d.get("muestra_cumple", "") == "si")
        acepto = st.checkbox("Leí el aviso y acepto que se guarden estos datos", value=ya_acepto)
        enviar = st.form_submit_button("💾 Guardar mis datos", type="primary", use_container_width=True)
    if enviar:
        nuevo = {"nombre": nombre, "sucursal": sucursal, "telefono": telefono, "direccion": direccion, "localidad": localidad,
                 "nacimiento": nac.isoformat() if nac else "", "talle": talle, "cuil": cuil, "emergencia": emergencia,
                 "altura_cm": altura, "peso_kg": peso, "muestra_cumple": "si" if muestra else "no", "acepto": acepto}
        errores = pp.validar(nuevo)
        if errores:
            st.error(" · ".join(errores))
        else:
            nuevo["acepto_el"] = d.get("acepto_el") or pp.ahora().strftime("%Y-%m-%d %H:%M")
            try:
                with st.spinner("Se está guardando, aguardá unos instantes"):
                    st.session_state[f"_perfil_{usuario}"] = pp.guardar(usuario, nuevo)
                st.session_state["_perfil_msg"] = (True, "✅ Tus datos quedaron guardados.")
            except Exception:
                st.session_state["_perfil_msg"] = (False, "No se pudo guardar. Probá de nuevo en un rato.")
            st.rerun()
    if d:
        with st.expander("🗑️ Borrar todos mis datos"):
            st.caption("Se borran para siempre y tendrías que volver a cargarlos.")
            with st.form("perfil_borrar", border=False):
                seguro = st.checkbox("Sí, quiero borrar todos mis datos")
                if st.form_submit_button("Borrar", use_container_width=True) and seguro:
                    try:
                        with st.spinner("Se está guardando, aguardá unos instantes"):
                            pp.borrar(usuario)
                        st.session_state[f"_perfil_{usuario}"] = {}
                        st.session_state["_perfil_msg"] = (True, "🗑️ Tus datos se borraron.")
                    except Exception:
                        st.session_state["_perfil_msg"] = (False, "No se pudo borrar. Probá de nuevo en un rato.")
                    st.rerun()


def _cumples() -> None:
    try:
        lista = pp.cumpleanios(pp.leer_todas(), pp.ahora().date())
    except Exception:
        lista = []
    if not lista:
        st.info("No hay cumpleaños en los próximos 45 días (se ven solo los de quienes lo permiten).")
    for falta, nombre, texto in lista:
        cuando = "¡Hoy!" if falta == 0 else ("Mañana" if falta == 1 else f"en {falta} días")
        st.markdown(f"🎂 **{nombre}** · {texto} · {cuando}")


def _ejemplo() -> None:
    st.markdown('<div class="cartel-ejemplo">EJEMPLO: personas inventadas, para ver cómo quedaría con todo el equipo.</div>',
                unsafe_allow_html=True)
    st.table(pd.DataFrame(pp.EJEMPLO))
    st.caption("Con el equipo cargado, Germán ROC vería talles y teléfonos; el cumpleaños solo de quien lo permite. "
               "La dirección, el CUIL, la altura y el peso no se muestran en esta lista.")


def mostrar(usuario: str, nombre_completo: str) -> None:
    st.markdown(ESTILO, unsafe_allow_html=True)
    if usuario not in pp.USUARIOS:
        st.info("El perfil personal está en prueba solo para Omar y Germán ROC.")
        return
    if pp._hoja is None and not pp.sin_donde_guardar():
        st.caption("⚠️ Prueba: todavía no está conectada la planilla privada de perfiles; en la nube los datos se pierden al reiniciar.")
    if pp.URL_RECIBOS:
        st.link_button("🧾 Mis recibos de sueldo", pp.URL_RECIBOS, use_container_width=True)
    else:
        st.button("🧾 Mis recibos de sueldo · Próximamente", disabled=True, use_container_width=True, key="perfil_recibos")
    t1, t2, t3 = st.tabs(["👤 Mis datos", "🎂 Cumples", "👥 Ejemplo"])
    with t1:
        _mis_datos(usuario, nombre_completo)
    with t2:
        _cumples()
    with t3:
        _ejemplo()
