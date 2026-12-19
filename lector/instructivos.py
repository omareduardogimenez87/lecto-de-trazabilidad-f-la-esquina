"""Instructivos paso a paso del mostrador (consultas/Instructivos_Zafiro.md).

Cada instructivo: "## Título", "claves: a, b, c", "estado: ✅ ..." y los pasos.
Se muestra cuando la búsqueda contiene alguna de sus claves (sin tildes ni mayúsculas).
Opcional: "vigencia: 07/12/2026" (un día) o "vigencia: 01/12/2026 al 31/12/2026". Pasada la
última fecha el instructivo ya no aparece; antes de la primera sale con el aviso de cuándo rige.
"vigencia: desde 17/12/2026" (sin fin): antes dice "Rige desde…" y después "Vigente desde…".
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from .consultas import _fecha, normalizar

ARCHIVO = Path(__file__).resolve().parent.parent / "consultas" / "Instructivos_Zafiro.md"


@dataclass
class Instructivo:
    titulo: str
    claves: list[str]
    estado: str
    texto: str  # pasos y notas, en markdown
    desde: date | None = None
    hasta: date | None = None

    def aviso(self, hoy: date) -> str:
        """'Rige solo el lunes 07/12/2026' / 'Rige hoy' (vacío si no tiene vigencia)."""
        if not self.hasta:
            if self.desde:
                return (f"🗓️ **Rige desde el {self.desde:%d/%m/%Y}.**" if hoy < self.desde
                        else f"🗓️ Vigente desde el {self.desde:%d/%m/%Y}.")
            return ""
        if self.desde == self.hasta:
            return "🗓️ **Rige hoy.**" if hoy == self.hasta else f"🗓️ **Rige solo el {self.hasta:%d/%m/%Y}.**"
        if self.desde and hoy < self.desde:
            return f"🗓️ **Rige del {self.desde:%d/%m/%Y} al {self.hasta:%d/%m/%Y}.**"
        return f"🗓️ Vigente hasta el {self.hasta:%d/%m/%Y}."


def leer(archivo: Path = ARCHIVO) -> list[Instructivo]:
    if not archivo.exists():
        return []
    salida = []
    for parte in re.split(r"(?m)^## ", archivo.read_text(encoding="utf-8"))[1:]:
        titulo, _, cuerpo = parte.partition("\n")
        claves, estado, resto, desde, hasta = [], "", [], None, None
        for r in cuerpo.splitlines():
            if r.lower().startswith("claves:"):
                claves = [normalizar(c.strip()) for c in r.split(":", 1)[1].split(",") if c.strip()]
            elif r.lower().startswith("estado:"):
                estado = r.split(":", 1)[1].strip()
            elif r.lower().startswith("vigencia:"):
                fechas = re.findall(r"\d{1,2}/\d{1,2}/\d{4}", r)
                desde, hasta = _fecha(fechas[0]) if fechas else None, _fecha(fechas[-1]) if fechas else None
                if "desde" in r.lower() and len(fechas) == 1:
                    hasta = None  # "vigencia: desde 17/12/2026": rige desde esa fecha, sin fin
            else:
                resto.append(r)
        if claves:
            salida.append(Instructivo(titulo.strip(), claves, estado, "\n".join(resto).strip(), desde, hasta))
    return salida


def buscar(lista: list[Instructivo], pregunta: str, hoy: date | None = None) -> list[Instructivo]:
    """Los instructivos cuyas claves aparecen en la pregunta (como palabra o frase entera).

    Con `hoy`, se dejan afuera los que ya vencieron (vigencia pasada)."""
    if hoy:
        lista = [i for i in lista if not i.hasta or i.hasta >= hoy]
    q = " " + re.sub(r"\s+", " ", normalizar(pregunta)).strip() + " "
    if len(q.strip()) < 3:
        return []
    return [i for i in lista
            if any(re.search(r"(?<![a-z0-9])" + re.escape(c) + r"(?![a-z0-9])", q) for c in i.claves)]
