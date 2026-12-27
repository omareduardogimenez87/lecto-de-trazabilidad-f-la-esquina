"""Lee los NOMBRES de los envases de una foto de góndola (OCR gratis, Tesseract) y los cruza con Zafiro.

Edu (27/12/2026): la foto se lee por los nombres, de ahí sale el código y el precio. Nada se suma solo: cada marca
leída trae sus presentaciones posibles de Zafiro y se confirma antes. Lo que el texto no define (varias
presentaciones posibles) queda como dudoso, sin adivinar. La foto no se guarda: se trabaja en memoria.
"""
from __future__ import annotations

import re
from difflib import get_close_matches
from functools import lru_cache

from lector import zafiro

# Palabras de descripción que no son marca (el primer renglón de Zafiro a veces empieza con ellas).
GENERICAS = {"comp", "caps", "soluc", "solucion", "crema", "gel", "jarabe", "gotas", "sobres", "tabletas", "test",
             "aerosol", "spray", "pomada", "ampolla", "supositorios", "locion", "shampoo", "jabon", "pasta", "polvo",
             "capsulas", "vitamina", "acido", "agua", "aceite", "cinta", "gasa", "venda", "pañal", "panal", "tester",
             "combo", "pack", "kit", "set", "caja", "bolsa", "frasco", "plus", "forte", "duo", "adulto", "infantil",
             "pediatrico", "extra", "classic", "mujer", "hombre", "rapida", "accion", "carbo", "manta", "oral", "para", "cada", "venta", "bajo", "receta", "industria", "argentina", "gotas",
             "contiene", "cont", "neto", "uso", "via", "dosis", "dias", "horas", "cada", "mayor", "menor", "como"}


@lru_cache(maxsize=1)
def _marcas(mtime: float = 0.0) -> dict[str, list[dict]]:
    """Primer palabra (4+ letras) de cada descripción de Zafiro con precio → sus presentaciones."""
    marcas: dict[str, list[dict]] = {}
    for r, nombre in zafiro._indice(mtime):
        if not r.get("precio") or float(r["precio"]) < 100:
            continue
        m = re.match(r"[a-z]{4,}", nombre)
        if m and m.group(0) not in GENERICAS:
            marcas.setdefault(m.group(0), []).append(r)
    return marcas


def palabras(texto: str) -> list[str]:
    return list(dict.fromkeys(w for w in re.findall(r"[a-z]{4,}", zafiro.normalizar(texto))))


def numeros(texto: str) -> set[str]:
    """Cifras de la foto ("250", "60", "10"): sirven para elegir presentación, nunca para inventarla."""
    return set(re.findall(r"\d{1,4}", zafiro.normalizar(texto)))


def candidatos(texto: str) -> list[dict]:
    """Marcas leídas en el texto con sus presentaciones de Zafiro.

    Cada resultado: marca (como la leyó), opciones (lista de filas Zafiro, las que coinciden en cifras primero) y
    seguro (True solo si las cifras leídas dejan UNA sola presentación). Se parte de la marca exacta o, si el OCR
    se equivocó en una letra, de una muy parecida (misma letra inicial)."""
    marcas = _marcas(zafiro._mtime())
    cifras = numeros(texto)
    res, vistas = [], set()
    for p in palabras(texto):
        if p in GENERICAS:
            continue
        # Una letra mal leída solo se corrige en palabras largas (7+): en las cortas inventaba marcas.
        marca = p if p in marcas else (next(iter(get_close_matches(p, [m for m in marcas if m[0] == p[0]], n=1,
                                                                   cutoff=0.88)), None) if len(p) >= 7 else None)
        if not marca or marca in vistas:
            continue
        vistas.add(marca)
        filas = marcas[marca]

        def puntos(r):
            nums = set(re.findall(r"\d{1,4}", r["descripcion"].replace(",", ".")))
            return len(nums & cifras)
        orden = sorted(filas, key=lambda r: -puntos(r))
        mejor = puntos(orden[0])
        empatadas = [r for r in orden if puntos(r) == mejor]
        res.append({"leido": p, "marca": marca, "opciones": orden[:12], "total": len(filas),
                    "seguro": len(filas) == 1 or (mejor >= 2 and len(empatadas) == 1)})
    return res


def leer_foto(img) -> tuple[str, list[dict]]:
    """(texto leído, candidatos). El texto se saca de la foto entera y de 4 cuadrantes (letras chicas)."""
    from PIL import ImageOps

    from lector import imagen

    if not imagen.ocr_disponible():
        return "", []
    base = ImageOps.exif_transpose(img).convert("L")
    base.thumbnail((3000, 3000))
    w, h = base.size
    trozos = [base] + [base.crop(c) for c in ((0, 0, int(w * .6), int(h * .6)), (int(w * .4), 0, w, int(h * .6)),
                                              (0, int(h * .4), int(w * .6), h), (int(w * .4), int(h * .4), w, h))]
    import pytesseract

    textos = []
    for t in trozos:
        try:
            textos.append(pytesseract.image_to_string(t, config="--psm 11", timeout=20))
        except Exception:
            continue
    texto = "\n".join(textos)
    return texto, candidatos(texto)
