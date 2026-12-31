"""Botón "Buscar en Google" del Asistente (Edu, 31/12/2026): abre la búsqueda en otra ventana, sin armar resultados adentro.

Privacidad: nunca se manda a Google algo que pueda ser un DNI, un número de afiliado, una matrícula o un teléfono.
Solo pasa texto con letras, o un código de barras entero (12 a 14 números y nada más).
"""
from __future__ import annotations

import re
from urllib.parse import quote_plus

from .consultas import normalizar

# Palabras que indican una consulta de personas, afiliados o recetas: esas búsquedas no salen de la app.
PRIVADAS = {"dni", "afiliado", "afiliada", "afiliados", "matricula", "isspse", "padron", "credencial", "documento", "cuil", "cuit",
            "paciente", "receta", "recetas", "telefono", "tel", "celular", "nombre", "apellido"}


def url(pregunta: str) -> str:
    """El link de Google para esa búsqueda, o "" si no corresponde mostrarlo."""
    q = re.sub(r"\s+", " ", (pregunta or "").replace("*", " ")).strip()
    if len(q) < 3:
        return ""
    solo_numeros = re.sub(r"[\s.\-]", "", q)
    if solo_numeros.isdigit():
        if not 12 <= len(solo_numeros) <= 14:  # no es un código de barras: puede ser un DNI, un afiliado o un teléfono
            return ""
        q = solo_numeros
    elif re.search(r"\d{6,}", re.sub(r"[\s.\-]", "", q)):  # un texto con un número largo adentro (DNI, afiliado...)
        return ""
    elif not re.search(r"[a-záéíóúñ]{3}", q.lower()):
        return ""
    if set(normalizar(q).split()) & PRIVADAS:
        return ""
    return "https://www.google.com/search?q=" + quote_plus(q)
