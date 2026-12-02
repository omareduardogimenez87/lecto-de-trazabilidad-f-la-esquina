"""Botones "¿Quién sos?" con el dibujo de cada uno, agrupados por sector (pedido de Edu, 30/11/2026).

Se usan en dos lugares:
- Control de trazabilidad: solo los 6 de siempre (farmacéuticas y ventas).
- Gestión de Precios: todo el personal (los que tienen "solo_precios": true en usuarios.json van solo acá).

Los dibujos están en imagenes/avatares (se rehacen con imagenes/avatares/generar.py) y se ponen con CSS
delante del nombre; si el dibujo no está, queda el emoji.
"""

from __future__ import annotations

import base64
import json
from pathlib import Path

import streamlit as st

CARPETA = Path(__file__).parent
IMAGENES = CARPETA / "imagenes"
ICONOS_SECTOR = {"Farmacéuticas": "⚕️", "Ventas": "🛍️", "Caja": "💵", "Perfumería": "🌸",
                 "Repo/Carga": "📦", "Mantenimiento": "🧹", "Farmacéuticas y ROC": "⚕️"}


def cargar_usuarios() -> dict[str, dict]:
    datos = json.loads((CARPETA / "usuarios.json").read_text(encoding="utf-8"))
    return {u["nombre"]: u for u in datos["usuarios"]}


def de_trazabilidad(usuarios: dict[str, dict]) -> dict[str, dict]:
    """Los que aparecen en Control de trazabilidad (sin los que son solo de Gestión de Precios)."""
    return {n: u for n, u in usuarios.items() if not u.get("solo_precios")}


# Gestión de Precios (pedido de Edu, 2/12/2026): primero perfumería, después caja, después mostrador y al final
# Germán ROC junto a Claudia y Fernanda. Gastón y Analía no van.
ORDEN_PRECIOS = [("Perfumería", ["Johana", "Flor", "Daiana", "Sol"]), ("Caja", ["Blanca", "Sabri", "Majo"]),
                 ("Ventas", ["Silvia", "Yessi", "Maxi", "Omar"]), ("Farmacéuticas y ROC", ["Germán", "Claudia", "Fernanda"])]


def de_precios(usuarios: dict[str, dict]) -> dict[str, dict]:
    """Los de Gestión de Precios, en el orden de Edu. Germán aparece como "Germán ROC"."""
    salida = {}
    for sector, nombres in ORDEN_PRECIOS:
        for n in nombres:
            if n in usuarios:
                salida[n] = {**usuarios[n], "sector": sector}
    if "Germán" in salida:
        salida["Germán"]["boton"] = "Germán ROC"
    return salida


def sin_german(usuarios: dict[str, dict]) -> dict[str, dict]:
    """Reportes a Germán: él no se elige, es quien los recibe (pedido de Edu, 2/12/2026)."""
    return {n: u for n, u in usuarios.items() if n != "Germán"}


def _dibujos(usuarios: dict[str, dict]) -> dict[str, str]:
    dibujos = {}
    for n, u in usuarios.items():
        ruta = IMAGENES / u["dibujo"] if u.get("dibujo") else None
        if ruta and ruta.is_file():
            dibujos[n] = base64.b64encode(ruta.read_bytes()).decode()
    return dibujos


def botones(usuarios: dict[str, dict], prefijo: str = "usuario", al_elegir=None,
            titulo: str = "¿Quién sos? Tocá tu nombre") -> str | None:
    """Dibuja los botones y devuelve el nombre elegido (queda en st.session_state[prefijo]).
    Cada sector es un grupo con su clave (f"{prefijo}_{i}"); se elige uno solo entre todos."""
    dibujos = _dibujos(usuarios)
    sectores: dict[str, list[str]] = {}
    for n, u in usuarios.items():
        sectores.setdefault(u.get("sector") or u.get("rol", ""), []).append(n)

    reglas = f".st-key-quien_{prefijo} [data-testid='stWidgetLabel'] p {{ font-size: .8rem; color: #8B5A9E; font-weight: 600; }}"
    # Que el nombre no se corte en el celular ("Germán ROC", "Maximiliano F."): si no entra, baja a dos líneas.
    reglas += (f".st-key-quien_{prefijo} button {{ padding-left: .6rem !important; padding-right: .6rem !important; }}"
               f".st-key-quien_{prefijo} button p, .st-key-quien_{prefijo} button div {{ white-space: nowrap !important;"
               f" overflow: visible !important; text-overflow: clip !important; }}"
               f".st-key-quien_{prefijo} button p {{ font-size: .93em; letter-spacing: -.01em; }}")
    for i, nombres in enumerate(sectores.values()):
        for j, n in enumerate(nombres):
            boton = f".st-key-{prefijo}_{i} button:nth-of-type({j + 1})"
            if n in dibujos:
                reglas += (f'{boton} p::before {{ content: ""; display: inline-block; width: 2em; height: 2em; '
                           f'margin-right: .35em; vertical-align: middle; '
                           f'background: url("data:image/svg+xml;base64,{dibujos[n]}") center / contain no-repeat; }}')
            else:  # con emoji (Silvia, Omar): del mismo tamaño que los dibujos
                reglas += f'{boton} [data-testid="stIconEmoji"] {{ font-size: 1.5em; line-height: 1; margin-right: .3em; }}'
    st.markdown(f"<style>{reglas}</style>", unsafe_allow_html=True)

    def elegir(i: int) -> None:
        st.session_state[prefijo] = st.session_state.get(f"{prefijo}_{i}")
        for k in range(len(sectores)):
            if k != i:
                st.session_state[f"{prefijo}_{k}"] = None
        if al_elegir:
            al_elegir(st.session_state[prefijo])

    def en_el_boton(n: str) -> str:
        """Nombre e inicial del apellido ("Omar G."). En los registros se guarda el nombre corto ("Omar")."""
        texto = usuarios[n].get("boton") or n
        return texto if n in dibujos else f"{usuarios[n].get('avatar', '')} {texto}".strip()

    with st.container(key=f"quien_{prefijo}"):
        if titulo:
            st.markdown(f"**{titulo}**")
        for i, (sector, nombres) in enumerate(sectores.items()):
            if st.session_state.get(prefijo) in nombres:
                st.session_state.setdefault(f"{prefijo}_{i}", st.session_state[prefijo])
            st.pills(f"{ICONOS_SECTOR.get(sector, '')} {sector}".strip(), nombres, selection_mode="single",
                     key=f"{prefijo}_{i}", on_change=elegir, args=(i,), format_func=en_el_boton)
    return st.session_state.get(prefijo)


def _formulario_clave(nombre: str, correcta: str, marca: str, clave: str, al_entrar=None) -> None:
    import hmac

    with st.form(f"form_{clave}", border=False):
        escrita = st.text_input("Clave", type="password", key=clave)
        if st.form_submit_button("Entrar", type="primary", use_container_width=True):
            if hmac.compare_digest(escrita.strip().encode(), correcta.encode()):
                st.session_state[marca] = True
                if al_entrar:
                    al_entrar()
                st.rerun()
            st.error("Clave incorrecta.")


@st.dialog("🔒 Ingresá tu clave")
def dialogo_clave(nombre: str, correcta: str, marca: str, al_entrar=None) -> None:
    """Apenas tocan su dibujo (Claudia, Fernanda, Germán) se abre esta ventanita con la clave (pedido de Edu,
    2/12/2026). Al acertar queda st.session_state[marca] = True por toda la sesión."""
    st.markdown(f"**{nombre}**, poné tu clave para entrar.")
    _formulario_clave(nombre, correcta, marca, f"clave_dialogo_{marca}", al_entrar)


def _persona_exacta(texto: str, lista: list[dict]) -> dict | None:
    """Solo coincidencias seguras: nombre completo, sobrenombre, o nombre/sobrenombre + el mismo apellido
    ("Maxi Figueroa"). "Germán Ibarra" no es "Germán Francavilla"."""
    from lector.personal import _sin_tildes

    t = _sin_tildes(texto)
    for p in lista:
        nombres = [_sin_tildes(p["nombre"])] + [_sin_tildes(x) for x in p["sobrenombres"]]
        if t in nombres:
            return p
        partes, mias = t.split(), _sin_tildes(p["nombre"]).split()
        pila = {mias[0]} | {_sin_tildes(x) for x in p["sobrenombres"]}
        if len(partes) >= 2 and partes[0] in pila and partes[-1] == mias[-1]:
            return p
    return None


def usuario_de(nombre: str, usuarios: dict[str, dict]) -> str | None:
    """El usuario (clave de usuarios.json) de una persona escrita como venga: "Yessi", "Yessi Guzmán",
    "Majo (M. José Sardaña)", "Edu (Omar Giménez)". Si no es seguro, None."""
    import re

    from lector import personal

    texto = (nombre or "").strip()
    if texto in usuarios:
        return texto
    candidatos = [texto, *re.findall(r"\(([^)]*)\)", texto), re.sub(r"\s*\(.*?\)", "", texto)]
    lista = personal.cargar()
    for c in candidatos:
        p = _persona_exacta(c, lista)
        if p:
            for n in usuarios:
                if personal.buscar(n, [p]):
                    return n
    return None


def dibujo_en_linea(nombre: str, usuarios: dict[str, dict] | None = None) -> str:
    """<img> chiquito con el dibujo de la persona (o su emoji), para ponerlo al lado del nombre en una lista."""
    usuarios = usuarios or cargar_usuarios()
    n = usuario_de(nombre, usuarios)
    if not n:
        return ""
    dibujo = _dibujos({n: usuarios[n]}).get(n)
    if dibujo:
        return (f'<img src="data:image/svg+xml;base64,{dibujo}" alt="" '
                f'style="height:1.5em; width:1.5em; vertical-align:middle; margin-right:.25em">')
    return usuarios[n].get("avatar", "")
