"""Instaladores de Windows para las PC de la farmacia (Edu, 26/12/2026).

Desplegable "Instaladores" del ☰ Menú del perfil Omar: elegís Chrome o Edge y bajás todo junto o el de un solo link.
Los .bat van siempre dentro de un .zip (Chrome suele frenar los .bat sueltos). Los archivos están en windows-instaladores/
(se regeneran con windows-instaladores/_fuente/generar.py) y se leen una sola vez: quedan en la caché.
"""

from __future__ import annotations

import io
import zipfile
from pathlib import Path

import streamlit as st

CARPETA = Path(__file__).parent / "windows-instaladores"
NAVEGADORES = ("Chrome", "Edge")
# Nombre que se ve -> parte del nombre de archivo (ver generar.py)
LINKS = {
    "App principal": "App-Principal",
    "Mostrador": "Mostrador",
    "Mostrador Web": "Mostrador-Web",
    "Caja": "Caja",
    "Trazabilidad (planilla)": "Trazabilidad",
    "Precios Salón/Repo": "Precios-Salon-Repo",
    "Clientes": "Clientes",
    "Precios Salón/Repo + Clientes": "Precios-Salon-Repo-y-Clientes",
}


def _zip(archivos: list[tuple[str, Path]]) -> bytes:
    memoria = io.BytesIO()
    with zipfile.ZipFile(memoria, "w", zipfile.ZIP_DEFLATED) as z:
        for nombre, ruta in archivos:
            z.write(ruta, nombre)
    return memoria.getvalue()


@st.cache_data(show_spinner=False)
def zips_de(navegador: str) -> dict[str, bytes]:
    """{'todos': zip completo, '<link>': zip con su Instalar + Desinstalar}. Se arma una sola vez por navegador."""
    carpeta = CARPETA / navegador
    todos = [(f"{navegador}/{p.name}", p) for p in sorted(carpeta.glob("*.bat"))]
    if (CARPETA / "LEEME.md").exists():
        todos.append(("LEEME.md", CARPETA / "LEEME.md"))
    salida = {"todos": _zip(todos)}
    for parte in LINKS.values():
        propios = [(p.name, p) for p in sorted(carpeta.glob(f"*-{parte}-{navegador}.bat"))]
        salida[parte] = _zip(propios)
    return salida


def disponible() -> bool:
    return all((CARPETA / n).is_dir() for n in NAVEGADORES)


def menu_instaladores(clave: str = "menu_instaladores") -> None:
    """Desplegable del ☰ Menú (solo perfil Omar)."""
    if not disponible():
        return
    with st.expander("Instaladores", icon="💾", key=clave):
        nav = st.segmented_control("Navegador de esa PC", NAVEGADORES, default="Chrome", key=f"{clave}_nav",
                                   label_visibility="collapsed") or "Chrome"
        zips = zips_de(nav)
        st.download_button(f"Bajar todos ({nav})", zips["todos"], file_name=f"LaEsquina-Instaladores-{nav}.zip",
                           mime="application/zip", key=f"{clave}_todos_{nav}", icon="📦", width="stretch")
        st.caption("O uno solo (viene en .zip):")
        for nombre, parte in LINKS.items():
            st.download_button(nombre, zips[parte], file_name=f"Instalar-{parte}-{nav}.zip", mime="application/zip",
                               key=f"{clave}_{parte}_{nav}", width="stretch")
        st.caption("Descomprimí y hacé doble clic en Instalar. Se abre solo al prender la PC.")
