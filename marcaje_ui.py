"""🕒 Marcar entrada y salida por ubicación (Edu, 27/12/2026). PRUEBA solo para Omar. Ver marcaje.py para las reglas.

El botón grande vive en una página chica (iframe) porque la ubicación la da el navegador y solo si se toca un botón.
Al terminar le manda a la app, por una caja escondida (key "marcaje_envio"), solo estos datos: lat, lng y precisión.
La app decide con la HORA DEL SERVIDOR y guarda sin coordenadas. Mismo sistema que las notas rápidas del reloj.
"""
from __future__ import annotations

import datetime as dt
import io
import json

import streamlit as st
import streamlit.components.v1 as components

import marcaje

ESTILO_CAJA = ("<style>.st-key-marcaje_envio { position: absolute !important; width: 1px; height: 1px; overflow: hidden; "
               "opacity: 0; pointer-events: none; }</style>")

PAGINA_BOTON = """<!doctype html><meta charset="utf-8"><style>
body{margin:0;font-family:system-ui,sans-serif}
button{border:0;border-radius:18px;width:100%;padding:22px 10px;font-size:1.5rem;font-weight:800;color:#fff;cursor:pointer}
#b{background:@COLOR@} #b:disabled{opacity:.6} #f{background:#ede7f6;color:#4b2a86;font-size:.95rem;padding:10px;margin-top:8px;font-weight:700}
#m{font-size:.85rem;color:#555;margin-top:6px;min-height:1.2em}
</style>
<button id="b" onclick="ir('@OP@')">@TEXTO@</button>
<div id="m"></div>
<script>
function enviar(o){
  try{
    const i=window.parent.document.querySelector('.st-key-marcaje_envio input'); if(!i) return false;
    Object.getOwnPropertyDescriptor(window.parent.HTMLInputElement.prototype,'value').set.call(i, JSON.stringify(o)+'#'+Date.now());
    i.dispatchEvent(new Event('input',{bubbles:true}));
    i.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',code:'Enter',keyCode:13,which:13,bubbles:true}));
    return true;
  }catch(e){return false}
}
function ir(op){
  const m=document.getElementById('m');
  if(!navigator.geolocation){enviar({op:'error',motivo:'Este navegador no da la ubicación'});return}
  m.textContent='Buscando tu ubicación…';
  navigator.geolocation.getCurrentPosition(
    p=>{m.textContent='Comprobando…';enviar({op:op,lat:p.coords.latitude,lng:p.coords.longitude,acc:p.coords.accuracy});setTimeout(()=>{m.textContent=''},3000)},
    e=>{const t={1:'Sin permiso de ubicación: activala para este sitio',2:'El celular no pudo ubicarte',3:'Tardó demasiado en ubicarte'}[e.code]||'Error de ubicación';
        m.textContent=t;enviar({op:'error',motivo:t})},
    {enableHighAccuracy:true,timeout:20000,maximumAge:0});
}
</script>"""


def _pagina(color: str, texto: str, op: str) -> str:
    return PAGINA_BOTON.replace("@COLOR@", color).replace("@TEXTO@", texto).replace("@OP@", op)


def _guardar_y_decir(fila: dict) -> None:
    marcaje.guardar_marca(fila)
    st.session_state["_marcaje_msg"] = (fila["resultado"] == "ok", fila)
    st.session_state.pop("_marcaje_marcas", None)


def _recibir(usuario: str) -> None:
    ss = st.session_state
    crudo = str(ss.get("marcaje_envio", "") or "")
    ss["marcaje_envio"] = ""
    if not crudo:
        return
    try:
        orden = json.loads(crudo.rsplit("#", 1)[0])
    except ValueError:
        return
    if not isinstance(orden, dict):
        return
    ahora = marcaje.ahora_ar()
    if usuario not in marcaje.USUARIOS_PRUEBA:
        return
    if orden.get("op") == "fijar":
        ok, texto = marcaje.fijar_punto(orden.get("lat"), orden.get("lng"), orden.get("acc"), usuario, ahora)
        ss["_marcaje_punto_msg"] = (ok, texto)
        return
    registros = marcaje.leer_marcas()
    if orden.get("op") == "error":
        fila = {"fecha": ahora.strftime("%Y-%m-%d"), "hora": ahora.strftime("%H:%M:%S"), "usuario": usuario,
                "tipo": marcaje.proximo_tipo(registros, usuario, ahora), "resultado": "rechazado",
                "motivo": str(orden.get("motivo", "Error de ubicación"))[:120], "precision_m": "", "distancia_m": "", "manual": ""}
        _guardar_y_decir(fila)
    elif orden.get("op") == "marcar":
        _guardar_y_decir(marcaje.nueva_marca(usuario, orden.get("lat"), orden.get("lng"), orden.get("acc"), registros, ahora))


def _excel(filas: list[dict], rech: list[dict]) -> bytes:
    import pandas as pd

    sal = io.BytesIO()
    with pd.ExcelWriter(sal, engine="openpyxl") as w:
        pd.DataFrame([{"Día": f["dia"], "Entradas": f["entradas"], "Salidas": f["salidas"], "Horas": f["horas"],
                       "Aviso": f["aviso"], "GPS": f["gps"]} for f in filas]).to_excel(w, sheet_name="Horas", index=False)
        pd.DataFrame(rech or [{"fecha": "", "hora": "", "motivo": "Sin intentos rechazados"}]).to_excel(w, sheet_name="Rechazados", index=False)
    return sal.getvalue()


def mostrar(usuario: str, horario: list | None = None) -> None:
    st.markdown(ESTILO_CAJA, unsafe_allow_html=True)
    st.text_input("marcaje_envio", key="marcaje_envio", label_visibility="collapsed", max_chars=400,
                  on_change=_recibir, args=(usuario,))
    if usuario not in marcaje.USUARIOS_PRUEBA:
        st.info("El marcaje está en prueba solo para Omar.")
        return
    ahora = marcaje.ahora_ar()
    registros = marcaje.leer_marcas()
    punto = marcaje.cargar_punto()
    siguiente = marcaje.proximo_tipo(registros, usuario, ahora)
    st.markdown(f"**Hola {usuario}** · hoy {marcaje.DIAS[ahora.weekday()].lower()} {ahora.strftime('%d/%m')} · prueba")
    aviso = marcaje.aviso_salida(registros, usuario, ahora, horario)
    if aviso:
        st.warning(f"🔔 {aviso}")

    msg = st.session_state.pop("_marcaje_msg", None)
    if msg:
        ok, f = msg
        if ok:
            st.success(f"✅ {'Entrada' if f['tipo'] == 'entrada' else 'Salida'} marcada {f['hora'][:5]} hs · dentro del área "
                       f"(GPS ±{f['precision_m']} m, a {f['distancia_m']} m del punto)")
        else:
            st.error(f"❌ No se marcó: {f['motivo']}")
    if punto is None:
        st.warning(f"Falta fijar el punto de la farmacia ({marcaje.DIRECCION}). Pasá por la puerta y tocá 📍 Fijar punto.")
    else:
        st.caption(f"Se puede marcar hasta {marcaje.RADIO_M} m de la puerta de la farmacia ({marcaje.DIRECCION}).")

    es_entrada = siguiente == "entrada"
    components.html(_pagina("#2e9e5b" if es_entrada else "#c0392b", "▶ MARCAR ENTRADA" if es_entrada else "⏹ MARCAR SALIDA", "marcar"),
                    height=120)
    st.caption("La ubicación se pide solo al tocar el botón y no se guarda: queda la hora, la precisión del GPS y la distancia.")

    with st.expander("📍 Fijar el punto de la puerta"):
        st.caption(f"Pasá por la puerta de {marcaje.DIRECCION}, en la vereda y con el GPS activado, y tocá el botón. "
                   "Se guarda ese punto de la farmacia (no el tuyo). Pide un GPS de ±15 m o menos.")
        pm = st.session_state.pop("_marcaje_punto_msg", None)
        if pm:
            (st.success if pm[0] else st.error)(pm[1])
        components.html(_pagina("#5b6ed6", "📍 FIJAR PUNTO AQUÍ", "fijar"), height=120)

    # ---- hoja de horas
    st.subheader("📋 Hoja de horas")
    lunes_actual = marcaje.lunes_de(ahora.date())
    atras = st.radio("Semana", ["Esta semana", "Semana anterior"], horizontal=True, label_visibility="collapsed", key="marcaje_semana")
    lunes = lunes_actual - dt.timedelta(days=7 if atras == "Semana anterior" else 0)
    filas = marcaje.hoja_semana(registros, usuario, lunes, ahora)
    rech = marcaje.rechazados(registros, usuario, lunes)
    st.caption(f"Del lunes {lunes.strftime('%d/%m')} al domingo {(lunes + dt.timedelta(days=6)).strftime('%d/%m')}")
    st.dataframe([{"Día": f["dia"], "Entrada": f["entradas"], "Salida": f["salidas"], "Horas": f["horas"],
                   "Aviso": f["aviso"], "GPS": f["gps"]} for f in filas], hide_index=True, width="stretch")
    st.markdown(f"**Total de la semana:** {marcaje.texto_horas(sum((f['total'] for f in filas), dt.timedelta()))}")
    if rech:
        with st.expander(f"❌ Intentos rechazados ({len(rech)})"):
            for r in rech:
                det = f" · GPS ±{r['precision_m']} m" if r["precision_m"] else ""
                st.write(f"{r['fecha'][8:]}/{r['fecha'][5:7]} {r['hora'][:5]} · {r['motivo']}{det}")
    st.download_button("📊 Bajar Excel", _excel(filas, rech), file_name=f"horas_{lunes.isoformat()}.xlsx", key="marcaje_excel")

    # ---- corrección de una marca olvidada
    with st.expander("✏️ Corregir una marca olvidada"):
        st.caption("Para cuando te olvidaste de marcar. Queda anotado que se cargó a mano, con tu motivo.")
        with st.form("marcaje_manual", clear_on_submit=True):
            c1, c2, c3 = st.columns(3)
            dia = c1.date_input("Día", value=ahora.date(), max_value=ahora.date(), format="DD/MM/YYYY")
            hora = c2.time_input("Hora", value=dt.time(13, 0), step=300)
            tipo = c3.selectbox("Era", ["salida", "entrada"])
            motivo = st.text_input("Motivo (obligatorio)", max_chars=150)
            if st.form_submit_button("Guardar corrección"):
                fila = marcaje.marca_manual(usuario, dt.datetime.combine(dia, hora), tipo, motivo, ahora)
                if fila is None:
                    st.error("Falta el motivo, o la hora todavía no pasó.")
                else:
                    marcaje.guardar_marca(fila)
                    st.success("Corrección guardada.")
                    st.rerun()
