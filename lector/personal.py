"""Personal de la sucursal (personal.json): nombre completo, sobrenombres y puesto.

Sirve para elegir quién manda un pedido a Germán o una nota/borrador en Gestión de Precios,
buscando por nombre de pila, nombre completo o sobrenombre (pedido de Edu, 30/11/2026).
"""

from __future__ import annotations

import json
import unicodedata
from pathlib import Path

ARCHIVO = Path(__file__).resolve().parent.parent / "personal.json"


def _sin_tildes(texto: str) -> str:
    texto = unicodedata.normalize("NFKD", texto or "")
    return "".join(c for c in texto if not unicodedata.combining(c)).lower().strip()


def cargar(archivo: Path = ARCHIVO) -> list[dict]:
    """La lista del personal. Si el archivo falta o está mal escrito, devuelve una lista vacía."""
    try:
        datos = json.loads(Path(archivo).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    lista = []
    for p in datos.get("personal", []):
        nombre = str(p.get("nombre", "")).strip()
        if nombre:
            lista.append({"nombre": nombre, "sobrenombres": [str(s).strip() for s in p.get("sobrenombres", []) if str(s).strip()],
                          "puesto": str(p.get("puesto", "")).strip()})
    return lista


def etiqueta(p: dict) -> str:
    """Lo que se ve en la lista: 'Yesica Guzmán · Ventas'. Los sobrenombres no se muestran (pedido de Edu,
    30/11/2026): sirven para buscar (ver buscar())."""
    return f"{p['nombre']} · {p['puesto']}" if p["puesto"] else p["nombre"]


def buscar(texto: str, lista: list[dict]) -> dict | None:
    """La persona que corresponde a un nombre de pila, nombre completo o sobrenombre (sin tildes ni mayúsculas).
    Sirve para que, si en la app se tocó "Yessi", ya aparezca elegida Yesica Guzmán."""
    t = _sin_tildes(texto)
    if not t:
        return None
    for p in lista:
        if t == _sin_tildes(p["nombre"]) or t in (_sin_tildes(s) for s in p["sobrenombres"]):
            return p
    for p in lista:
        if t == _sin_tildes(p["nombre"].split()[0]):
            return p
    # Lo que se empezó a escribir ("gast", "silvit"): si es el comienzo de una sola persona, es esa.
    empiezan = [p for p in lista
                if any(w.startswith(t) for w in _sin_tildes(p["nombre"]).replace(".", " ").split() + [_sin_tildes(s) for s in p["sobrenombres"]])]
    return empiezan[0] if len(empiezan) == 1 else None
