"""Cómo se compara lo que se busca con el nombre de un producto (Edu, 29/12/2026: "vital 3" salía tercero).

Antes el 3 se perdía (se tiraban las palabras de una letra) o coincidía con cualquier "30" o "375". Ahora:
- Los números cuentan siempre y tienen que ser el MISMO número dentro del nombre ("3" no es "30" ni "375";
  "x30" y "600mg" también se leen como 30 y 600).
- Las palabras buscan dentro del nombre como siempre, pero se ordena primero la palabra entera
  ("vital"), después la que empieza igual ("vitality"), y al último la que solo está adentro ("revitalizacion").
"""
from __future__ import annotations

import re
import unicodedata
from functools import lru_cache

IGNORAR = {"oferta", "ofertas", "promo", "promos", "precio", "otc"}


def normalizar(texto: str) -> str:
    sin = unicodedata.normalize("NFKD", texto or "")
    return "".join(c for c in sin if not unicodedata.combining(c)).lower()


def claves(pregunta: str, ignorar=IGNORAR) -> list[str]:
    """Palabras y números de lo buscado. Los números de una cifra ("3") se conservan; las palabras de una letra no."""
    return [w for w in re.findall(r"[a-z0-9+]+", normalizar(pregunta))
            if w not in ignorar and (len(w) > 1 or w.isdigit())]


@lru_cache(maxsize=200_000)
def numeros_de(texto_normalizado: str) -> frozenset[str]:
    """Los números completos del nombre ("vital 3 nf brik x 200 ml" -> {3, 200}; "x30" -> {30})."""
    return frozenset(n.lstrip("0") or "0" for n in re.findall(r"\d+", texto_normalizado))


def _es_numero(w: str) -> bool:
    return w.isdigit()


def coincide(texto_normalizado: str, ks: list[str]) -> bool:
    """Todas las palabras están en el nombre y todos los números son números enteros del nombre."""
    nums = None
    for w in ks:
        if _es_numero(w):
            if nums is None:
                nums = numeros_de(texto_normalizado)
            if (w.lstrip("0") or "0") not in nums:
                return False
        elif w not in texto_normalizado:
            return False
    return True


def coincide_palabras(texto_normalizado: str, ks: list[str]) -> bool:
    """Igual que coincide pero sin mirar los números (para lo "parecido": mismo producto, otro número)."""
    letras = [w for w in ks if not _es_numero(w)]
    palabras = set(re.findall(r"[a-z0-9]+", texto_normalizado))
    return bool(letras) and all(w in palabras for w in letras)


def orden(texto_normalizado: str, ks: list[str]) -> tuple:
    """Qué tan arriba va: palabra entera < empieza igual < adentro; después, cuanto antes aparece, mejor."""
    palabras = re.findall(r"[a-z0-9]+", texto_normalizado)
    nivel = 0
    primero = 999
    for w in ks:
        if _es_numero(w):
            continue
        if w in palabras:
            n = 0
        elif any(p.startswith(w) for p in palabras):
            n = 1
        else:
            n = 2
        nivel += n
        pos = texto_normalizado.find(w)
        primero = min(primero, pos if pos >= 0 else 999)
    return (nivel, primero, len(texto_normalizado))


_SINONIMOS = {"brick": "brik", "gr": "g", "grs": "g", "gramos": "g", "ml": "ml", "lt": "l", "lts": "l", "unid": "u", "unidades": "u"}


def clave_producto(texto: str) -> tuple[str, ...]:
    """Clave para saber si dos tarjetas son el MISMO producto aunque vengan de listas distintas (oferta, vademécum,
    catálogo, Zafiro): mismas palabras y mismos números, sin importar el orden ni "x", "." o "brick/brik".
    Presentaciones distintas dan claves distintas ("x 200 ml" no es "x 24 unid. x 200 ml")."""
    palabras = re.findall(r"[a-z]+|\d+(?:[.,]\d+)?", normalizar(texto).replace(",", "."))
    return tuple(sorted(_SINONIMOS.get(p, p) for p in palabras if p not in ("x", "de", "con", "c")))
