"""Turnos de una persona sacados del horario cargado (sección 2.1 de la base de consultas).

Sirve para el contador del reloj: cuánto falta para que empiece o termine el turno de quien se identificó
(pedido de Edu, 19/12/2026). La cuenta regresiva la hace el navegador; acá solo se calcula cuándo empieza
y cuándo termina cada turno de la semana cargada, como momentos exactos (milisegundos desde 1970).
"""

from __future__ import annotations

import json
import re
import unicodedata
from datetime import date, datetime, timedelta
from functools import lru_cache
from zoneinfo import ZoneInfo

from lector import consultas, personal

TZ = ZoneInfo("America/Argentina/Buenos_Aires")
_TRAMO = re.compile(r"(\d{1,2})(?::(\d{2}))?\s*[–-]\s*(\d{1,2})(?::(\d{2}))?")


def _palabras(texto: str) -> set[str]:
    """Las palabras de un nombre, en minúsculas y sin tildes ni signos: "Majo (M. José Sardaña)" → {majo, m, jose, sardana}."""
    t = unicodedata.normalize("NFKD", texto or "")
    t = "".join(c for c in t if not unicodedata.combining(c)).lower()
    return set(re.findall(r"[a-z]+", t))


def tramos(celda: str) -> list[tuple[int, int]]:
    """Los tramos de una celda del horario, en minutos desde las 00:00: "9–13 / 18–22" → [(540, 780), (1080, 1320)].
    Si el fin es igual o menor que el inicio, termina al día siguiente ("15:30–00" → (930, 1440))."""
    lista = []
    for h1, m1, h2, m2 in _TRAMO.findall(celda or ""):
        ini = int(h1) * 60 + int(m1 or 0)
        fin = int(h2) * 60 + int(m2 or 0)
        if fin <= ini:
            fin += 24 * 60
        lista.append((ini, fin))
    return lista


def fila_de(persona: str, filas: list[list[str]], lista: list[dict] | None = None) -> list[str] | None:
    """La fila de la tabla de horarios que es de esa persona (el nombre con que entra a la app: "Sabri", "Yessi", "Omar"...).
    Se apoya en personal.json (nombre completo y sobrenombres) y, si no está ahí, en el nombre de pila."""
    quien = _palabras(persona)
    if not quien:
        return None
    lista = personal.cargar() if lista is None else lista
    for p in lista:
        partes = p["nombre"].split()
        if not partes:
            continue
        primero = _palabras(partes[0])
        apodos = set().union(*[_palabras(s) for s in p["sobrenombres"]]) if p["sobrenombres"] else set()
        apellido = _palabras(partes[-1])
        if apellido and quien <= (primero | apodos):
            for f in filas:
                if apellido <= _palabras(f[0]):
                    return f
    primero = next(iter(_palabras(persona.split()[0])), "")
    for f in filas:
        if primero and primero in _palabras(f[0]):
            return f
    return None


def turnos(persona: str, base: consultas.Base | None = None, lista: list[dict] | None = None) -> list[tuple[datetime, datetime]]:
    """[(inicio, fin)] de todos los turnos de esa persona en el período cargado, con hora de Argentina.
    Lista vacía si no hay horario cargado o la persona no figura."""
    base = base or _base()
    if not persona or not base.periodo or not base.tabla_horario:
        return []
    encabezado, filas = base.tabla_horario
    fila = fila_de(persona, filas, lista)
    if not fila:
        return []
    salida = []
    for i in range(2, len(encabezado)):
        dia: date = base.periodo[0] + timedelta(days=i - 2)
        if i >= len(fila):
            break
        for ini, fin in tramos(fila[i]):
            medianoche = datetime(dia.year, dia.month, dia.day, tzinfo=TZ)
            salida.append((medianoche + timedelta(minutes=ini), medianoche + timedelta(minutes=fin)))
    return sorted(salida)


def _mtime() -> float:
    try:
        return consultas.ARCHIVO.stat().st_mtime
    except OSError:
        return 0.0


@lru_cache(maxsize=2)
def _leer(mtime: float) -> consultas.Base:
    return consultas.leer()


def _base() -> consultas.Base:
    """La base de consultas; se vuelve a leer solo si el archivo cambió."""
    return _leer(_mtime())


def para_reloj(persona: str | None) -> str:
    """Los turnos como lista JSON de [inicio, fin] en milisegundos, para que el reloj del navegador haga la cuenta.
    Sin persona, o si algo falla, "[]" (el reloj queda como siempre)."""
    if not persona:
        return "[]"
    try:
        return json.dumps([[int(i.timestamp() * 1000), int(f.timestamp() * 1000)] for i, f in turnos(persona)])
    except Exception:
        return "[]"
