"""Códigos de operación por laboratorio (consultas/Codigos_Operacion.csv).

Es la tabla del cartel naranja de la farmacia: para cargar en Zafiro las ofertas del mes de cada laboratorio
se usa su código de operación. Columnas: laboratorio;marcas;operacion;codigo;confirmado (sí/no).
`buscar` devuelve las filas cuyo laboratorio o marca aparece en lo buscado (o entre los laboratorios encontrados).
"""

from __future__ import annotations

import csv
import re
from dataclasses import dataclass
from pathlib import Path

from .consultas import normalizar

ARCHIVO = Path(__file__).resolve().parent.parent / "consultas" / "Codigos_Operacion.csv"


@dataclass
class CodigoOperacion:
    laboratorio: str
    marcas: list[str]
    operacion: str
    codigo: str
    confirmado: bool

    def nombres(self) -> list[str]:
        """Laboratorio y marcas, normalizados, para buscar como palabra entera."""
        todos = [self.laboratorio, *self.marcas, *self.laboratorio.split("-")]
        return sorted({normalizar(n) for n in todos if len(normalizar(n)) >= 4}, key=len, reverse=True)


def leer(archivo: Path = ARCHIVO) -> list[CodigoOperacion]:
    if not archivo.exists():
        return []
    with archivo.open(encoding="utf-8", newline="") as f:
        return [CodigoOperacion(r["laboratorio"].strip(), [m.strip() for m in r["marcas"].split(",") if m.strip()],
                                r["operacion"].strip(), r["codigo"].strip(),
                                r.get("confirmado", "").strip().lower() in ("si", "sí", "s"))
                for r in csv.DictReader(f, delimiter=";") if r.get("codigo", "").strip()]


def buscar(lista: list[CodigoOperacion], pregunta: str, laboratorios: list[str] = ()) -> list[CodigoOperacion]:
    """Las filas del laboratorio (o de una de sus marcas) nombrado en la pregunta o entre los laboratorios."""
    texto = " " + normalizar(" ".join([pregunta, *laboratorios])) + " "
    salida = []
    for fila in lista:
        if any(re.search(rf"(?<![a-z0-9]){re.escape(n)}(?![a-z0-9])", texto) for n in fila.nombres()):
            salida.append(fila)
    return salida
