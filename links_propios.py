"""Nombres de los links propios de la app (Edu, 18/12/2026).

Nombres nuevos: ?consulta-clientes, ?consulta-precios, ?planilla-trazabilidad.
Los nombres viejos (?consulta, ?verificador, ?planilla) siguen andando, así los accesos guardados no se rompen.
"""
from __future__ import annotations

import streamlit as st

CLIENTES = ("consulta-clientes", "consulta")
PRECIOS = ("consulta-precios", "verificador", "mostrador-web", "caja")  # mostrador-web y caja: igual formato, otras personas (Edu, 26/12/2026)
CAJA = ("caja",)  # Caja: Blanca, Sabri y Majo; mismo formato y menú que Mostrador Web (Edu, 26/12/2026)
WEB = ("mostrador-web",)  # Mostrador Web: Anita, Cecilia, Agustín y Nicolás; sin Trazabilidad
PLANILLA = ("planilla-trazabilidad", "planilla")
MOSTRADOR = ("mostrador",)  # Edu, 18/12/2026: Control de trazabilidad + Asistente fijo abajo + menú ☰
# Quiénes pueden entrar por ese link (nombres de la app): Ventas y las farmacéuticas.
PERSONAS_MOSTRADOR = ("Silvia", "Yessi", "Heber", "Claudia", "Fernanda")
# Edu, 19/12/2026: en ?consulta-precios entran con su nombre Perfumería, Caja, Repo y Mantenimiento (Gestión de precios y Reportes).
# Edu, 26/12/2026: Precios Salón/Repo. Blanca, Sabri y Majo salen (tienen su link ?caja); entra Germán F. (Francavilla, no el ROC).
PERSONAS_PRECIOS = ("Johana", "Flor", "Daiana", "Sol", "Gastón", "Analía", "Germán F.")

PERSONAS_CAJA = ("Blanca", "Sabri", "Majo")
PERSONAS_WEB = ("Anita", "Cecilia", "Agustín", "Nicolás", "Juan Ca.", "Juan Cr.", "Ignacio G.", "Yasmin E.")


def personas_precios() -> tuple[str, ...]:
    """Quiénes pueden iniciar sesión en este link: las 4 del Mostrador Web o el equipo de Precios."""
    if activo(WEB):
        return PERSONAS_WEB
    return PERSONAS_CAJA if activo(CAJA) else PERSONAS_PRECIOS


def perfil_del_link() -> str | None:
    """Mostrador Web y Caja tienen su propio perfil (Asistente, Reportes a Germán y TI); Precios Equipo Mitre, no."""
    return "Mostrador Web" if activo(WEB) else "Caja" if activo(CAJA) else None


def sin_escaner() -> bool:
    """Mostrador Web y Caja: la entrada es solo el Asistente (sin el escáner de Precios Equipo Mitre)."""
    return perfil_del_link() is not None


def titulo_precios() -> str:
    return perfil_del_link() or "Precios Salón/Repo"  # antes "Precios Equipo Mitre" (Edu, 26/12/2026)


# Sin el marco de streamlit.app (/~/+/): ahí el navegador deja poner el cursor solo en la caja de escanear.
BASE = "https://trazabilidad-mitre.streamlit.app/~/+/"
LINK_CLIENTES = BASE + "?consulta-clientes"
LINK_PRECIOS = BASE + "?consulta-precios"
LINK_PLANILLA = BASE + "?planilla-trazabilidad"
LINK_MOSTRADOR = BASE + "?mostrador"
LINK_MOSTRADOR_WEB = BASE + "?mostrador-web"
LINK_CAJA = BASE + "?caja"
LINK_ESCANER_PRECIOS = BASE + "?consulta-precios"
# Atajos a la app principal (Edu, 18/12/2026). Si ya se inició sesión en ese navegador, la app recuerda el perfil
# (ficha de 12 horas) y entra sin volver a pedir la contraseña.
LINK_APP = BASE
LINK_FARMACOMPARADOR = "https://farmacomparador.vercel.app"  # otra app de Edu (31/12/2026): botón en el ☰, no va en Clientes
LINK_TI = "https://area-t-i-tickets.vercel.app/"  # Equipo TI: reportar una incidencia
LINK_GESTION_PRECIOS = BASE + "?seccion=precios"
LINK_REPORTES_GERMAN = BASE + "?seccion=reportes"


def activo(nombres: tuple[str, ...]) -> bool:
    """True si el link abierto usa cualquiera de los nombres (nuevo o viejo)."""
    return any(n in st.query_params for n in nombres)


def planilla_activa() -> bool:
    """La planilla de trazabilidad: ?planilla-trazabilidad (farmacéuticas) o ?mostrador (Silvia y Yessi), mismo formato,
    sin contraseña (Edu, 19/12/2026)."""
    return activo(PLANILLA) or activo(MOSTRADOR)


def sacar(nombres: tuple[str, ...]) -> None:
    for n in nombres:
        st.query_params.pop(n, None)


# Fondo y letra propios de cada link para distinguirlos de un vistazo (Edu, 18/12/2026, opción A).
TEMAS = {
    "clientes": ("#E8F5E9", "#1B5E20", "Georgia, 'Times New Roman', serif"),
    "precios": ("#E3F2FD", "#0D47A1", "Arial, Helvetica, sans-serif"),
    "planilla": ("#FFF3E0", "#BF360C", "'Courier New', Courier, monospace"),
}


def estilo(tema: str) -> str:
    fondo, color, letra = TEMAS[tema]
    return (f"<style>[data-testid='stApp'], [data-testid='stAppViewContainer'], [data-testid='stHeader'] "
            f"{{ background-color: {fondo} !important; }}"
            f"[data-testid='stMain'] h1, [data-testid='stMain'] h2, [data-testid='stMain'] h3 "
            f"{{ color: {color} !important; font-family: {letra} !important; }}"
            f"[data-testid='stMain'] p, [data-testid='stMain'] label "
            f"{{ font-family: {letra}; }}</style>")


def aplicar(tema: str) -> None:
    st.markdown(estilo(tema), unsafe_allow_html=True)


# Rótulo "☰ Menú" junto a la flechita de arriba a la izquierda (igual que en el perfil Omar), Edu, 18/12/2026.
ESTILO_ROTULO_MENU = ("<style>[data-testid='stExpandSidebarButton'] { position: fixed !important; top: .6rem; left: .6rem;"
                      " z-index: 999990; display: inline-flex; align-items: center; gap: .3rem; background: #fff !important;"
                      " border: 2px solid #8B5A9E; border-radius: 1rem; padding: .15rem .8rem .15rem .3rem; width: auto !important;"
                      " box-shadow: 0 2px 6px #0003; }"
                      "[data-testid='stExpandSidebarButton']::after { content: '☰ Menú'; font-weight: 800; font-size: 1.05rem;"
                      " color: #5d3a6b; }"
                      # Con el menú abierto, el mismo rótulo queda a la vista y al tocarlo se cierra.
                      "[data-testid='stSidebarCollapseButton'] button { width: auto !important; gap: .3rem; background: #fff !important;"
                      " border: 2px solid #8B5A9E; border-radius: 1rem; padding: .15rem .8rem .15rem .3rem; }"
                      "[data-testid='stSidebarCollapseButton'] button::after { content: 'Cerrar'; font-weight: 800; font-size: 1.15rem;"
                      " color: #5d3a6b; }"
                      "[data-testid='stSidebarCollapseButton'] button { min-height: 2.8rem; padding: .3rem 1rem .3rem .6rem; }</style>")


_CERRAR_MENU = """<script>
const doc = window.parent.document;
let n = 0;
const t = setInterval(() => {
  const b = doc.querySelector("[data-testid='stSidebarCollapseButton'] button");
  if (b) { b.click(); clearInterval(t); }   // el menú arranca cerrado: solo se ve el rótulo "☰ Menú"
  if (++n > 20) clearInterval(t);
}, 150);
</script>"""


def rotulo_menu() -> None:
    """Rótulo "☰ Menú" y menú cerrado al abrir la página (Streamlit recuerda si se había dejado abierto)."""
    import streamlit.components.v1 as components

    st.markdown(ESTILO_ROTULO_MENU, unsafe_allow_html=True)
    if not st.session_state.get("_menu_cerrado_al_abrir"):
        st.session_state["_menu_cerrado_al_abrir"] = True
        components.html(_CERRAR_MENU, height=0)

OPINION = ("opinion",)  # QR del salón: encuesta de estrellas en el celular del cliente (Edu, 24/12/2026)
LINK_OPINION = BASE + "?opinion"


# Ícono de la pestaña de cada link (Edu, 26/12/2026): un color por link (herramientas/armar_iconos_links.py).
# El orden importa: ?mostrador-web también cuenta como Precios, así que va primero.
def icono_pestana() -> str | None:
    from pathlib import Path
    pares = ((WEB, "mostrador_web"), (CAJA, "caja"), (MOSTRADOR, "mostrador"), (PLANILLA, "planilla_trazabilidad"),
             (CLIENTES, "consulta_clientes"), (PRECIOS, "precios_equipo_mitre"))
    for nombres, archivo in pares:
        if activo(nombres):
            ruta = Path(__file__).parent / "imagenes" / "iconos_links" / f"{archivo}.png"
            return str(ruta) if ruta.exists() else None
    return None


# Acceso directo del celular (Edu, 27/12/2026): cada link se deja en la pantalla de inicio con su nombre y su ícono de color.
# clave de ícono -> (nombre en el celular, query del link, nombres del link en la URL)
CELULAR = {
    "principal": ("App La Esquina", "", ()),
    "mostrador": ("Mostrador", "?mostrador", MOSTRADOR),
    "mostrador_web": ("Mostrador Web", "?mostrador-web", WEB),
    "caja": ("Caja", "?caja", CAJA),
    "planilla_trazabilidad": ("Trazabilidad", "?planilla-trazabilidad", PLANILLA),
    "precios_equipo_mitre": ("Precios Salón/Repo", "?consulta-precios", PRECIOS),
    "consulta_clientes": ("Consulta Clientes", "?consulta-clientes", CLIENTES),
}


def datos_celular() -> dict:
    """Nombre, ícono (static/cel_<clave>_192|512.png) y dirección de inicio del link abierto, para el manifest del celular.
    Sin ninguno de los links propios es la app principal. Mostrador Web y Caja van antes que Precios (comparten su formato)."""
    for clave in ("mostrador_web", "caja", "mostrador", "planilla_trazabilidad", "consulta_clientes", "precios_equipo_mitre"):
        nombre, query, nombres = CELULAR[clave]
        if activo(nombres):
            return {"clave": clave, "nombre": nombre, "query": query}
    return {"clave": "principal", "nombre": CELULAR["principal"][0], "query": ""}


# Color de cada link (el mismo del ícono, herramientas/armar_iconos_links.py) y estilo de la bienvenida: letra de la web de
# Farmacia La Esquina (parecida a Plus Jakarta Sans, a ojo; licencia libre OFL) en el color del link y con borde negro fino.
COLORES = {"mostrador_web": "#1E8C50", "caja": "#F07D1E", "mostrador": "#9ACD32", "planilla_trazabilidad": "#42A5F5",
           "consulta_clientes": "#F5BE14", "precios_equipo_mitre": "#E9548C"}


def color_del_link() -> str:
    pares = ((WEB, "mostrador_web"), (CAJA, "caja"), (MOSTRADOR, "mostrador"), (PLANILLA, "planilla_trazabilidad"),
             (CLIENTES, "consulta_clientes"), (PRECIOS, "precios_equipo_mitre"))
    for nombres, clave in pares:
        if activo(nombres):
            return COLORES[clave]
    return COLORES["precios_equipo_mitre"]


def estilo_bienvenida() -> str:
    import base64
    from pathlib import Path
    fuente = Path(__file__).parent / "imagenes" / "fuentes" / "plus-jakarta-sans-800.woff2"
    face = ""
    if fuente.exists():
        face = ("@font-face { font-family: 'LaEsquinaTitulos'; font-weight: 800; src: url(data:font/woff2;base64,"
                + base64.b64encode(fuente.read_bytes()).decode() + ") format('woff2'); }")
    return ("<style>" + face + ".bienvenida { text-align: center; font-family: 'LaEsquinaTitulos', 'Plus Jakarta Sans', Arial, sans-serif;"
            f" font-weight: 800; font-size: 1.7rem; letter-spacing: -.02em; color: {color_del_link()}; margin: .2rem 0 .4rem;"
            " -webkit-text-stroke: 1.4px #000; paint-order: stroke fill; text-shadow: 0 1px 0 #000a; }"
            " .bienvenida b { font-style: normal; } </style>")


# Menú "Otros links" (Edu, 26/12/2026): en el ☰ de todos los links, menos Consulta Clientes, un desplegable con los íconos de
# colores para ir a los demás. La Planilla (trazabilidad) solo la ve quien ya puede (farmacéuticas, Omar): ver menu_otros_links.
def clave_del_link() -> str | None:
    pares = ((WEB, "mostrador_web"), (CAJA, "caja"), (MOSTRADOR, "mostrador"), (PLANILLA, "planilla_trazabilidad"),
             (CLIENTES, "consulta_clientes"), (PRECIOS, "precios_equipo_mitre"))
    return next((clave for nombres, clave in pares if activo(nombres)), None)


def links_del_menu(actual: str | None, con_planilla: bool = False) -> list[tuple[str, str, str]]:
    """[(clave, nombre, dirección)] de los otros links, sin el actual y sin la Planilla salvo que corresponda."""
    todos = [("mostrador", "Mostrador", LINK_MOSTRADOR), ("mostrador_web", "Mostrador Web", LINK_MOSTRADOR_WEB),
             ("caja", "Caja", LINK_CAJA), ("precios_equipo_mitre", "Precios Salón/Repo", LINK_PRECIOS),
             ("planilla_trazabilidad", "Farmacéuticas", LINK_PLANILLA),
             ("consulta_clientes", "Consulta Clientes", LINK_CLIENTES)]
    return [t for t in todos if t[0] != actual and (con_planilla or t[0] != "planilla_trazabilidad")]
