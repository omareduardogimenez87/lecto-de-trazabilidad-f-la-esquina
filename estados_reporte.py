"""Colores, íconos y palabras de cada estado de un reporte a Germán, en UN solo lugar (Edu, 27/12/2026).

Lo usan el historial del chat de cada persona y la bandeja de Germán, para que se lean igual en los dos lados.
Para cambiar un color o una palabra, tocar solo ESTADOS. Cada uno: (color, ícono, palabra).
"""

from __future__ import annotations

HORAS_SIN_RESPUESTA = 48  # un reporte sin ver pasa a rojo "Sin respuesta" después de tantas horas

ESTADOS = {
    "enviado": ("#8696A0", "⚪", "Enviado"),
    "visto": ("#2563EB", "🔵", "Visto"),
    "proceso": ("#E0A800", "🟡", "En proceso"),
    "resuelto": ("#1E8E3E", "🟢", "Resuelto"),
    "sin_respuesta": ("#DC2626", "🔴", "Sin respuesta"),
}


def clave(estado: str, horas: float | None = None, archivado: bool = False) -> str:
    """Qué estado visual le toca a un reporte: estado de la bandeja ("nuevo", "visto", "en proceso", "procesado",
    "finalizado"), horas desde que se mandó y si Germán lo archivó (archivado se sigue viendo como resuelto)."""
    if estado == "finalizado" or archivado:
        return "resuelto"
    if estado in ("en proceso", "procesado"):
        return "proceso"
    if estado == "visto":
        return "visto"
    return "sin_respuesta" if horas is not None and horas >= HORAS_SIN_RESPUESTA else "enviado"


def visual(estado: str, horas: float | None = None, archivado: bool = False) -> tuple[str, str, str]:
    return ESTADOS[clave(estado, horas, archivado)]


def leyenda() -> str:
    return " · ".join(f"{i} {p}" for _, i, p in ESTADOS.values())
