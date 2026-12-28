"""Precio regular de Zafiro Mitre (lista del 9/12/2026) por código de barras exacto.

Zafiro muestra siempre el precio regular (sin descuento); el descuento se aplica aparte (Omar, 11/12/2026).
Edu eligió (11/12): si una oferta no tiene precio regular propio, se usa el de Zafiro, en el escáner, los
carteles y el Asistente. El precio cargado a mano o validado por Omar (✏️) manda sobre este.
La lista es toda la de Zafiro Mitre con precio (consultas/Zafiro_Precios.csv: código, precio, fecha, descripción, laboratorio).
"""
from __future__ import annotations

import csv
import re
from dataclasses import replace
from functools import lru_cache
from pathlib import Path

ARCHIVO = Path(__file__).resolve().parent.parent / "consultas" / "Zafiro_Precios.csv"
NOTA = "Precio regular de Zafiro (9/12/2026)"


@lru_cache(maxsize=1)
def _filas(mtime: float = 0.0) -> dict[str, dict]:
    if not ARCHIVO.exists():
        return {}
    with open(ARCHIVO, encoding="utf-8") as f:
        return {r["ean"].strip().lstrip("0"): r for r in csv.DictReader(f)}  # sin ceros adelante: se busca igual con o sin ellos


@lru_cache(maxsize=1)
def precios(mtime: float = 0.0) -> dict[str, float]:
    return {e: float(r["precio"]) for e, r in _filas(mtime).items() if r.get("precio")}


def _mtime() -> float:
    return ARCHIVO.stat().st_mtime if ARCHIVO.exists() else 0.0


def _limpio(codigo: str) -> str:
    return "".join(ch for ch in str(codigo or "") if ch.isdigit()).lstrip("0")


def id_escrito(texto: str) -> str:
    """"id 46942", "ID 46942", "id46942" o "ID: 46942" -> "0000046942" (el ID interno de Zafiro, de 10 cifras).
    Edu, 23/12/2026: los IDs cortos (5 cifras o menos) se buscan con el prefijo "id". Otro texto vuelve igual."""
    import re
    m = re.fullmatch(r"\s*id\s*[:#.\-]?\s*(\d{1,10})\s*", texto or "", re.IGNORECASE)
    return m.group(1).zfill(10) if m else texto


def ficha(codigo: str) -> dict | None:
    """Nombre, presentación, laboratorio y precio regular de un código EXACTO de la lista de Zafiro."""
    r = _filas(_mtime()).get(_de_zafiro(codigo))
    return _armar(r) if r else None


def id_interno(codigo: str) -> str:
    """Código interno de Zafiro (10 dígitos, ej. 0000148336) de un código de barras o interno."""
    r = _filas(_mtime()).get(_de_zafiro(codigo))
    return (r.get("id") or "").zfill(10) if r and r.get("id") else ""


def _armar(r: dict) -> dict:
    nombre, _, resto = (r.get("descripcion") or "").partition("|")
    return {"ean": r["ean"], "producto": nombre.strip(), "presentacion": resto.replace("|", " ").strip(),
            "laboratorio": r.get("laboratorio") or "", "precio": float(r["precio"]) if r.get("precio") else None,
            "fecha": r.get("fecha") or ""}


def _sin_tildes(t: str) -> str:
    """Minúsculas y sin tildes; "genérico/generica/gen." valen todos "gen" (Edu, 12/12/2026)."""
    import re
    import unicodedata
    t = "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")
    return re.sub(r"\bgener\w*", "gen", t)


normalizar = _sin_tildes


@lru_cache(maxsize=1)
def _indice(mtime: float = 0.0) -> list[tuple[dict, str]]:
    """Cada fila con su nombre ya sin tildes: así buscar no limpia 39 mil nombres en cada búsqueda (15/12/2026)."""
    return [(r, _sin_tildes(r.get("descripcion") or "")) for r in _filas(mtime).values()]


def buscar(texto: str, maximo: int = 8) -> list[dict]:
    """Código exacto o todas las palabras en el nombre (sin tildes ni mayúsculas). Los que tienen precio, primero."""
    t = (texto or "").strip()
    if re.fullmatch(r"\d[\d ]{5,}", t):  # código con espacios de más ("7791 2742 00472")
        t = t.replace(" ", "")
    if t.isdigit() and len(t) >= 6:
        f = ficha(t)
        return [f] if f else []
    palabras = _sin_tildes(t).split()
    if not palabras or sum(len(w) for w in palabras) < 3:
        return []
    hallados = [r for r, nombre in _indice(_mtime()) if all(w in nombre for w in palabras)]
    hallados.sort(key=lambda r: not r.get("precio"))
    return [_armar(r) for r in hallados[:maximo]]


ARCHIVO_EQUIV = Path(__file__).resolve().parent.parent / "consultas" / "Zafiro_Equivalentes.csv"


@lru_cache(maxsize=1)
def _equivalentes(mtime: float = 0.0) -> dict[str, str]:
    """Códigos de barras viejos o de las listas de comercial que en Zafiro son el MISMO artículo con otro código
    (Edu, 11/12/2026: un artículo puede tener 4 o 5 códigos). Código de la lista -> código de Zafiro."""
    if not ARCHIVO_EQUIV.exists():
        return {}
    with open(ARCHIVO_EQUIV, encoding="utf-8") as f:
        return {r["codigo"].lstrip("0"): r["codigo_zafiro"].lstrip("0") for r in csv.DictReader(f)}


@lru_cache(maxsize=1)
def _por_codigo_interno(mtime: float = 0.0) -> dict[str, str]:
    """Código interno de Zafiro (el de 10 dígitos, ej. 0000148336) -> código de barras de la fila."""
    return {r["id"]: e for e, r in _filas(mtime).items() if r.get("id")}


def _de_zafiro(codigo: str) -> str:
    c = _limpio(codigo)
    if c in _filas(_mtime()):
        return c
    if c in _por_codigo_interno(_mtime()):  # el código interno de Zafiro, con o sin ceros adelante
        return _por_codigo_interno(_mtime())[c]
    m = ARCHIVO_EQUIV.stat().st_mtime if ARCHIVO_EQUIV.exists() else 0.0
    return _equivalentes(m).get(c, c)


def precio(codigo: str) -> float | None:
    c = _de_zafiro(codigo)
    return precios(_mtime()).get(c) if c else None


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


# Cambios de precio de Zafiro (Edu, 26/12/2026): cada vez que se carga un reporte de cambios queda anotada la fecha de
# CARGA (cuándo entró a la app) y el período de los cambios (cuándo cambió el precio en Zafiro). No se confunden.
ARCHIVO_CARGAS = ARCHIVO.parent / "Zafiro_Cargas.json"
ARCHIVO_CAMBIOS = ARCHIVO.parent / "Zafiro_Cambios.csv"


def cargas() -> list[dict]:
    """Las cargas de cambios de precio, la más nueva primero: carga, desde, hasta (fechas ISO), cantidad, nota."""
    import json

    if not ARCHIVO_CARGAS.exists():
        return []
    datos = json.loads(ARCHIVO_CARGAS.read_text(encoding="utf-8")).get("cargas", [])
    return sorted(datos, key=lambda c: c["carga"], reverse=True)


def cambios(carga: str = "") -> list[dict]:
    """Artículos con precio nuevo de una carga (la última si no se dice): ean, id, descripcion, laboratorio,
    anterior, nuevo y fecha_cambio."""
    if not ARCHIVO_CAMBIOS.exists():
        return []
    if not carga:
        todas = cargas()
        carga = todas[0]["carga"] if todas else ""
    with open(ARCHIVO_CAMBIOS, encoding="utf-8") as f:
        return [r for r in csv.DictReader(f) if r["carga"] == carga]


def rotulo_carga(c: dict) -> str:
    """"Cargados el 26/12 · cambios del 21/12 al 24/12"."""
    from datetime import date

    f = lambda s: date.fromisoformat(s).strftime("%d/%m")
    desde, hasta = f(c["desde"]), f(c["hasta"])
    periodo = desde if desde == hasta else f"{desde} al {hasta}"
    return f"Cargados el {f(c['carga'])} · cambios del {periodo}"
