"""Arma consultas/Vademecum_OSDOP.csv con la pestaña "vademecum osdop" del Excel de OSDOP.

Uso:  python herramientas/armar_vademecum_osdop.py "PADRONES OSDOP.xlsx"
Lee SOLO la pestaña "vademecum osdop" (las demás tienen datos personales y no se tocan).
El archivo de OSDOP no trae código de barras: se completa con el vademécum de Vale Salud cuando el
troquel coincide; si no, queda vacío (se busca por nombre). Un producto con dos filas (General 40 % y
Crónicos 70 %) queda en una sola fila: "Cobertura General del 40 % · Cobertura Crónicos del 70 %".
"""

import csv
import re
import sys
from pathlib import Path

from openpyxl import load_workbook

CARPETA = Path(__file__).resolve().parent.parent / "consultas"
SALIDA = CARPETA / "Vademecum_OSDOP.csv"

FORMAS = {
    "COMPRIMIDOS": "comp.", "COMPRIMIDOS SUBLINGUALES": "comp.subl.", "CAPSULAS": "caps.", "JARABE/TONICO": "jbe.",
    "SUSPENSION": "susp.", "GOTAS": "gts.", "POMADA": "pda.", "AMPOLLA": "amp.", "INYECTABLE": "iny.",
    "SOLUCION": "sol.", "SUPOSITORIOS": "sup.", "AEROSOL/SPRAY": "spray", "SOBRES": "sobres", "POLVO": "polvo",
    "CREMA": "crema", "GEL": "gel", "COLIRIO": "colirio",
}


def porcentaje(obs: str) -> str:
    """Observación de OSDOP -> texto corto que muestra la app."""
    o = obs.strip().upper().replace("Á", "A")
    n = re.search(r"(\d+)\s*%", o)
    pct = f"{n.group(1)} %" if n else ""
    if o.startswith("GENERAL"):
        return f"Cobertura General del {pct}"
    if o.startswith("CRONICOS"):
        return f"Cobertura Crónicos del {pct}"
    if o.startswith("REQUIERE AUTORIZACION CRO"):
        return f"Cobertura Crónicos del {pct}, requiere autorización"
    if o.startswith("REQUIERE AUTORIZACION"):
        return "Requiere autorización"
    if "LECHES" in o:
        return "100 % leches, con autorización"
    if o.startswith("TIRAS"):
        return "Tiras, agujas y lancetas con autorización"
    if o.startswith("COBERTURA"):
        return pct
    return obs.strip().capitalize()


def barras_de_vale_salud() -> dict[str, tuple[str, str]]:
    """troquel -> (código de barras, laboratorio como lo escribe Vale Salud, con mayúsculas y tildes)."""
    ruta = CARPETA / "Vademecum_Vale_Salud.csv"
    if not ruta.exists():
        return {}
    with ruta.open(encoding="utf-8-sig", newline="") as f:
        return {r["Troquel"].strip(): (r["Código Barra"].strip(), r.get("Laboratorio", "").strip())
                for r in csv.DictReader(f, delimiter=";") if r.get("Troquel") and r.get("Código Barra")}


def main(excel: str) -> None:
    hoja = load_workbook(excel, read_only=True, data_only=True)["vademecum osdop"]
    filas = [f for f in list(hoja.iter_rows(values_only=True))[1:] if f[4]]
    barras = barras_de_vale_salud()
    productos: dict[str, dict] = {}
    for f in filas:
        _reg, _csf, troquel, droga, nombre, potencia, contenido, forma, lab, obs = (
            "" if c is None else str(c).strip() for c in f[:10])
        p = productos.setdefault(troquel, {"nombre": nombre, "potencia": potencia, "contenido": contenido,
                                           "forma": forma, "lab": lab, "droga": droga, "pct": []})
        texto = porcentaje(obs)
        if texto and texto not in p["pct"]:
            p["pct"].append(texto)
    with SALIDA.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["Nombre", "Presentacion", "Potencia", "Laboratorio", "Monodroga", "Troquel", "Código Barra",
                    "%Cobertura"])
        for troquel, p in productos.items():
            forma = FORMAS.get(p["forma"], p["forma"].lower())
            pres = " ".join(x for x in (p["potencia"].lower(), forma) if x)
            if p["contenido"]:
                pres += f" x {p['contenido']}"
            pct = sorted(p["pct"], key=lambda t: (0 if "General" in t else 1, t))  # general primero
            barra, lab_vs = barras.get(troquel, ("", ""))
            w.writerow([p["nombre"], pres, p["potencia"], lab_vs or p["lab"], p["droga"], troquel, barra,
                        " · ".join(pct)])
    print(f"{len(productos)} productos; {sum(t in barras for t in productos)} con código de barras")


if __name__ == "__main__":
    main(sys.argv[1])
