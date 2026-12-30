"""Instaladores de Windows para las PC de la farmacia (Edu, 26/12/2026).

Desplegable "Instaladores" del ☰ Menú del perfil Omar: elegís Chrome o Edge y bajás todo junto o el de un solo link.
Los .bat van siempre dentro de un .zip (Chrome suele frenar los .bat sueltos). Los archivos están en windows-instaladores/
(se regeneran con windows-instaladores/_fuente/generar.py) y se leen una sola vez: quedan en la caché.
"""

from __future__ import annotations

import base64
from urllib.parse import quote
import io
import zipfile
from pathlib import Path

import streamlit as st

import links_propios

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


@st.cache_data(show_spinner=False)
def zip_de_principal() -> bytes:
    """Solo el instalador (y el de quitar) de la app principal, para Germán ROC (Edu, 27/12/2026)."""
    archivos = [CARPETA / "Instalar App Principal.bat", CARPETA / "Quitar App Principal.bat"]
    archivos += [CARPETA / x for x in ("LEEME.md", "VERSION.txt") if (CARPETA / x).exists()]
    return _zip([(f"La Esquina - App Principal/{p.name}", p) for p in archivos if p.exists()])


# Nombre de los .bat de cada link (windows-instaladores/Instalar <nombre>.bat) según la clave de links_propios.CELULAR.
NOMBRE_BAT = {"principal": "App Principal", "mostrador": "Mostrador", "mostrador_web": "Mostrador Web", "caja": "Caja",
              "planilla_trazabilidad": "Trazabilidad", "precios_equipo_mitre": "Precios Salon-Repo", "consulta_clientes": "Clientes"}


@st.cache_data(show_spinner=False)
def zip_de_link(clave: str) -> bytes:
    """Solo el instalador (y el de quitar) de UN link, para el ☰ de ese link (Edu, 29/12/2026)."""
    nombre = NOMBRE_BAT[clave]
    archivos = [CARPETA / f"Instalar {nombre}.bat", CARPETA / f"Quitar {nombre}.bat"]
    archivos += [CARPETA / x for x in ("LEEME.md", "VERSION.txt") if (CARPETA / x).exists()]
    return _zip([(f"La Esquina - {nombre}/{p.name}", p) for p in archivos if p.exists()])


def version() -> str:
    """Fecha y novedad de los instaladores (windows-instaladores/VERSION.txt), para que se vea que se baja el último."""
    ruta = CARPETA / "VERSION.txt"
    return ruta.read_text(encoding="utf-8").strip() if ruta.exists() else ""


def disponible() -> bool:
    return any(CARPETA.glob("Instalar *.bat"))


ICONO = "📱"  # al lado del título del desplegable, como los demás del ☰
STATIC = Path(__file__).parent / "static"

PASOS_CELULAR = (
    "**Android (Chrome)**\n"
    "1. Tocá **Abrir** en el link que quieras (se abre en una pestaña nueva).\n"
    "2. Tocá los 3 puntitos ⋮ de Chrome → **Agregar a la pantalla principal** (o **Instalar app**).\n"
    "3. Dejá el nombre que sale y tocá **Agregar**.\n\n"
    "**iPhone (Safari)**\n"
    "1. Abrilo en **Safari** (no en Chrome).\n"
    "2. Tocá el botón Compartir ⬆ → **Agregar a inicio**.\n"
    "3. Tocá **Agregar**.\n\n"
    "Cada link queda con su nombre y su color. Se pueden tener todos en el mismo celular. "
    "Pedirá la contraseña o el nombre como siempre."
)


def sistema() -> str:
    """Desde qué se entró, según el navegador: "android", "iphone" (también iPad) o "pc". Si no se puede saber, "pc"."""
    try:
        ua = str(st.context.headers.get("User-Agent", "")).lower()
    except Exception:
        return "pc"
    if "android" in ua:
        return "android"
    if "iphone" in ua or "ipad" in ua or "ipod" in ua:
        return "iphone"
    return "pc"


def pasos_para(sis: str) -> str:
    """Los pasos del sistema de este celular (Android o iPhone); si no se sabe cuál es, los dos."""
    android, resto = PASOS_CELULAR.split("**iPhone (Safari)**")
    iphone = "**iPhone (Safari)**" + resto.split("\n\nCada link")[0]
    cierre = "Cada link" + resto.split("\n\nCada link")[1]
    if sis == "android":
        return android.strip() + "\n\n" + cierre
    if sis == "iphone":
        return iphone.strip() + "\n\n" + cierre
    return PASOS_CELULAR


PASOS_AQUI_ANDROID = ("**Android (Chrome)**\n1. Tocá los 3 puntitos ⋮ de Chrome (arriba a la derecha).\n"
                      "2. Tocá **Agregar a la pantalla principal** (o **Instalar app**).\n3. Tocá **Agregar**.")
PASOS_AQUI_IPHONE = ("**iPhone (Safari)**\n1. Tené abierta esta página en **Safari** (no en Chrome).\n"
                     "2. Tocá el botón Compartir ⬆ → **Agregar a inicio**.\n3. Tocá **Agregar**.")


def pasos_aqui(sis: str) -> str:
    """Pasos para guardar ESTE link (el que ya está abierto) en la pantalla de inicio: sin "Abrir", 3 pasos."""
    if sis == "android":
        return PASOS_AQUI_ANDROID
    if sis == "iphone":
        return PASOS_AQUI_IPHONE
    return PASOS_AQUI_ANDROID + "\n\n" + PASOS_AQUI_IPHONE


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


def menu_celular(clave: str, solo: str | None = None) -> None:
    """Un renglón por link: ícono, nombre y Abrir. Los pasos para agregarlo a la pantalla de inicio van detrás del ❓.
    Sin códigos QR (Edu, 27/12/2026): el celular se usa abriendo el link."""
    from textos_ayuda import ayuda_oculta
    st.markdown("<style>.letra-grande { font-size: 1.05rem; line-height: 1.45; color: #263238; margin: .5rem 0 .8rem; }</style>",
                unsafe_allow_html=True)
    if not solo:
        ayuda_oculta(pasos_para(sistema()))
    for _c, nombre, url in links_celular():
        if solo and _c != solo:
            continue
        icono = _icono_url(_c)
        if icono:
            st.markdown(f'<div style="display:flex;align-items:center;gap:.6rem;margin:.9rem 0 .7rem;font-weight:700;font-size:1.15rem;">'
                        f'<img src="{icono}" style="width:2.8rem;height:2.8rem;border-radius:.6rem;box-shadow:0 1px 4px #0003;">'
                        f'<span>{nombre}</span></div>', unsafe_allow_html=True)
        else:
            st.markdown(f"**{nombre}**")
        if solo == "consulta_clientes":  # el cliente no va a tocar un ❓: los 3 pasos a la vista (pedido de Edu, 30/12/2026)
            st.markdown('<div class="letra-grande"><b>Guardalo en tu celular en 3 pasos:</b></div>', unsafe_allow_html=True)
            st.markdown(pasos_aqui(sistema()))
        elif solo:  # equipo: ya está en ese link, sin "Abrir"; los pasos detrás del ❓
            ayuda_oculta(pasos_aqui(sistema()))
            st.markdown('<div class="letra-grande">Ya estás en este link. Tocá el ❓ y seguí los pasos para dejarlo '
                        'en la pantalla de inicio.</div>', unsafe_allow_html=True)
        else:
            st.link_button("Abrir", url, width="stretch", key=f"{clave}_abrir_{_c}")


# Dibujos de los dos botones de arriba (Edu, 27/12/2026): computadora con el logo de Windows y celular con los logos de Android y
# iPhone. Son SVG en el código (no archivos de imagen), así viajan con la app.
_SVG_PC = (
    '<svg viewBox="0 0 120 84" xmlns="http://www.w3.org/2000/svg" aria-hidden="true" style="width:100%;max-width:9rem;height:auto;">'
    '<rect x="14" y="4" width="92" height="58" rx="6" fill="#37474f"/><rect x="19" y="9" width="82" height="48" rx="2" fill="#e3f2fd"/>'
    '<g fill="#0078d4"><path d="M44 20l16-2.2v15H44z"/><path d="M62.5 17.5L82 15v18H62.5z"/><path d="M44 35h16v15l-16-2.2z"/>'
    '<path d="M62.5 35H82v18l-19.5-2.5z"/></g>'
    '<path d="M50 62h20l4 12H46z" fill="#546e7a"/><rect x="36" y="74" width="48" height="6" rx="3" fill="#37474f"/></svg>')
_SVG_CEL = (
    '<svg viewBox="0 0 120 84" xmlns="http://www.w3.org/2000/svg" aria-hidden="true" style="width:100%;max-width:9rem;height:auto;">'
    '<rect x="36" y="2" width="48" height="80" rx="9" fill="#37474f"/><rect x="40" y="10" width="40" height="64" rx="3" fill="#f5f5f5"/>'
    '<rect x="52" y="5" width="16" height="2.5" rx="1.2" fill="#78909c"/>'
    # Android (verde): cabeza con antenas y ojos
    '<g transform="translate(41 14) scale(1.35)"><path d="M3 15a11 11 0 0 1 22 0z" fill="#3ddc84"/><circle cx="9.5" cy="11" r="1.4" fill="#f5f5f5"/>'
    '<circle cx="18.5" cy="11" r="1.4" fill="#f5f5f5"/><path d="M6.5 3.6l2.6 3M21.5 3.6l-2.6 3" stroke="#3ddc84" stroke-width="1.6" stroke-linecap="round"/></g>'
    # iPhone (manzana negra con hoja)
    '<g transform="translate(40.5 40) scale(1.8)"><path d="M11.5 5.5c-1.6-1.3-4.2-1.1-5.6.6-2.4 2.8-1.4 8.2 1.2 10.6.9.9 1.8 1.4 2.8.9 1-.4 1.6-.5 2.6 0 1.1.5 2-.1 2.7-1 .5-.6.8-1.2 1-1.8-1.7-.7-2.7-2.6-2.2-4.5.3-1.2 1-2 2-2.5-1.1-1.6-3.3-2.5-4.5-2.3z" fill="#263238"/>'
    '<path d="M12.2 0c.1 1.6-.9 3-2.3 3.5-.2-1.5.8-3.1 2.3-3.5z" fill="#263238"/></g>'
    '<rect x="54" y="68" width="12" height="2.4" rx="1.2" fill="#b0bec5"/></svg>')


def _esconder_si_ya_es_app(clave: str) -> None:
    """Si el link ya está abierto como app instalada (display-mode standalone/fullscreen/minimal-ui, o iPhone "agregado a inicio"),
    esconde el desplegable: no tiene sentido instalar lo ya instalado. Lo hace el navegador, desde afuera del iframe."""
    import streamlit.components.v1 as components
    components.html(
        "<script>(function(){const w=window.parent;const d=w.document;"
        "const app=['standalone','fullscreen','minimal-ui'].some(m=>w.matchMedia('(display-mode: '+m+')').matches)||w.navigator.standalone===true;"
        f"const id='ocultar-{clave}';let st=d.getElementById(id);"
        "if(app){if(!st){st=d.createElement('style');st.id=id;"
        f"st.textContent='.st-key-{clave}{{display:none !important}}';d.head.appendChild(st);}}}})();</script>", height=0)


def _elegir(clave: str, donde: str) -> None:
    st.session_state[f"{clave}_donde"] = donde


def menu_instaladores(clave: str = "menu_instaladores", solo: str | None = None) -> None:
    """Desplegable del ☰ Menú: PC (un zip) o Celular, dos botones con dibujo, lado a lado. Sin solo: todos los links (perfil Omar).
    Con solo="<clave del link>": únicamente el de ese link (Edu, 29/12/2026). Consulta Clientes (pública) lleva solo el celular:
    el de PC, de pantalla completa, se baja desde la sesión de Omar. Se esconde si ya se abrió como app instalada."""
    if not disponible() or (solo and solo not in NOMBRE_BAT):
        return
    _esconder_si_ya_es_app(clave)
    solo_celular = solo == "consulta_clientes"
    with st.expander("Instalar" if solo else "Instaladores", icon=ICONO, key=clave):
        if f"{clave}_donde" not in st.session_state:  # arranca marcado según desde dónde se entra; se cambia a mano (Edu, 27/12/2026)
            st.session_state[f"{clave}_donde"] = "Celular" if sistema() in ("android", "iphone") else "PC (Windows)"
        donde = "Celular" if solo_celular else st.session_state[f"{clave}_donde"]
        # El dibujo es parte del botón (fondo del botón), así tocar el dibujo elige igual que tocar el texto.
        css = ".st-key-" + clave + "_pick [data-testid='stHorizontalBlock'] { flex-wrap: nowrap !important; gap: .5rem; }"
        css += ".st-key-" + clave + "_pick [data-testid='stColumn'] { min-width: 0 !important; }"
        for etiqueta, svg in (("PC", _SVG_PC), ("Celular", _SVG_CEL)):
            url = "data:image/svg+xml," + quote(svg.replace(' style="width:100%;max-width:9rem;height:auto;"', ""))
            css += (f".st-key-{clave}_btn_{etiqueta} button {{ background-image: url(\"{url}\"); background-repeat: no-repeat;"
                    " background-position: center .6rem; background-size: 84% auto; padding-top: 5rem; min-height: 8rem;"
                    " align-items: flex-end; border: 2px solid #cfd8dc; }"
                    f" .st-key-{clave}_btn_{etiqueta} button[data-testid='stBaseButton-primary'] {{ background-color: #efe3f5 !important;"
                    " border: 3px solid #8b5a9e !important; color: #4a2a5a !important; }"
                    f" .st-key-{clave}_btn_{etiqueta} button p {{ font-size: 1.2rem !important; font-weight: 700; }}")
        css += ".st-key-" + clave + " .letra-grande { font-size: 1.05rem; line-height: 1.45; color: #263238; margin: .5rem 0 .8rem; }"
        st.markdown("<style>" + css + "</style>", unsafe_allow_html=True)
        if not solo_celular:
            with st.container(key=f"{clave}_pick"):
                c1, c2 = st.columns(2)
                for col, nombre, etiqueta in ((c1, "PC (Windows)", "PC"), (c2, "Celular", "Celular")):
                    with col:
                        st.button(etiqueta, key=f"{clave}_btn_{etiqueta}", on_click=_elegir, args=(clave, nombre), width="stretch",
                                  type="primary" if donde == nombre else "secondary")
        if donde == "Celular":
            menu_celular(clave, solo)
            return
        if solo:  # un solo link: su instalador
            nom = NOMBRE_BAT[solo]
            st.download_button(f"Bajar el instalador: {nom}", zip_de_link(solo), file_name=f"La Esquina - {nom}.zip",
                               mime="application/zip", key=f"{clave}_uno", icon="📦", width="stretch")
        else:
            st.download_button("Bajar todos los instaladores", zip_de_todos(), file_name=f"{NOMBRE_ZIP}.zip", mime="application/zip",
                               key=f"{clave}_todos", icon="📦", width="stretch")
        if version():
            st.markdown(f'<div class="letra-grande"><b>Última versión:</b> {version()}</div>', unsafe_allow_html=True)
        st.markdown('<div class="letra-grande">Descomprimí la carpeta y hacé doble clic en el Instalar de esa PC. '
                    'Se abre solo al prender. Los pasos están en LEEME.md.</div>', unsafe_allow_html=True)
