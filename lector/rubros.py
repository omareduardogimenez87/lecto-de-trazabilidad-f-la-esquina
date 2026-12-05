"""Rubro de las Ofertas Proveedores/Laboratorio, deducido del nombre (Omar, 5/12/2026).

El Excel de proveedores no trae rubro. Se deduce por palabras y abreviaturas del nombre (LAB = labial,
DELIN = delineador, ESM = esmalte...). Lo que no queda firme va a "Otros" (se completa más adelante,
por ejemplo con la búsqueda web por código de barras exacto).
"""

from __future__ import annotations

import re

from .ofertas import Oferta, normalizar

OTROS = "Otros"

# El orden importa: gana la primera regla que coincide.
REGLAS = [
    ("Fragancias", "adidas edt edp colonia fragance perfume vibes"),
    ("Accesorios", "tools rodillo pinza esponja brocha cosmetiquera"),
    ("Uñas", "esmalte esm nail unas uñas quitaesmalte endurec terapy coat laque"),
    ("Capilares", "colorsilk keratina shampoo shp acondicionador condit capilar tintura cabello pelo dercos anticaida"),
    ("Labios", "labial lab lip gloss balsamo lipstick brillo bal ink plump lifter glaze"),
    ("Ojos", "masc lash vml extravol pestan delineador delin del plumon sombra cejas brow eyeliner rimel kohl"),
    ("Rostro (maquillaje)", "base fdn foundation corrector concealer polvo pol polcomp rubor blush primer eraser "
                            "compacto bronceador skin bb cc"),
    ("Solares", "solar fps spf after protector hawaiian soleil ip50 50+ fusion fwm bronzage fotoultra anthelios "
                "photoderm"),
    ("Limpieza facial", "limpi espuma micelar mic desmaquill demaquill tonico limpieza exfol cleansing agua"),
    ("Corporal", "corp corporal body locion cuerpo urea ureadin aceite oil manos pies emu classic cicaplast balm"),
    ("Cuidado facial", "serum crema facial fac hidrat retinol vitamina antiarrugas contorno cont effaclar termal "
                       "mascarilla acido antiedad dia noche day night eyes ojos antimanchas lifting neovadiol "
                       "liftactiv mineral melaclear hyaluronic booster firmeza volumen"),
    ("Higiene y bebé", "jabon desodorante intim pañal bebe infantil pomada hipoglos"),
    ("Repelentes", "repelente bushi"),
]
_PALABRAS = [(r, normalizar(p).split()) for r, p in REGLAS]


def rubro(o: Oferta) -> str:
    """El rubro por el nombre; si no queda firme, "Otros"."""
    palabras = [w for w in re.split(r"[^a-z0-9+]+", normalizar(f"{o.producto} {o.presentacion} {o.rubro}")) if w]
    for nombre, claves in _PALABRAS:
        if any(w.startswith(c) for w in palabras for c in claves):
            return nombre
    return OTROS
