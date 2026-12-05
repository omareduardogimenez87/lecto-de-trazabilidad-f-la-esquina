"""🎟️ Resumen de descuentos por laboratorio (pedido de Omar, 5/12/2026).

Se arma solo con lo cargado (códigos de la base de consultas, Excel de proveedores y Excel del mes de
Perfu/Salón), así se actualiza cuando se suben los archivos nuevos. Va en Gestión de Precios y en
📌 Accesos rápidos del Asistente.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import date

import streamlit as st

from lector import bonos, carteles, consultas, ofertas, proveedores


def _mtime(ruta) -> float:
    try:
        return ruta.stat().st_mtime
    except OSError:
        return 0.0


def _rango(pcts: set[int]) -> str:
    pcts = sorted(p for p in pcts if p)
    if not pcts:
        return "sin %"
    return f"{pcts[0]}%" if pcts[0] == pcts[-1] else f"{pcts[0]} a {pcts[-1]}%"


@st.cache_data(show_spinner=False, ttl=3600)
def texto(dia: date, m_consultas: float, m_prov: float, m_mes: float) -> str:
    partes: list[str] = []
    # 1) Códigos para escanear
    try:
        lista = bonos.leer()
    except Exception:
        lista = []
    if lista:
        filas = []
        for b in lista:
            marcas = f" ({b.marcas})" if b.marcas else ""
            extra = " · ✅ aplica descuento, el % se ve en Zafiro" if b.sin_porcentaje_cargado else ""
            codigo = f"`{b.codigo}`" if b.tiene_codigo else b.codigo.lower()
            filas.append(f"- **{b.laboratorio}**{marcas}: {codigo}{extra}")
        partes.append("**🎟️ Códigos para escanear el descuento**\n" + "\n".join(filas))
    # 2) Ofertas Proveedores/Laboratorio
    try:
        prov = proveedores.vigentes(proveedores.leer(hoy=dia).ofertas, dia)
    except Exception:
        prov = []
    if prov:
        por_lab: dict[str, dict] = defaultdict(lambda: {"pct": set(), "como": set(), "hasta": set()})
        for o in prov:
            d = por_lab[o.laboratorio or "—"]
            d["pct"].add(round((o.descuento or 0) * 100))
            d["como"].add(carteles._como_se_aplica(o))
            if o.hasta:
                d["hasta"].add(o.hasta)
        filas = []
        for lab, d in sorted(por_lab.items()):
            hasta = f" · hasta el {max(d['hasta']):%d/%m}" if d["hasta"] else ""
            filas.append(f"- **{lab}**: {_rango(d['pct'])} · {' / '.join(sorted(d['como']))}{hasta}")
        partes.append(f"**{proveedores.NOMBRE}** (el % va por artículo)\n" + "\n".join(filas))
    # 3) Toda la línea en Perfu/Salón
    try:
        mes = [o for o in ofertas.leer_mes(hoy=dia) if not o.codigo and o.vigencia(dia) == "vigente"]
    except Exception:
        mes = []
    if mes:
        por_pct: dict[int, list[str]] = defaultdict(list)
        hasta = max((o.hasta for o in mes if o.hasta), default=None)
        for o in mes:
            nombre = o.producto.title()
            if nombre not in por_pct[round((o.descuento or 0) * 100)]:
                por_pct[round((o.descuento or 0) * 100)].append(nombre)
        filas = [f"- **{p}%**: " + ", ".join(sorted(n)) for p, n in sorted(por_pct.items(), reverse=True)]
        partes.append(f"**🛍️ Toda la línea en {carteles.NOMBRE_MES}**"
                      + (f" (hasta el {hasta:%d/%m})" if hasta else "") + "\n" + "\n".join(filas))
    if not partes:
        return "Todavía no hay descuentos cargados."
    return "\n\n".join(partes)


def mostrar(dia: date, lugar=None) -> None:
    """El botón chico desplegable con el resumen."""
    with (lugar or st).popover("🎟️ Descuentos por laboratorio", use_container_width=True):
        st.markdown(texto(dia, _mtime(consultas.ARCHIVO), _mtime(proveedores.ARCHIVO), _mtime(ofertas.ARCHIVO_MES)))
