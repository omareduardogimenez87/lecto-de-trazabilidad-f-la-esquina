"""Instaladores de Windows para las PC de la farmacia (Edu, 26/12/2026).

Desplegable "Instaladores" del ☰ Menú del perfil Omar: elegís Chrome o Edge y bajás todo junto o el de un solo link.
Los .bat van siempre dentro de un .zip (Chrome suele frenar los .bat sueltos). Los archivos están en windows-instaladores/
(se regeneran con windows-instaladores/_fuente/generar.py) y se leen una sola vez: quedan en la caché.
"""

from __future__ import annotations

import base64
import io
import zipfile
from pathlib import Path

import streamlit as st

import links_propios
from lector import ticket_whatsapp

CARPETA = Path(__file__).parent / "windows-instaladores"
NOMBRE_ZIP = "La Esquina - Instaladores"  # la carpeta que se descomprime: todos los instaladores juntos, sin subcarpetas


def _zip(archivos: list[tuple[str, Path]]) -> bytes:
    memoria = io.BytesIO()
    with zipfile.ZipFile(memoria, "w", zipfile.ZIP_DEFLATED) as z:
        for nombre, ruta in archivos:
            z.write(ruta, nombre)
    return memoria.getvalue()


@st.cache_data(show_spinner=False)
def zip_de_todos() -> bytes:
    """Un solo .zip con todos los instaladores de Windows en una sola carpeta (Edu, 27/12/2026). Usan Chrome y, si no está,
    Edge. Se arma una sola vez por inicio de la app."""
    archivos = sorted(CARPETA.glob("Instalar *.bat")) + sorted(CARPETA.glob("Quitar *.bat"))
    archivos += [CARPETA / x for x in ("LEEME.md", "VERSION.txt") if (CARPETA / x).exists()]
    return _zip([(f"{NOMBRE_ZIP}/{p.name}", p) for p in archivos])


def version() -> str:
    """Fecha y novedad de los instaladores (windows-instaladores/VERSION.txt), para que se vea que se baja el último."""
    ruta = CARPETA / "VERSION.txt"
    return ruta.read_text(encoding="utf-8").strip() if ruta.exists() else ""


def disponible() -> bool:
    return any(CARPETA.glob("Instalar *.bat"))


STATIC = Path(__file__).parent / "static"

PASOS_CELULAR = (
    "**Android (Chrome)**\n"
    "1. Abrí el link (botón **Abrir** o escaneá el QR desde otro celular).\n"
    "2. Tocá los 3 puntitos ⋮ de Chrome → **Agregar a la pantalla principal** (o **Instalar app**).\n"
    "3. Dejá el nombre que sale y tocá **Agregar**.\n\n"
    "**iPhone (Safari)**\n"
    "1. Abrilo en **Safari** (no en Chrome).\n"
    "2. Tocá el botón Compartir ⬆ → **Agregar a inicio**.\n"
    "3. Tocá **Agregar**.\n\n"
    "Cada link queda con su nombre y su color. Se pueden tener todos en el mismo celular. "
    "Pedirá la contraseña o el nombre como siempre."
)


def links_celular() -> list[tuple[str, str, str]]:
    """(clave del ícono, nombre, dirección) de cada link, la app principal primero."""
    filas = []
    for clave, (nombre, query, _nombres) in links_propios.CELULAR.items():
        filas.append((clave, nombre, links_propios.BASE + query))
    return filas


def _icono_url(clave: str) -> str | None:
    ruta = STATIC / f"cel_{clave}_192.png"
    if not ruta.exists():
        return None
    return "data:image/png;base64," + base64.b64encode(ruta.read_bytes()).decode()


def menu_celular(clave: str) -> None:
    """Un renglón por link: ícono, Abrir y QR (para escanear desde otro celular). Los pasos van detrás del ❓."""
    from textos_ayuda import ayuda_oculta
    ayuda_oculta(PASOS_CELULAR)
    for _c, nombre, url in links_celular():
        icono = _icono_url(_c)
        if icono:
            st.markdown(f'<div style="display:flex;align-items:center;gap:.6rem;margin-top:.4rem;font-weight:700;">'
                        f'<img src="{icono}" style="width:2.4rem;height:2.4rem;border-radius:.6rem;box-shadow:0 1px 4px #0003;">'
                        f'<span>{nombre}</span></div>', unsafe_allow_html=True)
        else:
            st.markdown(f"**{nombre}**")
        a, b = st.columns(2)
        a.link_button("Abrir", url, width="stretch")
        with b.popover("QR", width="stretch"):
            st.markdown(f'<div style="max-width:14rem;margin:auto;background:#fff;padding:.4rem;">'
                        f'{ticket_whatsapp._qr_svg(url)}</div>', unsafe_allow_html=True)
            st.caption(url)


def menu_instaladores(clave: str = "menu_instaladores") -> None:
    """Desplegable del ☰ Menú (solo perfil Omar): Windows (un solo zip con todos) o Celular."""
    if not disponible():
        return
    with st.expander("Instaladores", icon="💾", key=clave):
        donde = st.segmented_control("Para", ("PC (Windows)", "Celular"), default="PC (Windows)", key=f"{clave}_donde",
                                     label_visibility="collapsed") or "PC (Windows)"
        if donde == "Celular":
            menu_celular(clave)
            return
        st.download_button("Bajar todos los instaladores", zip_de_todos(), file_name=f"{NOMBRE_ZIP}.zip", mime="application/zip",
                           key=f"{clave}_todos", icon="📦", width="stretch")
        if version():
            st.caption(f"Última versión: {version()}")
        st.caption("Descomprimí la carpeta y hacé doble clic en el Instalar de esa PC. Se abre solo al prender. Los pasos están en LEEME.md.")
