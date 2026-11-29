"""Referencia de para qué es un producto que no está en el vademécum (Bengue, Tafirol, shampoo...).

Archivo: consultas/Referencia_Productos.csv con columnas palabras;referencia;fuente.
Se busca por las palabras dentro del nombre del producto (sin tildes ni mayúsculas) y gana la
coincidencia más larga ("tafirol plus" antes que "tafirol"). Si las palabras son solo números
("102"), tienen que estar al principio del nombre. Es un dato de referencia (pedido de Edu,
29/11/2026): no reemplaza a la farmacéutica y nunca indica dosis.
Si no hay coincidencia, se usa la categoría del catálogo (CATEGORIAS).
"""

from __future__ import annotations

import csv
import re
import unicodedata
from pathlib import Path

ARCHIVO = Path(__file__).resolve().parent.parent / "consultas" / "Referencia_Productos.csv"

CATEGORIAS = {
    "perfumes & fragancias": "Perfume / fragancia",
    "maquillaje": "Maquillaje",
    "cuidado personal": "Producto de cuidado personal",
    "bebe & maternidad": "Producto para bebé y maternidad",
    "dermocosmetica": "Dermocosmético (cuidado de la piel)",
    "medicamentos venta libre": "Medicamento de venta libre",
    "nutricion & deporte": "Suplemento / nutrición deportiva",
    "hogar": "Artículo para el hogar",
    "salud & farmacia": "Artículo de salud y farmacia",
    "accesorios de belleza": "Accesorio de belleza",
    "accesorios": "Accesorio",
    "electronica": "Artículo electrónico",
    "regaleria": "Regalería",
}


def normal(texto: str) -> str:
    t = unicodedata.normalize("NFKD", texto or "").encode("ascii", "ignore").decode().lower()
    return " ".join(re.findall(r"[a-z0-9&]+", t))


def leer(archivo: Path = ARCHIVO) -> list[tuple[str, str, str]]:
    """[(palabras normalizadas, referencia, fuente)], de la más larga a la más corta."""
    if not archivo.exists():
        return []
    with archivo.open(encoding="utf-8-sig", newline="") as f:
        filas = [(normal(r.get("palabras", "")), (r.get("referencia") or "").strip(), (r.get("fuente") or "").strip())
                 for r in csv.DictReader(f, delimiter=";")]
    return sorted((x for x in filas if x[0] and x[1]), key=lambda x: -len(x[0]))


def buscar(tabla: list[tuple[str, str, str]], nombre: str, categoria: str = "") -> dict[str, str] | None:
    """{"accion", "fuente", "etiqueta"} para accion.texto(); None si no hay nada."""
    n = " " + normal(nombre) + " "
    for palabras, ref, fuente in tabla:
        if palabras.replace(" ", "").isdigit():
            if n.startswith(" " + palabras + " "):
                return {"accion": ref, "fuente": fuente, "etiqueta": "Referencia"}
        elif f" {palabras} " in n:
            return {"accion": ref, "fuente": fuente, "etiqueta": "Referencia"}
    cat = CATEGORIAS.get(normal(categoria))
    if cat:
        return {"accion": cat, "fuente": "categoría del catálogo", "etiqueta": "Referencia"}
    return None
