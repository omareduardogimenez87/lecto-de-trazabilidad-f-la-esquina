"""Afinar la búsqueda del Asistente con botones (Edu, 29/12/2026: "contame un poco más").

Las opciones SALEN de los resultados de cada búsqueda (nada fijo salvo el vocabulario de "tipo" de abajo) y solo
aparecen si sirven: hay que tener al menos 2 valores distintos y que cada uno deje algo y no deje todo.
Sin marcas sueltas, sin palabras de otro rubro ("Limpieza", "Soleil"): el tipo sale de una lista corta y firme.
"""
from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field

from .coincidencia import normalizar

MINIMO_RESULTADOS = 4  # con menos, la lista ya se lee sola
MAXIMO_OPCIONES = 5

# Tipo de producto: solo palabras de este vocabulario (forma farmacéutica / envase / variante conocida).
TIPOS = {
    "comp": "Comprimidos", "comprimidos": "Comprimidos", "cap": "Cápsulas", "caps": "Cápsulas", "capsulas": "Cápsulas",
    "gts": "Gotas", "gotas": "Gotas", "jbe": "Jarabe", "jarabe": "Jarabe", "susp": "Suspensión", "suspension": "Suspensión",
    "cr": "Crema", "crema": "Crema", "gel": "Gel", "pda": "Pomada", "pomada": "Pomada", "iny": "Inyectable",
    "amp": "Ampollas", "sol": "Solución", "solucion": "Solución", "sob": "Sobres", "sobres": "Sobres", "sup": "Supositorios",
    "spray": "Spray", "polvo": "Polvo", "pvo": "Polvo", "lata": "Lata", "brik": "Brik", "brick": "Brik", "pouch": "Pouch",
    "tarro": "Tarro", "gen": "Genérico", "infantil": "Infantil", "fem": "Fem",
    "perlas": "Perlas", "forte": "Forte", "plus": "Plus", "max": "Max", "duo": "Duo", "sabor": "", "shampoo": "Shampoo",
    "acondicionador": "Acondicionador", "jabon": "Jabón",
    "pañales": "Pañales", "panales": "Pañales", "toallitas": "Toallitas", "colirio": "Colirio", "parches": "Parches",
}
TIPOS = {k: v for k, v in TIPOS.items() if v}

_MEDIDA = re.compile(r"(?<![a-z0-9])(\d+(?:[.,]\d+)?)\s*(mg|mcg|ug|g|gr|grs|kg|ml|l|lt|ui|%)(?![a-z])")
_X = re.compile(r"(?<![a-z0-9])x\s*(\d+)(?![\d.,]*\s*(?:mg|mcg|ug|g|gr|grs|kg|ml|l|lt|ui|%)(?![a-z]))")


def _unidad(u: str) -> str:
    return {"gr": "g", "grs": "g", "lt": "l", "ug": "mcg"}.get(u, u)


def medidas(texto: str) -> list[str]:
    """Tamaños y dosis del texto: "brik x 200 ml" -> ["200 ml"]; "x 30" -> ["x 30"]; "600 mg" -> ["600 mg"]."""
    t = normalizar(texto)
    sal = [f"{n.replace(',', '.')} {_unidad(u)}" for n, u in _MEDIDA.findall(t)]
    sal += [f"x {n}" for n in _X.findall(t)]
    return list(dict.fromkeys(sal))


def tipos(texto: str) -> list[str]:
    palabras = re.findall(r"[a-zñ]+", normalizar(texto))
    return list(dict.fromkeys(TIPOS[p] for p in palabras if p in TIPOS))


@dataclass
class Item:
    texto: str              # nombre + presentación
    marca: str = ""         # laboratorio o marca, si se sabe
    con_oferta: bool = False


@dataclass
class Pregunta:
    clave: str              # "presentacion" | "tipo" | "marca" | "oferta"
    titulo: str
    opciones: list[str] = field(default_factory=list)


def _valores(it: Item, clave: str, pregunta_palabras: set[str]) -> list[str]:
    if clave == "presentacion":
        return medidas(it.texto)
    if clave == "tipo":
        return tipos(it.texto)
    if clave == "marca":
        m = re.sub(r"^(laboratorios?|lab\.?)\s+", "", it.marca.strip(), flags=re.I).title()
        return [m] if m and not re.search(r"\bsin\b|\d", normalizar(m)) else []
    return []


def preguntas(items: list[Item], pregunta: str = "") -> list[Pregunta]:
    """Qué preguntar según los resultados. Vacío si son pocos o si nada los distingue."""
    if len(items) < MINIMO_RESULTADOS:
        return []
    ya = set(re.findall(r"[a-z0-9]+", normalizar(pregunta)))
    salida = []
    for clave, titulo in (("presentacion", "¿Qué presentación?"), ("tipo", "¿De qué tipo?"),
                          ("marca", "¿Alguna marca en especial?")):
        cuenta = Counter()
        for it in items:
            for v in set(_valores(it, clave, ya)):
                cuenta[v] += 1
        # una opción que ya está en lo buscado no distingue nada ("600 mg" si buscó "600")
        cuenta = Counter({v: n for v, n in cuenta.items()
                          if not (set(re.findall(r"[a-z0-9]+", normalizar(v))) <= ya) and n < len(items)})
        if clave == "marca":  # marcas con al menos 2 productos (si no, es ruido)
            cuenta = Counter({v: n for v, n in cuenta.items() if n >= 2})
        if len(cuenta) >= 2:
            opciones = [v for v, _ in sorted(cuenta.items(), key=lambda x: (-x[1], x[0]))][:MAXIMO_OPCIONES]
            salida.append(Pregunta(clave, titulo, opciones))
    n_of = sum(1 for it in items if it.con_oferta)
    if 0 < n_of < len(items):
        salida.append(Pregunta("oferta", "¿Solo lo que está en oferta?", ["Con oferta"]))
    return salida


def coincide(it: Item, elegidas: dict[str, list[str]]) -> bool:
    """Dentro de una pregunta vale cualquiera de las tocadas; entre preguntas tienen que cumplirse todas."""
    for clave, vals in elegidas.items():
        if not vals:
            continue
        if clave == "oferta":
            if not it.con_oferta:
                return False
            continue
        propios = {v for v in _valores(it, clave, set())}
        if not propios & set(vals):
            return False
    return True


def aplicar(items: list, a_item, elegidas: dict[str, list[str]]) -> list:
    """Deja solo lo que cumple lo tocado. a_item convierte cada elemento en Item."""
    if not any(elegidas.values()):
        return list(items)
    return [x for x in items if coincide(a_item(x), elegidas)]


# ---- Instructivos: "¿De qué obra social?" y "¿Qué necesitás hacer?" (Edu, 29/12/2026) -------------------------------
def partir_titulo(titulo: str) -> tuple[str, str]:
    """"IOSEP: Plan Insulinas por FarmaObserver (desde el 17/12/2026)" -> ("IOSEP", "Plan Insulinas")."""
    if ":" in titulo:
        obra, _, tema = titulo.partition(":")
    else:
        obra, tema = re.split(r"\s*\(", titulo, maxsplit=1)[0], ""
    tema = re.split(r"\s+(?:por|desde|\()\s*|\s*\(", tema.strip(), maxsplit=1)[0].strip()
    return obra.strip(), tema


def preguntas_instructivos(titulos: list[str]) -> list[Pregunta]:
    """Si la búsqueda trae 2 o más instructivos: de qué obra social y qué hay que hacer. Sale de los títulos cargados."""
    if len(titulos) < 2:
        return []
    partes = [partir_titulo(t) for t in titulos]
    obras = list(dict.fromkeys(o for o, _ in partes if o))
    salida = []
    if len(obras) >= 2:
        salida.append(Pregunta("obra", "¿De qué obra social o tema?", obras[:8]))
    temas = list(dict.fromkeys(t for _, t in partes if t))
    if len(temas) >= 2:
        salida.append(Pregunta("tema", "¿Qué necesitás hacer?", temas[:8]))
    return salida


def instructivo_coincide(titulo: str, elegidas: dict[str, list[str]]) -> bool:
    obra, tema = partir_titulo(titulo)
    return ((not elegidas.get("obra") or obra in elegidas["obra"])
            and (not elegidas.get("tema") or tema in elegidas["tema"]))
