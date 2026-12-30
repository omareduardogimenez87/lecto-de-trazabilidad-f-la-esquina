"""Rubro de las Ofertas Proveedores/Laboratorio, deducido del nombre (Omar, 5/12/2026).

El Excel de proveedores no trae rubro. Se deduce por palabras y abreviaturas del nombre (LAB = labial,
DELIN = delineador, ESM = esmalte...). Lo que no queda firme va a "Otros" (se completa más adelante,
por ejemplo con la búsqueda web por código de barras exacto).
"""

from __future__ import annotations

import csv
import re
from functools import lru_cache
from pathlib import Path

from .ofertas import Oferta, normalizar, solo_digitos

# Rubros revisados (deducción + web por código exacto, 5/12/2026). Mandan sobre la deducción por palabras.
ARCHIVO = Path(__file__).resolve().parent.parent / "consultas" / "Rubros_Proveedores.csv"


@lru_cache(maxsize=2)
def _revisados(mtime: float) -> dict[str, str]:
    try:
        with ARCHIVO.open(encoding="utf-8") as f:
            return {r["codigo"]: r["rubro"] for r in csv.DictReader(f) if r.get("codigo") and r.get("rubro")}
    except OSError:
        return {}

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
    """El rubro revisado por código; si no está, por el nombre; si no queda firme, "Otros"."""
    if o.codigo:
        try:
            hecho = _revisados(ARCHIVO.stat().st_mtime).get(solo_digitos(o.codigo).lstrip("0"))
        except OSError:
            hecho = None
        if hecho:
            return hecho
    palabras = [w for w in re.split(r"[^a-z0-9+]+", normalizar(f"{o.producto} {o.presentacion} {o.rubro}")) if w]
    for nombre, claves in _PALABRAS:
        if any(w.startswith(c) for w in palabras for c in claves):
            return nombre
    return OTROS


# Edu, 30/12/2026: los productos de venta libre (Ofertas OTC) que quedaban en "Otros" se ubican por la tabla de referencia
# (consultas/Referencia_Productos.csv, por palabras del nombre). Es una deducción, solo para agrupar e imprimir los carteles:
# no cambia lo que ven los clientes ni las indicaciones del Asistente.
ARCHIVO_REFERENCIA = Path(__file__).resolve().parent.parent / "consultas" / "Referencia_Productos.csv"


@lru_cache(maxsize=2)
def _referencias(mtime: float) -> list[tuple[list[str], str]]:
    try:
        with ARCHIVO_REFERENCIA.open(encoding="utf-8-sig", newline="") as f:
            filas = list(csv.DictReader(f, delimiter=";"))
    except OSError:
        return []
    return [([p for p in normalizar((r.get("palabras") or "").replace(",", " ")).split() if p], r.get("referencia") or "")
            for r in filas]


def referencia_por_nombre(o: Oferta) -> str:
    """El texto de referencia del producto según su nombre ("" si no hay)."""
    try:
        refs = _referencias(ARCHIVO_REFERENCIA.stat().st_mtime)
    except OSError:
        return ""
    nombre = [w for w in re.split(r"[^a-z0-9+]+", normalizar(f"{o.producto} {o.presentacion}")) if w]
    for palabras, texto in refs:
        if any(w.startswith(p) for p in palabras for w in nombre):  # palabra que empieza igual, no un pedazo cualquiera
            return texto
    return ""


# Tipo de producto por palabras del nombre, para lo que aún quedaba en "Otros" (Edu, 30/12/2026). Usa los rubros que ya
# existen y suma unos pocos de venta libre. Solo para agrupar carteles.
TIPOS_POR_NOMBRE = [
    ("Higiene bucal", "cepillo colgate elmex periogard close dent tp enbu enjuague kit plax"),
    ("Higiene femenina", "always calipso doncella toa liners protectores nocturna"),
    ("Tests y salud femenina", "test evatest mater evagina"),
    ("Digestivos e hidratación", "mylanta uvasal pantop bagohepat agarol"),
    ("Piel, hongos y antisépticos", "merthiolate hipoglos prurisedan"),
    ("Gripe y tos", "bisolvon nafazolex"),
    ("Analgésicos y antiinflamatorios", "dipifebral"),
    ("Leches y nutrición", "nutrilon vital nido lechera apollo nutricion"),
    ("Cuidado facial", "dermo dermablend tolerian toleriane normaderm redermic neuros pure tol"),
    ("Higiene y bebé", "deos gillette"),
]
OTRAS_MARCAS = "Otras marcas"


def rubro_e_origen(o: Oferta) -> tuple[str, str]:
    """(rubro, cómo se asignó) para agrupar e imprimir: "rubro" (el de siempre), "referencia" (tabla de referencia por nombre),
    "nombre" (palabras del nombre) u "otras marcas" (lo que no se reconoce va a un grupo aparte, ordenado por marca)."""
    r = rubro(o)
    if r != OTROS:
        return r, "rubro"
    if o.origen not in ("mes", "proveedores"):
        from . import carteles  # import tardío: carteles usa este módulo

        texto = referencia_por_nombre(o)
        tipo = carteles.tipo_de_producto(o, texto) if texto else ""
        if tipo and tipo != carteles.OTROS_OTC:
            return tipo, "referencia"
    palabras = [w for w in re.split(r"[^a-z0-9+]+", normalizar(f"{o.producto} {o.presentacion}")) if w]
    for nombre, claves in TIPOS_POR_NOMBRE:
        if any(w.startswith(c) for w in palabras for c in claves.split()):
            return nombre, "nombre"
    return OTRAS_MARCAS, "otras marcas"


def rubro_para_imprimir(o: Oferta) -> str:
    """El rubro con que se agrupan e imprimen los carteles (no cambia lo que ven los clientes ni el Asistente)."""
    return rubro_e_origen(o)[0]
