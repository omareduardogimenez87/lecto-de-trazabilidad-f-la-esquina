"""Instructivos paso a paso del mostrador (consultas/Instructivos_Zafiro.md).

Cada instructivo: "## Título", "claves: a, b, c", "estado: ✅ ..." y los pasos.
Se muestra cuando la búsqueda contiene alguna de sus claves (sin tildes ni mayúsculas).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from .consultas import normalizar

ARCHIVO = Path(__file__).resolve().parent.parent / "consultas" / "Instructivos_Zafiro.md"


@dataclass
class Instructivo:
    titulo: str
    claves: list[str]
    estado: str
    texto: str  # pasos y notas, en markdown


def leer(archivo: Path = ARCHIVO) -> list[Instructivo]:
    if not archivo.exists():
        return []
    salida = []
    for parte in re.split(r"(?m)^## ", archivo.read_text(encoding="utf-8"))[1:]:
        titulo, _, cuerpo = parte.partition("\n")
        claves, estado, resto = [], "", []
        for r in cuerpo.splitlines():
            if r.lower().startswith("claves:"):
                claves = [normalizar(c.strip()) for c in r.split(":", 1)[1].split(",") if c.strip()]
            elif r.lower().startswith("estado:"):
                estado = r.split(":", 1)[1].strip()
            else:
                resto.append(r)
        if claves:
            salida.append(Instructivo(titulo.strip(), claves, estado, "\n".join(resto).strip()))
    return salida


def buscar(lista: list[Instructivo], pregunta: str) -> list[Instructivo]:
    """Los instructivos cuyas claves aparecen en la pregunta (como palabra o frase entera)."""
    q = " " + re.sub(r"\s+", " ", normalizar(pregunta)).strip() + " "
    if len(q.strip()) < 3:
        return []
    return [i for i in lista
            if any(re.search(r"(?<![a-z0-9])" + re.escape(c) + r"(?![a-z0-9])", q) for c in i.claves)]
