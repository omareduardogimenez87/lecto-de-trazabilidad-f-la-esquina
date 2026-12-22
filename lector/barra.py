"""Barra de búsqueda estilo Google en todas las cajas de búsqueda de la app (pedido de Edu, 1/12/2026).

Adentro de cada caja, a la derecha, en el orden de Google (pedido de Edu, 1/12/2026):  ✕  |  🔎  🎤  📷
(el 📷 solo donde hay foto, como en el Asistente).
- 🔎 busca (lo mismo que Enter). En el Asistente toca el botón 🔎 del formulario, que queda escondido.
- ✕ borra lo escrito. En el Asistente, además, borra los resultados y la foto (🧹 Limpiar búsqueda).
- 🎤 dicta por voz: mientras escucha el micrófono se pone rojo y late, la caja se marca en rojo, abajo aparecen
  las ondas con "Escuchando… hablá ahora" y el botón 🔎 Buscar, y lo que se dice se escribe en vivo.
  Al dejar de hablar (o con 🔎 Buscar) busca solo. Si el navegador no tiene reconocimiento de voz, no aparece.
- 📷 abre la cámara para consultar con foto.

Para sumar otra caja, agregarla en CAJAS con la clave (key) de su st.text_input.
"""

from __future__ import annotations

import json

# sel: la caja. enviar: botón que lanza la búsqueda (si no hay, se busca con Enter). limpiar: botón de Streamlit
# que borra todo (texto y resultados). foto: el botón de subir foto que abre el 📷. panel: dónde va "Escuchando…".
CAJAS = [
    {"sel": ".st-key-buscador input",
     "enviar": '.st-key-buscador [data-testid="stFormSubmitButton"] button',
     "limpiar": ".st-key-btn_limpiar_busqueda button",
     "foto": ".st-key-foto_consulta input[type=file]",
     "panel": ".st-key-fila_buscar"},
    {"sel": '[class*="st-key-buscar_"] input'},          # 📄 Registros: GTIN, serie o lote
    {"sel": ".st-key-agrupar_buscar input"},             # 🏷️ Precios: ofertas agrupadas
    {"sel": '[class*="st-key-borr_codigo_"] input'},     # 🏷️ Precios: borrador por código
    {"sel": ".st-key-pistola_verificador input", "foto": ".st-key-foto_pub input[type=file]"},  # Precios Equipo Mitre: con 📷
    {"sel": '[class*="st-key-pistola_"] input', "foto": ".st-key-foto_pub input[type=file]"},  # 🏷️ Precios: pistola con 📷
]

ICONOS = {
    "x": '<svg viewBox="0 0 24 24" width="20" height="20"><path fill="currentColor" d="M19 6.41 17.59 5 12 10.59 6.41 5 5 6.41 10.59 12 5 17.59 6.41 19 12 13.41 17.59 19 19 17.59 13.41 12z"/></svg>',
    "lupa": '<svg viewBox="0 0 24 24" width="21" height="21"><path fill="currentColor" d="M15.5 14h-.79l-.28-.27A6.47 6.47 0 0 0 16 9.5 6.5 6.5 0 1 0 9.5 16c1.61 0 3.09-.59 4.23-1.57l.27.28v.79l5 4.99L20.49 19l-4.99-5zm-6 0C7.01 14 5 11.99 5 9.5S7.01 5 9.5 5 14 7.01 14 9.5 11.99 14 9.5 14z"/></svg>',
    "mic": '<svg viewBox="0 0 24 24" width="21" height="21"><path fill="currentColor" d="M12 14a3 3 0 0 0 3-3V5a3 3 0 0 0-6 0v6a3 3 0 0 0 3 3zm5.3-3a5.3 5.3 0 0 1-10.6 0H5a7 7 0 0 0 6 6.92V21h2v-3.08A7 7 0 0 0 19 11h-1.7z"/></svg>',
    "foto": '<svg viewBox="0 0 24 24" width="21" height="21"><path fill="currentColor" d="M4 7V5a1 1 0 0 1 1-1h2V2H5a3 3 0 0 0-3 3v2h2zm15-5h-2v2h2a1 1 0 0 1 1 1v2h2V5a3 3 0 0 0-3-3zM4 17H2v2a3 3 0 0 0 3 3h2v-2H5a1 1 0 0 1-1-1v-2zm16 2a1 1 0 0 1-1 1h-2v2h2a3 3 0 0 0 3-3v-2h-2v2zM12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8zm0 6a2 2 0 1 1 0-4 2 2 0 0 1 0 4z"/></svg>',
}

ESTILO = """
/* Recuadro como el de Google (igual que en Mandar a Germán): blanco, redondeado y con sombra suave. */
[data-testid="stTextInputRootElement"]:has(.barra-iconos) { display: flex; align-items: center; background: #fff !important;
  border: 1px solid #dfe1e5 !important; border-radius: 24px !important; box-shadow: 0 1px 6px rgba(32,33,36,.12);
  padding-left: .4rem; overflow: hidden; }
[data-testid="stTextInputRootElement"]:has(.barra-iconos):focus-within { box-shadow: 0 1px 6px rgba(32,33,36,.28); }
[data-testid="stTextInputRootElement"]:has(.barra-iconos) [data-baseweb="base-input"] { background: transparent !important; border: none !important; }
.st-key-buscador [data-testid="stForm"] [data-testid="stHorizontalBlock"] { background: #fff !important; border: 1px solid #dfe1e5 !important;
  border-radius: 24px !important; box-shadow: 0 1px 6px rgba(32,33,36,.12); padding-left: .4rem; }
.st-key-buscador [data-testid="stForm"] [data-testid="stHorizontalBlock"]:focus-within { box-shadow: 0 1px 6px rgba(32,33,36,.28); }
.st-key-buscador [data-testid="stForm"] [data-testid="stTextInputRootElement"] { border: none !important; box-shadow: none !important;
  border-radius: 0 !important; padding-left: 0; background: transparent !important; }
[data-testid="stTextInput"]:has(.barra-iconos) [data-testid="InputInstructions"] { display: none !important; }
.barra-iconos { display: inline-flex; align-items: center; flex: 0 0 auto; gap: 0; padding-right: .2rem; }
.barra-iconos button { display: inline-flex; align-items: center; justify-content: center; width: 2.1rem; height: 2.1rem; flex: 0 0 auto;
  border: none; background: transparent; color: #70757a; border-radius: 50%; cursor: pointer; padding: 0; }
.barra-iconos button:hover, .barra-iconos button:active { background: #f1f3f4; }
.barra-iconos .barra-lupa { color: #8B5A9E; }
.barra-iconos .barra-mic { color: #8B5A9E; }
.barra-iconos .barra-foto { color: #8B5A9E; }
.barra-iconos .barra-sep { width: 1px; height: 1.5rem; background: #dadce0; margin: 0 .25rem; }
.barra-iconos .barra-x.oculto, .barra-iconos .barra-sep.oculto { display: none; }
.barra-iconos .barra-mic.grabando, .barra-iconos .barra-mic.grabando:hover { background: #c62f3f; color: #fff; animation: barra-latido 1.1s ease-in-out infinite; }
[data-testid="stTextInputRootElement"].dictando { border-color: #c62f3f !important; box-shadow: 0 0 0 2px rgba(198,47,63,.25); }
.st-key-buscador [data-testid="stForm"] [data-testid="stTextInputRootElement"].dictando { border: none !important; box-shadow: none !important; }
.st-key-buscador [data-testid="stForm"] [data-testid="stHorizontalBlock"]:has(.dictando) { border-color: #c62f3f !important;
  box-shadow: 0 0 0 2px rgba(198,47,63,.25); }
.barra-escuchando { display: none; align-items: center; justify-content: space-between; gap: .6rem; flex-wrap: wrap; margin: .3rem 0 .2rem; }
.barra-escuchando.activo { display: flex; }
.barra-escuchando .escuchando { display: inline-flex; align-items: center; gap: .45rem; color: #c62f3f; font-weight: 600; }
.barra-escuchando .ondas { display: inline-flex; align-items: flex-end; gap: 3px; height: 18px; }
.barra-escuchando .ondas i { width: 4px; background: #c62f3f; border-radius: 2px; animation: barra-onda .9s ease-in-out infinite; }
.barra-escuchando .ondas i:nth-child(2) { animation-delay: .15s; } .barra-escuchando .ondas i:nth-child(3) { animation-delay: .3s; }
.barra-escuchando .ondas i:nth-child(4) { animation-delay: .45s; }
.barra-escuchando button { padding: .45rem 1.1rem; border-radius: 999px; border: 1px solid #8B5A9E; background: #8B5A9E;
  color: #fff; font-size: 1rem; font-weight: 600; cursor: pointer; }
@keyframes barra-onda { 0%,100% { height: 4px; } 50% { height: 18px; } }
@keyframes barra-latido { 0%,100% { box-shadow: 0 0 0 0 rgba(198,47,63,.55); } 50% { box-shadow: 0 0 0 8px rgba(198,47,63,0); } }
"""

JS = r"""
(() => {
  const CAJAS = __CAJAS__, ICONOS = __ICONOS__;
  const Reconocer = window.SpeechRecognition || window.webkitSpeechRecognition;
  let escucha = null;
  function escribir(caja, texto) {
    const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set;
    setter.call(caja, texto);
    caja.dispatchEvent(new Event('input', { bubbles: true }));
  }
  function enter(caja) {  // Streamlit toma lo escrito con Enter (y así aparece el aviso de carga)
    caja.dispatchEvent(new KeyboardEvent('keydown', { key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true }));
  }
  function buscar(cfg) {
    setTimeout(() => {
      const caja = document.querySelector(cfg.sel);
      const b = cfg.enviar && document.querySelector(cfg.enviar);
      if (b) b.click(); else if (caja) enter(caja);
    }, 150);
  }
  function boton(clase, icono, titulo) {
    const b = document.createElement('button');
    b.type = 'button'; b.className = clase; b.innerHTML = icono; b.title = titulo; b.setAttribute('aria-label', titulo);
    b.addEventListener('mousedown', e => e.preventDefault());  // que no le saque el foco a la caja
    return b;
  }
  function panelDe(caja, cfg) {
    const lugar = cfg.panel ? document.querySelector(cfg.panel) : caja.closest('[data-testid="stTextInput"]');
    if (!lugar) return null;
    let p = lugar.querySelector(':scope > .barra-escuchando') || (lugar.nextElementSibling && lugar.nextElementSibling.classList.contains('barra-escuchando') ? lugar.nextElementSibling : null);
    if (!p) {
      p = document.createElement('div'); p.className = 'barra-escuchando';
      p.innerHTML = '<span class="escuchando"><span class="ondas"><i></i><i></i><i></i><i></i></span> Escuchando… hablá ahora</span>'
        + '<button type="button">🔎 Buscar</button>';
      if (cfg.panel) lugar.appendChild(p); else lugar.after(p);
    }
    return p;
  }
  function dictar(cfg, mic) {
    if (escucha) { escucha.stop(); return; }  // tocar de nuevo el 🎤 deja de escuchar y busca lo dicho
    const caja = document.querySelector(cfg.sel);
    if (!caja) return;
    const raiz = caja.closest('[data-testid="stTextInputRootElement"]');
    const panel = panelDe(caja, cfg);
    const r = new Reconocer(); r.lang = 'es-AR'; r.interimResults = true; r.maxAlternatives = 1;
    let dicho = '';
    if (panel) panel.querySelector('button').onclick = () => { if (escucha) escucha.stop(); else buscar(cfg); };
    r.onresult = (e) => {
      let t = '';
      for (let i = 0; i < e.results.length; i++) t += e.results[i][0].transcript;
      dicho = t.replace(/\s+/g, ' ').trim();
      const c = document.querySelector(cfg.sel);
      if (c) escribir(c, dicho);  // lo que se dice se ve en la caja mientras se habla
    };
    r.onend = () => {
      escucha = null; mic.classList.remove('grabando'); if (panel) panel.classList.remove('activo');
      document.querySelectorAll('.dictando').forEach(x => x.classList.remove('dictando'));
      if (dicho) buscar(cfg);
    };
    try { r.start(); } catch (err) { return; }
    escucha = r; mic.classList.add('grabando'); if (panel) panel.classList.add('activo'); if (raiz) raiz.classList.add('dictando');
  }
  function limpiar(cfg, caja) {
    const todo = cfg.limpiar && document.querySelector(cfg.limpiar);
    if (todo) { todo.click(); return; }  // Asistente: borra texto, resultados y foto
    escribir(caja, '');
    if (!cfg.enviar) enter(caja);
    caja.focus();
  }
  function actualizar() {
    CAJAS.forEach(cfg => document.querySelectorAll(cfg.sel).forEach(caja => {
      const raiz = caja.closest('[data-testid="stTextInputRootElement"]');
      if (!raiz) return;
      let barra = raiz.querySelector(':scope > .barra-iconos');
      if (!barra) {
        barra = document.createElement('span'); barra.className = 'barra-iconos';
        const x = boton('barra-x', ICONOS.x, 'Borrar');
        x.onclick = () => limpiar(cfg, raiz.querySelector('input'));
        barra.append(x);
        const lupa = boton('barra-lupa', ICONOS.lupa, 'Buscar');
        lupa.onclick = () => buscar(cfg);
        const derecha = [lupa];
        if (Reconocer) {
          const mic = boton('barra-mic', ICONOS.mic, 'Dictar por voz');
          mic.onclick = () => dictar(cfg, mic);
          derecha.push(mic);
        }
        if (cfg.foto) {
          const f = boton('barra-foto', ICONOS.foto, 'Buscar con foto');
          f.onclick = () => {
            const i = document.querySelector(cfg.foto);
            if (!i) return;
            // En el celular, "capture" abre directo la cámara trasera (como un escáner), no la galería (Edu, 19/12/2026).
            i.setAttribute('capture', 'environment');
            i.setAttribute('accept', 'image/*');
            i.click();
          };
          derecha.push(f);
        }
        { const sep = document.createElement('span'); sep.className = 'barra-sep'; barra.append(sep, ...derecha); }
        raiz.appendChild(barra);
      }
      // La ✕ se ve si hay algo escrito (o, en el Asistente, resultados a la vista), como en Google.
      const hay = !!caja.value || !!(cfg.limpiar && document.querySelector(cfg.limpiar));
      barra.querySelector('.barra-x').classList.toggle('oculto', !hay);
      const sep = barra.querySelector('.barra-sep'); if (sep) sep.classList.toggle('oculto', !hay);
    }));
  }
  actualizar();
  new MutationObserver(actualizar).observe(document.body, { childList: true, subtree: true });
  document.addEventListener('input', actualizar, true);
})();
"""

VERSION = "barra-busqueda-v6"

SCRIPT = (
    "<script>\nconst doc = window.parent.document;\n"
    f"if (!doc.getElementById('{VERSION}')) {{\n"
    "  const e = doc.createElement('style'); e.textContent = " + json.dumps(ESTILO) + "; doc.head.appendChild(e);\n"
    f"  const s = doc.createElement('script'); s.id = '{VERSION}';\n"
    "  s.textContent = " + json.dumps(JS.replace("__CAJAS__", json.dumps(CAJAS)).replace("__ICONOS__", json.dumps(ICONOS)))
    + ";\n  doc.head.appendChild(s);\n}\n</script>\n"
)
