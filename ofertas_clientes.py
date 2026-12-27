"""Ofertas animadas en la pantalla de clientes (Edu, 27/12/2026).

Se alternan con el reloj: unos 20 s de reloj y 8 s de ofertas (2 ofertas de 4 s), siempre en el mismo lugar. Las ofertas salen
de las reales y vigentes (lector/ofertas_clientes.py: solo venta libre y perfumería, con el % real contra Zafiro).
Según el clima de Santiago (Open-Meteo, desde el navegador) se suman las que convienen con ese tiempo. Cuando alguien
escanea y sale el precio, el panel se esconde (el reloj y las ofertas ceden el lugar al precio).
"""

from __future__ import annotations

import json
from datetime import date

import streamlit as st
import streamlit.components.v1 as components

from lector import miniaturas, ofertas_clientes as oc

RELOJ_SEGUNDOS = 20
OFERTA_SEGUNDOS = 4  # por oferta
OFERTAS_POR_VUELTA = 2  # 2 × 4 s = 8 s de ofertas
CUANTAS = 12
ALTO = 175  # el mismo alto que el reloj: nada se corre al alternar
CLAVE = "ofertas_clientes"  # st.container(key=...)

EMOJI = {"Solares": "🧴", "Repelentes": "🦟", "Corporal": "🧴", "Limpieza facial": "🫧", "Cuidado facial": "✨",
         "Fragancias": "🌸", "Labios": "💄", "Ojos": "👁️", "Uñas": "💅", "Rostro (maquillaje)": "💄", "Capilares": "💇",
         "Higiene y bebé": "🧼", "Accesorios": "🛍️"}


def _con_foto(d: dict) -> dict:
    """Suma la foto SOLO si el código coincide exacto (no espera: si todavía no está, queda el dibujo del rubro)."""
    try:
        url, _ = miniaturas.foto_sin_esperar(d["codigo"], d["nombre"], "")
    except Exception:
        url = None
    d["emoji"] = EMOJI.get(d["rubro"], "🛍️")
    d["foto"] = url if url and url.startswith("http") else ""
    return d


@st.cache_data(ttl=300, show_spinner=False)
def _datos_json(dia: date, _listas: tuple, firma: tuple) -> str:
    """El JSON de lo que se muestra (cacheado 5 min). `firma` cambia si cambian los archivos."""
    hoy = dia
    tarjetas = oc.todas([list(x) for x in _listas], hoy)
    datos = {"cola": [_con_foto(d) for d in oc.seleccion(tarjetas, hoy, CUANTAS)],
             "clima": {k: [_con_foto(d) for d in v] for k, v in oc.por_clima(tarjetas).items()}}
    return json.dumps(datos, ensure_ascii=False)


def datos(listas: list[list], hoy: date, firma: tuple = ()) -> dict:
    return json.loads(_datos_json(hoy, tuple(tuple(x) for x in listas), firma))


def html_panel(datos_: dict) -> str:
    return (_HTML.replace("__DATOS__", json.dumps(datos_, ensure_ascii=False).replace("</", "<\\/"))
            .replace("__RELOJ__", str(RELOJ_SEGUNDOS)).replace("__OFERTA__", str(OFERTA_SEGUNDOS))
            .replace("__VUELTA__", str(OFERTAS_POR_VUELTA)).replace("__CLAVE__", CLAVE))


ESTILO = f"""<style>
.st-key-{CLAVE} {{ display: none; }}
</style>"""

# Selector que se suma a "esconder mientras se ve el precio" (seccion_precios._reloj_o_precio_cuerpo).
SELECTOR_ESCONDER = f".st-key-{CLAVE}"


def panel(listas: list[list], hoy: date, firma: tuple = ()) -> None:
    """Dibuja el panel (oculto hasta que le toca) en el lugar donde está. Sin ofertas, no dibuja nada."""
    try:
        d = datos(listas, hoy, firma)
    except Exception:
        return  # las ofertas no pueden tirar la pantalla de clientes
    if not d["cola"]:
        return
    st.markdown(ESTILO, unsafe_allow_html=True)
    with st.container(key=CLAVE):
        components.html(html_panel(d), height=ALTO)


_HTML = """<div id="raiz" style="font-family:Arial,Helvetica,sans-serif;height:175px;box-sizing:border-box;padding:3px">
<style>
*{box-sizing:border-box}body{margin:0}
#card{position:relative;height:100%;border-radius:18px;overflow:hidden;display:flex;gap:8px;align-items:center;padding:8px 10px;
 background:linear-gradient(135deg,#fff8e1,#ffe0e0);border:2px solid #e53935;box-shadow:0 2px 10px rgba(229,57,53,.25)}
#card.en{animation:entra .45s cubic-bezier(.2,1.4,.4,1)}
@keyframes entra{from{transform:translateX(40px) scale(.9);opacity:0}to{transform:none;opacity:1}}
#foto{flex:0 0 84px;height:84px;border-radius:14px;background:#fff;display:flex;align-items:center;justify-content:center;
 font-size:44px;overflow:hidden;border:1px solid #f0c8c8;animation:flota 2.4s ease-in-out infinite}
#foto img{max-width:100%;max-height:100%;object-fit:contain}
@keyframes flota{50%{transform:translateY(-4px) rotate(-2deg)}}
#txt{flex:1;min-width:0;line-height:1.1}
#tit{display:inline-block;font-size:12px;font-weight:900;color:#fff;background:#e53935;border-radius:10px;padding:2px 8px;
 animation:late 1s ease-in-out infinite;max-width:100%;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#tit.ult{background:#ef6c00}#tit.cli{background:#1e88e5}#tit.fec{background:#8e24aa}
@keyframes late{50%{transform:scale(1.07)}}
#nom{padding-right:46px;font-size:13px;font-weight:800;color:#37474f;margin-top:4px;max-height:2.2em;overflow:hidden}
#ant{font-size:12px;color:#78909c;text-decoration:line-through;margin-top:2px}
#fin{font-size:27px;font-weight:900;color:#c62828;letter-spacing:.5px;animation:pop .6s ease-out}
@keyframes pop{from{transform:scale(.6);opacity:0}to{transform:none;opacity:1}}
#aho{font-size:12px;font-weight:800;color:#2e7d32}
#hasta{font-size:11px;color:#546e7a;font-weight:700}
#pct{position:absolute;right:6px;top:4px;width:52px;height:52px;border-radius:50%;background:#e53935;color:#fff;font-weight:900;
 font-size:17px;display:flex;align-items:center;justify-content:center;transform:rotate(12deg);border:3px dashed #fff;
 box-shadow:0 0 0 2px #e53935;animation:bambola 1.4s ease-in-out infinite}
@keyframes bambola{0%,100%{transform:rotate(12deg) scale(1)}50%{transform:rotate(-8deg) scale(1.12)}}
.chispa{position:absolute;font-size:14px;animation:chispa 1.8s ease-in-out infinite;pointer-events:none}
@keyframes chispa{0%,100%{opacity:0;transform:scale(.4)}50%{opacity:1;transform:scale(1.2) rotate(20deg)}}
</style>
<div id="card"><div id="foto"></div>
<div id="txt"><div id="tit"></div><div id="nom"></div><div id="ant"></div><div id="fin"></div><div id="aho"></div><div id="hasta"></div></div>
<div id="pct"></div>
<span class="chispa" style="left:6px;top:4px">✨</span><span class="chispa" style="left:44%;bottom:3px;animation-delay:.7s">✨</span>
<span class="chispa" style="right:70px;top:60%;animation-delay:1.1s">⭐</span></div></div>
<script>
const D = __DATOS__;
const RELOJ_MS = __RELOJ__ * 1000, OFERTA_MS = __OFERTA__ * 1000, VUELTA = __VUELTA__, CLAVE = '__CLAVE__';
const $ = id => document.getElementById(id);
function pesos(n){ return '$ ' + Math.round(n).toLocaleString('es-AR'); }
function cartel(o){
  $('foto').innerHTML = '';
  if (o.foto) { const im = new Image(); im.onerror = () => { $('foto').textContent = o.emoji; }; im.src = o.foto; $('foto').appendChild(im); }
  else $('foto').textContent = o.emoji;
  const t = $('tit'); t.textContent = o.titulo; t.className = o.tipo === 'ultimos' ? 'ult' : o.tipo === 'clima' ? 'cli' : o.tipo === 'fecha' ? 'fec' : '';
  $('nom').textContent = (o.nombre + ' ' + (o.pres || '')).trim();
  $('ant').textContent = 'Antes ' + pesos(o.regular);
  $('fin').textContent = pesos(o.final);
  $('aho').textContent = 'Ahorrás ' + pesos(o.ahorro);
  $('hasta').textContent = o.hasta ? 'Hasta el ' + o.hasta : '';
  $('pct').textContent = '-' + o.pct + '%';
  const c = $('card'); c.classList.remove('en'); void c.offsetWidth; c.classList.add('en');
  const f = $('fin'); f.style.animation = 'none'; void f.offsetWidth; f.style.animation = '';
}
// Clima de Santiago del Estero (Open-Meteo, sin clave). Si no baja, solo se usan las demás ofertas.
let clima = null;
function traerClima(){
  fetch('https://api.open-meteo.com/v1/forecast?latitude=-27.7951&longitude=-64.2615&current=temperature_2m,weather_code&timezone=America%2FArgentina%2FBuenos_Aires')
    .then(r => r.json()).then(j => { clima = {t: j.current.temperature_2m, c: j.current.weather_code}; }).catch(() => {});
}
traerClima(); setInterval(traerClima, 600000);
function colaAhora(){
  let cola = D.cola.slice(), extra = [];
  if (clima) {
    const lluvia = (clima.c >= 51 && clima.c <= 67) || clima.c >= 80;
    const nombre = lluvia ? 'lluvia' : clima.t >= 30 ? 'calor' : clima.t <= 12 ? 'frio' : '';
    const titulo = lluvia ? 'Días de lluvia ☔' : clima.t >= 30 ? 'Con ' + Math.round(clima.t) + '° hay que cuidarse ☀️' : 'Con este frío ❄️';
    if (nombre && D.clima[nombre]) extra = D.clima[nombre].map(o => Object.assign({}, o, {tipo: 'clima', titulo: titulo}));
  }
  // Primero las del clima y las últimas, mezcladas con el resto (cada vuelta pasa a las que siguen).
  const todas = [], vistos = new Set();
  const a = extra.slice(), b = cola.slice();
  while (a.length || b.length) { [a.shift(), b.shift()].forEach(o => { if (o && !vistos.has(o.codigo)) { vistos.add(o.codigo); todas.push(o); } }); }
  return todas;
}
let puesto = 0;
function padre(){ try { return window.parent.document; } catch (e) { return null; } }
function ocupado(p){ return !!p.querySelector('.st-key-verificador, .st-key-experiencia'); }  // se ve un precio o la encuesta
function mostrarOfertas(p, reloj, mio, n){
  const cola = colaAhora();
  if (!cola.length || ocupado(p) || !reloj) return pausa();
  reloj.style.display = 'none'; mio.style.display = 'block';
  cartel(cola[puesto++ % cola.length]);
  if (n + 1 < VUELTA) setTimeout(() => mostrarOfertas(p, reloj, mio, n + 1), OFERTA_MS);
  else setTimeout(() => { reloj.style.display = ''; mio.style.display = ''; pausa(); }, OFERTA_MS);
}
function pausa(){ setTimeout(() => {
  const p = padre(); if (!p) return;
  const reloj = p.querySelector('.st-key-reloj_clientes'), mio = p.querySelector('.st-key-' + CLAVE);
  if (!mio || !reloj) return pausa();
  mostrarOfertas(p, reloj, mio, 0);
}, RELOJ_MS); }
// Mientras no sea su turno, el contenedor queda oculto (css) y el reloj a la vista.
pausa();
</script>"""
