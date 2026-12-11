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
    grupos = {"✅ Coinciden": [], "⚠️ Raros o sin precio": [], "🤔 Dudosos": []}
    for r in filas():
        w = _catalogo.get(r["ean"])
        zaf, exc = float(r["precio_zafiro"]), float(r["pvp_excel"])
        web = w["web"] if w else None
        fila = {"Producto": r["descripcion"], "Código": r["ean"], "Excel": _pesos(exc),
                "Oferta Excel": _pesos(r["pvp_oferta_excel"]), "Zafiro": _pesos(zaf),
                "Zafiro actualizado": r["fecha_zafiro"], "Web": _pesos(web),
                "Web antes": _pesos(w["antes"]) if w else "—"}
        if web is None:
            grupos["⚠️ Raros o sin precio"].append({**fila, "Por qué": "No tiene precio en la web"})
        elif abs(web - zaf) <= 1:
            grupos["✅ Coinciden"].append({**fila, "Por qué": "Web = Zafiro"})
        elif abs(web - exc) <= 1:
            grupos["🤔 Dudosos"].append({**fila, "Por qué": "Web = Excel: Zafiro puede estar viejo"})
        elif abs(web - zaf) / zaf > 0.15:
            grupos["⚠️ Raros o sin precio"].append({**fila, "Por qué": "Web, Zafiro y Excel muy distintos"})
        else:
            grupos["🤔 Dudosos"].append({**fila, "Por qué": "Web cerca de Zafiro pero no igual (menos de 15%)"})
    st.download_button("⬇️ Bajar los 3 listados en Excel", _excel(grupos), "Comparar_Zafiro_Web.xlsx",
                       mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                       key="comparar_zafiro_xlsx")
    for tab, (nombre, lista) in zip(st.tabs([f"{n} ({len(l)})" for n, l in grupos.items()]), grupos.items()):
        with tab:
            if lista:
                st.dataframe(lista, hide_index=True, use_container_width=True)
            else:
                st.caption("Ninguno.")


def _excel(grupos: dict) -> bytes:
    import io

    from openpyxl import Workbook

    libro = Workbook()
    libro.remove(libro.active)
    for nombre, lista in grupos.items():
        hoja = libro.create_sheet(nombre.split(" ", 1)[1][:28].replace("/", "-"))
        cols = list(lista[0]) if lista else ["Producto"]
        hoja.append(cols)
        for f in lista:
            hoja.append([f[c] for c in cols])
        for letra, ancho in zip("ABCDEFGHIJ", (42, 15, 11, 12, 11, 17, 11, 11, 40, 10)):
            hoja.column_dimensions[letra].width = ancho
    salida = io.BytesIO()
    libro.save(salida)
    return salida.getvalue()
