"""📅 Resumen semanal para Omar y Germán ROC (Edu, 27/12/2026).

Se arma solo con la semana cerrada y se compara con la anterior. Junta lo que ya se guarda con fecha: reportes
(Pedidos Germán), carteles impresos, cargas de cambios de precio de Zafiro y opiniones de clientes.
Reglas: nada de trazabilidad, haberes y Datos clientes Zafiro solo como cantidad (sin tiempos), sin ranking de
personas y sin datos de clientes. Si un dato no está guardado con fecha, no se estima.
"""

from __future__ import annotations

import io
from datetime import date, datetime, timedelta

import pandas as pd

from lector import registro

SOLO_CANTIDAD = ("haberes", "Datos clientes")  # tipos privados: se cuentan, no se miden
FORMATO = registro.FORMATO_FECHA


def semana_cerrada(hoy: date, dia_cierre: int = 6) -> tuple[date, date]:
    """(desde, hasta) de la última semana COMPLETA. dia_cierre = día en que termina (0 lunes … 6 domingo).
    Si hoy es justo el día de cierre, la semana todavía no terminó y se toma la anterior."""
    atras = (hoy.weekday() - dia_cierre) % 7 or 7
    hasta = hoy - timedelta(days=atras)
    return hasta - timedelta(days=6), hasta


def _f(serie: pd.Series) -> pd.Series:
    return pd.to_datetime(serie.astype(str), format=FORMATO, errors="coerce")


def _rango(fechas: pd.Series, desde: date, hasta: date) -> pd.Series:
    return (fechas >= pd.Timestamp(desde)) & (fechas < pd.Timestamp(hasta + timedelta(days=1)))


def _privado(tipo: str) -> bool:
    return any(p.lower() in str(tipo).lower() for p in SOLO_CANTIDAD)


def reportes(pedidos: pd.DataFrame, desde: date, hasta: date) -> dict:
    """Recibidos en la semana, resueltos en la semana, abiertos al cierre, sin respuesta (48 h) y tiempos."""
    vacio = {"recibidos": 0, "resueltos": 0, "abiertos": 0, "sin_respuesta": 0, "tardanza_h": None,
             "mas_rapido_h": None, "mas_lento_h": None, "por_tipo": []}
    if pedidos is None or pedidos.empty:
        return vacio
    d = pedidos.copy()
    d["_f"] = _f(d["fecha"])
    d["_fin"] = _f(d["finalizado_el"])
    d = d[d["_f"].notna()]
    corte = pd.Timestamp(hasta + timedelta(days=1))
    recib = d[_rango(d["_f"], desde, hasta)]
    resu = d[d["_fin"].notna() & _rango(d["_fin"], desde, hasta)]
    # abiertos al cierre: llegaron antes del cierre y no estaban finalizados antes del cierre
    abiertos = d[(d["_f"] < corte) & (d["_fin"].isna() | (d["_fin"] >= corte))]
    espera = (corte - abiertos["_f"]).dt.total_seconds() / 3600
    abiertos_sin_vista = abiertos[abiertos["estado"].isin(["nuevo"])]
    sin_resp = int(((corte - abiertos_sin_vista["_f"]).dt.total_seconds() / 3600 >= 48).sum())
    medibles = resu[~resu["tipo"].map(_privado).astype(bool)]
    horas = (medibles["_fin"] - medibles["_f"]).dt.total_seconds() / 3600
    horas = horas[horas >= 0]
    por_tipo = []
    for tipo in sorted(set(recib["tipo"]) | set(resu["tipo"])):
        r = recib[recib["tipo"] == tipo]
        f = resu[resu["tipo"] == tipo]
        if _privado(tipo):
            h = None
        else:
            x = (f["_fin"] - f["_f"]).dt.total_seconds() / 3600
            x = x[x >= 0]
            h = float(x.mean()) if len(x) else None
        por_tipo.append({"tipo": tipo, "recibidos": len(r), "resueltos": len(f), "tardanza_h": h,
                         "privado": _privado(tipo)})
    del espera
    return {"recibidos": len(recib), "resueltos": len(resu), "abiertos": len(abiertos), "sin_respuesta": sin_resp,
            "tardanza_h": float(horas.mean()) if len(horas) else None,
            "mas_rapido_h": float(horas.min()) if len(horas) else None,
            "mas_lento_h": float(horas.max()) if len(horas) else None, "por_tipo": por_tipo}


def carteles(impresos: pd.DataFrame, cargas: list[dict], desde: date, hasta: date) -> dict:
    """Carteles impresos (suma de cantidad) y cargas de cambios de precio de Zafiro con fecha de carga en la semana."""
    n = 0
    if impresos is not None and not impresos.empty:
        f = _f(impresos["fecha"])
        n = int(pd.to_numeric(impresos.loc[_rango(f, desde, hasta), "cantidad"], errors="coerce").fillna(1).sum())
    cs = [c for c in cargas if desde <= date.fromisoformat(c["carga"]) <= hasta]
    return {"impresos": n, "cargas": len(cs), "articulos": sum(int(c.get("cantidad") or 0) for c in cs)}


def opiniones(exp: pd.DataFrame, desde: date, hasta: date) -> dict:
    """Respuestas, promedio, % de 1 y 2 estrellas, motivos más repetidos y promedio por área. Sin datos del cliente."""
    from collections import Counter

    vacio = {"respuestas": 0, "promedio": None, "pct_bajas": None, "motivos": [], "por_area": []}
    if exp is None or exp.empty:
        return vacio
    d = exp.reindex(columns=registro.COLUMNAS_EXPERIENCIA, fill_value="").copy()
    d["_f"] = _f(d["fecha"])
    d["_p"] = pd.to_numeric(d["puntaje"], errors="coerce")
    d = d[d["_f"].notna() & d["_p"].notna() & _rango(d["_f"], desde, hasta)]
    caritas = d[d["tipo"] != "detalle"]
    if caritas.empty:
        return vacio
    det = d[(d["tipo"] == "detalle") & (d["area"].astype(str).str.strip() != "")]
    motivos = Counter(m.strip() for t in det["motivos"] for m in str(t).split("|") if m.strip())
    areas = [{"area": a, "respuestas": len(g), "promedio": float(g["_p"].mean())} for a, g in det.groupby("area")]
    return {"respuestas": len(caritas), "promedio": float(caritas["_p"].mean()),
            "pct_bajas": 100 * float((caritas["_p"] <= 2).mean()), "motivos": motivos.most_common(3),
            "por_area": sorted(areas, key=lambda x: x["area"])}


def armar(pedidos, impresos, cargas, exp, desde: date, hasta: date) -> dict:
    """Todo el resumen de la semana + el de la anterior para comparar."""
    ant_d, ant_h = desde - timedelta(days=7), hasta - timedelta(days=7)
    return {"desde": desde, "hasta": hasta,
            "actual": {"reportes": reportes(pedidos, desde, hasta), "carteles": carteles(impresos, cargas, desde, hasta),
                       "opiniones": opiniones(exp, desde, hasta)},
            "anterior": {"reportes": reportes(pedidos, ant_d, ant_h), "carteles": carteles(impresos, cargas, ant_d, ant_h),
                         "opiniones": opiniones(exp, ant_d, ant_h)}}


def duracion(horas: float | None) -> str:
    """1 día 6 h · 5 h · 40 min · — (sin dato)."""
    if horas is None:
        return "—"
    minutos = int(round(horas * 60))
    if minutos < 60:
        return f"{minutos} min"
    h = minutos // 60
    if h < 24:
        return f"{h} h"
    d, h = divmod(h, 24)
    return f"{d} día{'s' if d > 1 else ''}" + (f" {h} h" if h else "")


def diferencia(actual, anterior, decimales: int = 0) -> str:
    """▲ +4 · ▼ -2 · = igual · '' si falta alguno de los dos."""
    if actual is None or anterior is None:
        return ""
    dif = round(actual - anterior, decimales)
    if dif == 0:
        return "= igual"
    num = f"{dif:+.{decimales}f}".replace(".", ",")
    return f"{'▲' if dif > 0 else '▼'} {num}"


def lineas(r: dict) -> list[str]:
    """El resumen como texto simple (sirve para la pantalla de respaldo y el PDF)."""
    a, p = r["actual"], r["anterior"]
    f = lambda d: d.strftime("%d/%m")
    ra, rp = a["reportes"], p["reportes"]
    out = [f"Resumen de la semana del {f(r['desde'])} al {f(r['hasta'])} (comparado con la anterior)", "",
           "REPORTES",
           f"Recibidos: {ra['recibidos']} {diferencia(ra['recibidos'], rp['recibidos'])}",
           f"Resueltos: {ra['resueltos']} {diferencia(ra['resueltos'], rp['resueltos'])}",
           f"Siguen abiertos al cierre: {ra['abiertos']} {diferencia(ra['abiertos'], rp['abiertos'])}",
           f"Sin respuesta hace más de 48 h: {ra['sin_respuesta']}",
           f"Tardaron en resolverse (promedio): {duracion(ra['tardanza_h'])} (anterior: {duracion(rp['tardanza_h'])})"]
    if ra["mas_rapido_h"] is not None:
        out.append(f"El más rápido: {duracion(ra['mas_rapido_h'])} · el más lento: {duracion(ra['mas_lento_h'])}")
    for t in ra["por_tipo"]:
        extra = "solo cantidad" if t["privado"] else f"tardó {duracion(t['tardanza_h'])}"
        out.append(f"  {t['tipo']}: {t['recibidos']} recibidos, {t['resueltos']} resueltos, {extra}")
    ca, cp = a["carteles"], p["carteles"]
    out += ["", "CARTELES",
            f"Impresos: {ca['impresos']} {diferencia(ca['impresos'], cp['impresos'])}",
            f"Cargas de cambios de precio de Zafiro: {ca['cargas']} ({ca['articulos']} artículos)"]
    oa, op = a["opiniones"], p["opiniones"]
    out += ["", "OPINIÓN DE CLIENTES"]
    if not oa["respuestas"]:
        out.append("Sin respuestas en la semana.")
    else:
        out.append(f"Promedio: {oa['promedio']:.1f} estrellas {diferencia(oa['promedio'], op['promedio'], 1)} · "
                   f"{oa['respuestas']} respuestas · 1 o 2 estrellas: {oa['pct_bajas']:.0f} %".replace(".", ","))
        if oa["motivos"]:
            out.append("Lo que más se repite: " + ", ".join(f"{m} ({n})" for m, n in oa["motivos"]))
        if oa["respuestas"] < 10:
            out.append("Ojo: hay menos de 10 respuestas, tomalo como orientativo.")
        for x in oa["por_area"]:
            out.append(f"  {x['area']}: {x['promedio']:.1f} ({x['respuestas']})".replace(".", ","))
    out += ["", "Sin datos de trazabilidad, sin datos de clientes y sin ranking de personas."]
    return out


def pdf(r: dict) -> bytes:
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    y = 800
    for i, linea in enumerate(lineas(r)):
        titulo = i == 0 or linea.isupper()
        c.setFont("Helvetica-Bold" if titulo else "Helvetica", 13 if i == 0 else 10.5)
        c.drawString(50, y, linea.replace("▲", "+").replace("▼", "-")[:110])
        y -= 20 if titulo else 15
        if y < 60:
            c.showPage()
            y = 800
    c.save()
    return buf.getvalue()


# ----------------------------------------------------------------------------------------------- pantalla
def mostrar(hoy: datetime | None = None, dia_cierre: int = 6) -> None:
    import streamlit as st

    from lector import zafiro

    hoy = hoy or registro.ahora()
    desde, hasta = semana_cerrada(hoy.date(), dia_cierre)
    atras = st.session_state.get("resumen_atras", 0)
    desde, hasta = desde - timedelta(days=7 * atras), hasta - timedelta(days=7 * atras)
    try:
        r = armar(registro.leer_pedidos(), registro.leer_impresos(), zafiro.cargas(), registro.leer_experiencia(), desde, hasta)
    except Exception as e:  # sin conexión con la planilla: se dice, no se inventa
        st.warning(f"No pude leer la planilla ({type(e).__name__}). Probá de nuevo en un rato.")
        return
    a, p = r["actual"], r["anterior"]
    st.markdown(f"### 📅 Resumen de la semana · {desde:%d/%m} al {hasta:%d/%m}")
    st.caption("Comparado con la semana anterior. Se arma solo con lo que ya está guardado con fecha.")
    ra, rp = a["reportes"], p["reportes"]
    col = st.columns(4)
    col[0].metric("📨 Reportes recibidos", ra["recibidos"], ra["recibidos"] - rp["recibidos"])
    col[1].metric("🟢 Resueltos", ra["resueltos"], ra["resueltos"] - rp["resueltos"])
    col[2].metric("⏳ Siguen abiertos", ra["abiertos"], ra["abiertos"] - rp["abiertos"], delta_color="inverse")
    col[3].metric("🔴 Sin respuesta 48 h", ra["sin_respuesta"])
    st.markdown(f"**⏱️ Tardaron en resolverse:** {duracion(ra['tardanza_h'])} (anterior {duracion(rp['tardanza_h'])})")
    if ra["por_tipo"]:
        st.dataframe(pd.DataFrame([{"Tipo": t["tipo"], "Recibidos": t["recibidos"], "Resueltos": t["resueltos"],
                                    "Tardó (prom.)": "solo cantidad" if t["privado"] else duracion(t["tardanza_h"])}
                                   for t in ra["por_tipo"]]), hide_index=True, use_container_width=True)
    ca, cp = a["carteles"], p["carteles"]
    st.markdown(f"**🏷️ Carteles impresos:** {ca['impresos']} (anterior {cp['impresos']}) · **Cargas de cambios de precio de "
                f"Zafiro:** {ca['cargas']} ({ca['articulos']} artículos)")
    oa, op = a["opiniones"], p["opiniones"]
    if oa["respuestas"]:
        st.markdown(f"**😊 Opinión de clientes:** {oa['promedio']:.1f} ★ (anterior "
                    f"{'—' if op['promedio'] is None else format(op['promedio'], '.1f')}) · {oa['respuestas']} respuestas · "
                    f"1 o 2 ★: {oa['pct_bajas']:.0f} %")
        if oa["motivos"]:
            st.caption("Lo que más se repite: " + ", ".join(f"{m} ({n})" for m, n in oa["motivos"]))
        if oa["respuestas"] < 10:
            st.caption("Hay menos de 10 respuestas: tomalo como orientativo.")
    else:
        st.markdown("**😊 Opinión de clientes:** sin respuestas en la semana.")
    st.caption("Sin datos de trazabilidad, sin datos de clientes y sin ranking de personas.")
    b1, b2 = st.columns(2)
    b1.download_button("📄 Bajar PDF", pdf(r), f"resumen_{desde:%Y%m%d}_{hasta:%Y%m%d}.pdf", "application/pdf")
    if b2.button("◀ Semana anterior" if atras == 0 else "◀ Una semana más atrás", key="resumen_ant"):
        st.session_state["resumen_atras"] = atras + 1
        st.rerun()
    if atras and st.button("▶ Volver a la última", key="resumen_ult"):
        st.session_state["resumen_atras"] = 0
        st.rerun()
