"""Carga el listado de precios de Zafiro que manda Edu (cada lunes) y arma solo los cambios de la semana.

Uso:  python herramientas/cargar_zafiro.py "Lista Precios.xlsx" [aaaa-mm-dd de carga]

Compara contra consultas/Zafiro_Precios.csv (el listado anterior), anota en consultas/Zafiro_Cambios.csv cada precio que
cambió (anterior, nuevo y la "Fecha Ult. Act." de Zafiro como fecha del cambio) y suma la carga a Zafiro_Cargas.json.
De ahí sale la flecha 🔺/🔻 al escanear: no hace falta pedir otro reporte. Reglas de Edu: solo "Fecha Ult. Act." de 2026 en
adelante y sin precios de relleno (menos de $3). Los cambios de más de 3 veces quedan en la lista de raros para revisar.
"""
import csv
import json
import sys
from datetime import date
from pathlib import Path

import pandas as pd

CONSULTAS = Path(__file__).resolve().parent.parent / "consultas"
PRECIOS, CAMBIOS, CARGAS = CONSULTAS / "Zafiro_Precios.csv", CONSULTAS / "Zafiro_Cambios.csv", CONSULTAS / "Zafiro_Cargas.json"
COLUMNAS = {"ean": ("codigo de barras", "cod. barras", "ean", "barras"), "precio": ("pcio.venta c/imp.", "precio", "pcio.venta"),
            "fecha": ("fecha ult. act.", "fecha"), "descripcion": ("descripcion", "descripción"), "laboratorio": ("laboratorio",),
            "id": ("codigo articulo", "código artículo", "id", "codigo")}


def leer(ruta: str) -> pd.DataFrame:
    df = pd.read_excel(ruta, dtype=str) if ruta.lower().endswith((".xlsx", ".xls")) else pd.read_csv(ruta, dtype=str, sep=None, engine="python")
    bajas = {c.strip().lower(): c for c in df.columns}
    cols = {}
    for destino, opciones in COLUMNAS.items():
        origen = next((bajas[o] for o in opciones if o in bajas), None)
        if origen is None and destino in ("ean", "precio", "fecha"):
            raise SystemExit(f"No encuentro la columna de {destino}. Columnas del archivo: {list(df.columns)}")
        cols[destino] = df[origen] if origen else ""
    out = pd.DataFrame(cols).fillna("")
    out["precio"] = out["precio"].str.replace(".", "", regex=False).str.replace(",", ".", regex=False) if out["precio"].str.contains(",").any() else out["precio"]
    iso = out["fecha"].str.match(r"\d{4}-\d{2}-\d{2}").all()  # 2026-12-29 o 29/12/2026
    out["fecha"] = pd.to_datetime(out["fecha"], dayfirst=not iso, errors="coerce").dt.strftime("%Y-%m-%d")
    out = out[out["fecha"].fillna("") >= "2026-01-01"]
    out["precio_n"] = pd.to_numeric(out["precio"], errors="coerce")
    return out[out["precio_n"] >= 3]


def main(ruta: str, carga: str) -> None:
    nuevo = leer(ruta)
    viejo = pd.read_csv(PRECIOS, dtype=str, keep_default_na=False)
    antes = dict(zip(viejo["ean"], pd.to_numeric(viejo["precio"], errors="coerce")))
    cambios, raros, nuevos = [], [], 0
    for r in nuevo.itertuples():
        a = antes.get(r.ean)
        if a is None:
            nuevos += 1
        elif abs(a - r.precio_n) > 0.005:
            fila = [carga, r.ean, r.id, r.descripcion, r.laboratorio, f"{a:.2f}", f"{r.precio_n:.2f}", r.fecha]
            (raros if max(a, r.precio_n) / min(a, r.precio_n) > 3 else cambios).append(fila)
    nuevo_csv = pd.concat([viejo, nuevo[["ean", "precio", "fecha", "descripcion", "laboratorio", "id"]].astype(str)]) \
        .drop_duplicates("ean", keep="last")
    nuevo_csv.to_csv(PRECIOS, index=False)
    existe = CAMBIOS.exists()
    with open(CAMBIOS, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if not existe:
            w.writerow(["carga", "ean", "id", "descripcion", "laboratorio", "anterior", "nuevo", "fecha_cambio"])
        w.writerows(cambios)
    cargas = json.loads(CARGAS.read_text(encoding="utf-8")) if CARGAS.exists() else {"cargas": []}
    fechas = [x["fecha"] for x in map(lambda c: {"fecha": c[7]}, cambios)] or [carga]
    cargas["cargas"].append({"carga": carga, "desde": min(fechas), "hasta": max(fechas), "cantidad": len(cambios),
                             "nota": f"Listado completo del {carga}: {len(cambios)} cambios, {nuevos} nuevos, {len(raros)} raros retenidos"})
    CARGAS.write_text(json.dumps(cargas, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(cambios)} cambios, {nuevos} artículos nuevos, {len(raros)} raros (cambio de más de 3 veces: revisar, no se anotaron).")
    for fila in raros[:20]:
        print("  RARO:", fila[1], fila[3], fila[5], "->", fila[6])


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else date.today().isoformat())
