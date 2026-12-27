"""Stock de la sucursal Mitre (Edu, 27/12/2026): para no mostrar ofertas de productos que la farmacia no tiene.

Archivo: consultas/Stock_Mitre.csv, separado por ";", columnas `id;codigo` (el ID de Zafiro y/o el código de barras; alcanza con uno; la columna `cantidad`
es opcional: si está, solo cuenta mayor a 0). Hoy lleva solo los códigos con stock del listado de Zafiro del 26/12 (referencia: parece de
toda la cadena, no solo de la Mitre) SIN cantidades; se pisa con el de la Mitre cuando llegue. Para reemplazarlo cuando Edu mande uno nuevo, se pisa el archivo. Si el archivo NO existe, el filtro está
apagado y se muestra todo como antes. Con archivo, solo se muestra lo que tiene cantidad mayor a 0; lo que no figura, no.
Un artículo puede tener varios códigos: se compara por el código de Zafiro (barras, ID interno o equivalentes).
Nunca se muestra la cantidad en ninguna pantalla: el stock no está del todo confirmado.
"""

from __future__ import annotations

import csv
from functools import lru_cache
from pathlib import Path

from . import zafiro

ARCHIVO = Path(__file__).resolve().parent.parent / "consultas" / "Stock_Mitre.csv"


def activo() -> bool:
    return ARCHIVO.exists()


@lru_cache(maxsize=2)
def _con_stock(mtime: float) -> frozenset[str]:
    salida: set[str] = set()
    with ARCHIVO.open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f, delimiter=";"):
            if "cantidad" in r:  # con cantidad: solo mayor a 0; sin esa columna, figurar en el archivo = hay
                try:
                    if float(str(r.get("cantidad") or "0").replace(",", ".")) <= 0:
                        continue
                except ValueError:
                    continue
            for campo in ("codigo", "id"):
                c = (r.get(campo) or "").strip().lstrip("0")
                if c:
                    salida.add(c)
                    salida.add((zafiro._de_zafiro(c) or c).lstrip("0"))
    return frozenset(salida)


def hay(codigo: str) -> bool:
    """True si el código (o cualquiera de sus equivalentes) figura con stock. Con el filtro apagado, siempre True."""
    if not activo():
        return True
    con = _con_stock(ARCHIVO.stat().st_mtime)
    c = (codigo or "").strip().lstrip("0")
    return c in con or (zafiro._de_zafiro(c) or c).lstrip("0") in con
