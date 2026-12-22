"""✅ Carteles animados con el nombre y el dibujo de quien está usando la app (pedidos de Edu, 2/12/2026).

- Mientras la app trabaja se ve el cartel violeta de "cargando" (SCRIPT_CARGANDO en app.py). Si ya se sabe
  quién está usando la app, el cartel muestra su dibujo dentro de la rueda que gira y "Majo, tené paciencia…".
- Cuando termina una operación aparece el cartel de listo, con el dibujo, un tilde y la frase con su nombre:
  "Omar! Se grabaron 3 archivos". Si algo salió mal, el cartel es rojo: "Yessi, hubo un error en los archivos".
  Se va solo: en total dura menos de 3 segundos.

Uso: en el código que guarda, llamar a `listo("Se grabaron 3 archivos")` o `error("hubo un error ...")`.
Al final de la pantalla, app.py llama a `mostrar()`, que anota quién es la persona y dibuja el cartel.
"""

from __future__ import annotations

import base64
import html
import json
import time

import streamlit as st
import streamlit.components.v1 as components

CLAVE = "_cartel_listo"
DURACION_MS = 2600  # cuánto se ve el cartel (Edu: que no pase de 3 segundos)
# Dónde se elige la persona en cada sección: Trazabilidad, Reportes a Germán y Gestión de Precios.
CLAVES_PERSONA = ("usuario", "pedido_de", "quien_precios")

ESTILO = """
#aviso-listo { position: fixed; inset: 0; z-index: 1000001; display: flex; align-items: center; justify-content: center;
  background: rgba(255, 255, 255, .45); backdrop-filter: blur(4px); -webkit-backdrop-filter: blur(4px);
  animation: listo-aparece .2s ease-out; pointer-events: none; }
#aviso-listo.saliendo { opacity: 0; transition: opacity .3s; }
#aviso-listo .listo-caja { background: linear-gradient(160deg, #ffffff 0%, #f6eefa 100%); color: #4a2a57;
  border: 2px solid #8B5A9E; border-radius: 1.2rem; padding: 1.3rem 1.6rem 1.2rem; font-size: 1.15rem; font-weight: 700;
  text-align: center; min-width: 15rem; max-width: 82vw; box-shadow: 0 10px 30px rgba(109, 63, 132, .28);
  animation: listo-salta .45s cubic-bezier(.2, 1.4, .4, 1); }
#aviso-listo.error .listo-caja { border-color: #C0392B; color: #7b241c; background: linear-gradient(160deg, #fff 0%, #fdeeee 100%); }
#aviso-listo .listo-cara { position: relative; width: 4.2rem; height: 4.2rem; margin: 0 auto .7rem; border-radius: 50%;
  background: #f3ecf6 center / 82% no-repeat; display: flex; align-items: center; justify-content: center; font-size: 2.6rem;
  box-shadow: 0 0 0 0 rgba(139, 90, 158, .45); animation: listo-onda 1.1s ease-out .15s, listo-saludo .9s ease-in-out .2s; }
#aviso-listo .listo-marca { position: absolute; right: -.25rem; bottom: -.25rem; width: 1.7rem; height: 1.7rem; border-radius: 50%;
  background: #8B5A9E; display: flex; align-items: center; justify-content: center; border: 2px solid #fff;
  animation: listo-salta .4s cubic-bezier(.2, 1.4, .4, 1) .25s both; }
#aviso-listo.error .listo-marca { background: #C0392B; }
#aviso-listo .listo-marca svg { width: 1rem; height: 1rem; }
#aviso-listo .listo-marca path { fill: none; stroke: #d8e64a; stroke-width: 4; stroke-linecap: round; stroke-linejoin: round;
  stroke-dasharray: 40; stroke-dashoffset: 40; animation: listo-tilde .45s ease-out .45s forwards; }
#aviso-listo.error .listo-marca path { stroke: #fff; }
#aviso-listo .listo-nombre { font-size: 1.35rem; color: #8B5A9E; margin-bottom: .15rem; }
#aviso-listo.error .listo-nombre { color: #C0392B; }
@keyframes listo-aparece { from { opacity: 0; } to { opacity: 1; } }
@keyframes listo-salta { from { transform: scale(.6); opacity: 0; } to { transform: scale(1); opacity: 1; } }
@keyframes listo-tilde { to { stroke-dashoffset: 0; } }
@keyframes listo-onda { to { box-shadow: 0 0 0 1.1rem rgba(139, 90, 158, 0); } }
@keyframes listo-saludo { 0%, 100% { transform: rotate(0); } 25% { transform: rotate(-10deg); } 75% { transform: rotate(10deg); } }
"""

SCRIPT = """
<script>
(() => {
  const w = window.parent, doc = w.document;
  w.__persona = __PERSONA__;  // la usa también el cartel de "cargando"
  w.__persona_german = __GERMAN__;  // en la Bandeja de Germán, el cartel de "cargando" es con Germán
  if (!doc.getElementById('estilo-listo')) {
    const e = doc.createElement('style');
    e.id = 'estilo-listo';
    e.textContent = __ESTILO__;
    doc.head.appendChild(e);
  }
  // Llevar la pantalla a un lugar (al abrir un menú, o al entrar con la clave de farmacéutica la pantalla
  // quedaba más abajo, en las fotos; pedido de Edu, 2/12/2026).
  const IR_A = __IR_A__;
  if (IR_A) setTimeout(() => {
    const e = doc.querySelector('.st-key-' + IR_A);
    if (e) { e.style.scrollMarginTop = '4.5rem'; e.scrollIntoView({behavior: 'smooth', block: 'start'}); }
  }, 250);
  const AVISO = __AVISO__;
  if (!AVISO) return;
  const inicio = Date.now();
  // La operación ya terminó (esto se dibuja al final): se saca el cartel de "cargando" y entra el de listo.
  const espera = setInterval(() => {
    const cargando = doc.getElementById('aviso-cargando');
    if (cargando && Date.now() - inicio < 400) return;
    clearInterval(espera);
    if (cargando) cargando.remove();
    const viejo = doc.getElementById('aviso-listo');
    if (viejo) viejo.remove();
    const c = doc.createElement('div');
    c.id = 'aviso-listo';
    if (AVISO.tipo === 'error') c.classList.add('error');
    const marca = AVISO.tipo === 'error' ? '<path d="M12 6v8M12 18.5v.5"/>' : '<path d="M5 12.5l4.5 4.5L19 7.5"/>';
    c.innerHTML = '<div class="listo-caja"><div class="listo-cara"><div class="listo-marca"><svg viewBox="0 0 24 24">'
      + marca + '</svg></div></div><div class="listo-nombre"></div><div class="listo-texto"></div></div>';
    const p = AVISO.persona || w.__persona;
    const cara = c.querySelector('.listo-cara');
    if (p && p.img) cara.style.backgroundImage = 'url("' + p.img + '")';
    else if (p && p.emoji) cara.insertAdjacentText('afterbegin', p.emoji);
    else cara.insertAdjacentText('afterbegin', AVISO.tipo === 'error' ? '😕' : '🎉');
    c.querySelector('.listo-nombre').textContent = AVISO.titulo;
    c.querySelector('.listo-texto').textContent = AVISO.texto;
    doc.body.appendChild(c);
    setTimeout(() => c.classList.add('saliendo'), __DURACION__ - 300);
    setTimeout(() => c.remove(), __DURACION__);
  }, 100);
})();
</script>
<!-- __MARCA__ -->
"""


def listo(texto: str, persona: str | None = None) -> None:
    """Deja anotado el cartel de "listo" para mostrarlo al terminar de dibujar la pantalla.
    persona: quién hizo la operación, si no es la última elegida (en la Bandeja de Germán es "Germán")."""
    st.session_state[CLAVE] = {"tipo": "ok", "texto": texto, "persona": persona}


def ir_a(clave: str) -> None:
    """Al terminar de dibujar, la pantalla se mueve hasta el elemento con esa key (st-key-<clave>)."""
    st.session_state["_ir_a"] = clave


def error(texto: str, persona: str | None = None) -> None:
    """Igual que listo(), pero en rojo: algo no salió bien (por ejemplo, una foto que no se pudo leer)."""
    previo = st.session_state.get(CLAVE)
    if previo and previo["tipo"] == "ok":  # "Se grabaron 2 archivos, pero hubo un error en la foto cargada"
        texto = f"{previo['texto']}, pero {texto}"
    st.session_state[CLAVE] = {"tipo": "error", "texto": texto, "persona": persona or (previo or {}).get("persona")}


def _persona_actual() -> str | None:
    """La última persona que se eligió en cualquier sección (Trazabilidad, Germán o Precios)."""
    previas = st.session_state.setdefault("_personas_previas", {})
    for clave in CLAVES_PERSONA:
        valor = st.session_state.get(clave)
        if valor and valor != previas.get(clave):
            st.session_state["_persona"] = valor
        previas[clave] = valor
    actual = st.session_state.get("_persona")
    if actual and actual not in [st.session_state.get(c) for c in CLAVES_PERSONA]:
        # Ya no está elegida en ningún lado: queda la que siga elegida.
        actual = next((st.session_state.get(c) for c in CLAVES_PERSONA if st.session_state.get(c)), None)
        st.session_state["_persona"] = actual
    return actual


def _datos_persona(nombre: str | None) -> dict | None:
    """{nombre, img (dibujo en data URL) o emoji} de usuarios.json."""
    if not nombre:
        return None
    import quien_sos

    import avatar_propio

    u = avatar_propio.con_propios(quien_sos.cargar_usuarios()).get(nombre)
    if not u:
        return {"nombre": nombre, "img": "", "emoji": ""}
    img = "data:image/svg+xml;base64," + u["svg_propio"] if u.get("svg_propio") else ""
    nombre = u.get("boton") or nombre  # Edu, 20/12/2026: nombre completo con inicial del apellido, sin diminutivos
    ruta = quien_sos.IMAGENES / u["dibujo"] if u.get("dibujo") else None
    if not img and ruta and ruta.is_file():
        img = "data:image/svg+xml;base64," + base64.b64encode(ruta.read_bytes()).decode()
    return {"nombre": nombre, "img": img, "emoji": "" if img else (u.get("avatar") or "")}


def titulo_y_texto(aviso: dict, persona: dict | None) -> tuple[str, str]:
    """('Omar!', 'Se grabaron 3 archivos') o, en rojo, ('Yessi,', 'hubo un error ...'). Sin persona: solo la frase."""
    texto = aviso["texto"]
    if not persona:
        return "", texto[:1].upper() + texto[1:]
    if aviso["tipo"] == "error":
        return f"{persona['nombre']},", texto[:1].lower() + texto[1:]
    return f"{persona['nombre']}!", texto


def mostrar() -> None:
    """Anota quién es la persona (para los carteles) y dibuja el cartel de "listo" si hay uno pendiente."""
    persona = _datos_persona(_persona_actual())
    aviso = st.session_state.pop(CLAVE, None)
    datos_aviso = None
    if aviso:
        de_quien = _datos_persona(aviso.get("persona")) if aviso.get("persona") else persona
        titulo, texto = titulo_y_texto(aviso, de_quien)
        datos_aviso = {"tipo": aviso["tipo"], "titulo": titulo, "texto": texto, "persona": de_quien}
    # Sin aviso, el cuadro solo cambia cuando cambia la persona; con aviso, la marca con la hora lo hace nuevo
    # (si no, Streamlit no lo vuelve a correr).
    destino = st.session_state.pop("_ir_a", None)
    marca = (f"{datos_aviso} {destino} {time.time()}" if datos_aviso or destino
             else f"{persona and persona['nombre']}")
    codigo = (SCRIPT.replace("__PERSONA__", json.dumps(persona)).replace("__GERMAN__", json.dumps(_datos_persona("Germán"))).replace("__ESTILO__", json.dumps(ESTILO))
              .replace("__AVISO__", json.dumps(datos_aviso)).replace("__IR_A__", json.dumps(destino)).replace("__DURACION__", str(DURACION_MS))
              .replace("__MARCA__", html.escape(marca)))
    components.html(codigo, height=0)
