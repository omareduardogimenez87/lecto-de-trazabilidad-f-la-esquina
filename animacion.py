"""✅ Cartel de "listo" después de cada operación (pedido de Edu, 2/12/2026).

Mientras la app graba se ve el cartel violeta de "cargando" (SCRIPT_CARGANDO en app.py). Cuando
termina, aparece un cartel con el mismo estilo, un tilde animado y una frase corta ("Reporte enviado",
"Registro guardado"...). Se va solo: en total dura menos de 3 segundos.

Uso: en el código que guarda, llamar a `listo("Reporte enviado")`. Al final de la pantalla, app.py
llama a `mostrar()`, que dibuja el cartel una sola vez.
"""

from __future__ import annotations

import html
import json
import time

import streamlit as st
import streamlit.components.v1 as components

CLAVE = "_cartel_listo"
DURACION_MS = 2600  # cuánto se ve el cartel (Edu: que no pase de 3 segundos)

SCRIPT = """
<script>
(() => {
  const doc = window.parent.document;
  if (!doc.getElementById('estilo-listo')) {
    const e = doc.createElement('style');
    e.id = 'estilo-listo';
    e.textContent = `
      #aviso-listo { position: fixed; inset: 0; z-index: 1000001; display: flex; align-items: center; justify-content: center;
        background: rgba(255, 255, 255, .45); backdrop-filter: blur(4px); -webkit-backdrop-filter: blur(4px);
        animation: listo-aparece .2s ease-out; pointer-events: none; }
      #aviso-listo.saliendo { opacity: 0; transition: opacity .3s; }
      #aviso-listo .listo-caja { background: linear-gradient(160deg, #ffffff 0%, #f6eefa 100%); color: #4a2a57;
        border: 2px solid #8B5A9E; border-radius: 1.2rem; padding: 1.4rem 1.6rem 1.2rem; font-size: 1.25rem; font-weight: 700;
        text-align: center; min-width: 15rem; max-width: 82vw; box-shadow: 0 10px 30px rgba(109, 63, 132, .28);
        animation: listo-salta .45s cubic-bezier(.2, 1.4, .4, 1); }
      #aviso-listo .listo-circulo { width: 3.2rem; height: 3.2rem; margin: 0 auto .8rem; border-radius: 50%;
        background: #8B5A9E; display: flex; align-items: center; justify-content: center;
        box-shadow: 0 0 0 0 rgba(139, 90, 158, .45); animation: listo-onda 1.1s ease-out .15s; }
      #aviso-listo svg { width: 1.9rem; height: 1.9rem; }
      #aviso-listo svg path { fill: none; stroke: #d8e64a; stroke-width: 4; stroke-linecap: round; stroke-linejoin: round;
        stroke-dasharray: 40; stroke-dashoffset: 40; animation: listo-tilde .45s ease-out .2s forwards; }
      @keyframes listo-aparece { from { opacity: 0; } to { opacity: 1; } }
      @keyframes listo-salta { from { transform: scale(.7); opacity: 0; } to { transform: scale(1); opacity: 1; } }
      @keyframes listo-tilde { to { stroke-dashoffset: 0; } }
      @keyframes listo-onda { to { box-shadow: 0 0 0 1.1rem rgba(139, 90, 158, 0); } }`;
    doc.head.appendChild(e);
  }
  const TEXTO = __TEXTO__;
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
    c.innerHTML = '<div class="listo-caja"><div class="listo-circulo"><svg viewBox="0 0 24 24"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg></div>'
      + '<div class="listo-texto"></div></div>';
    c.querySelector('.listo-texto').textContent = TEXTO;
    doc.body.appendChild(c);
    setTimeout(() => c.classList.add('saliendo'), __DURACION__ - 300);
    setTimeout(() => c.remove(), __DURACION__);
  }, 100);
})();
</script>
<!-- __MARCA__ -->
"""


def listo(texto: str) -> None:
    """Deja anotado el cartel de "listo" para mostrarlo al terminar de dibujar la pantalla."""
    st.session_state[CLAVE] = texto


def mostrar() -> None:
    """Dibuja el cartel de "listo" si hay uno pendiente (una sola vez)."""
    texto = st.session_state.pop(CLAVE, None)
    if not texto:
        return
    # La marca con la hora hace que cada cartel sea nuevo (si no, Streamlit no lo vuelve a correr).
    codigo = (SCRIPT.replace("__TEXTO__", json.dumps(texto)).replace("__DURACION__", str(DURACION_MS))
              .replace("__MARCA__", html.escape(f"{texto} {time.time()}")))
    components.html(codigo, height=0)
