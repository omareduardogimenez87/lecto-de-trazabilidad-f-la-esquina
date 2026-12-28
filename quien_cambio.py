"""🕵️ Trazabilidad de precios (pedido de Edu, 18/12/2026): lista fácil de leer, solo para Omar.

Cada precio cargado o corregido en la app queda anotado con quién, qué producto, precio anterior y nuevo,
y día y hora (lector.registro.leer_cambios). Los saltos grandes llevan ⚠️ para encontrar rápido un error.
"""
from __future__ import annotations

from datetime import datetime

import pandas as pd
import streamlit as st

from lector import registro

AVISO_PORCENTAJE = 30  # un cambio de más de 30 % se marca con ⚠️
PERIODOS = {"hoy": "📅 Hoy", "semana": "🗓️ 7 días", "todo": "📚 Todo"}


@st.cache_data(ttl=60, show_spinner=False)
def _leer() -> pd.DataFrame:
    return registro.leer_cambios()


def olvidar() -> None:
    _leer.clear()


def _plata(valor) -> str:
    n = registro._numero(valor)
    return "—" if n is None else "$" + f"{n:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".").removesuffix(",00")


def variacion(anterior, nuevo) -> float | None:
    """Cambio en %, o None si no había precio anterior."""
    a, n = registro._numero(anterior), registro._numero(nuevo)
    if not a or n is None:
        return None
    return (n - a) / a * 100


def filtrar(df: pd.DataFrame, periodo: str, ahora: datetime) -> pd.DataFrame:
    if df.empty:
        return df
    fechas = pd.to_datetime(df["fecha"], format=registro.FORMATO_FECHA, errors="coerce")
    df = df.assign(_f=fechas)
    if periodo == "hoy":
        df = df[df["_f"] >= datetime.combine(ahora.date(), datetime.min.time())]
    elif periodo == "semana":
        desde = datetime.combine(ahora.date(), datetime.min.time()) - pd.Timedelta(days=6)
        df = df[df["_f"] >= desde]
    return df.sort_values("_f", ascending=False)


def linea(f) -> str:
    """Una tarjeta en texto: quién y cuándo, producto, antes → ahora."""
    import html

    def t(x):
        return html.escape(str(x or "")).replace("$", "\\$")

    cuando = f["_f"].strftime("%d/%m %H:%M") if pd.notna(f["_f"]) else t(f["fecha"])
    producto = t(f["producto"]) + (f" {t(f['presentacion'])}" if f["presentacion"] else "")
    var = variacion(f["anterior"], f["nuevo"])
    if var is None:
        cambio = f"**{_plata(f['nuevo'])}** (primer precio cargado)".replace("$", "\\$")
    else:
        flecha = "subió" if var > 0 else "bajó"
        aviso = " ⚠️" if abs(var) > AVISO_PORCENTAJE else ""
        cambio = f"{_plata(f['anterior'])} → **{_plata(f['nuevo'])}** · {flecha} {abs(var):.0f} %{aviso}".replace("$", "\\$")
    return f"🕒 **{cuando}** · **{t(f['usuario'])}** · {t(f['accion'])}  \n{producto}  \n{cambio}"


def mostrar(donde: str = "omar", abierto: bool = False) -> None:
    with st.expander("🕵️ Trazabilidad de precios", key=f"quien_cambio_{donde}", expanded=abierto):
        k = f"cambios_periodo_{donde}"
        if not st.session_state.get(k):
            st.session_state[k] = "hoy"
        st.segmented_control("Período", list(PERIODOS), key=k, format_func=PERIODOS.get,
                             label_visibility="collapsed", width="stretch")
        df = filtrar(_leer(), st.session_state.get(k) or "hoy", registro.ahora())
        if df.empty:
            st.caption("Nadie cambió precios en este período.")
            return
        solo_raros = st.toggle(f"⚠️ Solo cambios de más de {AVISO_PORCENTAJE} %", key=f"cambios_raros_{donde}")
        n = 0
        for _, f in df.iterrows():
            var = variacion(f["anterior"], f["nuevo"])
            if solo_raros and (var is None or abs(var) <= AVISO_PORCENTAJE):
                continue
            n += 1
            if n > 100:
                st.caption("Se muestran los últimos 100. Para ver todos, bajá el Excel.")
                break
            st.markdown(linea(f))
            st.divider()
        salida = df.drop(columns=["_f"]).rename(columns={
            "fecha": "Fecha", "usuario": "Quién", "codigo": "Código", "producto": "Producto",
            "presentacion": "Presentación", "anterior": "Precio anterior", "nuevo": "Precio nuevo", "accion": "Qué hizo"})
        st.download_button("📥 Bajar Excel", salida.to_csv(index=False, sep=";").encode("utf-8-sig"),
                           file_name="trazabilidad_de_precios.csv", mime="text/csv", key=f"cambios_bajar_{donde}")
