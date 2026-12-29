"""Cómo pide la gente en el mostrador (Edu, 29/12/2026): "leche para bebé de 1 año", "algo para la acidez".

Sin IA: una lista fija en consultas/Frases_Mostrador.csv (frase;tipo;busca;activa;nota) que revisa una farmacéutica.
- tipo "producto": busca lo que dice la columna "busca" en la lista de Zafiro.
- tipo "sintoma": NUNCA recomienda ni elige un producto ni da dosis: muestra solo lo de "busca" que esté en la lista
  de venta libre confirmada de la app y el aviso de consultar a la farmacéutica. Si "busca" está vacío o "activa" es
  "no", no hace nada (queda apagada hasta que vuelva revisada).
"""
from __future__ import annotations

import csv
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from .coincidencia import normalizar

ARCHIVO = Path(__file__).resolve().parent.parent / "consultas" / "Frases_Mostrador.csv"
AVISO_SINTOMA = "Ante cualquier duda, consultá a la farmacéutica."
_RELLENO = {"un", "una", "el", "la", "los", "las", "de", "del", "para", "por", "algo", "que", "me", "quiero", "dame",
            "necesito", "tenes", "tienen", "hay", "busco"}


@dataclass(frozen=True)
class Frase:
    frase: str
    tipo: str
    busca: str
    activa: bool


@lru_cache(maxsize=1)
def _leer(mtime: float = 0.0) -> tuple[Frase, ...]:
    if not ARCHIVO.exists():
        return ()
    with open(ARCHIVO, encoding="utf-8", newline="") as f:
        return tuple(Frase(r["frase"].strip(), r["tipo"].strip().lower(), r["busca"].strip(),
                           r["activa"].strip().lower() in ("si", "sí", "s", "x"))
                     for r in csv.DictReader(f, delimiter=";") if r.get("frase"))


def cargadas() -> tuple[Frase, ...]:
    return _leer(ARCHIVO.stat().st_mtime if ARCHIVO.exists() else 0.0)


def _palabras(texto: str) -> list[str]:
    return [w[:-1] if len(w) > 4 and w.endswith("s") else w
            for w in re.findall(r"[a-z0-9]+", normalizar(texto)) if w not in _RELLENO]


def interpretar(pregunta: str, lista: tuple[Frase, ...] | None = None) -> Frase | None:
    """La frase de la lista que dice lo mismo que la pregunta (todas sus palabras, en cualquier orden, sin relleno)."""
    q = _palabras(pregunta)
    if not q or len(q) > 8:
        return None
    for f in (cargadas() if lista is None else lista):
        palabras = _palabras(f.frase)
        if palabras and all(p in q for p in palabras) and len(q) <= len(palabras) + 2:
            return f
    return None
