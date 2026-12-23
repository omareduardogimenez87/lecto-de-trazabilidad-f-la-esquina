"""Arma consultas/padron_isspse.json en TU PC, pidiendo la clave sin mostrarla (no se pega en ningún chat).

Uso (abrí cmd en la carpeta de instalación):
    python herramientas/actualizar_isspse.py "C:\\ruta\\DICIEMBRE 2026.xlsx" 2026-12
El Excel trae una fila por concepto (la misma persona sale varias veces): se cuenta cada DNI una sola vez.
Controla que la clave sea la de siempre (compara con el archivo actual) y cuenta altas y bajas.
Guarda solo códigos de DNI; el Excel no se sube a ningún lado.
"""

import getpass
import json
import sys
from pathlib import Path

from openpyxl import load_workbook

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from lector.padron import ARCHIVO, codigo, control  # noqa: E402

DESTINO = ARCHIVO.parent / "padron_isspse.json"


def dnis(ruta):
    libro = load_workbook(ruta, read_only=True, data_only=True)
    filas = list(libro.worksheets[0].iter_rows(values_only=True))
    col = next(i for i, c in enumerate(filas[0]) if str(c or "").strip().lower().startswith("documento"))
    return sorted({str(int(f[col])) for f in filas[1:] if f[col] not in (None, "")})


def main(ruta, mes):
    clave = getpass.getpass("Clave del padrón (padron_clave; no se ve al escribir): ").strip()
    anterior = json.loads(DESTINO.read_text(encoding="utf-8")) if DESTINO.exists() else {}
    if anterior.get("control") and anterior["control"] != control(clave):
        sys.exit("La clave no coincide con la que armó el padrón actual. No se guardó nada: revisala.")
    cods = sorted({codigo(d, clave) for d in dnis(ruta)})
    viejos = set(anterior.get("listas", {}).get("ISSPSE", []))
    DESTINO.write_text(json.dumps({"mes": mes, "control": control(clave), "listas": {"ISSPSE": cods}},
                                  ensure_ascii=False), encoding="utf-8")
    print(f"Listo: {len(cods)} DNI. Altas: {len(set(cods) - viejos)}. Bajas: {len(viejos - set(cods))}.")
    print(f"Archivo: {DESTINO}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
