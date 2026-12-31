"""Suma una tanda nueva de ofertas de sucursales (el Excel de comercial) debajo de las que ya están, sin reemplazar nada.

Uso:  python herramientas/agregar_tanda_sucursales.py "OFERTAS SUCURSALES.xlsx" 04-01 17-01 "OFERTAS ENERO SUCURSALES"

- Copia SOLO la primera hoja y SOLO las 7 columnas de ofertas (Id, Descripción, Cod. Barra, Proveedor, PVP, OFERTA,
  PVP oferta). Las otras hojas del archivo (Detalle con costos, Hoja1) no se copian: los costos no van al repo ni a la app.
- Antes de sumar, corré herramientas/guardar_tanda_anterior.py (guarda lo que vence para "Carteles a retirar").
- Anota la fecha de carga en consultas/Cargas_Ofertas.json (el botón la muestra).
"""
import json
import sys
from datetime import date
from pathlib import Path

from openpyxl import load_workbook

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
DESTINO = RAIZ / "consultas" / "Ofertas_Mes_Sucursales.xlsx"
CARGAS = RAIZ / "consultas" / "Cargas_Ofertas.json"


def main(origen: str, desde: str, hasta: str, titulo: str) -> None:
    hoja = load_workbook(origen, read_only=True, data_only=True).worksheets[0]
    filas = [tuple(f[:7]) for f in hoja.iter_rows(values_only=True)]
    wb = load_workbook(DESTINO)
    ws = wb.worksheets[0]
    ws.append([None] * 7)
    ws.append([f"{titulo} (vigencia {desde} al {hasta} inclusive)"])
    for f in filas:
        if any(c is not None for c in f):
            ws.append(list(f))
    wb.save(DESTINO)
    cargas = json.loads(CARGAS.read_text(encoding="utf-8")) if CARGAS.exists() else {}
    from lector.ofertas import anio_cercano
    d, m = (int(x) for x in desde.split("-"))
    inicio = f"{anio_cercano(d, m, date.today())}-{m:02d}-{d:02d}"
    for k in ("mes", "dosx1"):  # una fecha de carga por tanda: {"inicio de la tanda": "fecha de carga"}
        previa = cargas.get(k)
        cargas[k] = {**(previa if isinstance(previa, dict) else {}), inicio: date.today().isoformat()}
    CARGAS.write_text(json.dumps(cargas), encoding="utf-8")
    print(f"{len(filas)} filas sumadas a {DESTINO.name} ({desde} al {hasta})")


if __name__ == "__main__":
    if len(sys.argv) != 5:
        raise SystemExit(__doc__)
    main(*sys.argv[1:])
