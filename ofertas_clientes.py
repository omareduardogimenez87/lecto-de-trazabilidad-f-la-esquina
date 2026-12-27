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
CUANTAS = 40  # el grupo de ofertas que viaja a la pantalla; salen primero las que tienen foto real
ALTO = 241  # el mismo alto que el reloj con clima (PR 338): nada se corre al alternar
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


@st.cache_data(ttl=120, show_spinner=False)
def _datos_json(dia: date, _listas: tuple, firma: tuple) -> str:
    """El JSON de lo que se muestra (cacheado 5 min). `firma` cambia si cambian los archivos."""
    hoy = dia
    tarjetas = oc.todas([list(x) for x in _listas], hoy)
    cola = [_con_foto(d) for d in oc.seleccion(tarjetas, hoy, CUANTAS)]
    cola.sort(key=lambda d: not d["foto"])  # estable: primero las que tienen foto real (llaman más la atención), el resto después
    clima = {k: [_con_foto(d) for d in v] for k, v in oc.por_clima(tarjetas).items()}
    for k, v in clima.items():
        if k != "frio":  # con frío el orden es el pedido por Edu: antigripales, pañuelos, cremas de manos y labiales
            v.sort(key=lambda d: not d["foto"])
    datos = {"cola": cola, "clima": clima}
    return json.dumps(datos, ensure_ascii=False)


# Textos aprobados por Edu (27/12). Se cambian SOLO acá (las farmacéuticas pueden corregir la primera).
FRASE_VENTA_LIBRE = "Ante cualquier duda, consultá a la farmacéutica"  # en las ofertas de medicamentos de venta libre
FRASE_ESCANEAR = "Escaneá tu producto y mirá el precio"  # abajo de la oferta grande de Clientes
GRANDE_SEGUNDOS = 180  # sin uso durante 3 minutos: una oferta grande a todo el ancho (solo Clientes)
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
            .replace("__GRANDE__", str(GRANDE_SEGUNDOS)).replace("__RELOJ__", str(RELOJ_SEGUNDOS)).replace("__OFERTA__", str(OFERTA_SEGUNDOS))
            .replace("__VUELTA__", str(OFERTAS_POR_VUELTA)).replace("__QRMS__", str(QR_SEGUNDOS * 1000)).replace("__QRCADA__", str(QR_CADA)).replace("__CLAVE__", CLAVE))


ESTILO = f"""<style>
.st-key-{CLAVE} {{ display: none; }}
/* En el recuadro del Asistente (Precios Salón/Repo) ocupa el lugar del reloj: 166 px de ancho, como él. */
.st-key-consultas.st-key-consultas > :has(> .st-key-{CLAVE}) {{ display: contents; }}  /* la caja de la oferta es un lugar más de la fila: reloj, QR... */
.st-key-consultas .st-key-{CLAVE} {{ flex: 0 0 166px; width: 166px; }}
.st-key-consultas .st-key-{CLAVE} iframe {{ width: 166px !important; height: {ALTO_EQUIPO}px !important; }}
@media (min-width: 900px) {{ .st-key-consultas .st-key-{CLAVE} {{ grid-column: 1 !important; grid-row: 1 / span 4 !important; }} }}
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


def panel(listas: list[list], hoy: date, firma: tuple = (), modo: str = "clientes", impresos=None, imprime: bool = True) -> None:
    """Dibuja el panel (oculto hasta que le toca) en el lugar donde está. Sin ofertas, no dibuja nada.
    modo "clientes": solo mirar. Modo "equipo" (Precios Salón/Repo): se toca y entra a la lista de carteles."""
    try:
        d = dict(datos(listas, hoy, firma))
        d["qr"] = carteles_qr() if modo == "clientes" else []
        d["faltante"] = modo == "equipo"
        d["imprime"] = modo == "equipo" and imprime  # sumar a la lista / imprimir: solo donde el link ya deja imprimir carteles
        d["frases"] = {"vl": FRASE_VENTA_LIBRE, "esc": FRASE_ESCANEAR}
        if modo == "equipo" and impresos is not None:
            d = _sin_cartel(d, impresos)
    except Exception:
        return  # las ofertas no pueden tirar la pantalla de clientes
    if not d["cola"]:
        return
    st.markdown(ESTILO, unsafe_allow_html=True)
    with st.container(key=CLAVE):
        components.html(html_panel(d, modo), height=ALTO_EQUIPO if modo == "equipo" else ALTO)
    if modo == "equipo":
        _entrada_faltante()


def _al_avisar_faltante() -> None:
    """La ficha escribe "código|nombre|hora" acá: se abre el chat con Germán con el producto ya cargado (PR 336)."""
    texto = st.session_state.get("ofertas_faltante", "")
    st.session_state["ofertas_faltante"] = ""
    partes = str(texto).split("|")
    if len(partes) >= 2 and partes[0]:
        import chat_german
        if not st.session_state.get("chat_g_persona"):
            st.toast("El chat con Germán todavía no está listo: probá de nuevo en un momento.")
            return
        chat_german._avisar(partes[1] or partes[0], partes[0], "")


def _entrada_faltante() -> None:
    """Caja escondida (fuera de pantalla) que usa la ficha para "Avisar faltante"; no se ve ni se usa a mano."""
    st.markdown("<style>.st-key-ofertas_faltante_caja { position: absolute; left: -9999px; width: 1px; height: 1px; overflow: hidden; }</style>",
                unsafe_allow_html=True)
    with st.container(key="ofertas_faltante_caja"):
        st.text_input("faltante", key="ofertas_faltante", on_change=_al_avisar_faltante, label_visibility="collapsed")


_HTML = """<div id="raiz" class="__MODO__" style="font-family:Arial,Helvetica,sans-serif;height:100vh;box-sizing:border-box;padding:3px">
<style>
*{box-sizing:border-box}body{margin:0}
/* Sin rebotes ni parpadeos (Edu, 27/12): lo único que se mueve es un cambio suave de aparecer y desaparecer. */
#card{position:relative;height:100%;border-radius:16px;overflow:hidden;display:flex;gap:8px;align-items:center;padding:8px 10px;
 background:linear-gradient(135deg,#fff8e1,#ffe9e9);border:2px solid #e53935;transition:opacity .5s ease}
#card.fuera{opacity:0}
#foto{flex:0 0 84px;height:84px;border-radius:12px;background:#fff;display:flex;align-items:center;justify-content:center;font-size:44px;overflow:hidden;border:1px solid #f0c8c8}
#foto img{max-width:100%;max-height:100%;object-fit:contain}
#txt{flex:1;min-width:0;line-height:1.1}
#tit{display:inline-block;font-size:12px;font-weight:900;color:#fff;background:#e53935;border-radius:10px;padding:2px 8px;max-width:100%;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
#tit.ult{background:#ef6c00}#tit.cli{background:#1e88e5}#tit.fec{background:#8e24aa}
#nom{padding-right:46px;font-size:13px;font-weight:800;color:#37474f;margin-top:4px;max-height:3.4em;overflow:hidden}
#ant{font-size:12px;color:#78909c;text-decoration:line-through;margin-top:2px}
#fin{font-size:27px;font-weight:900;color:#c62828;letter-spacing:.5px}
#aho{font-size:12px;font-weight:800;color:#2e7d32}
#hasta{font-size:11px;color:#546e7a;font-weight:700}
#dud{font-size:10px;line-height:1.2;color:#455a64;font-weight:600;margin-top:2px}
#pct{position:absolute;right:6px;top:4px;width:50px;height:50px;border-radius:50%;background:#e53935;color:#fff;font-weight:900;font-size:16px;display:flex;align-items:center;justify-content:center;border:3px solid #fff;box-shadow:0 0 0 2px #e53935}
.flecha{position:absolute;bottom:3px;width:22px;height:22px;border-radius:50%;border:0;background:rgba(0,0,0,.08);color:#455a64;font-size:14px;line-height:20px;padding:0;cursor:pointer;opacity:.55}
.flecha:hover{opacity:1}#f1{right:30px}#f2{right:5px}
#sc{display:none;position:absolute;left:10px;bottom:6px;background:#fff3cd;color:#8a5a00;border:1px solid #ffc107;border-radius:10px;font-size:11px;font-weight:900;padding:1px 7px}
#imp{display:none;font-size:11px;font-weight:800;color:#546e7a}
#card{cursor:pointer}.equipo #imp{display:block}
#qr{display:none;position:absolute;inset:0;background:#fff;align-items:center;gap:6px;padding:4px 6px;z-index:3}
#qr .cuadro{flex:0 0 140px;height:140px;border:3px solid var(--c);border-radius:12px;padding:3px;background:#fff}
#qr svg{width:100%;height:100%;display:block}
#qr .tt{flex:1;min-width:0;text-align:center;line-height:1.15}
#qr .t1{font-size:14px;font-weight:900;color:var(--c)}#qr .t2{font-size:11px;font-weight:800;color:#37474f;margin-top:3px;word-break:break-all}
#qr .t3{font-size:11px;font-weight:700;color:#546e7a;margin-top:4px}#qr .em{font-size:22px}
#ok{display:none;position:absolute;inset:0;background:rgba(46,125,50,.93);color:#fff;font-size:16px;font-weight:900;text-align:center;align-items:center;justify-content:center;padding:10px;line-height:1.2;z-index:4}
/* Precios Salón/Repo: más discreto que Clientes (sin colores fuertes ni sellos). */
.equipo #card{background:#fff;border:1px solid #b0bec5;border-radius:12px}
.equipo #tit,.equipo #tit.ult,.equipo #tit.cli,.equipo #tit.fec{background:#e3eef0;color:#37474f;font-weight:800}
.equipo #fin{color:#b71c1c}.equipo #pct{background:#546e7a;box-shadow:0 0 0 2px #546e7a;border-color:#f6fafb;width:40px;height:40px;font-size:13px}
.equipo #aho{color:#2e7d32}.equipo #foto{border-color:#e0e6e8}
@media (max-width:220px){
 #card{flex-direction:column;align-items:stretch;gap:3px;padding:7px 8px 6px}
 #foto{flex:0 0 58px;height:58px;width:100%;font-size:32px}
 #pct{width:38px;height:38px;font-size:12px;right:4px;top:4px}
 #nom{padding-right:0;font-size:11.5px;max-height:2.3em;margin-top:2px}
 #fin{font-size:23px}#ant,#aho,#hasta{font-size:11px}
 #tit{font-size:11px;max-width:100px}
 #sc{left:10px;right:auto;top:44px;bottom:auto;font-size:10px}
}
</style>
<div id="card" class="fuera"><div id="ok"></div><div id="qr"></div><div id="foto"></div>
<div id="txt"><div id="tit"></div><div id="nom"></div><div id="ant"></div><div id="fin"></div><div id="aho"></div><div id="hasta"></div><div id="dud"></div><div id="imp">Tocá para ver la ficha</div></div>
<div id="pct"></div><div id="sc">Sin cartel</div>
<button id="f1" class="flecha" type="button" aria-label="Oferta anterior">&#8249;</button><button id="f2" class="flecha" type="button" aria-label="Oferta siguiente">&#8250;</button></div></div>
<script>
const D = __DATOS__;
const MODO = '__MODO__', RELOJ_MS = __RELOJ__ * 1000, OFERTA_MS = (MODO === 'equipo' ? 6 : __OFERTA__) * 1000, VUELTA = __VUELTA__, CLAVE = '__CLAVE__';
const QR_MS = __QRMS__, QR_CADA = __QRCADA__, FICHA_MS = 30000, ESCANER = '.st-key-pistola input, [class*="st-key-pistola_"] input';
const $ = id => document.getElementById(id);
let timer = null, estado = 'reloj', puesto = 0, vuelta = 0, qrN = 0, restantes = 0, hist = [], pos = -1, encima = false, ultimaTecla = 0, ficha = null, fichaT = null;
function pesos(n){ return '$ ' + Math.round(n).toLocaleString('es-AR'); }
function padre(){ try { return window.parent.document; } catch (e) { return null; } }
function programar(ms, fn){ clearTimeout(timer); timer = setTimeout(fn, ms); }
function lugares(){
  const p = padre(); if (!p) return null;
  const reloj = MODO === 'equipo' ? p.querySelector('.st-key-consultas .st-key-reloj_visible') : p.querySelector('.st-key-reloj_clientes');
  const mio = p.querySelector('.st-key-' + CLAVE);
  // El lugar del QR: el ícono con su rótulo (en Clientes, su columna; en Precios, su casilla del recuadro del Asistente).
  const ic = p.querySelector(MODO === 'equipo' ? '.st-key-consultas .st-key-icono_qr' : '.st-key-icono_qr');
  const qr = ic ? (MODO === 'equipo' ? ic.parentElement : (ic.closest('[data-testid="stColumn"]') || ic)) : null;
  return (reloj && mio) ? {p, reloj, mio, qr} : null;
}
// Dónde se mira: la oferta alterna entre el lugar del reloj y el lugar del QR, así siempre queda uno de los dos a la vista.
let lado = 'reloj', alterna = 0, ptr = {x: -1, y: -1, t: 0};
function qrOcupado(L){
  if (!L.qr) return true;
  const p = L.p;
  if (p.querySelector('[data-testid="stPopoverBody"], [data-baseweb="popover"], [role="dialog"]')) return true;  // el desplegable está abierto
  if (L.qr.contains(p.activeElement)) return true;                                                                   // lo tocaron y sigue con el foco
  if (L.qr.matches(':hover')) return true;
  const rr = L.reloj.getBoundingClientRect(), q = L.qr.getBoundingClientRect();
  if (rr.height > 0 && (Math.abs(q.top - rr.top) > 80 || (q.left < rr.right && q.right > rr.left))) return true;       // en pantallas angostas el QR queda debajo del reloj: no hay lugar al lado
  const r = L.qr.getBoundingClientRect(), m = 40;                                                                    // el dedo o el mouse anduvo por ahí hace poco
  if (Date.now() - ptr.t < 12000 && ptr.x > r.left - m && ptr.x < r.right + m && ptr.y > r.top - m && ptr.y < r.bottom + m) return true;
  return false;
}
function ocupado(){
  const L = lugares(); if (!L) return true;
  if (L.p.querySelector('.st-key-verificador, .st-key-reloj_visible.grande')) return true;  // se ve un precio, o el QR grande
  if (L.p.querySelector('.st-key-encuesta, .st-key-gracias')) return true;                   // encuesta a medio completar o agradecimiento
  if (Date.now() - ultimaTecla < 8000) return true;                                          // alguien escribe o escanea
  const a = L.p.activeElement; if (a && a.tagName === 'INPUT' && a.value) return true;
  return false;
}
// Cambio suave: la oferta aparece y desaparece con un fundido; el reloj vuelve igual.
function soltar(L){
  L.mio.style.cssText = ''; const f = L.mio.querySelector('iframe'); if (f) { f.style.removeProperty('width'); f.style.removeProperty('height'); }
  L.reloj.style.display = ''; if (L.qr) L.qr.style.visibility = '';
}
function ver(oferta, donde){
  const L = lugares(); if (!L) return;
  const c = $('card');
  if (oferta) {
    soltar(L);
    if (donde === 'qr' && L.qr) {
      // Sale del flujo (position: fixed) justo arriba del ícono del QR, con el alto del reloj: nada de la pantalla se mueve.
      const rr = L.reloj.getBoundingClientRect(), qq = L.qr.getBoundingClientRect(), w = MODO === 'equipo' ? 166 : qq.width;
      Object.assign(L.mio.style, {display: 'block', position: 'fixed', left: (qq.left + qq.width / 2 - w / 2) + 'px', top: rr.top + 'px', width: w + 'px', height: rr.height + 'px', zIndex: '50'});
      const f = L.mio.querySelector('iframe'); if (f) { f.style.setProperty('width', '100%', 'important'); f.style.setProperty('height', rr.height + 'px', 'important'); }
      L.qr.style.visibility = 'hidden';
    } else { L.reloj.style.display = 'none'; L.mio.style.display = 'block'; }
    requestAnimationFrame(() => requestAnimationFrame(() => c.classList.remove('fuera')));
  }
  else { c.classList.add('fuera'); setTimeout(() => { if (!$('card').classList.contains('fuera')) return; soltar(L); }, 520); }
}
function cartel(o){
  $('foto').innerHTML = '';
  if (o.foto) { const im = new Image(); im.onerror = () => { $('foto').textContent = o.emoji; }; im.src = o.foto; $('foto').appendChild(im); } else $('foto').textContent = o.emoji;
  const t = $('tit'); t.textContent = o.titulo; t.className = o.tipo === 'ultimos' ? 'ult' : o.tipo === 'clima' ? 'cli' : o.tipo === 'fecha' ? 'fec' : '';
  $('nom').textContent = (o.nombre + ' ' + (o.pres || '')).trim();
  $('ant').textContent = 'Antes ' + pesos(o.regular); $('fin').textContent = pesos(o.final);
  $('aho').textContent = 'Ahorrás ' + pesos(o.ahorro); $('hasta').textContent = o.hasta ? 'Hasta el ' + o.hasta : ''; $('dud').textContent = o.venta_libre ? D.frases.vl : ''; $('imp').style.display = o.venta_libre ? 'none' : '';  // con la frase de venta libre no entra "Tocá para ver la ficha"
  $('pct').textContent = '-' + o.pct + '%'; $('sc').style.display = (MODO === 'equipo' && o.sin_cartel) ? 'block' : 'none';
  $('qr').style.display = 'none'; $('ok').style.display = 'none';
}
// Clima de Santiago del Estero (Open-Meteo, sin clave). Si no baja, solo se usan las demás ofertas.
let clima = null;
function traerClima(){
  fetch('https://api.open-meteo.com/v1/forecast?latitude=-27.7951&longitude=-64.2615&current=temperature_2m,weather_code&timezone=America%2FArgentina%2FBuenos_Aires')
    .then(r => r.json()).then(j => { clima = {t: j.current.temperature_2m, c: j.current.weather_code}; }).catch(() => {});
}
traerClima(); setInterval(traerClima, 600000);
function colaAhora(){
  let extra = [];
  if (clima) {
    const lluvia = (clima.c >= 51 && clima.c <= 67) || clima.c >= 80;
    const nombre = lluvia ? 'lluvia' : clima.t >= 30 ? 'calor' : clima.t < 10 ? 'frio' : '';
    const titulo = lluvia ? 'Días de lluvia' : clima.t >= 30 ? 'Con ' + Math.round(clima.t) + '° hay que cuidarse' : 'Con este frío';
    if (nombre && D.clima[nombre]) extra = D.clima[nombre].map(o => Object.assign({}, o, {tipo: 'clima', titulo: titulo}));
  }
  const todas = [], vistos = new Set(), a = extra.slice(), b = D.cola.slice();
  while (a.length || b.length) { [a.shift(), b.shift()].forEach(o => { if (o && !vistos.has(o.codigo)) { vistos.add(o.codigo); todas.push(o); } }); }
  // Las de último día salen más seguido (una de cada tres), recorriéndolas todas para que no sea siempre la misma.
  const ult = todas.filter(o => o.tipo === 'ultimos'), resto = todas.filter(o => o.tipo !== 'ultimos');
  if (!ult.length || !resto.length) return todas;
  const sal = []; let u = 0, r = 0;
  while (r < resto.length) { sal.push(resto[r++]); if (r < resto.length) sal.push(resto[r++]); sal.push(ult[u++ % ult.length]); }
  return sal;
}
function enReloj(){ estado = 'reloj'; ver(false); programar(RELOJ_MS, comenzar); }
function comenzar(){
  if (ocupado()) return enReloj();
  if (MODO === 'clientes' && D.qr && D.qr.length && (vuelta++ % QR_CADA) === QR_CADA - 1) return verQR();
  const L = lugares(); lado = (alterna++ % 2 === 1 && L && !qrOcupado(L)) ? 'qr' : 'reloj';  // una vuelta en el lugar del reloj, la siguiente en el del QR
  restantes = VUELTA; siguiente();
}
function siguiente(){
  if (ocupado()) return enReloj();
  const cola = colaAhora(); if (!cola.length) return enReloj();
  if (lado === 'qr') { const L = lugares(); if (!L || qrOcupado(L)) return enReloj(); }  // si tocaron el QR justo ahora, la oferta no lo tapa
  const o = cola[puesto++ % cola.length]; hist.push(o); if (hist.length > 20) hist.shift(); pos = hist.length - 1;
  mostrar(o); programar(OFERTA_MS, avanzar);
}
function mostrar(o){ estado = 'ofertas'; actual = o; $('card').classList.add('fuera'); setTimeout(() => { cartel(o); ver(true, lado); }, 120); }
let actual = null;
function avanzar(){
  if (encima) return programar(800, avanzar);
  if (ocupado()) return enReloj();
  pos = hist.length - 1;
  if (--restantes > 0) siguiente(); else enReloj();
}
function verQR(){
  estado = 'qr'; const q = D.qr[qrN++ % D.qr.length], el = $('qr'); el.style.setProperty('--c', q.color);
  el.innerHTML = '<div class="cuadro">' + q.svg + '</div><div class="tt"><div class="em">' + q.emoji + '</div><div class="t1">' + q.titulo + '</div><div class="t2">' + q.linea + '</div><div class="t3">' + q.pie + '</div></div>';
  el.style.display = 'flex'; ver(true, 'reloj'); programar(QR_MS, () => { el.style.display = 'none'; enReloj(); });
}
// Flechitas: volver a una oferta que ya pasó (o avanzar). Mientras se usan, la rotación espera un rato.
function ir(d){
  if (estado !== 'ofertas' && estado !== 'ficha') return;
  const n = pos + d; if (n < 0) return;
  if (n >= hist.length) { restantes = Math.max(restantes, 1); return siguiente(); }
  pos = n; mostrar(hist[pos]); programar(OFERTA_MS * 2, () => { pos = hist.length - 1; avanzar(); });
}
$('f1').addEventListener('click', e => { e.stopPropagation(); ir(-1); });
$('f2').addEventListener('click', e => { e.stopPropagation(); ir(1); });
$('card').addEventListener('mouseenter', () => { encima = true; });
$('card').addEventListener('mouseleave', () => { encima = false; });
// ---- Ficha: un toque (o doble clic) frena la oferta y abre el detalle. Se cierra con la X o sola a los 30 s.
function cerrarFicha(){
  clearTimeout(fichaT); if (ficha) { ficha.remove(); ficha = null; }
  if (estado === 'ficha') { restantes = 1; estado = 'ofertas'; programar(OFERTA_MS, avanzar); }
}
function boton(p, texto, fn, color){
  const b = p.createElement('button'); b.type = 'button'; b.textContent = texto;
  b.style.cssText = 'display:block;width:100%;margin-top:6px;padding:9px 10px;border-radius:10px;border:1px solid ' + (color || '#90a4ae') + ';background:#fff;color:#263238;font:700 15px Arial;cursor:pointer;text-align:left';
  b.addEventListener('click', e => { e.stopPropagation(); fn(b); }); return b;
}
function fila(p, texto, estilo){ const d = p.createElement('div'); d.textContent = texto; d.style.cssText = estilo || ''; return d; }
function abrirFicha(){
  const p = padre(); if (!p || !actual || estado === 'qr' || estado === 'reloj') return;
  const o = actual; estado = 'ficha'; clearTimeout(timer); if (ficha) ficha.remove();
  const f = p.createElement('div'); ficha = f;
  f.style.cssText = 'position:fixed;z-index:100000;left:50%;top:50%;transform:translate(-50%,-50%);width:min(92vw,400px);max-height:90vh;overflow:auto;background:#fff;border-radius:16px;box-shadow:0 8px 30px rgba(0,0,0,.35);padding:16px 16px 14px;font-family:Arial,Helvetica,sans-serif;color:#263238';
  const x = p.createElement('button'); x.type = 'button'; x.textContent = '✕'; x.setAttribute('aria-label', 'Cerrar');
  x.style.cssText = 'position:absolute;right:8px;top:8px;width:32px;height:32px;border-radius:50%;border:0;background:#eceff1;font-size:16px;cursor:pointer'; x.addEventListener('click', cerrarFicha); f.appendChild(x);
  const foto = p.createElement('div'); foto.style.cssText = 'height:120px;display:flex;align-items:center;justify-content:center;font-size:64px;margin-bottom:6px';
  if (o.foto) { const im = p.createElement('img'); im.src = o.foto; im.style.cssText = 'max-height:120px;max-width:70%;object-fit:contain'; im.onerror = () => { foto.textContent = o.emoji; }; foto.appendChild(im); } else foto.textContent = o.emoji;
  f.appendChild(foto);
  f.appendChild(fila(p, (o.nombre + ' ' + (o.pres || '')).trim(), 'font:800 17px Arial;text-align:center;padding:0 24px'));
  f.appendChild(fila(p, 'Precio regular ' + pesos(o.regular), 'text-align:center;color:#78909c;text-decoration:line-through;margin-top:8px;font-size:15px'));
  f.appendChild(fila(p, pesos(o.final), 'text-align:center;font:900 38px Arial;color:#c62828'));
  f.appendChild(fila(p, '-' + o.pct + '%  ·  Ahorrás ' + pesos(o.ahorro), 'text-align:center;font:800 16px Arial;color:#2e7d32'));
  if (o.vigencia) f.appendChild(fila(p, 'Oferta ' + o.vigencia, 'text-align:center;font-size:14px;color:#546e7a;margin-top:4px'));
  if (o.venta_libre) f.appendChild(fila(p, D.frases.vl, 'text-align:center;font-size:13px;color:#455a64;margin-top:6px'));
  if (MODO === 'equipo') {
    f.appendChild(fila(p, 'Código ' + o.codigo, 'text-align:center;font-size:13px;color:#546e7a;margin-top:6px'));
    const mas = p.createElement('div'); mas.style.cssText = 'display:none;margin-top:8px;font-size:14px;color:#37474f;line-height:1.5;border-top:1px solid #eceff1;padding-top:6px';
    mas.textContent = [o.lab ? 'Laboratorio: ' + o.lab : '', 'Rubro: ' + o.rubro, D.imprime ? (o.sin_cartel ? 'Todavía nadie imprimió su cartel' : 'Su cartel ya se imprimió') : ''].filter(Boolean).join('  ·  ');
    if (D.imprime) {
      f.appendChild(boton(p, '➕ Sumar a la lista para imprimir', b => { sumar(o.codigo, b); cerrarFicha(); }));
      f.appendChild(boton(p, '🖨 Imprimir ahora', b => { sumar(o.codigo, b, true); cerrarFicha(); }));
    }
    f.appendChild(boton(p, 'ℹ️ Ver más', () => { mas.style.display = mas.style.display === 'none' ? 'block' : 'none'; }));
    if (D.faltante) f.appendChild(boton(p, '🚫 Avisar faltante', () => { avisarFaltante(o); cerrarFicha(); }, '#ef9a9a'));
    f.appendChild(mas);
  }
  p.body.appendChild(f); fichaT = setTimeout(cerrarFicha, FICHA_MS);
}
$('card').addEventListener('click', abrirFicha);
$('card').addEventListener('dblclick', abrirFicha);
// ---- Acciones de Precios: se hacen con lo que ya existe en la pantalla (el escáner, el botón Imprimir).
function enviarEn(inp, valor){
  const set = Object.getOwnPropertyDescriptor(window.parent.HTMLInputElement.prototype, 'value').set;
  set.call(inp, valor); inp.dispatchEvent(new window.parent.Event('input', {bubbles: true}));
  inp.dispatchEvent(new window.parent.KeyboardEvent('keydown', {key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true}));
}
function esperar(buscar, listo, intentos){ let n = 0; const t = setInterval(() => { const r = buscar(); if (r || ++n > (intentos || 16)) { clearInterval(t); listo(r); } }, 250); }
function sumar(codigo, _b, imprimir){
  const p = padre(); if (!p) return;
  const poner = inp => { enviarEn(inp, codigo); try { setTimeout(() => inp.focus(), 1200); } catch (e) {}
    if (imprimir) esperar(() => [...p.querySelectorAll('button')].find(b => /Imprimir con t[eé]rmica/.test(b.textContent || '')), b => { if (b) b.click(); }, 40); };
  const inp = p.querySelector(ESCANER); if (inp) return poner(inp);
  const cab = [...p.querySelectorAll('summary, button, div[role="button"]')].find(e => /Gesti[oó]n de Precios/.test(e.textContent || ''));
  if (cab) cab.click(); esperar(() => p.querySelector(ESCANER), i => { if (i) poner(i); }, 16);
}
function avisarFaltante(o){
  const p = padre(); const inp = p && p.querySelector('.st-key-ofertas_faltante input'); if (!inp) return;
  enviarEn(inp, o.codigo + '|' + (o.nombre + ' ' + (o.pres || '')).trim() + '|' + Date.now());
}
// ---- Oferta grande (solo Clientes): si nadie usa la pantalla durante 3 minutos, una oferta ocupa todo el ancho.
// Cualquier toque, tecla o escaneo la cierra al instante; no toma el foco: el cursor sigue en el escáner y la primera tecla le llega.
const GRANDE_ESPERA_MS = __GRANDE__ * 1000, GRANDE_DURA_MS = 15000;
let actividad = Date.now(), grande = null, grandeT = null, grandeN = 0, grandeBuscando = false;
function cerrarGrande(volverAlEscaner){
  if (!grande) return;
  const g = grande; grande = null; clearTimeout(grandeT); g.style.opacity = '0'; setTimeout(() => g.remove(), 600);
  if (volverAlEscaner) { const p = padre(), i = p && p.querySelector(ESCANER); if (i && p.activeElement !== i) { try { i.focus(); } catch (e) {} } }
  if (estado === 'grande') enReloj();
}
function mostrarGrande(){
  // Solo productos con foto real: si todavía no hay ninguna (o no carga), no sale.
  const p = padre(); if (!p || grande || grandeBuscando) return;
  const conFoto = D.cola.filter(o => o.foto); if (!conFoto.length) return;
  const o = conFoto[grandeN++ % conFoto.length];
  grandeBuscando = true;
  const im = new Image();
  im.onload = () => { grandeBuscando = false; if (!grande && estado !== 'ficha' && !ocupado()) armarGrande(p, o); };
  im.onerror = () => { grandeBuscando = false; };
  im.src = o.foto;
}
function armarGrande(p, o){
  clearTimeout(timer); estado = 'grande'; ver(false);
  const g = p.createElement('div'); grande = g;
  g.style.cssText = 'position:fixed;z-index:99990;left:0;right:0;top:50%;transform:translateY(-50%);box-sizing:border-box;padding:24px 4vw 46px;display:flex;align-items:center;justify-content:center;gap:5vw;background:linear-gradient(90deg,#fff3e0,#ffffff 45%,#ffebee);box-shadow:0 0 0 100vmax rgba(255,255,255,.72);font-family:Arial,Helvetica,sans-serif;color:#263238;opacity:0;transition:opacity .6s ease;cursor:pointer';
  const foto = p.createElement('div'); foto.style.cssText = 'flex:0 0 auto;width:min(26vw,240px);height:min(26vw,240px);display:flex;align-items:center;justify-content:center;font-size:min(14vw,120px);background:#fff;border-radius:20px';
  if (o.foto) { const im = p.createElement('img'); im.src = o.foto; im.style.cssText = 'max-width:100%;max-height:100%;object-fit:contain'; im.onerror = () => { foto.textContent = o.emoji; }; foto.appendChild(im); } else foto.textContent = o.emoji;
  const t = p.createElement('div'); t.style.cssText = 'min-width:0;text-align:left';
  const l = (txt, css) => { const d = p.createElement('div'); d.textContent = txt; d.style.cssText = css; t.appendChild(d); };
  l(o.titulo || 'Oferta', 'font:800 clamp(16px,2.4vw,26px) Arial;color:#c62828;text-transform:uppercase;letter-spacing:.04em');
  l((o.nombre + ' ' + (o.pres || '')).trim(), 'font:800 clamp(20px,3.2vw,38px) Arial;margin:6px 0 10px');
  l('Antes ' + pesos(o.regular), 'font:600 clamp(16px,2.2vw,26px) Arial;color:#78909c;text-decoration:line-through');
  l(pesos(o.final), 'font:900 clamp(48px,9vw,110px) Arial;color:#c62828;line-height:1.05');
  l('-' + o.pct + '%  ·  Ahorrás ' + pesos(o.ahorro) + (o.hasta ? '  ·  Hasta el ' + o.hasta : ''), 'font:800 clamp(16px,2.4vw,28px) Arial;color:#2e7d32;margin-top:6px');
  if (o.venta_libre) l(D.frases.vl, 'font:600 clamp(13px,1.5vw,18px) Arial;color:#455a64;margin-top:6px');
  g.appendChild(foto); g.appendChild(t); p.body.appendChild(g);
  const pie = p.createElement('div'); pie.textContent = D.frases.esc; pie.style.cssText = 'position:absolute;left:0;right:0;bottom:6px;text-align:center;font:800 clamp(15px,2vw,24px) Arial;color:#0d47a1'; g.appendChild(pie);
  // tocarla la cierra, sin sacarle el foco al escáner
  ['pointerdown', 'mousedown', 'touchstart'].forEach(n => g.addEventListener(n, e => { e.preventDefault(); }, {passive: false}));
  g.addEventListener('click', () => { actividad = Date.now(); cerrarGrande(true); });
  requestAnimationFrame(() => requestAnimationFrame(() => { if (grande === g) g.style.opacity = '1'; }));
  grandeT = setTimeout(() => { actividad = Date.now(); cerrarGrande(false); }, GRANDE_DURA_MS);
}
if (MODO === 'clientes') setInterval(() => {
  if (grande || estado === 'ficha' || estado === 'grande') return;
  if (Date.now() - actividad < GRANDE_ESPERA_MS || ocupado()) return;
  mostrarGrande();
}, 5000);
// Si alguien empieza a escribir, la oferta se esconde al instante.
(function(){
  const p = padre(); if (!p) return;
  if (p.__ofertasTeclas) p.removeEventListener('keydown', p.__ofertasTeclas, true);
  p.__ofertasTeclas = e => { ultimaTecla = Date.now(); actividad = ultimaTecla; if (grande) cerrarGrande(false); if (estado === 'ofertas' || estado === 'qr') { clearTimeout(timer); $('qr').style.display = 'none'; enReloj(); } };
  p.addEventListener('keydown', p.__ofertasTeclas, true);
  if (p.__ofertasPuntero) ['pointermove', 'pointerdown', 'touchstart'].forEach(n => p.removeEventListener(n, p.__ofertasPuntero, true));
  p.__ofertasPuntero = e => { const t = (e.touches && e.touches[0]) || e; if (t && t.clientX != null) ptr = {x: t.clientX, y: t.clientY, t: Date.now()};
    if (e.type !== 'pointermove' || Math.abs(t.clientX - (ptr.lx || 0)) + Math.abs(t.clientY - (ptr.ly || 0)) > 0) { actividad = Date.now(); }
    if (grande && e.type !== 'pointermove') cerrarGrande(false); };
  ['pointermove', 'pointerdown', 'touchstart'].forEach(n => p.addEventListener(n, p.__ofertasPuntero, true));
})();
enReloj();
</script>"""
