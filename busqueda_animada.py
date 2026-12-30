"""Al buscar, se borra el resultado anterior y se ve una animación suave de "buscando" (Edu, 30/12/2026).

- Todo corre en el navegador (CSS + un escuchador): no suma demora a la app. Apenas se toca 🔎 / Enter (o se pega un
  código y arranca solo) se esconde lo de abajo del buscador y aparece el cartel "Buscando …" con lo escrito y, si es un
  código de barras o ID de Zafiro, el nombre del producto. Cuando Streamlit termina de calcular, el cartel se va.
- El nombre lo manda la app apenas arranca (un dato oculto, marca_nombre): es una lectura en memoria, no demora nada.
- Va en el Asistente, que está en la app principal y en todos los links.
- Fácil de sacar: poné MOSTRAR_LO_BUSCADO = False (queda solo la animación) o no llames a script_html().
"""
from __future__ import annotations

import html
import json
import re

MOSTRAR_LO_BUSCADO = True  # el código o texto buscado y el nombre del producto dentro de la animación

CSS = """
.st-key-consultas[data-busca-activa]::after { display: block; order: 4; grid-column: 2; flex: 1 1 100%; margin: .6rem 0 .4rem; padding: 1.4rem 1.2rem; border-radius: 16px;
  min-height: 7.5rem; white-space: pre-wrap; text-align: center; font-size: 1.1rem; font-weight: 700; color: #4a2a57; line-height: 1.5;
  background: linear-gradient(100deg, rgba(139,90,158,.08) 20%, rgba(139,90,158,.26) 50%, rgba(139,90,158,.08) 80%) 0 0 / 220% 100%;
  animation: busca-brillo 1.4s linear infinite, busca-pulso 1.6s ease-in-out infinite; content: __CONTENIDO__; }
@keyframes busca-brillo { from { background-position: 120% 0; } to { background-position: -120% 0; } }
@keyframes busca-pulso { 0%, 100% { opacity: .75; } 50% { opacity: 1; } }
@media (prefers-reduced-motion: reduce) { .st-key-consultas[data-busca-activa]::after, .busca-cartel { animation: none; } }
/* Escáner (pistola, Precios y consultas): un cartel dentro de la caja y se esconde el precio anterior */
.busca-cartel { margin: .4rem 0 .2rem; padding: 1rem 1rem; border-radius: 14px; min-height: 4.5rem; white-space: pre-wrap; text-align: center;
  font-size: 1.1rem; font-weight: 700; color: #4a2a57; line-height: 1.5; position: relative; z-index: 3;
  background: linear-gradient(100deg, rgba(139,90,158,.08) 20%, rgba(139,90,158,.26) 50%, rgba(139,90,158,.08) 80%) 0 0 / 220% 100%;
  animation: busca-brillo 1.4s linear infinite, busca-pulso 1.6s ease-in-out infinite; }
body:has(.busca-cartel) .st-key-verificador { display: none !important; }
"""

JS = r"""
(function () {
  var w = window.parent, d = w.document;
  if (w.__busqueda_animada) return;
  w.__busqueda_animada = true;
  var estilo = d.createElement('style'); estilo.id = 'busqueda-animada-css'; estilo.textContent = %(css)s; d.head.appendChild(estilo);
  var oculta = d.createElement('style'); oculta.id = 'busqueda-animada-oculta'; d.head.appendChild(oculta);  // lo de abajo del buscador (el número cambia, y nth-child no admite variables)
  var activo = false, vio = false, quieto = 0, desde = 0, tope = null, reloj = null;
  var estado = function () { var a = d.querySelector('[data-testid="stApp"]'); return a ? a.getAttribute('data-test-script-state') : null; };
  var caja = function () { return d.querySelector('.st-key-consultas'); };
  var terminar = function () {
    activo = false; clearInterval(reloj); clearTimeout(tope);
    var c = caja(); if (c) { c.removeAttribute('data-busca-activa'); c.removeAttribute('data-busca'); c.removeAttribute('data-nombre'); }
    oculta.textContent = '';
  };
  function empezar(texto) {
    var c = caja(), b = d.querySelector('.st-key-buscador');
    if (!c || !b || !texto || texto.trim().length < 2) return;
    var k = Array.prototype.findIndex.call(c.children, function (x) { return x.contains(b); });
    if (k < 0) return;
    terminar();
    activo = true; vio = false; quieto = 0; desde = Date.now();
    oculta.textContent = '.st-key-consultas[data-busca-activa] > :nth-child(n + ' + (k + 2) + ') { display: none !important; }';  // todo lo que está debajo de la fila del buscador
    c.setAttribute('data-busca', texto.trim());
    c.setAttribute('data-busca-activa', '1');
    tope = setTimeout(terminar, 60000);
    reloj = setInterval(function () {
      var cc = caja(); if (!cc) return terminar();
      var n = cc.querySelector('.busq-nombre');
      if (n && n.getAttribute('data-nombre') && %(mostrar)s) cc.setAttribute('data-nombre', n.getAttribute('data-nombre'));
      var s = estado();
      if (s === 'running') { vio = true; quieto = 0; return; }
      if (!vio) { if (Date.now() - desde > 2500) terminar(); return; }  // no hubo recarga (mismo texto): no queda trabado
      if (++quieto >= 2) terminar();  // 2 vueltas seguidas sin correr (~0,15 s): terminó de verdad
    }, 70);
  }
  // Escáner (pistola): el cartel va adentro de la caja de escanear; el precio anterior se esconde por CSS.
  var cartel = null, escaner = null;
  function poner_cartel(texto) {
    var h = d.querySelector('.st-key-pistola'); if (!h) return;
    if (!cartel) { cartel = d.createElement('div'); cartel.className = 'busca-cartel'; }
    var n = d.querySelector('.busq-nombre[data-nombre]'), nom = n ? n.getAttribute('data-nombre') : '';
    cartel.textContent = '🔎 Buscando ' + texto + (%(mostrar)s && nom ? '\n' + nom : '');
    if (!cartel.isConnected || cartel.parentNode !== h) h.appendChild(cartel);
  }
  function empezar_escaner(texto) {
    if (!texto || texto.trim().length < 2) return;
    terminar(); limpiar_nombres();
    activo = true; vio = false; quieto = 0; desde = Date.now(); escaner = texto.trim().slice(0, 60);
    poner_cartel(escaner);
    tope = setTimeout(terminar, 60000);
    reloj = setInterval(function () {
      poner_cartel(escaner);
      var s = estado();
      if (s === 'running') { vio = true; quieto = 0; return; }
      if (!vio) { if (Date.now() - desde > 2500) terminar(); return; }
      if (++quieto >= 2) terminar();
    }, 70);
  }
  function limpiar_nombres() { d.querySelectorAll('.busq-nombre').forEach(function (x) { x.setAttribute('data-nombre', ''); }); }
  var terminar_asistente = terminar;
  terminar = function () { terminar_asistente(); if (cartel && cartel.parentNode) cartel.parentNode.removeChild(cartel); escaner = null; };
  var de = function (e, sel) { return e.target && e.target.closest ? e.target.closest(sel) : null; };
  d.addEventListener('keydown', function (e) {
    if (e.key !== 'Enter' || !e.target) return;
    if (de(e, '.st-key-buscador')) return empezar(e.target.value || '');
    if (de(e, '.st-key-pistola')) empezar_escaner(e.target.value || '');
  }, true);
  d.addEventListener('click', function (e) {
    var b = de(e, '.st-key-buscador button');
    if (b) { var i = d.querySelector('.st-key-buscador input'); return empezar(i ? i.value : ''); }
    // botones de sugerencia: "¿Quisiste decir…?" y productos sugeridos (no los filtros ni los accesos: esos no cargan)
    var g = de(e, '[class*="st-key-sugerencia_"] button, [class*="st-key-corregida_"] button');
    if (g) return empezar((g.textContent || '').trim());
    var q = de(e, '[class*="st-key-sug_"] button, [class*="st-key-corr_"] button');
    if (q) empezar_escaner((q.textContent || '').trim());
  }, true);
  // Foto o código de barras sacado con la cámara (Asistente): arranca al elegir la foto.
  d.addEventListener('change', function (e) {
    if (!e.target || e.target.type !== 'file') return;
    if (de(e, '.st-key-foto_consulta')) empezar('tu foto');
    else if (de(e, '.st-key-escanear')) empezar('el código de barras');
  }, true);
})();
"""


def _css() -> str:
    contenido = ('"🔎 Buscando " attr(data-busca) "\\A" attr(data-nombre)' if MOSTRAR_LO_BUSCADO else '"🔎 Buscando…"')
    return CSS.replace("__CONTENIDO__", contenido)


def script_html() -> str:
    """Para components.html: instala el escuchador en la página de arriba (una sola vez)."""
    js = JS % {"css": json.dumps(_css()), "mostrar": "true" if MOSTRAR_LO_BUSCADO else "false"}
    return "<script>(function(){var p=window.parent;try{p.eval(%s)}catch(e){}})();</script>" % json.dumps(js)


def marca_nombre(pregunta: str) -> str:
    """Dato oculto con el nombre del producto cuando lo buscado es un código de barras o un ID de Zafiro."""
    nombre = ""
    q = re.sub(r"\s+", "", pregunta or "")
    if re.fullmatch(r"\d{6,14}", q):
        try:
            from lector import zafiro

            f = zafiro.ficha(q)
            nombre = f"{f['producto']} {f['presentacion']}".strip() if f else ""
        except Exception:  # pragma: no cover
            nombre = ""
    return f'<span class="busq-nombre" data-nombre="{html.escape(nombre, quote=True)}" hidden></span>'
