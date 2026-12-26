"""Productos que pasaron a VENTA LIBRE (lista de la farmacia "Productos que cambian ética de venta - Resol. ANMAT 4714/2026").

Pedido de Edu (26/12/2026): aunque estén cargados en recetas de obras sociales, estos artículos no se venden con el
descuento de la obra social. Al buscar uno (por nombre, código de barras o ID), el Asistente lo avisa primero y bien claro.

Archivo: consultas/Venta_Libre_ANMAT.csv (id;codigo_barras;producto;presentacion;laboratorio;verificado). Un mismo ID puede
tener varios códigos de barras. El aviso vale para las presentaciones de la lista, no para toda la marca.
Solo cita la lista de la farmacia: la resolución no se pudo verificar en una fuente oficial.
"""

from __future__ import annotations

import csv
import re
import unicodedata
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

ARCHIVO = Path(__file__).resolve().parent.parent / "consultas" / "Venta_Libre_ANMAT.csv"

# Palabras que se escriben junto al producto y no son parte de su nombre.
IGNORAR = {"obra", "social", "osde", "pami", "osdop", "iosep", "vale", "salud", "descuento", "cobertura", "cubre",
           "precio", "con", "sin", "para", "del", "los", "las", "una", "por", "dni", "id", "mg", "ml", "comp", "gts", "gtas"}


@dataclass(frozen=True)
class VentaLibre:
    id: str
    codigo: str
    producto: str
    presentacion: str
    laboratorio: str


def normal(texto: str) -> str:
    t = "".join(c for c in unicodedata.normalize("NFD", (texto or "").lower()) if unicodedata.category(c) != "Mn")
    return " ".join(re.findall(r"[a-z0-9]+", t))


@lru_cache(maxsize=1)
def leer(mtime: float = 0.0) -> tuple[VentaLibre, ...]:
    if not ARCHIVO.exists():
        return ()
    with open(ARCHIVO, encoding="utf-8", newline="") as f:
        return tuple(VentaLibre(r["id"].strip(), r["codigo_barras"].strip(), r["producto"].strip(),
                                r["presentacion"].strip(), r["laboratorio"].strip())
                     for r in csv.DictReader(f, delimiter=";") if r.get("producto"))


def cargados() -> tuple[VentaLibre, ...]:
    return leer(ARCHIVO.stat().st_mtime if ARCHIVO.exists() else 0.0)


def _sin_ceros(numero: str) -> str:
    return numero.lstrip("0")


def buscar(pregunta: str, lista: tuple[VentaLibre, ...] | None = None) -> list[VentaLibre]:
    """Las presentaciones de venta libre que corresponden a lo escrito. Por número: código de barras o ID exactos.
    Por nombre: la primera palabra del nombre tiene que estar escrita ("allegra", "alercas 120"); el resto de las
    palabras (dosis, cantidad, presentación) achican la lista. Una palabra suelta como "locion" no alcanza."""
    lista = cargados() if lista is None else lista
    if not lista or not (pregunta or "").strip():
        return []
    numeros = re.findall(r"\d{4,14}", pregunta)
    largos = [_sin_ceros(n) for n in numeros if len(n) >= 6]
    if largos:
        return [p for p in lista if _sin_ceros(p.codigo) in largos or _sin_ceros(p.id) in largos]
    palabras = [w for w in normal(pregunta).split() if w not in IGNORAR]
    if not palabras:
        return []
    hallados = []
    for p in lista:
        nombre = normal(p.producto).split()
        if not nombre:
            continue
        # La marca tiene que estar escrita (5 letras o más: "alercas"); si es corta ("mira klonal", "keim aler"), el nombre completo.
        por_marca = any(len(w) >= 5 and (w == nombre[0] or nombre[0].startswith(w)) for w in palabras)
        por_nombre_completo = len(nombre) > 1 and all(t in palabras for t in nombre if len(t) >= 2)
        if not (por_marca or por_nombre_completo):
            continue
        todo = normal(f"{p.producto} {p.presentacion} {p.laboratorio}").split()
        # Las palabras que no son el nombre (dosis, cantidad) tienen que estar en la presentación.
        if all(any(t.startswith(w) for t in todo) for w in palabras):
            hallados.append(p)
    return hallados


def agrupar(hallados: list[VentaLibre]) -> list[VentaLibre]:
    """Una sola fila por ID (un mismo ID puede traer varios códigos de barras)."""
    vistos, salida = set(), []
    for p in hallados:
        if p.id not in vistos:
            vistos.add(p.id)
            salida.append(p)
    return salida
