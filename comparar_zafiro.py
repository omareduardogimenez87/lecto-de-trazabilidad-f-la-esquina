"""Pantalla temporal para Omar (11/12/2026): los 85 productos cuyo precio del Excel de ofertas de
diciembre no coincidía con Zafiro, comparados con el precio de la web de La Esquina (código de
barras exacto). Se baja el catálogo de la web, que desde la app publicada sí llega.
Se puede borrar cuando Omar termine de revisarlos."""
import csv
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import streamlit as st

from lector import miniaturas

ARCHIVO = Path(__file__).parent / "consultas" / "Comparar_Zafiro_Dif.csv"
POR_PAGINA = 200
_catalogo: dict[str, dict] = {}  # EAN sin ceros -> {"web": precio, "antes": tachado}


def filas() -> list[dict]:
    with open(ARCHIVO, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _pagina(n: int):
    return miniaturas._pedir(f"{miniaturas.TIENDA}/api/catalog/shop",
                             {"filters": ["shop"], "page": n, "limit": POR_PAGINA, "sortBy": "name-low-to-high"})


def _productos(datos) -> list:
    """La respuesta de Drubbit trae los productos en data.shop.products."""
    prods = (((datos or {}).get("data") or {}).get("shop") or {}).get("products") if isinstance(datos, dict) else None
    return [p for p in prods or [] if isinstance(p, dict)]


def bajar_catalogo(maximo: int = 40) -> int:
    """Baja el catálogo de la web y arma EAN -> precio. Devuelve cuántos productos leyó."""
    _catalogo.clear()
    leidos = 0

    def una(n):
        try:
            return _productos(_pagina(n))
        except Exception:
            return []

    with ThreadPoolExecutor(max_workers=6) as ex:
        paginas = list(ex.map(una, range(1, maximo + 1)))
    for prods in paginas:
        for p in prods:
            leidos += 1
            for v in p.get("variants") or []:
                if not isinstance(v, dict):
                    continue
                ean = str(v.get("ean") or "").strip().lstrip("0")
                pv = v.get("pvPrice") or {}
                precio = miniaturas._numero(pv.get("price"))
                if ean and precio:
                    antes = miniaturas._numero(pv.get("prevPrice"))
                    _catalogo[ean] = {"web": precio, "antes": antes if antes and antes > precio else None}
    return leidos


def _pesos(x) -> str:
    return "—" if x in (None, "") else "$" + f"{float(x):,.0f}".replace(",", ".")


def mostrar() -> None:
    st.markdown("**🔎 Comparar con la web (11/12) — 85 precios que no coincidían con Zafiro**")
    st.caption("Código de barras exacto. Solo para mirar: no cambia nada.")
    if st.button("🌐 Buscar precios en la web", key="comparar_zafiro_ir"):
        with st.spinner("Bajando el catálogo de la web..."):
            st.session_state["comparar_zafiro_leidos"] = bajar_catalogo()
    leidos = st.session_state.get("comparar_zafiro_leidos")
    if leidos is None:
        return
    if not _catalogo:
        st.warning(f"No pude leer precios de la web (productos leídos: {leidos}). Probá de nuevo en un rato.")
        return
    filas_ = []
    for r in filas():
        w = _catalogo.get(r["ean"])
        zaf = float(r["precio_zafiro"])
        exc = float(r["pvp_excel"])
        web = w["web"] if w else None
        if web is None:
            veredicto = "Sin precio en la web"
        elif abs(web - zaf) <= 1:
            veredicto = "Web = Zafiro"
        elif abs(web - exc) <= 1:
            veredicto = "Web = Excel"
        else:
            veredicto = "Distinto de los dos"
        filas_.append({"Producto": r["descripcion"], "Código": r["ean"], "Excel": _pesos(exc),
                       "Oferta Excel": _pesos(r["pvp_oferta_excel"]), "Zafiro": _pesos(zaf),
                       "Web": _pesos(web), "Web antes": _pesos(w["antes"]) if w else "—", "Resultado": veredicto})
    cuenta = {}
    for f in filas_:
        cuenta[f["Resultado"]] = cuenta.get(f["Resultado"], 0) + 1
    st.markdown("  \n".join(f"- **{k}:** {v}" for k, v in sorted(cuenta.items(), key=lambda x: -x[1])))
    st.dataframe(filas_, hide_index=True, use_container_width=True)
