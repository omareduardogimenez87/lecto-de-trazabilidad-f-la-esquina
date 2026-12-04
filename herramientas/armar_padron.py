"""Arma consultas/padron_osdop.json con los Excel de OSDOP del mes (sin datos personales).

Uso:  python herramientas/armar_padron.py CLAVE osdop.xlsx osdop_monotrib.xlsx cob_especiales.xlsx MES
      python herramientas/armar_padron.py isspse CLAVE isspse.xlsx vigente   (hoja "isspse"; fijo hasta nuevo aviso)
Guarda solo un código de cada DNI (ver lector/padron.py) y un código de control de la clave,
para que la app avise si la clave de Secrets es otra. Los Excel NO se suben al repo.
"""

import json
import sys
from pathlib import Path

from openpyxl import load_workbook

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from lector.padron import ARCHIVO, codigo, control  # noqa: E402


def filas(ruta):
    hoja = load_workbook(ruta, read_only=True, data_only=True).worksheets[0]
    todas = list(hoja.iter_rows(values_only=True))
    enc = [str(c or "").split(",")[0].strip().upper() for c in todas[0]]
    return [dict(zip(enc, f)) for f in todas[1:]]


def main(clave, osdop, monotrib, especiales, mes):
    nro_a_dni, listas = {}, {}
    for nombre, ruta in (("OSDOP", osdop), ("OSDOP Monotributo", monotrib)):
        cods = set()
        for f in filas(ruta):
            if f.get("DOC"):
                dni = str(int(f["DOC"]))
                nro_a_dni[str(f.get("NROSDOP") or "").split(".")[0]] = dni
                cods.add(codigo(dni, clave))
        listas[nombre] = sorted(cods)
    especial = set()
    for f in filas(especiales):
        dni = nro_a_dni.get(str(f.get("NROSDOP") or "").split(".")[0])
        if dni:
            especial.add(codigo(dni, clave))
    listas["Cobertura especial"] = sorted(especial)
    ARCHIVO.write_text(json.dumps({"mes": mes, "control": control(clave), "listas": listas}, ensure_ascii=False),
                       encoding="utf-8")
    print({k: len(v) for k, v in listas.items()})


def isspse(clave, ruta, mes):
    """Médicos del convenio ISSPSE: solo el código de cada DNI (columna "Documento")."""
    libro = load_workbook(ruta, read_only=True, data_only=True)
    hoja = libro["isspse"] if "isspse" in libro.sheetnames else libro.worksheets[0]
    todas = list(hoja.iter_rows(values_only=True))
    col = next(i for i, c in enumerate(todas[0]) if str(c or "").strip().lower().startswith("documento"))
    cods = sorted({codigo(str(int(f[col])), clave) for f in todas[1:] if f[col] not in (None, "")})
    destino = ARCHIVO.parent / "padron_isspse.json"
    destino.write_text(json.dumps({"mes": mes, "control": control(clave), "listas": {"ISSPSE": cods}}, ensure_ascii=False),
                       encoding="utf-8")
    print({"ISSPSE": len(cods)})


if __name__ == "__main__":
    if sys.argv[1] == "isspse":
        isspse(*sys.argv[2:5])
    else:
        main(*sys.argv[1:6])
