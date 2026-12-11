"""Precio regular de Zafiro Mitre (lista del 9/12/2026) por código de barras exacto.

Zafiro muestra siempre el precio regular (sin descuento); el descuento se aplica aparte (Omar, 11/12/2026).
Edu eligió (11/12): si una oferta no tiene precio regular propio, se usa el de Zafiro, en el escáner, los
carteles y el Asistente. El precio cargado a mano o validado por Omar (✏️) manda sobre este.
La lista es solo de los artículos de las listas de ofertas (consultas/Zafiro_Precios.csv).
"""
from __future__ import annotations

import csv
from dataclasses import replace
from functools import lru_cache
from pathlib import Path

ARCHIVO = Path(__file__).resolve().parent.parent / "consultas" / "Zafiro_Precios.csv"
NOTA = "Precio regular de Zafiro (9/12/2026)"


@lru_cache(maxsize=1)
def precios(mtime: float = 0.0) -> dict[str, float]:
    if not ARCHIVO.exists():
        return {}
    with open(ARCHIVO, encoding="utf-8") as f:
        return {r["ean"]: float(r["precio"]) for r in csv.DictReader(f) if r.get("precio")}


def precio(codigo: str) -> float | None:
    c = "".join(ch for ch in str(codigo or "") if ch.isdigit()).lstrip("0")
    return precios(ARCHIVO.stat().st_mtime if ARCHIVO.exists() else 0.0).get(c) if c else None


def completar(lista):
    """Las mismas ofertas, con el precio de Zafiro en las que no traen precio regular ni precio final."""
    salida = []
    for o in lista:
        if o.codigo and o.precio is None and o.precio_oferta is None and (p := precio(o.codigo)):
            o = replace(o, precio=p, nota=f"{o.nota} · {NOTA}".strip(" ·"))
        salida.append(o)
    return salida


def con_zafiro(funcion):
    """Decorador de los lectores de ofertas (listas o Lectura con .ofertas)."""
    import functools

    @functools.wraps(funcion)
    def envuelta(*a, **k):
        r = funcion(*a, **k)
        if isinstance(r, list):
            return completar(r)
        if hasattr(r, "ofertas"):
            r.ofertas = completar(r.ofertas)
        return r
    return envuelta
