"""Ofertas "toda la línea" de un laboratorio que valen solo para algunos rubros (Edu, 28/12/2026).

El 50% de Algabo del Excel de comercial figura en cuatro lugares: "ALGABO CAPILARES", "ALGABO" en Dentales,
"ALGABO" en Dermo - Dermo masivo y "ALGABO JAB PASTILLA". No vale para todo lo que fabrica Algabo: por ejemplo el
alcohol en gel (primeros auxilios), los pañales, los hisopos o la línea Vais no tienen oferta.

Cada producto de Zafiro se clasifica por su descripción:
  - rubro con oferta ("Capilares", "Dentales", "Dermo - Dermo Masivo", "Jabones"): lleva la oferta de ese rubro.
  - "" y estado "sin": rubro sin oferta (primeros auxilios, pañales, limpieza...), no lleva oferta.
  - "" y estado "dudoso": no se sabe; no lleva oferta hasta que Edu lo confirme.
"""

from __future__ import annotations

import re

from .ofertas import normalizar

# Laboratorios (nombre plano de Zafiro) cuya oferta de línea va por rubro.
LABS_POR_RUBRO = ("algabo", "ena")

CAPILARES, DENTALES, DERMO, JABONES = "Capilares", "Dentales", "Dermo - Dermo Masivo", "Jabones"
PROTECCION = "Proteccion Femenina"
# Marcas del laboratorio que tienen su propia oferta en el Excel (además de "ALGABO").
MARCAS = ("algabo", "asana", "go to be")
NUTRICION = "Alimentos - Nutricion"
MARCAS_DE = {"algabo": MARCAS, "ena": ("ena",)}

# Sin oferta con seguridad (no entran en ningún rubro con oferta).
_SIN = [
    ("Primeros auxilios (alcohol, sanitizantes)", r"saniti|(?<!s/)(?<!sin )alcohol|sanit "),
    ("Primeros auxilios (hisopos, algodón)", r"hisopo|algodon|pompon|panos algodon"),
    ("Pañales", r"panal|pants"),
    ("Limpieza del hogar y repelentes (Vais)", r"\bvais\b|repel"),
    ("Tester", r"^tester"),
    ("Solares (Cocoa Beach)", r"^cocoa"),
]

# Con oferta con seguridad.
_CON = [
    (CAPILARES, r"crema peinar|spray fij|\bgel (ext|ef|titanium|chrome|silver)|\b(sh|ac|aco|acond|shampoo)\b"),
    (DENTALES, r"enj(uague)? bucal|hilo dental"),
    (JABONES, r"jab de tocador|jabon pastilla"),
    (DERMO, r"^algabo (cream|crema|agua micelar|barro|bano natural)|^algabo crem facial|^go to be"),
    (PROTECCION, r"^asana"),
]

# Líneas infantiles y personajes: no se sabe a qué rubro del Excel pertenecen.
_INFANTIL = r"baby|kids|set |spider|avengers|frozen|hello kitt|paw patrol|star wars|zombies|turtles|toy story|el 10|sally"


def clasificar(descripcion: str, lab: str = "algabo") -> tuple[str, str, str]:
    """(rubro con oferta o "", estado "con"/"sin"/"dudoso", motivo)."""
    d = normalizar(descripcion or "")
    if lab == "ena":  # ENA: nutrición deportiva y suplementos llevan el 30%; los shakers (accesorios) no
        if re.search(r"shaker", d):
            return "", "sin", "Accesorios (shakers)"
        return NUTRICION, "con", NUTRICION
    for motivo, patron in _SIN:
        if re.search(patron, d):
            return "", "sin", motivo
    if not re.search(_INFANTIL, d):
        for rubro, patron in _CON:
            if re.search(patron, d):
                return rubro, "con", rubro
    return "", "dudoso", "Infantil / otro rubro: confirmar" if re.search(_INFANTIL, d) else "Otro rubro: confirmar"


def rubro_de_oferta(rubro_excel: str) -> str:
    """El rubro del Excel de comercial ("Dermo - Dermo Masivo", "Capilares"...) en la misma forma que clasificar()."""
    r = normalizar(rubro_excel or "")
    for rubro, clave in ((NUTRICION, "nutricion"), (CAPILARES, "capilar"), (DENTALES, "dental"), (JABONES, "jabon"), (DERMO, "dermo"),
                         (PROTECCION, "proteccion")):
        if clave in r:
            return rubro
    return ""
