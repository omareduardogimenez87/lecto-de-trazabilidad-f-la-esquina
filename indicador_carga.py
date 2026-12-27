"""Aviso suave de "cargando" (Edu, 27/12/2026).

Una barrita fina arriba y una píldora chica con tres puntitos que aparece SOLO si la app tarda más de medio segundo
(así no parpadea en cada toque). Es de fondo: no tapa nada, no recibe toques, no mueve la pantalla ni roba el foco
(el cursor del escáner queda donde está). Funciona en la primera apertura y en cada recarga, en la app principal y en
todos los links, porque mira el estado de Streamlit (data-test-script-state) y no depende de qué se tocó.
Además baja el "lavado" gris que Streamlit le pone a lo que se está recargando.
El cartel grande de aviso_cargando (app.py) sigue andando para los botones; mientras está, este se esconde.

Se agrega de dos maneras (el script se instala una sola vez por página, ver ID):
- aplicar(): lo escribe en el index.html de Streamlit, así corre desde el primer instante (antes de que cargue la app).
- SCRIPT_HTML: se agrega con components.html desde app.py, por si no se pudo escribir el index.html.
"""

from __future__ import annotations

from pathlib import Path

ID = "indicador-carga-v2"
MEDIO_SEGUNDO = 500  # ms que tiene que tardar para que aparezca
DIEZ_SEGUNDOS = 10000  # a partir de acá se ofrece reintentar
VEINTICINCO = 25000  # si sigue trabada, el toque recarga la página
SALIDA = 250  # ms que espera antes de esconderse (evita parpadeos entre dos pasadas seguidas)

CSS = """
#indicador-carga-barra { position: fixed; left: 0; right: 0; top: 0; height: 3px; z-index: 999990; overflow: hidden;
  pointer-events: none; opacity: 0; transition: opacity .25s; }
#indicador-carga-barra i { position: absolute; top: 0; bottom: 0; width: 35%; border-radius: 2px; background: #8B5A9E;
  animation: ic-barra 1.3s ease-in-out infinite; }
#indicador-carga-pil { position: fixed; left: 50%; top: 4.2rem; z-index: 999990; transform: translateX(-50%); pointer-events: none;
  display: flex; gap: .35rem; padding: .45rem .75rem; border-radius: 999px; background: rgba(255,255,255,.88);
  border: 1px solid rgba(139,90,158,.35); box-shadow: 0 3px 10px rgba(109,63,132,.18); opacity: 0; transition: opacity .25s; }
#indicador-carga-pil i { width: .5rem; height: .5rem; border-radius: 50%; background: #8B5A9E; animation: ic-punto 1s ease-in-out infinite; }
#indicador-carga-pil i:nth-child(2) { animation-delay: .15s; } #indicador-carga-pil i:nth-child(3) { animation-delay: .3s; }
html.ic-cargando #indicador-carga-barra, html.ic-cargando #indicador-carga-pil { opacity: 1; }
/* A los 10 s: la píldora pasa a ser un aviso que se puede tocar para reintentar (sin sacar el foco del escáner). */
#indicador-carga-pil span { display: none; font: 700 .8rem/1.2 sans-serif; color: #4a2a57; white-space: normal; text-align: center; max-width: 16rem; }
html.ic-lento #indicador-carga-pil { pointer-events: auto; cursor: pointer; border-color: #c62828; padding: .5rem .9rem; }
html.ic-lento #indicador-carga-pil i { display: none; }
html.ic-lento #indicador-carga-pil span { display: block; }
html.ic-lento #indicador-carga-pil { opacity: 1; }
/* "Felices Fiestas" aparece recién cuando la pantalla terminó de cargar la primera vez (Edu, 27/12/2026). */
.cinta-fiestas { transition: opacity .6s ease; }
html:not(.ic-listo) .cinta-fiestas { opacity: 0 !important; }
@keyframes ic-barra { 0% { left: -35%; } 100% { left: 100%; } }
@keyframes ic-punto { 0%, 60%, 100% { transform: translateY(0); opacity: .45; } 30% { transform: translateY(-.35rem); opacity: 1; } }
/* El lavado gris de lo que se recarga: mucho más leve y sin demora (Streamlit lo deja casi transparente). */
[data-stale="true"] { opacity: .88 !important; transition: opacity .15s !important; }
"""

JS = """
(() => {
  const d = document;
  if (d.getElementById('%(id)s')) return;
  const e = d.createElement('style'); e.id = '%(id)s'; e.textContent = %(css)s; (d.head || d.documentElement).appendChild(e);
  const crear = () => {
    if (d.getElementById('indicador-carga-barra') || !d.body) return;
    const b = d.createElement('div'); b.id = 'indicador-carga-barra'; b.setAttribute('aria-hidden', 'true'); b.innerHTML = '<i></i>';
    const p = d.createElement('div'); p.id = 'indicador-carga-pil'; p.setAttribute('aria-hidden', 'true'); p.innerHTML = '<i></i><i></i><i></i><span></span>';
    p.addEventListener('mousedown', ev => ev.preventDefault());  // no roba el foco (cursor del escáner)
    p.addEventListener('touchstart', ev => ev.preventDefault(), {passive: false});
    p.addEventListener('click', reintentar);
    d.body.appendChild(b); d.body.appendChild(p);
  };
  // "Cargando" = la página recién abre (todavía no hay app) o la app está corriendo; no cuenta si el cartel grande está.
  const cargando = () => {
    if (d.getElementById('aviso-cargando')) return false;
    const a = d.querySelector('[data-testid="stApp"]');
    return !a || a.getAttribute('data-test-script-state') === 'running';
  };
  const estado = () => { const a = d.querySelector('[data-testid="stApp"]'); return a ? a.getAttribute('data-test-script-state') : null; };
  let desde = null, libre = null, visible = false, atascada = null, ultimoToque = 0;
  // Reintentar = lo mismo que la tecla R de Streamlit: vuelve a correr la app CON lo que ya estaba escrito (no recarga la
  // página, no vuelve a apretar ningún botón: lo ya enviado no se manda otra vez). Si sigue trabada mucho rato
  // (sin conexión), el segundo toque recarga la página.
  function reintentar(ev) {
    if (ev) ev.preventDefault();
    const ahora = Date.now();
    if (ahora - ultimoToque < 3000) return;
    ultimoToque = ahora;
    if (atascada !== null && ahora - atascada >= %(recarga)d) { location.reload(); return; }
    ['keydown', 'keypress', 'keyup'].forEach(t => d.body.dispatchEvent(new KeyboardEvent(t, {key: 'r', code: 'KeyR', keyCode: 82, which: 82, bubbles: true})));
    d.documentElement.classList.remove('ic-lento');
    avisoLento = ahora;  // vuelve a contar 10 s desde este toque
  }
  let avisoLento = null;
  setInterval(() => {
    crear();
    const ahora = Date.now();
    // La app terminó de cargar la primera vez: recién ahí aparece "Felices Fiestas".
    if (estado() === 'notRunning') d.documentElement.classList.add('ic-listo');
    // Aviso de "tarda más de lo normal" (cuenta aunque esté el cartel grande).
    const corre = !d.querySelector('[data-testid="stApp"]') || estado() === 'running';
    if (corre) {
      if (atascada === null) atascada = ahora;
      if (avisoLento === null) avisoLento = ahora;
      if (ahora - avisoLento >= %(lento)d) {
        const sp = d.querySelector('#indicador-carga-pil span');
        const sinConexion = ahora - atascada >= %(recarga)d;
        if (sp) sp.textContent = sinConexion ? 'No se pudo cargar. Tocá para recargar la página' : 'Está tardando más de lo normal. Tocá para reintentar';
        d.documentElement.classList.add('ic-lento');
      }
    } else { atascada = avisoLento = null; d.documentElement.classList.remove('ic-lento'); }
    if (cargando()) {
      libre = null;
      if (desde === null) desde = ahora;
      if (!visible && ahora - desde >= %(espera)d) { visible = true; d.documentElement.classList.add('ic-cargando'); }
    } else {
      desde = null;
      if (visible) {
        if (libre === null) libre = ahora;
        if (ahora - libre >= %(salida)d) { visible = false; d.documentElement.classList.remove('ic-cargando'); }
      }
    }
  }, 100);
})();
"""


def script_js() -> str:
    """El JavaScript listo (sin etiquetas)."""
    import json

    return JS % {"id": ID, "css": json.dumps(CSS), "espera": MEDIO_SEGUNDO, "salida": SALIDA,
                  "lento": DIEZ_SEGUNDOS, "recarga": VEINTICINCO}


def script_html() -> str:
    """Para components.html desde app.py: instala el script en la página de arriba (una sola vez)."""
    import json

    return "<script>(function(){var p=window.parent;try{p.eval(%s)}catch(e){}})();</script>" % json.dumps(script_js())


def corregir_html(texto: str) -> str:
    """Devuelve el index.html con el aviso instalado (si ya está, no lo cambia)."""
    import re

    if ID in texto:
        return texto
    texto = re.sub(r'<script id="indicador-carga-v\d+-tag">.*?</script>', "", texto, flags=re.S)  # versiones viejas
    marca = f'<script id="{ID}-tag">{script_js()}</script>'
    if "</body>" in texto:
        return texto.replace("</body>", marca + "</body>", 1)
    return texto + marca


def aplicar() -> bool:
    """Instala el aviso en el index.html de Streamlit para que corra desde la primera apertura. True si quedó."""
    try:
        import streamlit

        ruta = Path(streamlit.__file__).parent / "static" / "index.html"
        texto = ruta.read_text(encoding="utf-8")
        nuevo = corregir_html(texto)
        if nuevo != texto:
            ruta.write_text(nuevo, encoding="utf-8")
        return ID in nuevo
    except Exception:
        return False
