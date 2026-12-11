"""📝 Lista a confirmar (pedido de Omar, 11/12/2026).

Los precios que no cerraban entre el Excel de comercial y Zafiro (Zafiro = precio regular real) y los que no
tienen precio regular. Todos vienen tildados y el precio se escribe directo en la fila. Al guardar, lo tildado
pasa a la lista final (precios aprobados, que mandan sobre los Excel y Word) y deja de aparecer acá.
"""
import csv
from pathlib import Path

import streamlit as st

from lector import registro

ARCHIVO = Path(__file__).parent / "consultas" / "Lista_A_Confirmar.csv"
MARCA = "Lista a confirmar"
MARCA_SIN = "Productos sin precio"
ARCHIVO_ZAFIRO = Path(__file__).parent / "consultas" / "Zafiro_Precios.csv"
GRUPOS = {"Raros": "⚠️ Raros (diferencia grande)", "Dudosos": "🤔 Dudosos (diferencia chica)",
          "Sin precio": "💲 Sin precio en Zafiro", "Con Zafiro": "✅ Con precio de Zafiro",
          "Sin Zafiro": "💲 Sin precio en Zafiro ($0)", "OTC sin precio regular": "🧴 Ofertas OTC (sin precio regular)",
          "Unificados": "🔗 Verificar: mismo artículo con otro código en Zafiro"}


def _num(x) -> float | None:
    try:
        return float(x) if str(x).strip() != "" else None
    except ValueError:
        return None


def filas() -> list[dict]:
    with open(ARCHIVO, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def porcentaje_inicial(r: dict) -> float:
    """% de descuento con que arranca la fila: el del Excel o, si trae precio fijo, el real contra Zafiro."""
    z, pct, fijo = _num(r["zafiro"]) or 0, _num(r["pct"]), _num(r["precio_fijo"])
    if pct is not None:
        return round(pct * 100, 1)
    if fijo and z:
        return round((1 - fijo / z) * 100, 3)
    return 0.0


def paga(regular: float, pct: float) -> float:
    return round(regular * (1 - pct / 100), 2)


def para_guardar(r: dict, regular: float, pct: float, valido: str, marca: str = MARCA) -> dict:
    return {"codigo": r["ean"], "producto": r["producto"], "presentacion": r["presentacion"],
            "laboratorio": r["laboratorio"], "oferta": r["oferta"] or "Descuento",
            "descuento": f"{pct / 100:.4f}" if pct else "", "precio": f"{regular:.2f}",
            "desde": r["desde"], "hasta": r["hasta"],
            "nota": f"{marca}: Zafiro es el precio regular; confirmado por {valido}"}


def ya_guardados(borradores: list[dict]) -> set[str]:
    return {str(b.get("codigo", "")).lstrip("0") for b in borradores
            if b.get("estado") == "aprobado" and (MARCA in str(b.get("nota", "")) or MARCA_SIN in str(b.get("nota", "")))}


def zafiro() -> dict[str, float]:
    """Precio regular de Zafiro (11/12/2026) por código de barras exacto, de los artículos de las listas de la app."""
    if not ARCHIVO_ZAFIRO.exists():
        return {}
    with open(ARCHIVO_ZAFIRO, encoding="utf-8") as f:
        return {r["ean"]: float(r["precio"]) for r in csv.DictReader(f) if r.get("precio")}


def filas_sin_precio(lista, dia, precios_cargados: dict) -> list[dict]:
    """Los artículos con oferta vigente y código, sin precio regular (ni Excel ni temporal ni aprobado), con el
    precio de Zafiro de arranque si el código es el mismo; si no, $0 listo para escribir."""
    from lector import ofertas

    z, vistos, filas = zafiro(), set(), []
    for o in sorted(lista, key=lambda o: (o.laboratorio or "", o.producto)):
        c = ofertas.solo_digitos(o.codigo).lstrip("0")
        if not c or c in vistos or o.vigencia(dia) != "vigente" or o.precio is not None or o.precio_oferta is not None:
            continue
        if c in precios_cargados:
            continue
        vistos.add(c)
        filas.append({"ean": c, "producto": o.producto, "presentacion": o.presentacion, "laboratorio": o.laboratorio,
                      "zafiro": z.get(c, 0), "pvp_excel": "", "oferta": o.oferta or "Descuento",
                      "pct": o.descuento if o.descuento is not None else "", "precio_fijo": "",
                      "grupo": "Con Zafiro" if z.get(c) else "Sin Zafiro",
                      "desde": o.desde.strftime("%d/%m/%Y") if o.desde else "",
                      "hasta": o.hasta.strftime("%d/%m/%Y") if o.hasta else ""})
    return filas


def mostrar(quien: str, al_guardar=None, propias: list[dict] | None = None, clave: str = "confirmar",
            marca: str = MARCA) -> None:
    """propias: filas armadas por quien llama (Productos sin precio); si no, las de la lista a confirmar."""
    st.caption("Zafiro es el precio **regular**; el descuento se aplica aparte. Todo viene tildado: si está bien, "
               "dejalo; si no, corregí el precio o el %. Al guardar pasa a la lista final.")
    try:
        hechos = ya_guardados(registro.leer_borradores().to_dict("records"))
    except Exception:
        hechos = set()
    todas = [r for r in (filas() if propias is None else propias) if r["ean"].lstrip("0") not in hechos]
    if not todas:
        st.success("No queda nada por confirmar. 🎉")
        return
    cuenta = {g: sum(1 for r in todas if r["grupo"] == g) for g in GRUPOS}
    grupo = st.radio("Lista", [g for g in GRUPOS if cuenta[g]], horizontal=True, key=f"{clave}_grupo",
                     format_func=lambda g: f"{GRUPOS[g]} ({cuenta[g]})")
    buscar = st.text_input("🔎 Buscar por nombre, laboratorio o código", key=f"{clave}_buscar").strip().lower()
    labs = ["Todos"]
    if propias is not None:  # Productos sin precio: se puede separar por laboratorio (Omar, 11/12/2026)
        cuantos = {}
        for r in todas:
            if r["grupo"] == grupo:
                cuantos[r["laboratorio"] or "Sin laboratorio"] = cuantos.get(r["laboratorio"] or "Sin laboratorio", 0) + 1
        labs = ["Todos"] + sorted(cuantos)
        lab = st.selectbox("🏭 Laboratorio", labs, key=f"{clave}_lab",
                           format_func=lambda x: x if x == "Todos" else f"{x} ({cuantos[x]})")
    else:
        lab = "Todos"
    sel = [r for r in todas if r["grupo"] == grupo and (lab == "Todos" or (r["laboratorio"] or "Sin laboratorio") == lab)
           and (not buscar or buscar in
           f"{r['producto']} {r['presentacion']} {r['laboratorio']} {r['ean']}".lower())]
    vuelta = st.session_state.get(f"{clave}_vuelta", 0)
    tabla = [{"✔ Confirmar": True, "Producto": f"{r['producto']} {r['presentacion']}".strip(), "Código": r["ean"],
              "Precio regular $": _num(r["zafiro"]) or 0.0, "% descuento": porcentaje_inicial(r),
              "Oferta del Excel $": _num(r["precio_fijo"])}
             for r in sel]
    editada = st.data_editor(
        tabla, hide_index=True, use_container_width=True, key=f"{clave}_tabla_{grupo}_{vuelta}_{buscar}_{lab}",
        disabled=["Producto", "Código", "Oferta del Excel $"],
        column_config={"✔ Confirmar": st.column_config.CheckboxColumn(width="small"),
                       "Precio regular $": st.column_config.NumberColumn(min_value=0, format="%.2f", step=1),
                       "% descuento": st.column_config.NumberColumn(min_value=0, max_value=100, format="%.1f", step=1),
                       "Oferta del Excel $": st.column_config.NumberColumn(format="%.2f")})
    tildadas = [(r, e) for r, e in zip(sel, editada) if e["✔ Confirmar"]]
    listas = [(r, e) for r, e in tildadas if (e["Precio regular $"] or 0) > 0]
    sin_precio = len(tildadas) - len(listas)
    if sin_precio:
        st.warning(f"{sin_precio} tildado(s) tienen precio $0: escribí el precio o se quedan sin guardar.")
    if listas:
        st.markdown("**Cómo quedan:** " + " · ".join(
            f"{e['Producto'][:28]}: ${paga(e['Precio regular $'], e['% descuento']):,.0f}".replace(",", ".")
            for r, e in listas[:4]) + (" · …" if len(listas) > 4 else ""))
    if st.button(f"💾 Guardar {len(listas)} confirmado(s) en la lista final", key=f"{clave}_guardar",
                 type="primary", disabled=not listas, use_container_width=True):
        n = registro.guardar_aprobados(
            [para_guardar(r, float(e["Precio regular $"]), float(e["% descuento"] or 0), quien, marca) for r, e in listas],
            quien)
        st.session_state[f"{clave}_vuelta"] = vuelta + 1
        if al_guardar:
            al_guardar()
        st.toast(f"💾 Quedaron {n} en la lista final.")
        st.rerun()
