"""App Compa IA F La Esquina - Farmacia La Esquina.

Para abrirla:  streamlit run app.py

Función 1 (📷 Leer fotos): se toca el nombre, se sube o se saca la foto y la
app lee los datos sola. Avisa si la foto no sirve y pide otra. Al lado de cada
lectura está el botón Guardar; al guardar se limpia la pantalla para la próxima.
Función 2 (📄 Registros): queda guardado cada registro con quién envió la
foto y la fecha. Se puede descargar en Excel. Las fotos NO se guardan.
"""

from __future__ import annotations

# Si algo falla, en vez del recuadro rojo se ve el cartel "Aplicación en mantenimiento" (mantenimiento.py);
# el error queda en los logs. El programa corre adentro de ese resguardo y la segunda pasada sigue con el resto.
if "_dentro_del_resguardo" not in globals():
    import mantenimiento as _mant
    _mant.correr_con_resguardo(__file__, globals())
    import streamlit as _st
    _st.stop()

import urllib.parse

import botones_foto
import html
import os
import base64
import contextlib
import hashlib
import io
import json
import re
import time
_INICIO_PASADA = time.perf_counter()  # para el cronómetro de Omar (19/12/2026)
import planilla_simple
import links_propios
import nuevo_anio
import uuid
from pathlib import Path

from urllib.parse import quote

import streamlit as st
import streamlit.components.v1 as components

from lector import afinar, coincidencia, frases, pedidos_asistente
from lector import codigos_operacion
from lector import necesidades, buscar_google, accion, alfabeta, barra, ayuda, bonos, instructivo_obra, venta_libre, instructivos, referencias, cajones, carteles, catalogo, consultas, personal, foto_consulta, matriculas, miniaturas, ofertas, padron, precios, proveedores, registro, respuesta, vademecum, zafiro
import animaciones_carga
import busqueda_animada
import animacion
import en_linea
import instaladores_ui
import informe_precios
import archivos_subidos
import tablero
import novedades
import seccion_german
import perfiles
import quien_sos
import seccion_precios
import resumen_descuentos
import exportar
import trabajar_excel
import vista_general
from textos_ayuda import ayuda_oculta, titulo_con_ayuda
import vista_general

from cache_seguro import cache_objetos

# Streamlit Cloud a veces deja cargada la versión vieja de estos módulos después de un merge
# (y aparece un AttributeError hasta hacer "Reboot app"). Si el archivo cambió, se vuelve a cargar.
import importlib

# Si se recarga uno, se recargan también los que vienen después (usan sus clases, como Oferta), para que no
# queden dos versiones de la misma clase (PicklingError en la bandeja de Germán, 4/12/2026).
_recargar_resto = False
for _modulo in (personal, consultas, ofertas, proveedores, precios, cajones, catalogo, ayuda, vademecum, padron, matriculas, carteles, seccion_precios, informe_precios, seccion_german, quien_sos, animacion, trabajar_excel, tablero):
    _cambio = Path(_modulo.__file__).stat().st_mtime
    if _recargar_resto or getattr(_modulo, "_version_cargada", None) != _cambio:
        importlib.reload(_modulo)
        _modulo._version_cargada = _cambio
        _recargar_resto = _recargar_resto or _modulo in (ofertas, precios, carteles)
# registro no se recarga siempre (las pruebas lo cambian por dentro); solo si quedó la versión de antes de Pedidos.
if not hasattr(registro, "aplicar_cambios_pedidos") or not hasattr(registro, "leer_notas_reloj"):
    importlib.reload(registro)
import cache_seguro
cache_seguro.renovar_version()  # una vez por pantalla, después de recargar módulos (27/12/2026)
seccion_precios.nueva_pasada()  # "🧾 Imprimir la lista" una sola vez por pantalla
seccion_precios.precalentar()  # Excel de ofertas, proveedores y 2x1 listos antes de abrirlos (27/12/2026)
from lector.calidad import ESTADO_OK, ESTADO_OTRA_FOTO, estado, medir
from lector.gs1 import gtin_es_valido
from lector.imagen import abrir, analizar, fecha_de_la_foto, leer_codigos_de_producto, ocr_disponible

CONFIG = json.loads((Path(__file__).parent / "usuarios.json").read_text(encoding="utf-8"))
USUARIOS = {u["nombre"]: u for u in CONFIG["usuarios"]}
SUCURSAL = CONFIG.get("sucursal", "")
CAMPOS = [("gtin", "GTIN (01)"), ("serie", "Serie (21)"), ("lote", "Lote (10)"), ("vencimiento", "Vencimiento"), ("elaboracion", "Elaboración")]
EN_MAYUSCULAS = ("gtin", "serie", "lote")
# Columnas del Excel que se descarga de Registros y Revisados, con su título. Mismo orden que
# la pantalla (Serie, GTIN, quién y cuándo) y después todo lo demás (pedido de Edu, 1/12).
# En pantalla "Estado" no se muestra (pedido de Edu), pero sí va en el Excel y en la planilla.
COLUMNAS_REGISTRO = {
    "serie": "Serie",
    "gtin": "GTIN",
    "usuario": "Envió",
    "fecha_registro": "Guardado el",
    "lote": "Lote",
    "vencimiento": "Vencimiento",
    "elaboracion": "Elaboración",
    "fecha_foto": "Fecha de la foto",
    "origen_fecha_foto": "De dónde salió la fecha",
    "fuente": "Cómo se leyó",
    "estado": "Estado",
    "gtin_valido": "GTIN válido",
    "avisos": "Avisos",
    "archivo_foto": "Archivo de la foto",
    "rol": "Rol",
    "sucursal": "Sucursal",
}

IMAGENES = Path(__file__).parent / "imagenes"
ICONO = IMAGENES / "icono.png"  # la cruz de Farmacia La Esquina (logo del título)
ICONO_APP = IMAGENES / "icono_app.png"  # cruz pixelada con ojitos: ícono de la pestaña
ICONO_CELULAR = IMAGENES / "icono_celular.png"  # mismo ícono con fondo blanco, para el acceso directo del celular
MARCA_DE_AGUA = IMAGENES / "marca_de_agua.png"  # logo "la esquina", casi transparente


def en_base64(archivo: Path) -> str:
    return base64.b64encode(archivo.read_bytes()).decode()


st.set_page_config(
    page_title="App Compa IA F La Esquina",
    page_icon=links_propios.icono_pestana() or (str(ICONO_APP) if ICONO_APP.exists() else (str(ICONO) if ICONO.exists() else "💊")),
    layout="wide",
    initial_sidebar_state="collapsed",
)

import mantenimiento
mantenimiento.mostrar_si_corresponde()  # cartel "Aplicación en mantenimiento" (Secrets: mantenimiento = "si")

# QR del salón (Edu, 24/12/2026): ?opinion[&punto=...] abre SOLO las estrellas en el celular del cliente, sin ingreso ni menú.
import links_propios
import nuevo_anio
if links_propios.activo(links_propios.OPINION) and not st.session_state.get("entro"):
    import experiencia

    experiencia.abrir_y_mostrar(str(st.query_params.get("punto", "")))
    st.stop()

# Fondo de la app: degradado lima-crema-lila (colores de la marca, más cálido que el blanco).
st.markdown(
    """<style>
    [data-testid="stApp"] { background: linear-gradient(180deg, #F8FBEA 0%, #FBF8EE 45%, #F4EEFA 100%) !important;
                            background-attachment: fixed !important; }
    /* La barra de arriba con fondo: al bajar, ya no se encima con los títulos (Omar, 5/12/2026). */
    [data-testid="stHeader"] { background: rgba(248, 251, 234, .94) !important; backdrop-filter: blur(4px); }
    </style>""",
    unsafe_allow_html=True,
)

# Aviso de espera (Edu, 30/11/2026; regla del 27/12/2026): la pantalla se difumina con un cartel violeta mientras la app
# trabaja, y se va solo cuando termina. Aparece SOLO al grabar ("Se está guardando, aguardá unos instantes"), al leer
# una foto o un código y al armar carteles. Elegir, abrir, tildar y buscar no muestran nada (ver REGLAS).
# El código se agrega a la página de la app (no a este cuadro invisible) para que siga
# funcionando aunque Streamlit vuelva a dibujar la pantalla.
SCRIPT_CARGANDO = """
<script>
const doc = window.parent.document;
if (!doc.getElementById('script-cargando-v10')) {
  const s = doc.createElement('script');
  s.id = 'script-cargando-v10';
  s.textContent = `(() => {
    const ANIMACIONES = __ANIMACIONES__;
    // Cada lugar de la app tiene su cartel, con íconos que no se repiten (pedido de Edu, 30/11/2026).
    // tipo: 'foto' (se elige una foto), 'enter' (se escribe y se aprieta Enter o la pistola) o 'clic' (botón).
    // espera: cuánto esperar a que la app empiece a trabajar (una foto primero se sube).
    const LUGAR = s => s.split(',').map(x => '[class*="st-key-' + x.trim() + '"]').join(', ');
    // Las claves (los formularios no llevan nombre en la página: se reconocen por la caja de la clave).
    const CLAVES = LUGAR('clave_ingresada, clave_farmaceutica_ingresada, clave_german_txt, clave_precios_txt, clave_validar_txt, clave_dialogo_, clave_precios_');
    // form: el botón de un formulario que tiene adentro esa caja.
    // Regla de Edu (27/12/2026): elegir, abrir, tildar y buscar NO muestran ningún "cargando". El cartel aparece solo
    // al GRABAR (una sola espera, con "Se está guardando, aguardá unos instantes") y al leer una foto o armar carteles,
    // que son esperas que no se pueden evitar.
    const GUARDA = ['💾 Se está guardando, aguardá unos instantes…'];
    const REGLAS = [
      // 📬 Reportes a Germán: adjuntar foto, leer código, enviar y guardar el estado
      {tipo: 'foto', en: LUGAR('g_camara_, g_galeria_'), espera: 20000, textos: ['🖼️ Adjuntando la foto…']},
      {tipo: 'foto', en: LUGAR('g_escanear_'), espera: 20000, textos: ['📟 Leyendo el código del producto…']},
      {tipo: 'clic', en: LUGAR('btn_pedido'), textos: GUARDA},
      {tipo: 'clic', en: LUGAR('guardar_proceso_, finalizar_, reabrir_, archivar_, estado_, borrar_'), textos: GUARDA},
      // 📷 Leer fotos (Trazabilidad) y guardar
      {tipo: 'foto', en: LUGAR('camara, galeria, recamara_'), espera: 20000, textos: ['📷 Leyendo la foto, esperá unos segundos…']},
      {tipo: 'clic', en: LUGAR('guardar_todas, guardar_, reemplazar_, pasar_revisados, guardar1_'), textos: GUARDA},
      // 🤖 Asistente: leer la foto o el código de barras
      {tipo: 'foto', en: LUGAR('foto_consulta'), espera: 20000, textos: ['📸 Leyendo la foto…']},
      {tipo: 'foto', en: LUGAR('escanear'), espera: 20000, textos: ['🧮 Leyendo el código de barras…']},
      // Notas, decisiones y borrados
      {tipo: 'clic', en: LUGAR('btn_nota, borrar_nota_, resuelta_, enviar_nota_precios, aprobar_, rechazar_'), textos: GUARDA},
      {tipo: 'clic', en: '[class*="_2_si"]', textos: GUARDA},
      // 🏷️ Gestión de Precios: armar los carteles y enviar a validar
      {tipo: 'clic', en: LUGAR('descargar_carteles'), textos: ['🧾 Armando los carteles…']},
      {tipo: 'clic', form: LUGAR('b_prod_'), textos: GUARDA},
    ];
    // Hora, clima de Santiago del Estero y mensaje de fiestas mientras carga (pedido de Edu, 19/12/2026).
    const COD = {0:'☀️',1:'🌤️',2:'⛅',3:'☁️',45:'🌫️',48:'🌫️',51:'🌦️',53:'🌦️',55:'🌦️',61:'🌧️',63:'🌧️',65:'🌧️',80:'🌦️',81:'🌧️',82:'⛈️',95:'⛈️',96:'⛈️',99:'⛈️'};
    let climaTxt = '';
    function traerClima() {
      fetch('https://api.open-meteo.com/v1/forecast?latitude=-27.7951&longitude=-64.2615&current=temperature_2m,weather_code&timezone=America%2FArgentina%2FBuenos_Aires')
        .then(r => r.json()).then(j => { const hArg = +new Date().toLocaleTimeString('en-GB', {timeZone: 'America/Argentina/Buenos_Aires', hour: '2-digit', hour12: false}) % 24; const noche = hArg < 6 || hArg >= 20; climaTxt = ((noche && j.current.weather_code <= 1) ? '🌙' : (COD[j.current.weather_code] || '🌡️')) + ' ' + Math.round(j.current.temperature_2m) + '°'; }).catch(() => {});
    }
    traerClima(); setInterval(traerClima, 600000);
    // Cuenta regresiva a Año Nuevo en hora de Argentina (UTC-3, sin horario de verano): días, horas, minutos y segundos.
    function cuentaAnioNuevo() {
      const y = new Date().getFullYear(), falta = Date.UTC(y + 1, 0, 1, 3, 0, 0) - Date.now();
      if (falta <= 0) return '¡Feliz Año Nuevo!';
      const t = Math.floor(falta / 1000), dd = Math.floor(t / 86400), hh = Math.floor(t % 86400 / 3600),
            mm = Math.floor(t % 3600 / 60), ss = t % 60, dos = n => String(n).padStart(2, '0');
      return 'Faltan ' + dd + (dd === 1 ? ' día ' : ' días ') + dos(hh) + ' h ' + dos(mm) + ' min ' + dos(ss) + ' s para Año Nuevo';
    }
    function fiesta() {
      const f = new Date(), m = f.getMonth() + 1, d = f.getDate(), y = f.getFullYear();
      const dias = (mes, dia) => Math.round((new Date(y, mes - 1, dia) - new Date(y, m - 1, d)) / 86400000);
      if (m === 12 && d < 25) { const n = dias(12, 25); return '🎄 ' + (n === 1 ? 'Mañana es Navidad' : 'Faltan ' + n + ' días para Navidad'); }
      if (m === 12 && d === 25) return '🎄 ¡Feliz Navidad!';
      if (m === 12) return '🥂 ' + cuentaAnioNuevo();  // Edu, 26/12/2026: cuenta regresiva en vivo con segundos
      if (m === 1 && d <= 6) return '🎉 ¡Feliz Año Nuevo ' + y + '!';
      return '';
    }
    function pintarInfo() {
      const h = document.getElementById('aviso-hora');
      if (!h) return;
      const fi = document.getElementById('aviso-fiesta'); if (fi && esNavidad()) fi.textContent = fiesta();
      h.textContent = new Date().toLocaleTimeString('es-AR', {timeZone: 'America/Argentina/Buenos_Aires', hour: '2-digit', minute: '2-digit', hour12: false}) + ' hs' + (climaTxt ? '  ·  ' + climaTxt : '');
    }
    let reloj = null, rota = null, mira = null;
    function app() { return document.querySelector('[data-testid="stApp"]'); }
    function trabajando() { const a = app(); return !!a && a.getAttribute('data-test-script-state') === 'running'; }
    function sacar() {
      clearInterval(reloj); clearInterval(rota); if (mira) mira.disconnect();
      reloj = rota = mira = null;
      const c = document.getElementById('aviso-cargando');
      if (c) { c.classList.add('saliendo'); setTimeout(() => c.remove(), 250); }
    }
    // Las navideñas solo se muestran del 1/12 al 6/1.
    function esNavidad() { const f = new Date(), m = f.getMonth() + 1, d = f.getDate(); return m === 12 || (m === 1 && d <= 6); }
    let bolsaAn = [], ultimaAn = null, estiloAn = null;
    function siguienteAnimacion() {
      const hay = ANIMACIONES.filter(x => !x.navidad || esNavidad());
      if (!bolsaAn.length) {
        bolsaAn = hay.slice().sort(() => Math.random() - .5);
        if (bolsaAn.length > 1 && bolsaAn[bolsaAn.length - 1] === ultimaAn) bolsaAn.unshift(bolsaAn.pop());
      }
      ultimaAn = bolsaAn.pop();
      return ultimaAn;
    }
    // textos: lo que dice el cartel (si son varios, van cambiando). espera: cuánto esperar a que la app
    // empiece a trabajar (la foto primero se sube; la búsqueda arranca enseguida).
    function mostrar(textos, espera, donde) {
      let c = document.getElementById('aviso-cargando');
      if (c) c.remove();
      c = document.createElement('div');
      c.id = 'aviso-cargando';
      // Una animación (animaciones_carga.py) y, desde el 27/12/2026, una sola línea: qué se está esperando.
      // Se alternan siempre: una distinta cada vez, sin repetir hasta que pasaron todas.
      const a = siguienteAnimacion();
      c.innerHTML = '<div class="aviso-caja"><div class="aviso-escena">' + a.html + '</div>'
        + '<div class="aviso-texto">' + (textos && textos[0] ? textos[0] : '') + '</div>'
        + '<div class="aviso-info"><span id="aviso-hora"></span></div>'
        + (esNavidad() ? '<div class="aviso-fiesta" id="aviso-fiesta">' + fiesta() + '</div>' : '') + '</div>';
      document.body.appendChild(c);
      pintarInfo();
      // En una carga larga la animación va cambiando cada 2,5 segundos (Edu, 19/12/2026)
      clearInterval(rota);
      rota = setInterval(() => {
        const esc = document.querySelector('#aviso-cargando .aviso-escena');
        if (esc) esc.innerHTML = siguienteAnimacion().html;
      }, 2500);
      // Se saca cuando la app terminó: dejó de trabajar y siguió quieta un momento
      // (a veces se vuelve a dibujar una o dos veces seguidas). Tope: 2 minutos.
      const inicio = Date.now();
      let empezo = trabajando(), quieta = 0;
      if (mira) mira.disconnect();
      const ap = app();
      if (ap) { mira = new MutationObserver(() => { if (trabajando()) empezo = true; }); mira.observe(ap, {attributes: true}); }
      clearInterval(reloj);
      reloj = setInterval(() => {
        pintarInfo();
        if (trabajando()) { empezo = true; quieta = 0; }
        else if (empezo) { quieta += 200; }
        // Si la app nunca empezó (por ej. Enter sin cambiar nada), se saca al pasar la espera.
        if ((empezo && quieta >= 500) || (!empezo && Date.now() - inicio > espera) || Date.now() - inicio > 120000) sacar();
      }, 200);
    }
    function regla(tipo, t) {
      if (!t || !t.closest) return null;
      for (const r of REGLAS) {
        if (r.tipo !== tipo) continue;
        if (tipo === 'clic') {
          const b = t.closest('button');
          if (!b || b.disabled) continue;
          if (r.form) {
            const f = b.closest('[data-testid="stFormSubmitButton"]') && b.closest('[data-testid="stForm"]');
            if (f && f.querySelector(r.form)) return r;
          } else if (b.closest(r.en)) return r;
        }
        else if (t.closest(r.en)) return r;
      }
      return null;
    }
    document.addEventListener('change', e => {
      const t = e.target;
      if (!t || t.type !== 'file' || !t.files || !t.files.length) return;
      const r = regla('foto', t);
      if (r) mostrar(r.textos, r.espera || 2500, t);
    }, true);
    document.addEventListener('click', e => {
      const r = regla('clic', e.target);
      if (!r) return;
      if (r.caja) { const c = document.querySelector(r.caja); if (!c || !c.value.trim()) return; }
      mostrar(r.textos, r.espera || 2500, e.target);
    }, true);
    document.addEventListener('keydown', e => {
      const t = e.target;
      if (!e.isTrusted) return;  // el Enter "de mentira" de la contraseña de entrada no muestra cartel
      if (e.key !== 'Enter' || !t || t.tagName !== 'INPUT' || !t.value.trim()) return;
      const r = regla('enter', t);
      if (r) mostrar(r.textos, r.espera || 2500, t);
    }, true);
  })();`;
  doc.head.appendChild(s);
  const estilo = doc.createElement('style');
  estilo.textContent = `
    #aviso-cargando { position: fixed; inset: 0; z-index: 1000000; display: flex; align-items: center; justify-content: center;
      background: rgba(255, 255, 255, .55); backdrop-filter: blur(5px); -webkit-backdrop-filter: blur(5px);
      animation: aviso-aparece .2s ease-out; }
    #aviso-cargando.saliendo { opacity: 0; transition: opacity .25s; }
    #aviso-cargando .aviso-caja { background: linear-gradient(160deg, #ffffff 0%, #f6eefa 100%); color: #4a2a57;
      border: 2px solid #8B5A9E; border-radius: 1.2rem; padding: 1.4rem 1.6rem 1.1rem; font-size: 1.2rem; font-weight: 700;
      text-align: center; min-width: 15rem; max-width: 82vw; box-shadow: 0 10px 30px rgba(109, 63, 132, .28);
      animation: aviso-late 1.8s ease-in-out infinite; }
    #aviso-cargando .aviso-texto { font-size: 1.05rem; font-weight: 800; color: #4a2a57; margin: .1rem 0 .2rem; }
    #aviso-cargando .aviso-info { font-size: 1rem; font-weight: 700; color: #156c76; margin-top: .2rem; white-space: pre; }
    #aviso-cargando .aviso-fiesta { font-size:1rem; font-weight: 800; color: #c62828; margin-top: .25rem; }
    #aviso-cargando .aviso-escena { position: relative; width: 12rem; height: 11rem; overflow: hidden; }
    __CSS_ANIMACIONES__
    @keyframes aviso-late { 0%, 100% { transform: scale(1); } 50% { transform: scale(1.03); } }
    @keyframes aviso-aparece { from { opacity: 0; } to { opacity: 1; } }`;
  doc.head.appendChild(estilo);
}
</script>
"""
# Las animaciones del cartel (animaciones_carga.py): van dentro del código, sin comillas dobles ni barras.
animaciones_carga.validar()
SCRIPT_CARGANDO = (SCRIPT_CARGANDO
                   .replace("__ANIMACIONES__", json.dumps([{"html": a["html"], "navidad": a["navidad"]} for a in animaciones_carga.ANIMACIONES],
                                                          ensure_ascii=False).replace("\\", ""))
                   .replace("__CSS_ANIMACIONES__", "\n".join(a["css"] for a in animaciones_carga.ANIMACIONES)))
components.html(SCRIPT_CARGANDO, height=0)

import indicador_carga
indicador_carga.aplicar()  # aviso suave de "cargando" desde la primera apertura (Edu, 27/12/2026)
components.html(indicador_carga.script_html(), height=0)  # por si no se pudo escribir el index.html
import boton_ocupado
components.html(boton_ocupado.SCRIPT, height=0)  # el botón tocado se nota (ruedita) y no se toca dos veces (Edu, 27/12/2026)
import sin_traductor
sin_traductor.aplicar()  # corrige el index.html de Streamlit (lang="es", notranslate) para las próximas visitas

# Sin traductor del navegador (Edu, 22/12/2026): Chrome ofrecía traducir la página (Streamlit la publica con lang="en") y al
# cambiar los textos React fallaba con "removeChild": la pantalla dejaba de actualizarse y el 2º escaneo no entraba.
SCRIPT_NO_TRADUCIR = """<script>
const d = window.parent.document;
d.documentElement.setAttribute('lang', 'es');
d.documentElement.setAttribute('translate', 'no');
d.documentElement.classList.add('notranslate');
if (d.body) { d.body.setAttribute('translate', 'no'); d.body.classList.add('notranslate'); }
// Si el traductor o una extensión del navegador (Grammarly, gestores de claves, etc.) envuelve o mueve una caja, al
// cambiarla React falla con "removeChild" y la pantalla deja de actualizarse (Edu, 22/12/2026: en incógnito andaba y en su
// Chrome no). Arreglo conocido: que sacar o poner un nodo que ya no está donde React cree no corte la pantalla.
const W = window.parent;
if (!W.__nodos_tolerantes) {
  W.__nodos_tolerantes = true;
  const quitar = W.Node.prototype.removeChild, poner = W.Node.prototype.insertBefore;
  W.Node.prototype.removeChild = function (hijo) {
    if (hijo.parentNode !== this) { return hijo; }
    return quitar.apply(this, arguments);
  };
  W.Node.prototype.insertBefore = function (nuevo, referencia) {
    if (referencia && referencia.parentNode !== this) { return nuevo; }
    return poner.apply(this, arguments);
  };
}
if (!d.querySelector('meta[name=google][content=notranslate]')) {
  const m = d.createElement('meta'); m.name = 'google'; m.content = 'notranslate'; d.head.appendChild(m);
}
</script>"""
components.html(SCRIPT_NO_TRADUCIR, height=0)

# 📋 Copiar con un toque (pedido de Edu, 2/12/2026): en Trazabilidad, en la bandeja de Germán y en el Asistente,
# apenas se toca un número o un dato (los recuadros de st.code) queda copiado y aparece "📋 Copiado".
# Si el navegador no deja usar el portapapeles (página sin https, en la red de la farmacia), copia a la vieja usanza.
SCRIPT_COPIAR = """
<script>
const doc = window.parent.document;
if (!doc.getElementById('script-copiar-v3')) {
  const s = doc.createElement('script');
  s.id = 'script-copiar-v3';
  s.textContent = `(() => {
    const estilo = document.createElement('style');
    estilo.textContent = '[data-testid="stCode"] pre { cursor: pointer; }'
      + ' #aviso-copiado { position: fixed; left: 50%; bottom: 1.6rem; transform: translateX(-50%); z-index: 1000002;'
      + ' background: #2E9D6B; color: #fff; font-weight: 700; padding: .55rem 1.1rem; border-radius: 2rem;'
      + ' box-shadow: 0 6px 18px rgba(0,0,0,.2); font-size: 1rem; pointer-events: none; transition: opacity .3s; white-space: nowrap; }';
    document.head.appendChild(estilo);
    function aviso(texto) {
      let a = document.getElementById('aviso-copiado');
      if (!a) { a = document.createElement('div'); a.id = 'aviso-copiado'; document.body.appendChild(a); }
      a.textContent = texto; a.style.opacity = '1';
      clearTimeout(a._t); a._t = setTimeout(() => { a.style.opacity = '0'; }, 1300);
    }
    function aLaViejaUsanza(texto) {
      const t = document.createElement('textarea');
      t.value = texto; t.setAttribute('readonly', ''); t.style.position = 'fixed'; t.style.opacity = '0';
      document.body.appendChild(t); t.select(); t.setSelectionRange(0, texto.length);
      let ok = false; try { ok = document.execCommand('copy'); } catch (e) {}
      t.remove(); return ok;
    }
    function copiar(texto) {
      const listo = () => aviso('📋 Copiado: ' + (texto.length > 22 ? texto.slice(0, 22) + '…' : texto));
      if (navigator.clipboard && window.isSecureContext) {
        navigator.clipboard.writeText(texto).then(listo, () => { if (aLaViejaUsanza(texto)) listo(); });
      } else if (aLaViejaUsanza(texto)) listo();
    }
    // Tablas tipo Excel (Edu, 12/12/2026): al tocar una celda con un código de barras (6 a 14 números) se copia sola.
    document.addEventListener('click', ev => {
      if (!ev.target.closest('[data-testid="stDataFrame"], [data-testid="stDataFrameResizable"]')) return;
      setTimeout(() => {
        const celda = document.querySelector('[data-testid="stDataFrame"] td[aria-selected="true"]');
        const texto = celda ? celda.textContent.trim() : '';
        if (/^[0-9]{6,14}$/.test(texto)) copiar(texto);
      }, 120);
    }, true);
    document.addEventListener('click', ev => {
      if (ev.target.closest('button')) return;  // el botoncito de copiar de Streamlit sigue andando igual
      const pre = ev.target.closest('[data-testid="stCode"] pre');
      if (!pre) return;
      const texto = pre.innerText.trim();
      if (!texto || texto === '—') return;
      const listo = () => aviso('📋 Copiado: ' + (texto.length > 22 ? texto.slice(0, 22) + '…' : texto));
      if (navigator.clipboard && window.isSecureContext) {
        navigator.clipboard.writeText(texto).then(listo, () => { if (aLaViejaUsanza(texto)) listo(); });
      } else if (aLaViejaUsanza(texto)) listo();
    }, true);
  })();`;
  doc.head.appendChild(s);
}
</script>
"""
components.html(SCRIPT_COPIAR, height=0)
# Barra estilo Google (✕ | 🎤 📷 adentro de la caja) en todas las búsquedas de la app: ver lector/barra.py.
components.html(barra.SCRIPT, height=0)

# Ícono para "Agregar a la pantalla de inicio" del celular (Streamlit no trae opción para esto).
# En Streamlit Cloud la app corre dentro de otra página (la de afuera trae el ícono rojo de
# Streamlit), así que se cambia el ícono y el manifest en las dos: la de la app y la de afuera.
_CEL = links_propios.datos_celular()  # Edu, 27/12/2026: cada link con su nombre, su ícono de color y su propia dirección de inicio
if ICONO_CELULAR.exists():
    components.html(
        f"""<script>
        const CEL = {json.dumps(_CEL)};
        const app = window.parent;
        const icono = n => new URL("app/static/cel_" + CEL.clave + "_" + n + ".png", app.location.href).href;
        function aplicar(w) {{
            const doc = w.document;
            for (const rel of ["apple-touch-icon", "icon", "shortcut icon"]) {{
                doc.querySelectorAll(`link[rel="${{rel}}"]:not([data-celular])`).forEach(l => l.remove());
                let link = doc.querySelector(`link[rel="${{rel}}"][data-celular]`);
                if (!link) {{ link = doc.createElement("link"); link.rel = rel; link.dataset.celular = "1"; doc.head.appendChild(link); }}
                link.href = rel === "apple-touch-icon" ? icono(512) : icono(192);
            }}
            for (const name of ["apple-mobile-web-app-title", "application-name"]) {{
                let meta = doc.querySelector(`meta[name="${{name}}"]`);
                if (!meta) {{ meta = doc.createElement("meta"); meta.name = name; doc.head.appendChild(meta); }}
                meta.content = CEL.nombre;
            }}
            // Manifest propio de cada link (Android usa este para el nombre y el ícono del acceso directo).
            if (!doc.querySelector('link[rel="manifest"][data-celular]')) {{
                const inicio = w.location.origin + w.location.pathname + CEL.query;
                const manifest = {{
                    id: inicio, name: CEL.nombre, short_name: CEL.nombre,
                    start_url: inicio, scope: w.location.origin + "/", display: "standalone",
                    background_color: "#F8FBEA", theme_color: "#8B5A9E",
                    icons: [192, 512].map(n => ({{ src: icono(n), sizes: n + "x" + n, type: "image/png", purpose: "any" }})),
                }};
                const url = w.URL.createObjectURL(new w.Blob([JSON.stringify(manifest)], {{ type: "application/manifest+json" }}));
                doc.querySelectorAll('link[rel="manifest"]').forEach(l => l.remove());
                const link = doc.createElement("link"); link.rel = "manifest"; link.href = url; link.dataset.celular = "1";
                doc.head.appendChild(link);
            }}
        }}
        aplicar(app);
        try {{ if (window.top !== app) aplicar(window.top); }} catch (e) {{ /* la página de afuera no deja tocarla */ }}
        </script>""",
        height=0,
    )
# Botones de nombres y pestañas más grandes y separados (pedido de Edu, 22/11/2026).
# El violeta del seleccionado viene de primaryColor en .streamlit/config.toml.
st.markdown(
    """<style>
    /* Nombres en grilla pareja: 2 por fila en el celular (Claudia-Fernanda / Silvia-Yessi / Omar)
       y 3 por fila en pantallas más anchas. */
    [data-testid="stButtonGroup"] [role="radiogroup"] {
        display: grid !important; grid-template-columns: repeat(2, 1fr); gap: .75rem !important;
    }
    @media (min-width: 480px) {
        [data-testid="stButtonGroup"] [role="radiogroup"] { grid-template-columns: repeat(3, 1fr); }
    }
    [data-testid="stButtonGroup"] button { padding: .55rem .8rem !important; min-height: 3rem; width: 100%; }
    [data-testid="stButtonGroup"] button p { font-size: 1.15rem !important; }
    [role="tablist"] { gap: .6rem !important; }
    [data-testid="stTab"] { padding: .6rem 0 !important; }
    [data-testid="stTab"] p { font-size: 1rem !important; }
    </style>""",
    unsafe_allow_html=True,
)
# Equilibrio de letra y espacios (pedido de Omar, 14/12/2026): letra chica un poco más grande y menos aire vacío,
# así se lee bien sin zoom y entra más en la pantalla. Es global (PC y celular); los ajustes puntuales van aparte.
ESTILO_ESCALA = """<style>
/* Menos aire entre elementos (antes 1rem) y menos margen arriba de la página. */
[data-testid="stMainBlockContainer"] { padding-top: 3.2rem !important; padding-bottom: 3rem !important; }
/* Contraste (Edu, 27/12/2026): las respuestas, avisos, tarjetas y desplegables llevan fondo casi opaco para que no se vean la luna,
   el logo ni la foto del local a través del texto; la animación queda de fondo. */
[data-testid="stMain"] [data-testid="stAlert"], [data-testid="stMain"] [data-testid="stExpander"] details,
[data-testid="stMain"] [data-testid="stVerticalBlockBorderWrapper"]:has(> [data-testid="stVerticalBlock"] [data-testid="stMarkdownContainer"]),
[data-testid="stMain"] .respuesta-principal, [data-testid="stMain"] [data-testid="stCode"] { background-color: rgba(255,255,255,.95) !important; }
/* El cielo de fondo (luna, sol, nubes) queda DETRÁS del contenido y no encima. */
[data-testid="stMain"] { position: relative; z-index: 1; }
/* Todo el recuadro del Asistente (buscador y resultados) es UNA tarjeta casi opaca, no parches por texto. */
.st-key-consultas { background-color: rgba(255,255,255,.96) !important; }
[data-testid="stMain"] [data-testid="stCaptionContainer"], [data-testid="stMain"] [data-testid="stCaptionContainer"] p { color: #374151 !important; }
[data-testid="stMain"] [data-testid="stBaseButton-secondary"] { background-color: rgba(255,255,255,.95); }
/* El ícono flotante de Germán no tapa el final de la página. */
[data-testid="stMainBlockContainer"] { padding-bottom: 9rem !important; }
[data-testid="stVerticalBlock"] { gap: .6rem; }
[data-testid="stVerticalBlockBorderWrapper"] > [data-testid="stVerticalBlock"] { gap: .5rem; }
/* Los cuadros invisibles (scripts, iframes de alto 0, avisos vacíos) no dejan hueco: salen del flujo. */
[data-testid="stElementContainer"]:has(> iframe[height="0"]), [data-testid="stElementContainer"]:has(> [data-testid="stIFrame"][height="0"]),
[data-testid="stElementContainer"]:has(iframe[height="0"]), [data-testid="stElementContainer"]:empty {
    position: absolute !important; height: 0 !important; width: 0 !important; margin: 0 !important; overflow: hidden; }
[data-testid="stElementContainer"]:has(> [data-testid="stMarkdown"] > div > style:only-child) { position: absolute !important; height: 0 !important; margin: 0 !important; }
/* Letra chica más legible. */
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p { font-size:1rem !important; line-height: 1.35; }
[data-testid="stMarkdownContainer"] p { line-height: 1.4; }
@media (max-width: 640px) { .asist-sub { display: none; } }
/* Tocables: alto mínimo 48 px y letra de 16 px o más (legibilidad). */
[data-testid="stBaseButton-secondary"], [data-testid="stBaseButton-primary"], [data-testid="stBaseButton-tertiary"] { min-height: 3rem; }
[data-testid="stBaseButton-secondary"] p, [data-testid="stBaseButton-primary"] p { font-size: 1.05rem; }
[data-testid="stTextInput"] input, [data-testid="stSelectbox"] div[data-baseweb="select"] { font-size: 1.05rem; min-height: 3rem; }
[data-testid="stMarkdownContainer"] p, [data-testid="stMarkdownContainer"] li { font-size: 1.125rem; }
[data-testid="stExpander"] summary p, [data-testid="stWidgetLabel"] p { font-size: 1.02rem; }
[data-testid="stExpander"] summary { padding-top: .5rem; padding-bottom: .5rem; }
[data-testid="stExpanderDetails"] { padding-top: .5rem; padding-bottom: .5rem; }
[data-testid="stBaseButton-secondary"] p, [data-testid="stBaseButton-primary"] p { font-size: 1.02rem; }
/* Flechita siempre visible en TODOS los desplegables (Edu, 27/12/2026): a la derecha, hacia abajo cerrado y hacia arriba abierto,
   igual en toda la app y en el celular. El ícono de cada opción se mantiene; la flechita de Streamlit de la izquierda se
   esconde para no duplicarla. Los botones que no se despliegan no la llevan. */
[data-testid="stExpander"] summary { position: relative; padding-right: 2.4rem !important; }
[data-testid="stExpander"] summary::after { content: ""; position: absolute; right: 1rem; top: 50%; width: .55rem; height: .55rem;
  border-right: .17rem solid currentColor; border-bottom: .17rem solid currentColor; border-radius: 1px; opacity: .75;
  transform: translateY(-75%) rotate(45deg); transition: transform .15s; pointer-events: none; }
[data-testid="stExpander"] details[open] > summary::after { transform: translateY(-25%) rotate(-135deg); }
[data-testid="stExpander"] summary:not(:has([data-testid="stExpanderIcon"])) > span > span:first-child:has(> [data-testid="stIconMaterial"]) { display: none !important; }
</style>"""
st.markdown(ESTILO_ESCALA, unsafe_allow_html=True)
if MARCA_DE_AGUA.exists():
    st.markdown(
        f"""<style>
        [data-testid="stAppViewContainer"] {{
            background-image: url("data:image/png;base64,{en_base64(MARCA_DE_AGUA)}");
            background-repeat: no-repeat;
            background-position: center 60%;
            background-size: min(80vw, 700px) auto;
            background-attachment: fixed;
        }}
        </style>""",
        unsafe_allow_html=True,
    )
_PUBLICO_SIMPLE = (links_propios.activo(links_propios.CLIENTES) or links_propios.activo(links_propios.PRECIOS)) and not st.session_state.get("entro")
# Edu, 19/12/2026: con la sesión iniciada en Precios Equipo Mitre, el link sigue viéndose como Precios Equipo Mitre
# (mismo tema y encabezado chico), no como la app principal.
_PRECIOS_CON_SESION = links_propios.activo(links_propios.PRECIOS) and bool(st.session_state.get("entro"))
_PUBLICO_SIMPLE = _PUBLICO_SIMPLE or _PRECIOS_CON_SESION
# "¡Felices Fiestas!" bien arriba, sobre el logo, en todas las pantallas (Edu, 18/12/2026); en las dos consultas de precios
# va debajo del reloj (Edu, 19/12/2026).
# Edu, 19/12/2026: los scripts invisibles (iframes de alto 0) dejaban un hueco de 1 rem cada uno arriba de la pantalla
# (en toda la app y en los links): se sacan del flujo, así el contenido sube. El reloj (iframe con alto) queda como está.
st.markdown("<style>[data-testid='stElementContainer']:has(iframe):not(.st-key-reloj_visible [data-testid='stElementContainer']):not(.st-key-qr_cuerpo [data-testid='stElementContainer']):not(.st-key-ofertas_clientes [data-testid='stElementContainer'])"
            # Edu, 28/12/2026: el Organigrama y el Marcaje son iframes CON contenido: sin esta excepción quedaban de 16 px de ancho (vacíos)
            ":not(.st-key-cuerpo_organigrama [data-testid='stElementContainer']):not(.st-key-cuerpo_marcaje [data-testid='stElementContainer'])"
            " { position: absolute; width: 0; height: 0; overflow: hidden; margin: 0; }"
            # Lo mismo con los bloques que solo traen un <style> (alto 0 pero cada uno suma el hueco): ~80 px arriba (Edu, 19/12).
            "[data-testid='stElementContainer']:has(> [data-testid='stMarkdown'] [data-testid='stMarkdownContainer'] > style:only-child)"
            " { position: absolute; width: 0; height: 0; overflow: hidden; margin: 0; }</style>", unsafe_allow_html=True)
_FIESTA_FONDO = ("<style>[data-testid='stElementContainer']:has(.fiesta-fondo) { position: absolute; width: 0; height: 0; margin: 0; }"
                 " .fiesta-fondo { position: fixed; left: 0; right: 0; bottom: 0; height: 16vh; z-index: 0; pointer-events: none;"
                 " display: flex; align-items: flex-end; justify-content: center; overflow: hidden; }"
                 # las luces van difusas; el texto, suave pero legible
                 " .fiesta-fondo::before { content: ''; position: absolute; inset: -20px; filter: blur(9px); opacity: .35;"
                 " background: radial-gradient(circle at 10% 80%,#ff5252 0 26px,transparent 27px), radial-gradient(circle at 32% 60%,#ffd54f 0 20px,transparent 21px),"
                 " radial-gradient(circle at 54% 85%,#66bb6a 0 28px,transparent 29px), radial-gradient(circle at 74% 55%,#ffd54f 0 22px,transparent 23px),"
                 " radial-gradient(circle at 92% 82%,#ff5252 0 24px,transparent 25px); }"
                 " .fiesta-fondo span { position: relative; font-size: 1.5rem; font-weight: 800; color: rgba(127,29,29,.55);"
                 " padding-bottom: .5rem; font-family: Georgia, serif; text-shadow: 0 0 6px rgba(255,255,255,.8); }"
                 # PC / pantalla grande: abajo, en el espacio libre debajo de las estrellas (Edu, 28/12/2026: el reloj a la izquierda lo tapaba)
                 " @media (min-width: 900px) { .fiesta-fondo { right: 0; left: 0; top: auto; bottom: 1vh; width: auto; height: 12vh; overflow: visible;"
                 " align-items: center; text-align: center; } .fiesta-fondo span { font-size: 2rem; padding: 0; line-height: 1.3; } }"
                 # Celular: no flota arriba de las estrellas de la encuesta; queda al final de la página, abajo de todo (Edu, 30/12/2026)
                 " @media (max-width: 899px) { [data-testid='stElementContainer']:has(.fiesta-fondo) { position: static; width: auto; height: auto; order: 9998; }"
                 " .fiesta-fondo { position: relative; height: auto; min-height: 3.5rem; overflow: visible; } }</style>"
                 "<div class='fiesta-fondo' translate='no'><span>🎄 ¡Felices Fiestas! 🎁</span></div>")
if seccion_precios.FESTIVO and links_propios.activo(links_propios.CLIENTES) and not st.session_state.get("entro"):
    # Edu, 24/12/2026: en Auto Consultas Clientes "Felices Fiestas" pasa a fondo difuso, sin ocupar lugar
    st.markdown(_FIESTA_FONDO, unsafe_allow_html=True)
elif seccion_precios.FESTIVO:  # Edu, 20/12/2026: "Felices Fiestas" abajo de todo (antes del número de versión), en todos los links y perfiles
    st.markdown(seccion_precios._CINTA_FESTIVA + "<style>[data-testid='stElementContainer']:has(.cinta-fiestas) { order: 9998; }"
                " .cinta-fiestas { margin: 1.5rem 0 .5rem !important; }</style>", unsafe_allow_html=True)
if seccion_precios.FESTIVO and nuevo_anio.NUEVO_ANIO:  # Edu, 31/12/2026: cuenta regresiva al 2027 dentro del cartel, y "¡Feliz 2027!" a las 00:00
    components.html(nuevo_anio.SCRIPT, height=0)
if _PUBLICO_SIMPLE:  # Consulta de precios / Verificador (Edu, 18/12/2026): encabezado chico, que no maree
    links_propios.aplicar("clientes" if links_propios.activo(links_propios.CLIENTES) else "precios")
    seccion_precios.LOGO_PUBLICO = (
        f"""<div class="logo-publico" style="display:flex;align-items:center;gap:.6rem;font-size:1.15rem;font-weight:700;color:#33691E">
        {f'<img src="data:image/png;base64,{en_base64(ICONO)}" alt="" style="height:2rem;width:2rem">' if ICONO.exists() else '💊'}
        <span>Farmacia La Esquina · Sucursal MITRE</span></div>""")
elif not links_propios.planilla_activa():  # la planilla simple (?planilla) no lleva el título grande
    if ICONO.exists():
        st.markdown(
            f"""<h1 style="display:flex;align-items:center;gap:.5rem;padding-bottom:.9rem">
            <img src="data:image/png;base64,{en_base64(ICONO)}" alt="" style="height:1.4em;width:1.4em">
            <span style="line-height:1.1">App Compa IA<br>F La Esquina</span></h1>""",
            unsafe_allow_html=True,
        )
    else:
        st.title("💊 App Compa IA  \nF La Esquina")



# Edu, 27/12/2026: el rótulo "« ☰ Menú" (abierto y cerrado) es el mismo en todos los links y en la app principal.
ROTULO_MENU = links_propios.ESTILO_ROTULO_MENU


def secretos() -> dict:
    """Lee la configuración secreta de la nube (.streamlit/secrets.toml o el panel de
    Streamlit Cloud). En la PC normalmente no existe, y entonces devuelve {}."""
    try:
        return st.secrets.to_dict()
    except Exception:
        return {}


def clave_del_padron() -> str:
    """padron_clave de Secrets. También la encuentra si quedó pegada debajo de una sección [algo]
    (en TOML, todo lo que va después de [algo] pertenece a esa sección)."""
    datos = secretos()
    if datos.get("padron_clave"):
        return str(datos["padron_clave"]).strip()
    for valor in datos.values():
        if isinstance(valor, dict) and valor.get("padron_clave"):
            return str(valor["padron_clave"]).strip()
    return ""


# Botón "Escanear código o producto" del Asistente. Apagado hasta tener los códigos cargados;
# se prende en Secrets con  escaneo_activo = true  (el código del lector queda intacto).
ESCANEO_ACTIVO = str(secretos().get("escaneo_activo", False)).strip().lower() in ("true", "1", "si", "sí")

AVISO_ISSPSE = ("🧾 **ISSPSE (indicación de Germán, ROC):** en **mostrador** imprimí la **validación**; en **caja/perfumería**, "
                "una **copia de la factura**. Adjuntala con las **recetas diarias** para auditoría.")

# Reglas de venta de productos puntuales (se muestran arriba de la búsqueda, haya o no stock cargado).
# Se activan si lo buscado, o el laboratorio de lo encontrado en ofertas/vademécum, tiene alguna de las palabras.
# Para sumar otra: agregar una línea con las palabras (sin tildes, en minúscula) y el texto.
REGLAS_PRODUCTO = [
    # Pedido de Edu, 28/11/2026: no se pueden traer de otras sucursales para completar la receta o la venta.
    (("lotoquis", "lotoquiz", "rubifen", "concerta", "ritalin", "luminal", "consiv", "dolofrix", "codelasa"),
     "🚫 **No se trae de otra sucursal** (Lotoquis, Rubifen, Concerta, Ritalina, Luminal, Consiv, Dolofrix, Codelasa): "
     "si **no hay stock** para completar la receta o la venta, enviá al paciente/cliente a la "
     "**sucursal más cercana con stock**."),
    (("lotoquis", "lotoquiz"),
     "💊 **Lotoquis (anticonvulsivo):** además, **no se puede pedir por droguería**."),
    # Pedido de Edu, 28/11/2026.
    (("dominguez",),
     "🏷️ **Laboratorio Domínguez:** a **todos** sus productos se les aplica **descuento**."),
    # Pedido de Edu, 28/11/2026: cuando pregunten por la pastilla del día después.
    (("dia despues", "dia siguiente", "anticonceptivo de emergencia", "anticonceptiva de emergencia",
      "segurite", "7798084688063"),
     "💊 **Pastilla del día después (anticonceptivo de emergencia):** **Segurite** · código **7798084688063**.",
     "info"),
    # Dato de Edu, 30/11/2026 (sin % ni condiciones todavía).
    (("u24", "u 24"),
     "💳 **U24:** recibimos descuento con **U24**.",
     "info"),
]


def _es_de_descuento(texto: str) -> bool:
    """Descuento del laboratorio (🏷️, 💳): va plegado abajo. Lo demás (no se trae de otra sucursal, no se pide por
    droguería, pastilla del día después) siempre queda a la vista (Edu, 29/12/2026)."""
    return texto.startswith(("🏷️", "💳"))


def reglas_del_producto(pregunta: str, laboratorios: list[str] = (), descuentos: bool | None = None) -> list[str]:
    """Los avisos de REGLAS_PRODUCTO que corresponden a lo buscado o al laboratorio de lo encontrado.
    descuentos: None = todos, True = solo los de descuento, False = solo los que advierten algo."""
    p = consultas.normalizar(" ".join([pregunta, *laboratorios]))
    textos = [regla[1] for regla in REGLAS_PRODUCTO if any(w in p for w in regla[0])]
    return textos if descuentos is None else [t for t in textos if _es_de_descuento(t) == descuentos]


@st.cache_data(show_spinner=False)
def codigos_de_operacion(_modificado: float) -> list:
    return codigos_operacion.leer()


def _mtime_codigos() -> float:
    return codigos_operacion.ARCHIVO.stat().st_mtime if codigos_operacion.ARCHIVO.exists() else 0


def mostrar_codigos_operacion(pregunta: str, laboratorios: list[str] = ()) -> None:
    """Si el producto es de un laboratorio de la tabla del cartel naranja, muestra su código de operación de Zafiro."""
    filas = codigos_operacion.buscar(codigos_de_operacion(_mtime_codigos()), pregunta, list(laboratorios))
    if not filas:
        return
    with st.container(border=True):
        st.markdown(f"**🧾 Código de operación de Zafiro: {filas[0].laboratorio}**")
        for f in filas:
            st.caption(f.operacion + ("" if f.confirmado else " · ⚠️ código a confirmar"))
            st.code(f.codigo, language=None)  # el ícono de copiar queda a mano


# Edu, 22/12/2026: íconos de colores y con gracia en todos los ☰ (iguales en todos los links y sesiones).
IC = {"perfil": "👤", "organigrama": "🧭", "marcaje": "🕒", "precios": "🖥️", "entrada": "📥", "tablero": "📊", "experiencia": "😊", "german": "📣", "trazabilidad": "📷", "ti": "🧑‍💻", "apps": "🚀",
      "codigos": "🧾", "wifi": "📶", "escaner": "🔎", "sesion": "🔑", "clientes": "🛒", "equipo": "💲",
      "planilla": "📋", "mostrador": "🧑‍⚕️", "otros": "🔗", "salir": "🚪", "inicio": "🏠"}  # un solo lugar: todos los ☰ usan estos íconos (Edu, 28/12/2026)


def estilo_trazabilidad() -> str:
    """"Control de trazabilidad" con los dibujos de Fernanda y Claudia, una cámara (ícono) y un anotador (Edu, 22/12/2026)."""
    def dibujo(nombre: str) -> str:
        ruta = IMAGENES / "avatares" / nombre
        return "data:image/svg+xml;base64," + base64.b64encode(ruta.read_bytes()).decode() if ruta.exists() else ""
    return ("<style>[data-testid='stSidebar'] .st-key-menu_modo_trazabilidad button p::before {"
            " content:''; display:inline-block; width:3.1em; height:1.7em; vertical-align:middle; margin-right:.45em;"
            " background: url(" + dibujo("fernanda.svg") + ") left center/1.7em 1.7em no-repeat,"
            " url(" + dibujo("claudia.svg") + ") right center/1.7em 1.7em no-repeat; }"
            " [data-testid='stSidebar'] .st-key-menu_modo_trazabilidad button p::after { content:' 📝'; }</style>")


def estilo_precios() -> str:
    """"Gestión de Precios": una PC (ícono), la pistola de precios dibujada y un 💲 al final (Edu, 22/12/2026)."""
    pistola = ("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 48 40'>"
               "<path d='M4 6h30a6 6 0 0 1 6 6v6H4z' fill='%233b82f6'/><rect x='4' y='6' width='30' height='6' rx='3' fill='%2360a5fa'/>"
               "<path d='M22 18h14l-4 18a3 3 0 0 1-3 2h-4a3 3 0 0 1-3-3z' fill='%23475569'/>"
               "<rect x='1' y='9' width='5' height='7' rx='1.5' fill='%23ef4444'/>"
               "<path d='M0 12.5h-0' stroke='%23ef4444'/><path d='M0 4l6 4M0 21l6-4' stroke='%23ef4444' stroke-width='2' stroke-linecap='round'/>"
               "</svg>")
    # Edu, 29/12/2026: "Precios actualizados desde Zafiro: dd/mm/aaaa" va DENTRO del botón, debajo del nombre (así la flecha ↗
    # de "abrir en otra ventana" ya no cae encima del cartel, en ningún menú).
    cartel = zafiro.cartel_actualizado().replace("\\", "").replace('"', "")
    despues = f" 💲\\A{cartel}" if cartel else " 💲"
    return ("<style>[data-testid='stSidebar'] [class*='st-key-menu_herramientas_precios'] summary p::before {"
            " content:''; display:inline-block; width:1.7em; height:1.4em; vertical-align:middle; margin-right:.4em;"
            " background:url(\"data:image/svg+xml;utf8," + pistola + "\") center/contain no-repeat; }"
            " [data-testid='stSidebar'] [class*='st-key-menu_herramientas_precios'] summary p { white-space: pre-line !important; }"
            " [data-testid='stSidebar'] [class*='st-key-menu_herramientas_precios'] summary p::after { content:\"" + despues
            + "\"; display:inline; font-size:1rem; font-weight:700; color:#1B5E20; line-height:1.35; }</style>")


ESTILO_FLECHAS_MENU = ("<style>[data-testid='stSidebar'] [class*='st-key-menu_fila_'] { position: relative; gap: 0 !important; }"
                       " [data-testid='stSidebar'] [class*='st-key-menu_fila_'] [data-testid='stElementContainer']:has(.abrir-vent)"
                       " { position: static; height: 0; min-height: 0; margin: 0; }"
                       " [data-testid='stSidebar'] .abrir-vent { position: absolute; right: .45rem; top: 50%; transform: translateY(-50%);"
                       " width: 2.4rem; height: 2.2rem; display: flex; align-items: center; justify-content: center; border-radius: .7rem;"
                       " font-size: 1.35rem; font-weight: 800; color: #5d3a6b !important; text-decoration: none !important; z-index: 3;"
                       " background: #f3ecf6; }"
                       " [data-testid='stSidebar'] .abrir-vent.con-flecha { right: 2.7rem; top: 1.4rem; }"
                       # App instalada (ventana propia, --app): la ↗ abriría Chrome, así que ahí no se muestra (Edu, 29/12/2026).
                       " @media (display-mode: standalone), (display-mode: minimal-ui), (display-mode: fullscreen), (display-mode: window-controls-overlay)"
                       " { [data-testid='stSidebar'] .abrir-vent { display: none !important; }"
                       " [data-testid='stSidebar'] [class*='st-key-menu_fila_'] button, [data-testid='stSidebar'] [class*='st-key-menu_fila_'] summary"
                       " { padding-right: .8rem !important; } }"
                       " [data-testid='stSidebar'] [class*='st-key-menu_fila_'] button, [data-testid='stSidebar'] [class*='st-key-menu_fila_'] summary"
                       " { padding-right: 3.6rem !important; }"
                       " [data-testid='stSidebar'] .st-key-menu_fila_modo_precios summary { padding-right: 5.8rem !important; }"
                       # Lista pareja: ícono y texto a la izquierda en todas las opciones (Edu, 28/12/2026).
                       " [data-testid='stSidebar'] button, [data-testid='stSidebar'] summary, [data-testid='stSidebar'] a[data-testid^='stBaseLinkButton']"
                       " { justify-content: flex-start !important; text-align: left !important; }"
                       " [data-testid='stSidebar'] button p, [data-testid='stSidebar'] summary p, [data-testid='stSidebar'] a[data-testid^='stBaseLinkButton'] p"
                       " { text-align: left !important; }"
                       " [data-testid='stSidebar'] button > div { justify-content: flex-start !important; width: 100%; }"
                       " [data-testid='stSidebar'] button > div > span { justify-content: flex-start !important; flex: 1 1 auto; }"
                       " [data-testid='stSidebar'] button [data-testid='stMarkdownContainer'] { flex: 1 1 auto; }"
                       " [data-testid='stSidebar'] .st-key-salir_perfil button, [data-testid='stSidebar'] .st-key-salir_planilla button"
                       " { justify-content: center !important; }"
                       " [data-testid='stSidebar'] [class*='st-key-salir_'] button > div, [data-testid='stSidebar'] [class*='st-key-salir_'] button > div > span"
                       " { justify-content: center !important; }</style>")


def estilo_menu_angosto() -> str:
    """Con el ☰ angosto (compu con la barra achicada) los dibujos extra del menú se esconden y los íconos no pisan el texto
    (Edu, 22/12/2026)."""
    return (ESTILO_FLECHAS_MENU + "<style>[data-testid='stSidebarContent'] { container-type: inline-size; }"
            " [data-testid='stSidebar'] a[data-testid^='stBaseLinkButton'], [data-testid='stSidebar'] button, [data-testid='stSidebar'] summary"
            " { gap: .4rem; }"
            " [data-testid='stSidebar'] [data-testid='stIconEmoji'], [data-testid='stSidebar'] [data-testid='stExpanderIcon']"
            " { flex: none; }"
            " [data-testid='stSidebar'] a[data-testid^='stBaseLinkButton'] p, [data-testid='stSidebar'] button p { min-width: 0; overflow-wrap: anywhere; }"
            " @container (max-width: 200px) { [data-testid='stSidebar'] summary p::before, [data-testid='stSidebar'] summary p::after,"
            " [data-testid='stSidebar'] [class*='st-key-menu_modo_'] button p::before, [data-testid='stSidebar'] [class*='st-key-menu_modo_'] button p::after"
            " { display: none !important; } }</style>")


def estilo_equipo_ti() -> str:
    """Botón "Equipo TI" con el estilo de la página de los técnicos (violeta con brillo, Edu, 22/12/2026)."""
    return ("<style>[data-testid='stSidebar'] a[data-testid^='stBaseLinkButton'][href*='vercel'],"
            " [data-testid='stSidebar'] a[data-testid^='stBaseLinkButton'][href*='ticket']"
            " { background: linear-gradient(135deg,#8b5cf6,#6d4be8) !important; border: 2px solid #c4b5fd !important;"
            " box-shadow: 0 0 14px rgba(139,92,246,.55); color: #fff !important; border-radius: 14px !important; }"
            " [data-testid='stSidebar'] a[data-testid^='stBaseLinkButton'][href*='vercel'] p,"
            " [data-testid='stSidebar'] a[data-testid^='stBaseLinkButton'][href*='ticket'] p { color: #fff !important; font-weight: 800; }</style>")


def estilo_reporte_german() -> str:
    """CSS del desplegable "Reportar a Germán": junto al megáfono va el dibujo de Germán ROC al principio del nombre
    y un anotador al final (Edu, 22/12/2026)."""
    ruta = IMAGENES / "avatares" / "german_roc.svg"
    dibujo = base64.b64encode(ruta.read_bytes()).decode() if ruta.exists() else ""
    return ("<style>[data-testid='stSidebar'] [class*='st-key-menu_tipos_reporte'] summary p::before,"
            " [data-testid='stSidebar'] .st-key-menu_reporte_german_pl summary p::before {"
            " content:''; display:inline-block; width:1.7em; height:1.7em; border-radius:50%; margin-right:.45em;"
            " vertical-align:middle; background:url(data:image/svg+xml;base64," + dibujo + ") center/cover no-repeat; }"
            " [data-testid='stSidebar'] [class*='st-key-menu_tipos_reporte'] summary p::after,"
            " [data-testid='stSidebar'] .st-key-menu_reporte_german_pl summary p::after { content:' 📝'; }</style>")


def menu_otros_links(actual: str | None, con_planilla: bool = False, clave: str = "menu_otros_links") -> None:
    """Desplegable del ☰ con los íconos de colores de los otros links (Edu, 26/12/2026). Va en el menú de todos los links
    menos el de clientes. La Planilla (trazabilidad) solo con con_planilla=True: la ven solo las farmacéuticas y Omar."""
    filas = ""
    for _k, _nombre, _url in links_propios.links_del_menu(actual, con_planilla):
        _ruta = IMAGENES / "iconos_links" / f"{_k}.png"
        if _ruta.exists():
            filas += (f'<a class="otro-link" href="{_url}" target="_blank" rel="noopener"><img src="data:image/png;base64,{en_base64(_ruta)}" alt="">'
                      f'<span>{html.escape(_nombre)}</span></a>')
    if not filas:
        return
    with st.expander("Otros links", icon=IC["otros"], key=clave):
        st.markdown(f'<div class="otros-links" translate="no">{filas}</div>'
                    "<style>.otros-links { display: flex; flex-direction: column; gap: .45rem; padding-bottom: .6rem; }"
                    ".otro-link { display: flex; align-items: center; gap: .6rem; text-decoration: none !important; color: inherit !important;"
                    " font-weight: 700; padding: .2rem; border-radius: .7rem; }"
                    ".otro-link:hover { background: #0000000d; }"
                    ".otro-link img { width: 2.4rem; height: 2.4rem; border-radius: .6rem; box-shadow: 0 1px 4px #0003; }</style>",
                    unsafe_allow_html=True)


def machete_wifi() -> None:
    """Edu, 21/12/2026: desplegable del ☰ con el cartel/QR del WiFi de la farmacia (red y contraseña a la vista)."""
    foto = IMAGENES / "cartel_wifi.jpg"
    if foto.exists():
        with st.expander("WiFi de la farmacia (QR)", icon=IC["wifi"]):
            st.image(str(foto), use_container_width=True)


def machete_codigos_operacion() -> None:
    """Códigos de operación por laboratorio/proveedor en un desplegable: un toque en el código lo copia solo
    (SCRIPT_COPIAR copia cualquier st.code al tocarlo)."""
    filas = codigos_de_operacion(_mtime_codigos())
    if not filas:
        return
    with st.expander("Codigos Dto.% Laboratorio/Proveed.", icon=IC["codigos"]):
        ayuda_oculta("Para cargar en Zafiro las ofertas del mes de cada laboratorio (cartel naranja de la farmacia). "
                     "Tocá un código y se copia solo.")
        ultimo = None
        for f in filas:
            if f.laboratorio != ultimo:
                st.markdown(f"**{f.laboratorio}**" + (f" <small>({', '.join(f.marcas)})</small>" if f.marcas else ""),
                            unsafe_allow_html=True)
                ultimo = f.laboratorio
            st.caption(f.operacion + ("" if f.confirmado else " · ⚠️ a confirmar"))
            st.code(f.codigo, language=None)


def mostrar_avisos_del_producto(pregunta: str, laboratorios: list[str] = ()) -> None:
    """Avisos del laboratorio y código de operación de Zafiro: debajo del producto y plegados en UN desplegable,
    así lo primero que se ve es el producto con su precio y su oferta (Edu, 29/12/2026)."""
    avisos = reglas_del_producto(pregunta, laboratorios, descuentos=True)
    filas = codigos_operacion.buscar(codigos_de_operacion(_mtime_codigos()), pregunta, list(laboratorios))
    if not (avisos or filas):
        return
    with st.expander(f"📋 Descuentos y códigos de este producto ({len(avisos) + len(filas)})", expanded=False):
        mostrar_reglas(pregunta, laboratorios, descuentos=True)
        mostrar_codigos_operacion(pregunta, laboratorios)


def mostrar_reglas(pregunta: str, laboratorios: list[str] = (), descuentos: bool | None = None) -> bool:
    """Muestra los avisos (en rojo las reglas de venta, en azul los datos informativos). True si mostró alguno."""
    tipos = {regla[1]: (regla[2] if len(regla) > 2 else "error") for regla in REGLAS_PRODUCTO}
    avisos = reglas_del_producto(pregunta, laboratorios, descuentos)
    for texto in avisos:
        (st.info if tipos[texto] == "info" else st.error)(texto)
    return bool(avisos)


# Botón "Psicotrópicos y estupefacientes" (pedido de Edu, 28/11/2026). Drogas y laboratorios: del sistema
# de la farmacia (capturas de Edu) o, donde dice "a confirmar", sin dato cargado todavía.
CONTROLADOS_ETIQUETA = "💊 Psicotrópicos y estupefacientes (ANMAT)"
CONTROLADOS = [
    ("Lotoquis", "Difenilhidantoinato de calcio (Simple) · con fenobarbital (Lotoquis y Lotoquis 5)", "Beta"),
    ("Rubifen", "Metilfenidato", "a confirmar"),
    ("Concerta", "Metilfenidato", "a confirmar"),
    ("Ritalina", "Metilfenidato", "a confirmar"),
    ("Consiv", "Metilfenidato", "Raffo"),
    ("Luminal", "Fenobarbital", "a confirmar"),
    ("Dolofrix", "Codeína + paracetamol (Forte, 30 mg) · tramadol (Tram) · tramadol + paracetamol (Plus) · "
                 "diclofenac + codeína (Plus 50)", "Richmond"),
    ("Codelasa", "a confirmar", "a confirmar"),
]


# Contraseña para entrar a la app (pedido de Edu, 24/11/2026). Se activa poniendo en Secrets
#   clave_app = "la-clave"
# Sin esa línea la app abre como siempre. Se pide una vez por sesión del navegador.
CLAVE_APP = str(secretos().get("clave_app", "")).strip()
# Contraseña de la pestaña 🏷️ Precios (pedido de Edu, 29/11/2026): en Secrets  clave_precios = "la-clave".
# Una sola clave por persona: si la app pide clave_app, ahí también sirve clave_precios y entra solo a Precios.
CLAVE_PRECIOS = str(secretos().get("clave_precios", "")).strip()
# 2/12/2026 (pedido de Edu): el cursor ya está en la caja al abrir, y apenas la contraseña está bien entra sola,
# sin tocar Entrar ni Enter. Cómo: al dejar de escribir un instante, la página manda un Enter "de mentira" que
# solo prueba la clave; si está mal no muestra nada (sigue escribiendo). El aviso "incorrecta" sale solo con Entrar.
SCRIPT_PEGAR = "<script>\nconst doc = window.parent.document;\n\n// Al pegar (Ctrl+V o pegar del celular) la búsqueda arranca sola, sin Enter (pedido de Edu, 11/12/2026).\n// Un solo \"escuchador\": se saca el anterior en cada recarga.\nfunction al_pegar(e) {\n  const caja = e.target;\n  if (!caja.closest || !caja.closest('.st-key-pistola, .st-key-buscador')) return;\n  setTimeout(() => {\n    if (!(caja.value || '').trim()) return;\n    caja.dispatchEvent(new KeyboardEvent('keydown', {key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true}));\n  }, 250);\n}\nif (window.parent.__pegar_auto) doc.removeEventListener('paste', window.parent.__pegar_auto, true);\nwindow.parent.__pegar_auto = al_pegar;\ndoc.addEventListener('paste', al_pegar, true);\n</script>"

SCRIPT_CLAVE_SOLA = """
<script>
const doc = window.parent.document;
let vueltas = 0;
const buscar = setInterval(() => {  // la caja puede aparecer un poquito después que este código
  const caja = doc.querySelector('.st-key-clave_ingresada input');
  if (!caja && ++vueltas < 50) return;
  clearInterval(buscar);
  if (!caja || caja.dataset.sola) return;
  caja.dataset.sola = '1';
  caja.setAttribute('autocomplete', 'current-password');
  if (!caja.value) caja.focus();
  let reloj = null;
  caja.addEventListener('input', () => {
    clearTimeout(reloj);
    if (!caja.value.trim()) return;
    reloj = setTimeout(() => caja.dispatchEvent(new KeyboardEvent('keydown',
      {key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true})), 500);
  });
}, 200);
</script>
"""


# Perfiles (pedido de Edu, 4/12/2026): cada contraseña abre la app con lo que ve ese perfil (perfiles.py).
# Las contraseñas van en Secrets: clave_app (Mostrador), clave_farmaceuticas, clave_german, clave_omar y
# clave_precios (Perfumería y Caja). Con la de un perfil, adentro no se vuelve a pedir otra clave.
CLAVES_PERFILES = perfiles.claves_cargadas(secretos())
# 17/12/2026 (Edu): la contraseña de cada persona es su nombre (perfiles.ENTRADAS), ya no "Mitre" (clave_app).
# La pantalla de entrada se pide si hay alguna contraseña de perfil en Secrets (como antes, sin ninguna la app
# abre como siempre); y, con ella, todos los perfiles quedan protegidos y se entra con el nombre.
# La entrada se pide si está clave_app o clave_omar (las claves sueltas de cada sección siguen como antes).
if "Mostrador" in CLAVES_PERFILES or "Omar" in CLAVES_PERFILES:
    CLAVES_PERFILES = {n: CLAVES_PERFILES.get(n, "") for n in perfiles.PERFILES}
else:
    CLAVES_PERFILES = {}


PERFILES_LINK_PRINCIPAL = getattr(perfiles, "PERFILES_LINK_PRINCIPAL", ("Omar", "Germán")) if not secretos().get("entran_todos_los_perfiles") else tuple(perfiles.PERFILES)  # el secreto es solo para las pruebas


def _probar_clave(con_aviso: bool) -> None:
    escrita = st.session_state.get("clave_ingresada")
    nombre, persona = perfiles.buscar(escrita, secretos()), None
    if links_propios.activo(links_propios.MOSTRADOR) or links_propios.activo(links_propios.PRECIOS):
        nombre = None  # links propios: solo con el nombre de las personas de ese link
    if not nombre:  # entra con su nombre como contraseña (Edu, 17/12/2026)
        nombre, persona = perfiles.buscar_nombre(escrita) or (None, None)
    if nombre and links_propios.activo(links_propios.MOSTRADOR) and persona not in links_propios.PERSONAS_MOSTRADOR:
        nombre = None
    if links_propios.activo(links_propios.PRECIOS):  # Precios Equipo Mitre: solo las 9 personas de Perfu/Caja/Repo
        nombre = None if persona not in links_propios.personas_precios() else nombre
    # Edu, 19/12/2026: en el link principal solo entran Omar y Germán ROC; los demás usan sus links propios.
    if (nombre and not links_propios.activo(links_propios.MOSTRADOR) and not links_propios.activo(links_propios.PRECIOS)
            and nombre not in PERFILES_LINK_PRINCIPAL):
        nombre = None
    if nombre:
        st.session_state.update(perfiles.al_entrar(nombre, persona))
        st.session_state["recordar"] = bool(st.session_state.get("recordar_celu"))
        if links_propios.activo(links_propios.PRECIOS):  # Edu, 19/12/2026: queda en el inicio (Asistente + reloj), no abre una sección
            for _k in ("modo_trazabilidad", "modo_precios", "modo_german"):
                st.session_state.pop(_k, None)
        # 7/12/2026 (Edu): el Asistente va primero en todos los perfiles, así que la pantalla ya no baja sola a la
        # sección que se abre al entrar (queda abierta, debajo del Asistente).
    else:
        st.session_state["clave_mal"] = con_aviso


def _entrar_por_dibujo(persona: str | None) -> None:
    """Precios Equipo Mitre: al tocar su dibujo, la persona inicia sesión con su perfil (Edu, 19/12/2026)."""
    entrada = {v[1]: v[0] for v in perfiles.ENTRADAS.values()}
    nombre = links_propios.perfil_del_link() or entrada.get(persona or "")  # Mostrador Web y Caja: su propio perfil
    if nombre and persona in links_propios.personas_precios():
        st.session_state.update(perfiles.al_entrar(nombre, persona))
        for _k in ("modo_trazabilidad", "modo_precios", "modo_german"):
            st.session_state.pop(_k, None)
        st.session_state["_cerrar_menu"] = True  # el ☰ se cierra solo al elegir el avatar (Edu, 19/12/2026)


def _salir_del_perfil() -> None:
    st.session_state["borrar_ficha"] = True  # la compu deja de recordar el perfil
    st.session_state["borrar_persona"] = True
    en_linea.salir()  # deja de figurar en línea enseguida
    for k in ("entro", "perfil", "precios_ok", "solo_precios", "farmaceutica_ok", "german_ok", "validar_ok",
              "clave_ingresada", "usuario", "modo_trazabilidad", "modo_precios", "modo_german",
              "persona_activa", "entro_con_nombre", "pedido_de", "quien_precios", "activa_entrada", "activa"):
        st.session_state.pop(k, None)
    for k in [k for k in st.session_state if re.match(r"(usuario|pedido_de|quien_precios|activa_entrada|activa)_\d+$", str(k))]:
        st.session_state.pop(k, None)  # los botones de personas, sin nadie marcado
    st.session_state.pop("ficha_puesta", None)


# 12/12/2026 (Edu): si Chrome descarta la pestaña o se corta la conexión, la sesión se pierde y pedía la clave de
# nuevo. Ahora al entrar queda una ficha firmada (12 h) en la dirección y en el navegador de esa compu; al volver,
# entra solo. Se borra con Salir y deja de valer si se cambia la contraseña.
_FICHA = "trz_ficha"  # nombre de la cookie (la ficha firmada)
# 27/12/2026: el marco donde corre el código (srcdoc con sandbox) NO puede mover la página (location.replace queda
# bloqueado), así que la ficha guardada en el celular se pasa por un campo escondido de Streamlit, como la clave.
SCRIPT_RECORDAR = """<script>try{
const p=window.parent, d=p.document, f=p.localStorage.getItem('trz_ficha');
if(f){let n=0; const t=setInterval(()=>{
  const i=d.querySelector('.st-key-ficha_celu input');
  if(!i&&++n<60) return; clearInterval(t);
  if(!i||i.dataset.hecho) return; i.dataset.hecho='1';
  Object.getOwnPropertyDescriptor(p.HTMLInputElement.prototype,'value').set.call(i,f);
  i.dispatchEvent(new p.Event('input',{bubbles:true}));
  i.dispatchEvent(new p.KeyboardEvent('keydown',{key:'Enter',code:'Enter',keyCode:13,which:13,bubbles:true}));
  i.blur();
},200);}
}catch(e){}</script>"""
# Pasar de un link a otro sin elegir el avatar de nuevo (Edu, 27/12/2026): el nombre de la última persona queda en el
# celular (no es una clave: es lo mismo que tocar su avatar) y el link de destino la usa solo si esa persona está
# habilitada ahí. La app principal y Archivados siguen con su clave; Clientes no tiene persona.
SCRIPT_PERSONA = """<script>try{
const p=window.parent, d=p.document, v=p.localStorage.getItem('trz_persona');
if(v){let n=0; const t=setInterval(()=>{
  const i=d.querySelector('.st-key-persona_celu input');
  if(!i&&++n<60) return; clearInterval(t);
  if(!i||i.dataset.hecho) return; i.dataset.hecho='1';
  Object.getOwnPropertyDescriptor(p.HTMLInputElement.prototype,'value').set.call(i,v);
  i.dispatchEvent(new p.Event('input',{bubbles:true}));
  i.dispatchEvent(new p.KeyboardEvent('keydown',{key:'Enter',code:'Enter',keyCode:13,which:13,bubbles:true}));
  i.blur();
},200);}
}catch(e){}</script>"""
SCRIPT_BORRAR_PERSONA = """<script>try{window.parent.localStorage.removeItem('trz_persona')}catch(e){}</script>"""
SCRIPT_BORRAR_FICHA = """<script>try{window.parent.localStorage.removeItem('trz_ficha')}catch(e){}</script>"""
_COOKIE = "path=/; max-age=%d; samesite=none; secure" % (perfiles.HORAS_RECORDAR * 3600)
_acaba_de_salir = st.session_state.pop("borrar_ficha", False)
if _acaba_de_salir:
    st.query_params.pop("f", None)
    components.html(f"<script>for(const d of [window.parent.document,document])try{{d.cookie='{_FICHA}=; path=/; max-age=0; samesite=none; secure'}}catch(e){{}}"
                    f"try{{window.parent.localStorage.removeItem('{_FICHA}')}}catch(e){{}}</script>",
                    height=0)
def _entrar_con_ficha(origen: str | None, del_celu: bool = False) -> bool:
    """Entra con una ficha firmada y vigente (cookie o guardada en el celular). Devuelve si entró."""
    nombre = perfiles.leer_ficha(origen, secretos())
    if nombre in CLAVES_PERFILES and (nombre in PERFILES_LINK_PRINCIPAL
                                      or links_propios.activo(links_propios.MOSTRADOR)
                                      or links_propios.activo(links_propios.PRECIOS)):
        st.session_state.update(perfiles.al_entrar(nombre, perfiles.persona_de_ficha(origen)))
        if del_celu:
            st.session_state["recordar"] = True  # vino de "Recordarme": se renueva por otros 90 días
        return True
    return False


def _ficha_del_celu() -> None:
    """Llega por el campo escondido (lo llena el código de SCRIPT_RECORDAR con lo guardado en el celular)."""
    if not _entrar_con_ficha(st.session_state.get("ficha_celu"), True):
        st.session_state["ficha_mala"] = True  # vencida o anulada: se borra del celular


if CLAVES_PERFILES and not st.session_state.get("entro") and not st.session_state.get("ficha_leida"):
    st.session_state["ficha_leida"] = True  # solo al abrir; después de Salir no vuelve a entrar sola
    _entrar_con_ficha(st.context.cookies.get(_FICHA))
# Verificador de precios con enlace propio (?verificador), sin contraseña (Edu, 18/12/2026): solo consultar.
CONSULTA_PUBLICA = links_propios.activo(links_propios.CLIENTES) and not st.session_state.get("entro")  # ?consulta: solo el precio
VERIFICADOR_PUBLICO = (CONSULTA_PUBLICA or links_propios.activo(links_propios.PRECIOS)) and not st.session_state.get("entro")
# Precios Equipo Mitre (Edu, 18/12/2026): escáner arriba y, al final de la página, el Asistente completo (perfil "Equipo Mitre").
PLANILLA_PUBLICA = links_propios.planilla_activa() and not st.session_state.get("entro")
# Planilla de trazabilidad (Edu, 19/12/2026): también lleva el Asistente fijo abajo, con el mismo perfil interno.
EQUIPO_PUBLICO = (VERIFICADOR_PUBLICO and not CONSULTA_PUBLICA) or PLANILLA_PUBLICA
if (CLAVES_PERFILES and not st.session_state.get("entro") and not VERIFICADOR_PUBLICO
        and not links_propios.planilla_activa()):  # la planilla simple abre sin contraseña (Edu, 18/12/2026)
    with st.container(border=True, key="caja_clave"):
        st.markdown("🔒 **Ingresá tu nombre** (es tu contraseña, en minúscula)")
        st.text_input("Contraseña", type="password", key="clave_ingresada", on_change=_probar_clave, args=(False,))
        if not (links_propios.activo(links_propios.MOSTRADOR) or links_propios.activo(links_propios.PRECIOS)):
            st.checkbox("Recordarme en este celular (hasta que toque Salir)", value=True, key="recordar_celu")
        st.button("Entrar", type="primary", use_container_width=True, key="btn_entrar", on_click=_probar_clave,
                  args=(True,))
        if st.session_state.pop("clave_mal", False):
            st.error("Contraseña incorrecta.")
    # Edu, 26/12/2026: abajo de la contraseña (Omar y Germán entran por acá como siempre), los íconos de colores de
    # cada link para abrirlo directo.
    _accesos = [("Mostrador", "mostrador", links_propios.LINK_MOSTRADOR),
                ("Mostrador Web", "mostrador_web", links_propios.LINK_MOSTRADOR_WEB),
                ("Precios Salón/Repo", "precios_equipo_mitre", links_propios.LINK_PRECIOS),
                ("Caja", "caja", links_propios.LINK_CAJA),
                ("Farmacéuticas", "planilla_trazabilidad", links_propios.LINK_PLANILLA),
                ("Consulta Clientes", "consulta_clientes", links_propios.LINK_CLIENTES)]
    _celdas = ""
    for _nombre, _arch, _url in _accesos:
        _ruta = IMAGENES / "iconos_links" / f"{_arch}.png"
        if _ruta.exists():
            _celdas += (f'<a href="{_url}" target="_blank" rel="noopener" title="{_nombre}" aria-label="{_nombre}">'
                        f'<img src="data:image/png;base64,{en_base64(_ruta)}" alt="{_nombre}"></a>')
    if _celdas:
        st.markdown('<div class="accesos-links-titulo" translate="no">Entrá directo a tu link</div>'
                    f'<div class="accesos-links" translate="no">{_celdas}</div>'
                    "<style>.accesos-links-titulo { text-align: center; font-weight: 800; color: #5d3a6b; margin: 1.2rem 0 .5rem; }"
                    ".accesos-links { display: flex; flex-wrap: wrap; gap: .8rem; justify-content: center; }"
                    ".accesos-links a { display: block; width: 5.2rem; }"
                    ".accesos-links img { width: 100%; height: auto; border-radius: 1.1rem; box-shadow: 0 2px 8px #0003; }</style>",
                    unsafe_allow_html=True)
    components.html(SCRIPT_CLAVE_SOLA, height=0)
    if not _acaba_de_salir:
        with st.container(key="ficha_celu_caja"):
            st.text_input("ficha", key="ficha_celu", label_visibility="collapsed", on_change=_ficha_del_celu)
        st.markdown("<style>.st-key-ficha_celu_caja{position:absolute;left:-9999px;height:0;overflow:hidden}</style>",
                    unsafe_allow_html=True)
        components.html(SCRIPT_BORRAR_FICHA if st.session_state.pop("ficha_mala", False) else SCRIPT_RECORDAR, height=0)
    st.stop()

PERFIL = st.session_state.get("perfil") if CLAVES_PERFILES else None
if EQUIPO_PUBLICO:
    PERFIL = perfiles.EQUIPO
# Latido (12/12/2026): cada 3 minutos avisa al servidor que la pestaña sigue abierta, para que la conexión no se
# corte por inactividad. Si igual se corta, la ficha de arriba vuelve a entrar sola.
components.html("<script>setInterval(()=>{fetch('/_stcore/health',{cache:'no-store'}).catch(()=>{})},180000);</script>",
                height=0)
if PERFIL and not st.session_state.get("ficha_puesta"):  # recién entró con la contraseña: dejar la ficha
    _recordar = bool(st.session_state.get("recordar"))
    _ficha = perfiles.hacer_ficha(PERFIL + ("~" + st.session_state["persona_activa"]
                                            if st.session_state.get("entro_con_nombre") else ""), secretos(),
                                  horas=perfiles.DIAS_RECORDAR_CELU * 24 if _recordar else None)
    if _ficha:
        st.session_state["ficha_puesta"] = True
        _cookie = _COOKIE if not _recordar else "path=/; max-age=%d; samesite=none; secure" % (perfiles.DIAS_RECORDAR_CELU * 86400)
        _guardar = (f"window.parent.localStorage.setItem('{_FICHA}','{_ficha}')" if _recordar
                    else f"window.parent.localStorage.removeItem('{_FICHA}')")
        components.html(f"<script>for(const d of [window.parent.document,document])try{{d.cookie='{_FICHA}={_ficha}; {_cookie}'}}catch(e){{}}"
                        f"try{{{_guardar}}}catch(e){{}}</script>", height=0)
_acaba_de_salir_persona = bool(st.session_state.pop("borrar_persona", False))
if _acaba_de_salir_persona:
    st.session_state.pop("persona_guardada", None)
    components.html(SCRIPT_BORRAR_PERSONA, height=0)
else:
    _persona_ahora = st.session_state.get(quien_sos.ACTIVA) or st.session_state.get("pl_quien")
    if _persona_ahora and _persona_ahora != st.session_state.get("persona_guardada") and _persona_ahora in quien_sos.cargar_usuarios():
        st.session_state["persona_guardada"] = _persona_ahora
        components.html(f"<script>try{{window.parent.localStorage.setItem('trz_persona',{json.dumps(_persona_ahora)})}}catch(e){{}}</script>",
                        height=0)
# Lo que es de un perfil sin contraseña cargada todavía se sigue viendo como antes (con su clave de adentro).
_DUENO = {"registros": "Farmacéuticas", "bandeja": "Germán", "validar": "Omar"}


def ve(que: str) -> bool:
    """Si el perfil con que se entró ve esa parte de la app."""
    if EQUIPO_PUBLICO:  # Precios Equipo Mitre: solo el Asistente, abajo del escáner
        return que == "asistente"
    if que == "farmaceuticas":  # info de trazabilidad: solo la sesión de las farmacéuticas (Edu, 7/12/2026)
        return PERFIL in (None, "Farmacéuticas", "Omar")  # Omar ve todo (Edu, 7/12); sin contraseñas (None), todo
    if que in _DUENO and _DUENO[que] not in CLAVES_PERFILES:
        return True
    if que == "precios" and not perfiles.ve_seccion_la_persona(PERFIL, "precios", st.session_state.get(quien_sos.ACTIVA)):
        return False  # Gastón y Analía (Perfu) no ven Precios (Edu, 4/12/2026)
    return perfiles.ve(PERFIL, que)


@st.dialog("🚪 ¿Seguro que querés salir?")
def _seguro_de_salir() -> None:
    st.markdown("Para volver a entrar vas a tener que poner la contraseña de nuevo.")
    c1, c2 = st.columns(2)
    if c1.button("✅ Sí, salir", key="salir_si", type="primary", use_container_width=True,
                 on_click=_salir_del_perfil):
        st.rerun()
    if c2.button("✖️ No, me quedo", key="salir_no", use_container_width=True):
        st.rerun()


def _cara_de(persona: str | None, usuarios: dict | None) -> str:
    """El dibujo de la persona (o su emoji) para la tarjeta; si todavía no eligió, el ícono del perfil."""
    if persona and usuarios and persona in usuarios:
        import avatar_propio
        propios = avatar_propio.con_propios({persona: usuarios[persona]})
        dibujo = quien_sos._dibujos(propios).get(persona)
        if dibujo:
            return f'<img src="data:image/svg+xml;base64,{dibujo}" alt="">'
        if propios[persona].get("avatar"):
            return propios[persona]["avatar"]
    return perfiles.icono(PERFIL)


def _fila_perfil(persona: str | None = None, usuarios: dict | None = None) -> None:
    """Arriba del menú: la tarjeta "Entraste como …" con el dibujo de la persona y, pegado debajo, un solo
    desplegable con ✏️ Mi dibujo y 🔄 Cambiar de usuario (Edu, 18/12/2026). 🚪 Salir va al final (_boton_salir)."""
    quien = quien_sos.sos(persona, usuarios) if persona and usuarios and persona in usuarios else ""
    with st.container(key="fila_perfil"):
        if not (persona and usuarios and persona in usuarios):
            st.markdown(f'<div class="sesion-perfil"><span class="sesion-ico">{_cara_de(persona, usuarios)}</span><span>'
                        f'<small>✅ Entraste como</small><b>{html.escape(PERFIL)}</b></span></div>',
                        unsafe_allow_html=True)
    if persona and usuarios:
        # Edu, 19/12/2026: al tocar la tarjeta con el dibujo se abre el desplegable con ✏️ y 🔄 Cambiar de usuario.
        _et = f"✅ Entraste como **{PERFIL}**" + (f" · {quien}" if quien and quien != PERFIL else "")
        with st.container(key="fila_av_arriba"):
            quien_sos.fila_de_avatares(persona, usuarios, "activa", "_arriba", en_secciones=False, compacta=True,
                                       etiqueta=_et)
    if persona and usuarios and perfiles.yo(PERFIL) == "Omar":
        en_linea.mostrar(persona, PERFIL)


def _boton_salir() -> None:
    """🚪 Salir, al final del menú (se acomoda con CSS order, así queda último aunque la página corte antes)."""
    with st.sidebar:
        if st.button(f"{IC['salir']} Salir", key="salir_perfil", width="stretch"):
            _seguro_de_salir()
    st.markdown("<style>.st-key-salir_perfil { order: 99; margin-top: 1rem; }"
                ".sesion-perfil .sesion-ico img { width: 100%; height: 100%; object-fit: cover; }"
                ".st-key-fila_perfil { margin-bottom: -.6rem; }</style>", unsafe_allow_html=True)


# Menú ☰ en TODOS los perfiles (Edu, 18/12/2026; solo Consulta clientes no lo lleva): "Entraste como", ✏️, 🔄, Salir,
# En línea y Contactos van adentro del menú ☰ de la izquierda. En el perfil Omar el inicio queda solo con el título
# y el Asistente en todos los perfiles (sin botones de sección: están en el menú).
EN_MENU = bool(PERFIL) and not EQUIPO_PUBLICO
SOLO_ASISTENTE = EN_MENU and not perfiles.escaner(PERFIL)  # inicio limpio en todos los perfiles (Edu, 18/12/2026): todo en el menú
# La flechita » de siempre, más el rótulo "☰ Menú", fijo en un costado: queda visible al bajar la pantalla y la
# flechita sirve para mostrar o esconder el menú.
if EN_MENU:
    st.markdown(ROTULO_MENU, unsafe_allow_html=True)

if PERFIL and not EQUIPO_PUBLICO:
    zona_fila_perfil = st.sidebar if EN_MENU else st.container()
    _boton_salir()
    st.markdown("<style>.st-key-salir_perfil button { min-height: 2.8rem; padding: .3rem 1.1rem; border-radius: 1rem;"
                " border: 2px solid #D64545; color: #B91C1C; } .st-key-salir_perfil button p { font-size: 1.2rem !important;"
                " font-weight: 800; } .st-key-fila_perfil { justify-content: space-between; flex-wrap: nowrap !important; }"
                ".st-key-fila_perfil > div:has(.sesion-perfil) { flex: 1 1 0 !important; min-width: 0 !important;"
                " width: auto !important; }"  # el nombre largo baja de renglón y Salir queda al lado (4/12/2026)
                ".st-key-fila_perfil > div:has(.st-key-salir_perfil) { flex: 0 0 auto !important; }"
                ".sesion-perfil { display: inline-flex; max-width: 100%; align-items: center; gap: .6rem; padding: .35rem .9rem .35rem .4rem;"
                " border-radius: 2rem; background: #F1F8E9; border: 2px solid #8BC34A; }"
                ".sesion-perfil .sesion-ico { font-size: 1.7rem; line-height: 1; background: #fff; border-radius: 50%;"
                " width: 2.5rem; height: 2.5rem; flex: 0 0 2.5rem; overflow: hidden; display: flex; align-items: center;"
                " justify-content: center; }"
                ".sesion-perfil small { display: block; font-size:1rem; color: #5b6b4a; line-height: 1.1; }"
                ".sesion-perfil b { display: block; font-size: 1.2rem; color: #33691E; line-height: 1.2; }</style>",
                unsafe_allow_html=True)
    # ¿Quién sos? apenas se pone la contraseña (pedido de Edu, 7/12/2026): se elige una vez, con las personas del
    # perfil, y ese dibujo queda fijo en todas las secciones hasta Salir. Solo se cambia con 🔄 Cambiar de usuario,
    # que está acá arriba (en las secciones ya no se vuelven a ver los dibujos). Omar y Germán entran como ellos.
    _GENTE = quien_sos.cargar_usuarios()
    _de_entrada = {n: _GENTE[n] for n in perfiles.quienes(PERFIL) if n in _GENTE}
    if perfiles.yo(PERFIL) and not st.session_state.get(quien_sos.ACTIVA):
        st.session_state[quien_sos.ACTIVA] = perfiles.yo(PERFIL)
    if perfiles.yo(PERFIL) == "Omar":  # Edu, 19/12/2026: sin farmacéuticas ni ventas en "Cambiar de usuario"
        _de_entrada = {n: _GENTE[n] for n in ("Omar",) if n in _GENTE}
    elif perfiles.yo(PERFIL):
        _de_entrada = {}
    if len(_de_entrada) == 1 and not st.session_state.get(quien_sos.ACTIVA):
        st.session_state[quien_sos.ACTIVA] = next(iter(_de_entrada))
    if _de_entrada and st.session_state.get(quien_sos.ACTIVA) not in _de_entrada:
        with zona_fila_perfil:
            _fila_perfil()
        with st.container(border=True, key="quien_entrada"):
            quien_sos.botones(_de_entrada, "activa_entrada", titulo="👋 ¿Quién sos? Tocá tu nombre")
        # Centrados y con los dibujos más grandes, en todos los perfiles (pedido de Edu, 7/12/2026).
        _q = ".st-key-quien_entrada"
        st.markdown(f"<style>{_q} [data-testid='stButtonGroup'] > div:last-child {{ justify-content: center !important;"
                    f" gap: 1rem 1.4rem !important; }}"
                    f"{_q} [data-testid='stWidgetLabel'] {{ justify-content: center; text-align: center; }}"
                    f"{_q} [data-testid='stWidgetLabel'] p {{ font-size: 1rem !important; }}"
                    f"{_q} [data-testid='stMarkdownContainer'] > p {{ text-align: center; font-size: 1.35rem; }}"
                    f"{_q} button {{ min-height: 4.4rem; border-radius: 2.4rem; padding: .35rem 1.2rem .35rem .4rem !important; }}"
                    f"{_q} button p {{ font-size: 1.25rem !important; font-weight: 700; }}"
                    f"{_q} button p::before {{ width: 3.4em !important; height: 3.4em !important; }}"
                    f"{_q} button [data-testid='stIconEmoji'] {{ font-size: 2.4em !important; }}</style>",
                    unsafe_allow_html=True)
        if st.session_state.get(quien_sos.ACTIVA) not in _de_entrada:
            st.stop()
    _arriba = _de_entrada or {n: _GENTE[n] for n in [perfiles.yo(PERFIL)] if n in _GENTE}
    with zona_fila_perfil:
        if st.session_state.get(quien_sos.ACTIVA) in _arriba:
            _fila_perfil(st.session_state[quien_sos.ACTIVA], _arriba)
        else:
            _fila_perfil()
    # 🟢 En línea: Edu lo sacó de la pantalla (18/12/2026). Solo se sigue anotando que la persona está conectada.
    if not perfiles.escaner(PERFIL):
        en_linea.latir(st.session_state.get(quien_sos.ACTIVA) or perfiles.yo(PERFIL), PERFIL)


@st.cache_resource(show_spinner="Conectando con la planilla de registros…")
def abrir_planilla(cuenta: tuple, url: str):
    import gspread

    return gspread.service_account_from_dict(dict(cuenta)).open_by_url(url).sheet1


SECRETOS = secretos()

# App con Android: los registros van a Google Sheets. Sin planilla configurada
# (app con Windows), se guardan en registros/registros.csv como siempre.
# La cuenta de servicio de Google se pega tal cual (el archivo .json entero) en
# `cuenta_google`, o como tabla [gcp_service_account].
CUENTA = SECRETOS.get("gcp_service_account") or SECRETOS.get("cuenta_google")
URL_PLANILLA = SECRETOS.get("planilla_url") or SECRETOS.get("planilla", {}).get("url", "")
if CUENTA and URL_PLANILLA:
    try:
        if isinstance(CUENTA, str):
            CUENTA = json.loads(CUENTA)
        registro.usar_planilla(abrir_planilla(tuple(sorted(CUENTA.items())), URL_PLANILLA))
        archivos_subidos.sincronizar()  # archivos que Omar subió desde la app (Zafiro, ofertas...) vuelven a su lugar
    except Exception as e:
        st.error(f"No se pudo abrir la planilla de registros de Google: {e}")
        st.stop()

ESTILO_MENU_ENCIMA = ("<style>@media (max-width: 800px) { [data-testid='stSidebar'] { position: fixed !important; top: 0; left: 0; bottom: 0;"
                      " z-index: 999995 !important; box-shadow: 4px 0 24px #0006; } }</style>")


def _oyente_cerrar_menu() -> None:
    """Edu, 19-20/12/2026: al elegir algo del ☰ Menú, el menú se cierra solo (celular), en todos los links y sesiones.
    Oyente fijo (no depende de la recarga): cierra con cada toque en un botón o enlace del menú (no en los desplegables
    ni en el cartel de WhatsApp, que se abren dentro del menú)."""
    st.markdown(ESTILO_MENU_ENCIMA, unsafe_allow_html=True)  # Edu, 28/12/2026: en el celular el menú pasa por encima, sin aplastar la página
    components.html("""<script>
const w = window.parent, doc = w.document;
if (!w.__cierraMenu2) {
  w.__cierraMenu2 = true;
  doc.addEventListener("click", (e) => {
    if (!e.target.closest) return;
    // Edu, 27/12/2026: también en la PC, y al tocar una opción del área de trabajo (ej. elegir un mensaje de la bandeja)
    // el menú se pliega para dar lugar; "☰ Menú" queda a la vista para volver a abrirlo.
    const trabajo = e.target.closest("[data-testid='stMain'] button, [data-testid='stMain'] [role='button'], [data-testid='stMain'] summary, [data-testid='stMain'] a");
    if (trabajo && !trabajo.closest("[data-testid='stSidebar']")) {
      setTimeout(() => {
        const b = doc.querySelector("[data-testid='stSidebarCollapseButton'] button");
        if (b && b.offsetParent !== null) b.click();
      }, 250);
      return;
    }
    const t = e.target.closest("[data-testid='stSidebar'] button, [data-testid='stSidebar'] a");
    if (!t || t.closest("summary, .st-key-menu_instaladores, [data-testid='stPopover'], [data-testid='stPopoverButton'], [data-testid='stSidebarCollapseButton'], [data-testid='stDownloadButton']")) return;
    setTimeout(() => {
      const b = doc.querySelector("[data-testid='stSidebarCollapseButton'] button");
      if (b && b.offsetParent !== null) b.click();
    }, 250);
  }, true);
}
// Edu, 21/12/2026: el menú abierto que no se usa se cierra solo a los 30 segundos (en todos los links y perfiles).
if (!w.__reposoMenu) {
  w.__reposoMenu = true;
  let ultimo = Date.now();
  const marca = () => { ultimo = Date.now(); };
  ["pointerdown", "pointermove", "wheel", "keydown", "touchstart", "scroll"].forEach(
    (ev) => doc.addEventListener(ev, (e) => {
      if (e.target && e.target.closest && e.target.closest("[data-testid='stSidebar']")) marca();
    }, true));
  setInterval(() => {
    const b = doc.querySelector("[data-testid='stSidebarCollapseButton'] button");
    if (!b || b.offsetParent === null) { marca(); return; }   // cerrado: se reinicia la cuenta
    if (Date.now() - ultimo > 30000) { b.click(); marca(); }
  }, 2000);
}
</script>""", height=0)
    # Edu, 27/12/2026: el menú arranca plegado también en la PC (una vez por sesión), en la app principal y en todos los links.
    if not st.session_state.get("_menu_plegado_inicio"):
        st.session_state["_menu_plegado_inicio"] = True
        st.session_state["_cerrar_menu"] = True
    if st.session_state.pop("_cerrar_menu", False):
        components.html("""<script>
/* __NONCE__ */
const doc = window.parent.document;
{
  let n = 0;
  const t = setInterval(() => {
    const b = doc.querySelector("[data-testid='stSidebarCollapseButton'] button");
    if (b) { b.click(); clearInterval(t); }
    if (++n > 20) clearInterval(t);
  }, 150);
}
</script>""".replace("__NONCE__", str(time.time())), height=0)  # contenido distinto cada vez: se vuelve a ejecutar


def _persona_del_celu(habilitadas: tuple, prefijo: str, al_elegir) -> None:
    """Igual que tocar el avatar de esa persona, pero solo si está habilitada en este link."""
    persona = st.session_state.get("persona_celu")
    if persona and persona in habilitadas:
        st.session_state[prefijo] = persona
        st.session_state[quien_sos.ACTIVA] = persona
        if al_elegir:
            al_elegir(persona)


def _pantalla_iniciar_sesion(quienes: dict | None = None, prefijo: str = "pl_precios_entrar", al_elegir=None) -> None:
    """Precios Equipo Mitre (Edu, 24/12/2026): lo primero que pide es iniciar sesión. Atrás, la pantalla difusa y
    quieta con el ícono 🔑; al tocar el avatar (sin clave) arranca todo: escáner, Asistente y menú."""
    import base64
    from pathlib import Path
    # Otra imagen y otros colores que Auto Consultas Clientes (verde menta / luces rojas y doradas), para distinguirlas de un vistazo
    foto = Path(__file__).parent / "imagenes" / ("fondo_mostrador_web.jpg" if links_propios.activo(links_propios.WEB) else "fondo_precios_a.jpg")
    fondo = ""
    if foto.exists():
        b64 = base64.b64encode(foto.read_bytes()).decode()
        if links_propios.activo(links_propios.WEB):  # Mostrador Web: ya viene difuso, sin otro blur (celular y PC)
            _pc = Path(__file__).parent / "imagenes" / "fondo_mostrador_web_pc.jpg"
            b64_pc = base64.b64encode(_pc.read_bytes()).decode() if _pc.exists() else b64
            fondo = ("[data-testid='stApp']::before { content: ''; position: fixed; inset: 0; z-index: 0; pointer-events: none;"
                     " background: linear-gradient(rgba(251,248,238,.55), rgba(251,248,238,.55)),"
                     f" url(data:image/jpeg;base64,{b64}) center/cover; }}"
                     "@media (min-width: 900px) { [data-testid='stApp']::before { background: linear-gradient(rgba(251,248,238,.55), rgba(251,248,238,.55)),"
                     f" url(data:image/jpeg;base64,{b64_pc}) center/cover; }} }}")
        else:
            fondo = ("[data-testid='stApp']::before { content: ''; position: fixed; inset: -24px; z-index: 0; pointer-events: none;"
                     " background: linear-gradient(rgba(225,238,250,.62), rgba(225,238,250,.62)),"
                     f" url(data:image/jpeg;base64,{b64}) center/cover; filter: blur(14px); }}")
    if seccion_precios.FESTIVO:  # Edu, 24/12/2026: motivos navideños difusos, en azul y plata con copos (se apaga con FESTIVO = False)
        fondo += (".fiesta-nieve { position: fixed; inset: 0; z-index: 0; pointer-events: none; overflow: hidden; }"
                  ".fiesta-nieve::before { content: ''; position: absolute; inset: -30px; filter: blur(10px); opacity: .55;"
                  " background: radial-gradient(circle at 12% 12%,#ffffff 0 34px,transparent 35px), radial-gradient(circle at 80% 8%,#90caf9 0 40px,transparent 41px),"
                  " radial-gradient(circle at 28% 38%,#b0bec5 0 26px,transparent 27px), radial-gradient(circle at 90% 35%,#ffffff 0 30px,transparent 31px),"
                  " radial-gradient(circle at 8% 62%,#64b5f6 0 36px,transparent 37px), radial-gradient(circle at 70% 70%,#e3f2fd 0 44px,transparent 45px),"
                  " radial-gradient(circle at 40% 90%,#90caf9 0 38px,transparent 39px), radial-gradient(circle at 92% 92%,#ffffff 0 32px,transparent 33px); }"
                  ".fiesta-nieve span { position: absolute; filter: blur(3px); opacity: .6; font-size: 3.4rem; }")
        fondo_html = ('<div class="fiesta-nieve" translate="no"><span style="left:6%;top:8%">\u2744\ufe0f</span>'
                      '<span style="right:8%;top:20%">\U0001F384</span><span style="left:14%;bottom:12%">\u2B50</span>'
                      '<span style="right:12%;bottom:8%">\u2744\ufe0f</span><span style="left:46%;top:52%;font-size:2.4rem">\u2744\ufe0f</span></div>')
    else:
        fondo_html = ""
    st.markdown("<style>" + fondo +
                "[data-testid='stAppViewContainer'], [data-testid='stHeader'] { background: transparent !important; }"
                "[data-testid='stAppViewContainer'] { position: relative; z-index: 1; }"
                "[data-testid='stSidebar'], [data-testid='stSidebarCollapsedControl'], [data-testid='stExpandSidebarButton'],"
                " [data-testid='stHeader'] { display: none !important; }"
                ".sesion-llave { text-align: center; font-size: 4.6rem; line-height: 1; margin-top: 1.5rem; }"
                ".sesion-titulo { text-align: center; font-size: clamp(1.9rem, 8vw, 2.6rem); font-weight: 900; color: #0D47A1; margin: .2rem 0 .1rem; }"
                ".sesion-sub { text-align: center; font-size: 1.05rem; font-weight: 700; color: #37474f; margin-bottom: .8rem; }"
                ".st-key-sesion_caja { background: rgba(255,255,255,.88); border-radius: 1.4rem; padding: .6rem 1rem 1rem;"
                " box-shadow: 0 6px 24px rgba(0,0,0,.18); }"
                "</style>"
                + fondo_html +
                '<div class="sesion-llave" translate="no">\U0001F511</div>'
                '<div class="sesion-titulo" translate="no">Iniciar sesión</div>'
                '<div class="sesion-sub" translate="no">Tocá tu nombre para empezar</div>', unsafe_allow_html=True)
    with st.sidebar:  # el menú ya existe (escondido) para que aparezca solo al iniciar sesión
        st.markdown("&nbsp;", unsafe_allow_html=True)
    with st.container(key="sesion_caja"):
        if quienes is None:  # Precios Equipo Mitre
            _gente_s = quien_sos.cargar_usuarios()
            quienes = {n: _gente_s[n] for n in links_propios.personas_precios() if n in _gente_s}
            al_elegir = _entrar_por_dibujo
        if not _acaba_de_salir_persona:  # entra solo con la persona de otro link, si está habilitada acá
            with st.container(key="persona_celu_caja"):
                st.text_input("persona", key="persona_celu", label_visibility="collapsed", on_change=_persona_del_celu,
                              args=(tuple(quienes), prefijo, al_elegir))
            st.markdown("<style>.st-key-persona_celu_caja{position:absolute;left:-9999px;height:0;overflow:hidden}</style>",
                        unsafe_allow_html=True)
            components.html(SCRIPT_PERSONA, height=0)
        quien_sos.botones(quienes, prefijo, al_elegir=al_elegir, titulo="Tocá tu nombre")
        if prefijo == "pl_quien":  # ?mostrador: "Otro" pide el nombre (Edu, 26/12/2026)
            planilla_simple.formulario_otro()


def _salir_de_planilla() -> None:
    """Salir de ?mostrador / ?planilla-trazabilidad: vuelve a la pantalla de Iniciar sesión."""
    st.session_state["borrar_persona"] = True
    for k in [k for k in st.session_state if str(k) in ("pl_quien", "persona_activa", "pl_escaner", "pl_reporte") or re.match(r"(pl_quien|activa)_", str(k))]:
        st.session_state.pop(k, None)


@st.dialog("🚪 ¿Seguro que querés salir?")
def _seguro_de_salir_planilla() -> None:
    st.markdown("Para volver a entrar vas a tener que tocar tu nombre de nuevo.")
    c1, c2 = st.columns(2)
    if c1.button("✅ Sí, salir", key="salir_pl_si", type="primary", use_container_width=True, on_click=_salir_de_planilla):
        st.rerun()
    if c2.button("✖️ No, me quedo", key="salir_pl_no", use_container_width=True):
        st.rerun()


def _escaner_adentro() -> bool:
    """¿Está abierto el escáner de precios adentro de ?mostrador? (no existe en ?planilla-trazabilidad)"""
    return bool(links_propios.activo(links_propios.MOSTRADOR) and st.session_state.get("pl_escaner"))


def _reporte_adentro() -> bool:
    """¿Está abierto "Reportar a Germán" adentro de ?mostrador / ?planilla-trazabilidad?"""
    return bool(st.session_state.get("pl_reporte"))


def _ver_en_planilla(vista: str | None, tipo: str | None = None) -> None:
    """Cambia lo que se ve adentro de ?mostrador / ?planilla-trazabilidad: None = trazabilidad, "escaner", "chat" o
    "reporte". Siempre con la persona que ya entró (Edu, 27/12/2026): no se vuelve a pedir quién sos ni la contraseña."""
    st.session_state["pl_escaner"] = vista == "escaner"
    st.session_state["pl_reporte"] = vista == "reporte"
    st.session_state["pl_precios"] = vista == "precios"
    if vista == "precios":  # tipo = la herramienta elegida (None: el menú de herramientas)
        if tipo:
            seccion_precios._ir_a(tipo)
        else:
            st.session_state["herramienta_precios"] = None
    if vista == "reporte":
        st.session_state["pedido_tipo"] = tipo
        _q = planilla_simple.quien_actual()
        if _q:
            st.session_state["pedido_de_app"] = _q
    st.session_state["_cerrar_menu"] = True


def _precios_adentro() -> bool:
    """¿Está abierta Gestión de Precios adentro de ?mostrador? (Edu, 29/12/2026; no existe en ?planilla-trazabilidad)"""
    return bool(links_propios.activo(links_propios.MOSTRADOR) and st.session_state.get("pl_precios"))


def _ver_escaner(si: bool) -> None:
    _ver_en_planilla("escaner" if si else None)


def _persona_del_chat() -> dict | None:
    """Quién escribe en el chat flotante con Germán (Edu, 27/12/2026): la persona que ya entró al link (o el perfil Omar).
    Sin sesión no hay chat. No va en Consulta Clientes ni en el perfil de Germán ROC, que es quien lo recibe."""
    import chat_german
    if links_propios.activo(links_propios.CLIENTES):
        return None
    if links_propios.planilla_activa():
        _q = planilla_simple.quien_actual()
        return chat_german.persona_de(_q, (perfiles.buscar_nombre(_q) or ("Mostrador", _q))[0]) if _q else None
    if PERFIL and perfiles.yo(PERFIL) == "Germán":
        return None
    _q = st.session_state.get("persona_activa") or (perfiles.yo(PERFIL) if PERFIL else "")
    if not _q or _q == "Germán":
        return None
    return chat_german.persona_de(_q, (perfiles.buscar_nombre(_q) or ("", ""))[0] or "")


def _chat_flotante() -> None:
    """Botón redondo del chat con Germán, abajo a la derecha; abierto: pantalla completa en el celular, panel a la derecha en la PC."""
    import chat_german
    # personas de ese link (cambiar quién escribe); en la app principal (Omar) no se cambia
    _gente = (list(planilla_simple._usuarios()) if links_propios.planilla_activa()
              else list(links_propios.personas_precios()) if links_propios.activo(links_propios.PRECIOS) else None)
    chat_german.flotante(_persona_del_chat(), _gente)


def _bienvenida_con_avatar() -> None:
    """Edu, 27/12/2026: Precios Salón/Repo, Mostrador Web y Caja: arriba de todo "Bienvenido/a, Nombre" con flechita; tocándolo
    se cambia de persona o de dibujo (igual que en Planilla y Mostrador)."""
    _q = st.session_state.get("persona_activa")
    _todos = quien_sos.cargar_usuarios()
    _gente = {n: u for n, u in _todos.items() if n in links_propios.personas_precios()}
    if not (_q and _q in _gente):
        return
    st.markdown("<style>:has(> .st-key-bienvenida_av) { order: -5; } .st-key-bienvenida_av { margin-top: .5rem; }"
                " .st-key-bienvenida_av summary p { font-size:1rem !important; line-height: 1.2; }</style>", unsafe_allow_html=True)
    with st.container(key="bienvenida_av"):
        quien_sos.bienvenida(_q, _gente, "activa", "_bien", "bienvenida_av")


def _bienvenida_planilla() -> None:
    """Edu, 27/12/2026: arriba de todo "Bienvenido/a, Nombre" (con flechita): al tocarla se cambia de persona o el dibujo.
    Reemplaza al recuadro "Sos …" que estaba en el medio de la planilla."""
    _q = planilla_simple.quien_actual()
    _gente = planilla_simple._usuarios()
    if not (_q and _q in _gente):
        return
    st.markdown("<style>:has(> .st-key-bienvenida_pl) { order: -5; } .st-key-bienvenida_pl { margin-top: .5rem; }"
                " .st-key-bienvenida_pl summary p { font-size:1rem !important; line-height: 1.2; }</style>", unsafe_allow_html=True)
    with st.container(key="bienvenida_pl"):
        quien_sos.bienvenida(_q, _gente, "pl_quien", "_bien", "bienvenida_pl")


def _menu_de_planilla() -> None:
    """☰ Menú de ?mostrador y ?planilla-trazabilidad, con el mismo aspecto y orden que el de la app principal."""
    _quien_pl = planilla_simple.quien_actual()
    _gente = planilla_simple._usuarios()
    _perfil_pl = (perfiles.buscar_nombre(_quien_pl) or ("Mostrador", _quien_pl))[0] if _quien_pl else ""
    with st.sidebar:
        if _quien_pl and _quien_pl in _gente:  # tarjeta "Entraste como" con el dibujo (como en la principal)
            _et = f"✅ Entraste como **{_perfil_pl}**" + (f" · {quien_sos.sos(_quien_pl, _gente)}" if _perfil_pl != _quien_pl else "")
            with st.container(key="fila_av_arriba"):
                quien_sos.fila_de_avatares(_quien_pl, _gente, "pl_quien", "_menu", en_secciones=False, compacta=True, etiqueta=_et)
        st.markdown("### ☰ Menú")
        st.markdown(estilo_reporte_german() + estilo_equipo_ti() + estilo_trazabilidad() + estilo_menu_angosto(), unsafe_allow_html=True)
        _esc = _escaner_adentro()
        _rep = _reporte_adentro()
        # Edu, 28/12/2026: la pantalla de estos links YA es la trazabilidad: la opción no figura en el menú. Si la persona está en otra
        # pantalla de adentro (Escáner de precios, Reportar), aparece 🏠 Inicio para volver a su planilla.
        _pre = _precios_adentro()
        if _esc or _rep or _pre:
            st.button(f"{IC['inicio']} Inicio", key="menu_inicio_planilla", on_click=_ver_escaner, args=(False,), width="stretch")
        if links_propios.activo(links_propios.MOSTRADOR):  # Edu, 29/12/2026: Gestión de Precios también en el menú del mostrador
            st.markdown(estilo_precios(), unsafe_allow_html=True)
            with st.expander(("● " if _pre else "") + "Gestión de Precios", icon=IC["precios"], key="menu_herramientas_precios_pl"):
                for _h in seccion_precios.botones_menu(_quien_pl):
                    st.button(f"{_h[1]} {_h[2]}", key=f"menu_herr_pl_{_h[0]}",
                              on_click=_ver_en_planilla, args=("precios", _h[0]), width="stretch")
                st.button("Ver todas las herramientas", key="menu_precios_pl", on_click=_ver_en_planilla, args=("precios",), width="stretch")
        if links_propios.activo(links_propios.MOSTRADOR):  # Edu, 27/12/2026: el escáner se abre adentro de Mostrador, sin volver a pedir el avatar
            st.button(("● " if _esc else "") + "Escáner de precios", key="menu_escaner_precios", icon=IC["escaner"],
                      on_click=_ver_escaner, args=(True,), width="stretch")
        machete_codigos_operacion()
        st.link_button("Equipo TI (reportar incidencia)", links_propios.LINK_TI, icon=IC["ti"], width="stretch")  # debajo de los códigos (Edu, 27/12/2026)
        st.link_button("Farmacomparador", links_propios.LINK_FARMACOMPARADOR, icon="💊", width="stretch")  # Edu, 31/12/2026
        machete_wifi()
        # Solo cuando entró Omar: iniciar sesión en la app principal (sigue pidiendo la contraseña ahí).
        if links_propios.activo(links_propios.MOSTRADOR) and _quien_pl == "Omar":
            st.link_button("Iniciar sesión en la app principal", links_propios.LINK_APP, icon=IC["sesion"], width="stretch")
        menu_otros_links(links_propios.clave_del_link(), con_planilla=(_quien_pl == "Omar"))
        if _quien_pl:  # Edu, 29/12/2026: el instalador de este link, para PC y celular
            instaladores_ui.menu_instaladores("menu_instalar_link", solo=links_propios.clave_del_link())
        if _quien_pl:
            if st.button(f"{IC['salir']} Salir", key="salir_planilla", width="stretch"):
                _seguro_de_salir_planilla()
    st.markdown("<style>.st-key-salir_planilla { order: 99; margin-top: 1rem; } .st-key-salir_planilla button { min-height: 2.8rem;"
                " padding: .3rem 1.1rem; border-radius: 1rem; border: 2px solid #D64545; color: #B91C1C; }"
                " .st-key-salir_planilla button p { font-size: 1.2rem !important; font-weight: 800; }</style>", unsafe_allow_html=True)


PRECIOS_EN_PLANILLA = False  # lo prende el bloque de ?mostrador cuando se abre Gestión de Precios adentro
# 18/12/2026 (Edu): link propio para las farmacéuticas (?planilla): lista de A Registrar muy simple, sin clave (va antes de clave_acceso).
if links_propios.planilla_activa():
    import planilla_simple
    # Edu, 24/12/2026: igual que Precios Equipo Mitre, primero iniciar sesión tocando el avatar (sin clave) y recién
    # ahí aparecen las opciones. Cada link muestra solo a sus personas: farmacéuticas en ?planilla-trazabilidad,
    # Silvia, Yessi y Heber en ?mostrador. La lista de trazabilidad no se ve hasta elegir.
    if not planilla_simple.quien_actual():
        _pantalla_iniciar_sesion(planilla_simple._usuarios(), "pl_quien")
        st.stop()
    links_propios.rotulo_menu()
    _oyente_cerrar_menu()
    # Edu, 27/12/2026: el ☰ de ?mostrador y ?planilla-trazabilidad se arma igual que el de la app principal: tarjeta
    # "Entraste como" con el dibujo, "☰ Menú", mismas opciones con sus íconos y colores, Otros links y 🚪 Salir.
    st.session_state["precios_restringido"] = planilla_simple.quien_actual() != "Omar"  # Edu, 29/12/2026
    _menu_de_planilla()
    _bienvenida_planilla()
    _chat_flotante()  # Edu, 27/12/2026: botón redondo del chat con Germán, abajo a la derecha
    # Edu, 19/12/2026: ☰ del mostrador/planilla con un solo estilo: todos con ícono de línea a la izquierda, texto alineado
    # a la izquierda y sin el logo de WhatsApp de color. "Felices Fiestas" sube a la barra de arriba, al lado de ☰ Menú.
    st.markdown("""<style>
[data-testid="stSidebar"] a[data-testid^="stBaseLinkButton"], [data-testid="stSidebar"] button { justify-content: flex-start !important; text-align: left !important; }
[data-testid="stSidebar"] a[data-testid^="stBaseLinkButton"] p, [data-testid="stSidebar"] button p, [data-testid="stSidebar"] summary p { text-align: left !important; }
.st-key-ticket_wa_pop [data-testid="stPopoverButton"] { height: auto; min-height: 2.5rem; }
.st-key-ticket_wa_pop [data-testid="stPopoverButton"] > div:first-child { flex: 1 1 auto; justify-content: flex-start !important; }
.st-key-ticket_wa_pop [data-testid="stPopoverButton"] * { white-space: normal !important; overflow: visible !important; text-overflow: clip !important; text-align: left !important; }
.st-key-ticket_wa_pop button p::after { content: " Ventas Online" !important; }
</style>""", unsafe_allow_html=True)
    zona_plegar = st.container()  # lo que pliega la planilla cuando se usa el Asistente de abajo
    if _reporte_adentro():  # Edu, 27/12/2026: Reportar a Germán adentro, con la persona que ya entró
        links_propios.aplicar("planilla")
        st.markdown("## 📢 Reportar a Germán")
        seccion_german.mandar()
    elif _precios_adentro():  # Edu, 29/12/2026: Gestión de Precios adentro de Mostrador (se dibuja más abajo, en zona_precios)
        links_propios.aplicar("planilla")
        PRECIOS_EN_PLANILLA = True
        st.session_state["precios_ok"] = True  # ?mostrador no pide clave: ya entraron con su nombre (Edu, 29/12/2026)
    elif _escaner_adentro():  # Edu, 27/12/2026: Escáner de precios adentro de Mostrador, con la persona que ya entró
        links_propios.aplicar("planilla")
        with st.container(key="escaner_equipo"):
            seccion_precios.mostrar_verificador_publico(None, titulo="Escáner de precios", equipo=True,
                                                        segundos=seccion_precios.SEGUNDOS_EQUIPO)
        with zona_plegar:
            seccion_precios.plegar_escaner_si_asistente()
    else:
        with st.container(key="planilla_cuerpo"):
            planilla_simple.mostrar()
        with zona_plegar:
            seccion_precios.plegar_escaner_si_asistente(".st-key-planilla_cuerpo", "📝 Volver a la planilla", False)

# App con Android (en la nube): si hay una clave configurada, se pide una vez.
CLAVE = str(SECRETOS.get("clave_acceso", "") or "")
if CLAVE and not st.session_state.get("clave_ok"):
    escrita = st.text_input("Clave de acceso", type="password")
    if escrita and escrita == CLAVE:
        st.session_state["clave_ok"] = True
        st.rerun()
    if escrita:
        st.error("Clave incorrecta.")
    st.stop()

st.session_state.setdefault("items", [])
st.session_state.setdefault("ronda", 0)  # cambia después de guardar, para vaciar la carga de fotos
st.session_state.setdefault("avisos", [])  # mensajes para mostrar después de guardar
st.session_state.setdefault("leidas", set())  # huellas de las fotos ya leídas en esta ronda

def _ingresar_a_la_app() -> None:
    links_propios.sacar(links_propios.PRECIOS)


if CONSULTA_PUBLICA:  # Edu (18/12/2026): "Consulta de precios", solo escanear o buscar y ver el precio
    # Consulta clientes va SIN menú escondido: es para clientes (Edu, 18/12/2026)
    # Edu, 29/12/2026: menú escondido con UNA sola opción, la del celular (el de PC se baja desde la sesión de Omar).
    links_propios.rotulo_menu()  # "☰ Menú" arriba a la izquierda y cerrado al abrir
    _oyente_cerrar_menu()  # y en el celu el menú pasa por encima, sin aplastar la pantalla
    with st.sidebar:
        instaladores_ui.menu_instaladores("menu_instalar_link", solo="consulta_clientes")
    seccion_precios.mostrar_verificador_publico(titulo="Auto Consultas Clientes Mi Esquina", segundos=seccion_precios.SEGUNDOS_CONSULTA,
                                                  resultado_arriba=True)
    st.stop()
if VERIFICADOR_PUBLICO and not CONSULTA_PUBLICA:  # Precios Equipo Mitre: primero iniciar sesión (Edu, 24/12/2026)
    _pantalla_iniciar_sesion()
    if not st.session_state.get("entro"):
        st.stop()
    st.rerun()  # eligió su avatar: arranca todo con la sesión iniciada

if VERIFICADOR_PUBLICO:
    links_propios.rotulo_menu()
    _oyente_cerrar_menu()
    with st.sidebar:  # menú escondido arriba a la izquierda (Edu, 18/12/2026)
        st.markdown("**Más opciones**")
        # Edu, 19/12/2026: Gestión de precios y Reportes a Germán se abren adentro de este link, entrando con el nombre
        # (Perfumería, Caja, Repo y Mantenimiento). La app principal es solo de Omar y Germán ROC.
        # Edu, 19/12/2026: "Iniciar sesión" para ver todas las opciones de la app (Gestión de precios y Reportes a Germán).
        # Edu, 19/12/2026: desplegable "Iniciar sesión para ver más opciones" con los avatares adentro; al elegir uno
        # se activan las opciones del menú, el reloj y la bienvenida.
        with st.expander("Iniciar sesión para ver más opciones", icon=IC["sesion"], key="iniciar_sesion_menu"):
            _gente_p = quien_sos.cargar_usuarios()
            _quienes_p = {n: _gente_p[n] for n in links_propios.personas_precios() if n in _gente_p}
            quien_sos.botones(_quienes_p, "pl_precios_entrar", al_elegir=_entrar_por_dibujo, titulo="Tocá tu nombre")
        st.markdown("<style>.st-key-iniciar_sesion_menu details { border: 2px solid #8BC34A !important; border-radius: 1rem !important;"
                    " background: linear-gradient(180deg, #F1F8E9, #ffffff) !important; }"
                    ".st-key-iniciar_sesion_menu summary p { font-weight: 800; font-size: 1.05rem; color: #33691E; }</style>",
                    unsafe_allow_html=True)
        st.markdown(estilo_equipo_ti(), unsafe_allow_html=True)
        machete_codigos_operacion()  # Codigos Dto.% Laboratorio/Proveed. (Edu, 19/12/2026)
        st.link_button("Equipo TI (reportar incidencia)", links_propios.LINK_TI, icon=IC["ti"], use_container_width=True)  # debajo de los códigos (Edu, 27/12/2026)
        st.link_button("Farmacomparador", links_propios.LINK_FARMACOMPARADOR, icon="💊", use_container_width=True)  # Edu, 31/12/2026
        if st.session_state.get("entro"):  # el WiFi solo con la sesión iniciada: trae la contraseña (Edu, 21/12/2026)
            machete_wifi()
    zona_plegar = st.container()  # lo que pliega el escáner cuando se usa el Asistente de abajo
    with st.container(key="escaner_equipo"):
        seccion_precios.mostrar_verificador_publico(_ingresar_a_la_app, titulo=links_propios.titulo_precios(), equipo=True,
                                                      segundos=seccion_precios.SEGUNDOS_EQUIPO)
    with zona_plegar:
        seccion_precios.plegar_escaner_si_asistente()
    # Sigue la página: abajo de todo, el Asistente completo (Edu, 18/12/2026).

# Perfil "Escáner de Precios" (Edu, 17/12/2026): el escáner grande arriba con la lista, Imprimir todos y Limpiar y,
# debajo, el Asistente siempre a mano (Edu, 18/12/2026). Sin Equipo TI ni Contactos.
ESCANER = perfiles.escaner(PERFIL)
if ESCANER or EQUIPO_PUBLICO:  # Contactos se ve solo en Precios Equipo Mitre (dentro de Accesos rápidos)
    st.markdown("<style>.st-key-ti_grande" + (", .st-key-contactos" if ESCANER else "") + " { display: none !important; }</style>",
                unsafe_allow_html=True)

# ------------------------------------------------------------ orden de la pantalla
# Pedido de Edu (1/12/2026): como en Google, el buscador del Asistente va siempre arriba de todo. Debajo, cada
# sección es un botón desplegable: 1º Control de trazabilidad, 2º Gestión de Precios, 3º Pedidos para Germán.
# El Asistente se arma más abajo en el código, pero se dibuja en zona_asistente.
# 4/12/2026: el orden depende del perfil con que se entró (perfiles.py, "orden"); las farmacéuticas
# ven primero Trazabilidad, después Reportes a Germán, el Asistente y al final Precios.
# 19/12/2026 (Edu): también en Precios Equipo Mitre y en la planilla, el Asistente clásico va bien arriba y no sigue la página.
_ESTILO_ASISTENTE_ABAJO = ("<style>:has(> .st-key-zona_asistente) { order: -1; }"
                           ".st-key-ir_a_cuadros, .ir-a-titulo, .st-key-ir_menu { display: none !important; }</style>")
if EQUIPO_PUBLICO:
    st.markdown(_ESTILO_ASISTENTE_ABAJO, unsafe_allow_html=True)
zona_volver = st.container()  # ◂ Volver al menú, arriba de todo dentro de una opción (Edu, 18/12/2026)
if links_propios.activo(links_propios.PRECIOS) and PERFIL and st.session_state.get("persona_activa"):
    # Edu, 19/12/2026: al elegir el avatar en Precios Equipo Mitre, "Bienvenido/a" + el nombre, arriba de todo.
    with zona_volver:
        # Edu, 27/12/2026: en PC el nombre del link y la bienvenida van en UNA sola línea, a la altura del ☰ Menú (antes eran
        # dos renglones y el escáner quedaba cortado); en el celular vuelven a ser dos renglones.
        _quien = html.escape(str(quien_sos.cargar_usuarios().get(st.session_state["persona_activa"], {}).get("boton") or st.session_state["persona_activa"]))
        st.markdown(f'<div class="linea-titulo" translate="no"><span class="lt-link">{html.escape(links_propios.titulo_precios())}</span>'
                    f'<div class="bienvenida">Bienvenido/a, <b>{_quien}</b> 👋</div></div>' + links_propios.estilo_bienvenida()
                    + "<style>.linea-titulo .lt-link, .linea-titulo .bienvenida { display: none; }"
                      "@media (min-width: 700px) { [data-testid='stHeader']::after { display: none !important; }"
                      " .linea-titulo { position: fixed; top: .35rem; left: 10rem; right: 3.4rem; height: 2.8rem; z-index: 1000000; display: flex;"
                      " align-items: center; justify-content: center; gap: 1.4rem; white-space: nowrap; overflow: hidden; pointer-events: none; }"
                      " .linea-titulo .lt-link { display: inline; font-family: 'Palatino Linotype', Georgia, 'Times New Roman', serif;"
                      " font-style: italic; font-weight: 800; font-size: 1.2rem; color: #0D47A1; }"
                      " .linea-titulo .bienvenida { display: none; }"
                      " [data-testid='stElementContainer']:has(.linea-titulo) { position: absolute; width: 0; height: 0; margin: 0; } }</style>",
                    unsafe_allow_html=True)
    _bienvenida_con_avatar()  # Edu, 27/12/2026: tocando el nombre se cambia de persona
# 18/12/2026 (Edu): en una ventana nueva (?seccion=...) la sección va primero y el Asistente al final.
if st.query_params.get("seccion"):
    st.session_state["ventana_nueva"] = True
_orden_zonas = list(perfiles.orden(PERFIL))
if st.session_state.get("ventana_nueva") and "asistente" in _orden_zonas:
    _orden_zonas = [q for q in _orden_zonas if q != "asistente"] + ["asistente"]
_zonas = {que: st.container(key=f"zona_{que}") for que in _orden_zonas}
zona_asistente, zona_trazabilidad = _zonas["asistente"], _zonas.get("trazabilidad") or st.container()
zona_precios, zona_german = _zonas.get("precios") or st.container(), _zonas["reportes"]
zona_entrada = _zonas.get("entrada") or st.container()  # 📥 Bandeja de entrada (solo Omar)
# Equipo TI como sección grande, del mismo tamaño que las otras y en todos los perfiles (pedido de Edu, 4/12/2026):
# donde el perfil no lo ubica, va debajo de la última sección.
zona_ti = _zonas.get("ti") or st.container()
# Al final de cada página: los accesos a las otras secciones (pedido de Edu, 7/12/2026).
zona_accesos = st.container()

ESTILO_DESPLEGABLES = """<style>
/* Un poco de aire entre una sección y otra (pedido de Edu, 4/12/2026). */
[class*="st-key-desplegable_"], .st-key-ti_grande { margin-top: 1.1rem; }
/* Botones con texto largo: se lee completo, en dos renglones si hace falta, en vez de cortarse con "…"
   (pedido de Edu, 4/12/2026; ej. "Reclamo diferencias en haberes/hs extras"). Vale para toda la app. */
[data-testid="stButtonGroup"] button { height: auto; min-height: 2.5rem; padding-left: .8rem; padding-right: .8rem; }
[data-testid="stButtonGroup"] button > div > span { display: block; text-align: center; }
[data-testid="stButtonGroup"] button > div > span > span { display: inline !important; }
[data-testid="stButtonGroup"] button [data-testid="stIconEmoji"] { margin-right: .3em; }
[data-testid="stButtonGroup"] button[data-variant="pills"] { border-radius: 1.4rem; }
/* La opción elegida de pestañas y píldoras: fondo sólido y letra blanca, bien marcada (Edu, 28/12/2026). */
[data-testid="stButtonGroup"] button[data-testid="stBaseButton-segmented_controlActive"],
[data-testid="stButtonGroup"] button[data-testid="stBaseButton-pillsActive"] {
  background: #5d3a6b !important; border-color: #5d3a6b !important; opacity: 1 !important; }
[data-testid="stButtonGroup"] button[data-testid="stBaseButton-segmented_controlActive"] *,
[data-testid="stButtonGroup"] button[data-testid="stBaseButton-pillsActive"] * { color: #ffffff !important; }
[data-testid="stButtonGroup"] button [data-testid="stMarkdownContainer"],
[data-testid="stButtonGroup"] button [data-testid="stMarkdownContainer"] p { display: inline; }
[data-testid="stButtonGroup"] button div, [data-testid="stButtonGroup"] button p {
  white-space: normal; overflow: visible; text-overflow: clip; overflow-wrap: anywhere; line-height: 1.25; }
[class*="st-key-desplegable_"] button { min-height: 3.4rem; border-radius: 14px; justify-content: flex-start;
  padding: .5rem 1rem; border: 1px solid #e2d4e8; border-left: 6px solid #8B5A9E;
  background: linear-gradient(90deg, #f3ecf6, #faf7fb); color: #5d3a6b; }
[class*="st-key-desplegable_"] button:hover, [class*="st-key-desplegable_"] button:focus:not(:active) {
  border-color: #8B5A9E; color: #5d3a6b; filter: brightness(1.02); background: linear-gradient(90deg, #f3ecf6, #faf7fb); }
[class*="st-key-desplegable_"] button[kind="primary"] { border: 2px solid #8B5A9E; border-left: 6px solid #8B5A9E; }
[class*="st-key-desplegable_"] button[kind="primary"]::after { transform: rotate(180deg); }
/* Adentro no se repite el título de la sección (ya está en el botón). */
[class*="st-key-cuerpo_"] > [data-testid="stElementContainer"]:first-child:has([data-testid="stHeading"]) { display: none; }
[class*="st-key-desplegable_"] button p { font-size: 1.2rem !important; font-weight: 700; text-align: left; }
[class*="st-key-desplegable_"] button::after { content: "▾"; margin-left: auto; font-size: 2.6rem; line-height: 1; padding-left: .5rem;
  color: #8B5A9E; transition: transform .2s; }  /* flecha grande (pedido de Edu, 2/12/2026) */
</style>"""
st.markdown(ESTILO_DESPLEGABLES, unsafe_allow_html=True)

# Un color para cada menú, en tonos de farmacia (pedido de Edu, 2/12/2026), y los dibujos al lado del título:
# las farmacéuticas en Control de trazabilidad y Germán (camisa a cuadros y anteojos) en Reportes.
# Cada menú: (color fuerte, fondo claro, color del texto, dibujos).
COLORES_MENUS = {
    "modo_trazabilidad": ("#2E9D6B", "#e7f6ee", "#1f6b4a", ["claudia.svg", "fernanda.svg"]),
    "modo_precios": ("#1E9AA8", "#e4f5f7", "#156c76", []),
    "modo_german": ("#E0773C", "#fdeee4", "#9a4a1c", ["german_roc.svg"]),
    "modo_entrada": ("#5B6ED6", "#eceefb", "#3a479a", []),
    "modo_tablero": ("#0F8B8D", "#e3f4f4", "#0b5f61", []),
    "modo_experiencia": ("#E08A1E", "#fdf1e0", "#8a5410", []),
    "modo_marcaje": ("#2E9E5B", "#e6f6ec", "#1e6b3c", []),
    "modo_perfil": ("#7B5CD6", "#efeafb", "#4b3496", []),
    "modo_organigrama": ("#7A4FB5", "#f1eafa", "#53307f", []),
}


def estilo_de_colores() -> str:
    reglas = []
    for clave, (fuerte, claro, texto, dibujos) in COLORES_MENUS.items():
        b = f".st-key-desplegable_{clave} button"
        reglas.append(f"{b}, {b}:hover, {b}:focus:not(:active) {{ border-color: {fuerte}55; border-left: 6px solid {fuerte};"
                      f" background: linear-gradient(90deg, {claro}, #ffffff); color: {texto}; }}"
                      f"{b}[kind='primary'] {{ border: 2px solid {fuerte}; border-left: 6px solid {fuerte}; }}"
                      f"{b}::after {{ color: {fuerte}; }} {b} p {{ color: {texto}; }}")
        if not ve("registros"):  # perfil sin lo de las farmacéuticas: sin sus dibujos en el botón (4/12/2026)
            dibujos = [d for d in dibujos if d not in ("claudia.svg", "fernanda.svg")]
        archivos = [IMAGENES / "avatares" / d for d in dibujos if (IMAGENES / "avatares" / d).exists()]
        if archivos:
            fondos = ", ".join(f'url("data:image/svg+xml;base64,{en_base64(a)}") {i * 1.7}rem center / 2.3rem no-repeat'
                               for i, a in enumerate(archivos))
            ancho = 2.3 + 1.7 * (len(archivos) - 1)
            reglas.append(f'{b}::before {{ content: ""; flex: none; width: {ancho}rem; height: 2.3rem; margin-right: .6rem;'
                          f" background: {fondos}; }}")
    return "<style>" + "".join(reglas) + "</style>"


st.markdown(estilo_de_colores(), unsafe_allow_html=True)


DESPLEGABLES = ("modo_trazabilidad", "modo_precios", "modo_german", "modo_entrada", "modo_tablero", "modo_experiencia", "modo_marcaje", "modo_organigrama", "modo_perfil")

# Cada sección es su propia página (pedido de Edu, 7/12/2026): al tocarla se ve solo ella, con el Asistente
# siempre arriba, y al final dos cuadros para ir directo a las otras secciones del perfil + 🏠 Menú principal.
# PAGINA = la sección abierta (None = menú principal, con todos los botones).
SECCIONES = {"modo_trazabilidad": ("trazabilidad", "💊 Control de trazabilidad"),
             "modo_precios": ("precios", "🏷️ Gestión de Precios"),
             "modo_german": ("reportes", "📢📬 Reportes a Germán ROC"),
             # 11/12/2026 (Edu): solo en el perfil de Omar, entre Precios y Reportes a Germán.
             "modo_entrada": ("entrada", "📥 Bandeja de entrada"),
             # 20/12/2026 (Edu): tablero, alertas, uso por persona y modo rápido: solo en el ☰ Menú del perfil Omar.
             "modo_tablero": ("tablero", "📊 Tablero de información"),
             # 24/12/2026 (Edu): resultados de la encuesta de clientes, a un toque en el ☰ Menú del perfil Omar.
             "modo_experiencia": ("experiencia", "😊 Experiencia de clientes"),
             # 27/12/2026 (Edu): marcar entrada y salida por ubicación; PRUEBA solo para Omar.
             "modo_marcaje": ("marcaje", "🕒 Marcar entrada y salida"),
             # 27/12/2026 (Edu): organigrama desplegable (dueño, gerentes, áreas, personas); solo Omar y Germán ROC.
             "modo_organigrama": ("organigrama", "🧭 Organigrama"),
             "modo_perfil": ("perfil", "👤 Mi perfil")}
if perfiles.yo(PERFIL) == "Germán":  # Edu, 19/12/2026: para Germán su sección principal se llama Bandeja de Entrada
    SECCIONES["modo_german"] = ("reportes", "📥 Bandeja de Entrada")


def secciones_del_perfil() -> list[str]:
    """Las secciones que ve el perfil, en su orden (perfiles.py)."""
    def la_ve(clave: str) -> bool:
        que = SECCIONES[clave][0]
        if que == "entrada":
            return ve("validar")
        if que == "tablero":
            # Edu, 27/12/2026: Germán ROC ve del Tablero solo la Experiencia de clientes (sin nombre ni celular de los clientes)
            return perfiles.yo(PERFIL) in ("Omar", "Germán")
        if que == "marcaje":
            return perfiles.yo(PERFIL) == "Omar"
        if que in ("organigrama", "perfil"):
            return perfiles.yo(PERFIL) in ("Omar", "Germán")
        if que == "experiencia":  # ya no es una opción aparte: va adentro del Tablero (Edu, 27/12/2026)
            return False
        return ve("reportes") or ve("bandeja") if que == "reportes" else ve(que)

    por_que = {que: clave for clave, (que, _) in SECCIONES.items()}
    return [por_que[q] for q in perfiles.orden(PERFIL) if q in por_que and la_ve(por_que[q])]


# Links para abrir cada sección en otra ventana (18/12/2026): ?seccion=trazabilidad | reportes | entrada
_SEC_VENTANA = {"trazabilidad": "modo_trazabilidad", "reportes": "modo_german", "entrada": "modo_entrada", "tablero": "modo_tablero",
                "experiencia": "modo_experiencia", "marcaje": "modo_marcaje", "organigrama": "modo_organigrama", "perfil": "modo_perfil"}
def _reportes_por_chat() -> bool:
    """Edu, 27/12/2026: quien no recibe los reportes (todo el equipo menos Germán ROC y Omar, que ve la bandeja) reporta solo por el
    chat flotante: "Reportar a Germán" ya no figura en sus menús ni atajos."""
    return not ve("bandeja")


# 19/12/2026 (Edu): desde la planilla, Reporte a Germán abre con la persona ya elegida (?quien=) y el tipo (?tipo=).
if st.query_params.get("quien"):
    st.session_state.setdefault("pedido_de_app", st.query_params["quien"])
    st.query_params.pop("quien", None)
if st.query_params.get("tipo", "").isdigit():
    if int(st.query_params["tipo"]) < len(seccion_german.TIPOS):
        st.session_state["pedido_tipo"] = seccion_german.TIPOS[int(st.query_params["tipo"])]
    st.query_params.pop("tipo", None)
if st.query_params.get("seccion") in _SEC_VENTANA:
    if st.query_params["seccion"] == "reportes" and _reportes_por_chat():
        st.session_state["chat_g_abierto"] = True  # Edu, 27/12/2026: el equipo reporta por el chat; Germán sigue con su bandeja
    else:
        st.session_state[_SEC_VENTANA[st.query_params["seccion"]]] = True
    st.query_params.pop("seccion", None)
# Link Mostrador/Ventas (Edu, 18/12/2026): la pantalla principal es Control de trazabilidad; el menú ☰ lleva al resto.
# Mostrador Web (Edu, 26/12/2026): en el menú solo Reportar a Germán, Equipo TI, Códigos y Salir; sin Inicio ni "Abrir en otra
# ventana" (la app principal no es para ellos). Para volver al Asistente desde una opción hay un botón arriba.
WEB_LINK = links_propios.sin_escaner() and bool(PERFIL)  # Mostrador Web y Caja
LINK_MOSTRADOR = links_propios.activo(links_propios.MOSTRADOR) and bool(PERFIL) and "modo_trazabilidad" in secciones_del_perfil()
if LINK_MOSTRADOR and not any(st.session_state.get(k) for k in DESPLEGABLES):
    st.session_state["modo_trazabilidad"] = True
PAGINA = next((k for k in DESPLEGABLES if st.session_state.get(k) and k in secciones_del_perfil()), None)
if PERFIL in ("Omar", "Germán") and (PAGINA is None or PERFIL == "Germán") and not EQUIPO_PUBLICO:  # Edu, 30/12/2026: saludo en el inicio de Omar y de Germán ROC
    quien_sos.saludo_simple("Omar" if PERFIL == "Omar" else "Germán", "m")  # al nivel de la página (no dentro de zona_volver) para ir primero
# Edu, 27/12/2026: en el inicio limpio los botones grandes (Precios, Reportes, Trazabilidad) NO se dibujan (desplegable()
# sale antes) y el estilo que los esconde va acá, al principio: antes llegaba al final de la pasada y mientras tanto
# se veían unos segundos y después desaparecían.
INICIO_LIMPIO = not PAGINA and SOLO_ASISTENTE
if INICIO_LIMPIO:
    st.markdown("<style>[class*='st-key-desplegable_'], .st-key-ti_grande { display: none !important; }</style>",
                unsafe_allow_html=True)

# Fondos difuminados (pedido de Edu, 11/12/2026): una foto para el menú principal (frente de la farmacia), otra
# para Gestión de Precios (góndola con -50%) y otra para Trazabilidad (cajas con GTIN y serie). Ya vienen
# difuminadas y llevan un velo crema encima para que los botones se lean bien. Las demás páginas, el degradado.
# "a" = muy difuminado y velo fuerte; "b" = menos difuminado y velo más suave abajo.
FONDO_MENU = os.environ.get("FONDO_MENU", "b")
_FONDOS = {None: "menu", "modo_precios": "precios", "modo_trazabilidad": "trazabilidad",
            "modo_german": "german", "modo_entrada": "entrada", "modo_tablero": "entrada", "modo_experiencia": "entrada", "modo_marcaje": "entrada", "modo_organigrama": "entrada"}
_FONDO = IMAGENES / f"fondo_{_FONDOS.get(PAGINA, 'ninguno')}_{FONDO_MENU}.jpg"
if links_propios.activo(links_propios.WEB):  # Mostrador Web (Edu, 26/12/2026): fondo difuso con WhatsApp y carritos, en todas las pantallas
    _FONDO = IMAGENES / "fondo_mostrador_web.jpg"
if _FONDO.exists():
    _velo = ("rgba(251,248,238,.80), rgba(251,248,238,.74)" if FONDO_MENU == "a"
             else "rgba(251,248,238,.86), rgba(251,248,238,.62)")
    if links_propios.activo(links_propios.WEB):  # velo más claro para que el texto se lea bien
        _velo = "rgba(251,248,238,.68), rgba(251,248,238,.62)" if not PAGINA else "rgba(251,248,238,.92), rgba(251,248,238,.88)"
    if PAGINA in ("modo_german", "modo_tablero", "modo_entrada", "modo_experiencia", "modo_marcaje", "modo_organigrama"):  # 28/12: el fondo "entrada" (texto de terminal) distraía; velo casi opaco  # Edu, 19/12/2026: en Reportes el dibujo de fondo se confundía con la información: velo casi opaco
        _velo = "rgba(251,248,238,.96), rgba(251,248,238,.93)"
    _pc_css = ""
    if links_propios.activo(links_propios.WEB) and (IMAGENES / "fondo_mostrador_web_pc.jpg").exists():  # PC: la versión ancha
        _pc_css = ("@media (min-width: 900px) { [data-testid=\"stApp\"] { background: linear-gradient(180deg, " + _velo + "),"
                   f" url(\"data:image/jpeg;base64,{en_base64(IMAGENES / 'fondo_mostrador_web_pc.jpg')}\") center top / cover no-repeat fixed !important; }} }}")
    _transparente = ("[data-testid='stAppViewContainer'], [data-testid='stHeader'] { background: transparent !important; }"
                     if links_propios.activo(links_propios.WEB) else "")  # si no, el color liso del link tapa la foto
    st.markdown(f"""<style>[data-testid="stApp"] {{ background: linear-gradient(180deg, {_velo}),
        url("data:image/jpeg;base64,{en_base64(_FONDO)}") center top / cover no-repeat fixed !important; }}{_transparente}{_pc_css}</style>""",
                unsafe_allow_html=True)


_SECCION_LINK = {"modo_trazabilidad": "trazabilidad", "modo_precios": "precios", "modo_german": "reportes",
                 "modo_entrada": "entrada", "modo_tablero": "tablero", "modo_experiencia": "experiencia", "modo_marcaje": "marcaje", "modo_organigrama": "organigrama", "modo_perfil": "perfil"}


def desplegable(clave: str, titulo: str, ayuda: str = "", al_abrir=None) -> bool:
    """Botón grande que abre y cierra una sección (la flecha ▾ gira al abrir). Devuelve si está abierta.
    El estado se guarda en st.session_state[clave] (modo_trazabilidad, modo_precios, modo_german)."""
    abierto = bool(st.session_state.get(clave))
    if PAGINA and clave != PAGINA:  # está abierta otra página: este botón no se ve (va abajo, en los cuadros)
        return False
    if INICIO_LIMPIO:  # inicio limpio: los botones no se ven (están en el menú ☰), así que ni se dibujan
        return abierto

    def cambiar():
        st.session_state[clave] = not st.session_state.get(clave)
        if st.session_state[clave]:
            # Se abre uno y se cierran los otros, y la pantalla va al que se abrió (pedido de Edu, 2/12/2026).
            for otro in DESPLEGABLES:
                if otro != clave:
                    st.session_state[otro] = False
            animacion.ir_a(f"desplegable_{clave}")
            if al_abrir:
                al_abrir()

    # Abierto = botón "primary" (así el estilo sabe girar la flecha ▾ sin agregar nada más a la pantalla).
    with st.container(key=f"desplegable_{clave}"):
        st.button(titulo, key=f"btn_{clave}", use_container_width=True, on_click=cambiar, help=ayuda or None,
                  type="primary" if abierto else "secondary")
        if clave == "modo_precios" and (cartel := zafiro.cartel_actualizado()):  # Edu, 29/12/2026: se lee sin entrar
            st.markdown(f"<div style='text-align:center;font-weight:700;font-size:1.05rem;color:#1B5E20'>💲 {cartel}</div>",
                        unsafe_allow_html=True)
    # Perfil de Precios (Edu, 14/12/2026): el escáner va pegado arriba de todo, sin la barra del título.
    if clave == "modo_precios" and abierto and (perfiles.PERFILES.get(PERFIL or "") or {}).get("primero") == "precios":
        st.markdown("<style>.st-key-desplegable_modo_precios { display: none !important; }</style>",
                    unsafe_allow_html=True)
    return abierto


# ------------------------------------------------------------ 🏷️ Precios (carteles de ofertas)
# Para las perfumeras: no hace falta elegir usuario. Se entra con el botón o con el link ?seccion=precios.
if st.query_params.get("seccion") == "precios":
    st.session_state["modo_precios"] = True
    st.query_params.pop("seccion", None)


CLAVE_FARMACEUTICAS = str(SECRETOS.get("clave_farmaceuticas", "") or "").strip()


def mostrar_precios() -> None:
    if seccion_precios.pedir_clave(CLAVE_PRECIOS):
        seccion_precios.mostrar(con_fotos=str(SECRETOS.get("fotos_tienda", True)).strip().lower()
                                not in ("false", "0", "no"),
                                # Para validar borradores se pide la misma clave de la app (elección de Edu,
                                # 30/11/2026). Si algún día se pone clave_validar en Secrets, manda esa.
                                clave_validar=str(SECRETOS.get("clave_validar", "") or "").strip() or CLAVE_APP,
                                # Al tocar su dibujo piden su clave: Germán la de su bandeja, Claudia y Fernanda
                                # la de farmacéuticas (pedido de Edu, 2/12/2026). Sin clave en Secrets, entran.
                                claves={"Germán": (str(SECRETOS.get("clave_german", "") or "").strip(), "german_ok"),
                                        "Claudia": (CLAVE_FARMACEUTICAS, "farmaceutica_ok"),
                                        "Fernanda": (CLAVE_FARMACEUTICAS, "farmaceutica_ok")})


# ------------------------------------------------------------ 📢📬 Reportes a Germán ROC
# Pedido de Edu (30/11/2026): cualquiera le manda a Germán un faltante, reposición, sugerencia o pedido de insumos;
# Germán los lee, tilda, archiva y elimina con su contraseña (en Secrets:  clave_german = "la-clave").
# 2/12/2026: el botón se llama "Reportes a Germán ROC" y también aparece al final de Gestión de Precios
# (para quien entra solo a Precios; en la app completa ya está justo debajo).
# Link directo a la bandeja para Germán: ?seccion=german
if st.query_params.get("seccion") == "german":
    st.session_state.update(modo_german=True, abrir_bandeja=True)
    st.query_params.pop("seccion", None)


def seccion_reportes() -> None:
    if _reportes_por_chat():
        return
    # Cada vez que se abre, primero los dibujos de todos para elegir quién reporta (pedido de Edu, 2/12/2026):
    # ya no queda elegido solo con el nombre tocado en Trazabilidad.
    if desplegable("modo_german", SECCIONES["modo_german"][1], "Faltantes, reposiciones, insumos, sugerencias y reclamos",
                   al_abrir=seccion_german.olvidar_persona):
        with st.container(key="cuerpo_german"):
            seccion_german.mostrar(USUARIOS, str(SECRETOS.get("clave_german", "") or "").strip(),
                                   abrir_bandeja=st.session_state.pop("abrir_bandeja", False),
                                   con_bandeja=ve("bandeja"), con_reporte=ve("reportes"),
                                   solo_bandeja=perfiles.solo_bandeja(PERFIL))


if st.session_state.get("solo_precios"):  # entró con la clave de Precios: solo ve esa sección
    mostrar_precios()
    seccion_reportes()  # al final de Precios, también los reportes a Germán (pedido de Edu, 2/12)
    animacion.mostrar()
    st.stop()
with zona_precios:
    if ESCANER:
        seccion_precios.mostrar_escaner(con_fotos=str(SECRETOS.get("fotos_tienda", True)).strip().lower()
                                        not in ("false", "0", "no"))
    elif PRECIOS_EN_PLANILLA:  # Edu, 29/12/2026: ?mostrador > Gestión de Precios, con la persona que ya entró
        with st.container(key="cuerpo_precios"):
            mostrar_precios()
    elif ve("precios") and desplegable("modo_precios", "🏷️ Gestión de Precios", "Carteles, ofertas y listas de precios",
                   al_abrir=seccion_precios.olvidar_persona):
        with st.container(key="cuerpo_precios"):
            mostrar_precios()
with zona_german:
    if ve("reportes") or ve("bandeja"):
        seccion_reportes()

# ------------------------------------------------------------ 💊📝 Control de trazabilidad
# Lo de adentro se arma siempre (así no se pierden las fotos cargadas al cerrarlo), pero solo se ve si está abierto.
with zona_trazabilidad:
    traz_abierta = desplegable("modo_trazabilidad", "Control de trazabilidad",
                               "Leé el DataMatrix de los medicamentos y registralos")
    cuerpo_trazabilidad = st.container(key="cuerpo_trazabilidad")
if not ve("trazabilidad"):  # perfil sin Trazabilidad: no se ve ni el botón
    zona_trazabilidad.markdown("<style>.st-key-desplegable_modo_trazabilidad, .st-key-cuerpo_trazabilidad"
                               " { display: none !important; }</style>", unsafe_allow_html=True)
    traz_abierta = False
if not traz_abierta:  # el estilo va adentro del mismo cuerpo, así no deja un espacio de más en la pantalla
    cuerpo_trazabilidad.markdown("<style>.st-key-cuerpo_trazabilidad, div:has(> .st-key-cuerpo_trazabilidad)"
                                 ":not(:has(> :not(.st-key-cuerpo_trazabilidad))) { display: none !important; }</style>",
                                 unsafe_allow_html=True)

# ------------------------------------------------------------ ¿quién usa la app?
# Botones agrupados por sector, con el dibujo de cada uno (quien_sos.py). Acá van solo los 6 de
# trazabilidad; el resto del personal aparece en Gestión de Precios (pedido de Edu, 30/11/2026).
# 2/12/2026 (pedido de Edu, igual que en Reportes a Germán): primero solo la lista de personas; al elegir,
# la lista queda en una línea ("Sos X · tocá para cambiar") y recién ahí aparecen las opciones.
def _al_elegir_traz(n: str | None) -> None:
    # Claudia o Fernanda: la clave se pide apenas tocan su dibujo (pedido de Edu, 2/12/2026).
    if n and USUARIOS.get(n, {}).get("rol", "").lower().startswith("farmac") and not st.session_state.get("farmaceutica_ok"):
        st.session_state["_pedir_clave_farma"] = True


with cuerpo_trazabilidad:
    _de_traz = quien_sos.de_trazabilidad(USUARIOS)
    if not ve("registros"):  # perfil sin Registros: Claudia y Fernanda no aparecen (pedido de Edu, 4/12/2026)
        _de_traz = {n: u for n, u in _de_traz.items() if not u.get("rol", "").lower().startswith("farmac")}
    if not _de_traz:  # por si un perfil se queda sin nadie: mejor todos que ninguno
        _de_traz = quien_sos.de_trazabilidad(USUARIOS)
    quien_sos.sincronizar(_de_traz, "usuario")  # el que se eligió en otra sección (Edu, 4/12/2026)
    # El perfil es de una persona (Omar): ya queda elegida, sin tocar el dibujo (pedido de Edu, 4/12/2026).
    if len(_de_traz) == 1:
        st.session_state["usuario"] = next(iter(_de_traz))
    elif perfiles.yo(PERFIL) in _de_traz and not st.session_state.get("usuario"):
        quien_sos._poner(_de_traz, "usuario", perfiles.yo(PERFIL))
    _elegido = st.session_state.get("usuario")
    _farma_sin_clave = bool(_elegido in _de_traz and _de_traz[_elegido].get("rol", "").lower().startswith("farmac")
                            and CLAVE_FARMACEUTICAS and not st.session_state.get("farmaceutica_ok"))
    if not ve("trazabilidad"):  # perfil sin Trazabilidad: ni siquiera se arma la lista de personas
        nombre = None
    elif _elegido in _de_traz and not _farma_sin_clave:
        # El activo con su dibujo y nombre, y abajo 🔄 Cambiar de usuario (pedido de Edu, 4/12/2026).
        quien_sos.fila_de_avatares(_elegido, _de_traz, al_elegir=_al_elegir_traz)
        nombre = st.session_state.get("usuario")
    elif _elegido in _de_traz:
        # Eligió a una farmacéutica y falta su clave: los dibujos siguen a la vista para cambiar (Edu, 4/12/2026).
        nombre = quien_sos.botones(_de_traz, "usuario", al_elegir=_al_elegir_traz)
    else:
        nombre = quien_sos.botones(_de_traz, "usuario", al_elegir=_al_elegir_traz)
usuario = USUARIOS.get(nombre)
es_farmaceutica = bool(usuario and usuario["rol"].lower().startswith("farmac"))

# Clave de las farmacéuticas (pedido de Edu, 30/11/2026). Se activa poniendo en Secrets
#   clave_farmaceuticas = "la-clave"
# Al tocar Claudia o Fernanda se pide una sola vez por sesión del navegador; sin esa línea entran como siempre.
# Mientras no la pone, sigue como si no hubiera elegido nombre (así el resto de la app se sigue viendo).
if es_farmaceutica and CLAVE_FARMACEUTICAS and not st.session_state.get("farmaceutica_ok"):
    if st.session_state.pop("_pedir_clave_farma", False):
        quien_sos.dialogo_clave(nombre, CLAVE_FARMACEUTICAS, "farmaceutica_ok",
                                al_entrar=lambda: animacion.ir_a("desplegable_modo_trazabilidad"))
    with cuerpo_trazabilidad, st.container(border=True):
        st.markdown(f"🔒 **{nombre}, ingresá tu clave de farmacéutica**")
        quien_sos.caja_clave(CLAVE_FARMACEUTICAS, "farmaceutica_ok", "clave_farmaceutica_ingresada",
                             al_entrar=lambda: animacion.ir_a("desplegable_modo_trazabilidad"))
    cuerpo_trazabilidad.caption("¿No sos farmacéutica? Tocá tu nombre arriba.")
    usuario, es_farmaceutica = None, False

# Registros y Revisados solo aparecen si se elige una farmacéutica (Claudia o Fernanda).
puede_ver_registros = es_farmaceutica
if not ocr_disponible():
    cuerpo_trazabilidad.warning("El lector de texto (Tesseract) no está instalado: solo se van a leer los DataMatrix. Mirá el README.")


def procesar(contenido: bytes, nombre_archivo: str) -> list[dict]:
    """Lee una foto y devuelve un ítem por cada envase encontrado."""
    img = abrir(io.BytesIO(contenido))
    fecha, origen = fecha_de_la_foto(img, nombre_archivo)
    if fecha is None:
        fecha, origen = registro.ahora(), "fecha de carga (la foto no traía fecha)"
    calidad = medir(img)
    items = []
    for lectura in analizar(img):
        est, motivos = estado(lectura, calidad)
        items.append(
            dict(
                id=uuid.uuid4().hex,
                foto=contenido,
                archivo_foto=nombre_archivo,
                fecha_foto=fecha.strftime(registro.FORMATO_FECHA),
                origen_fecha_foto=origen,
                lectura=lectura.como_dict(),
                nitidez=calidad.nitidez,
                estado=est,
                motivos=motivos,
            )
        )
    return items


def reemplazar(item_id: str, contenido: bytes, nombre_archivo: str) -> None:
    """Cambia la foto de un ítem por una nueva (cuando la app pidió otra)."""
    items = st.session_state["items"]
    i = next(k for k, it in enumerate(items) if it["id"] == item_id)
    items[i : i + 1] = procesar(contenido, nombre_archivo)


def fue_corregido(it: dict, datos: dict) -> bool:
    original = {c: (it["lectura"].get(c) or "") for c, _ in CAMPOS}
    for c in EN_MAYUSCULAS:
        original[c] = original[c].upper()
    return any(datos[c] != original[c] for c, _ in CAMPOS)


def datos_de(it: dict) -> dict:
    """Los datos tal como están ahora en la tarjeta (con las correcciones a mano)."""
    datos = {c: st.session_state.get(f"{c}_{it['id']}", it["lectura"].get(c, "") or "").strip() for c, _ in CAMPOS}
    for c in EN_MAYUSCULAS:
        datos[c] = datos[c].upper()
    return datos


def faltantes(datos: dict) -> list[str]:
    """Lo que falta para poder guardar (vacío = se puede guardar)."""
    faltan = []
    if not gtin_es_valido(datos["gtin"]):
        faltan.append("el GTIN no cierra con el dígito verificador" if datos["gtin"] else "falta el GTIN")
    if not datos["serie"]:
        faltan.append("falta la serie")
    return faltan


def se_puede_guardar_junto(it: dict) -> bool:
    """Entra en "Guardar X fotos": se leyó bien (✅ o ⚠️) y tiene GTIN y serie."""
    return it["estado"] != ESTADO_OTRA_FOTO and not faltantes(datos_de(it))


def guardar_varios(lista: list[dict]) -> None:
    """Guarda de una vez todas las lecturas buenas. Las que ya estaban cargadas se descartan
    sin preguntar (pedido de Edu, 5/12/2026): solo se avisa cuántas fueron."""
    guardadas = descartadas = 0
    for it in lista:
        fila = fila_de(it)
        if registro.buscar(fila["gtin"], fila["serie"]):
            cerrar_tarjeta(it, None)
            descartadas += 1
            continue
        registro.guardar([fila])
        cerrar_tarjeta(it, None)
        guardadas += 1
    if guardadas:
        st.session_state["avisos"].append(("success", f"✅ Se guardaron correctamente {guardadas} foto(s)."))
        animacion.listo(se_grabaron(guardadas))
    avisar_descartadas(descartadas)


def se_descartaron(n: int) -> str:
    """Aviso de las fotos que no se grabaron porque ya estaban cargadas (pedido de Edu, 5/12/2026)."""
    if n == 1:
        return "Se descartó 1 foto porque ya estaba cargada en el sistema."
    return f"Se descartaron {n} fotos porque ya estaban cargadas en el sistema."


def avisar_descartadas(n: int) -> None:
    if n:
        st.session_state["avisos"].append(("info", "♻️ " + se_descartaron(n)))


def descartar_ya_cargadas(nuevos: list[dict]) -> int:
    """Saca de la pantalla, sin grabar ni preguntar, los envases que ya están en el sistema
    (mismo GTIN + serie en la planilla o en los meses archivados) o repetidos en la misma carga."""
    vistos = {
        (d["gtin"], d["serie"])
        for d in (datos_de(x) for x in st.session_state["items"] if x not in nuevos)
        if d["gtin"] and d["serie"]
    }
    descartadas = 0
    for it in nuevos:
        d = datos_de(it)
        clave = (d["gtin"], d["serie"])
        if not (d["gtin"] and d["serie"] and gtin_es_valido(d["gtin"])):
            continue
        if clave in vistos or registro.buscar(*clave):
            cerrar_tarjeta(it, None)
            descartadas += 1
        else:
            vistos.add(clave)
    return descartadas


def se_grabaron(n: int) -> str:
    """Frase del cartel al terminar de grabar (pedido de Edu, 2/12/2026)."""
    return "Se grabó 1 archivo" if n == 1 else f"Se grabaron {n} archivos"


def fila_de(it: dict) -> dict:
    """Arma la fila del registro con los datos de la tarjeta."""
    datos = datos_de(it)
    if fue_corregido(it, datos):
        estado_final = "Corregido a mano"
    elif it["estado"] == ESTADO_OK:
        estado_final = "Leído del DataMatrix"
    else:
        estado_final = "Revisado por el usuario"
    return dict(
        **datos,
        fecha_foto=it["fecha_foto"],
        origen_fecha_foto=it["origen_fecha_foto"],
        usuario=usuario["nombre"],
        rol=usuario["rol"],
        sucursal=SUCURSAL,
        archivo_foto=it["archivo_foto"],
        fuente=it["lectura"]["fuente"],
        estado=estado_final,
        gtin_valido=gtin_es_valido(datos["gtin"]),
        avisos=" · ".join(it["motivos"]),
    )


def cerrar_tarjeta(it: dict, aviso: tuple[str, str]) -> None:
    """Saca la tarjeta de la pantalla y deja todo listo para el próximo envase."""
    if aviso:
        st.session_state["avisos"].append(aviso)
    st.session_state["items"] = [x for x in st.session_state["items"] if x["id"] != it["id"]]
    for clave in [f"{c}_{it['id']}" for c, _ in CAMPOS] + [f"otra_{it['id']}"]:
        st.session_state.pop(clave, None)
    # Si no queda nada pendiente, vaciar también la carga de fotos.
    if not st.session_state["items"]:
        st.session_state["ronda"] += 1
        st.session_state["leidas"] = set()


def guardar_item(it: dict) -> None:
    """Guarda un envase. Si ya estaba cargado, no lo graba ni pregunta: lo descarta y avisa."""
    fila = fila_de(it)
    if registro.buscar(fila["gtin"], fila["serie"]):
        cerrar_tarjeta(it, None)
        avisar_descartadas(1)
        return
    registro.guardar([fila])
    animacion.listo(se_grabaron(1))
    cerrar_tarjeta(it, ("success", f"✅ Guardado: GTIN {fila['gtin']} · serie {fila['serie']}. Ya podés cargar la próxima foto."))


TIPOS_FOTO = ["jpg", "jpeg", "png", "webp", "heic", "heif"]  # heic/heif: fotos de iPhone

# Estilo de los dos botones grandes (📷 cámara y 🖼️ galería), en lugar del "Subir" de Streamlit.
ESTILO_BOTONES = """
<style>
/* 📷 / 🖼️ de Control de trazabilidad: estilo común (botones_foto.py), se agrega abajo */
/* Los dos botones en una sola línea, también en el celular. */
.st-key-fotos [data-testid="stHorizontalBlock"] { flex-wrap: nowrap !important; gap: 0.5rem; }
.st-key-fotos [data-testid="stColumn"] { flex: 1 1 0 !important; min-width: 0 !important; width: auto !important; }
/* "Sacar de nuevo" en las tarjetas ❌: mismo estilo que "Sacar foto", del alto de un botón común. */
[class*="st-key-recamara_"] [data-testid="stFileUploaderDropzoneInstructions"],
[class*="st-key-recamara_"] [data-testid="stFileChip"] { display: none !important; }
[class*="st-key-recamara_"] section { padding: 0; background: transparent; border: none; display: block; }
[class*="st-key-recamara_"] section > span, [class*="st-key-recamara_"] section button { display: block; width: 100%; max-width: none; }
[class*="st-key-recamara_"] section button {
  min-height: 2.5rem; font-size: 0 !important; border-radius: 0.5rem; background: #c62f3f; color: white; border: 1px solid #c62f3f;
}
[class*="st-key-recamara_"] section button * { display: none !important; }
[class*="st-key-recamara_"] section button::before { content: "📷  Sacar de nuevo"; font-size: 1rem; }
/* Consultas: botón "Escanear código o producto" en lugar del "Upload". */
.st-key-escanear [data-testid="stFileUploaderDropzoneInstructions"],
.st-key-escanear [data-testid="stFileChip"] { display: none !important; }
.st-key-escanear section { padding: 0; background: transparent; border: none; display: block; }
.st-key-escanear section > span, .st-key-escanear section button { display: block; width: 100%; max-width: none; }
.st-key-escanear section { text-align: center; }
.st-key-escanear section > span, .st-key-escanear section button { display: inline-block !important; width: auto !important; }
.st-key-escanear section button {
  min-height: 2rem; padding: .3rem .9rem; font-size: 0 !important; border-radius: 999px; background: #8B5A9E; color: white; border: 1px solid #8B5A9E;
}
.st-key-escanear section button * { display: none !important; }
/* Ícono de código de barras (dibujado en SVG) + texto, la mitad de grande que antes. */
.st-key-escanear section button::before { content: "Escanear código o producto"; font-size:1rem; padding-left: 1.7rem;
  background: url("data:image/svg+xml,%3Csvg%20xmlns%3D%27http%3A//www.w3.org/2000/svg%27%20viewBox%3D%270%200%2024%2016%27%20fill%3D%27white%27%3E%3Crect%20x%3D%270%27%20y%3D%270%27%20width%3D%272%27%20height%3D%2716%27/%3E%3Crect%20x%3D%273%27%20y%3D%270%27%20width%3D%271%27%20height%3D%2716%27/%3E%3Crect%20x%3D%275%27%20y%3D%270%27%20width%3D%273%27%20height%3D%2716%27/%3E%3Crect%20x%3D%279%27%20y%3D%270%27%20width%3D%271%27%20height%3D%2716%27/%3E%3Crect%20x%3D%2711%27%20y%3D%270%27%20width%3D%272%27%20height%3D%2716%27/%3E%3Crect%20x%3D%2714%27%20y%3D%270%27%20width%3D%271%27%20height%3D%2716%27/%3E%3Crect%20x%3D%2716%27%20y%3D%270%27%20width%3D%273%27%20height%3D%2716%27/%3E%3Crect%20x%3D%2720%27%20y%3D%270%27%20width%3D%271%27%20height%3D%2716%27/%3E%3Crect%20x%3D%2722%27%20y%3D%270%27%20width%3D%272%27%20height%3D%2716%27/%3E%3C/svg%3E") no-repeat left center / 1.3rem .9rem; }
</style>
"""

# En el celular, "capture" hace que el botón abra directo la cámara trasera.
# Streamlit no tiene esa opción, así que se la agregamos al botón con un poco de JavaScript.
# (Se usa la cámara del propio celular: funciona aunque la app se abra por http en el WiFi.)
SCRIPT_CAMARA = """
<script>
const doc = window.parent.document;
function ajustar() {
  doc.querySelectorAll('.st-key-camara input[type=file], [class*="st-key-recamara_"] input[type=file], .st-key-escanear input[type=file]').forEach(i => {
    if (i.getAttribute('capture') !== 'environment') i.setAttribute('capture', 'environment');
    if (i.getAttribute('accept') !== 'image/*') i.setAttribute('accept', 'image/*');
  });
  // Galería: con estos tipos (y no "image/*") el iPhone pasa sus fotos HEIC a JPG al elegirlas y deja elegir
  // varias a la vez (pedido de Edu, 2/12/2026). Y siempre "multiple", por si el navegador lo perdió.
  doc.querySelectorAll('.st-key-galeria input[type=file], .st-key-foto_consulta input[type=file]').forEach(i => {
    if (i.getAttribute('accept') !== 'image/jpeg,image/png,image/webp') i.setAttribute('accept', 'image/jpeg,image/png,image/webp');
  });
  doc.querySelectorAll('.st-key-galeria input[type=file]').forEach(i => { if (!i.multiple) i.multiple = true; });
}
ajustar();
new MutationObserver(ajustar).observe(doc.body, {childList: true, subtree: true});
</script>
"""


ESTILO_BOTONES = ESTILO_BOTONES.replace("</style>", botones_foto.css("camara", "galeria") + "</style>", 1)


def botones_de_foto(ronda: int) -> list:
    """Dos botones grandes: elegir de la galería o sacar foto con la cámara."""
    st.markdown(ESTILO_BOTONES, unsafe_allow_html=True)
    with st.container(key="fotos"):
        col_gal, col_cam = st.columns(2)  # primero Galería y después Sacar foto (pedido de Edu, 2/12)
    with col_cam:
        with st.container(key="camara"):
            de_camara = st.file_uploader(
                "Cámara", type=TIPOS_FOTO, accept_multiple_files=True, key=f"camara_{ronda}", label_visibility="collapsed"
            )
    with col_gal:
        with st.container(key="galeria"):
            de_galeria = st.file_uploader(
                "Galería", type=TIPOS_FOTO, accept_multiple_files=True, key=f"galeria_{ronda}", label_visibility="collapsed"
            )
    components.html(SCRIPT_CAMARA, height=0)
    return list(de_camara or []) + list(de_galeria or [])


# Pestañas de Trazabilidad grandes y fáciles de tocar en el celular (pedido de Edu, 2/12/2026).
cuerpo_trazabilidad.markdown(
    "<style>.st-key-cuerpo_trazabilidad [role='tablist'] { display: flex !important; gap: .35rem; width: 100%; }"
    ".st-key-cuerpo_trazabilidad [role='tab'] { flex: 1 1 0; display: flex; justify-content: center; align-items: center;"
    " min-height: 3.2rem; padding: .5rem .3rem; border-radius: .8rem .8rem 0 0; background: #e7f6ee; }"
    ".st-key-cuerpo_trazabilidad [role='tab'][aria-selected='true'] { background: #c9ecd9; }"
    ".st-key-cuerpo_trazabilidad [role='tab'] p { font-size: 1.08rem !important; font-weight: 700; color: #1f6b4a;"
    " white-space: normal; text-align: center; line-height: 1.15; }</style>", unsafe_allow_html=True)
def _tab_del_atajo(nombres: list[str]) -> None:
    """Si un atajo del Asistente pidió una pestaña ("abrir archivados"), queda elegida (si este perfil la tiene)."""
    pedida = st.session_state.pop(pedidos_asistente.TAB_PEDIDA, None)
    if pedida in nombres:
        clave = pedidos_asistente.TAB_TRAZ
        if "📝 A Registrar" not in nombres:
            clave += "_omar" if "✅ Validar" in nombres else "_mostrador"
        st.session_state[clave] = pedida


if puede_ver_registros:
    # Las farmacéuticas tienen tres secciones, así que van en pestañas.
    # Al elegir a Claudia o Fernanda se abre directo "📄 Registros" (pedido de Edu, 30/11).
    # 2/12/2026: ya no hay "Revisados": al marcar revisado pasa directo a "Archivados" (pedido de Edu).
    # 2/12/2026: las pestañas dicen "A Registrar" y "Archivados", más grandes (pedido de Edu).
    # 4/12/2026: A Registrar va primera y siempre elegida: es la tarea del día de las farmacéuticas (pedido de Edu).
    nombres_tabs = ["📝 A Registrar", "📷 Leer fotos", "📦 Archivados"]
    _tab_del_atajo(nombres_tabs)
    try:
        tab_pendientes, tab_leer, tab_revisados = cuerpo_trazabilidad.tabs(nombres_tabs, default=None if pedidos_asistente.TAB_TRAZ in st.session_state else "📝 A Registrar",
                                                                          key=pedidos_asistente.TAB_TRAZ)
    except TypeError:  # Streamlit viejo (antes de 1.50) no tiene "default": abre en la primera
        tab_pendientes, tab_leer, tab_revisados = cuerpo_trazabilidad.tabs(nombres_tabs)
elif usuario:
    # Mostrador: además de leer, cada uno ve lo que grabó (pedido de Edu, 2/12/2026).
    if usuario.get("ve_notas") and ve("validar") and "modo_entrada" not in secciones_del_perfil():
        # Omar: además, ✅ Validar borradores y ver notas (salió de Gestión de Precios; pedido de Edu, 2/12/2026).
        _tab_del_atajo(["📷 Leer fotos", "📄 Lo grabado", "✅ Validar"])
        tab_leer, tab_mios, tab_validar = cuerpo_trazabilidad.tabs(["📷 Leer fotos", "📄 Lo grabado", "✅ Validar"],
                                                                   key=pedidos_asistente.TAB_TRAZ + "_omar")
        with tab_validar:
            seccion_precios.validar_en_trazabilidad(
                str(SECRETOS.get("clave_validar", "") or "").strip() or CLAVE_APP)
    else:
        _tab_del_atajo(["📷 Leer fotos", "📄 Lo grabado"])
        tab_leer, tab_mios = cuerpo_trazabilidad.tabs(["📷 Leer fotos", "📄 Lo grabado"],
                                                      key=pedidos_asistente.TAB_TRAZ + "_mostrador")
    tab_pendientes = tab_revisados = None
else:
    # Sin nombre elegido: solo la lista de personas.
    tab_leer = cuerpo_trazabilidad
    tab_pendientes = tab_revisados = None
if puede_ver_registros or not usuario:
    tab_mios = None

# ------------------------------------------------------------ notas u observaciones (para mejorar la app)
# Cualquiera deja una nota. Quien tiene "ve_notas" en usuarios.json (Omar) ve todas y las borra
# a medida que aplica los cambios. Los demás ven las suyas hasta que cierran la app.
# Va chiquito, justo debajo de los botones de foto (pedido de Edu: no es tan importante).
def nota_u_observacion() -> None:
    st.session_state.setdefault("mis_notas", [])
    if not usuario:
        return
    st.markdown("<style>.st-key-nota button p { font-size:1rem !important; color: #6b6b6b; }</style>",
                unsafe_allow_html=True)
    with st.container(key="nota"):
        with st.popover("📝 Nota u observación"):
            st.caption("¿Algo para cambiar, arreglar o agregar a la app? Escribilo acá y le llega a Omar.")
            texto_nota = st.text_area("Tu nota", key="texto_nota", label_visibility="collapsed",
                                      placeholder="Ej.: que el botón de guardar sea más grande")

            def enviar_nota():
                texto = st.session_state.get("texto_nota", "").strip()
                if texto:
                    st.session_state["mis_notas"].append(registro.guardar_nota(usuario["nombre"], texto))
                    animacion.listo('Nota enviada')
                    st.session_state["texto_nota"] = ""
                    st.session_state["nota_enviada"] = True

            st.button("📨 Enviar nota", key="btn_nota", on_click=enviar_nota, disabled=not texto_nota.strip())
            if st.session_state.pop("nota_enviada", False):
                st.success("¡Gracias! La nota quedó guardada.")
            if st.session_state["mis_notas"] and not usuario.get("ve_notas"):
                st.write("**Tus notas de hoy:**")
                for n in st.session_state["mis_notas"]:
                    st.markdown(f"- {n['nota']} _({n['fecha']})_")

            # Clave opcional para ver las notas (clave_notas en Secrets). Sin clave configurada, Omar las ve directo.
            clave_notas = str(SECRETOS.get("clave_notas", "") or "")
            puede_ver_notas = usuario.get("ve_notas") and (
                not clave_notas or st.session_state.get("clave_notas_ok")
            )
            if usuario.get("ve_notas") and not puede_ver_notas:
                escrita = st.text_input("Clave para ver las notas", type="password", key="clave_notas_txt")
                if escrita and escrita == clave_notas:
                    st.session_state["clave_notas_ok"] = True
                    st.rerun()
                elif escrita:
                    st.error("Clave incorrecta.")

            if puede_ver_notas:
                notas = registro.leer_notas()
                st.divider()
                st.write(f"**Notas del equipo ({len(notas)})**" if len(notas) else "**No hay notas del equipo.**")
                for n in notas.itertuples():
                    c1, c2 = st.columns([5, 2])
                    c1.markdown(f"**{n.usuario}** · {n.fecha}  \n{n.nota}")
                    if c2.button("✅ Listo, borrar", key=f"borrar_nota_{n.id}", use_container_width=True):
                        registro.borrar_nota(n.id)
                        animacion.listo('Nota borrada')
                        st.rerun()


# ------------------------------------------------------------ función 1: leer
with tab_leer:
    # Mensajes del último guardado (se muestran una vez y se borran).
    for tipo, texto in st.session_state["avisos"]:
        getattr(st, tipo)(texto)
    st.session_state["avisos"] = []

    # Los botones de foto aparecen recién al elegir quién sos (pedido de Edu, 2/12/2026).
    fotos = []
    if usuario:
        st.write(
            "Elegí la foto de la galería o sacá una. Que se vea el **cuadradito (DataMatrix)** y los datos "
            "impresos al lado, de cerca, con buena luz y sin reflejos. **Se lee sola al cargarla.**"
        )
        fotos = botones_de_foto(st.session_state["ronda"])
        nota_u_observacion()
    if usuario:
        # Leer automáticamente las fotos nuevas (sin tener que tocar otro botón).
        nuevas = [f for f in fotos or [] if hashlib.sha1(f.getvalue()).hexdigest() not in st.session_state["leidas"]]
        if nuevas:
            with st.spinner("Leyendo…"):
                for foto in nuevas:
                    contenido = foto.getvalue()
                    st.session_state["leidas"].add(hashlib.sha1(contenido).hexdigest())
                    try:
                        st.session_state["items"] += procesar(contenido, foto.name)
                    except Exception as e:
                        st.error(f"No se pudo abrir {foto.name}: {e}")
            # Guardado automático (pedido de Edu, 23/11/2026): las que se leyeron del DataMatrix
            # (✅, exactas) se guardan solas. Las ⚠️ esperan que alguien las compare con el envase,
            # y las ❌ piden otra foto.
            nuevos = [it for it in st.session_state["items"] if it.get("auto") is None]
            for it in nuevos:
                it["auto"] = True
            # Las que ya estaban cargadas se descartan sin preguntar (pedido de Edu, 5/12/2026).
            descartadas = descartar_ya_cargadas(nuevos)
            avisar_descartadas(descartadas)
            nuevos = [it for it in nuevos if it in st.session_state["items"]]
            listas = [it for it in nuevos if it["estado"] == ESTADO_OK and se_puede_guardar_junto(it)]
            malas = [it for it in nuevos if it["estado"] == ESTADO_OTRA_FOTO or faltantes(datos_de(it))]
            if listas:
                guardar_varios(listas)
            if malas:
                nombres = ", ".join(f"**{it['archivo_foto']}**" for it in malas)
                st.session_state["avisos"].append(
                    ("error", f"❌ No se pudo leer bien: {nombres}. **Sacá otra foto de ese envase** (está abajo, marcado con ❌).")
                )
                animacion.error("hubo un error en " + ("la foto cargada" if len(malas) == 1 else f"{len(malas)} fotos cargadas")
                                + ". Sacá otra, está abajo con ❌")
            if listas or malas or descartadas:
                st.rerun()

    items = st.session_state["items"] if usuario else []

    # Varias fotos a la vez: un solo botón para guardar todas las que se leyeron bien.
    if len(items) > 1:
        buenas = [it for it in items if se_puede_guardar_junto(it)]
        malas = [it for it in items if it["estado"] == ESTADO_OTRA_FOTO or faltantes(datos_de(it))]
        with st.container(border=True):
            if buenas:
                if st.button(f"💾 Guardar {len(buenas)} foto(s)", type="primary", key="guardar_todas", use_container_width=True):
                    guardar_varios(buenas)
                    st.rerun()
                if any(it["estado"] != ESTADO_OK for it in buenas):
                    st.caption("Las marcadas ⚠️ se leyeron del texto impreso: miralas abajo antes de guardar.")
            if malas:
                nombres = ", ".join(f"**{it['archivo_foto']}**" for it in malas)
                if buenas:
                    texto = f"Se guardan todas **excepto {len(malas)}** que no se leyeron bien: {nombres}."
                else:
                    texto = f"Ninguna foto se leyó bien: {nombres}."
                st.warning(texto + " **Volvé a sacar esa(s) foto(s)**: están abajo, marcadas con ❌.")

    for it in items:
        lec = it["lectura"]
        with st.container(border=True):
            # Arriba de todo: el estado y el botón Guardar, para no tener que bajar con el scroll.
            st.markdown(f"### {it['estado']}")
            datos = datos_de(it)
            faltan = faltantes(datos)
            etiqueta = "💾 Guardar" if it["estado"] == ESTADO_OK else "💾 Coincide con el envase: guardar"
            if st.button(etiqueta, type="primary", key=f"guardar_{it['id']}", disabled=bool(faltan), use_container_width=True):
                guardar_item(it)
                st.rerun()
            if faltan:
                st.caption("Para guardar: " + " y ".join(faltan) + ". Corregilo abajo o sacá otra foto.")

            if it["estado"] == ESTADO_OTRA_FOTO:
                st.error(
                    "**No estoy seguro de haber leído bien.** " + " · ".join(it["motivos"])
                    + ". Sacá otra foto más de cerca y con buena luz, o corregí los datos a mano mirando el envase."
                )
                # Dos opciones claras: volver a sacar la foto (abre la cámara) o quitar esta tarjeta.
                col_otra, col_cancelar = st.columns(2)
                with col_otra:
                    with st.container(key=f"recamara_{it['id']}"):
                        otra_foto = st.file_uploader(
                            "Sacar de nuevo", type=TIPOS_FOTO, key=f"otra_{it['id']}", label_visibility="collapsed"
                        )
                if col_cancelar.button("🗑️ Cancelar y eliminar", key=f"cancelar_{it['id']}", use_container_width=True):
                    cerrar_tarjeta(it, ("info", "Se eliminó esa foto sin guardar nada."))
                    st.rerun()
                if otra_foto is not None:
                    reemplazar(it["id"], otra_foto.getvalue(), otra_foto.name)
                    st.rerun()
            elif it["motivos"]:
                st.warning(" · ".join(it["motivos"]))

            # Debajo: los datos leídos (se pueden corregir) y la foto, más chica.
            for (campo, titulo), col in zip(CAMPOS, st.columns(len(CAMPOS))):
                col.text_input(titulo, value=lec.get(campo, ""), key=f"{campo}_{it['id']}")
            st.image(it["foto"], caption=it["archivo_foto"], width=320)
            st.caption(f"Leído desde: {lec['fuente']} · Foto del {it['fecha_foto']} ({it['origen_fecha_foto']})")

    if len(items) > 1 and st.button("🧹 Descartar todo y empezar de nuevo"):
        st.session_state["items"] = []
        st.session_state["ronda"] += 1
        st.session_state["leidas"] = set()
        st.rerun()

def borrar_con_doble_confirmacion(clave: str, etiqueta: str, accion) -> None:
    """Botón de borrar que pregunta dos veces antes de hacerlo (por si se tocó sin querer).
    Paso 0: botón "Eliminar…" · Paso 1: "¿Seguro?" · Paso 2: "Última confirmación" → borra."""
    paso = st.session_state.get(f"paso_{clave}", 0)

    def ir_a(n):
        st.session_state[f"paso_{clave}"] = n
        st.rerun()

    if paso == 0:
        if st.button(etiqueta, key=f"{clave}_0"):
            ir_a(1)
    elif paso == 1:
        st.warning("**¿Seguro que querés eliminar?** (pregunta 1 de 2)")
        c1, c2 = st.columns(2)
        if c1.button("Sí, seguir", key=f"{clave}_1_si", use_container_width=True):
            ir_a(2)
        if c2.button("Cancelar", key=f"{clave}_1_no", use_container_width=True):
            ir_a(0)
    else:
        st.error("**Última confirmación:** se borra para siempre y **no se puede deshacer**. ¿Eliminar? (pregunta 2 de 2)")
        c1, c2 = st.columns(2)
        if c1.button("🗑️ Sí, eliminar", key=f"{clave}_2_si", type="primary", use_container_width=True):
            st.session_state[f"paso_{clave}"] = 0
            accion()
            st.rerun()
        if c2.button("Cancelar", key=f"{clave}_2_no", use_container_width=True):
            ir_a(0)


# ------------------------------------------------------------ función 2: registros

def filtrar(datos, clave: str):
    """Filtros comunes: por quién lo subió (vacío = todos) y buscador. Lo más nuevo arriba."""
    c1, c2 = st.columns(2)
    quienes = c1.multiselect(
        "Quién lo subió", sorted(u for u in datos["usuario"].unique() if u), key=f"filtro_{clave}",
        placeholder="Todos",
    )
    buscar = c2.text_input("Buscar (GTIN, serie o lote)", key=f"buscar_{clave}")
    vista = datos.iloc[::-1]
    if quienes:
        vista = vista[vista["usuario"].isin(quienes)]
    if buscar:
        b = buscar.strip().upper()
        vista = vista[vista[["gtin", "serie", "lote"]].apply(lambda col: col.str.upper().str.contains(b, regex=False)).any(axis=1)]
    return vista


# Lo que va en "Más detalles" de cada registro (pedido de Edu, 1/12: arriba solo serie, GTIN,
# quién lo subió y la fecha). La planilla y el Excel siguen teniendo todo.
DETALLES_REGISTRO = {
    "lote": "Lote",
    "vencimiento": "Vencimiento",
    "elaboracion": "Elaboración",
    "fecha_foto": "Fecha de la foto",
    "fuente": "Cómo se leyó",
    "revisado_por": "Revisado por",
    "revisado_el": "Revisado el",
}
POR_PAGINA = 20  # registros que se ven de una vez; "Ver más" muestra los siguientes


def sin_segundos(fecha: str) -> str:
    """'01/12/2026 14:32:10' -> '01/12/2026 14:32' (para que entre en una línea en el celular)."""
    return fecha[:-3] if len(fecha) == 19 and fecha[-3] == ":" else fecha


def clave_tilde(r) -> str:
    return f"tilde_{r.gtin}_{r.serie}"


def tarjeta_registro(r, con_tilde: bool = False) -> None:
    """Un registro: 1º N° de serie, 2º GTIN (los dos con botón copiar), 3º quién lo subió y cuándo.
    El resto, en "Más detalles". El botón copiar es el de st.code: aparece al pasar el mouse
    (en la PC) o al tocar el número (en el celular)."""
    with st.container(border=True, key=f"reg_{'p' if con_tilde else 'r'}_{r.gtin}_{r.serie}"):
        st.caption("N° de serie")
        st.code(r.serie or "—", language=None)
        st.caption("GTIN")
        st.code(r.gtin or "—", language=None)
        st.caption(f"👤 Subió: **{r.usuario or '—'}** · 📅 {sin_segundos(r.fecha_registro) or '—'}")
        detalles = [f"- **{t}:** {getattr(r, c)}" for c, t in DETALLES_REGISTRO.items() if getattr(r, c, "")]
        with st.popover("Más detalles"):  # popover: así puede ir adentro del desplegable del día
            st.markdown("\n".join(detalles) if detalles else "Sin más datos.")
        if con_tilde:
            # Al tildarlo aparece al lado 💾 Guardar: queda revisado y archivado solo ese (pedido de Edu, 2/12/2026).
            col_tilde, col_guardar = st.columns([3, 2], vertical_alignment="center")
            col_tilde.checkbox("✔ Revisado", key=clave_tilde(r))
            if st.session_state.get(clave_tilde(r)):
                col_guardar.button("💾 Guardar", key=f"guardar1_{r.gtin}_{r.serie}", type="primary",
                                   use_container_width=True, on_click=guardar_revisados, args=([(r.gtin, r.serie)],))


def guardar_revisados(claves: list[tuple[str, str]]) -> None:
    """Marca revisados (por la farmacéutica elegida) y los pasa a Archivados, a su mes."""
    n = registro.marcar_revisados(claves, usuario["nombre"])
    registro.archivar_revisados()
    animacion.listo('Quedó revisado y archivado' if n == 1 else f'Quedaron {n} revisados y archivados')
    for clave in [k for k in st.session_state if str(k).startswith("tilde_")] + ["todos_pend"]:
        st.session_state.pop(clave, None)
    st.toast(f"{n} registro(s) revisado(s) y archivado(s) 📦")


# Tarjetas más chicas (pedido de Edu, 2/12/2026: "reducir la información"): menos aire entre renglones
# y recuadros de serie/GTIN más bajos.
ESTILO_TARJETAS = """<style>
[class*="st-key-reg_"] { gap: .35rem !important; padding: .6rem .8rem !important; }
[class*="st-key-reg_"] pre { padding: .35rem .7rem !important; margin: 0 !important; }
[class*="st-key-reg_"] [data-testid="stCaptionContainer"] { margin: 0 !important; line-height: 1.2; }
[class*="st-key-reg_"] [data-testid="stPopover"] button { min-height: 2rem; padding: .1rem .7rem; }
/* ✔ Revisado y 💾 Guardar en el mismo renglón, también en el celular. */
/* Pegados (pedido de Edu, 2/12/2026): cada uno ocupa solo lo que necesita, uno al lado del otro. */
[class*="st-key-reg_p_"] [data-testid="stHorizontalBlock"] { flex-wrap: nowrap !important; gap: .8rem !important;
  justify-content: flex-start !important; }
[class*="st-key-reg_p_"] [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] { flex: 0 0 auto !important;
  min-width: 0 !important; width: auto !important; }
[class*="st-key-guardar1_"] button { padding: .3rem 1.1rem !important; min-height: 2.3rem; }
</style>"""


# Los botones de cada día, más grandes (pedido de Edu, 4/12/2026).
ESTILO_DIAS = """<style>
[class*="st-key-dia_"] summary { min-height: 3.4rem; padding: .7rem 1rem !important; }
[class*="st-key-dia_"] summary p { font-size: 1.3rem !important; font-weight: 800 !important; }
</style>"""
# En A Registrar, los días con más de 2 días sin revisar se van poniendo rojos, cada vez más fuerte (como la bandeja
# de Germán; pedido de Edu, 4/12/2026): (desde cuántos días, color fuerte, color suave).
ROJOS_POR_DIAS = [(7, "#B91C1C", "#FBD5D5"), (5, "#DC2626", "#FCE0E0"), (4, "#EF4444", "#FDE8E8"), (3, "#F87171", "#FEF0F0")]


def dias_de_atraso(filas) -> int | None:
    """Cuántos días pasaron desde el día de esos registros (según "Guardado el")."""
    from datetime import datetime as _dt

    try:
        dia = _dt.strptime(str(filas["fecha_registro"].iloc[0])[:10], "%d/%m/%Y").date()
    except (ValueError, IndexError, KeyError):
        return None
    return (registro.ahora().date() - dia).days


def rojo_del_dia(dias: int | None) -> tuple[str, str] | None:
    if dias is None or dias <= 2:
        return None
    return next((fuerte, suave) for desde, fuerte, suave in ROJOS_POR_DIAS if dias >= desde)


def lista_de_tarjetas(vista, clave: str, con_tilde: bool = False) -> None:
    """Los registros agrupados por día en desplegables (pedido de Edu, 2/12/2026): "Hoy (3)", "Ayer (5)",
    "Lunes 30/11 (2)"... Solo el primero viene abierto, así no hay que deslizar tanto. Adentro, de a POR_PAGINA."""
    st.markdown(ESTILO_TARJETAS + ESTILO_DIAS, unsafe_allow_html=True)
    for n, (dia, filas) in enumerate(registro.por_dia(vista)):
        etiqueta = f"📅 {dia} ({len(filas)})"
        dias = dias_de_atraso(filas) if con_tilde else None
        rojo = rojo_del_dia(dias)
        if rojo:
            fuerte, suave = rojo
            etiqueta += f" · ⏰ {dias} días"
            st.markdown(f"<style>.st-key-dia_{clave}_{n} {{ border-left: 8px solid {fuerte} !important; }}"
                        f".st-key-dia_{clave}_{n} summary {{ background: linear-gradient(90deg, {suave}, #ffffff00) !important; }}"
                        f".st-key-dia_{clave}_{n} summary p {{ color: {fuerte} !important; }}</style>",
                        unsafe_allow_html=True)
        with st.expander(etiqueta, expanded=n == 0, key=f"dia_{clave}_{n}"):
            sub = f"{clave}_{n}"
            cuantos = st.session_state.get(f"pagina_{sub}", POR_PAGINA)
            for r in filas.head(cuantos).itertuples():
                tarjeta_registro(r, con_tilde)
            if len(filas) > cuantos:
                resto = len(filas) - cuantos
                if st.button(f"⬇️ Ver {min(resto, POR_PAGINA)} más (quedan {resto})", key=f"ver_mas_{sub}",
                             use_container_width=True):
                    st.session_state[f"pagina_{sub}"] = cuantos + POR_PAGINA
                    st.rerun()


# 📋 Vista general de A Registrar (pedido de Edu, 7/12/2026: "un vistazo general", como la de Germán): todos los
# pendientes en lista compacta, un renglón por registro (serie · GTIN · quién · hora), agrupados por día y con el
# rojo de atraso. Es solo para mirar: tildar y guardar sigue en "🗂️ Por día".
ESTILO_VISTA_REGISTROS = """<style>
.vista-registros { font-size: 1rem; line-height: 1.4; }
.vista-registros .vr-dia { font-weight: 800; font-size: 1.1rem; margin: .7rem 0 .2rem; padding: .2rem .5rem;
  border-left: 6px solid #0F766E; border-radius: 6px; background: #E6F4F1; color: #0F766E; }
.vista-registros .vr-reg { border-bottom: 1px solid #E5E7EB; padding: .3rem .5rem; overflow-wrap: anywhere; }
.vista-registros .vr-serie { font-family: monospace; font-weight: 800; font-size: 1.05rem; }
.vista-registros .vr-det { color: #4B5563; font-size:1rem; }
</style>"""


VER_COMO = ["🗂️ Por día", "📋 Vista general"]


def ver_como(clave: str) -> bool:
    """Los dos botones "🗂️ Por día / 📋 Vista general". Devuelve True si se eligió la vista general."""
    return st.segmented_control("Ver como", VER_COMO, default=VER_COMO[0], key=clave,
                                label_visibility="collapsed") == VER_COMO[1]


def vista_general_registros(vista, clave: str = "pend", con_atraso: bool = True) -> None:
    vista = vista_general.buscador(vista, ["serie", "gtin", "usuario", "lote", "fecha_registro", "revisado_por"], clave,
                                   "serie, GTIN o nombre")
    filas = []
    for dia, del_dia in registro.por_dia(vista):
        dias = dias_de_atraso(del_dia) if con_atraso else None
        rojo = rojo_del_dia(dias)
        estilo = f' style="border-color:{rojo[0]};background:{rojo[1]};color:{rojo[0]};"' if rojo else ""
        filas.append(f'<div class="vr-dia"{estilo}>📅 {html.escape(dia)} ({len(del_dia)})'
                     + (f" · ⏰ {dias} días" if rojo else "") + "</div>")
        for r in del_dia.itertuples():
            hora = sin_segundos(str(r.fecha_registro))[11:] or "—"
            filas.append(f'<div class="vr-reg"><span class="vr-serie">{html.escape(r.serie or "—")}</span>'
                         f'<div class="vr-det">GTIN {html.escape(r.gtin or "—")} · 👤 {html.escape(r.usuario or "—")}'
                         f" · 🕒 {html.escape(hora)}"
                         + (f" · ✔ {html.escape(r.revisado_por)}" if getattr(r, "revisado_por", "") else "")
                         + "</div></div>")
    st.markdown(ESTILO_VISTA_REGISTROS + '<div class="vista-registros">' + "".join(filas) + "</div>",
                unsafe_allow_html=True)


def descargas(tabla, nombre: str, clave: str) -> None:
    """Botón para bajar la tabla en Excel. El título y el nombre del archivo llevan
    el rango de fechas de lo que se está mostrando (según "Guardado el")."""
    rango = registro.rango_de_fechas(tabla["Guardado el"]) if "Guardado el" in tabla else ""
    titulo = f"{nombre} {rango}".strip()
    archivo = titulo.replace("/", "-")  # en un nombre de archivo no puede ir "/"
    # Más grande y verde planilla, con el texto que pidió Edu (4/12/2026).
    st.markdown(f"<style>.st-key-xlsx_{clave} button {{ min-height: 3.4rem; border-radius: 14px;"
                " border: 2px solid #1D6F42 !important; background: linear-gradient(90deg, #E8F5EC, #ffffff) !important;"
                " box-shadow: 0 3px 10px rgba(29, 111, 66, .18); }"
                f" .st-key-xlsx_{clave} button p {{ font-size: 1.2rem !important; font-weight: 800; color: #1D6F42; }}"
                "</style>", unsafe_allow_html=True)
    st.markdown(exportar.estilo_iconos({exportar.ICONO_EXCEL: [f"xlsx_{clave}"]}), unsafe_allow_html=True)
    st.download_button(
        "Descargar trazabilidad a Excel", exportar.diferido(registro.a_excel, tabla, titulo), f"{archivo}.xlsx",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", key=f"xlsx_{clave}",
        use_container_width=True,
    )
    # 🖨️ Imprimir y PDF de la misma tabla (pedido de Omar, 4/12/2026).
    exportar.botones(tabla, titulo, archivo, f"traza_{clave}", grande=True)


datos = registro.leer() if puede_ver_registros else registro.leer().iloc[0:0]
if puede_ver_registros and (datos["revisado_por"] != "").any():
    # Los que habían quedado en la vieja solapa "Revisados" pasan solos a Archivados, a su mes.
    registro.archivar_revisados()
    datos = registro.leer()
pendientes = datos[datos["revisado_por"] == ""]

# 📄 Lo grabado (mostrador, pedido de Edu, 2/12/2026): se ve lo propio o lo de todo el equipo, lo más nuevo
# arriba, con el mismo formato de tarjeta y el botón copiar. Solo para mirar: tildar y borrar sigue siendo de
# las farmacéuticas.
if tab_mios is not None:
    with tab_mios:
        todos_los_registros = registro.leer()
        # Trazabilidad la ven solo las farmacéuticas (regla de Edu, 7/12/2026): el mostrador ve solo lo que subió
        # cada uno. "👥 Todo el equipo" queda solo para el perfil de Omar (acceso total).
        if perfiles.yo(PERFIL) == "Omar" or not CLAVES_PERFILES:
            de_quien = st.segmented_control("Ver", ["👤 Lo mío", "👥 Todo el equipo"], default="👤 Lo mío",
                                            key="ver_grabado", label_visibility="collapsed")
        else:
            de_quien = "👤 Lo mío"
        solo_mio = de_quien != "👥 Todo el equipo"
        mios = todos_los_registros[todos_los_registros["usuario"] == usuario["nombre"]] if solo_mio else todos_los_registros
        if mios.empty:
            st.info("Todavía no grabaste nada. Cuando guardes una foto, aparece acá." if solo_mio
                    else "Todavía no hay nada grabado.")
        else:
            ayuda_oculta(("Lo que grabaste vos" if solo_mio else "Lo que grabó todo el equipo")
                  + " y todavía no se archivó. Lo más nuevo arriba.")
            buscar_mio = st.text_input("Buscar (GTIN, serie o lote)", key="buscar_mios")
            vista_mia = mios.iloc[::-1]
            if buscar_mio.strip():
                b = buscar_mio.strip().upper()
                vista_mia = vista_mia[vista_mia[["gtin", "serie", "lote"]].apply(
                    lambda col: col.str.upper().str.contains(b, regex=False)).any(axis=1)]
            st.write(f"{len(vista_mia)} registro(s).")
            if ver_como("ver_mios"):
                # 📋 Vista general de Lo que grabé (pedido de Edu, 7/12/2026): lo de esta semana (últimos 7 días).
                import pandas as pd
                from datetime import timedelta

                fechas = pd.to_datetime(vista_mia["fecha_registro"].astype(str).str[:10], format="%d/%m/%Y",
                                        errors="coerce").dt.date
                desde = registro.ahora().date() - timedelta(days=6)
                semana = vista_mia[fechas >= desde]
                st.markdown(f"**📅 Esta semana: {len(semana)} registro(s)**")
                if semana.empty:
                    st.info("Esta semana todavía no hay nada grabado.")
                else:
                    vista_general_registros(semana, "mios", con_atraso=False)
            else:
                lista_de_tarjetas(vista_mia, "mios")

if puede_ver_registros:
    with tab_pendientes:
        if pendientes.empty:
            st.info("No hay registros pendientes de revisión. 🎉")
        else:
            # Quién lo subió y Buscar van al final, en "🧰 Más herramientas de trazabilidad" (pedido de Edu,
            # 4/12/2026): arriba queda solo la lista. Se dibujan abajo pero filtran la lista de arriba.
            arriba = st.container()
            abajo = st.container()
            with abajo:
                hay_filtro = bool(st.session_state.get("filtro_pend")) or bool(str(st.session_state.get("buscar_pend") or "").strip())
                with st.expander("🧰 Más herramientas de trazabilidad" + (" · 🔎 filtrando" if hay_filtro else ""),
                                 expanded=hay_filtro):
                    vista = filtrar(pendientes, "pend")
            with arriba:
                # Arriba, en dos renglones claros: cuántos hay y qué hacer (pedido de Edu, 4/12/2026).
                st.markdown(f"### 📝 {len(vista)} registro(s) para revisar"
                            + (" (con filtro: lo cambiás abajo, en 🧰)" if hay_filtro else ""))
                tabla = vista[list(COLUMNAS_REGISTRO)].rename(columns=COLUMNAS_REGISTRO)
                ayuda_oculta(f"{usuario['nombre']}: tildá **✔ Revisado** en los que ya confirmaste y tocá **💾 Guardar**. "
                      "Pasan a 📦 Archivados. Lo más nuevo arriba. **📋 Vista general** muestra todo de un vistazo, "
                      "un renglón por registro (para tildar, volvé a 🗂️ Por día).")
                # 📊 Trabajar con Excel (pedido de Edu, 7/12/2026): baja A Registrar, se tilda y se sube de vuelta.
                trabajar_excel.boton(trabajar_excel.TRAZABILIDAD, "A Registrar",
                                     lambda: trabajar_excel.hojas_trazabilidad(
                                         registro.leer().query("revisado_por == ''")),
                                     usuario["nombre"], "traza")
                # Los tildados se leen antes de dibujar, así "Guardar todos" puede ir arriba y abajo de la lista.
                tildados = [(r.gtin, r.serie) for r in vista.itertuples() if st.session_state.get(clave_tilde(r))]

                def guardar_todos(donde: str) -> None:
                    st.button(f"💾 Guardar todos los tildados ({len(tildados)})", type="primary", disabled=not tildados,
                              key=f"pasar_revisados{donde}", use_container_width=True, on_click=guardar_revisados,
                              args=(tildados,))

                # "Seleccionar todo" tilda todos los que coinciden con el filtro y la búsqueda (también los de "Ver más").
                def tildar_todos(filas=list(vista.itertuples())):
                    for r in filas:
                        st.session_state[clave_tilde(r)] = st.session_state["todos_pend"]

                if ver_como("ver_pend"):
                    vista_general_registros(vista)
                else:
                    # Más grande (pedido de Edu, 7/12/2026).
                    st.markdown("<style>.st-key-todos_pend p { font-size: 1.15rem !important; font-weight: 700; }"
                                ".st-key-todos_pend label > span:first-child { transform: scale(1.2); }</style>",
                                unsafe_allow_html=True)
                    st.checkbox(f"Seleccionar todo ({len(vista)})", key="todos_pend", on_change=tildar_todos)
                    guardar_todos("_arriba")
                    lista_de_tarjetas(vista, "pend", con_tilde=True)
                    guardar_todos("")
                descargas(tabla, "Listado de registros sin revisar", "pend")

    with tab_revisados:  # 📦 Archivados: lo que una farmacéutica ya revisó, cada mes por separado
        aviso = st.session_state.pop("aviso_rev", None)
        if aviso:
            getattr(st, aviso[0])(aviso[1])

        meses = registro.meses_archivados()
        if not meses:
            st.info("Todavía no hay nada archivado. Cuando marques registros como revisados, aparecen acá.")
        if meses:
            ayuda_oculta("Lo que una farmacéutica ya revisó, separado por mes. Lo más nuevo arriba.")
            cerrados = [registro.nombre_del_mes(m) for m in meses if registro.mes_cerrado(m)]
            if cerrados:
                st.info(
                    f"Ya terminó: **{', '.join(cerrados)}**. Si ya bajaste el Excel, podés eliminar ese archivo: "
                    "elegí el mes acá abajo."
                )
            mes = st.selectbox("Mes", meses, format_func=lambda m: registro.nombre_del_mes(m).capitalize(), key="mes_archivo")
            del_mes = registro.leer_mes(mes)
            st.write(f"{len(del_mes)} registro(s) en {registro.nombre_del_mes(mes)}.")
            columnas = {**COLUMNAS_REGISTRO, "revisado_por": "Revisado por", "revisado_el": "Revisado el"}
            tabla_mes = del_mes.iloc[::-1][list(columnas)].rename(columns=columnas)
            if ver_como("ver_mes"):  # 📋 Vista general de Archivados (pedido de Edu, 7/12/2026)
                vista_general_registros(del_mes.iloc[::-1], f"mes_{mes}", con_atraso=False)
            else:
                lista_de_tarjetas(del_mes.iloc[::-1], f"mes_{mes}")
            descargas(tabla_mes, f"Listado de revisados de {registro.nombre_del_mes(mes)}", f"mes_{mes}")
            if not del_mes.empty:
                with st.expander("↩️ ¿Se archivó uno por error? Volverlo a A Registrar"):
                    opciones = {f"serie {r.serie} · GTIN {r.gtin} · revisado por {r.revisado_por}": (r.gtin, r.serie)
                                for r in del_mes.iloc[::-1].itertuples()}
                    elegido = st.selectbox("Registro", list(opciones), key="volver_pend")
                    if st.button("↩️ Volver a A Registrar", key="btn_volver"):
                        registro.volver_a_pendientes(mes, *opciones[elegido])
                        animacion.listo("Volvió a A Registrar")
                        st.rerun()

            # Cuando un mes ya terminó, se puede eliminar su archivo (después de bajar el Excel).
            if registro.mes_cerrado(mes):
                with st.expander(f"🗑️ Eliminar el archivo de {registro.nombre_del_mes(mes)}"):
                    st.warning(
                        f"Esto **borra para siempre** los {len(del_mes)} registro(s) de {registro.nombre_del_mes(mes)} "
                        "y **no se puede deshacer**. Antes bajá el Excel con el botón de arriba."
                    )

                    def eliminar_este_mes(mes=mes):
                        n = registro.eliminar_mes(mes)
                        animacion.listo('Mes eliminado')
                        st.session_state.pop("mes_archivo", None)
                        st.session_state["aviso_rev"] = ("info", f"🗑️ Se eliminó {registro.nombre_del_mes(mes)} ({n} registros).")

                    borrar_con_doble_confirmacion(
                        f"eliminar_mes_{mes}", f"🗑️ Eliminar {registro.nombre_del_mes(mes)}", eliminar_este_mes
                    )
            else:
                ayuda_oculta("Este mes todavía no terminó. Cuando empiece el mes siguiente, vas a poder eliminar su archivo.")

# ------------------------------------------------------------ consultas rápidas del mostrador (sin IA)
# Busca en consultas/Base_Consultas_Mostrador_Mitre.md. Solo muestra lo que está escrito ahí;
# el horario se actualiza cada viernes reemplazando ese archivo (ver README).
@cache_objetos()
def base_de_consultas(_modificado: float):
    return consultas.leer()


def mostrar_horario_de_hoy(base, hoy) -> None:
    hoy_trabajan = consultas.quien_trabaja(base, hoy)
    if hoy_trabajan is None:
        st.info(f"🕒 {consultas.SIN_HORARIO}")
        return
    columna, gente = hoy_trabajan
    st.markdown(f"**🕒 ¿Quién trabaja hoy? ({columna})**")
    usuarios = quien_sos.cargar_usuarios()  # cada uno con su dibujo (pedido de Edu, 30/11/2026)
    st.markdown("\n".join(f"- {quien_sos.dibujo_en_linea(p, usuarios)}**{p}** ({puesto}): {h}" for p, puesto, h in gente),
                unsafe_allow_html=True)


@cache_objetos()
def ofertas_otc(_modificado: float, _modificado_precios: float = 0, _modificado_mes: float = 0,
                _modificado_prov: float = 0, dia=None):
    """Ofertas OTC del Excel + ofertas del mes de sucursales + lista de precios de la quincena (Word)."""
    lista = ofertas.leer() if ofertas.ARCHIVO.exists() else []
    if ofertas.ARCHIVO_MES.exists():
        try:
            lista += ofertas.leer_mes(hoy=dia or consultas.hoy_argentina())
        except Exception:
            pass  # si el Excel del mes viene con otro formato, que no se caiga la app
    if proveedores.ARCHIVO.exists():
        try:  # acciones de proveedores (Omar, 1/12/2026): las de hoy, una por código
            d = dia or consultas.hoy_argentina()
            lista += proveedores.vigentes(proveedores.leer(hoy=d).ofertas, d)
        except Exception:
            pass
    if precios.ARCHIVO.exists():
        try:
            lista += precios.leer()
        except Exception:
            pass  # si el Word viene con otro formato, que no se caiga la app
    return lista


@cache_objetos()
def vademecum_cargado(ruta: str, _modificado: float):
    try:
        return vademecum.leer(Path(ruta))
    except Exception:
        return []


@cache_objetos()
def lista_de_medicos(_modificado: float):
    return matriculas.leer()


@cache_objetos()
def mapa_de_cajones(_modificado: float):
    return cajones.leer() if cajones.ARCHIVO.exists() else []


@cache_objetos()
def catalogo_de_productos(_modificado: float):
    return catalogo.leer() if catalogo.ARCHIVO.exists() else []


def mostrar_catalogo(encontrados, lista_ofertas, maximo: int = 10) -> None:
    con_oferta = {o.id.lstrip("0") for o in lista_ofertas if o.id}
    cats, marcas = catalogo.resumen(encontrados)
    st.markdown(f"<small>Catálogo de productos · {len(encontrados)} encontrados</small>", unsafe_allow_html=True)
    if len(encontrados) > maximo:
        st.caption("Por categoría: " + " · ".join(f"{c} ({n})" for c, n in cats.most_common(4))
                   + "  \nPor marca: " + " · ".join(f"{m} ({n})" for m, n in marcas.most_common(5)))
    ean_por_sku = {o.id.lstrip("0"): o.codigo for o in lista_ofertas if o.id}
    # Precio de mostrador: solo el de la lista de ofertas/precios cargada (si el producto está ahí).
    precio_por_sku = {o.id.lstrip("0"): o.precio for o in lista_ofertas if o.id and o.precio}
    oferta_por_sku = {o.id.lstrip("0"): o for o in lista_ofertas if o.id}
    precargar_fotos([(ean_por_sku.get(p.sku.lstrip("0"), ""), p.nombre, p.marca) for p in encontrados[:MINIATURAS_MAX]])
    for i, p in enumerate(encontrados[:maximo]):
        sku = p.sku.lstrip("0")
        precio = precio_por_sku.get(sku)
        texto = (f"**{p.nombre}**{etiqueta_id(p.sku)}  \n{p.marca} · _{p.categoria}_"
                 + (f"  \n💲 Precio de mostrador: **{pesos(precio)}**" if precio else "")
                 + (f"  \n{ETIQUETA_OFERTA}" if sku in con_oferta else ""))
        # Referencia: la página de La Esquina (a veces tiene promos y precios exclusivos de la web).
        texto += "  \n" + linea_web(ean_por_sku.get(sku, ""), p.nombre, p.marca)
        ean = ean_por_sku.get(sku, "")
        con_miniatura(miniatura(ean, p.sku, p.nombre, p.marca) if i < MINIATURAS_MAX else None, texto,
                      {**en_la_ficha(referencia(p.nombre, ean, p.sku, p.marca, categoria=p.categoria)),
                       "Código de barras": ean,
                       **datos_web(ean, p.nombre, p.marca), **lo_que_hay_cargado(p.nombre, ean, p.sku, p.marca)})
        oferta_sku = oferta_por_sku.get(sku)
        if oferta_sku:
            seccion_precios.boton_agregar(oferta_sku, "catalogo")
            seccion_precios.boton_imprimir(oferta_sku.codigo, "catalogo", oferta=oferta_sku)
    if len(encontrados) > maximo:
        st.caption(f"Y {len(encontrados) - maximo} más: escribí más palabras para achicar la búsqueda.")
    st.divider()


OFERTAS_ETIQUETA = "🏷️ Ofertas"
# "En oferta" bien visible en el catálogo (pedido de Edu, 25/11/2026).
ETIQUETA_OFERTA = ('<span style="display:inline-block; margin-top:.25rem; background:#e9473f; color:#fff; '
                   'font-weight:800; font-size:1.05rem; letter-spacing:.03em; padding:.2rem .7rem; '
                   'border-radius:999px; box-shadow:0 1px 3px rgba(0,0,0,.25);">🏷️ EN OFERTA</span>')
MINIATURAS_MAX = 10  # fotos por búsqueda (las primeras); se piden todas a la vez
# Fotos desde la tienda web: prendidas salvo que en Secrets diga  fotos_tienda = false
FOTOS_TIENDA = str(secretos().get("fotos_tienda", True)).strip().lower() not in ("false", "0", "no")


def miniatura(ean: str, sku: str, nombre: str, marca: str = ""):
    """Foto chiquita del producto: la de consultas/fotos/ o, si no hay, la de la tienda web. None si no hay.

    No espera a la tienda (27/12/2026): si todavía no llegó, devuelve None y la foto aparece en la próxima recarga. Antes
    esperaba una por una y, con la tienda lenta, la búsqueda quedaba "buscando" minutos; además se guardaba "sin foto"
    por 24 horas aunque solo hubiera sido una demora."""
    local = miniaturas.foto_local(ean, sku)
    if local:
        return str(local)
    if not FOTOS_TIENDA:
        return None
    return miniaturas.foto_sin_esperar(ean, nombre, marca)[0]


def precargar_fotos(pedidos: list) -> None:
    """Pide a la vez las fotos que no están en consultas/fotos/ (así no se esperan de a una)."""
    if FOTOS_TIENDA:
        miniaturas.precargar(pedidos)  # también con foto propia: así se trae el link y el precio web


def pesos(n: float) -> str:
    """12345.5 → "\\$ 12.346" (el \\ es para que Streamlit no lo tome como fórmula)."""
    return "\\$ " + f"{n:,.0f}".replace(",", ".")


def etiqueta_id(sku: str) -> str:
    """ID (el SKU de la página web) a la derecha del nombre, chiquito y en gris (pedido de Edu, 29/11)."""
    sku = (sku or "").strip()
    return (f' <span style="white-space:nowrap; font-size:.85em; color:#7a6a85; font-weight:600;">'
            f'· ID {sku}</span>') if sku else ""


def con_id_al_lado(ficha: str, sku: str) -> str:
    """Pone el ID al final del primer renglón (el del nombre) de una ficha ya armada."""
    primero, sep, resto = ficha.partition("  \n")
    return primero + etiqueta_id(sku) + sep + resto


def linea_web(ean: str, nombre: str, marca: str = "") -> str:
    """Renglón de la página web de La Esquina: precio web y link directo a la ficha del producto.

    Si el producto no se encontró en la página, queda la búsqueda en Google como antes.
    """
    web = miniaturas.web_de_la_esquina(ean, nombre, marca) if FOTOS_TIENDA else None
    # Precio regular de Zafiro (11/12/2026), código de barras exacto: el descuento se aplica aparte.
    zaf = zafiro.precio(ean) if ean else None
    zaf_txt = f"💲 **Precio Zafiro: {pesos(zaf)}** (regular) · " if zaf else ""
    _fl = seccion_precios.aviso_de_cambio(ean, None) if zaf else ""  # flecha de los últimos 7 días (Edu, 30/12/2026)
    if _fl:
        zaf_txt += re.sub(r"<[^>]+>", "", _fl).replace(" · Revisá el cartel", "") + " · "
    if web:
        precio = ""
        if web.get("precio"):
            precio = f"**Precio web: {pesos(web['precio'])}**"
            if web.get("antes"):
                precio += f" ~~{pesos(web['antes'])}~~"
            precio += " · "
        return f"{zaf_txt}🌐 {precio}[Ver en la página web]({web['link']})"
    return f"{zaf_txt}🌐 [Buscarlo en la página web]({miniaturas.link_de_busqueda(nombre)})"


# Cuadrito que va en lugar de la foto cuando no se encuentra ninguna (así la lista queda prolija).
SIN_FOTO = ('<div style="width:64px; height:64px; border-radius:10px; background:#f1ecf4; '
            'display:flex; align-items:center; justify-content:center; font-size:1.8rem;">💊</div>')


def detalles_tecnicos(datos: dict) -> None:
    """Desplegable "Ficha del producto" con los datos que haya (pedido de Edu, 29/11). Los vacíos no se muestran."""
    filas = [(k, str(v).strip()) for k, v in datos.items() if v and str(v).strip()]
    if not filas:
        return
    with st.expander("📋 Ficha del producto"):
        # Edu, 31/12/2026: el código de barras y los ID van en un recuadro que se copia con un toque (como el N° de serie).
        con_copiar = [(k, v) for k, v in filas if re.match(r"^(🔢 |🆔 )?(Código de barras|ID)\b", k) and re.fullmatch(r"[0-9A-Za-z-]{3,20}", v)]
        resto = [f for f in filas if f not in con_copiar]
        if resto:
            st.markdown("  \n".join(f"**{k}:** {v if chr(92) + '$' in v else v.replace('$', chr(92) + '$')}" for k, v in resto))
        for k, v in con_copiar:
            with st.container(horizontal=True, vertical_alignment="center"):
                st.markdown(f"**{k}:**")
                st.code(v, language=None, width="content")


def lo_que_hay_cargado(nombre: str, ean: str = "", sku: str = "", laboratorio: str = "",
                       con_vademecum: bool = True, con_oferta: bool = True) -> dict:
    """Para la Ficha del producto: lo demás que tiene cargado la app de ese producto (pedido de Edu, 29/11).

    Vademécum (por código de barras, exacto), oferta (por SKU o código), cajón, si es
    psicotrópico/estupefaciente y las reglas de venta. Lo que no está, no se muestra.
    """
    d: dict[str, str] = {}
    if con_vademecum and ean:
        for nom, c in todos_los_vademecum():
            if c.codigo and c.codigo.lstrip("0") == ean.lstrip("0"):
                d[f"Cobertura {nom}"] = c.porcentaje
    if con_oferta and (sku or ean):
        hoy = consultas.hoy_argentina()
        lista = [o for o in ofertas_otc(ofertas.ARCHIVO.stat().st_mtime if ofertas.ARCHIVO.exists() else 0,
                                        precios.ARCHIVO.stat().st_mtime if precios.ARCHIVO.exists() else 0,
                                        ofertas.ARCHIVO_MES.stat().st_mtime if ofertas.ARCHIVO_MES.exists() else 0,
                                        proveedores.ARCHIVO.stat().st_mtime if proveedores.ARCHIVO.exists() else 0,
                                        consultas.hoy_argentina())
                 if o.vigencia(hoy) != "vencida"]  # las vencidas no se muestran (Edu, 1/12)
        o = next((o for o in lista if (sku and o.id and o.id.lstrip("0") == sku.lstrip("0"))
                  or (ean and o.codigo and o.codigo.lstrip("0") == ean.lstrip("0"))), None)
        if o:
            d["Oferta"] = o.texto_oferta() + (f" · hasta {o.hasta.strftime('%d/%m/%Y')}" if o.hasta else "")
    items = mapa_de_cajones(cajones.ARCHIVO.stat().st_mtime if cajones.ARCHIVO.exists() else 0)
    en_cajon = cajones.buscar(items, nombre)[:1] if items else []
    if en_cajon:
        d["Cajón"] = f"{en_cajon[0].cajon} ({en_cajon[0].nombre})" + (" · nombre a confirmar" if en_cajon[0].a_confirmar else "")
    n = consultas.normalizar(nombre)
    control = next((x for x in CONTROLADOS if consultas.normalizar(x[0]) in n.split()), None)
    if control:
        d["Psicotrópico / estupefaciente (ANMAT)"] = f"Sí · {control[1]}"
    reglas = reglas_del_producto(nombre, [laboratorio] if laboratorio else [])
    if reglas:
        d["Reglas de venta"] = "  \n".join(reglas)
    return d


def datos_web(ean: str, nombre: str, marca: str = "", con_descripcion: bool = True) -> dict:
    """Lo que trae la página de La Esquina para los detalles (si el producto está ahí)."""
    web = (miniaturas.web_de_la_esquina(ean, nombre, marca) if FOTOS_TIENDA else None) or {}
    d = {"Código de barras (web)": web.get("ean") if web.get("ean") != ean else ""}
    if con_descripcion:  # en medicamentos no: la indicación la da la farmacéutica (regla de la app)
        d["Descripción (página web)"] = web.get("descripcion", "")
    return d


def con_miniatura(foto, texto: str, detalles: dict | None = None) -> None:
    """Resultado de búsqueda como tarjeta: foto chiquita a la izquierda y los datos a la derecha."""
    # El key "miniatura_..." hace que el CSS la deje en una fila también en el celular.
    with st.container(key=f"miniatura_{uuid.uuid4().hex[:10]}"):
        c_foto, c_txt = st.columns([1, 4], vertical_alignment="center")
    if foto:
        c_foto.image(foto, width=72)
    else:
        c_foto.markdown(SIN_FOTO, unsafe_allow_html=True)
    c_txt.markdown(texto, unsafe_allow_html=True)
    if detalles:
        with c_txt:
            detalles_tecnicos(detalles)


@st.cache_data(show_spinner=False)
def vocabulario_de_productos(_lista_ofertas, _items_cajones, _productos, _vademecum, clave: str) -> set:
    return foto_consulta.vocabulario(
        [o.producto for o in _lista_ofertas] + [it.nombre for it in _items_cajones]
        + [p.nombre for p in _productos] + [p.marca for p in _productos] + [c.producto for _, c in _vademecum]
    )

AYUDA_ETIQUETA = "❓ Ayuda de la app"
SECCIONES_CON_BOTON = ()  # ninguna sección del .md tiene botón (pedido de Edu); se encuentran escribiendo
ESTILO_BUSCADOR = """
<style>
/* Caja de texto y botón 🔎 en la misma línea, también en el celular; sin el cartel "Press Enter". */
.st-key-buscador [data-testid="stHorizontalBlock"] { flex-wrap: nowrap !important; gap: .3rem; align-items: center; }
.st-key-buscador [data-testid="stColumn"]:first-child { flex: 1 1 auto !important; min-width: 0 !important; width: auto !important; }
.st-key-buscador [data-testid="stColumn"]:last-child { flex: 0 0 2.2rem !important; min-width: 2.2rem !important; width: 2.2rem !important; }
.st-key-buscador [data-testid="InputInstructions"] { display: none !important; }
/* Cuadro de búsqueda más grande y los íconos 🔎 🎤 📷 más compactos (pedido de Edu). */
.st-key-buscador input { min-height: 3rem; font-size: 1.05rem !important; }
.st-key-encabezado_asistente [data-testid="stHorizontalBlock"] { flex-wrap: nowrap !important; align-items: flex-start; }
.st-key-encabezado_asistente [data-testid="stColumn"]:first-child { flex: 1 1 auto !important; min-width: 0 !important; width: auto !important; }
.st-key-encabezado_asistente [data-testid="stColumn"]:last-child { flex: 0 0 2.2rem !important; min-width: 2.2rem !important; width: 2.2rem !important; }
.st-key-encabezado_asistente [data-testid="stPopover"] button { min-height: 2rem; height: 2rem; width: 2.2rem; padding: 0; border-radius: 50%; }
.st-key-encabezado_asistente [data-testid="stPopover"] button [data-testid="stIconMaterial"] { display: none; }
.st-key-buscador [data-testid="stFormSubmitButton"] button { min-height: 3rem; padding: 0; font-size: 1.05rem; }
/* La 🔎 adentro del recuadro de búsqueda (pedido de Edu): un solo recuadro con el texto y la lupa a la derecha. */
.st-key-buscador [data-testid="stForm"] [data-testid="stHorizontalBlock"] { flex-wrap: nowrap !important; gap: 0 !important;
  align-items: center; background: #f8f8f7; border: 1px solid rgba(49,51,63,.2); border-radius: .5rem; }
.st-key-buscador [data-testid="stForm"] [data-testid="stHorizontalBlock"]:focus-within { border-color: #8B5A9E; }
.st-key-buscador [data-testid="stForm"] [data-testid="stColumn"]:first-child { flex: 1 1 auto !important; min-width: 0 !important; width: auto !important; }
.st-key-buscador [data-testid="stForm"] [data-testid="stColumn"]:last-child { flex: 0 0 2.6rem !important; min-width: 2.6rem !important; width: 2.6rem !important; }
.st-key-buscador [data-testid="stTextInputRootElement"], .st-key-buscador [data-baseweb="base-input"] { border: none !important; background: transparent !important; }
.st-key-buscador [data-testid="stFormSubmitButton"] button { border: none !important; background: transparent !important; box-shadow: none !important; }
/* Resultados con foto: miniatura a la izquierda y datos a la derecha, también en el celular. */
[class*="st-key-miniatura_"] [data-testid="stHorizontalBlock"] { flex-wrap: nowrap !important; gap: .75rem; }
[class*="st-key-miniatura_"] [data-testid="stColumn"]:first-child { flex: 0 0 72px !important; min-width: 72px !important; width: 72px !important; }
[class*="st-key-miniatura_"] [data-testid="stColumn"]:last-child { flex: 1 1 auto !important; min-width: 0 !important; width: auto !important; }
[class*="st-key-miniatura_"] img { border-radius: 10px; background: #fff; object-fit: contain; max-height: 72px; }
/* Fila del buscador: [caja + 🔎] y al lado el 📷 para consultar con foto. */
.st-key-fila_buscar [data-testid="stHorizontalBlock"]:has(.st-key-foto_consulta) { flex-wrap: nowrap !important; gap: .3rem; align-items: center; }
.st-key-fila_buscar [data-testid="stColumn"]:has(.st-key-buscador) { flex: 1 1 auto !important; min-width: 0 !important; width: auto !important; }
.st-key-fila_buscar [data-testid="stColumn"]:has(.st-key-foto_consulta) { flex: 0 0 2.2rem !important; min-width: 2.2rem !important; width: 2.2rem !important; }
.st-key-foto_consulta [data-testid="stFileUploaderDropzoneInstructions"],
.st-key-foto_consulta [data-testid="stFileChip"], .st-key-foto_consulta [data-testid="stFileUploaderFile"] { display: none !important; }
.st-key-foto_consulta section { padding: 0; background: transparent; border: none; display: block; min-height: 0; }
.st-key-foto_consulta section > span, .st-key-foto_consulta section button { display: block !important; width: 100% !important; max-width: none; }
.st-key-foto_consulta section button { min-height: 3rem; padding: 0; font-size: 0 !important; border-radius: .5rem; }
.st-key-foto_consulta section button * { display: none !important; }
.st-key-foto_consulta section button::before { content: "📷"; font-size: 1.05rem; }
/* El 📷 de la fila queda escondido: se abre con el 📷 de adentro de la caja (barra estilo Google, lector/barra.py). */
.st-key-fila_buscar [data-testid="stColumn"]:has(.st-key-foto_consulta) { position: absolute !important; width: 1px !important;
  min-width: 1px !important; height: 1px; overflow: hidden; opacity: 0; pointer-events: none; }
/* 🧹 Limpiar búsqueda: escondido, lo toca la ✕ de la caja (como en Google). */
.st-key-btn_limpiar_busqueda { display: none !important; }
/* Fila "Resultados de: …" con el botón de limpiar a la derecha, también en el celular. */
.st-key-fila_resultados [data-testid="stHorizontalBlock"] { flex-wrap: nowrap !important; align-items: center; gap: .5rem; }
.st-key-fila_resultados [data-testid="stColumn"]:first-child { flex: 1 1 auto !important; min-width: 0 !important; width: auto !important; }
.st-key-fila_resultados [data-testid="stColumn"]:last-child { flex: 0 0 auto !important; min-width: 0 !important; width: auto !important; }
.st-key-fila_resultados [data-testid="stCaptionContainer"] { margin: 0; }
.st-key-buscador input::-webkit-calendar-picker-indicator { display: none !important; }
/* En el Asistente la 🔎 va adentro de la barra (antes del 🎤, como en Google): el botón del formulario queda escondido. */
.st-key-buscador [data-testid="stForm"] [data-testid="stColumn"]:has([data-testid="stFormSubmitButton"]) { position: absolute !important;
  width: 1px !important; min-width: 1px !important; flex: 0 0 1px !important; height: 1px; overflow: hidden; opacity: 0; pointer-events: none; }
</style>
"""

# Autocompletar (lista de nombres que propone el navegador mientras se escribe). La ✕ está en lector/barra.py.
SCRIPT_CAJA = """
<script>
const doc = window.parent.document;
const win = window.parent;
const NOMBRES = __NOMBRES__;
function lista() {
  let dl = doc.getElementById('nombres-buscador');
  if (!dl) {
    dl = doc.createElement('datalist'); dl.id = 'nombres-buscador';
    const frag = doc.createDocumentFragment();
    NOMBRES.forEach(n => { const o = doc.createElement('option'); o.value = n; frag.appendChild(o); });
    dl.appendChild(frag); doc.body.appendChild(dl);
  }
}
function poner() {
  const caja = doc.querySelector('.st-key-buscador input');
  if (!caja) return;
  lista();
  if (caja.getAttribute('list') !== 'nombres-buscador') { caja.setAttribute('list', 'nombres-buscador'); caja.setAttribute('autocomplete', 'off'); }
}
poner();
new MutationObserver(poner).observe(doc.body, {childList: true, subtree: true});
</script>
"""
ETIQUETA_LIMPIAR = "🧹 Limpiar"
ESTILO_LIMPIAR = (".st-key-btn_limpiar_visible button { border-radius: 999px; border: 1px solid #8B5A9E; color: #8B5A9E; "
                  "background: #f6eefa; min-height: 2rem; padding: .1rem .8rem; font-weight: 600; }")
TITULO_AYUDANTE = "Asistente La Esquina"  # no usa IA: busca en los archivos de la carpeta consultas
CATALOGO_ETIQUETA = "🛍️ Catálogo"
CAJONES_ETIQUETA = "🗄️ Cajones"


def mostrar_cajones(encontrados) -> None:
    st.markdown("<span style='font-size:1rem'>¿En qué cajón está?</span>", unsafe_allow_html=True)
    st.markdown("  \n".join(cajones.texto(it) for it in encontrados))
    st.divider()


@cache_objetos(ttl=1800)
def _coberturas_por_codigo() -> dict:
    salida: dict[str, list] = {}
    for nombre, c in todos_los_vademecum():
        if c.codigo:
            salida.setdefault(c.codigo.lstrip("0"), []).append(f"{nombre} {c.porcentaje}")
    return salida


@cache_objetos(ttl=1800)
def _vademecum_por_clave() -> dict:
    salida: dict[tuple, list] = {}
    for nombre, c in todos_los_vademecum():
        salida.setdefault(coincidencia.clave_producto(c.producto), []).append((nombre, c))
    return salida


def _del_vademecum(o) -> tuple[str, str]:
    """(cobertura, droga) del producto de una oferta: por código de barras o, si el vademécum lo tiene con otro código,
    por nombre y presentación IGUALES (presentaciones distintas no se unen)."""
    cob = _coberturas_por_codigo().get((o.codigo or "").lstrip("0"))
    filas = _vademecum_por_clave().get(coincidencia.clave_producto(f"{o.producto} {o.presentacion}"), [])
    if not cob and filas:
        cob = [f"{n} {c.porcentaje}" for n, c in filas]
    droga = next((c.droga for _, c in filas if c.droga), "")
    return ("Cobertura: " + " · ".join(dict.fromkeys(cob)) if cob else ""), droga


def _cobertura_del_codigo(codigo: str) -> str:
    cob = _coberturas_por_codigo().get((codigo or "").lstrip("0"))
    return "Cobertura: " + " · ".join(cob) if cob else ""


def _del_catalogo(sku: str) -> dict:
    """Si el producto también está en el catálogo (mismo ID), sus datos van dentro de esta tarjeta y la del catálogo
    no se repite."""
    clave = (sku or "").lstrip("0")
    p = st.session_state.get("catalogo_por_sku", {}).get(clave)
    if not p:
        return {}
    st.session_state.setdefault("skus_mostrados", set()).add(clave)
    return {"Marca": p.marca, "Categoría (catálogo)": p.categoria}


def mostrar_ofertas(lista, hoy, extra_ficha: dict | None = None) -> None:
    precargar_fotos([(o.codigo, f"{o.producto} {o.presentacion}".strip()) for o in lista[:MINIATURAS_MAX]])
    for i, o in enumerate(lista):
        oid = seccion_precios._id_visible(o)  # nunca "borrador-xxxx"
        foto = miniatura(o.codigo, oid, f"{o.producto} {o.presentacion}".strip()) if i < MINIATURAS_MAX else None
        nombre_o = f"{o.producto} {o.presentacion}".strip()
        # La web solo se muestra si ahí está más barato (Edu, 11/12/2026); el código y la nota van en la Ficha.
        web = (miniaturas.web_de_la_esquina(o.codigo, nombre_o) if FOTOS_TIENDA and o.codigo else None) or {}
        paga = o.paga_el_cliente()
        mas_barata = (f"🌐 **Más barato en la web: {pesos(web['precio'])}** · [Ver en la página web]({web['link']})"
                      if web.get("precio") and paga and web["precio"] < paga else "")
        nota = o.nota.replace(f" · {zafiro.NOTA}", "").replace(zafiro.NOTA, "").strip(" ·")
        ficha = ofertas.ficha_destacada(o, hoy, mas_barata)  # el código del bono va abajo, con botón de copiar (Edu, 31/12)
        cobertura_o, droga_o = _del_vademecum(o)  # Vale Salud / OSDOP como dato, el precio a pagar sigue siendo la oferta
        if cobertura_o:
            ficha += f"  \n🩺 {cobertura_o}"
        cat = _del_catalogo(oid) or _del_catalogo(zafiro.id_interno(o.codigo) if o.codigo else "")
        if droga_o:
            cat = {**cat, "🧪 Droga": droga_o}
        con_miniatura(foto, con_id_al_lado(ficha, oid),
                      {"🔢 Código de barras": o.codigo, **(extra_ficha or {}), **cat,
                       **en_la_ficha(referencia(nombre_o, o.codigo, oid)),
                       "Laboratorio": o.laboratorio, "Nota": nota,
                       **datos_web(o.codigo, nombre_o), **lo_que_hay_cargado(nombre_o, o.codigo, laboratorio=o.laboratorio,
                                                                              con_oferta=False)})
        seccion_precios.mostrar_codigo_zafiro(o.laboratorio, o.producto, f"asist_{i}_{o.codigo}")
        seccion_precios.boton_agregar(o, "ofertas")
        # 🖨️ Imprimir el cartel de precio ahí mismo (pedido de Omar, 7/12/2026).
        seccion_precios.boton_imprimir(o.codigo, "ofertas", oferta=o)
        st.divider()


def responder_codigo(codigo: str, base, lista, hoy) -> None:
    """Qué hay cargado para un código de barras: oferta OTC o dato de la base (ej. PICC)."""
    encontradas = ofertas.por_codigo(lista, codigo)
    if not encontradas and (o := seccion_precios.oferta_del_codigo(codigo)) and o.vigencia(hoy) == "vigente":
        encontradas = [o]  # precio aprobado o temporal de Gestión de Precios (mismo código exacto)
    if encontradas:
        encontradas = [seccion_precios.con_vale_salud(o) for o in encontradas]  # un solo descuento, el mayor
        mostrar_ofertas(encontradas, hoy)
        primera = encontradas[0].producto.split()[0]
        en_cajon = cajones.buscar(items_cajones, primera)
        if en_cajon:
            st.caption(f"Puede estar en estos cajones ({cajones.VERIFICAR}):")
            mostrar_cajones(en_cajon)
        return
    datos = consultas.buscar(base, codigo, hoy)["datos"]
    if datos:
        for titulo, texto in datos:
            st.markdown(f"<small>{titulo}</small>", unsafe_allow_html=True)
            st.markdown(texto)
        return
    st.info(f"🔎 Código {codigo}: {ofertas.NO_CARGADO}")


PALABRAS_ALFABETA = ("precio", "precios", "alfabeta")


@cache_objetos(ttl=24 * 3600)
def alfabeta_de(marca: str):
    """Página de AlfaBeta de la marca (se pide una vez por día). None si no hay."""
    return alfabeta.pedir(marca)


def mostrar_alfabeta(medicamento: str, con_cartel: bool = False) -> bool:
    """Precios de AlfaBeta y PAMI AF (lo que paga el afiliado), como en el ejemplo de Edu. True si mostró algo.

    con_cartel: "sertal pami" -> arriba, grande, ✅ SÍ / ❌ NO cubre PAMI (pedido de Edu, 2/12/2026).
    """
    # AlfaBeta tiene una página por marca, sin la dosis: "singulair 10" se pide como "singulair"
    # y después se elige la presentación con el 10.
    sin_dosis = " ".join(w for w in medicamento.split() if not re.search(r"\d", w)
                         and consultas.normalizar(w) not in respuesta.FORMAS_Y_UNIDADES) or medicamento
    marcas = alfabeta.marcas_para(sin_dosis, [c for _, c in todos_los_vademecum()])
    es_droga = [consultas.normalizar(m) for m in marcas] != [consultas.normalizar(sin_dosis)]
    mostro = False
    with st.spinner("Buscando en AlfaBeta..."):
        paginas = [(m, alfabeta_de(m)) for m in marcas]
    if con_cartel:
        cartel_de_pami(medicamento, [p for _, p in paginas if p])
    for marca, pagina in paginas:
        if not pagina:
            continue
        mostro = True
        with st.container(border=True):
            st.markdown("💊 " + alfabeta.resumen(pagina, medicamento if es_droga else ""))
            st.link_button(f"Ver {pagina.marca.title()} en AlfaBeta", pagina.url, use_container_width=True)
    if mostro:
        ayuda_oculta("PAMI AF = lo que paga el afiliado de PAMI con el descuento. Precios de alfabeta.net, "
              "confirmá en el sistema antes de cobrar.")
    elif es_droga or marcas:
        st.caption(f"AlfaBeta no tiene una página para **{medicamento}**"
                   + (f" (probé: {', '.join(marcas)})" if es_droga else "")
                   + ". AlfaBeta busca por marca: probá con el nombre comercial (ej.: Singulair).")
    return mostro


def cartel_de_pami(medicamento: str, paginas: list) -> None:
    estado, filas = respuesta.pami(paginas, medicamento)
    m = respuesta.esc(medicamento.upper())
    fuente = "Según AlfaBeta (alfabeta.net). Confirmá en Zafiro al validar."
    if estado == "si":
        if len(filas) == 1:
            marca, p = filas[0]
            st.markdown(respuesta.cartel(
                "si", f"✅ SÍ · PAMI cubre {respuesta.esc(marca.marca.upper())} {respuesta.esc(p.nombre)}: "
                      f"el afiliado paga {respuesta.esc(p.pami_af)}",
                f"Precio de AlfaBeta {respuesta.esc(p.precio)} ({respuesta.esc(p.fecha)}). {fuente}"), unsafe_allow_html=True)
        else:
            st.markdown(respuesta.cartel(
                "si", f"✅ SÍ · PAMI cubre {m}",
                f"{len(filas)} presentaciones con PAMI: abajo está lo que paga el afiliado en cada una. {fuente}"),
                unsafe_allow_html=True)
    elif estado == "otra":
        st.markdown(respuesta.cartel(
            "otra", f"⚠️ PAMI: esa presentación de {m} no figura",
            "PAMI cubre otras presentaciones (abajo). El dato vale solo para la misma presentación. " + fuente),
            unsafe_allow_html=True)
    elif estado == "no":
        st.markdown(respuesta.cartel("no", f"❌ PAMI NO cubre {m}",
                                     "En AlfaBeta figura sin descuento PAMI. " + fuente), unsafe_allow_html=True)
    else:
        st.markdown(respuesta.cartel(
            "info", f"🟡 No pude consultar PAMI para {m}",
            "AlfaBeta no contestó o no tiene una página con ese nombre. Probá con el nombre comercial "
            "o abrí AlfaBeta con el botón de abajo."), unsafe_allow_html=True)


@cache_objetos()
def bonos_cargados(_mtime: float) -> list:
    return bonos.leer()


@cache_objetos()
def _acciones_de_proveedores(mtime: float, dia) -> list:
    """Acciones de proveedores vigentes hoy: se leen una vez, no en cada tarjeta de resultados (15/12/2026)."""
    return proveedores.vigentes(proveedores.leer(hoy=dia).ofertas, dia)


def mostrar_beneficios(producto: str, laboratorio: str) -> None:
    """Debajo de la ficha del producto, solo si existe y en pocas líneas (Edu, 11/12/2026): descuento del
    laboratorio (código para escanear) y % de las acciones de proveedores. Si no hay nada, no muestra nada.
    La cobertura de obras sociales ya va en la ficha y la oferta del producto en "Ofertas"."""
    if not laboratorio:
        return
    hoy = consultas.hoy_argentina()
    de_bonos = bonos.buscar(bonos_cargados(consultas.ARCHIVO.stat().st_mtime if consultas.ARCHIVO.exists() else 0),
                            f"{laboratorio} {producto}")
    ya = st.session_state.get("labs_con_bono", set())
    lineas = []
    for b in de_bonos:
        if b.laboratorio in ya:
            continue
        if b.tiene_codigo:
            lineas.append(f"🎟️ **Descuento {b.laboratorio}:** escaneá este código en Zafiro: `{b.codigo}`")
        elif b.sin_porcentaje_cargado:
            fijo = bonos.DESCUENTO_LABORATORIO.get(bonos._plano(b.laboratorio))
            lineas.append(f"🎟️ **Descuento {b.laboratorio}:** " + (f"{round(fijo * 100)}% en todos sus productos, se valida en Zafiro."
                                                                  if fijo else "aplica, el % se ve en Zafiro."))
        else:
            lineas.append(f"🎟️ **Descuento {b.laboratorio}:** {b.codigo}")
        for pr in bonos.promos_vigentes(b, hoy):
            lineas.append(f"➕ **Promo {pr.nombre}** ({pr.descuento}) · código `{pr.codigo}`")
    try:
        lab = consultas.normalizar(laboratorio)
        pcts = sorted({round((o.descuento or 0) * 100) for o in _acciones_de_proveedores(
                           proveedores.ARCHIVO.stat().st_mtime if proveedores.ARCHIVO.exists() else 0, hoy)
                       if o.laboratorio and o.descuento and lab[:5] in consultas.normalizar(o.laboratorio)})
    except Exception:
        pcts = []
    if pcts:
        rango = f"{pcts[0]}%" if pcts[0] == pcts[-1] else f"de {pcts[0]}% a {pcts[-1]}%"
        lineas.append(f"🏷️ **Acción de {laboratorio.title()} este mes:** {rango} según el artículo.")
    if lineas:
        st.success("  \n".join(lineas))


def mostrar_sintoma(f) -> None:
    """Frase de síntoma revisada por una farmacéutica: SOLO venta libre ya confirmada en la app, sin dosis ni elegir
    por la persona (Edu, 29/12/2026)."""
    hallados = []
    for termino in f.busca.split("|"):
        hallados += [h for h in venta_libre.agrupar(venta_libre.buscar(termino.strip())) if h not in hallados]
    nombres = sorted({h.producto for h in hallados})
    cuerpo = (", ".join(respuesta.esc(n) for n in nombres) + ". " if nombres else "") + frases.AVISO_SINTOMA
    st.markdown(respuesta.cartel("info", f"🟡 {respuesta.esc(f.frase.capitalize())}: venta libre confirmada en la app", cuerpo),
                unsafe_allow_html=True)


def mostrar_venta_libre(pregunta: str) -> list:
    """Primero de todo: el producto pasó a VENTA LIBRE y no se vende con descuento de obra social, aunque venga en la
    receta (pedido de Edu, 26/12/2026; lista de la farmacia, Resol. ANMAT 4714/2026). Manda sobre el cartel "SÍ cubre"."""
    hallados = venta_libre.agrupar(venta_libre.buscar(pregunta))
    if not hallados:
        return []
    nombres = sorted({h.producto for h in hallados})
    lineas = "".join(f"<li><b>{respuesta.esc(h.producto)}</b> {respuesta.esc(h.presentacion)} · ID {h.id}</li>"
                     for h in hallados[:12])
    mas = f"<div>…y {len(hallados) - 12} presentaciones más de la lista.</div>" if len(hallados) > 12 else ""
    st.markdown(respuesta.cartel(
        "no", f"🚫 VENTA LIBRE: {respuesta.esc(', '.join(nombres))} NO se vende con descuento de obra social",
        "Aunque esté en la receta de una obra social, <b>no se carga el descuento de la obra social</b>: se vende como "
        "venta libre. Esto manda sobre cualquier cartel de cobertura.<ul style='margin:.3rem 0 .3rem 1rem'>"
        f"{lineas}</ul>{mas}<small>Vale solo para estas presentaciones de la lista de la farmacia "
        "(Resol. ANMAT 4714/2026); otras presentaciones de la misma marca, confirmalas en Zafiro.</small>"),
        unsafe_allow_html=True)
    return hallados


def mostrar_bonos(pregunta: str, hoy) -> list:
    """Primero de todo, el código de descuento del laboratorio buscado ("andromaco", "hipoglos")."""
    de_bonos = bonos.buscar(bonos_cargados(consultas.ARCHIVO.stat().st_mtime if consultas.ARCHIVO.exists() else 0),
                            pregunta)
    st.session_state["labs_con_bono"] = {b.laboratorio for b in de_bonos}
    for b in de_bonos:
        with st.container(border=True):
            marcas = f"  \n<small>{b.marcas}</small>" if b.marcas else ""
            if b.tiene_codigo:
                st.markdown(f"**🎟️ Código de descuento {b.laboratorio}**{marcas}", unsafe_allow_html=True)
                st.code(b.codigo, language=None)
            else:
                st.markdown(f"**🎟️ Descuento {b.laboratorio}:** {b.codigo}{marcas}", unsafe_allow_html=True)
            if b.sin_porcentaje_cargado:
                st.markdown("✅ **Aplica descuento.** El % se ve en Zafiro al escanear el código (no está cargado en la app).")
            for pr in bonos.promos_vigentes(b, hoy):
                vence = ("vence **hoy**" if pr.hasta == hoy else f"hasta el {pr.hasta:%d/%m/%Y}") if pr.hasta else "sin fecha de fin"
                st.markdown(f"➕ Además, promo vigente **{pr.nombre}** ({pr.descuento}), {vence}. Código:")
                st.code(pr.codigo, language=None)
    if not de_bonos and re.search(r"\b(bono|bonos|cupon)\b", consultas.normalizar(pregunta)):
        st.info("🎟️ No tengo cargado el código de descuento de ese laboratorio. Avisale a Edu para que lo cargue.")
    return de_bonos


@cache_objetos()
def instructivos_cargados(_mtime: float) -> list:
    return instructivos.leer()


def todos_los_vademecum() -> list:
    lista = []
    for nombre, ruta in vademecum.fuentes().values():
        # sin_copia: solo se lee (son 22.000 renglones; copiarlos en cada llamada gastaba ~40 ms, 27/12/2026)
        lista += [(nombre, c) for c in vademecum_cargado.sin_copia(str(ruta), ruta.stat().st_mtime)]
    return lista


@st.cache_data(show_spinner=False)
def nombres_para_autocompletar(_lista_ofertas, _items_cajones, _productos, _vademecum, clave: str) -> list[str]:
    """Nombres que propone el buscador mientras se escribe: marcas y drogas del vademécum, ofertas, catálogo y cajones."""
    nombres = set(vademecum.vocabulario([c for _, c in _vademecum]))
    nombres.update(o.producto.split()[0] for o in _lista_ofertas if o.producto)
    nombres.update(p.marca for p in _productos if p.marca)
    nombres.update(it.nombre for it in _items_cajones if it.nombre)
    vistos, salida = set(), []
    for n in sorted(nombres, key=str.lower):
        n = " ".join(str(n).split())
        if len(n) >= 3 and n.lower() not in vistos:
            vistos.add(n.lower())
            salida.append(n)
    return salida


# Pedidos de informes con frases (pedido de Edu, 7/12/2026): "A Registrar de ayer", "faltantes de hoy", "novedades".
# Sin IA: el Asistente entiende los títulos de las opciones que ve el perfil (lector/pedidos_asistente.py).
def _tablas_del_pedido(p, ve_fn) -> dict:
    import datetime as dt

    import pandas as pd

    datos = {}
    necesita = pedidos_asistente.tablas_para(p, ve_fn)
    if "registros" in necesita:
        datos["registros"] = registro.leer()
    if "archivados" in necesita:
        meses, d = set(), p.desde.replace(day=1)
        while d <= p.hasta:
            meses.add(d.strftime("%Y-%m"))
            d = (d.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
        partes = [registro.leer_mes(m) for m in sorted(meses) if m in set(registro.meses_archivados())]
        datos["archivados"] = pd.concat(partes, ignore_index=True) if partes else None
    for tabla, leer in (("pedidos", registro.leer_pedidos), ("impresos", registro.leer_impresos),
                        ("borradores", registro.leer_borradores), ("notas", registro.leer_notas)):
        if tabla in necesita:
            datos[tabla] = leer()
    return datos


def abrir_atajo(a) -> bool:
    """Abre la opción que nombró la frase ("mandar faltante", "2x1"), ya elegida. Lo demás lo toca la persona."""
    if not pedidos_asistente.puede(a, ve):
        st.markdown(respuesta.cartel("no", f"🔒 {respuesta.esc(a.titulo)} no está en tu perfil"),
                    unsafe_allow_html=True)
        return True
    if a.link:
        st.markdown(respuesta.cartel("si", respuesta.esc(a.titulo)), unsafe_allow_html=True)
        st.link_button("Abrir ↗", a.link, use_container_width=True, type="primary")
        return True
    for otro in DESPLEGABLES:
        st.session_state[otro] = otro == a.seccion
    for clave, valor in a.estado:
        st.session_state[clave] = valor
    st.session_state["atajo_abierto"] = a.titulo
    st.session_state.pop("consulta_activa", None)
    st.session_state["consulta_txt"] = ""
    animacion.ir_a(f"desplegable_{a.seccion}")
    st.rerun()
    return True


def aviso_de_atajo() -> None:
    """Después de abrir un atajo: un cartel que dice qué se abrió (y que falta tocar su nombre si hace falta)."""
    titulo = st.session_state.pop("atajo_abierto", None)
    if titulo:
        st.markdown(respuesta.cartel("si", f"👇 Te abrí {respuesta.esc(titulo)}",
                                     "Está más abajo. Si te pide tu nombre, tocalo y seguís desde ahí."),
                    unsafe_allow_html=True)


def responder_pedido(texto: str) -> bool:
    """Si la frase pide un informe ("faltantes de ayer"), lo muestra y devuelve True. Si no, sigue la búsqueda."""
    a = pedidos_asistente.atajo(texto)
    if a is not None:
        return abrir_atajo(a)
    p = pedidos_asistente.entender(texto, pedidos_asistente.hoy_argentina())
    if p is None:
        return False
    if not pedidos_asistente.puede(p.opcion, ve):
        st.markdown(respuesta.cartel("no", f"🔒 {respuesta.esc(p.opcion.titulo)} no está en tu perfil",
                                     "Probá con: " + ", ".join(o.titulo for o in pedidos_asistente.opciones_del_perfil(ve)
                                                               if o.clave != "novedades")), unsafe_allow_html=True)
        return True
    if p.opcion.clave == "precios_faltan":
        st.markdown(respuesta.cartel("si", "📋 Precios que faltan"), unsafe_allow_html=True)
        informe_precios.cuerpo("asistente")
        return True
    seccion = "trazabilidad" if p.opcion.clave == "lo_grabado" else "reportes"
    try:
        with st.spinner("Buscando en la planilla…"):
            inf = pedidos_asistente.informe(p, _tablas_del_pedido(p, ve), perfiles.personas(PERFIL, seccion), ve)
    except Exception:  # noqa: BLE001 - Google ocupado o sin planilla: que no se caiga el Asistente
        st.markdown(respuesta.cartel("no", "⏳ La planilla no respondió", "Probá de nuevo en un ratito."),
                    unsafe_allow_html=True)
        return True
    st.markdown(respuesta.cartel("si" if inf.hay else "info", respuesta.esc(inf.titulo),
                                 respuesta.esc(inf.detalle)), unsafe_allow_html=True)
    if inf.lineas:
        st.markdown("\n".join(f"- {l.replace('$', chr(92) + '$')}" for l in inf.lineas))
        if inf.tabla is not None and len(inf.tabla) > pedidos_asistente.TOPE_LINEAS:
            st.caption(f"Se ven los últimos {pedidos_asistente.TOPE_LINEAS}. Todos están en el Excel.")
    if inf.tabla is not None and not inf.tabla.empty:
        st.download_button("📥 Bajar en Excel", registro.a_excel(inf.tabla.drop(columns=["foto"], errors="ignore"),
                                                                 inf.titulo),
                           file_name=f"{p.opcion.clave}_{p.desde:%Y-%m-%d}.xlsx", key="bajar_pedido_asistente")
    return True


def anotar_busqueda(texto: str, quien: str, encontro: bool) -> None:
    """Anota la búsqueda para "Más buscados". En la nube va aparte (en segundo plano) para no demorar la respuesta."""
    def anotar():
        try:
            registro.anotar_busqueda(texto, quien, encontro)
        except Exception:
            pass  # si falla, la búsqueda igual funciona
    if registro.en_la_nube():  # la lista se actualiza sola cada 5 minutos
        import threading
        threading.Thread(target=anotar, daemon=True).start()
    else:
        anotar()
        busquedas_guardadas.clear()


@st.cache_data(ttl=300, show_spinner=False)
def busquedas_guardadas():
    return registro.leer_busquedas()


# 📋 Vista general de lo que tarda en cargar en Accesos rápidos (pedido de Edu, 7/12/2026): cada listado completo,
# en una tabla compacta con el buscador común (vista_general.buscador). Se arma solo al abrirlo y al elegir uno.
# Padrones (OSDOP, ISSPSE): solo el mes y cuántos hay. Son códigos de DNI, no se listan (datos sensibles).
# 7/12/2026 (Edu eligió "todas"): también instructivos, más buscados, horarios y el tablero de novedades.
# 7/12/2026 (más tarde): quién entró hoy, Psicotrópicos y Mi semana.
# 7/12/2026 (Edu, con captura): salen Novedades, Mi semana, Quién entró hoy, Más buscados y Padrones, para todos.
# Lo mismo para Germán y las farmacéuticas (eligió "Sacarlos para todos"). tabla_de_vista los sigue sabiendo armar.
VISTAS_ASISTENTE = ["🕒 Horarios de la semana", "👨‍⚕️ Médicos e ISSPSE", "💊 Vademécums",
                    "🏥 Obras sociales en la Mitre", "🗺️ Obras sociales por sucursal", "📘 Instructivos"]
# Edu (7/12/2026): a Germán, solo lo que le sirve.
VISTAS_POR_PERFIL = {
    "Germán": ["🕒 Horarios de la semana", "🗺️ Obras sociales por sucursal", "🏥 Obras sociales en la Mitre",
               "📘 Instructivos"],
}
DESCUENTOS_ETIQUETA = "🎟️ Códigos de descuentos por laboratorio/proveedores"


def vistas_del_perfil() -> list[str]:
    return VISTAS_POR_PERFIL.get(PERFIL or "", VISTAS_ASISTENTE)


def herramientas_de_accesos(hay_ofertas: bool, hay_cajones: bool) -> list[str]:
    """Todas las herramientas de Accesos rápidos en una sola grilla (Edu, 7/12/2026), en su orden: Descuentos,
    Cajones, Psicotrópicos, Ofertas y después los listados."""
    lista = [DESCUENTOS_ETIQUETA] + ([CAJONES_ETIQUETA] if hay_cajones else []) + [CONTROLADOS_ETIQUETA]
    return lista + ([OFERTAS_ETIQUETA] if hay_ofertas else []) + vistas_del_perfil()


def _texto_sucursales(o) -> str:
    lista = ", ".join(o.sucursales)
    return {"todas": "Todas", "todas_cartel": "Todas", "todas_menos": f"Todas menos {lista}"}.get(o.regla, lista)


def tabla_de_vista(cual: str):
    """La tabla de la vista general elegida (o None si no hay nada cargado)."""
    import pandas as pd

    if cual.startswith("👨‍⚕️"):
        if not matriculas.ARCHIVO.exists():
            return None
        medicos = lista_de_medicos(matriculas.ARCHIVO.stat().st_mtime)
        return pd.DataFrame([{"Médico": m.nombre, "Matrícula": str(m.matricula),
                              "Convenio ISSPSE": {"Sí": "✅ Sí", "Probable": "🟡 Probable"}.get(m.isspse, "")}
                             for m in medicos])
    if cual == "💊 Vademécums":
        filas = [{"Obra social": obra, "Producto": c.producto, "Laboratorio": c.laboratorio, "Droga": c.droga,
                  "Cobertura": c.porcentaje, "Código": c.codigo}
                 for obra, c in todos_los_vademecum()]
        return pd.DataFrame(filas) if filas else None
    if cual.startswith("🏥"):
        obras = obras_de_la_mitre(respuesta.BASE.stat().st_mtime if respuesta.BASE.exists() else 0)
        return pd.DataFrame([{"Obra social": o.nombre, "¿Mitre?": o.mitre, "Convenio": o.convenio, "Forma": o.forma,
                              "Dónde se carga": o.pagina, "Nota": o.nota}
                             for o in obras]) if obras else None
    if cual.startswith("🗺️"):
        obras = obras_por_sucursal(respuesta.SUCURSALES_CSV.stat().st_mtime if respuesta.SUCURSALES_CSV.exists() else 0)
        return pd.DataFrame([{"Obra social": o.obra, "Sucursales": _texto_sucursales(o), "Nota": o.nota,
                              "Fuente": o.fuente} for o in obras]) if obras else None
    if cual == "💊 Psicotrópicos":
        return pd.DataFrame([{"Medicamento": m, "Droga": d, "Laboratorio": lab} for m, d, lab in CONTROLADOS])
    if cual.startswith("👥"):
        hoy_entraron = en_linea.entradas_de_hoy()
        return pd.DataFrame([{"Quién": e["persona"] or f"(perfil {e['perfil']})", "Perfil": e["perfil"],
                              "Entró": en_linea.hora(e["primera"]), "Última vez": en_linea.hora(e["ultima"])}
                             for e in hoy_entraron]) if hoy_entraron else None
    if cual.startswith("🗓️"):
        return mi_semana()
    if cual.startswith("🕒"):
        base = base_de_consultas(consultas.ARCHIVO.stat().st_mtime) if consultas.ARCHIVO.exists() else None
        if not base or not base.tabla_horario:
            return None
        encabezado, filas = base.tabla_horario
        filas = [list(f) + [""] * (len(encabezado) - len(f)) for f in filas]
        return pd.DataFrame([f[:len(encabezado)] for f in filas], columns=encabezado)
    if cual.startswith("📘"):
        lista = instructivos_cargados(instructivos.ARCHIVO.stat().st_mtime) if instructivos.ARCHIVO.exists() else []
        return pd.DataFrame([{"Instructivo": i.titulo, "Estado": i.estado, "Se busca con": ", ".join(i.claves[:6])}
                             for i in lista]) if lista else None
    if cual.startswith("🔎"):
        df = busquedas_guardadas()
        if df is None or df.empty:
            return None
        fechas = pd.to_datetime(df["fecha"], format=registro.FORMATO_FECHA, errors="coerce")
        df = df[fechas >= registro.ahora() - pd.Timedelta(days=7)]
        if df.empty:
            return None
        cuenta = df.groupby("busqueda").agg(Veces=("busqueda", "size"),
                                             Sin_resultado=("encontro", lambda e: int((e == "No").sum())))
        cuenta = cuenta.sort_values("Veces", ascending=False).reset_index()
        return cuenta.rename(columns={"busqueda": "Búsqueda", "Sin_resultado": "Sin resultado"})
    if cual.startswith("🪪"):
        filas = []
        for archivo in sorted(padron.ARCHIVO.parent.glob("padron_*.json")):
            try:
                datos = json.loads(archivo.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            for lista, codigos in (datos.get("listas") or {}).items():
                filas.append({"Padrón": lista, "Mes cargado": datos.get("mes") or "fijo hasta nuevo aviso",
                              "Cantidad": len(codigos)})
        return pd.DataFrame(filas) if filas else None
    return None


def mi_semana():
    """🗓️ Lo que hizo cada persona del perfil en la app en los últimos 7 días (Edu, 7/12/2026). Las fotos de
    trazabilidad solo las ve la sesión de las farmacéuticas."""
    import pandas as pd

    desde = registro.ahora() - pd.Timedelta(days=7)

    def recientes(df, columna="fecha"):
        if df is None or df.empty or columna not in df.columns:
            return pd.DataFrame(columns=["usuario"])
        f = pd.to_datetime(df[columna].astype(str), format=registro.FORMATO_FECHA, errors="coerce")
        return df[f >= desde]

    def por_persona(df, columna="usuario", suma=None):
        if df.empty or columna not in df.columns:
            return {}
        nombres = df[columna].astype(str).str.split(" (", regex=False).str[0].str.strip()
        if suma:
            return pd.to_numeric(df[suma], errors="coerce").fillna(1).groupby(nombres).sum().astype(int).to_dict()
        return nombres.value_counts().to_dict()

    columnas = {"📢 Reportes a Germán": por_persona(recientes(registro.leer_pedidos())),
                "🖨️ Carteles impresos": por_persona(recientes(registro.leer_impresos()), suma="cantidad"),
                "🔎 Búsquedas en el Asistente": por_persona(recientes(busquedas_guardadas()))}
    uso = recientes(registro.leer_uso())
    if not uso.empty:
        columnas["📟 Códigos escaneados (Precios)"] = por_persona(uso[uso["accion"].astype(str) == registro.ESCANEO])
    if ve("farmaceuticas"):
        columnas["📷 Fotos de trazabilidad grabadas"] = por_persona(recientes(registro.leer(), "fecha_registro"))
    gente = perfiles.personas(PERFIL, "reportes") or perfiles.personas(PERFIL, "precios")
    if gente is None:
        gente = sorted({n for c in columnas.values() for n in c if n})
    if PERFIL in ("Germán", "Omar"):  # ellos ven a todo el equipo (Edu, 7/12/2026)
        gente = sorted({n for c in columnas.values() for n in c if n})
    filas = [{"Quién": n, **{t: int(c.get(n, 0)) for t, c in columnas.items()}} for n in gente]
    return pd.DataFrame(filas) if filas else None


def tabla_con_buscador(tabla, titulo: str, ejemplo: str = "") -> None:
    """Una tabla con el buscador común de las vistas generales y su Excel."""
    clave = re.sub(r"[^a-z]+", "_", consultas.normalizar(titulo)).strip("_")[:20]
    vista = vista_general.buscador(tabla, list(tabla.columns), clave, ejemplo=ejemplo)
    st.caption(f"{len(vista)} renglones")
    st.dataframe(vista, hide_index=True, width="stretch", height=min(420, 38 + 35 * max(len(vista), 1)))
    st.download_button("📥 Bajar en Excel", registro.a_excel(vista, titulo), file_name=f"{clave}.xlsx",
                       key=f"bajar_vista_{clave}")


# Grupos de Accesos rápidos (Edu, 7/12/2026: "agrupalos y tené coherencia"), en este orden.
GRUPOS_ACCESOS = [
    ("🏷️ Precios y ofertas", [OFERTAS_ETIQUETA, DESCUENTOS_ETIQUETA]),
    ("💊 Medicamentos", [CAJONES_ETIQUETA, CONTROLADOS_ETIQUETA, "💊 Vademécums"]),
    ("🏥 Obras sociales y médicos", ["🏥 Obras sociales en la Mitre", "🗺️ Obras sociales por sucursal",
                                    "👨‍⚕️ Médicos e ISSPSE"]),
    ("📘 Personal e instructivos", ["📘 Instructivos", "🕒 Horarios de la semana"]),
]


def _al_tocar_grupo(k: str) -> None:
    """Se tocó un botón de un grupo: queda elegido ese (y se suelta el de los otros grupos)."""
    st.session_state["consulta_cat"] = st.session_state.get(k)
    # Edu (18/12/2026): al elegir uno, el resto se repliega. La llave del desplegable cambia en cada elección,
    # así vuelve a nacer cerrado (el título queda fijo).
    st.session_state["accesos_vez"] = st.session_state.get("accesos_vez", 0) + 1
    for i in range(len(GRUPOS_ACCESOS)):
        if f"acc_grupo_{i}" != k:
            st.session_state[f"acc_grupo_{i}"] = None
    olvidar_busqueda()


def _botones_por_grupo(opciones: list[str], en_desplegables: bool = False) -> None:
    for i, (grupo, items) in enumerate(GRUPOS_ACCESOS):
        visibles = [o for o in items if o in opciones]
        if not visibles:
            continue
        k = f"acc_grupo_{i}"
        if st.session_state.get(k) != st.session_state.get("consulta_cat"):
            st.session_state[k] = st.session_state.get("consulta_cat") if st.session_state.get("consulta_cat") in visibles else None
        if en_desplegables:  # Edu, 19/12/2026: cada grupo plegado; se abre al tocarlo (título fijo)
            with st.expander(grupo, key=f"acc_desplegable_{i}"):
                st.pills(grupo, visibles, key=k, label_visibility="collapsed", on_change=_al_tocar_grupo, args=(k,))
            continue
        st.markdown(f"<div class='grupo-accesos'>{grupo}</div>", unsafe_allow_html=True)
        st.pills(grupo, visibles, key=k, label_visibility="collapsed", on_change=_al_tocar_grupo, args=(k,))


def grilla_de_accesos(opciones: list[str]) -> None:
    """Los botones de Accesos rápidos, por grupo. Al elegir uno, se pliegan en "🔄 Ver otro" y se ve solo el elegido."""
    st.markdown("<style>.grupo-accesos { font-weight: 700; color: #5b3fa8; margin: .5rem 0 .1rem; }</style>",
                unsafe_allow_html=True)
    if st.session_state.get("consulta_cat") not in opciones:
        st.session_state["consulta_cat"] = None
    elegida = st.session_state.get("consulta_cat")
    if elegida:
        st.markdown(f"#### {elegida}")
        with st.expander("🔄 Ver otro", key=f"accesos_ver_otro_{st.session_state.get('accesos_vez', 0)}"):  # título fijo: si cambia, en el celular se traba
            _botones_por_grupo(opciones)
    else:
        with st.container(key="categorias"):
            _botones_por_grupo(opciones, en_desplegables=True)


def ayuda_de_medicos() -> str:
    try:
        meses = padron.leer().get("meses", {})
    except Exception:
        meses = {}
    lineas = ["- **Matrícula o nombre del médico**: escribí *matricula 2911* o *dr abalos* en el Asistente."]
    if meses.get("ISSPSE"):  # ISSPSE es fijo hasta nuevo aviso (Edu, 4/12/2026); OSDOP cambia mes a mes.
        lineas.append("- **Convenio ISSPSE** (médicos, descuento extra), vigente hasta nuevo aviso: escribí el "
                      "**DNI del médico** solo o con *issp* delante.")
    if meses.get("OSDOP"):
        lineas.append(f"- **Padrón OSDOP**, {meses['OSDOP']} (se actualiza mes a mes): escribí el **DNI del afiliado**.")
    return "\n".join(lineas)


def mostrar_vista(cual: str) -> None:
    """Un listado de Accesos rápidos, completo y con buscador."""
    with st.spinner("Cargando el listado…"):
        tabla = tabla_de_vista(cual)
    if cual.startswith("👨‍⚕️"):
        ayuda_oculta(ayuda_de_medicos())  # cómo buscar médicos, ISSPSE y OSDOP, detrás del ❓
    if tabla is None or tabla.empty:
        st.info("Este listado todavía no está cargado.")
        return
    tabla_con_buscador(tabla, cual)


def nueva_busqueda() -> None:
    """Al tocar 🔎 o Enter: guarda lo escrito como la búsqueda a mostrar (aunque después se vacíe la caja)."""
    st.session_state["consulta_activa"] = st.session_state.get("consulta_txt", "")
    st.session_state["anotar_busqueda"] = True  # para "Más buscados de la semana"


def limpiar_busqueda() -> None:
    """🧹 Limpiar búsqueda (pedido de Edu, 30/11/2026): borra de una el texto, los resultados, la categoría y las fotos."""
    st.session_state["consulta_activa"] = st.session_state["consulta_txt"] = ""
    st.session_state["consulta_cat"] = None
    st.session_state.pop("consulta_sugerida", None)
    for ronda in ("ronda_foto_consulta", "ronda_codigo"):
        st.session_state[ronda] = st.session_state.get(ronda, 0) + 1


def olvidar_busqueda() -> None:
    """Al tocar una categoría (Ofertas, Cajones...): se deja de mostrar la búsqueda anterior."""
    st.session_state["consulta_activa"] = ""


AVISO_POR_DROGA = ("No hay producto con ese nombre: estos son por droga. Para buscar directo por droga, poné * adelante "
                   "(ej.: *ibuprofeno).")  # Edu, 31/12/2026 (como en Zafiro). Para sacarlo: decidir_busqueda_por_droga devuelve False


def decidir_busqueda_por_droga(pregunta: str, lista_ofertas, productos) -> bool:
    """Sin asterisco se busca por NOMBRE (ofertas, vademécum, catálogo, Zafiro). Si ningún producto tiene ese nombre, se
    muestran los de esa droga y se avisa. Con "*" delante se busca por droga y no hace falta nada de esto."""
    vademecum.RESPALDO_POR_DROGA.clear()
    q = (pregunta or "").strip()
    if not q or vademecum.pide_droga(q) or re.search(r"\d{6,}", q) or len(re.findall(r"[a-záéíóúñ]", q.lower())) < 3:
        return False
    claves = vademecum._claves(q)
    if not claves:
        return False
    if (vademecum.hay_por_nombre([c for _, c in todos_los_vademecum()], q) or zafiro.buscar(q, 1)
            or ofertas.buscar(lista_ofertas, q, 1) or catalogo.buscar(productos, q)):
        return False
    vademecum.RESPALDO_POR_DROGA.add(claves)
    return any(vademecum.buscar([c], q) for _, c in todos_los_vademecum())


@st.cache_data(show_spinner=False)
def _sugeridos_por_necesidad(necesidad: str, clave: str):
    return necesidades.sugerencias(necesidad)


def mostrar_por_necesidad(necesidad: str) -> None:
    """Buscar por necesidad ("protector hepático"): marcas de la lista OTC con la acción cargada, tal cual (Edu, 31/12/2026).
    Para sacarlo: no llamar a esta función (ver lector/necesidades.py)."""
    clave = "|".join(str(p.stat().st_mtime) if p.exists() else "0" for p in
                     (ofertas.ARCHIVO, accion.ARCHIVO, referencias.ARCHIVO, catalogo.ARCHIVO, necesidades.CONFIRMADAS))
    lista, total, retenidos = _sugeridos_por_necesidad(necesidad, clave)
    with st.container(key="por_necesidad", border=True):
        if not lista:
            st.markdown(f"💡 **{necesidad.capitalize()}**: no tengo nada cargado para eso en la lista OTC de la farmacia.")
            return
        st.markdown(f"💡 **{necesidad.capitalize()}**: productos de la lista OTC de la farmacia (no confirma venta libre)")
        for s in lista:
            marca = f" · ✅ venta libre ({s.origen})" if s.confirmado else (" · ⚠ puede necesitar receta" if s.dudoso else "")
            st.markdown(f"**{s.producto}**{marca}  \n{s.accion.replace('$', chr(92) + '$')}")
        if total > len(lista):
            st.caption(f"Son {total} en total: escribí el nombre del producto para ver el resto.")
        st.caption("Acción copiada del archivo cargado, sin cambios. Confirmalo con la farmacéutica antes de recomendar.")


def sugerir(texto: str, sufijo: str = "", lugar: str = "general") -> None:
    """"¿Quisiste decir…?" con nombres comerciales y drogas de los vademécums y marcas del catálogo."""
    vocab = vademecum.vocabulario([c for _, c in todos_los_vademecum()])
    opciones = []
    for palabra in texto.split():
        opciones += [o for o in vademecum.sugerencias(vocab, palabra) if o not in opciones]
    if not opciones:
        return
    st.caption("¿Quisiste decir…?")
    columnas = st.columns(min(len(opciones), 3))
    for i, o in enumerate(opciones[:6]):
        if columnas[i % len(columnas)].button(o, key=f"sugerencia_{lugar}_{i}_{o}"):
            st.session_state["consulta_sugerida"] = o + sufijo
            st.session_state["anotar_busqueda"] = True
            st.rerun()


TOPE_VARIANTES = 300  # cuántos renglones del vademécum se juntan antes de filtrar
MOSTRAR_COBERTURA = 15  # renglones de la tabla de cobertura


def filtros_de_variantes(pares: list, clave: str, desde: int = 5) -> list:
    """Si la búsqueda trae muchas variantes ("t4 levo"), filtros para tildar: marca, dosis, presentación y laboratorio.

    Las opciones salen solo de lo que encontró esa búsqueda. Sin nada tildado, muestra todo.
    """
    lista = [c for _, c in pares]
    opciones = vademecum.variantes(lista)
    if len(pares) < desde or not opciones:
        return pares
    elegidos = {}
    with st.expander(f"🔎 Filtrar las {len(pares)} variantes ({', '.join(opciones).lower()})"):
        for nombre, valores in opciones.items():
            elegidos[nombre] = st.pills(nombre, valores, selection_mode="multi",
                                        key=f"filtro_{clave}_{nombre}") or []
    if not any(elegidos.values()):
        return pares
    quedan = {id(c) for c in vademecum.filtrar(lista, elegidos)}
    pares = [(n, c) for n, c in pares if id(c) in quedan]
    if not pares:
        st.caption("Ninguna variante tiene todo lo tildado: destildá algún filtro.")
    return pares


@cache_objetos()
def obras_de_la_mitre(_mtime: float) -> list:
    return respuesta.obras_de_la_mitre()


def cartel_de_cobertura(obra: str, medicamento: str, v) -> None:
    """Respuesta principal grande y con color (pedido de Edu, 2/12): SÍ cubre / NO cubre."""
    m = respuesta.esc(medicamento.upper())
    if v.estado == "si":
        n = len(v.filas)
        detalle = (f"Figura en el vademécum de {obra}: <b>{respuesta.esc(v.filas[0].producto)}</b>"
                   + (f" · {respuesta.esc(v.filas[0].laboratorio)}" if v.filas[0].laboratorio else "") if n == 1
                   else f"Figura en el vademécum de {obra} con {n} presentaciones (están abajo).")
        st.markdown(respuesta.cartel("si", f"✅ SÍ · {obra} cubre {m}: {respuesta.texto_porcentaje(v.porcentajes)}",
                                     detalle), unsafe_allow_html=True)
    elif v.estado == "otra":
        lista = ", ".join(respuesta.esc(c.producto) for c in v.filas[:3]) + (" …" if len(v.filas) > 3 else "")
        st.markdown(respuesta.cartel(
            "otra", f"⚠️ {obra}: esa presentación no figura",
            f"En el vademécum de {obra} está la marca, pero en otra presentación: {lista.rstrip('.')}. "
            "El % vale solo para la misma presentación: confirmá en Zafiro."), unsafe_allow_html=True)
    else:
        st.markdown(respuesta.cartel("no", f"❌ {obra} NO cubre {m}",
                                     f"No figura en el vademécum de {obra} cargado en la app. "
                                     "Si creés que está mal escrito, mirá las sugerencias de abajo."), unsafe_allow_html=True)


@cache_objetos()
def obras_por_sucursal(_mtime: float) -> list:
    return respuesta.obras_por_sucursal()


def cartel_de_dni(dni: str, listas: list, datos_padron: dict) -> None:
    """Respuesta principal del DNI, grande y con color (pedido de Edu, 2/12/2026).

    Solo dice en qué lista figura: en la app no hay nombres ni datos de salud (ver padron.py).
    """
    meses = datos_padron.get("meses", {})
    mes = lambda n: f" (padrón {meses[n]})" if meses.get(n) else ""
    # Edu, 22/12/2026: siempre decir a qué grupo pertenece el DNI (puede estar en más de uno).
    nombres_grupos = {"Cobertura especial": "OSDOP Cobertura Especial", "OSDOP Monotributo": "OSDOP Monotributista",
                      "OSDOP": "OSDOP Afiliados Generales"}
    grupos = [nombres_grupos[n] for n in ("Cobertura especial", "OSDOP Monotributo", "OSDOP") if n in listas]
    afiliado = [n for n in listas if n in ("OSDOP", "OSDOP Monotributo")]
    if grupos:
        detalle = [f"Figura en el padrón de {' y '.join(afiliado)}{mes(afiliado[0])}." if afiliado
                   else "Figura solo en Cobertura especial: confirmá la afiliación en Zafiro."]
        if "ISSPSE" in listas:
            detalle.append("Además está cargado en el <b>convenio ISSPSE</b> (descuento extra).")
        st.markdown(respuesta.cartel("si", f"✅ DNI {dni}: {' · '.join(grupos)}", " ".join(detalle)),
                    unsafe_allow_html=True)
    elif listas:
        nombres = [{"Cobertura especial": "Cobertura especial (crónico)",
                    "ISSPSE": "convenio ISSPSE (descuento extra)"}.get(n, n) for n in listas]
        titulo = (f"✅ DNI {dni}: afiliado ISSPSE con convenio" if listas == ["ISSPSE"]
                  else f"✅ DNI {dni}: figura en {' · '.join(nombres)}")
        detalle = ("Está cargado en el convenio ISSPSE (descuento extra)." if "ISSPSE" in listas else
                   "No figura en el padrón general de OSDOP ni en Monotributo: confirmalo en Zafiro.")
        st.markdown(respuesta.cartel("si", titulo, detalle), unsafe_allow_html=True)
    else:
        mes_osdop = meses.get("OSDOP", "")
        st.markdown(respuesta.cartel(
            "no", f"❌ DNI {dni}: no figura en el padrón" + (f" de {respuesta.esc(mes_osdop)}" if mes_osdop else ""),
            "Este DNI no está en la base de datos: no figura como afiliado de OSDOP (ni Monotributo ni Cobertura especial)"
            + (f" en el padrón de {respuesta.esc(mes_osdop)}" if mes_osdop else "")
            + " ni en la lista ISSPSE. Puede estar inactivo o no ser afiliado: validalo en Zafiro."),
            unsafe_allow_html=True)
    mes_osdop = meses.get("OSDOP", "")
    if mes_osdop and not padron.esta_al_dia(mes_osdop):
        # El padrón de OSDOP tiene que ser siempre el del mes en curso (pedido de Edu, 4/12/2026).
        st.warning(f"⚠️ Falta cargar el padrón de OSDOP de **{padron.mes_en_curso()}**: el que tiene la app es de "
                   f"{mes_osdop}. Hasta que se cargue, confirmá la afiliación en Zafiro.")
    if "ISSPSE" in listas:
        st.warning(AVISO_ISSPSE)
    fechas_de_padrones(datos_padron)


DIAS_DE_GRACIA_PADRON = 10  # los padrones llegan en los primeros días del mes: hasta este día el aviso es suave


def fechas_de_padrones(datos_padron: dict) -> None:
    """Debajo de la respuesta de un DNI: de qué mes es cada padrón y qué día se cargó (pedido de Edu, 31/12/2026),
    también cuando dice "no figura". Si no quedó anotada la fecha de carga, se dice y no se inventa."""
    meses, cargas = datos_padron.get("meses", {}), datos_padron.get("cargas", {})
    lineas = []
    for titulo, nombre in (("OSDOP", "OSDOP"), ("ISSPSE", "ISSPSE")):
        mes = meses.get(nombre)
        if not mes:
            continue
        cargado = cargas.get(nombre) or ""
        # OSDOP ya tiene su aviso rojo de arriba cuando está vencido; acá solo se marca ISSPSE.
        vencido = nombre == "ISSPSE" and not padron.esta_al_dia(mes)
        en_gracia = vencido and padron.hoy_argentina_fecha().day <= DIAS_DE_GRACIA_PADRON
        alerta = "⚠️ " if vencido and not en_gracia else ""
        aviso = (f" · todavía es el de {respuesta.esc(padron.normalizar_mes(mes))}: el de {padron.mes_en_curso()} "
                 "llega en estos días") if en_gracia else ""
        lineas.append(f"{alerta}<b>Padrón {titulo}</b> {respuesta.esc(padron.normalizar_mes(mes))} · "
                      + (f"cargado el {respuesta.esc(cargado)}" if cargado else "fecha de carga no anotada") + aviso)
    if lineas:
        st.markdown("<div style='font-size:1.05rem;line-height:1.5;margin:.3rem 0'>🗓️ " + "<br>🗓️ ".join(lineas) + "</div>",
                    unsafe_allow_html=True)


def cartel_dni_y_medicamento(dni: str, medicamento: str, listas: list) -> None:
    """DNI + medicamento (pedido de Edu, 22/12/2026): ¿OSDOP lo cubre y con qué %? Cruza la lista de Cobertura
    especial del padrón con el vademécum de OSDOP (General 40 % / Crónicos 70 %). El padrón no guarda por qué
    está en Cobertura especial, así que nunca se afirma que corresponda a este medicamento."""
    fuente = vademecum.fuentes().get("osdop")
    if not fuente:
        st.info("💊 Todavía no está cargado el vademécum de OSDOP.")
        return
    lista = vademecum_cargado(str(fuente[1]), fuente[1].stat().st_mtime)
    v = respuesta.cobertura(lista, medicamento)
    m = respuesta.esc(medicamento.upper())
    if v.estado != "si":
        titulo = (f"⚠️ OSDOP: esa presentación de {m} no figura" if v.estado == "otra"
                  else f"❌ OSDOP NO cubre {m}")
        st.markdown(respuesta.cartel("otra" if v.estado == "otra" else "no", titulo,
                                     "No figura en el vademécum de OSDOP cargado en la app. "
                                     "Confirmalo en Zafiro antes de cobrar."), unsafe_allow_html=True)
        return
    cubre = respuesta.texto_porcentaje(v.porcentajes)
    cronico = "Crónicos" in cubre
    especial = "Cobertura especial" in listas
    afiliado = any(n in listas for n in ("OSDOP", "OSDOP Monotributo"))
    if especial and cronico:
        titulo = f"✅ {m}: se puede cubrir como CRÓNICO (DNI {dni} en Cobertura especial)"
        detalle = (f"{respuesta.esc(cubre)}. El padrón no dice por qué medicamento tiene la cobertura especial: "
                   "confirmá la autorización en Zafiro.")
        tipo = "si"
    elif especial:
        titulo = f"✅ {m}: {respuesta.esc(cubre)} (DNI {dni} en Cobertura especial)"
        detalle = "Este producto no figura como crónico en el vademécum de OSDOP."
        tipo = "si"
    elif afiliado:
        titulo = f"✅ {m}: {respuesta.esc(cubre)}"
        detalle = ("El DNI no figura en Cobertura especial, así que el % crónico no se aplica."
                   if cronico else "")
        tipo = "si"
    else:
        titulo = f"⚠️ {m} está en el vademécum de OSDOP, pero el DNI {dni} no figura como afiliado"
        detalle = f"{respuesta.esc(cubre)} (si fuera afiliado). Validalo en Zafiro."
        tipo = "otra"
    st.markdown(respuesta.cartel(tipo, titulo, detalle), unsafe_allow_html=True)


def cartel_de_sucursal(suc: dict) -> None:
    """"bramed bolivia" -> ✅ SÍ / ❌ NO se trabaja en Bolivia, y en cuáles sí. Siempre con el aviso de referencia."""
    obra, dato, mitre, sucursal = respuesta.esc(suc["obra"]), suc["dato"], suc["mitre"], suc["sucursal"]
    if sucursal == "Mitre" and mitre is not None:
        # De la Mitre hay dato propio y más nuevo (tabla 4.1).
        cartel_de_obra_social(mitre, "")
        return
    if dato is None:
        detalle = "No figura en el listado de obras sociales por sucursal que tiene la app."
        if mitre is not None:
            detalle += f" En la Mitre: {respuesta.esc(mitre.mitre)}."
        st.markdown(respuesta.cartel("info", f"🟡 No tengo el dato de {obra}"
                                     + (f" en {respuesta.esc(sucursal)}" if sucursal else " por sucursal"),
                                     detalle + " Consultalo con Germán (ROC) o con las farmacéuticas."),
                    unsafe_allow_html=True)
        return
    si = dato.donde_si()
    lista_si = ", ".join(si) if si else "ninguna de las que figuran"
    nota = respuesta.esc(dato.nota)
    if sucursal is None:
        tipo, titulo = "si", f"🏥 {obra}: en qué sucursales se trabaja"
        detalle = f"<b>Sí en:</b> {respuesta.esc(lista_si)}."
    else:
        trabaja = dato.trabaja(sucursal)
        s_txt = respuesta.esc(sucursal)
        if trabaja:
            tipo, titulo, detalle = "si", f"✅ SÍ · {obra} se trabaja en {s_txt}", ""
        elif trabaja is False:
            tipo, titulo = "no", f"❌ {obra} NO se trabaja en {s_txt}"
            detalle = f"<b>Pero sí en:</b> {respuesta.esc(lista_si)}." if si else ""
        else:
            tipo, titulo = "info", f"🟡 No tengo el dato de {obra} en {s_txt}"
            detalle = (f"{s_txt} no figura en el cartel. <b>Sí se trabaja en:</b> {respuesta.esc(lista_si)}.")
    if mitre is not None and sucursal != "Mitre" and "Mitre" in si and mitre.estado == "no":
        detalle += f" Ojo: en la Mitre hoy {respuesta.esc(mitre.mitre)} ({respuesta.esc(mitre.nota)})."
    if nota:
        detalle += f" {nota}."
    detalle += f"<br><small>{respuesta.esc(dato.aviso())}</small>"
    st.markdown(respuesta.cartel(tipo, titulo, detalle.strip()), unsafe_allow_html=True)


ESTILO_AFINAR = """<style>
[class*="st-key-afinar"] { background:#ffffff; border-radius:16px; }
[class*="st-key-afinar"] [data-testid="stButtonGroup"] { display:flex !important; flex-direction:row !important; flex-wrap:wrap !important; gap:.5rem; }
[class*="st-key-afinar"] [data-testid="stButtonGroup"] button { width:auto !important; flex:0 0 auto !important; max-width:100%;
  border-radius:999px !important; min-height:48px; padding:.4rem 1.1rem; font-size:1.05rem; background:#ffffff !important;
  border:1.5px solid #c9b6d6 !important; color:#3b2a47 !important; }
[class*="st-key-afinar"] [data-testid="stButtonGroup"] button[data-selected="true"],
[class*="st-key-afinar"] [data-testid="stButtonGroup"] button[aria-pressed="true"],
[class*="st-key-afinar"] [data-testid="stButtonGroup"] button[data-testid="stBaseButton-pillsActive"],
[class*="st-key-afinar"] [data-testid="stButtonGroup"] button[kind="pillsActive"] { background:#8B5A9E !important; border-color:#8B5A9E !important; color:#ffffff !important; font-weight:700; }
[class*="st-key-afinar"] p { font-size:1.05rem; }
</style>"""


def afinar_instructivos(pregunta: str, lista: list) -> list:
    """Varios instructivos para lo buscado: botones "¿De qué obra social?" y "¿Qué necesitás hacer?" (Edu, 29/12/2026).
    Sin tocar nada se ven todos abiertos, como siempre; las opciones salen de los títulos cargados."""
    preguntas = afinar.preguntas_instructivos([i.titulo for i in lista])
    if not preguntas:
        return lista
    sufijo = re.sub(r"\W+", "_", consultas.normalizar(pregunta))[:40]
    elegidas = {}
    with st.container(border=True, key="afinar_instructivos"):
        st.markdown(ESTILO_AFINAR, unsafe_allow_html=True)
        st.markdown("**📋 Hay varios instructivos. Contame qué necesitás:**")
        for q in preguntas:
            st.markdown(q.titulo)
            elegidas[q.clave] = st.pills(q.titulo, q.opciones, selection_mode="multi", key=f"afinar_i_{q.clave}_{sufijo}",
                                         label_visibility="collapsed") or []
    return [i for i in lista if afinar.instructivo_coincide(i.titulo, elegidas)]


def afinar_resultados(pregunta: str, encontradas: list) -> list:
    """Recuadro "contame un poco más" con botones redondeados (Edu, 29/12/2026). Las opciones salen de los resultados
    de esta búsqueda (ofertas + lista de Zafiro). Devuelve las ofertas que cumplen lo tocado y deja lo tocado en
    st.session_state["afinar_elegidas"] para la lista de Zafiro."""
    vistas, unicas = set(), []
    for o in encontradas:  # la misma oferta cargada en dos listas se cuenta y se muestra una sola vez
        clave = (o.codigo.lstrip("0"), o.texto_oferta(), o.hasta, o.precio, o.precio_oferta)
        if clave not in vistas or not o.codigo:
            vistas.add(clave)
            unicas.append(o)
    encontradas = unicas
    codigos = {o.codigo.lstrip("0") for o in encontradas if o.codigo}
    st.session_state["afinar_codigos"] = codigos
    st.session_state["afinar_elegidas"] = {}
    st.session_state["ofertas_mostradas"] = codigos
    st.session_state["ofertas_claves"] = set()
    todos = [afinar.Item(f"{o.producto} {o.presentacion}", o.laboratorio, True) for o in encontradas]
    todos += [afinar.Item(f"{z['producto']} {z['presentacion']}", z["laboratorio"], False)
              for z in zafiro.buscar(pregunta, 60) if z["ean"].lstrip("0") not in codigos]
    todos += [afinar.Item(c.producto, c.laboratorio, False)  # dosis y laboratorio del vademécum
              for _, c in todos_los_vademecum() if vademecum.buscar([c], pregunta)][:300]
    ks = coincidencia.claves(pregunta)  # las opciones salen de lo que tiene la palabra ENTERA ("vital", no "vitalidad")
    enteros = [it for it in todos if coincidencia.coincide_palabras(coincidencia.normalizar(it.texto), ks)]
    todos = enteros or todos
    preguntas = afinar.preguntas(todos, pregunta)
    if not preguntas:
        st.session_state["ofertas_mostradas"] = codigos
        st.session_state["ofertas_claves"] = {coincidencia.clave_producto(f"{o.producto} {o.presentacion}") for o in encontradas}
        return encontradas
    sufijo = re.sub(r"\W+", "_", consultas.normalizar(pregunta))[:40]
    elegidas = {}
    with st.container(border=True, key="afinar"):
        st.markdown(ESTILO_AFINAR, unsafe_allow_html=True)
        st.markdown("**🔎 Contame un poco más, así afino la búsqueda:**")
        for q in preguntas:
            st.markdown(q.titulo)
            elegidas[q.clave] = st.pills(q.titulo, q.opciones, selection_mode="multi", key=f"afinar_{q.clave}_{sufijo}",
                                         label_visibility="collapsed") or []
        if any(elegidas.values()):
            st.caption("Tocá de nuevo una opción para sacarla.")
    st.session_state["afinar_elegidas"] = elegidas
    filtradas = afinar.aplicar(encontradas, lambda o: afinar.Item(f"{o.producto} {o.presentacion}", o.laboratorio, True), elegidas)
    st.session_state["ofertas_mostradas"] = {o.codigo.lstrip("0") for o in filtradas if o.codigo}
    st.session_state["ofertas_claves"] = {coincidencia.clave_producto(f"{o.producto} {o.presentacion}") for o in filtradas}
    return filtradas


def cartel_de_producto(pregunta: str, encontradas: list, en_cajon: list, del_catalogo: list) -> None:
    """¿Lo tenemos? Sin stock en la app: se contesta con las ofertas y, si no, con la página web (Edu, 2/12)."""
    p = respuesta.esc(pregunta.strip().upper())
    aviso = f"{respuesta.AVISO_OFERTAS} <b>{respuesta.VERIFICAR_STOCK}</b>"
    if encontradas:
        if len(encontradas) == 1:
            o = encontradas[0]
            titulo = f"✅ En oferta: {respuesta.esc(f'{o.producto} {o.presentacion}'.strip())}"
            detalle = respuesta.esc(o.oferta) + (" · " if o.oferta else "")
        else:
            titulo, detalle = f"✅ Hay {len(encontradas)} ofertas de {p}", "Están abajo, con el precio. "
        st.markdown(respuesta.cartel("si", titulo, detalle + aviso), unsafe_allow_html=True)
        return
    en_vademecum = any(vademecum.buscar([c], pregunta) for _, c in todos_los_vademecum())
    if zafiro.buscar(pregunta, 1) or en_vademecum:
        return  # sin cartel amarillo: la ficha con el precio de Zafiro ya contesta (Edu, 11/12/2026)
    web = miniaturas.productos_de_la_esquina(pregunta, 10) if FOTOS_TIENDA and len(pregunta.strip()) >= 3 else []
    if not (del_catalogo or en_vademecum or web or en_cajon):
        return  # no es un producto (o no se encontró): sigue la respuesta de siempre
    exacto = respuesta.web_exacto(pregunta, web)
    if exacto and exacto.get("precio"):
        detalle = (f"<b>Está en la página web de La Esquina:</b> {respuesta.esc(exacto['nombre'])} a "
                   f"<b>{respuesta.esc(pesos(exacto['precio']))}</b> (precio web). ")
    elif web:
        detalle = "Está en la página web de La Esquina: mirá abajo cuál es la presentación. "
    else:
        detalle = ""
    st.markdown(respuesta.cartel("info", f"🟡 {p}: no está en las ofertas", detalle + aviso), unsafe_allow_html=True)


def cartel_de_obra_social(obra, resto: str, excluir=()) -> str:
    """"galeno" -> ❌ La Mitre NO trabaja Galeno. "sertal osde" -> 🟡 sin vademécum cargado de OSDE.

    Devuelve qué seguir buscando: el producto (si preguntó por uno) o "" para buscar la pregunta entera.
    """
    nombre = respuesta.esc(obra.nombre)
    datos = " · ".join(respuesta.esc(x) for x in (obra.convenio, obra.forma and f"forma {obra.forma}", obra.pagina)
                       if x and x not in ("—", "-"))
    nota = respuesta.esc(obra.nota) if obra.nota and obra.nota not in ("—", "-") else ""
    producto = resto.strip() if resto.strip() and not respuesta.es_de_tramite(resto) else ""
    if obra.estado == "no":
        st.markdown(respuesta.cartel(
            "no", f"❌ La Mitre NO trabaja {nombre}",
            (f"No se puede cobrar {respuesta.esc(producto.upper())} por {nombre}. " if producto else "") + nota),
            unsafe_allow_html=True)
    elif producto:
        estado = (f"La Mitre sí trabaja {nombre}" + (f" ({datos})" if datos else "") + "." if obra.estado == "si"
                  else f"⚠️ {nombre} en la Mitre: {respuesta.esc(obra.mitre)}. {nota}")
        st.markdown(respuesta.cartel(
            "info", f"🟡 No tengo el vademécum de {nombre} cargado",
            f"No puedo decirte si cubre {respuesta.esc(producto.upper())}: confirmalo en Zafiro al validar. {estado}"),
            unsafe_allow_html=True)
    elif obra.estado == "si":
        st.markdown(respuesta.cartel("si", f"✅ La Mitre SÍ trabaja {nombre}",
                                     " · ".join(x for x in (datos, nota) if x)), unsafe_allow_html=True)
    else:
        st.markdown(respuesta.cartel("otra", f"⚠️ {nombre} en la Mitre: a confirmar",
                                     " · ".join(x for x in (respuesta.esc(obra.mitre), datos, nota) if x)),
                    unsafe_allow_html=True)
    if instructivo_obra.aplica(obra, resto):
        # Desplegable con el instructivo detallado (pedido de Edu, 14/12/2026).
        paso_a_paso = instructivo_obra.detalle(obra, excluir=excluir)
        if paso_a_paso:
            with st.expander(f"📋 Instructivo detallado de {obra.nombre}", expanded=True):
                st.markdown(paso_a_paso, unsafe_allow_html=True)
    return producto


def mostrar_texto_instructivo(ins) -> None:
    """Resumen de 3 a 5 pasos a la vista y el detalle completo en un desplegable (Edu, 29/12/2026).

    Un instructivo corto, sin "resumen:", se muestra entero.
    """
    if ins.resumen:
        st.markdown("**⚡ En resumen**  \n" + ins.resumen)
        with st.expander("📖 Ver el detalle completo"):
            st.markdown(ins.texto)
    else:
        st.markdown(ins.texto)


def con_vale_salud(ean: str, filas: list) -> str:
    """Precio con el descuento de Vale Salud sobre el regular de Zafiro (Omar, 11/12/2026), si es de Vale Salud."""
    import re as _re

    zaf = zafiro.precio(ean) if ean else None
    if not zaf:
        return ""
    for nombre, x in filas:
        n = _re.search(r"(\d+)", str(x.porcentaje))
        if "vale salud" in consultas.normalizar(str(nombre)) and n and 0 < int(n.group(1)) < 100:
            return f"  \n💚 **Con Vale Salud {n.group(1)} %: {pesos(zaf * (1 - int(n.group(1)) / 100))}** (sobre el regular de Zafiro)"
    return ""


def fichas_de_vademecum(pregunta: str, maximo: int = 5) -> bool:
    """Datos del producto que figuran en los vademécums (laboratorio, droga, presentación, cobertura).

    No se muestra para qué sirve ni dosis: eso lo responde la farmacéutica (regla de la app).
    """
    pares = [(nombre, c) for nombre, c in todos_los_vademecum() if vademecum.buscar([c], pregunta)]
    # El filtro de variantes viejo se reemplazó por "contame un poco más" (Edu, 29/12/2026). Lo que ya salió como
    # oferta no se repite acá: la cobertura va dentro de la tarjeta de la oferta.
    ya_ofertas = st.session_state.get("ofertas_mostradas", set())
    claves_of = st.session_state.get("ofertas_claves", set())
    pares = [p for p in pares if not (p[1].codigo and p[1].codigo.lstrip("0") in ya_ofertas)
             and coincidencia.clave_producto(p[1].producto) not in claves_of]
    elegidas = st.session_state.get("afinar_elegidas") or {}
    if any(elegidas.values()):  # lo tocado en "contame un poco más"
        de_oferta = st.session_state.get("afinar_codigos", set())
        pares = afinar.aplicar(pares, lambda p: afinar.Item(p[1].producto, p[1].laboratorio,
                                                            p[1].codigo.lstrip("0") in de_oferta), elegidas)
    por_producto: dict[str, list] = {}
    for nombre, c in pares:
        # Mismo código de barras en dos vademécums (Vale Salud y OSDOP) = una sola tarjeta con las dos coberturas.
        por_producto.setdefault(c.codigo.lstrip("0") if c.codigo else c.producto, []).append((nombre, c))
    mostrar = list(por_producto.items())[:maximo]
    precargar_fotos([(filas[0][1].codigo, filas[0][1].producto) for _clave, filas in mostrar[:MINIATURAS_MAX]])
    st.session_state["ean_en_fichas"] = {f[0][1].codigo.lstrip("0") for _, f in mostrar if f[0][1].codigo}
    for i, (_clave, filas) in enumerate(mostrar):
        c = filas[0][1]
        producto = c.producto
        coberturas = " · ".join(f"{n} {x.porcentaje}" for n, x in filas)
        foto = miniatura(c.codigo, "", producto) if i < MINIATURAS_MAX else None
        web = miniaturas.web_de_la_esquina(c.codigo, producto) if FOTOS_TIENDA else None
        # El código de barras y el ID van adentro de la Ficha del producto, no en la pantalla (Edu, 11/12/2026).
        con_miniatura(foto, f"💊 **{producto}**  \n🧪 Droga: {c.droga or '—'}"
                    + f"  \n:green[**🩺 Cobertura: {coberturas}**]"
                    + f" · [📷 Ver foto](https://www.google.com/search?tbm=isch&q={quote(producto + ' ' + c.laboratorio)})"
                    + f"  \n{linea_web(c.codigo, producto)}" + con_vale_salud(c.codigo, filas),
                    {"🔢 Código de barras": c.codigo, "🆔 ID (página web)": (web or {}).get("sku", ""),
                     **(_del_catalogo(zafiro.id_interno(c.codigo)) if c.codigo else {}),
                     **en_la_ficha(linea_accion(c, web)), "Laboratorio": c.laboratorio,
                     **datos_web(c.codigo, producto, con_descripcion=False),
                     **lo_que_hay_cargado(producto, c.codigo, laboratorio=c.laboratorio, con_vademecum=False)})
        mostrar_beneficios(producto, c.laboratorio)
        seccion_precios.boton_imprimir_regular(c.codigo, producto, "", c.laboratorio, zafiro.precio(c.codigo), "vademecum")
    if len(por_producto) > maximo:
        st.caption(f"…y {len(por_producto) - maximo} presentaciones más en el vademécum.")
    if por_producto:
        ayuda_oculta(accion.AVISO)
    return bool(por_producto)


def resumen_del_producto(pregunta: str, encontradas: list, en_cajon: list) -> None:
    """Arriba de la búsqueda de un producto: en qué listas cargadas figura y en cuáles no, y el link a PAMI.

    Solo si el producto aparece en algún vademécum, oferta o cajón (si no, es otra consulta).
    """
    obras = {}
    for nombre, c in todos_los_vademecum():
        if vademecum.buscar([c], pregunta):
            obras.setdefault(nombre, c)
    if not (obras or encontradas or en_cajon):
        return
    figura = []
    if encontradas:
        figura.append(f"🏷️ Ofertas ({len(encontradas)})")
    if en_cajon:
        figura.append("🗄️ Cajón")
    figura += [f"🩺 {n}" for n in obras]
    no_figura = [n for n, _ in vademecum.fuentes().values() if n not in obras]
    if not encontradas:
        no_figura.insert(0, "Ofertas")
    texto = "📋 **Lo que hay cargado de este producto:** " + " · ".join(figura)
    if no_figura:
        texto += f"  \nNo figura en: {', '.join(no_figura)}."
    texto += "  \nPAMI no tiene vademécum cargado: se consulta en Alfabeta."
    st.info(texto)
    marca = vademecum.marca_corta(next(iter(obras.values()), vademecum.Cobertura(pregunta, "", "", "")))
    s_m = "-".join(re.findall(r"[a-z0-9]+", consultas.normalizar(marca)))
    if s_m:
        st.link_button(f"PAMI (Alfabeta): {marca.upper()}", f"https://www.alfabeta.net/precio/{s_m}.html",
                       use_container_width=True)


@st.cache_data(show_spinner=False)
def tabla_de_acciones(_mtime: float) -> dict:
    return accion.leer()


@st.cache_data(show_spinner=False)
def tabla_de_referencias(_mtime: float):
    return referencias.leer()


def referencia(nombre: str, ean: str = "", sku: str = "", marca: str = "", web: dict | None = None,
               categoria: str = "") -> str:
    """Renglón "💡" para cualquier artículo (pedido de Edu, 29/11), siempre de una fuente, en este orden:

    1. El archivo de acciones por SKU.  2. El vademécum por código de barras → acción de la droga.
    3. La ficha de la página de La Esquina (acción terapéutica o, si no, el comienzo de la descripción).
    4. Si no hay nada: "sin dato" y el link a Google modo IA.
    """
    tabla = tabla_de_acciones(accion.ARCHIVO.stat().st_mtime if accion.ARCHIVO.exists() else 0)
    dato = accion.del_sku(tabla, sku)
    if not dato and ean:
        c = next((c for _, c in todos_los_vademecum() if c.codigo and c.codigo.lstrip("0") == ean.lstrip("0")), None)
        dato = accion.de_la_droga(tabla, c.droga) if c else None
    if dato:
        return accion.texto(dato)
    if web is None:
        web = (miniaturas.web_de_la_esquina(ean, nombre, marca) if FOTOS_TIENDA else None) or {}
    if web.get("accion"):
        return accion.texto({"accion": web["accion"], "fuente": "página web de La Esquina"})
    refs = tabla_de_referencias(referencias.ARCHIVO.stat().st_mtime if referencias.ARCHIVO.exists() else 0)
    dato = referencias.buscar(refs, nombre)  # por marca o tipo de producto (Bengue, Tafirol, shampoo...)
    if dato:
        return accion.texto(dato)
    if web.get("descripcion"):
        corta = web["descripcion"] if len(web["descripcion"]) <= 140 else web["descripcion"][:140].rsplit(" ", 1)[0] + "…"
        corta = corta.replace("$", "\\$")  # que Streamlit no lo tome como fórmula
        return accion.texto({"etiqueta": "Referencia", "accion": corta, "fuente": "página web de La Esquina"})
    dato = referencias.buscar([], "", categoria)  # al menos el tipo de producto según la categoría
    if dato:
        return accion.texto(dato) + (" · [🤖 preguntar a Google (modo IA)](https://www.google.com/search?udm=50&q="
                                     + quote(f"qué es {nombre}") + ")")
    return ("💡 Referencia: sin dato · [🤖 preguntar a Google (modo IA)](https://www.google.com/search?udm=50&q="
            + quote(f"qué es {nombre}") + ")")


def mostrar_de_zafiro(pregunta: str, ya_codigos: set) -> bool:
    """Productos de la lista completa de Zafiro Mitre (código exacto o nombre): precio regular de cualquier artículo,
    tenga o no oferta (pedido de Edu, 11/12/2026: la app como respaldo si se cae Zafiro)."""
    ya_codigos = ya_codigos | st.session_state.get("ean_en_fichas", set())
    manuales = seccion_precios.articulos_manuales(pregunta)
    # Un artículo a mano unido a un código de Zafiro reemplaza esa fila (se muestra una sola; el dato de Zafiro
    # queda en la lista: Edu, 11/12/2026).
    unidos = set()
    for b in manuales:
        u = re.search(r"código (\S+) de Zafiro", str(b.get("nota", "")))
        fz = zafiro.ficha(u.group(1)) if u else None
        if fz:
            unidos.add(fz["ean"])
    elegidas = st.session_state.get("afinar_elegidas") or {}
    de_oferta = st.session_state.get("afinar_codigos", set())
    lista = [z for z in zafiro.buscar(pregunta, 60 if any(elegidas.values()) else 8)
             if z["ean"] not in ya_codigos and z["ean"] not in unidos]
    if any(elegidas.values()):  # lo tocado en "contame un poco más"
        lista = afinar.aplicar(lista, lambda z: afinar.Item(f"{z['producto']} {z['presentacion']}", z["laboratorio"],
                                                            z["ean"].lstrip("0") in de_oferta), elegidas)[:8]
        if not lista:
            st.info("🔎 Con esas opciones no hay más productos. Sacá alguna para ver otros.")
            return True
    con_oferta = [b for b in manuales if b.get("descuento")]
    for b in manuales:  # artículos agregados a mano (código nuevo): mismo formato
        if b in con_oferta:
            continue  # los que tienen oferta salen abajo, como cualquier oferta (con imprimir y agregar)
        lista.append({"ean": str(b["codigo"]).lstrip("0"), "producto": b["producto"], "presentacion": b["presentacion"],
                      "laboratorio": b["laboratorio"], "precio": float(b["precio"]) if b.get("precio") else None,
                      "a_mano": True, "descuento": float(b["descuento"]) if b.get("descuento") else None,
                      "hasta": b.get("hasta", "")})
    if not lista and not con_oferta:
        return False
    if con_oferta:
        st.markdown("<small>✋ Cargado a mano (Omar lo confirma)</small>", unsafe_allow_html=True)
        for b in con_oferta:
            unido = re.search(r"código (\S+) de Zafiro", str(b.get("nota", "")))
            interno = zafiro.id_interno(unido.group(1)) if unido else ""
            mostrar_ofertas([carteles.oferta_de_borrador(b)], consultas.hoy_argentina(),
                            {"🆔 ID (Zafiro)": interno} if interno else None)
    if not lista:
        return True
    st.markdown(f"<small>💲 Lista de Zafiro (precio regular) · {len(lista)}</small>", unsafe_allow_html=True)
    # Mismo formato que las demás fichas (Edu, 11/12/2026): foto, nombre, precio y la Ficha del producto con el
    # código de barras y el ID adentro.
    precargar_fotos([(z["ean"], f"{z['producto']} {z['presentacion']}".strip()) for z in lista[:MINIATURAS_MAX]])
    for i, z in enumerate(lista):
        nombre = f"{z['producto']} {z['presentacion']}".strip()
        precio = f"💲 **Precio Zafiro: {pesos(z['precio'])}** (regular, sin descuento)" if z["precio"] \
            else "💲 Precio Zafiro: _sin precio cargado_"
        texto = f"💊 **{nombre}**"
        if z["laboratorio"]:
            texto += f"  \n🏭 {z['laboratorio']}"
        texto += f"  \n{precio}"
        sin_oferta = (seccion_precios.oferta_sin_oferta(z["ean"], z["producto"], z["presentacion"], z["laboratorio"],
                                                        z["precio"]) if z.get("precio") and not z.get("descuento") else None)
        if sin_oferta is not None and sin_oferta.origen != "precio":  # toda la línea o Vale Salud (Edu, 15/12/2026)
            texto = texto.replace(" (regular, sin descuento)", " (regular)")
            vence = f" · hasta el {sin_oferta.hasta:%d/%m}" if sin_oferta.hasta else ""
            texto += (f"  \n🏷️ **{round(sin_oferta.descuento * 100)} % de descuento** · paga "
                      f"**{pesos(sin_oferta.paga_el_cliente())}**{vence}  \n_{sin_oferta.nota}_")
        if z.get("descuento") and z.get("precio"):  # artículo a mano con oferta
            vence = f" · hasta el {z['hasta']}" if z.get("hasta") else " · sin vencimiento"
            texto += (f"  \n🏷️ **{round(z['descuento'] * 100)} % de descuento** · "
                      f"paga **{pesos(z['precio'] * (1 - z['descuento']))}**{vence}")
        if z.get("a_mano"):
            texto += "  \n✋ _Cargado a mano, Omar lo confirma_"
        foto = miniatura(z["ean"], "", nombre) if i < MINIATURAS_MAX else None
        con_miniatura(foto, texto,
                      {"🔢 Código de barras": z["ean"], "🆔 ID (Zafiro)": zafiro.id_interno(z["ean"]),
                       **_del_catalogo(zafiro.id_interno(z["ean"])),
                       "Laboratorio": z["laboratorio"], "Actualizado en Zafiro": "/".join(reversed(str(z.get("fecha") or "").split("-"))),
                       **datos_web(z["ean"], nombre, con_descripcion=False),
                       **lo_que_hay_cargado(nombre, z["ean"], laboratorio=z["laboratorio"], con_oferta=False)})
        mostrar_beneficios(z["producto"], z["laboratorio"])
        if not z.get("a_mano"):  # ⋯ Editar: cargar la oferta o unificarlo con otro código (Edu, 12/12/2026)
            with st.popover("⋯ Editar o cargar oferta", type="tertiary"):
                st.caption("Cambiá el nombre, el código o el precio, sumá una oferta o unilo con otro código de barras. "
                           "Queda como artículo cargado a mano y Omar lo confirma.")
                seccion_precios.formulario_agregar(f"z_{z['ean']}", z["ean"], z["producto"], z["presentacion"],
                                                   z["laboratorio"], z["precio"] or 0.0,
                                                   zafiro.id_interno(z["ean"]) or z["ean"])
        if not z.get("descuento"):  # con oferta a mano ya sale su cartel
            seccion_precios.boton_imprimir_regular(z["ean"], z["producto"], z["presentacion"], z["laboratorio"],
                                                   z["precio"], "zafiro")
    return True


def mostrar_de_la_web(pregunta: str, ya_mostrados: set, maximo: int = 10) -> bool:
    """Productos de la página de La Esquina para lo buscado, con foto, precio web, ID y ficha."""
    if not FOTOS_TIENDA or len(pregunta.strip()) < 3:
        return False
    lista = [w for w in miniaturas.productos_de_la_esquina(pregunta, maximo)
             if not (w.get("sku") and w["sku"].lstrip("0") in ya_mostrados)]
    if not lista:
        return False
    st.markdown(f"<small>🌐 En la página web de La Esquina · {len(lista)}</small>", unsafe_allow_html=True)
    for w in lista:
        precio = f"💲 **Precio web: {pesos(w['precio'])}**" + (f" ~~{pesos(w['antes'])}~~" if w.get("antes") else "") \
            if w.get("precio") else "💲 Precio web: _sin dato_"
        texto = (f"**{w['nombre']}**{etiqueta_id(w.get('sku', ''))}" + (f"  \n{w['marca']}" if w.get("marca") else "")
                 + f"  \n{precio}  \n🌐 [Ver en la página web]({w['link']})")
        con_miniatura(w.get("foto"), texto,
                      {**en_la_ficha(referencia(w["nombre"], w.get("ean", ""), w.get("sku", ""), w.get("marca", ""), web=w)),
                       "Código de barras": w.get("ean"),
                       "Descripción (página web)": w.get("descripcion"),
                       **lo_que_hay_cargado(w["nombre"], w.get("ean", ""), w.get("sku", ""), w.get("marca", ""))})
    st.caption(f"🔎 [Ver todo en la página web]({miniaturas.link_de_busqueda(pregunta)})")
    st.divider()
    return True


def en_la_ficha(linea: str) -> dict:
    """La referencia va primera dentro de la Ficha del producto (pedido de Edu, 30/11), no en la tarjeta.

    "💡 Acción terapéutica: **X** _(fuente…)_" → {"💡 Acción terapéutica": "**X** _(fuente…)_"}
    """
    etiqueta, _, resto = linea.removeprefix("💡 ").partition(": ")
    return {f"💡 {etiqueta}": resto} if resto else {}


def google_modo_ia(c) -> str:
    """Link a Google en modo IA preguntando la acción terapéutica (se abre en el celular, la app no lo lee)."""
    pregunta = f"acción terapéutica de {vademecum.marca_corta(c)} ({c.droga})" if c.droga else f"acción terapéutica de {c.producto}"
    return "https://www.google.com/search?udm=50&q=" + quote(pregunta)


def linea_accion(c, web: dict | None = None) -> str:
    """Acción terapéutica, siempre copiada de una fuente (nada inventado), en este orden:

    1. El archivo consultas/Accion_Terapeutica.csv (con su fuente).
    2. La ficha del producto en la página de La Esquina, si dice "Acción terapéutica: ...".
    3. Si no hay: "sin dato" con links a Alfabeta y a Google modo IA (pedido de Edu, 29/11).
    """
    dato = accion.de_la_droga(tabla_de_acciones(accion.ARCHIVO.stat().st_mtime if accion.ARCHIVO.exists() else 0), c.droga)
    if dato:
        return accion.texto(dato)
    if web and web.get("accion"):
        return accion.texto({"accion": web["accion"], "fuente": "página web de La Esquina"})
    s_m = "-".join(re.findall(r"[a-z0-9]+", consultas.normalizar(vademecum.marca_corta(c))))
    return (f"💡 Acción terapéutica: sin dato · [ver en Alfabeta](https://www.alfabeta.net/precio/{s_m}.html)"
            f" · [🤖 preguntar a Google (modo IA)]({google_modo_ia(c)})")


if consultas.ARCHIVO.exists():
    # Siempre a la vista (sin desplegable), así no se cierra ni se abre solo al buscar o escanear.
    # Va arriba de todo, como el buscador de Google (zona_asistente).
    if not ve("asistente"):  # perfil sin Asistente
        zona_asistente.markdown("<style>.st-key-consultas { display: none !important; }</style>", unsafe_allow_html=True)
    with zona_asistente, st.container(border=True, key="consultas"):
        # El reloj con clima (y el contador de turno de quien se identificó) va adentro del recuadro del Asistente,
        # arriba de todo, en toda la app (Edu, 19/12/2026).
        # Edu, 23/12/2026: el reloj (chico) y el encabezado del Asistente van en un mismo renglón; abajo, el buscador a todo el ancho.
        st.markdown(seccion_precios.ESTILO_RELOJ_Y_ASISTENTE, unsafe_allow_html=True)
        seccion_precios.reloj_se_esconde()
        seccion_precios._reloj(con_clima=True, con_wifi=True, con_imprimir=True, con_notas=True,
                               # Ofertas animadas (Edu, 27/12/2026): Precios Salón/Repo y también Mostrador, Mostrador Web y Caja. Imprimir desde la
                               # ficha solo donde el link ya deja imprimir carteles (los que ven Gestión de Precios).
                               ofertas_animadas="equipo" if (any(n in st.query_params for n in ("consulta-precios", "verificador"))
                                                             or links_propios.activo(links_propios.MOSTRADOR)
                                                             or PERFIL in ("Mostrador", "Mostrador Web", "Caja")) else None,
                               ofertas_imprime=any(n in st.query_params for n in ("consulta-precios", "verificador")) or (not EQUIPO_PUBLICO and ve("precios")))
        base = base_de_consultas(consultas.ARCHIVO.stat().st_mtime)
        hoy = consultas.hoy_argentina()
        todas_las_ofertas = ofertas_otc(ofertas.ARCHIVO.stat().st_mtime if ofertas.ARCHIVO.exists() else 0,
                                        precios.ARCHIVO.stat().st_mtime if precios.ARCHIVO.exists() else 0,
                                        ofertas.ARCHIVO_MES.stat().st_mtime if ofertas.ARCHIVO_MES.exists() else 0,
                                        proveedores.ARCHIVO.stat().st_mtime if proveedores.ARCHIVO.exists() else 0,
                                        consultas.hoy_argentina())
        # Pedido de Edu (1/12): al cargar las ofertas del mes, las vencidas no se muestran en ningún lado.
        lista_ofertas = [o for o in todas_las_ofertas if o.vigencia(hoy) != "vencida"]
        items_cajones = mapa_de_cajones(cajones.ARCHIVO.stat().st_mtime if cajones.ARCHIVO.exists() else 0)
        productos = catalogo_de_productos(catalogo.ARCHIVO.stat().st_mtime if catalogo.ARCHIVO.exists() else 0)

        # Arriba: el buscador ("ayudante", sin IA). Debajo: escanear el código del producto.
        # Encabezado con el ayudante: la cruz pixelada con ojitos (el ícono de la app), más grande y amigable.
        avatar = (f'<img src="data:image/png;base64,{en_base64(ICONO_APP)}" alt="" style="height:3rem; width:3rem; '
                  f'image-rendering:pixelated; background:#f4f7e1; border-radius:50%; padding:.3rem;">') if ICONO_APP.exists() else "🤖"
        # Encabezado: título a la izquierda y la ayuda chiquita (❓) arriba a la derecha (pedido de Edu).
        with st.container(key="encabezado_asistente"):
            col_tit, col_ayuda = st.columns([8, 1])
            col_tit.markdown(
                f'<div style="display:flex; align-items:center; gap:.7rem; margin-bottom:.2rem;">{avatar}'
                f'<div><div style="font-size:1.2rem; font-weight:700; line-height:1.2;">{TITULO_AYUDANTE}</div>'
                f'<div class="asist-sub" style="font-size:1rem; color:#6b6b6b;">Consultas rápidas y ayuda de la app</div></div></div>',
                unsafe_allow_html=True,
            )
            with col_ayuda.popover("❓", help="¿Cómo se usa?"):
                st.markdown("**¿Cómo se usa?**")
                st.caption("Escribí una palabra o el número del código y tocá 🔎 o Enter (ej.: OSDE, Galeno, Tafirol, ibuprofeno, Ctrl+V, "
                           "quién trabaja hoy). Con 🎤 lo dictás. Con 📷 sacás una foto del producto o de su código de barras y lo busca solo. "
                           "Para los cajones sirve aunque esté mal escrito.")
                st.caption("Se busca por nombre del producto. Para buscar por droga poné * adelante (ej.: *ibuprofeno), como en Zafiro.")
        # Buscador: se escribe y se busca con Enter o con el botón 🔎. El 🎤 (si el navegador lo permite)
        # dicta la búsqueda por voz. Va en un formulario para que busque solo al confirmar.
        st.markdown(ESTILO_BUSCADOR, unsafe_allow_html=True)
        st.markdown(f"<style>{ESTILO_LIMPIAR}</style>", unsafe_allow_html=True)
        # Lo que se busca se guarda aparte ("consulta_activa"), así la caja se puede vaciar cuando encontró algo
        # y los resultados siguen a la vista. Si no encontró nada, el texto queda en la caja para corregirlo (pedido de Edu).
        if "consulta_sugerida" in st.session_state:  # tocó una sugerencia ("¿Quisiste decir…?")
            st.session_state["consulta_txt"] = st.session_state["consulta_activa"] = st.session_state.pop("consulta_sugerida")
        pregunta = zafiro.id_escrito(st.session_state.get("consulta_activa", ""))  # "id 46942" (Edu, 23/12/2026)
        if EQUIPO_PUBLICO:  # Precios Equipo Mitre: mientras se usa el Asistente, el escáner de arriba se pliega 1 minuto
            _uso = (pregunta.strip(), st.session_state.get("consulta_cat"))
            _antes = st.session_state.get("_eq_uso")
            if _uso != _antes:
                st.session_state["_eq_uso"] = _uso
                st.session_state["_eq_asist_hasta"] = (time.time() + seccion_precios.SEGUNDOS_EQUIPO_ASISTENTE
                                                       if any(_uso) else 0)
                if any(_uso) or (_antes and any(_antes)):
                    st.rerun()  # el escáner de arriba ya se dibujó: una pasada más para que se pliegue (ya no se actualiza solo)
        desde_caja, borrar_caja = bool(pregunta.strip()), False
        st.session_state.setdefault("ronda_foto_consulta", 0)
        with st.container(key="fila_buscar"):
            col_form, col_foto = st.columns([7, 1])
            with col_form:
                lugar_caja = st.empty()  # la caja se dibuja acá, al final, cuando ya se sabe si encontró algo
            # 📷 Consultar con foto: código de barras (exacto) o, si no se ve, el nombre impreso en el envase (OCR).
            with col_foto, st.container(key="foto_consulta"):
                foto_consulta_archivo = st.file_uploader(
                    "Consultar con foto", type=TIPOS_FOTO, label_visibility="collapsed",
                    key=f"foto_consulta_{st.session_state['ronda_foto_consulta']}",
                )
        lugar_buscado = st.empty()  # "Resultados de: …" debajo de la fila del buscador
        lugar_nombre = st.empty()  # dato oculto con el nombre del producto para la animación de "buscando" (30/12/2026)
        if pregunta.strip():
            lugar_nombre.markdown(busqueda_animada.marca_nombre(pregunta), unsafe_allow_html=True)
        # 🧹 Limpiar búsqueda (escondido): lo toca la ✕ de la caja cuando hay algo a la vista.
        hay_algo = bool(pregunta.strip() or st.session_state.get("consulta_txt", "").strip()
                        or st.session_state.get("consulta_cat") or foto_consulta_archivo is not None
                        or st.session_state.get(f"foto_codigo_{st.session_state.get('ronda_codigo', 0)}") is not None)
        if hay_algo:
            st.button("🧹 Limpiar búsqueda", key="btn_limpiar_busqueda", on_click=limpiar_busqueda)
        components.html(SCRIPT_CAJA.replace("__NOMBRES__", json.dumps(nombres_para_autocompletar(
            lista_ofertas, items_cajones, productos, todos_los_vademecum(),
            f"{len(lista_ofertas)}-{len(items_cajones)}-{len(productos)}"), ensure_ascii=False)), height=0)
        if foto_consulta_archivo is not None:
            with st.spinner("Leyendo la foto..."):
                try:
                    img_consulta = abrir(foto_consulta_archivo)
                    codigos_foto = leer_codigos_de_producto(img_consulta)
                except Exception:
                    img_consulta, codigos_foto = None, []
                palabras_foto = []
                if img_consulta is not None and not any(ofertas.por_codigo(lista_ofertas, c) for c in codigos_foto):
                    try:
                        from lector.imagen import leer_texto
                        clave_vocab = f"{len(lista_ofertas)}-{len(items_cajones)}-{len(productos)}"
                        conocidas = vocabulario_de_productos(lista_ofertas, items_cajones, productos,
                                                             todos_los_vademecum(), clave_vocab)
                        palabras_foto = foto_consulta.producto_en_la_foto(leer_texto(img_consulta, rapido=True), conocidas)
                    except Exception:
                        palabras_foto = []
            c_ver, c_limpiar = st.columns([3, 1], vertical_alignment="center")
            if img_consulta is not None:
                c_ver.image(img_consulta, width=90)
            if c_limpiar.button("🧹", key="limpiar_foto_consulta", help="Sacar la foto"):
                st.session_state["ronda_foto_consulta"] += 1
                st.rerun()
            if palabras_foto:
                st.caption(f"📷 En la foto leí: **{palabras_foto[0].upper()}**"
                           + (f" (también: {', '.join(p.upper() for p in palabras_foto[1:])})" if len(palabras_foto) > 1 else ""))
                pregunta, desde_caja = palabras_foto[0], False
            elif codigos_foto:
                for codigo in codigos_foto:
                    mostrar_reglas(codigo)
                    responder_codigo(codigo, base, lista_ofertas, hoy)
                pregunta, desde_caja = "", False
            else:
                st.warning("📷 No pude leer el producto en la foto. Probá de más cerca, con buena luz, "
                           "enfocando el nombre o el código de barras, o escribilo en el buscador.")
                pregunta, desde_caja = "", False

        # Escaneo apagado hasta tener los códigos cargados. Para activarlo: en Secrets, escaneo_activo = true
        if ESCANEO_ACTIVO:
            # Lector de código de barras: foto del producto -> oferta, precio o dato cargado.
            st.session_state.setdefault("ronda_codigo", 0)
            # Un solo botón grande que abre la cámara (sin el "Upload" ni el texto de Streamlit).
            with st.container(key="escanear"):
                foto_codigo = st.file_uploader(
                    "Escanear código o producto", type=TIPOS_FOTO, key=f"foto_codigo_{st.session_state['ronda_codigo']}",
                    label_visibility="collapsed",
                )
            if foto_codigo is not None:
                try:
                    codigos = leer_codigos_de_producto(abrir(foto_codigo))
                except Exception:
                    codigos = []
                if not codigos:
                    st.warning("No se pudo leer el código de barras. Sacá la foto de cerca, derecha y con buena luz, "
                               "o escribí el número en el buscador.")
                for codigo in codigos:
                    responder_codigo(codigo, base, lista_ofertas, hoy)
                if st.button("🧹 Limpiar foto", key="limpiar_codigo"):
                    st.session_state["ronda_codigo"] += 1
                    st.rerun()

        st.markdown(
            "<style>.st-key-categorias [data-testid='stButtonGroup'] button p { font-size:1rem !important; }"
            ".st-key-categorias [data-testid='stButtonGroup'] button { min-height: 2.2rem; padding: .3rem .5rem !important; }"
            # El de psicotrópicos (último) ocupa todo el ancho, así se lee el nombre entero.
            ".st-key-categorias [data-testid='stButtonGroup'] [role='radiogroup'] > :last-child { grid-column: 1 / -1; }</style>",
            unsafe_allow_html=True,
        )
        # 7/12/2026 (Edu): todas las herramientas en una sola grilla adentro de Accesos rápidos; se sacaron
        # Más buscados y Buscados que no se encontraron. El título es fijo (si cambia, en el celular se traba).
        with st.expander("📌 Accesos rápidos", key="accesos_y_buscados"):
            grilla_de_accesos(herramientas_de_accesos(bool(lista_ofertas), bool(items_cajones)))
            with st.container(key="contactos"), st.popover("📇 Contactos", width="stretch"):  # Edu, 19/12/2026
                import contactos_ui
                contactos_ui.mostrar(secretos(), (f'<img src="data:image/png;base64,{en_base64(ICONO)}" alt="" style="height:1.6rem; width:1.6rem;">'
                                                  if ICONO.exists() else ""))
            titulo_con_ayuda("🗣️ **Pedile al Asistente informes o abrir un botón**",  # frases de este perfil (7/12/2026)
                             pedidos_asistente.texto_de_ayuda(ve), "pedidos")
        categoria = st.session_state.get("consulta_cat")
        aviso_de_atajo()
        necesidad_pedida = necesidades.detectar(pregunta) if pregunta.strip() else None
        por_droga_de_respaldo = False if necesidad_pedida else decidir_busqueda_por_droga(pregunta, lista_ofertas, productos)
        if necesidad_pedida:
            mostrar_por_necesidad(necesidad_pedida)
        if por_droga_de_respaldo:
            st.caption("💡 " + AVISO_POR_DROGA)
        if pregunta.strip() and responder_pedido(pregunta):
            pregunta, borrar_caja = "", True  # era un pedido de informe: no se busca como producto
        if pregunta.strip() and matriculas.es_consulta(pregunta) and matriculas.ARCHIVO.exists():
            # "matricula 2911" o "dr abalos": médicos de la provincia (para verificar la receta).
            medicos = matriculas.buscar(lista_de_medicos(matriculas.ARCHIVO.stat().st_mtime), pregunta)
            if medicos:
                # Respuesta principal grande (pedido de Edu, 2/12/2026); la lista queda abajo como detalle.
                if len(medicos) == 1:
                    m0 = medicos[0]
                    st.markdown(respuesta.cartel(
                        "si", f"👨‍⚕️ {respuesta.esc(m0.nombre)} · Matrícula {respuesta.esc(str(m0.matricula))}",
                        {"Sí": "✅ Tiene convenio ISSPSE (descuento extra).",
                         "Probable": "🟡 Convenio ISSPSE probable: confirmá con \"dni\" y su número."}.get(m0.isspse, "")),
                        unsafe_allow_html=True)
                else:
                    st.markdown(respuesta.cartel("si", f"👨‍⚕️ Encontré {len(medicos)} médicos",
                                                 "Están abajo, con su matrícula."), unsafe_allow_html=True)
                marca = {"Sí": " · ✅ **Convenio ISSPSE** (descuento extra)",
                         "Probable": " · 🟡 Convenio ISSPSE probable: confirmá con \"dni\" y su número"}
                st.markdown("\n".join(f"- 👨‍⚕️ **{m.nombre}** · Matrícula **{m.matricula}**{marca.get(m.isspse, '')}"
                                       for m in medicos))
                if any(m.isspse for m in medicos):
                    st.warning(AVISO_ISSPSE)
                st.caption("Si no dice convenio, igual puede estar con el nombre escrito distinto: "
                           "confirmalo escribiendo \"isspse\" y su DNI.")
                borrar_caja = True
            else:
                st.markdown(respuesta.cartel("no", "❌ No encontré ese médico o matrícula",
                                             "No figura en el listado de médicos de la provincia cargado en la app."),
                            unsafe_allow_html=True)
            pregunta = ""
        if pregunta.strip():
            mostrar_venta_libre(pregunta)  # venta libre: va primero, antes de cualquier cartel de cobertura
        dni_med = padron.dni_con_medicamento(pregunta) if pregunta.strip() else None
        dni = dni_med[0] if dni_med else (padron.dni_de_la_pregunta(pregunta) if pregunta.strip() else None)
        if dni:
            # "25333620", "dni ..." o "issp ...": en qué listas figura (OSDOP, ISSPSE...) (sin nombre ni enfermedad).
            datos_padron, clave = padron.leer(), clave_del_padron()
            if not datos_padron:
                st.info("🪪 Los padrones (OSDOP, ISSPSE) todavía no están cargados.")
            elif not clave:
                # 4/12/2026: en la nube decía "no están cargados" cuando lo que faltaba era la clave en Secrets.
                st.error("🔑 Falta la clave del padrón en Secrets: agregá el renglón padron_clave = \"...\" "
                         "arriba de todo en Streamlit → Settings → Secrets.")
            else:
                otra_clave = padron.listas_con_otra_clave(datos_padron, clave)
                if otra_clave:
                    # Si la clave de Secrets no es la misma con la que se armó el archivo, nada coincide:
                    # mejor avisarlo que responder "no figura" (pasó con ISSPSE, 30/11/2026).
                    st.error(f"🔑 La clave del padrón (padron_clave en Secrets) no coincide con la de: {', '.join(otra_clave)}. "
                             "Hasta corregirla, el resultado de esas listas no es confiable.")
                listas = padron.consultar(datos_padron, dni, clave)
                cartel_de_dni(dni, listas, datos_padron)
                if dni_med:
                    cartel_dni_y_medicamento(dni, dni_med[1], listas)
            pregunta, borrar_caja = "", True  # no buscar el número en el resto de la base
        cargadas = vademecum.fuentes()  # {"vale": ("Vale Salud", ruta)}
        cobertura = (consultas.medicamento_de_cobertura(pregunta, {k: (k,) for k in cargadas})
                     if pregunta.strip() else None)
        if not cobertura and pregunta.strip():
            # "factor ae vale salud" (sin la palabra cobertura): solo si el producto figura en el vademécum.
            posible = consultas.medicamento_de_cobertura(pregunta, {k: (k,) for k in cargadas}, con_fuente=True)
            if posible and ("pami" in posible[1]
                            or any(vademecum.buscar([c for _, c in todos_los_vademecum()], posible[0]))
                            # "buscapina vale salud": aunque no esté, se contesta "Vale Salud NO lo cubre"
                            # (pedido de Edu, 2/12). Salvo que pregunte por el trámite ("vale salud imprime").
                            or (any(k in cargadas for k in posible[1]) and len(posible[0]) >= 3
                                and not respuesta.es_de_tramite(posible[0]))):
                cobertura = posible  # "montelukast pami" también (PAMI se consulta en AlfaBeta)
        # Cómo pide la gente: "leche para bebé de 1 año" (Edu, 29/12/2026). Lista fija revisada, sin IA.
        frase_pedida = frases.interpretar(pregunta) if pregunta.strip() else None
        if frase_pedida and frase_pedida.activa and frase_pedida.busca:
            if frase_pedida.tipo == "sintoma":
                mostrar_sintoma(frase_pedida)
                pregunta, borrar_caja = "", True
            else:
                st.caption(f"🔎 Busqué «{frase_pedida.busca}» para «{pregunta.strip()}».")
                pregunta = frase_pedida.busca
        pregunta_completa = pregunta  # antes de que "cobertura" la reemplace por el medicamento
        avisos_labs: list = []  # laboratorios de lo hallado, para los avisos de abajo
        obra_nombrada = None
        if not cobertura and pregunta.strip():
            # "bramed trabaja en sucursal bolivia": qué sucursales trabajan cada obra social (pedido de Edu, 2/12).
            suc = respuesta.pregunta_de_sucursal(pregunta, obras_por_sucursal(
                respuesta.SUCURSALES_CSV.stat().st_mtime if respuesta.SUCURSALES_CSV.exists() else 0),
                obras_de_la_mitre(respuesta.BASE.stat().st_mtime if respuesta.BASE.exists() else 0))
            if suc:
                cartel_de_sucursal(suc)
                pregunta, borrar_caja = "", True
        if not cobertura and pregunta.strip():
            # "sertal osde" o "galeno": obra social de la tabla 4.1 sin vademécum cargado.
            obra_nombrada = respuesta.obra_en_la_pregunta(pregunta, obras_de_la_mitre(
                respuesta.BASE.stat().st_mtime if respuesta.BASE.exists() else 0))
        precio_de = None
        if not cobertura and pregunta.strip():
            # "precio montelukast" / "montelukast alfabeta": precios de AlfaBeta con PAMI AF.
            palabras_q = pregunta.split()
            if any(consultas.normalizar(w) in PALABRAS_ALFABETA for w in palabras_q):
                precio_de = " ".join(w for w in palabras_q if consultas.normalizar(w) not in PALABRAS_ALFABETA
                                     and consultas.normalizar(w) not in ("de", "del", "en")).strip() or None
        if precio_de:
            mostrar_alfabeta(precio_de)
            pregunta = precio_de
        if cobertura:
            # "clinal cobertura": tabla obra social -> % con todos los vademécums cargados.
            # "clinal cobertura vale": solo Vale Salud.
            medicamento, elegidas = cobertura
            pares = []
            for clave in elegidas:
                if clave in cargadas:
                    nombre, ruta = cargadas[clave]
                    v = respuesta.cobertura(vademecum_cargado(str(ruta), ruta.stat().st_mtime), medicamento,
                                            limite=TOPE_VARIANTES)
                    cartel_de_cobertura(nombre, medicamento, v)
                    pares += [(nombre, c) for c in v.filas]
            otras_sin_archivo = [k for k in elegidas if k not in cargadas and k != "pami"]  # PAMI: cartel con AlfaBeta
            if otras_sin_archivo and len(elegidas) == 1:
                nombre_otra = {"pami": "PAMI", "osdop": "OSDOP"}.get(otras_sin_archivo[0], otras_sin_archivo[0].upper())
                st.markdown(respuesta.cartel(
                    "info", f"🟡 {nombre_otra}: no hay vademécum cargado",
                    "Confirmá la cobertura en Zafiro al validar."), unsafe_allow_html=True)
            if pares:
                st.markdown(f"<small>🩺 Detalle de la cobertura de {respuesta.esc(medicamento)}</small>", unsafe_allow_html=True)
            pares = filtros_de_variantes(pares, f"cob_{consultas.normalizar(medicamento)}")
            filas = [{"Obra social": nombre, "Cobertura": c.porcentaje, "Producto": c.producto,
                      "Laboratorio": c.laboratorio, "Droga": c.droga, "Marca": c.marca} for nombre, c in pares]
            if filas:
                import pandas as pd

                tabla_cob = pd.DataFrame([{k: v for k, v in f.items() if k != "Marca"} for f in filas[:MOSTRAR_COBERTURA]])
                # La cobertura en verde, para que se distinga del resto (pedido de Edu).
                st.dataframe(tabla_cob.style.map(lambda _: "color: #1e7b34; font-weight: 700; background-color: #e6f4ea",
                                                 subset=["Cobertura"]),
                             hide_index=True, use_container_width=True)
                if len(filas) > MOSTRAR_COBERTURA:
                    st.caption(f"Y {len(filas) - MOSTRAR_COBERTURA} más: tocá 🔎 Filtrar, arriba, para achicar la lista.")
            hay_alfabeta = (mostrar_alfabeta(medicamento, con_cartel=True)
                            if "pami" in elegidas and "pami" not in cargadas else False)
            if not filas and not hay_alfabeta:
                sugerir(medicamento, " cobertura" + "".join(f" {k}" for k in elegidas if len(elegidas) == 1), "cobertura")
            if "pami" in elegidas and "pami" not in cargadas:
                # Alfabeta tiene una página por marca comercial (alfabeta.net/precio/bronax-cb.html).
                # Si se buscó por droga ("ibuprofeno"), se arman los links con las marcas del vademécum.
                marcas = []
                for _, c in todos_los_vademecum():
                    if vademecum.buscar([c], medicamento):
                        m = vademecum.marca_corta(c)  # la página de Alfabeta es por marca, sin la dosis
                        if m and m not in marcas:
                            marcas.append(m)
                if not marcas:  # "tafirol 1g" -> "tafirol": Alfabeta no tiene página con la dosis
                    marcas = [vademecum.marca_corta(vademecum.Cobertura(medicamento, "", "", ""))]
                for m in marcas[:4]:
                    s_m = "-".join(re.findall(r"[a-z0-9]+", consultas.normalizar(m)))
                    st.link_button(f"PAMI (Alfabeta): {m.upper()}", f"https://www.alfabeta.net/precio/{s_m}.html",
                                   use_container_width=True)
                if not hay_alfabeta:
                    st.caption("PAMI no tiene archivo cargado: se consulta en Alfabeta. Si no encuentra el producto, "
                               "buscalo en [alfabeta.net](https://www.alfabeta.net/).")
            if "osdop" in elegidas and "osdop" not in cargadas:
                st.caption("OSDOP: no hay vademécum cargado, solo el padrón (escribí \"dni\" y el número para ver si figura).")
            if "vale" in elegidas and "vale" not in cargadas:
                st.link_button("Vale Salud (vademécum)", "https://valesalud.ar/vademecum.html", use_container_width=True)
            pregunta = medicamento  # además, lo que haya del producto (ofertas, cajón, catálogo)
        de_la_obra = []  # instructivos que se pidieron por algo más que el nombre de la obra social ("iosep insulina")
        if obra_nombrada:
            de_la_obra = instructivo_obra.especificos(obra_nombrada[0], instructivos_cargados(
                instructivos.ARCHIVO.stat().st_mtime if instructivos.ARCHIVO.exists() else 0), pregunta, hoy)
            pregunta = cartel_de_obra_social(*obra_nombrada, excluir={i.titulo for i in de_la_obra}) or pregunta
        if pregunta.strip():
            borrar_caja = True  # se vuelve False más abajo si no encontró nada
            de_bonos = mostrar_bonos(pregunta, hoy)  # el código del bono va primero (pedido de Edu)
            labs = [o.laboratorio for o in ofertas.buscar(lista_ofertas, pregunta)]
            labs += [c.laboratorio for _, c in todos_los_vademecum() if vademecum.buscar([c], pregunta)]
            avisos_labs = labs
            # Los avisos que advierten algo antes de vender siguen a la vista; el descuento del laboratorio y el código de
            # Zafiro van plegados abajo (Edu, 29/12/2026).
            hubo_regla = mostrar_reglas(pregunta, labs, descuentos=False) or bool(reglas_del_producto(pregunta, labs))
            r = consultas.buscar(base, pregunta, hoy)
            if r["salud"]:
                st.warning(f"👩‍⚕️ {consultas.SALUD}")
            else:
                # Instructivos paso a paso (consultas/Instructivos_Zafiro.md): "megalabs" -> cómo se carga el bono.
                _cargados = instructivos_cargados(
                    instructivos.ARCHIVO.stat().st_mtime if instructivos.ARCHIVO.exists() else 0)
                de_instructivos = instructivos.buscar(_cargados, pregunta, hoy)
                if pregunta_completa != pregunta:  # "iosep insulinas" también busca con la frase entera
                    _ya = {i.titulo for i in de_instructivos}
                    de_instructivos += [i for i in instructivos.buscar(_cargados, pregunta_completa, hoy) if i.titulo not in _ya]
                if obra_nombrada and instructivo_obra.aplica(*obra_nombrada):
                    # Ya están en el desplegable de la obra social: no se repiten como tarjeta.
                    en_desplegable = {i.titulo for i in instructivo_obra.propios(obra_nombrada[0], instructivos_cargados(
                        instructivos.ARCHIVO.stat().st_mtime if instructivos.ARCHIVO.exists() else 0))}
                    de_instructivos = [i for i in de_instructivos if i.titulo not in en_desplegable or i.titulo in {x.titulo for x in de_la_obra}]
                de_instructivos = afinar_instructivos(pregunta, de_instructivos)
                for ins in de_instructivos:
                    with st.container(border=True):
                        st.markdown(f"**📋 Instructivo: {ins.titulo}**" + (f"  \n<small>{ins.estado}</small>" if ins.estado else ""),
                                    unsafe_allow_html=True)
                        if ins.aviso(hoy):
                            st.markdown(ins.aviso(hoy))
                        mostrar_texto_instructivo(ins)
                encontradas = ofertas.buscar(lista_ofertas, pregunta)
                en_cajon = cajones.buscar(items_cajones, pregunta)
                if en_cajon:
                    # Ofertas del mismo producto que está en el cajón (sin repetir las ya encontradas).
                    ids = {o.codigo for o in encontradas}
                    for it in en_cajon:
                        for o in cajones.ofertas_del_item(it, lista_ofertas, hoy, pregunta):
                            if o.codigo not in ids:
                                encontradas.append(o)
                                ids.add(o.codigo)
                del_catalogo = catalogo.buscar(productos, pregunta)
                # Cada producto sale UNA vez, venga de la lista que venga (Edu, 29/12/2026): los datos de la tarjeta de
                # catálogo (marca, categoría) pasan a la tarjeta de la oferta o de Zafiro con el mismo ID.
                st.session_state["catalogo_por_sku"] = {p.sku.lstrip("0"): p for p in del_catalogo if p.sku}
                st.session_state["skus_mostrados"] = set()
                st.session_state["afinar_elegidas"] = {}
                if not cobertura and pregunta.strip() and not re.fullmatch(r"\s*\d{6,14}\s*", pregunta):
                    encontradas = afinar_resultados(pregunta, encontradas)  # códigos de barras: sin preguntas
                if not cobertura:
                    # Respuesta principal del producto: ofertas o, si no, la página web (pedido de Edu, 2/12/2026).
                    if not necesidad_pedida:  # buscar por necesidad: ya salió el recuadro de sugerencias, sin el cartel de "no está en las ofertas"
                        cartel_de_producto(pregunta, encontradas, en_cajon, del_catalogo)
                    # Medicamento: todo lo cargado en una sola respuesta, con un resumen arriba (pedido de Edu, 27/11/2026).
                    if encontradas or en_cajon:
                        resumen_del_producto(pregunta, encontradas, en_cajon)
                if en_cajon:
                    mostrar_cajones(en_cajon)
                if r["hoy"]:
                    mostrar_horario_de_hoy(base, hoy)
                if r["sin_horario"]:
                    st.info(f"🕒 {consultas.SIN_HORARIO}")
                if encontradas:
                    st.markdown("<small>Ofertas</small>", unsafe_allow_html=True)
                    if en_cajon:
                        st.caption(f"🏷️ Hay ofertas de este producto: {cajones.VERIFICAR}.")
                    mostrar_ofertas(encontradas, hoy)
                parecidas = ofertas.parecidas(lista_ofertas, pregunta) if not cobertura else []
                if parecidas:  # mismo nombre y otro número ("vital 3" -> "vital 4"): aparte, plegado (Edu, 29/12/2026)
                    if st.toggle(f"👀 También puede interesarte ({len(parecidas)} parecidas)",
                                 key="parecidas_" + re.sub(r"\W+", "_", consultas.normalizar(pregunta))[:40]):
                        mostrar_ofertas(parecidas, hoy)
                for titulo, texto in r["datos"]:
                    st.markdown(f"<small>{titulo}</small>", unsafe_allow_html=True)
                    st.markdown(texto)
                    st.divider()
                de_ayuda = [] if necesidad_pedida else ayuda.buscar(pregunta)
                for q, resp in de_ayuda:
                    st.markdown(f"<small>Ayuda de la app</small>", unsafe_allow_html=True)
                    st.markdown(f"**{q}**  \n{resp}")
                    st.divider()
                en_vademecum = fichas_de_vademecum(pregunta) if not cobertura else (bool(filas) or hay_alfabeta)
                # Zafiro (y los artículos cargados a mano) primero: coinciden con todas las palabras y traen el precio
                # (Edu, 12/12/2026: "ibuprofeno 600 gen" lo mostraba al final).
                de_zafiro = mostrar_de_zafiro(pregunta, {o.codigo.lstrip("0") for o in encontradas if o.codigo}) \
                    if not cobertura else False
                del_catalogo_todo = del_catalogo
                vistos = st.session_state.get("skus_mostrados", set())
                del_catalogo = [p for p in del_catalogo if p.sku.lstrip("0") not in vistos]
                elegidas_cat = st.session_state.get("afinar_elegidas") or {}
                if any(elegidas_cat.values()):  # también respeta lo tocado en "contame un poco más"
                    del_catalogo = afinar.aplicar(del_catalogo, lambda p: afinar.Item(p.nombre, p.marca, False), elegidas_cat)
                if del_catalogo:
                    mostrar_catalogo(del_catalogo, lista_ofertas)
                # Lo que tiene la página web y no salió arriba (pedido de Edu, 29/11: "Bengue" daba 1 de 4).
                ya = {x.lstrip("0") for x in [p.sku for p in del_catalogo_todo[:10]] + [o.id for o in encontradas] if x}
                de_la_web = mostrar_de_la_web(pregunta, ya) if not cobertura else False
                if not (de_zafiro or r["datos"] or r["hoy"] or r["sin_horario"] or encontradas or en_cajon or del_catalogo_todo or de_ayuda
                        or en_vademecum or de_la_web or de_instructivos or de_bonos
                        or (obra_nombrada and instructivo_obra.aplica(*obra_nombrada))):  # la obra social sola ya se contestó con su cartel
                    borrar_caja = False  # no encontró: el texto queda en la caja para corregirlo
                    if re.fullmatch(r"\s*\d{8,14}\s*", pregunta):
                        st.info(f"🔎 {ofertas.NO_CARGADO}")
                        with st.expander("➕ Agregar este artículo a mano"):
                            seccion_precios.formulario_agregar("asistente", pregunta.strip())
                    elif len(pregunta.strip()) >= 2 and not hubo_regla and not necesidad_pedida:
                        # Leyenda corta "Artículo no encontrado" (pedido de Edu, 26/11), sugerencias y la página web.
                        st.info(f"🔍 **Artículo no encontrado:** «{pregunta.strip()}». Probá con otra palabra o revisá cómo está escrito.")
                        corregida = zafiro.corregir(pregunta)  # errores de tipeo (Edu, 29/12/2026)
                        if corregida:
                            st.caption("¿Quisiste decir…?")
                            if st.button(corregida, key=f"corregida_{corregida}", type="primary"):
                                st.session_state["consulta_sugerida"] = corregida
                                st.session_state["anotar_busqueda"] = True
                                st.rerun()
                        if not cobertura:  # en cobertura ya se sugirió arriba
                            sugerir(pregunta)
                        st.markdown(f"🌐 [Buscarlo en la página web de La Esquina]({miniaturas.link_de_busqueda(pregunta)})")
        elif categoria == AYUDA_ETIQUETA:
            st.markdown(ayuda.AYUDA)
        elif categoria == CONTROLADOS_ETIQUETA:
            st.markdown("**Medicamentos con control especial del Estado (ANMAT)**")
            st.error("🚫 **No se traen de otra sucursal** para completar la receta o la venta. Si no hay stock, "
                     "enviá al paciente/cliente a la **sucursal más cercana con stock**.")
            st.warning("💊 **Lotoquis:** además, **no se puede pedir por droguería**.")
            tabla_con_buscador(tabla_de_vista("💊 Psicotrópicos"), "Psicotropicos")  # con buscador (7/12/2026)
            ayuda_oculta("Ante cualquier duda con la receta, consultá con la farmacéutica.")
        elif categoria == DESCUENTOS_ETIQUETA:
            st.markdown(resumen_descuentos.texto(hoy, resumen_descuentos._mtime(consultas.ARCHIVO),
                                                 resumen_descuentos._mtime(proveedores.ARCHIVO),
                                                 resumen_descuentos._mtime(ofertas.ARCHIVO_MES)))
        elif categoria in VISTAS_ASISTENTE:
            mostrar_vista(categoria)
        elif categoria == CATALOGO_ETIQUETA:
            st.markdown(f"**{len(productos)} productos** en el catálogo. Buscá por nombre, marca o categoría arriba.")
            st.markdown("\n".join(f"- {c}: {n}" for c, n in catalogo.categorias(productos).most_common()))
        elif categoria == CAJONES_ETIQUETA:  # con el buscador de las vistas generales (Edu, 7/12/2026)
            import pandas as pd

            tabla_con_buscador(pd.DataFrame([{"Cajón": it.cajon, "Producto": it.nombre + (" ⚠️" if it.a_confirmar else "")}
                                             for it in items_cajones]), "Cajones", ejemplo="ibuprofeno")
            ayuda_oculta("⚠️ = nombre a confirmar (revisar la caja).")
        elif categoria == OFERTAS_ETIQUETA:
            # Todas las ofertas juntas: promos de la semana (tarjetas, bancos, laboratorios) y productos.
            # Una tarjeta por promo (se lee mejor en el celular que la tabla). Las vencidas no se muestran.
            promos = [d for d in base.datos if d.seccion == "7" and d.titulo == "Promociones vigentes"
                      and not d.texto.startswith("Fecha de referencia")]
            if promos:
                st.markdown("**🎉 Promociones de la semana** (tarjetas, bancos y laboratorios)")
                for d in promos:
                    if consultas._promo_vencida(d, hoy):
                        continue
                    with st.container(border=True):
                        st.markdown(consultas.con_aviso(d, hoy))
                st.markdown("**💊 Productos en oferta**")
            st.markdown(f"**{len(lista_ofertas)} productos en oferta** · sin precio cargado: "
                        f"{sum(1 for o in lista_ofertas if o.paga_el_cliente() is None)}")
            if len(lista_ofertas) < len(todas_las_ofertas):
                st.caption(f"No se muestran {len(todas_las_ofertas) - len(lista_ofertas)} ofertas que ya vencieron.")
            st.dataframe(
                [{
                    "Producto": f"{o.producto} {o.presentacion}".strip(),
                    "Oferta": o.texto_oferta(),
                    "Hasta": (o.hasta.strftime("%d/%m/%Y") if o.hasta else "—") + ("" if o.vigencia(hoy) == "vigente" else f" ({o.vigencia(hoy)})"),
                    "Paga el cliente": ofertas.pesos(o.paga_el_cliente()) if o.paga_el_cliente() is not None else ofertas.SIN_PRECIO,
                    "Código": o.codigo,
                } for o in lista_ofertas],
                hide_index=True, use_container_width=True,
            )
        elif categoria:
            seccion = next(s for s in base.secciones if s.etiqueta == categoria)
            if seccion.numero == "2":
                mostrar_horario_de_hoy(base, hoy)
            contenido = consultas.marcar_promos(seccion.contenido, hoy)
            if seccion.numero == "2" and not consultas.horario_vigente(base, hoy):
                # Fuera del período cargado solo se muestran las reglas fijas (2.2).
                contenido = contenido[contenido.find("### 2.2"):] if "### 2.2" in contenido else ""
            st.markdown(contenido)

        if pregunta.strip():
            mostrar_avisos_del_producto(pregunta, avisos_labs)

        if pregunta.strip() and (_url_google := buscar_google.url(pregunta)):
            # Edu, 31/12/2026: abre la búsqueda de Google en otra ventana; nunca con DNI, afiliados ni números sueltos.
            st.link_button("🔍 Buscar en Google (se abre en otra ventana)", _url_google, key="buscar_en_google")

        if st.session_state.pop("anotar_busqueda", False) and desde_caja:
            anotar_busqueda(pregunta, usuario["nombre"] if usuario else "", borrar_caja)

        # La caja de búsqueda (arriba, en su lugar): vacía si encontró algo; con el texto si no encontró, para corregirlo.
        if desde_caja and borrar_caja:
            st.session_state["consulta_txt"] = ""
        with lugar_caja.container(key="buscador"):
            with st.form("form_buscar", border=False):
                col_txt, col_btn = st.columns([6, 1])
                col_txt.text_input("Buscar", key="consulta_txt", label_visibility="collapsed", placeholder="Buscar...")
                col_btn.form_submit_button("🔎", key="btn_buscar", use_container_width=True, help="Buscar",
                                           on_click=nueva_busqueda)
        components.html(SCRIPT_PEGAR, height=0)
        components.html(busqueda_animada.script_html(), height=0)  # borra lo anterior y anima mientras busca (30/12/2026)
        lugar_nombre.empty()
        if desde_caja and borrar_caja:
            # Pedido de Edu (5/12): un ícono claro al lado de "Resultados de" que borra todo de una.
            with lugar_buscado.container(key="fila_resultados"):
                c_res, c_limp = st.columns([5, 2], vertical_alignment="center")
                c_res.caption(f"🔎 Resultados de: **{st.session_state.get('consulta_activa', '').strip()}**")
                c_limp.button(ETIQUETA_LIMPIAR, key="btn_limpiar_visible", on_click=limpiar_busqueda,
                              help="Borrar la búsqueda y los resultados")

# Soporte: abre el sistema de tickets del Área TI en otra pestaña, con el logo de I.T. AREA.
LOGO_TI = IMAGENES / "logo_ti.png"
URL_TICKETS = "https://area-t-i-tickets.vercel.app/"
# Del mismo tamaño que Reportes a Germán, con los colores de Área TI (pedido de Edu, 4/12/2026).
logo = (f'<img src="data:image/png;base64,{en_base64(LOGO_TI)}" alt="" style="height:2.1rem; width:2.1rem; flex:none;'
        f' border-radius:50%; box-shadow: 0 0 0 2px #22C55E;">' if LOGO_TI.exists() else "🛠️")


def ir_a_pagina(clave: str | None) -> None:
    """Abre esa sección como página (o el menú principal con None) y sube la pantalla al Asistente."""
    if clave == "modo_tablero" and novedades.sin_ver("modo_tablero"):  # la campanita lleva directo a la Experiencia de clientes
        st.session_state["tab_solapa"] = tablero.SOLAPA_EXPERIENCIA
    novedades.marcar_visto(clave)  # 🔔 se apaga la campanita de esa sección (Edu, 26/12/2026)
    st.session_state["menu_vez"] = st.session_state.get("menu_vez", 0) + 1  # los desplegables del ☰ vuelven plegados
    for otro in DESPLEGABLES:
        st.session_state[otro] = otro == clave
    if clave == "modo_precios":
        seccion_precios.olvidar_persona()
    elif clave == "modo_german":
        seccion_german.olvidar_persona()
    # Edu, 22/12/2026: al elegir una opción del ☰, el resultado de la búsqueda del Asistente se cierra solo (queda el buscador
    # arriba y la opción abajo). Si después busca estando dentro de la opción, el resultado se ve como siempre.
    limpiar_busqueda()
    st.session_state["_cerrar_menu"] = True  # en el celular, el menú se cierra solo al elegir (Edu, 19/12/2026)
    animacion.ir_a(f"desplegable_{clave}" if clave else "consultas")


def ir_a_reporte(tipo: str) -> None:
    """Abre Reportes a Germán con ese tipo de reporte ya elegido (desplegable del menú ☰, Edu, 19/12/2026).
    Edu, 27/12/2026: para el equipo, el chat flotante reemplaza esa pantalla; Germán ROC sigue con su bandeja."""
    if _reportes_por_chat():
        import chat_german
        chat_german._abrir()
        return
    ir_a_pagina("modo_german")
    st.session_state["pedido_tipo"] = tipo


def ir_a_herramienta(clave: str) -> None:
    """Abre Gestión de Precios directo en esa herramienta (desplegable del menú ☰, Edu, 19/12/2026)."""
    ir_a_pagina("modo_precios")
    seccion_precios._ir_a(clave)


# 18/12/2026 (Edu): menú ☰ (barra lateral) arriba a la izquierda, solo en el perfil Omar. Lleva a Gestión de Precios,
# Reportar a Germán, Equipo TI y las otras secciones; el inicio queda limpio (solo el Asistente). Cada sección
# también se puede abrir en otra ventana (la ficha hace que entre sola).
# Edu, 20/12/2026: un solo ícono por opción, igual en todos los menús ☰ (links y sesiones).
_ICONO_SECCION = {"modo_trazabilidad": IC["trazabilidad"], "modo_precios": IC["precios"], "modo_german": IC["german"],
                  "modo_entrada": IC["entrada"], "modo_tablero": IC["tablero"], "modo_experiencia": IC["experiencia"], "modo_marcaje": IC["marcaje"], "modo_organigrama": IC["organigrama"], "modo_perfil": IC["perfil"]}
if perfiles.yo(PERFIL) == "Germán":
    _ICONO_SECCION["modo_german"] = IC["entrada"]  # su Bandeja de Entrada


def _sin_emoji(texto: str) -> str:
    """Saca los emojis del principio del rótulo (queda el ícono de línea aparte)."""
    return re.sub(r"^[^\w●]+", "", texto).strip()


def _campanitas() -> None:
    """🔔 Calcula qué hay de nuevo en cada sección que ve esta persona (una lectura a Google por minuto para toda la app)."""
    _hoy = consultas.hoy_argentina()
    _secs = secciones_del_perfil()
    _ofs: list = []
    if "modo_precios" in _secs:
        _ofs = [o for o in ofertas_otc(ofertas.ARCHIVO.stat().st_mtime if ofertas.ARCHIVO.exists() else 0,
                                       precios.ARCHIVO.stat().st_mtime if precios.ARCHIVO.exists() else 0,
                                       ofertas.ARCHIVO_MES.stat().st_mtime if ofertas.ARCHIVO_MES.exists() else 0,
                                       proveedores.ARCHIVO.stat().st_mtime if proveedores.ARCHIVO.exists() else 0,
                                       _hoy) if o.vigencia(_hoy) == "vigente"]
    novedades.guardar(novedades.avisos(_secs, perfiles.yo(PERFIL) == "Germán", _ofs, _hoy))


if EN_MENU and not ESCANER:  # cada perfil con sus propias opciones (perfiles.py); el formato es el mismo
    with st.sidebar:
        st.markdown("### ☰ Menú")
        _campanitas()
        _aviso_p = novedades.texto_aviso_precios(consultas.hoy_argentina())
        if _aviso_p:
            st.info(_aviso_p)
            st.button("✔ Visto", key="aviso_precios_visto", on_click=novedades.marcar_visto, args=("aviso_precios",))
        st.markdown(estilo_reporte_german() + estilo_equipo_ti() + estilo_trazabilidad() + estilo_precios() + estilo_menu_angosto(), unsafe_allow_html=True)
        if not LINK_MOSTRADOR and not WEB_LINK:  # en el link Mostrador/Ventas la pantalla principal es Trazabilidad
            st.button(f"{IC['inicio']} Inicio", key="menu_inicio", on_click=ir_a_pagina, args=(None,), width="stretch")
        for _c in secciones_del_perfil():
            if LINK_MOSTRADOR and _c not in ("modo_german", "modo_trazabilidad"):
                continue
            if _c == "modo_german" and (_reportes_por_chat() or perfiles.yo(PERFIL) != "Germán"):
                continue  # Edu, 27/12/2026: "Reportar a Germán" ya no va en el ☰ (ni en el de Omar): lo reemplaza el chat flotante
            # Edu, 19/12/2026: la opción donde estás NO desaparece del menú; queda marcada como activa.
            _activa = _c == PAGINA
            _nombre = {"modo_precios": "🏷️ Gestión de Precios", "modo_german": "📢 Reportar a Germán"}.get(_c, SECCIONES[_c][1])
            if _c == "modo_german" and perfiles.yo(PERFIL) == "Germán":
                _nombre = SECCIONES[_c][1]
            _icono = _ICONO_SECCION.get(_c, "📌")
            _nombre = _sin_emoji(_nombre)  # el ícono va aparte, igual en todos los menús (Edu, 20/12/2026)
            if _c != "modo_german" or perfiles.yo(PERFIL) == "Germán":  # 🔔 también en la opción activa: se apaga al volver a abrirla
                _nombre = novedades.con_campanita(_nombre, _c, con_numero=_c != "modo_precios")
            if _activa:
                _nombre = "● " + _nombre
            with st.container(key=f"menu_fila_{_c}"):
                if _c == "modo_german" and perfiles.yo(PERFIL) != "Germán":
                    # Desplegable con los tipos de reporte: al elegir uno, abre directo ese formulario (Edu, 19/12/2026).
                    with st.expander(_nombre, icon=_icono, key=f"menu_tipos_reporte_{st.session_state.get('menu_vez', 0)}"):
                        for _i, _t in enumerate(seccion_german.TIPOS):
                            st.button(seccion_german.etiqueta_tipo(_t), key=f"menu_reporte_{_i}", on_click=ir_a_reporte, args=(_t,), width="stretch")
                        st.button("Ver todos los reportes", key=f"menu_{_c}", on_click=ir_a_pagina, args=(_c,), width="stretch")
                elif _c == "modo_precios":
                    # Desplegable con las herramientas de Precios: al elegir una, abre directo esa (Edu, 19/12/2026).
                    with st.expander(_nombre, icon=_icono, key=f"menu_herramientas_precios_{st.session_state.get('menu_vez', 0)}"):
                        for _h in seccion_precios.botones_menu("Omar" if PERFIL == "Omar" else None):
                            st.button(f"{_h[1]} {'🆕 ' if _h[0] == 'cambios' and novedades.sin_ver('modo_precios') else ''}{_h[2]}",
                                      key=f"menu_herr_{_h[0]}", on_click=ir_a_herramienta, args=(_h[0],), width="stretch")
                        st.button("Ver todas las herramientas", key=f"menu_{_c}", on_click=ir_a_pagina, args=(_c,), width="stretch")
                elif _c == "modo_trazabilidad":  # ícono tipo código DataMatrix de la caja (Edu, 19/12/2026)
                    st.button(_nombre, key=f"menu_{_c}", icon=_icono, on_click=ir_a_pagina,
                              args=(_c,), width="stretch")
                else:
                    st.button(_nombre, key=f"menu_{_c}", icon=_icono, on_click=ir_a_pagina, args=(_c,), width="stretch",
                              type="primary" if _activa else "secondary")

                if not (LINK_MOSTRADOR or WEB_LINK):
                    # Edu, 28/12/2026: "Abrir en otra ventana" ya no es un renglón aparte: una flechita ↗ dentro del mismo botón (CSS en estilo_flechas_menu).
                    st.markdown(f'<a class="abrir-vent{" con-flecha" if _c == "modo_precios" else ""}" href="{planilla_simple.APP_PRINCIPAL}?seccion={_SECCION_LINK[_c]}" target="_blank" '
                                f'rel="noopener" title="Abrir en otra ventana" aria-label="Abrir en otra ventana">↗</a>', unsafe_allow_html=True)
        if LINK_MOSTRADOR:
            st.link_button("Escáner de precios", links_propios.LINK_ESCANER_PRECIOS, icon=IC["escaner"], width="stretch")
        # Edu, 19/12/2026: Equipo TI, el cartel de WhatsApp y los códigos de descuentos van sueltos, antes de "Otros accesos".
        if not ESCANER and not LINK_MOSTRADOR:
            machete_codigos_operacion()
        st.link_button("Equipo TI (reportar incidencia)", URL_TICKETS, icon=IC["ti"], width="stretch")  # debajo de los códigos (Edu, 27/12/2026)
        st.link_button("Farmacomparador", links_propios.LINK_FARMACOMPARADOR, icon="💊", width="stretch")  # Edu, 31/12/2026
        machete_wifi()
        if PERFIL in ("Omar", "Germán"):  # accesos a los links propios (Edu, 19/12/2026; con íconos de colores el 26/12/2026)
            menu_otros_links(None, con_planilla=True, clave="menu_otros_accesos")
            if PERFIL == "Omar":  # instaladores de Windows para las PC (Edu, 26/12/2026)
                instaladores_ui.menu_instaladores()
            elif PERFIL == "Germán":  # Germán ROC: solo el de la app principal, para PC y celular (Edu, 27/12/2026)
                instaladores_ui.menu_instaladores(solo="principal")
        elif _PRECIOS_CON_SESION:  # Precios Salón/Repo, Mostrador Web y Caja (Edu, 26/12/2026)
            menu_otros_links(links_propios.clave_del_link())
            instaladores_ui.menu_instaladores("menu_instalar_link", solo=links_propios.clave_del_link())
    _oyente_cerrar_menu()
    _chat_flotante()  # Edu, 27/12/2026: botón redondo del chat con Germán, abajo a la derecha
    if not PAGINA and SOLO_ASISTENTE and _PRECIOS_CON_SESION and not WEB_LINK:  # Mostrador Web: solo el Asistente (Edu, 26/12/2026)
        # Inicio de Precios Equipo Mitre con sesión: el escáner de siempre (título en la barra, reloj, Felices Fiestas).
        seccion_precios.mostrar_verificador_publico(_ingresar_a_la_app, titulo=links_propios.titulo_precios(), equipo=True,
                                                    segundos=seccion_precios.SEGUNDOS_EQUIPO)
    if not PAGINA and SOLO_ASISTENTE:  # inicio limpio (perfil Omar): sin los botones grandes (están en el menú ☰)
        st.markdown("<style>[class*='st-key-desplegable_'], .st-key-ti_grande { display: none !important; }</style>",
                    unsafe_allow_html=True)


# 18/12/2026 (Edu, opción C): dentro de una opción no se ve el encabezado (título, Entraste como, Salir, dibujo,
# Cambiar de usuario, En línea): solo "◂ Volver al menú" y el contenido. Todo eso sigue en el menú principal.
if PAGINA:
    # En el perfil Omar la fila de perfil y En línea están en el menú ☰: no se esconden.
    _esconder = ("" if EN_MENU else ", .st-key-fila_perfil, .st-key-fila_av_arriba, [class*='st-key-cambiar_activa_arriba'],"
                 " .st-key-en_linea")
    st.markdown("<style>[data-testid='stElementContainer']:has(h1), [data-testid='stElementContainer']:has(h1) + "
                "[data-testid='stElementContainer']:has([data-testid='stCaptionContainer'])" + _esconder +
                ", .st-key-quien_activa_entrada { display: none !important; }"
                " .st-key-volver_menu_arriba button { min-height: 3.2rem; border-radius: 14px; border: 2px solid #8B5A9E66;"
                " background: linear-gradient(180deg, #f3ecf6, #ffffff); } .st-key-volver_menu_arriba button p"
                " { font-size: 1.15rem !important; font-weight: 800; color: #5d3a6b; }</style>", unsafe_allow_html=True)
    # 18/12/2026 (Edu): dentro de una sección, solo esa sección y el Asistente fijo abajo: una barra pegada al borde
    # inferior que se desliza con la página (sticky) y queda siempre a mano. Compacta: sin título ni Accesos rápidos,
    # y si hay resultados largos, con su propio scroll. Los cuadros "Ir a otra sección" de abajo sobran: está el menú ☰.
    if not ESCANER:
        # 19/12/2026 (Edu): el Asistente conserva su formato original (cuadro con borde, encabezado y accesos), sin
        # barra blanca pegada ni recortes. Va al final de la opción.
        # 19/12/2026 (Edu): el Asistente acompaña el desplazamiento: fijo abajo (sticky), con su formato original
        # (cuadro con borde, encabezado y Accesos rápidos); si es largo, tiene su propio scroll.
        # 19/12/2026 (Edu): el Asistente clásico (con su formato original) va bien arriba de la opción y NO sigue el
        # desplazamiento de la página.
        st.markdown("<style>:has(> .st-key-zona_asistente) { order: -1; }"
                    ".st-key-ir_a_cuadros, .ir-a-titulo, .st-key-ir_menu { display: none !important; }</style>",
                    unsafe_allow_html=True)
    # 19/12/2026 (Edu): dentro de una opción, la protagonista es la opción: sin "Volver al menú" ni "Felices Fiestas"
    # (el ☰ Menú tiene 🏠 Inicio). Si no hay menú ☰ (Consulta clientes, etc.) el botón se mantiene.
    # También se esconde el contenedor de la cinta y se achica el aire de arriba: el título de la opción va pegado arriba.
    st.markdown("<style>.cinta-fiestas, [data-testid='stElementContainer']:has(.cinta-fiestas) { display: none !important; }"
                " [class*='st-key-desplegable_'] { display: none !important; }"  # la barra con el título de la sección sobra
                " .st-key-volver_precios button { min-height: 2rem; padding: .1rem .7rem; width: auto; }"
                " .st-key-volver_precios button p { font-size:1rem !important; }</style>", unsafe_allow_html=True)
    with zona_volver:
      if WEB_LINK:  # sin 🏠 Inicio en el menú: así se vuelve al Asistente (Edu, 26/12/2026)
        st.button("◂ Volver al Asistente", key="volver_menu_arriba", on_click=ir_a_pagina, args=(None,), width="stretch")
      elif not LINK_MOSTRADOR and not (EN_MENU and not ESCANER):
        st.button("◂ Volver al menú", key="volver_menu_arriba", on_click=ir_a_pagina, args=(None,), width="stretch")


def accesos_rapidos_abajo() -> None:
    """Dos cuadros juntos con las otras secciones del perfil y, debajo, 🏠 Menú principal chico."""
    otras = [c for c in secciones_del_perfil() if c != PAGINA]
    reglas = []
    if otras:
        st.markdown('<div class="ir-a-titulo">Ir a otra sección</div>', unsafe_allow_html=True)
        with st.container(horizontal=True, gap="small", key="ir_a_cuadros"):
            for c in otras:
                st.button(SECCIONES[c][1], key=f"ir_{c}", on_click=ir_a_pagina, args=(c,), width="stretch")
                fuerte, claro, texto, _ = COLORES_MENUS[c]
                b = f".st-key-ir_{c} button"
                reglas.append(f"{b}, {b}:hover, {b}:focus:not(:active) {{ min-height: 4.2rem; border-radius: 14px;"
                              f" border: 2px solid {fuerte}66; border-top: 6px solid {fuerte};"
                              f" background: linear-gradient(180deg, {claro}, #ffffff); color: {texto}; }}"
                              f"{b} p {{ font-size: 1.05rem !important; font-weight: 800; color: {texto};"
                              f" white-space: normal; line-height: 1.2; }}")
    with st.container(key="ir_menu", horizontal=True, horizontal_alignment="center"):
        st.button("🏠 Menú principal", key="btn_ir_menu", on_click=ir_a_pagina, args=(None,), width="stretch")
    st.markdown("<style>.ir-a-titulo { margin-top: 1.6rem; font-size:1rem; font-weight: 700; color: #6b6b6b; }"
                ".st-key-ir_a_cuadros > div { flex: 1 1 0 !important; min-width: 0 !important; }"
                                ".st-key-ir_menu button { border-radius: 14px; min-height: 3.6rem; padding: .3rem 1.6rem; width: 100%;"
                " border: 2px solid #8B5A9E66; background: linear-gradient(180deg, #f3ecf6, #ffffff); }"
                ".st-key-ir_menu > div { flex: 1 1 auto !important; }"  # grande, del ancho de los cuadros (Edu, 7/12/2026)
                ".st-key-ir_menu button p { font-size: 1.2rem !important; font-weight: 800; color: #5d3a6b; }" + "".join(reglas) + "</style>",
                unsafe_allow_html=True)


# ------------------------------------------------------------ 📥 Bandeja de entrada (solo Omar, 11/12/2026)
# Pedido de Edu: un lugar para confirmar cambios (✅ Validar) y leer novedades.
def seccion_entrada() -> None:
    if not desplegable("modo_entrada", "📥 Bandeja de entrada", "Confirmar cambios y leer novedades"):
        return
    with st.container(key="cuerpo_entrada"):
        st.markdown("#### 📰 Novedades")
        cuando = st.segmented_control("Novedades de", ["Hoy", "Esta semana"], default="Hoy", key="entrada_cuando",
                                      label_visibility="collapsed")
        responder_pedido("novedades de hoy" if cuando != "Esta semana" else "novedades de esta semana")
        import otros_temporales
        otros_temporales.bandeja()  # "Otro" del link Mostrador: ¿sigue o se borra? (Edu, 26/12/2026)
        st.markdown("#### ✅ Para confirmar")
        seccion_precios.validar_en_trazabilidad(str(SECRETOS.get("clave_validar", "") or "").strip() or CLAVE_APP)


with zona_entrada:
    if ve("validar") and "modo_entrada" in secciones_del_perfil():
        seccion_entrada()


# ------------------------------------------------------------ 📊 Tablero de información (20/12/2026, solo perfil Omar)
def seccion_tablero() -> None:
    if not desplegable("modo_tablero", "📊 Tablero de información", "Indicadores, alertas, uso por persona y modo rápido"):
        return
    with st.container(key="cuerpo_tablero"):
        _hoy = consultas.hoy_argentina()
        _ofs = [o for o in ofertas_otc(ofertas.ARCHIVO.stat().st_mtime if ofertas.ARCHIVO.exists() else 0,
                                       precios.ARCHIVO.stat().st_mtime if precios.ARCHIVO.exists() else 0,
                                       ofertas.ARCHIVO_MES.stat().st_mtime if ofertas.ARCHIVO_MES.exists() else 0,
                                       proveedores.ARCHIVO.stat().st_mtime if proveedores.ARCHIVO.exists() else 0,
                                       _hoy) if o.vigencia(_hoy) != "vencida"]
        _vades: dict = {}
        for _n, _c in todos_los_vademecum():
            _vades.setdefault(_n, []).append(_c)
        tablero.mostrar(_ofs, _vades, _hoy, clave_del_padron(), solo_experiencia=perfiles.yo(PERFIL) == "Germán",
                        pie=lambda: f"⏱ Servidor: {time.perf_counter() - _INICIO_PASADA:.2f} s · Lecturas a Google desde que se abrió la app: {registro.LECTURAS_GOOGLE}")


def seccion_experiencia() -> None:
    """😊 Resultados de la encuesta de clientes (Edu, 24/12/2026): directo en el ☰ Menú del perfil Omar, sin pedir otra clave."""
    if not desplegable("modo_experiencia", "😊 Experiencia de clientes", "Cómo calificaron los clientes y qué sugirieron"):
        return
    with st.container(key="cuerpo_experiencia"):
        import experiencia

        experiencia.mostrar("omar_menu", abierto=True, resumen_primero=perfiles.yo(PERFIL) == "Germán")


def seccion_marcaje() -> None:
    """🕒 Marcar entrada y salida por ubicación (Edu, 27/12/2026): prueba solo para Omar."""
    if not desplegable("modo_marcaje", "🕒 Marcar entrada y salida", "Entrada y salida con la ubicación de la farmacia"):
        return
    with st.container(key="cuerpo_marcaje"):
        import marcaje_ui

        try:
            from lector import turnos as _turnos

            _hor = _turnos.turnos("Omar")
        except Exception:
            _hor = []
        marcaje_ui.mostrar("Omar", _hor)


def seccion_perfil() -> None:
    """👤 Mi perfil (Edu, 27/12/2026): datos personales de cada uno; prueba solo Omar y Germán ROC."""
    if not desplegable("modo_perfil", "👤 Mi perfil", "Tus datos: uniforme, cumpleaños, ART y contacto"):
        return
    with st.container(key="cuerpo_perfil"):
        import perfil_personal
        import perfil_ui

        url = SECRETOS.get("planilla_perfiles_url")  # planilla APARTE: no es la que se copia a Drive
        if url and CUENTA and perfil_personal._hoja is None:
            try:
                perfil_personal.usar_planilla(abrir_planilla(tuple(sorted(CUENTA.items())), url))
            except Exception:
                st.warning("No se pudo abrir la planilla de perfiles.")
        yo = perfiles.yo(PERFIL)
        perfil_ui.mostrar(yo, "Omar Giménez" if yo == "Omar" else "Germán Ibarra")


def seccion_organigrama() -> None:
    """🧭 Organigrama (Edu, 27/12/2026): dueño, gerentes, áreas y personas; se despliega sin recargar la página."""
    if not desplegable("modo_organigrama", "🧭 Organigrama", "Quién responde a quién, de arriba hacia abajo"):
        return
    with st.container(key="cuerpo_organigrama"):
        import organigrama

        organigrama.mostrar(puede_editar=perfiles.yo(PERFIL) == "Omar", yo=perfiles.yo(PERFIL))


with zona_entrada:
    if "modo_organigrama" in secciones_del_perfil():
        seccion_organigrama()
    if "modo_perfil" in secciones_del_perfil():
        seccion_perfil()
    if "modo_marcaje" in secciones_del_perfil():
        seccion_marcaje()
    if "modo_tablero" in secciones_del_perfil():
        seccion_tablero()

if PAGINA:
    with zona_accesos:
        accesos_rapidos_abajo()
with zona_ti, st.container(key="ti_grande"):
    st.markdown(
        f"""<a href="{URL_TICKETS}" target="_blank" rel="noopener" style="display:flex; align-items:center; gap:.6rem;
        min-height:3.6rem; padding:.5rem .8rem; border-radius:14px; text-decoration:none; border:1px solid #d9cdf5;
        border-left:6px solid #7C3AED; background: linear-gradient(90deg, #f1ebfe, #eefaf2);">{logo}
        <span style="font-size:clamp(.95rem, 4.3vw, 1.2rem); font-weight:700; color:#4b2a86; line-height:1.2;
        white-space:nowrap;">Reportar incidencia a
        <span style="color:#7C3AED">Equipo</span> <span style="color:#16A34A">TI</span></span>
        <span style="margin-left:auto; font-size:1.6rem; line-height:1; color:#7C3AED;">↗</span></a>""",
        unsafe_allow_html=True,
    )

# Contactos: página oficial, WhatsApp y correo de la sucursal y de Ventas Online, juntos en un desplegable
# cerrado (pedido de Edu, 30/11/2026). Germán ROC y Equipo TI quedan afuera.
if PAGINA:  # en una página no van Equipo TI ni Contactos grandes; en el menú ☰ sí (Edu, 18/12/2026)
    st.markdown("<style>.st-key-ti_grande" + ("" if EN_MENU else ", .st-key-contactos") + " { display: none !important; }</style>",
                unsafe_allow_html=True)
# 📇 Contactos ya no va en el ☰ Menú: está en el Asistente, dentro de Accesos rápidos (Edu, 19/12/2026).


# ------------------------------------------------------------ pie de página (marca de agua)
# Número de versión (Edu, 5/12/2026): mayor.menor.arreglo. 1.0.1 = arreglos, 1.1 = funciones nuevas, 2.0 = cambio grande.
VERSION = "1.1.1"
# Leyenda al final de la app, en gris y letra chica, visible en todas las pantallas.
st.markdown("<style>[data-testid='stElementContainer']:has(.pie-version) { order: 9999; }</style>", unsafe_allow_html=True)
st.markdown(
    '<div class="pie-version" style="text-align:center; color:#6b6b6b; font-size:.9rem; margin-top:2.5rem; padding-top:1rem; '
    'border-top:1px solid rgba(49,51,63,0.1);">Diseño y desarrollo: Omar Eduardo Giménez · Con la ayuda de Claude Code<br>'
    f'<span style="font-size:.9rem">Versión {VERSION}</span></div>',
    unsafe_allow_html=True,
)

# Cambios de precio que Google no recibió (se anotan aparte): se reintentan en cada pantalla y, si siguen sin
# guardarse, se avisa a la vista (27/12/2026). Nunca se pierden en silencio.
if registro.CAMBIOS_SIN_GUARDAR and registro.reintentar_cambios_pendientes():
    st.toast("⚠️ No se pudo anotar un cambio de precio. Se reintenta solo.", icon="⚠️")
    st.warning(f"⚠️ Hay {len(registro.CAMBIOS_SIN_GUARDAR)} cambio(s) de precio sin anotar en el historial. "
               "El precio quedó guardado; la app vuelve a intentar anotar el cambio sola.")

# ✅ Cartel de "listo" de la última operación (si hubo una): ver animacion.py.
animacion.mostrar()

# ⏱ El cronómetro del servidor (solo Omar) ya no va en Inicio: está en Tablero → 🧰 Más herramientas (Edu, 28/12/2026).

