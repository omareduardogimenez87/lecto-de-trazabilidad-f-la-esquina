"""Botones "¿Quién sos?" con el dibujo de cada uno, agrupados por sector (pedido de Edu, 30/11/2026).

Se usan en dos lugares:
- Control de trazabilidad: solo los 6 de siempre (farmacéuticas y ventas).
- Gestión de Precios: todo el personal (los que tienen "solo_precios": true en usuarios.json van solo acá).

Los dibujos están en imagenes/avatares (se rehacen con imagenes/avatares/generar.py) y se ponen con CSS
delante del nombre; si el dibujo no está, queda el emoji.
"""

from __future__ import annotations

import base64
import re
import json
from pathlib import Path

import streamlit as st

CARPETA = Path(__file__).parent
IMAGENES = CARPETA / "imagenes"
ICONOS_SECTOR = {"Farmacéuticas": "⚕️", "Ventas": "💊", "Caja": "💵", "Perfumería": "🌸",
                 "Repo/Carga": "📦", "Mantenimiento": "🧹", "Farmacéuticas y ROC": "⚕️"}


def cargar_usuarios() -> dict[str, dict]:
    datos = json.loads((CARPETA / "usuarios.json").read_text(encoding="utf-8"))
    return {u["nombre"]: u for u in datos["usuarios"]}


def del_perfil(usuarios: dict[str, dict], seccion: str) -> dict[str, dict]:
    """Solo los dibujos del perfil con que se entró (pedido de Edu, 4/12/2026: perfiles.py, "personas")."""
    import perfiles

    nombres = perfiles.personas(st.session_state.get("perfil"), seccion)
    return usuarios if not nombres else {n: u for n, u in usuarios.items() if n in nombres}


def de_trazabilidad(usuarios: dict[str, dict]) -> dict[str, dict]:
    """Los que aparecen en Control de trazabilidad (sin los que son solo de Gestión de Precios)."""
    return del_perfil({n: u for n, u in usuarios.items() if not u.get("solo_precios")}, "trazabilidad")


# Gestión de Precios (pedido de Edu, 2/12/2026): primero perfumería, después caja, después mostrador y al final
# Germán ROC junto a Claudia y Fernanda. Gastón y Analía no van.
ORDEN_PRECIOS = [("Perfumería", ["Johana", "Flor", "Daiana", "Sol"]), ("Caja", ["Blanca", "Sabri", "Majo"]),
                 ("Ventas", ["Silvia", "Yessi", "Heber", "Omar"]), ("Farmacéuticas y ROC", ["Germán", "Claudia", "Fernanda"])]


def de_precios(usuarios: dict[str, dict]) -> dict[str, dict]:
    """Los de Gestión de Precios, en el orden de Edu. Germán aparece como "Germán ROC"."""
    salida = {}
    for sector, nombres in ORDEN_PRECIOS:
        for n in nombres:
            if n in usuarios:
                salida[n] = {**usuarios[n], "sector": sector}
    if "Germán" in salida:
        salida["Germán"]["boton"] = "Germán ROC"
    return del_perfil(salida, "precios")


def sin_german(usuarios: dict[str, dict]) -> dict[str, dict]:
    """Reportes a Germán: él no se elige, es quien los recibe (pedido de Edu, 2/12/2026)."""
    return del_perfil({n: u for n, u in usuarios.items() if n != "Germán"}, "reportes")


def _dibujos(usuarios: dict[str, dict]) -> dict[str, str]:
    dibujos = {}
    for n, u in usuarios.items():
        if u.get("svg_propio"):  # el que eligió la persona (✏️ Mi dibujo y apodo)
            dibujos[n] = u["svg_propio"]
            continue
        ruta = IMAGENES / u["dibujo"] if u.get("dibujo") else None
        if ruta and ruta.is_file():
            dibujos[n] = base64.b64encode(ruta.read_bytes()).decode()
    return dibujos


def botones(usuarios: dict[str, dict], prefijo: str = "usuario", al_elegir=None,
            titulo: str = "¿Quién sos? Tocá tu nombre") -> str | None:
    """Dibuja los botones y devuelve el nombre elegido (queda en st.session_state[prefijo]).
    Cada sector es un grupo con su clave (f"{prefijo}_{i}"); se elige uno solo entre todos."""
    import avatar_propio

    usuarios = avatar_propio.con_propios(usuarios)
    dibujos = _dibujos(usuarios)
    sectores: dict[str, list[str]] = {}
    for n, u in usuarios.items():
        sectores.setdefault(u.get("sector") or u.get("rol", ""), []).append(n)

    reglas = f".st-key-quien_{prefijo} [data-testid='stWidgetLabel'] p {{ font-size:1rem; color: #8B5A9E; font-weight: 600; }}"
    # Que el nombre no se corte en el celular ("Germán ROC", "Claudia S."): si no entra, baja a dos líneas.
    # Separados, uno en cada punta con espacio en el medio (pedido de Edu, 4/12/2026).
    reglas += (f".st-key-quien_{prefijo} [data-testid='stElementContainer']:has([data-testid='stButtonGroup']),"
               f".st-key-quien_{prefijo} [data-testid='stButtonGroup'] {{ width: 100% !important; }}"
               f".st-key-quien_{prefijo} [data-testid='stButtonGroup'] > div:last-child {{ display: flex !important;"
               f" flex-wrap: wrap; width: 100% !important; max-width: none !important; justify-content: space-between; }}"
               f".st-key-quien_{prefijo} [data-testid='stButtonGroup'] > div:last-child > button {{ width: auto !important;"
               f" flex: 0 0 auto !important; }}")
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
        if st.session_state[prefijo]:  # queda activo en toda la app (Edu, 4/12/2026)
            st.session_state[ACTIVA] = st.session_state[prefijo]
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


# Todas las claves entran solas (pedido de Edu, 2/12/2026): apenas se ve la caja, el cursor ya está ahí; y al
# dejar de escribir un instante, la página manda un Enter "de mentira" que solo prueba la clave. Si está bien,
# entra; si no, no muestra nada (sigue escribiendo). El aviso "incorrecta" sale solo al tocar Entrar.
# Sirve también para la caja que está en una pestaña: se pone el cursor cuando la pestaña se abre.
SCRIPT_CLAVE_SOLA = """
<script>
const doc = window.parent.document;
if (!doc.getElementById('script-clave-sola-v1')) {
  const s = doc.createElement('script');
  s.id = 'script-clave-sola-v1';
  s.textContent = `(() => {
    let pendiente = false;
    const preparar = () => {
      pendiente = false;
      document.querySelectorAll('[class*="st-key-clave_sola_"] input').forEach(caja => {
        if (!caja.dataset.sola) {
          caja.dataset.sola = '1';
          caja.setAttribute('autocomplete', 'current-password');
          let reloj = null;
          caja.addEventListener('input', () => {
            clearTimeout(reloj);
            if (!caja.value.trim()) return;
            reloj = setTimeout(() => caja.dispatchEvent(new KeyboardEvent('keydown',
              {key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true})), 500);
          });
        }
        const visible = caja.offsetParent !== null;
        if (!visible) { delete caja.dataset.foco; return; }
        if (!caja.dataset.foco) { caja.dataset.foco = '1'; if (!caja.value) caja.focus({preventScroll: true}); }
      });
    };
    const pronto = () => { if (!pendiente) { pendiente = true; requestAnimationFrame(preparar); } };
    new MutationObserver(pronto).observe(document.body, {childList: true, subtree: true, attributes: true,
      attributeFilter: ['hidden', 'style', 'class', 'aria-hidden', 'aria-selected']});
    document.addEventListener('click', () => setTimeout(preparar, 120), true);
    preparar();
  })();`;
  doc.head.appendChild(s);
}
</script>
"""


def caja_clave(correcta: str, marca: str, clave: str, al_entrar=None, etiqueta: str = "Clave",
               sin_mayusculas: bool = False) -> None:
    """La caja de una clave que entra sola. Al acertar queda st.session_state[marca] = True."""
    import hmac

    import streamlit.components.v1 as components

    def probar(con_aviso: bool) -> None:
        escrita = (st.session_state.get(clave) or "").strip()
        a, b = escrita, correcta.strip()
        if sin_mayusculas:  # el celular a veces pone la primera letra en mayúscula
            a, b = a.lower(), b.lower()
        if escrita and hmac.compare_digest(a.encode(), b.encode()):
            st.session_state[marca] = True
            st.session_state[f"_{clave}_entro"] = True
        else:
            st.session_state[f"_{clave}_mal"] = con_aviso

    with st.container(key=f"clave_sola_{clave}"):
        st.text_input(etiqueta, type="password", key=clave, on_change=probar, args=(False,),
                      placeholder="Escribila: entra sola cuando esté bien")
    st.button("Entrar", type="primary", use_container_width=True, key=f"entrar_{clave}", on_click=probar,
              args=(True,))
    if st.session_state.pop(f"_{clave}_mal", False):
        st.error("Clave incorrecta.")
    components.html(SCRIPT_CLAVE_SOLA, height=0)
    if st.session_state.pop(f"_{clave}_entro", False):
        if al_entrar:
            al_entrar()
        st.rerun()  # en la ventanita, también la cierra


def _formulario_clave(nombre: str, correcta: str, marca: str, clave: str, al_entrar=None) -> None:
    caja_clave(correcta, marca, clave, al_entrar)


@st.dialog("🔒 Ingresá tu clave")
def dialogo_clave(nombre: str, correcta: str, marca: str, al_entrar=None) -> None:
    """Apenas tocan su dibujo (Claudia, Fernanda, Germán) se abre esta ventanita con la clave (pedido de Edu,
    2/12/2026). Al acertar queda st.session_state[marca] = True por toda la sesión."""
    st.markdown(f"**{nombre}**, poné tu clave para entrar.")
    _formulario_clave(nombre, correcta, marca, f"clave_dialogo_{marca}", al_entrar)


def _persona_exacta(texto: str, lista: list[dict]) -> dict | None:
    """Solo coincidencias seguras: nombre completo, sobrenombre, o nombre/sobrenombre + el mismo apellido
    ("Yesi Guzmán"). "Germán Ibarra" no es "Germán Francavilla"."""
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
    import avatar_propio

    usuarios = avatar_propio.con_propios(usuarios or cargar_usuarios())
    n = usuario_de(nombre, usuarios)
    if not n:
        return ""
    dibujo = _dibujos({n: usuarios[n]}).get(n)
    if dibujo:
        return (f'<img src="data:image/svg+xml;base64,{dibujo}" alt="" '
                f'style="height:1.5em; width:1.5em; vertical-align:middle; margin-right:.25em">')
    return usuarios[n].get("avatar", "")


def sos(nombre: str, usuarios: dict[str, dict]) -> str:
    """'Claudia S. (Clau)': el nombre del botón, y el apodo si eligió uno (pedido de Edu, 2/12/2026)."""
    import avatar_propio

    # Edu, 20/12/2026: los nombres se ven completos con la inicial del apellido ("Yesica G."), sin diminutivos ni apodos.
    return usuarios.get(nombre, {}).get("boton", nombre)


# Bienvenida (Edu, 27/12/2026): una sola línea grande con el saludo según la hora de Argentina y el nombre, en rosa (mujeres) o azul
# (varones) según el dato "genero" de cada persona en usuarios.json (dato fijo: el dibujo se puede cambiar); sin dato: verde neutro.
FUENTES_BIENVENIDA = {"pacifico": ("Pacifico", "bienvenida-pacifico.woff2", "min(3.9vw, 1.2rem)")}  # letra elegida por Edu (27/12/2026)
FUENTE_BIENVENIDA = "pacifico"
COLORES_BIENVENIDA = {"f": ("#A3125A", "#FDE7F1", "#E91E8C"), "m": ("#0B4A9E", "#E4F0FF", "#1E6FD9"),
                      None: ("#1d6b48", "#F1F8E9", "#8BC34A")}  # (letra, fondo, borde)


def saludo_hora(hora: int) -> str:
    """"¡Buenos días" hasta las 12, "¡Buenas tardes" hasta las 20 y "¡Buenas noches" después."""
    return "¡Buenos días" if hora < 12 else "¡Buenas tardes" if hora < 20 else "¡Buenas noches"


def genero(nombre: str, usuarios: dict[str, dict]) -> str | None:
    g = usuarios.get(nombre, {}).get("genero")
    return g if g in ("f", "m") else None


def bienvenida(elegido: str, usuarios: dict[str, dict], prefijo: str, donde: str, clase: str) -> None:
    """Arriba de todo: "¡Buenas tardes, Silvia B.!" grande y de color; tocándolo se cambia de persona o de dibujo.
    `clase` = clave del contenedor que lo envuelve (para el estilo y para que el saludo se actualice solo al cambiar la hora)."""
    import base64
    from pathlib import Path

    from lector import registro

    familia, archivo, tam = FUENTES_BIENVENIDA[FUENTE_BIENVENIDA]
    letra, fondo, borde = COLORES_BIENVENIDA[genero(elegido, usuarios)]
    fuente = Path(__file__).parent / "imagenes" / "fuentes" / archivo
    face = (f"@font-face {{ font-family: 'Bienvenida'; src: url(data:font/woff2;base64,{base64.b64encode(fuente.read_bytes()).decode()})"
            " format('woff2'); font-display: swap; }") if fuente.exists() else ""
    sel = f".st-key-{clase} [class*='st-key-cambiar_{prefijo}{donde}']"
    st.markdown(f"<style>{face}{sel} details {{ background: {fondo} !important; border: 2px solid {borde} !important; }}"
                f"{sel} summary p {{ font-family: 'Bienvenida', {familia}, Georgia, serif !important; font-weight: 400 !important;"
                f" font-size: {tam} !important; color: {letra} !important; line-height: 1.25; }}"
                f"{sel} summary svg {{ color: {letra} !important; }}</style>", unsafe_allow_html=True)
    texto = f"{saludo_hora(registro.ahora().hour)}, {sos(elegido, usuarios)}!"
    fila_de_avatares(elegido, usuarios, prefijo, donde, en_secciones=False, compacta=True, etiqueta=texto)
    import streamlit.components.v1 as components

    components.html("""<script>
const doc = window.parent.document;
function hora() { return +new Date().toLocaleString('en-US', {timeZone: 'America/Argentina/Buenos_Aires', hour: 'numeric', hour12: false}) % 24; }
function poner() {
  const h = hora(), s = h < 12 ? '¡Buenos días' : h < 20 ? '¡Buenas tardes' : '¡Buenas noches';
  doc.querySelectorAll(".st-key-CLASE summary p").forEach(p => {
    const t = [...p.childNodes].find(n => n.nodeType === 3 && /^¡Buen/.test(n.textContent));
    if (t) t.textContent = t.textContent.replace(/^¡Buen(os días|as tardes|as noches)/, s);
  });
}
const w = window.parent;
if (!w.__saludoHora) { w.__saludoHora = true; setInterval(poner, 30000); }
</script>""".replace("CLASE", clase), height=0)


def saludo_simple(nombre: str, genero_: str | None, clase: str = "saludo_simple") -> None:
    """Un solo renglón, suave, sin tocar nada: "¡Buenas noches, Omar!" con la letra y el color de la bienvenida (Edu, 30/12/2026:
    Omar y Germán ROC no tenían saludo). Se actualiza solo al cambiar la hora; no suma espera ni lugar."""
    import base64
    from pathlib import Path

    import streamlit.components.v1 as components
    from lector import registro

    familia, archivo, _tam = FUENTES_BIENVENIDA[FUENTE_BIENVENIDA]
    letra, _fondo, _borde = COLORES_BIENVENIDA[genero_ if genero_ in ("f", "m") else None]
    fuente = Path(__file__).parent / "imagenes" / "fuentes" / archivo
    face = (f"@font-face {{ font-family: 'Bienvenida'; src: url(data:font/woff2;base64,{base64.b64encode(fuente.read_bytes()).decode()})"
            " format('woff2'); font-display: swap; }") if fuente.exists() else ""
    st.markdown(f"<style>{face}:has(> .st-key-{clase}) {{ order: -50; }} .st-key-{clase} {{ margin: .9rem 0 .25rem; padding-bottom: .9rem; }}"
                f" .st-key-{clase} p {{ font-family: 'Bienvenida', {familia}, Georgia, serif; font-size: clamp(1.3rem, 5vw, 1.8rem);"
                f" color: {letra}; line-height: 1.25; margin: 0; white-space: nowrap; }}</style>", unsafe_allow_html=True)
    with st.container(key=clase):
        st.markdown(f"{saludo_hora(registro.ahora().hour)}, {nombre}!")
    components.html("""<script>
const doc = window.parent.document;
function hora() { return +new Date().toLocaleString('en-US', {timeZone: 'America/Argentina/Buenos_Aires', hour: 'numeric', hour12: false}) % 24; }
function poner() {
  const h = hora(), s = h < 12 ? '¡Buenos días' : h < 20 ? '¡Buenas tardes' : '¡Buenas noches';
  doc.querySelectorAll(".st-key-CLASE p").forEach(p => { p.textContent = p.textContent.replace(/^¡Buen(os días|as tardes|as noches)/, s); });
}
const w = window.parent;
if (!w.__saludoSimpleHora) { w.__saludoSimpleHora = true; setInterval(poner, 30000); }
</script>""".replace("CLASE", clase), height=0)


def lapiz(nombre: str, usuarios: dict[str, dict], donde: str = "", etiqueta: str = "✏️") -> None:
    """✏️ Mi dibujo y apodo, para quien ya se eligió."""
    import avatar_propio

    if nombre in usuarios:
        avatar_propio.editor(nombre, usuarios[nombre], donde, etiqueta)


def fila(donde: str = ""):
    """La línea "Sos …" con el lapicito a la derecha, en la misma fila (pedido de Edu, 2/12/2026)."""
    return st.container(horizontal=True, wrap=False, vertical_alignment="top", gap="small", key=f"fila_sos{donde}")


# Quien se elige en una sección queda elegido en todas, hasta Salir o Cambiar de usuario (pedido de Edu, 4/12/2026).
ACTIVA = "persona_activa"


def sincronizar(usuarios: dict[str, dict], prefijo: str) -> None:
    """Si alguien ya se eligió en otra sección y también está en esta, queda elegido acá."""
    activa = st.session_state.get(ACTIVA)
    if activa in usuarios and st.session_state.get(prefijo) != activa:
        _poner(usuarios, prefijo, activa)


def _poner(usuarios: dict[str, dict], prefijo: str, nombre: str) -> None:
    """Elige a `nombre` (como si lo hubiera tocado en los botones de ¿Quién sos?)."""
    sectores: list[str] = []
    for u in usuarios.values():
        s = u.get("sector") or u.get("rol", "")
        if s not in sectores:
            sectores.append(s)
    mio = usuarios[nombre].get("sector") or usuarios[nombre].get("rol", "")
    for i, s in enumerate(sectores):
        st.session_state[f"{prefijo}_{i}"] = nombre if s == mio else None
    st.session_state[prefijo] = nombre
    st.session_state[ACTIVA] = nombre


_SVG_CAMBIO = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48">'
    '<circle cx="24" cy="24" r="23" fill="#E6F6EE" stroke="#2E9E6B" stroke-width="2"/>'
    '<circle cx="16" cy="19" r="5" fill="#F4C7A1"/><path d="M8 33c0-5 4-8 8-8s8 3 8 8z" fill="#7A5AC8"/>'
    '<circle cx="32" cy="19" r="5" fill="#E9B48A"/><path d="M24 33c0-5 4-8 8-8s8 3 8 8z" fill="#1E9AA8"/>'
    '<path d="M15 11a11 11 0 0 1 18 0" fill="none" stroke="#2E9E6B" stroke-width="2.6" stroke-linecap="round"/>'
    '<path d="M33 11l-4.5-1M33 11l.6-4.5" stroke="#2E9E6B" stroke-width="2.6" stroke-linecap="round"/>'
    '<path d="M33 38a11 11 0 0 1-18 0" fill="none" stroke="#2E9E6B" stroke-width="2.6" stroke-linecap="round"/>'
    '<path d="M15 38l4.5 1M15 38l-.6 4.5" stroke="#2E9E6B" stroke-width="2.6" stroke-linecap="round"/></svg>')
ICONO_CAMBIO = __import__("base64").b64encode(_SVG_CAMBIO.encode()).decode()


def fila_de_avatares(elegido: str, usuarios: dict[str, dict], prefijo: str = "usuario", donde: str = "",
                     al_elegir=None, en_secciones: bool = True, compacta: bool = False, etiqueta: str | None = None) -> None:
    """Quién está activo y cómo cambiar (pedido de Edu, 4/12/2026, igual en todas las secciones): arriba su dibujo y
    su nombre con el ✏️; debajo el desplegable "🔄 Cambiar de usuario" con los dibujos de todos, el activo en color
    y los otros en blanco y negro. Al tocar otro, queda elegido y el desplegable se cierra."""
    import avatar_propio

    # Con contraseña de perfil, la persona se elige al entrar y se cambia solo arriba (pedido de Edu, 7/12/2026):
    # en las secciones ya no se vuelven a ver los dibujos.
    if en_secciones and st.session_state.get("perfil") and st.session_state.get(ACTIVA) == elegido:
        return
    propios = avatar_propio.con_propios(usuarios)
    dibujos = _dibujos(propios)
    sectores: dict[str, list[str]] = {}
    for n, u in usuarios.items():
        sectores.setdefault(u.get("sector") or u.get("rol", ""), []).append(n)
    activo = f".st-key-av_{prefijo}{donde}_{re.sub(r'[^a-zA-Z0-9_-]', '-', str(elegido))} button"
    reglas = (f".st-key-fila_av{donde} {{ align-items: center; }}"
              f"{activo} {{ border-radius: 2rem; padding: .25rem .9rem .25rem .3rem; min-height: 3rem;"
              f" border: 2px solid #2E9E6B !important; background: #E6F6EE !important; cursor: default; }}"
              f"{activo} p {{ font-weight: 800; font-size: 1.05rem; white-space: nowrap; }}"
              f"[class*='st-key-cambio_{prefijo}{donde}_'] button {{ border-radius: 2rem; padding: .2rem .7rem .2rem .25rem;"
              f" min-height: 2.8rem; }}"
              f"[class*='st-key-cambio_{prefijo}{donde}_'] button p {{ font-weight: 700; white-space: nowrap; }}"
              f"[class*='st-key-cambiar_{prefijo}{donde}'] summary p {{ font-weight: 700; }}"
              # Ícono propio (Omar, 5/12/2026): dos personas con las flechas de cambio.
              f"[class*='st-key-cambiar_{prefijo}{donde}'] summary p::before {{ content: ''; display: inline-block;"
              f" width: 1.9em; height: 1.9em; margin-right: .45em; vertical-align: -.55em;"
              f" background: url(\"data:image/svg+xml;base64,{ICONO_CAMBIO}\") center / contain no-repeat; }}"
              f"[class*='st-key-cambiar_{prefijo}{donde}'] details {{ border: 2px solid #2E9E6B !important;"
              f" border-radius: 14px !important; background: linear-gradient(90deg, #E6F6EE, #ffffff) !important; }}"
              f"[class*='st-key-cambiar_{prefijo}{donde}'] summary p {{ color: #1d6b48; font-size: 1.05rem !important; }}")
    for n in usuarios:
        for k in (activo if n == elegido else None, f".st-key-cambio_{prefijo}{donde}_{n} button"):
            if k and n in dibujos:
                reglas += (f'{k} p::before {{ content: ""; display: inline-block; width: 2.2em; height: 2.2em;'
                           f' margin-right: .35em; vertical-align: middle; border-radius: 50%;'
                           f' background: url("data:image/svg+xml;base64,{dibujos[n]}") center / contain no-repeat; }}')
        k = f".st-key-cambio_{prefijo}{donde}_{n} button"
        if n == elegido:
            reglas += f"{k} {{ border: 2px solid #2E9E6B !important; background: #E6F6EE !important; }}"
        else:  # los que no están activos: en blanco y negro
            reglas += f"{k} {{ filter: grayscale(1); opacity: .6; }}"
    st.markdown(f"<style>{reglas}</style>", unsafe_allow_html=True)

    def emoji(n: str) -> str:
        return "" if n in dibujos else f"{propios[n].get('avatar', '👤')} "

    ronda = f"_ronda_cambio_{prefijo}{donde}"

    def cambiar(n: str) -> None:
        _poner(usuarios, prefijo, n)
        st.session_state[ronda] = st.session_state.get(ronda, 0) + 1  # otra clave: el desplegable se cierra
        if al_elegir:
            al_elegir(n)

    if compacta:
        # Pegado a la tarjeta "Entraste como": un solo desplegable con ✏️ Mi dibujo y 🔄 cambiar de usuario (Edu, 18/12/2026).
        # Edu, 19/12/2026: la tarjeta con el dibujo ES el botón: al tocarla se abre el desplegable con ✏️ y 🔄.
        cont = st.expander(etiqueta or f"Mi usuario · {usuarios[elegido].get('boton') or elegido}",
                           key=f"cambiar_{prefijo}{donde}_{st.session_state.get(ronda, 0)}")
        if etiqueta and elegido in dibujos:
            st.markdown(f"<style>[class*='st-key-cambiar_{prefijo}{donde}'] summary p::before {{ width: 2.6em !important;"
                        f" height: 2.6em !important; margin-right: .5em; vertical-align: middle; border-radius: 50%;"
                        f" background: #fff url(\"data:image/svg+xml;base64,{dibujos[elegido]}\") center / contain no-repeat !important; }}"
                        f"[class*='st-key-cambiar_{prefijo}{donde}'] details {{ background: #F1F8E9 !important;"
                        f" border: 2px solid #8BC34A !important; border-radius: 2rem !important; }}"
                        f"[class*='st-key-cambiar_{prefijo}{donde}'] summary p {{ color: #33691E; font-size: 1rem !important; }}"
                        f"</style>", unsafe_allow_html=True)
        with cont:
            lapiz(elegido, usuarios, donde, "✏️ Mi dibujo y apodo")
            if len(usuarios) > 1:
                st.caption("🔄 Cambiar de usuario")
    else:
        with st.container(horizontal=True, wrap=True, vertical_alignment="center", gap="small", key=f"fila_av{donde}",
                          horizontal_alignment="distribute"):
            st.button(f"{emoji(elegido)}{sos(elegido, usuarios)}", key=f"av_{prefijo}{donde}_{elegido}")
            lapiz(elegido, usuarios, donde)
        if len(usuarios) < 2:
            return
        cont = st.expander("Cambiar de usuario", key=f"cambiar_{prefijo}{donde}_{st.session_state.get(ronda, 0)}")
    if len(usuarios) < 2:
        return
    with cont:
        for sector, nombres in sectores.items():
            if len(sectores) > 1:
                st.caption(f"{ICONOS_SECTOR.get(sector, '')} {sector}".strip())
            with st.container(horizontal=True, wrap=True, gap="small"):
                for n in nombres:
                    texto = f"{emoji(n)}{propios[n].get('boton') or n}"
                    if n == elegido:
                        st.button(f"{texto} ✓", key=f"cambio_{prefijo}{donde}_{n}")
                    else:
                        st.button(texto, key=f"cambio_{prefijo}{donde}_{n}", on_click=cambiar, args=(n,))
