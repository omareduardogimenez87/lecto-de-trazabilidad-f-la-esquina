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
import marcaje_cronograma as cron
import resumen_dia

ESTILO_CAJA = ("<style>.st-key-marcaje_envio { position: absolute !important; width: 1px; height: 1px; overflow: hidden; "
               "opacity: 0; pointer-events: none; }</style>")

PAGINA_BOTON = """<!doctype html><meta charset="utf-8"><style>
body{margin:0;font-family:system-ui,sans-serif}
button{border:0;border-radius:18px;width:100%;padding:22px 10px;font-size:1.5rem;font-weight:800;color:#fff;cursor:pointer}
#b{background:@COLOR@} #b:disabled{opacity:.6} #f{background:#ede7f6;color:#4b2a86;font-size:1rem;padding:10px;margin-top:8px;font-weight:700}
#m{font-size:1rem;color:#555;margin-top:6px;min-height:1.2em}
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


def _horario_omar() -> list:
    try:
        from lector import turnos

        return turnos.turnos("Omar")
    except Exception:
        return []


def _con_dif(fila: dict, registros: list[dict]) -> dict:
    """Guarda en la fila cuántos minutos se marcó fuera del turno (contra el cronograma cargado en ese momento)."""
    if fila.get("resultado") == "ok" and fila.get("tipo") in ("entrada", "salida"):
        try:
            fila["dif_min"] = cron.dif_de_la_marca(fila, registros, _horario_omar(), marcaje.ahora_ar())
        except Exception:
            fila["dif_min"] = ""
    return fila


def _guardar_y_decir(fila: dict, registros: list[dict] | None = None) -> None:
    if registros is not None:
        _con_dif(fila, registros)
    marcaje.guardar_marca(fila)
    st.session_state["_marcaje_msg"] = (fila["resultado"] == "ok", fila)
    if fila["resultado"] == "ok" and fila["tipo"] == "salida":
        st.session_state["_cierre_abrir"] = fila["fecha"]  # al salir se ofrece cerrar el día (se puede saltear)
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
                "motivo": str(orden.get("motivo", "Error de ubicación"))[:120], "precision_m": "", "distancia_m": "", "manual": "", "dif_min": ""}
        _guardar_y_decir(fila)
    elif orden.get("op") == "marcar":
        _guardar_y_decir(marcaje.nueva_marca(usuario, orden.get("lat"), orden.get("lng"), orden.get("acc"), registros, ahora), registros)


def _excel(filas: list[dict], rech: list[dict], comp: list[dict] | None = None, banco: dict | None = None) -> bytes:
    import pandas as pd

    sal = io.BytesIO()
    with pd.ExcelWriter(sal, engine="openpyxl") as w:
        pd.DataFrame([{"Día": f["dia"], "Entradas": f["entradas"], "Salidas": f["salidas"], "Horas": f["horas"],
                       "Aviso": f["aviso"], "GPS": f["gps"]} for f in filas]).to_excel(w, sheet_name="Horas", index=False)
        if comp:
            pd.DataFrame([{"Día": f["dia"], "Entrada vs turno": "; ".join(cron.texto_entrada(m) for m in x["entrada_min"]) or "—",
                           "Salida vs turno": "; ".join(cron.texto_salida(m) for m in x["salida_min"]) or "—",
                           "Horas de más (min)": x["de_mas_min"] if x["de_mas_min"] is not None else "",
                           "Horas de menos (min)": x["de_menos_min"] if x["de_menos_min"] is not None else ""}
                          for f, x in zip(filas, comp)]).to_excel(w, sheet_name="Contra cronograma", index=False)
        if banco:
            pd.DataFrame([{"Minutos de más": banco["extra_min"], "Tardanzas (min)": banco["tardanza_min"],
                           "Saldo (min)": banco["saldo_min"]}]).to_excel(w, sheet_name="Banco del mes", index=False)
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

    cierre_arriba = bool(st.session_state.get("_cierre_abrir"))  # recién marcó la salida: el cierre va arriba del botón
    msg = st.session_state.pop("_marcaje_msg", None)
    if msg:
        ok, f = msg
        if ok:
            st.success(f"✅ {'Entrada' if f['tipo'] == 'entrada' else 'Salida'} marcada {f['hora'][:5]} hs · dentro del área "
                       f"(GPS ±{f['precision_m']} m, a {f['distancia_m']} m del punto)")
            _c = cron.comparar_dia(registros, usuario, dt.date.fromisoformat(f["fecha"]), horario, ahora)
            _l = cron.linea_de_marca(_c, f["tipo"])
            if _l:
                st.info(f"⏰ {'Entraste' if f['tipo'] == 'entrada' else 'Saliste'}: {_l}")
            if f["tipo"] == "entrada" and _c["tardanza_min"]:
                st.warning(f"Tardanza que cuenta para el mes: {cron.texto_min(_c['tardanza_min'])} (pasó los {cron.TOLERANCIA_MIN} min)")
            if f["tipo"] == "salida" and _c["pares"]:
                st.info(f"➕ De más hoy: {cron.texto_min(_c['extra_min'])} · ➖ Tardanza: {cron.texto_min(_c['tardanza_min'])} · "
                        f"Saldo del día: {'-' if _c['saldo_min'] < 0 else ''}{cron.texto_min(_c['saldo_min'])}")
            for _n in _c["notas"]:
                st.caption(_n)
        else:
            st.error(f"❌ No se marcó: {f['motivo']}")
    if cierre_arriba:
        _cierre_del_dia(usuario, ahora, registros)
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

    if not cierre_arriba:
        _cierre_del_dia(usuario, ahora, registros)

    # ---- hoja de horas
    st.subheader("📋 Hoja de horas")
    lunes_actual = marcaje.lunes_de(ahora.date())
    atras = st.radio("Semana", ["Esta semana", "Semana anterior"], horizontal=True, label_visibility="collapsed", key="marcaje_semana")
    lunes = lunes_actual - dt.timedelta(days=7 if atras == "Semana anterior" else 0)
    filas = marcaje.hoja_semana(registros, usuario, lunes, ahora)
    rech = marcaje.rechazados(registros, usuario, lunes)
    st.caption(f"Del lunes {lunes.strftime('%d/%m')} al domingo {(lunes + dt.timedelta(days=6)).strftime('%d/%m')}")
    # En el celular cuatro columnas entran sin deslizar; el aviso va en la misma celda de Horas y el GPS queda en el Excel.
    st.dataframe([{"Día": f["dia"], "Entrada": f["entradas"], "Salida": f["salidas"],
                   "Horas": f["horas"] if f["horas"] != "—" or not f["aviso"] else f["aviso"]} for f in filas],
                 hide_index=True, width="stretch")
    comp = [cron.comparar_dia(registros, usuario, lunes + dt.timedelta(days=i), horario, ahora) for i in range(7)]
    lineas = [(marcaje.DIAS[i] + " " + str((lunes + dt.timedelta(days=i)).day), cron.texto_resumen(c)) for i, c in enumerate(comp)]
    if any(t for _, t in lineas):
        with st.expander("⏱️ Fuera de hora y horas de más (contra tu cronograma)"):
            for dia_txt, t in lineas:
                if t:
                    st.markdown(f"**{dia_txt}:** {t}")
            st.caption("Tiempo exacto, sin tolerancia. Se compara con el horario cargado en la app.")
    _banco_mes(registros, usuario, ahora)
    st.markdown(f"**Total de la semana:** {marcaje.texto_horas(sum((f['total'] for f in filas), dt.timedelta()))}")
    if rech:
        with st.expander(f"❌ Intentos rechazados ({len(rech)})"):
            for r in rech:
                det = f" · GPS ±{r['precision_m']} m" if r["precision_m"] else ""
                st.write(f"{r['fecha'][8:]}/{r['fecha'][5:7]} {r['hora'][:5]} · {r['motivo']}{det}")
    st.download_button("📊 Bajar Excel", _excel(filas, rech, comp, cron.banco_mes(registros, usuario, ahora.year, ahora.month)), file_name=f"horas_{lunes.isoformat()}.xlsx", key="marcaje_excel")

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
                    marcaje.guardar_marca(_con_dif(fila, registros))
                    st.success("Corrección guardada.")
                    st.rerun()


ESTILO_CIERRE = ("<style>.st-key-cierre_dia, .st-key-cierre_dia p, .st-key-cierre_dia label, .st-key-cierre_dia button, "
                 ".st-key-cierre_dia input, .st-key-cierre_dia [data-baseweb='select'] { font-size: 16px !important; } "
                 ".st-key-cierre_dia .cd-fila { display:flex; justify-content:space-between; gap:.6rem; padding:.35rem 0; "
                 "border-bottom:1px solid #eee; font-size:16px; } .st-key-cierre_dia .cd-fila b { color:#1e6b3c; }</style>")


def _guardar_cierre(usuario: str, dia: str) -> None:
    """Se guarda todo junto al tocar el botón (los sectores, el principal y los pasos no recargan la pantalla al tildar)."""
    ss = st.session_state
    sectores = list(ss.get("cd_sectores") or [])
    principal = ss.get("cd_principal") or ""
    fila = resumen_dia.guardar(usuario, dia, sectores, "" if principal.startswith("—") else principal,
                               ss.get("cd_pasos", ""), marcaje.ahora_ar())
    ss["_cierre_msg"] = (fila is not None, dia)
    ss.pop("_cierre_abrir", None)
    ss["cd_sectores"] = []


def _cierre_del_dia(usuario: str, ahora: dt.datetime, registros: list[dict]) -> None:
    ss = st.session_state
    cerrados = resumen_dia.vigentes(resumen_dia.leer(), usuario)
    pendientes = resumen_dia.dias_sin_cerrar(registros, cerrados, usuario, ahora)
    hoy = ahora.strftime("%Y-%m-%d")
    abrir = bool(ss.get("_cierre_abrir"))
    titulo = "📝 Cerrar el día" + (f" ({len(pendientes)} sin completar)" if pendientes else "")
    st.markdown(ESTILO_CIERRE, unsafe_allow_html=True)
    cm = ss.pop("_cierre_msg", None)
    if cm:
        (st.success if cm[0] else st.error)("✅ Día guardado." if cm[0] else "Tildá al menos un sector para guardar.")
    with st.container(key="cierre_dia"), st.expander(titulo, expanded=abrir):
        if abrir:
            st.markdown("**Marcaste la salida. ¿En qué sectores trabajaste hoy?** (Podés dejarlo para después.)")
        opciones = pendientes or [hoy]
        if hoy not in opciones:
            opciones = [hoy] + opciones
        dia = st.selectbox("Día", opciones, format_func=lambda d: f"{marcaje.DIAS[dt.date.fromisoformat(d).weekday()]} "
                           f"{d[8:]}/{d[5:7]}" + (" (hoy)" if d == hoy else ""), key="cd_dia")
        datos = resumen_dia.resumen_del_dia(usuario, dt.date.fromisoformat(dia))
        st.markdown("".join(f'<div class="cd-fila"><span>{t}</span><b>{v}</b></div>' for t, v in datos), unsafe_allow_html=True)
        st.caption("Solo lo que la app registró a tu nombre. Ventas y pasos caminados no se miden por persona.")
        previo = cerrados.get(dia)
        if previo:
            st.info(f"Ya cargado: {previo['sectores']}" + (f" (principal: {previo['principal']})" if previo["principal"] else ""))
        with st.form("cd_form", border=False):
            st.pills("Sectores donde trabajaste", resumen_dia.SECTORES, selection_mode="multi", key="cd_sectores")
            st.selectbox("¿Cuál fue el principal? (opcional)", ["— ninguno —"] + resumen_dia.SECTORES, key="cd_principal")
            st.text_input("Pasos de tu celular (opcional)", key="cd_pasos", max_chars=6)
            st.form_submit_button("💾 Guardar el día", on_click=_guardar_cierre, args=(usuario, dia), type="primary")

    with st.expander("📆 Resumen del mes"):
        anio, nmes = ahora.year, ahora.month
        r = resumen_dia.mes(registros, resumen_dia.vigentes(resumen_dia.leer(), usuario), usuario, anio, nmes)
        st.markdown(f"**Horas:** {marcaje.texto_horas(r['horas'])} · **Días trabajados:** {r['dias_trabajados']}"
                    + (f" · **Pasos anotados:** {r['pasos']}" if r["pasos"] else ""))
        st.dataframe([{"Sector": s, "Días": r["por_sector"][s], "Principal": r["principal"][s]} for s in resumen_dia.SECTORES],
                     hide_index=True, width="stretch")
        if r["sin_cerrar"]:
            st.caption(f"{r['sin_cerrar']} día(s) sin sectores cargados.")
        import pandas as pd

        sal = io.BytesIO()
        with pd.ExcelWriter(sal, engine="openpyxl") as w:
            pd.DataFrame([{"Sector": s, "Días": r["por_sector"][s], "Días como principal": r["principal"][s]}
                          for s in resumen_dia.SECTORES]).to_excel(w, sheet_name="Sectores", index=False)
            pd.DataFrame([{"Horas": marcaje.texto_horas(r["horas"]), "Días trabajados": r["dias_trabajados"],
                           "Pasos anotados": r["pasos"]}]).to_excel(w, sheet_name="Totales", index=False)
        st.download_button("📊 Bajar el mes en Excel", sal.getvalue(), file_name=f"resumen_{anio}-{nmes:02d}.xlsx", key="cd_excel")


def _banco_mes(registros: list[dict], usuario: str, ahora: dt.datetime) -> None:
    with st.expander("🏦 Banco de horas del mes"):
        b = cron.banco_mes(registros, usuario, ahora.year, ahora.month)
        sg = "-" if b["saldo_min"] < 0 else ""
        st.markdown(f"**➕ Minutos de más:** {cron.texto_min(b['extra_min'])}  \n"
                    f"**➖ Tardanzas** (pasados los {cron.TOLERANCIA_MIN} min): {cron.texto_min(b['tardanza_min'])}  \n"
                    f"**⚖️ Saldo del mes:** {sg}{cron.texto_min(b['saldo_min'])}")
        for fecha, m, contado in b["tardanzas"]:
            st.caption(f"Tardanza {fecha[8:]}/{fecha[5:7]}: llegó {cron.texto_min(m)} tarde")
        st.caption("De más = tiempo marcado antes de entrar o después de salir. La tardanza va aparte: no se cuenta dos veces. "
                   "Solo horas y minutos; la app no calcula plata ni manda nada a Haberes. Cuentan las marcas hechas con el "
                   "cronograma cargado. El descuento y el pago los define Recursos Humanos con el recibo de sueldo.")
