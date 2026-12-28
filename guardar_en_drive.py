"""☁️ Botón "Guardar en Drive" para fotos sueltas (Edu, 27/12/2026): Góndolas y verificar precios.

Nada se guarda solo: la foto va a la carpeta privada "Uso - <uso>" del Drive de Edu solo cuando Omar toca el botón.
Solo se ve en el perfil Omar y solo si están los Secrets de Drive. Estas fotos no se marcan "finalizada": la limpieza
mensual del script nunca las borra.
"""
from __future__ import annotations

import streamlit as st

from lector import fotos_drive, registro


def disponible() -> bool:
    return st.session_state.get("perfil") == "Omar" and fotos_drive.listo()


def boton(uso: str, clave: str, contenido: bytes, etiqueta: str = "☁️ Guardar en Drive") -> bool:
    """Muestra el botón (si corresponde). Devuelve True en la corrida en que se guardó."""
    if not (contenido and disponible()):
        return False
    if not st.button(etiqueta, key=f"drive_{uso}_{clave}"):
        return False
    nombre = f"{uso}-{registro.ahora().strftime('%H%M%S')}-{clave}".replace(" ", "_")
    ref = fotos_drive.guardar(contenido, nombre, uso=uso)
    import estado_drive
    estado_drive.anotar("ok" if fotos_drive.es_de_drive(ref) else "planilla")
    if fotos_drive.es_de_drive(ref):
        st.toast(f"☁️ Guardada en tu Drive: carpeta «Uso - {uso}».")
        return True
    st.warning("No pude guardarla en Drive (¿Secrets o script?). La foto no se guardó.")
    return False
