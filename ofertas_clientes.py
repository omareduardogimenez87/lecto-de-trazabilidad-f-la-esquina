"""Ofertas animadas en la pantalla de clientes (Edu, 27/12/2026).

Se alternan con el reloj: unos 20 s de reloj y 8 s de ofertas (2 ofertas de 4 s), siempre en el mismo lugar. Las ofertas salen
de las reales y vigentes (lector/ofertas_clientes.py: solo venta libre y perfumería, con el % real contra Zafiro).
Según el clima de Santiago (Open-Meteo, desde el navegador) se suman las que convienen con ese tiempo. Cuando alguien
escanea y sale el precio, el panel se esconde (el reloj y las ofertas ceden el lugar al precio).
"""

from __future__ import annotations

import json
from datetime import date
from functools import lru_cache

import streamlit as st
import streamlit.components.v1 as components

from lector import miniaturas, ofertas_clientes as oc

RELOJ_SEGUNDOS = 20
OFERTA_SEGUNDOS = 4  # por oferta
OFERTAS_POR_VUELTA = 2  # 2 × 4 s = 8 s de ofertas
CUANTAS = 12
ALTO = 175  # el mismo alto que el reloj: nada se corre al alternar
ALTO_EQUIPO = 222  # en el recuadro del Asistente el reloj mide 166 × 222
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


QR_SEGUNDOS = 12  # el QR queda quieto y visible al menos esto
QR_CADA = 3  # una vuelta de cada 3 es de QR (las otras dos, 2 ofertas cada una): sale cada 4 ofertas, no una por medio
URL_WEB = "https://farmacialaesquina.com.ar/"  # la misma de contactos_ui.URL_WEB


def _qr_svg(url: str) -> str:
    import segno
    import re
    svg = segno.make(url, error="m").svg_inline(scale=5, border=2, dark="#000", light="#fff")
    # Sin viewBox el dibujo no se achica con el cuadro y se corta: se le pone para que escale entero.
    return re.sub(r'<svg width="(\d+)" height="(\d+)"', r'<svg viewBox="0 0 \1 \2" shape-rendering="crispEdges"', svg, count=1)


@lru_cache(maxsize=1)
def carteles_qr() -> list[dict]:
    """Los dos carteles de QR del cliente (Edu, 27/12): la web de La Esquina y los pedidos por WhatsApp (el número y el link
    de ventas online que la app ya usa en el QR del reloj: lector/ticket_whatsapp)."""
    from lector import ticket_whatsapp
    return [{"id": "web", "titulo": "Mirá todo en nuestra web 🛒", "linea": "farmacialaesquina.com.ar",
             "pie": "Escaneá con tu celular", "color": "#1565c0", "emoji": "💻", "svg": _qr_svg(URL_WEB)},
            {"id": "wa", "titulo": "Pedí por WhatsApp 📲", "linea": ticket_whatsapp.NUMERO_VISTO,
             "pie": "Escaneá y escribinos", "color": "#1a7f3c", "emoji": "💬", "svg": _qr_svg(ticket_whatsapp.URL)}]


def datos(listas: list[list], hoy: date, firma: tuple = ()) -> dict:
    return json.loads(_datos_json(hoy, tuple(tuple(x) for x in listas), firma))


def html_panel(datos_: dict, modo: str = "clientes") -> str:
    return (_HTML.replace("__MODO__", modo).replace("__DATOS__", json.dumps(datos_, ensure_ascii=False).replace("</", "<\\/"))
            .replace("__RELOJ__", str(RELOJ_SEGUNDOS)).replace("__OFERTA__", str(OFERTA_SEGUNDOS))
            .replace("__VUELTA__", str(OFERTAS_POR_VUELTA)).replace("__QRMS__", str(QR_SEGUNDOS * 1000)).replace("__QRCADA__", str(QR_CADA)).replace("__CLAVE__", CLAVE))


ESTILO = f"""<style>
.st-key-{CLAVE} {{ display: none; }}
/* En el recuadro del Asistente (Precios Salón/Repo) ocupa el lugar del reloj: 166 px de ancho, como él. */
.st-key-consultas.st-key-consultas > :has(> .st-key-{CLAVE}) {{ flex: 0 0 auto; width: auto !important; }}
.st-key-consultas .st-key-{CLAVE} iframe {{ width: 166px !important; height: {ALTO_EQUIPO}px !important; }}
@media (min-width: 900px) {{ .st-key-consultas.st-key-consultas > :has(> .st-key-{CLAVE}) {{ grid-column: 1 !important; grid-row: 1 / span 4 !important; }} }}
</style>"""

# Selector que se suma a "esconder mientras se ve el precio" (seccion_precios._reloj_o_precio_cuerpo).
SELECTOR_ESCONDER = f".st-key-{CLAVE}"


def _sin_cartel(d: dict, impresos) -> dict:
    """Perfumeras (Precios Salón/Repo): marca "🖨 Sin cartel" las que nadie imprimió desde que empezó la oferta y las pone
    primero. `impresos` = registro de carteles impresos (columnas fecha, codigo)."""
    from lector.ofertas import solo_digitos
    import pandas as pd
    hechos: dict[str, pd.Timestamp] = {}
    try:
        cuando = pd.to_datetime(impresos["fecha"].astype(str), format="%d/%m/%Y %H:%M:%S", errors="coerce")
        for c, f in zip(impresos["codigo"], cuando):
            c = solo_digitos(str(c or "")).lstrip("0")
            if c and not pd.isna(f) and (c not in hechos or f > hechos[c]):
                hechos[c] = f
    except Exception:
        hechos = {}

    def marcar(o: dict) -> dict:
        desde = pd.Timestamp(o["desde"]) - pd.Timedelta(days=1) if o.get("desde") else None  # la tanda se imprime el día anterior
        f = hechos.get(solo_digitos(o["codigo"]).lstrip("0"))
        o = dict(o)
        o["sin_cartel"] = f is None or (desde is not None and f < desde)
        return o

    cola = [marcar(o) for o in d["cola"]]
    cola.sort(key=lambda o: not o["sin_cartel"])  # estable: los que faltan primero, el resto en su orden
    return {**d, "cola": cola, "clima": {k: [marcar(o) for o in v] for k, v in d["clima"].items()}}


def panel(listas: list[list], hoy: date, firma: tuple = (), modo: str = "clientes", impresos=None) -> None:
    """Dibuja el panel (oculto hasta que le toca) en el lugar donde está. Sin ofertas, no dibuja nada.
    modo "clientes": solo mirar. Modo "equipo" (Precios Salón/Repo): se toca y entra a la lista de carteles."""
    try:
        d = dict(datos(listas, hoy, firma))
        d["qr"] = carteles_qr() if modo == "clientes" else []
        if modo == "equipo" and impresos is not None:
            d = _sin_cartel(d, impresos)
    except Exception:
        return  # las ofertas no pueden tirar la pantalla de clientes
    if not d["cola"]:
        return
    st.markdown(ESTILO, unsafe_allow_html=True)
    with st.container(key=CLAVE):
        components.html(html_panel(d, modo), height=ALTO_EQUIPO if modo == "equipo" else ALTO)


_HTML = """<div id="raiz" class="__MODO__" style="font-family:Arial,Helvetica,sans-serif;height:100vh;box-sizing:border-box;padding:3px">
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
#nom{padding-right:46px;font-size:13px;font-weight:800;color:#37474f;margin-top:4px;max-height:3.4em;overflow:hidden}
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
#sc{display:none;position:absolute;left:10px;bottom:6px;background:#fff3cd;color:#8a5a00;border:1px solid #ffc107;border-radius:10px;
 font-size:11px;font-weight:900;padding:1px 7px}
#imp{display:none;font-size:11px;font-weight:900;color:#1565c0}
.equipo #card{cursor:pointer}.equipo #imp{display:block}
#qr{display:none;position:absolute;inset:0;background:#fff;align-items:center;gap:6px;padding:4px 6px;z-index:3;animation:pop .4s ease-out}
#qr .cuadro{flex:0 0 140px;height:140px;border:3px solid var(--c);border-radius:12px;padding:3px;background:#fff}
#qr svg{width:100%;height:100%;display:block}
#qr .tt{flex:1;min-width:0;text-align:center;line-height:1.15}
#qr .t1{font-size:14px;font-weight:900;color:var(--c)}#qr .t2{font-size:11px;font-weight:800;color:#37474f;margin-top:3px;word-break:break-all}
#qr .t3{font-size:11px;font-weight:700;color:#546e7a;margin-top:4px}#qr .em{font-size:22px;animation:late 1s ease-in-out infinite}
#ok{display:none;position:absolute;inset:0;background:rgba(46,125,50,.93);color:#fff;font-size:18px;font-weight:900;text-align:center;
 align-items:center;justify-content:center;padding:10px;line-height:1.2;animation:pop .3s ease-out}
@media (max-width:220px){
 #card{flex-direction:column;align-items:stretch;gap:3px;padding:7px 8px 6px}
 #foto{flex:0 0 58px;height:58px;width:100%;font-size:32px;animation:none}
 #pct{width:42px;height:42px;font-size:14px;right:4px;top:4px}
 #nom{padding-right:0;font-size:11.5px;max-height:2.3em;margin-top:2px}
 #fin{font-size:23px}#ant,#aho,#hasta{font-size:11px}
 #tit{font-size:11px;max-width:100px}
 #sc{left:10px;right:auto;top:44px;bottom:auto;font-size:10px}
}
</style>
<div id="card"><div id="ok"></div><div id="qr"></div><div id="foto"></div>
<div id="txt"><div id="tit"></div><div id="nom"></div><div id="ant"></div><div id="fin"></div><div id="aho"></div><div id="hasta"></div><div id="imp">👆 Tocá y se imprime</div></div>
<div id="pct"></div><div id="sc">🖨 Sin cartel</div>
<span class="chispa" style="left:6px;top:4px">✨</span><span class="chispa" style="left:44%;bottom:3px;animation-delay:.7s">✨</span>
<span class="chispa" style="right:70px;top:60%;animation-delay:1.1s">⭐</span></div></div>
<script>
const D = __DATOS__;
const MODO = '__MODO__', RELOJ_MS = __RELOJ__ * 1000, OFERTA_MS = (MODO === 'equipo' ? 6 : __OFERTA__) * 1000, VUELTA = __VUELTA__, CLAVE = '__CLAVE__';
let actual = null, encima = false, vuelta = 0, qrN = 0;
const QR_MS = __QRMS__, QR_CADA = __QRCADA__;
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
  actual = o; $('sc').style.display = (MODO === 'equipo' && o.sin_cartel) ? 'block' : 'none'; $('ok').style.display = 'none';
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
    const nombre = lluvia ? 'lluvia' : clima.t >= 30 ? 'calor' : clima.t < 10 ? 'frio' : '';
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
// Precios Salón/Repo: tocar la oferta la suma a la lista para imprimir (como si se escaneara). El foco vuelve al escáner.
$('card').addEventListener('mouseenter', () => { encima = true; });
$('card').addEventListener('mouseleave', () => { encima = false; });
function padre(){ try { return window.parent.document; } catch (e) { return null; } }
const ESCANER = '.st-key-pistola input, [class*="st-key-pistola_"] input';
function enviarCodigo(inp, codigo){
  const set = Object.getOwnPropertyDescriptor(window.parent.HTMLInputElement.prototype, 'value').set;
  set.call(inp, codigo); inp.dispatchEvent(new window.parent.Event('input', {bubbles: true}));
  inp.dispatchEvent(new window.parent.KeyboardEvent('keydown', {key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true}));
  $('ok').innerHTML = '✔ Sumado a la lista<br>para imprimir'; $('ok').style.display = 'flex';
  setTimeout(() => { $('ok').style.display = 'none'; try { inp.focus(); } catch (e) {} }, 1200);
}
$('card').addEventListener('click', () => {
  if (MODO !== 'equipo' || !actual) return;
  const p = padre(); if (!p) return;
  const codigo = actual.codigo; let inp = p.querySelector(ESCANER);
  if (inp) return enviarCodigo(inp, codigo);
  // Gestión de Precios cerrada: se abre sola y, cuando aparece el escáner, se suma (hasta 4 s).
  const cab = [...p.querySelectorAll('summary, [data-testid="stExpander"] summary, button, div[role="button"]')].find(e => /Gesti[oó]n de Precios/.test(e.textContent || ''));
  if (cab) cab.click();
  $('ok').innerHTML = 'Abriendo la lista…'; $('ok').style.display = 'flex';
  let n = 0; const t = setInterval(() => { inp = p.querySelector(ESCANER); if (inp || ++n > 16) { clearInterval(t); $('ok').style.display = 'none'; if (inp) enviarCodigo(inp, codigo); } }, 250);
});
function ocupado(p){ return !!p.querySelector('.st-key-verificador, .st-key-reloj_visible.grande'); }  // se ve un precio o la encuesta
function mostrarQR(p, reloj, mio){
  const q = D.qr[qrN++ % D.qr.length];
  const el = $('qr'); el.style.setProperty('--c', q.color);
  el.innerHTML = '<div class="cuadro">' + q.svg + '</div><div class="tt"><div class="em">' + q.emoji + '</div><div class="t1">' + q.titulo +
    '</div><div class="t2">' + q.linea + '</div><div class="t3">' + q.pie + '</div></div>';
  el.style.display = 'flex'; reloj.style.display = 'none'; mio.style.display = 'block';
  setTimeout(() => { el.style.display = 'none'; reloj.style.display = ''; mio.style.display = ''; pausa(); }, QR_MS);
}
function mostrarOfertas(p, reloj, mio, n){
  const cola = colaAhora();
  if (!cola.length || ocupado(p) || !reloj) return pausa();
  if (n === 0 && MODO === 'clientes' && D.qr && D.qr.length && (vuelta++ % QR_CADA) === QR_CADA - 1) return mostrarQR(p, reloj, mio);
  reloj.style.display = 'none'; mio.style.display = 'block';
  cartel(cola[puesto++ % cola.length]);
  const siguiente = () => {
    if (encima) return setTimeout(siguiente, 800);  // con el mouse encima no se va
    if (n + 1 < VUELTA) mostrarOfertas(p, reloj, mio, n + 1);
    else { reloj.style.display = ''; mio.style.display = ''; pausa(); }
  };
  setTimeout(siguiente, OFERTA_MS);
}
function pausa(){ setTimeout(() => {
  const p = padre(); if (!p) return;
  const reloj = MODO === 'equipo' ? p.querySelector('.st-key-consultas .st-key-reloj_visible') : p.querySelector('.st-key-reloj_clientes'), mio = p.querySelector('.st-key-' + CLAVE);
  if (!mio || !reloj) return pausa();
  mostrarOfertas(p, reloj, mio, 0);
}, RELOJ_MS); }
// Mientras no sea su turno, el contenedor queda oculto (css) y el reloj a la vista.
pausa();
</script>"""
