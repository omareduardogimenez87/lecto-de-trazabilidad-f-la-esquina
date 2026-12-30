"""Sección "📬 Pedidos para Germán" (pedido de Edu, 30/11/2026).

- Cualquiera del equipo le manda a Germán (Repo/Carga) un faltante, un pedido de reposición,
  una sugerencia o una incidencia. Se guarda con la fecha y quién lo mandó.
- Germán entra a su bandeja con su contraseña (clave_german en Secrets), ve todo junto o por sector,
  le marca el estado (👀 Visto, 🔧 En proceso, 📋 Procesado, 🏁 Finalizado), archiva y elimina.
- Mientras no está finalizado, cada pedido cambia de color cada 24 hs, como alerta.

Los datos se guardan con lector/registro.py (pestaña "Pedidos Germán" de la planilla).
"""

from __future__ import annotations

import re
import time
import hmac

import html

import vista_general

import streamlit as st
import streamlit.components.v1 as components

import animacion
import exportar

from lector import personal, registro, zafiro

TIPOS_FOTO = ["jpg", "jpeg", "png", "webp", "heic", "heif"]  # heic/heif: fotos de iPhone

# Mensaje con el mismo menú del Asistente (pedido de Edu, 30/11/2026): la caja y al lado 🎤 y 📷, en ese orden.
# 🎤 dicta (mismo estilo que el Asistente: se pone rojo y late, abajo "Escuchando… hablá ahora" y ✅ Listo;
#    lo dicho se escribe en vivo y se agrega al final de lo que ya estaba). Usa el reconocimiento de voz del navegador
#    (Chrome en Android lo trae); si no está, no aparece y se puede usar el micrófono del teclado del celular.
# 📷 como en el Asistente: saca una foto o la elige de la galería. Si en la foto hay un código de barras o QR,
#    lo lee y anota el producto; la foto queda adjunta al pedido (chica), y se puede sacar con 🧹.
# Estilo de la barra de Google (pedido de Edu, 1/12/2026): un solo recuadro redondeado, blanco, con sombra suave;
# adentro, a la derecha: ✕ borrar | 🎤 📷, y al final el ➤ Enviar violeta.
ESTILO_FILA_MENSAJE = """
<style>
.st-key-fila_mensaje_german [data-testid="stHorizontalBlock"]:has(.st-key-mensaje_german) { flex-wrap: nowrap !important;
  gap: .15rem; align-items: center; background: #fff; border: 1px solid #dfe1e5; border-radius: 24px;
  padding: .3rem .4rem .3rem .9rem; box-shadow: 0 1px 6px rgba(32,33,36,.12); }
.st-key-fila_mensaje_german [data-testid="stHorizontalBlock"]:has(.st-key-mensaje_german):hover,
.st-key-fila_mensaje_german [data-testid="stHorizontalBlock"]:has(.st-key-mensaje_german):focus-within {
  box-shadow: 0 1px 8px rgba(32,33,36,.28); border-color: rgba(223,225,229,0); }
.st-key-fila_mensaje_german [data-testid="stHorizontalBlock"]:has(textarea.dictando) { border-color: #c62f3f;
  box-shadow: 0 0 0 2px rgba(198,47,63,.25); }
.st-key-fila_mensaje_german [data-testid="stColumn"]:has(.st-key-mensaje_german) { flex: 1 1 auto !important; min-width: 0 !important; width: auto !important; }
.st-key-mensaje_german textarea { border: none !important; background: transparent !important; box-shadow: none !important;
  min-height: 2.6rem !important; padding: .55rem 0 !important; font-size: 1rem; resize: none; }
.st-key-mensaje_german [data-baseweb="textarea"], .st-key-mensaje_german [data-baseweb="base-input"] {
  border: none !important; background: transparent !important; }
.st-key-mensaje_german [data-testid="InputInstructions"] { display: none !important; }
.st-key-mensaje_german div { border-color: transparent !important; background: transparent !important; box-shadow: none !important; }
/* ✕ borrar (solo si hay texto) y la rayita que lo separa del 🎤, como en Google. */
.borrar-pedido { flex: 0 0 2rem; width: 2rem; height: 2.4rem; border: none; background: transparent; color: #70757a;
  font-size: 1.15rem; cursor: pointer; padding: 0; line-height: 1; }
.borrar-pedido.oculto, .raya-pedido.oculto { visibility: hidden; }
.raya-pedido { flex: 0 0 1px; width: 1px; height: 1.6rem; background: #dadce0; margin: 0 .25rem; }
/* 🚀 Enviar el reporte a Germán: grande, naranja como su menú (pedido de Edu, 2/12/2026). */
.st-key-btn_pedido button { background: linear-gradient(135deg, #E0773C, #c85a24) !important; border: none !important;
  color: #fff !important; min-height: 3.6rem; border-radius: 1rem !important; box-shadow: 0 6px 16px rgba(200, 90, 36, .35);
  opacity: 1 !important; }
.st-key-btn_pedido button:hover { filter: brightness(1.06); }
.st-key-btn_pedido button p { font-size: 1.3rem !important; font-weight: 800; color: #fff; }
.st-key-fila_mensaje_german [data-testid="stColumn"]:has([class*="st-key-g_foto_"]) { flex: 0 0 2.4rem !important; min-width: 2.4rem !important; width: 2.4rem !important; }
[class*="st-key-g_foto_"] [data-testid="stFileUploaderDropzoneInstructions"],
[class*="st-key-g_foto_"] [data-testid="stFileChip"], [class*="st-key-g_foto_"] [data-testid="stFileUploaderFile"] { display: none !important; }
[class*="st-key-g_foto_"] section { padding: 0; background: transparent; border: none; display: block; min-height: 0; }
[class*="st-key-g_foto_"] section > span, [class*="st-key-g_foto_"] section button { display: block !important; width: 100% !important; max-width: none; }
[class*="st-key-g_foto_"] section button { min-height: 2.4rem; padding: 0; font-size: 0 !important; border: none !important;
  border-radius: 50%; background: transparent !important; }
[class*="st-key-g_foto_"] section button:hover, .boton-voz-pedido:hover, .borrar-pedido:hover { background: #f1f3f4 !important; border-radius: 50%; }
[class*="st-key-g_foto_"] section button * { display: none !important; }
[class*="st-key-g_foto_"] section button::before { content: "📷"; font-size: 1.15rem; }
.boton-voz-pedido { flex: 0 0 2.4rem; width: 2.4rem; min-width: 2.4rem; height: 2.4rem; border: none;
  border-radius: 50%; background: transparent; font-size: 1.15rem; cursor: pointer; padding: 0; line-height: 1; }
.boton-voz-pedido.grabando { background: #c62f3f; border-color: #c62f3f; animation: voz-latido 1.1s ease-in-out infinite; }
.voz-pedido { display: none; align-items: center; justify-content: space-between; gap: .6rem; flex-wrap: wrap; margin: .1rem 0 .4rem; }
.voz-pedido.activo { display: flex; }
.voz-pedido .escuchando { display: inline-flex; align-items: center; gap: .45rem; color: #c62f3f; font-weight: 600; }
.voz-pedido .ondas { display: inline-flex; align-items: flex-end; gap: 3px; height: 18px; }
.voz-pedido .ondas i { width: 4px; background: #c62f3f; border-radius: 2px; animation: voz-onda .9s ease-in-out infinite; }
.voz-pedido .ondas i:nth-child(2) { animation-delay: .15s; } .voz-pedido .ondas i:nth-child(3) { animation-delay: .3s; }
.voz-pedido .ondas i:nth-child(4) { animation-delay: .45s; }
.voz-pedido button { padding: .45rem 1.1rem; border-radius: 999px; border: 1px solid #8B5A9E; background: #8B5A9E;
  color: #fff; font-size: 1rem; font-weight: 600; cursor: pointer; }
@keyframes voz-onda { 0%,100% { height: 4px; } 50% { height: 18px; } }
@keyframes voz-latido { 0%,100% { box-shadow: 0 0 0 0 rgba(198,47,63,.55); } 50% { box-shadow: 0 0 0 8px rgba(198,47,63,0); } }
</style>
"""
SCRIPT_VOZ_PEDIDO = """
<script>
const doc = window.parent.document;
const win = window.parent;
const Reconocer = win.SpeechRecognition || win.webkitSpeechRecognition;
doc.querySelectorAll('[class*="st-key-g_foto_"] input[type=file]').forEach(i => i.setAttribute('accept', 'image/*'));
function escribir(caja, texto) {
  const setter = Object.getOwnPropertyDescriptor(win.HTMLTextAreaElement.prototype, 'value').set;
  setter.call(caja, texto);
  caja.dispatchEvent(new Event('input', { bubbles: true }));
}
let r = null, base = '';
function poner() {
  doc.querySelectorAll('[class*="st-key-g_foto_"] input[type=file]').forEach(i => {
    if (i.getAttribute('accept') !== 'image/*') i.setAttribute('accept', 'image/*');
  });
  const caja = doc.querySelector('.st-key-mensaje_german textarea');
  const colTexto = doc.querySelector('.st-key-fila_mensaje_german [data-testid="stColumn"]:has(.st-key-mensaje_german)');
  if (!Reconocer || !caja || !colTexto || doc.querySelector('.boton-voz-pedido')) return;
  const b = doc.createElement('button');
  b.type = 'button'; b.className = 'boton-voz-pedido'; b.textContent = '🎤'; b.title = 'Dictar el mensaje';
  function panel() {
    let p = doc.querySelector('.voz-pedido');
    if (!p) {
      p = doc.createElement('div'); p.className = 'voz-pedido';
      p.innerHTML = '<span class="escuchando"><span class="ondas"><i></i><i></i><i></i><i></i></span> Escuchando… hablá ahora</span>'
        + '<button type="button">✅ Listo</button>';
    }
    const fila = doc.querySelector('.st-key-fila_mensaje_german');
    if (fila && !fila.contains(p)) fila.appendChild(p);
    p.querySelector('button').onclick = () => { if (r) r.stop(); };
    return p;
  }
  function terminar() {
    b.classList.remove('grabando'); panel().classList.remove('activo');
    const c = doc.querySelector('.st-key-mensaje_german textarea');
    if (c) { c.classList.remove('dictando'); c.focus(); setTimeout(() => c.blur(), 60); }  // así la app toma el texto
    r = null;
  }
  b.onclick = () => {
    if (r) { r.stop(); return; }  // tocar de nuevo el 🎤 también termina
    const c = doc.querySelector('.st-key-mensaje_german textarea');
    base = c.value ? c.value.trimEnd() + ' ' : '';
    r = new Reconocer(); r.lang = 'es-AR'; r.continuous = true; r.interimResults = true;
    r.onresult = (e) => {
      // Lo que va diciendo se escribe en vivo en el mensaje.
      let t = '';
      for (let i = 0; i < e.results.length; i++) t += e.results[i][0].transcript;
      const caja2 = doc.querySelector('.st-key-mensaje_german textarea');
      if (caja2) escribir(caja2, (base + t).replace(/\\s+/g, ' '));
    };
    r.onend = terminar;
    r.onerror = terminar;
    try { r.start(); } catch (err) { r = null; return; }
    b.classList.add('grabando'); panel().classList.add('activo'); c.classList.add('dictando');
  };
  // ✕ borra lo escrito (aparece solo si hay texto), como en Google.
  const x = doc.createElement('button'); x.type = 'button'; x.className = 'borrar-pedido'; x.textContent = '✕'; x.title = 'Borrar';
  const raya = doc.createElement('span'); raya.className = 'raya-pedido';
  const mostrarX = () => { const c = doc.querySelector('.st-key-mensaje_german textarea'); const vacio = !c || !c.value;
    x.classList.toggle('oculto', vacio); raya.classList.toggle('oculto', vacio); };
  x.onclick = () => { const c = doc.querySelector('.st-key-mensaje_german textarea'); if (c) { escribir(c, ''); c.focus(); setTimeout(() => c.blur(), 60); } mostrarX(); };
  caja.addEventListener('input', mostrarX); mostrarX();
  colTexto.after(x, raya, b);  // como Google: caja, ✕ | 🎤 📷 y al final ➤ Enviar
}
poner();
new MutationObserver(poner).observe(doc.body, {childList: true, subtree: true});
</script>
"""


def _fila_mensaje(es_repo: bool, desactivado: bool = False) -> None:
    """La caja del mensaje como la barra de Google: ✕ | 🎤 📷 adentro, a la derecha, y ➤ Enviar al final.
    Con `desactivado` (todavía no se eligió qué es) no se puede escribir, dictar ni adjuntar (pedido de Edu, 4/12/2026)."""
    ronda = st.session_state.setdefault("ronda_adjuntos_german", 0)
    st.markdown(ESTILO_FILA_MENSAJE, unsafe_allow_html=True)
    st.markdown("**Agregar más detalles de tu informe**" if es_repo else "**Mensaje**",
                help="✕ borra · 🎤 dictás · 📷 sacás o elegís una foto (si tiene código de barras o QR, lo lee solo). "
                     "Enter baja de renglón; se manda solo con 🚀 Enviar el reporte a Germán.")
    if desactivado:
        st.markdown("<style>.st-key-fila_mensaje_german { opacity: .45; pointer-events: none; filter: grayscale(1); }"
                    "</style>", unsafe_allow_html=True)
    with st.container(key="fila_mensaje_german"):
        # Sin el ➤ violeta: se confundía con 🚀 Enviar el reporte a Germán (pedido de Edu, 4/12/2026).
        c_txt, c_foto = st.columns([8, 1])
        with c_txt, st.container(key="mensaje_german"):
            st.text_area("Agregar más detalles de tu informe" if es_repo else "Mensaje", key="pedido_texto", height=68,
                         label_visibility="collapsed", disabled=desactivado,
                         placeholder="☝️ Primero elegí qué es" if desactivado
                         else "Ej.: Producto estaba exhibido en salón" if es_repo
                         else "Escribí el mensaje… (ej.: no hay más Ibupirac 600 x 10)")
        with c_foto, st.container(key=f"g_foto_{ronda}"):
            foto = st.file_uploader("Foto o código", type=TIPOS_FOTO, key=f"foto_german_{ronda}",
                                    label_visibility="collapsed", help="Foto o código de barras", disabled=desactivado)
    components.html(SCRIPT_VOZ_PEDIDO, height=0)
    if foto is not None:
        st.session_state["ronda_adjuntos_german"] = ronda + 1
        _guardar_foto(foto)
        _leer_codigo(foto, avisar=False)
        st.rerun()
    if st.session_state.get("pedido_foto"):
        import base64

        c1, c2 = st.columns([5, 1], vertical_alignment="center")
        c1.image(base64.b64decode(st.session_state["pedido_foto"]), width=160, caption="📸 Foto adjunta")
        if c2.button("🧹", key="sacar_foto", help="Sacar la foto"):
            st.session_state.pop("pedido_foto", None)
            st.rerun()


def _guardar_foto(foto) -> None:
    """📸 Foto del faltante, del estante o de lo que haya que mostrar: se guarda chica, junto al pedido."""
    try:
        import fotos_reportes  # misma foto nítida que el chat: va a Drive si está configurado, si no a la planilla
        grande, _ = fotos_reportes.preparar(foto.getvalue())
        if not grande:
            raise ValueError("foto ilegible")
        st.session_state["pedido_foto"] = grande
    except Exception:
        st.session_state["foto_mal"] = True


def datos_del_codigo(codigo: str) -> tuple[str, str]:
    """(producto, ID) de ese código de barras en las listas de precios (Word de Germán, Excel OTC, aprobados).
    Siempre con el código exacto; si no está, ("", "")."""
    try:
        import seccion_precios
        from lector import carteles

        del_word, del_excel = seccion_precios.listas()
        o = carteles.buscar_oferta(codigo, del_word, del_excel, seccion_precios.aprobados())
    except Exception:
        return "", ""
    return (f"{o.producto} {o.presentacion}".strip(), str(o.id or "").strip()) if o else ("", "")


def nombre_del_codigo(codigo: str) -> str:
    return datos_del_codigo(codigo)[0]


def _leer_codigo(foto, avisar: bool = True) -> None:
    """Lee el código de barras o QR del producto de la foto: queda anotado en el pedido."""
    import io

    from lector.imagen import abrir, leer_codigos_de_producto

    with st.spinner("Leyendo el código…"):
        try:
            codigos = leer_codigos_de_producto(abrir(io.BytesIO(foto.getvalue())))
        except Exception:
            codigos = []
    if not codigos:
        if avisar:
            st.session_state["escaneo_mal"] = True
        return
    codigo = codigos[0]
    nombre, id_ = datos_del_codigo(codigo)
    st.session_state["escaneado"] = {"codigo": codigo, "nombre": nombre, "id": id_}


def _imprimir_precio(codigo: str) -> None:
    """🖨️ Si el código escaneado tiene oferta, el botón para imprimir su cartel de precio (Omar, 7/12/2026)."""
    try:
        import seccion_precios

        seccion_precios.boton_imprimir(codigo, "german", con_agregar=True)
    except Exception:
        pass  # si las listas de precios no cargan, el reporte sigue igual


# "Reclamo diferencias en haberes/hs extras" (pedido de Edu, 30/11/2026).
# Cómo se VE cada tipo (Edu, 19/12/2026); lo que se guarda en la planilla sigue igual.
ETIQUETAS_TIPO = {"🚫 Faltante": "🚫➕ Faltante / Sobrante", "🧾 Datos clientes Zafiro": "🖥️ Datos clientes Zafiro"}


def etiqueta_tipo(tipo: str) -> str:
    return ETIQUETAS_TIPO.get(tipo, tipo)


TIPOS = ["🚫 Faltante", "📦 Pedido de reposición", "💡 Sugerencia", "🧴 Pedido reposición insumos",
         "💰 Reclamo diferencias en haberes/hs extras", "🧾 Datos clientes Zafiro", "📝 Otro"]  # Zafiro: Edu, 4/12/2026

# El filtro "Qué es" de la bandeja agrupa los tipos en 5 (pedido de Edu, 2/12 y 4/12/2026). Los reportes viejos
# (Sugerencia, Incidencia vieja, Otro) entran en "Otros tipos de reclamos".
GRUPOS = {
    "🚫 Faltantes / diferencia de stock": ["🚫 Faltante"],
    "📦 Pedido de reposición": ["📦 Pedido de reposición"],
    "🧴 Pedido reposición insumos": ["🧴 Pedido reposición insumos"],
    "💰 Diferencias en haberes / hs extras": ["💰 Reclamo diferencias en haberes/hs extras"],
    "🧾 Datos clientes Zafiro": ["🧾 Datos clientes Zafiro"],
    "📝 Otros tipos de reclamos": [],  # todo lo demás
}


def grupo_de(tipo: str) -> str:
    for g, tipos in GRUPOS.items():
        if tipo in tipos:
            return g
    return "📝 Otros tipos de reclamos"


# Lo que se ve de cada estado (el que lo mandó también lo ve).
ESTADOS = {
    registro.NUEVO: "🆕 Sin ver",
    registro.VISTO: "👀 Visto",
    registro.EN_PROCESO: "🔧 En proceso",
    registro.PROCESADO: "📋 Procesado",
    registro.FINALIZADO: "🏁 Finalizado",
}


# Alerta: color de cada pedido NO finalizado según las horas que lleva desde que se mandó (pedido de Edu,
# 30/11/2026: cada 24 hs). Al marcarlo 🏁 Finalizado deja de cambiar.
# Para cambiar los cortes, tocar solo esta lista: (hasta cuántas horas, color, nombre, emoji). El último no tiene tope.
SEMAFORO = [
    (24, "#16A34A", "verde", "🟢"),
    (48, "#EA8A00", "naranja", "🟠"),
    (72, "#DC2626", "rojo", "🔴"),
    (None, "#3F3F46", "oscuro", "⚫"),
]


def horas_esperando(fecha: str, ahora=None) -> float | None:
    """Horas desde que se mandó el pedido (fecha '30/11/2026 10:15:00'). None si la fecha no se entiende."""
    from datetime import datetime

    try:
        desde = datetime.strptime(fecha, registro.FORMATO_FECHA)
    except (TypeError, ValueError):
        return None
    return ((ahora or registro.ahora()) - desde).total_seconds() / 3600


def color_de_espera(horas: float) -> tuple[str, str, str]:
    """(color, nombre, emoji) que le toca a un pedido que lleva esas horas sin finalizar."""
    for tope, color, nombre, emoji in SEMAFORO:
        if tope is None or horas < tope:
            return color, nombre, emoji
    return SEMAFORO[-1][1:]


def _cuanto(horas: float) -> str:
    if horas < 1:
        return "hace menos de 1 hora"
    if horas < 24:
        return f"hace {int(horas)} h"
    dias, resto = divmod(int(horas), 24)
    return f"hace {dias} día{'s' if dias > 1 else ''}" + (f" y {resto} h" if resto else "")


def _fecha_corta(fecha: str) -> str:
    """'30/11/2026 10:15:00' → '30/11 10:15'."""
    return f"{fecha[:5]} {fecha[11:16]}".strip() if len(fecha) >= 16 else fecha


# ------------------------------------------------------------ mandar un pedido (todo el equipo)

def elegir_persona(key: str, titulo: str = "¿Quién lo manda? Tocá tu nombre", desde_app: str = "",
                   placeholder: str = "") -> dict | None:
    """Todo el personal en botones, con su dibujo y por sector (pedido de Edu, 30/11/2026). Devuelve la
    persona elegida de personal.json ({nombre, sobrenombres, puesto}) o None."""
    import quien_sos

    usuarios = quien_sos.sin_german(quien_sos.cargar_usuarios())
    if desde_app and not st.session_state.get(key):  # el nombre tocado arriba en la app ya queda elegido
        n = quien_sos.usuario_de(desde_app, usuarios)
        if n:
            st.session_state[key] = n
    import perfiles

    yo = perfiles.yo(st.session_state.get("perfil"))
    quien_sos.sincronizar(usuarios, key)  # el que se eligió en otra sección (Edu, 4/12/2026)
    if len(usuarios) == 1:  # el perfil es de una sola persona: ya queda elegida (Edu, 4/12/2026)
        st.session_state[key] = next(iter(usuarios))
    elif yo in usuarios and not st.session_state.get(key):  # perfil de Omar: ya queda elegido él
        quien_sos._poner(usuarios, key, yo)
    elegido = st.session_state.get(key)
    if elegido in usuarios:
        # Ya eligió: su dibujo y nombre, y abajo 🔄 Cambiar de usuario (Edu, 4/12/2026).
        quien_sos.fila_de_avatares(elegido, usuarios, key, "_reportes")
        nombre = st.session_state.get(key)
    else:
        nombre = quien_sos.botones(usuarios, key, titulo=titulo)
    if not nombre:
        return None
    hallada = personal.buscar(nombre, personal.cargar())
    if hallada:
        return hallada
    # Edu, 27/12/2026: quien no está en personal.json (Mostrador Web, "Otro"…) igual reporta, con su nombre y su rol.
    return {"nombre": nombre, "sobrenombres": [], "puesto": str(usuarios.get(nombre, {}).get("rol", ""))}


# ------------------------------------------------------------ 📦 pedido de reposición: producto por producto
# Pedido de Edu (30/11/2026): nombre del producto, ID, código de barras, cantidad y otros, en vez de escribir
# todo en el mensaje. Se pueden cargar varios productos en el mismo pedido.
# Mismos campos para Faltante (pedido de Edu, 30/11/2026).
TIPOS_CON_PRODUCTOS = ("🚫 Faltante", "📦 Pedido de reposición")
CAMPOS_REPO = [("nombre", "Nombre del producto"), ("id", "ID"), ("codigo", "Código de barras"), ("cantidad", "Stock actual en Zafiro"),
               ("no_encontrado", "Cantidad stock no encontrado"), ("otros", "Otros")]


def linea_de_producto(item: dict) -> str:
    """'TAFIROL DUO CPR X 10 · ID 0000044505 · Cód. 7790... · Stock actual 0 · urgente'."""
    partes = [item.get("nombre", "").strip() or "(sin nombre)"]
    if item.get("id"):
        partes.append(f"ID {item['id']}")
    if item.get("codigo"):
        partes.append(f"Cód. {item['codigo']}")
    if item.get("cantidad"):
        partes.append(f"Stock actual {item['cantidad']}")
    if item.get("no_encontrado"):
        partes.append(f"Stock no encontrado {item['no_encontrado']}")
    if item.get("otros"):
        partes.append(item["otros"].strip())
    return " · ".join(partes)


def partir_mensaje(mensaje: str) -> tuple[list[dict], str]:
    """Separa un mensaje guardado en sus productos (para copiar cada dato por separado en la bandeja)
    y el resto del texto. Entiende las dos formas en que se guardan los productos:
    '📦 NOMBRE · ID 123 · Cód. 779… · Stock actual 0 · urgente'  y  '📦 Producto: NOMBRE (código 779…)'."""
    productos, resto = [], []
    for linea in (mensaje or "").splitlines():
        if not linea.startswith("📦"):
            resto.append(linea)
            continue
        cuerpo = linea.removeprefix("📦").strip()
        item = {"nombre": "", "id": "", "codigo": "", "otros": []}
        if cuerpo.startswith("Producto:"):
            cuerpo = cuerpo.removeprefix("Producto:").strip()
            m = re.fullmatch(r"(.*?)\s*\(código\s+(\S+)\)", cuerpo)
            if m:
                item["nombre"], item["codigo"] = m.group(1).strip(), m.group(2)
            elif cuerpo.lower().startswith("código "):
                item["codigo"] = cuerpo.split(None, 1)[1]
            else:
                item["nombre"] = cuerpo
        else:
            partes = [x.strip() for x in cuerpo.split(" · ")]
            item["nombre"] = "" if partes[0] == "(sin nombre)" else partes[0]
            for x in partes[1:]:
                if x.startswith("ID "):
                    item["id"] = x[3:].strip()
                elif x.startswith("Cód. "):
                    item["codigo"] = x[5:].strip()
                else:
                    item["otros"].append(x)
        item["otros"] = " · ".join(item["otros"])
        productos.append(item)
    return productos, "\n".join(resto).strip()


def _copiable(titulo: str, valor: str) -> None:
    """Un dato con su botón copiar (aparece al pasar el mouse o al tocarlo)."""
    if valor:
        st.caption(titulo)
        st.code(valor, language=None, wrap_lines=True)


def _mensaje_para_copiar(p) -> None:
    """En la bandeja, cada cosa del pedido se puede copiar por separado (pedido de Edu, 1/12):
    de cada producto el nombre, el ID y el código de barras; y el comentario. Si hay productos,
    abajo queda además "Copiar todo el mensaje"."""
    productos, resto = partir_mensaje(p.mensaje)
    if not productos:
        _copiable("Mensaje", p.mensaje)
        return
    for i, item in enumerate(productos, start=1):
        with st.container(border=True, key=f"prod_{p.id}_{i}"):
            st.markdown(f"**📦 Producto {i}**" if len(productos) > 1 else "**📦 Producto**")
            _copiable("Nombre", item["nombre"])
            _copiable("ID", item["id"])
            _copiable("Código de barras", item["codigo"])
            if item["otros"]:
                st.caption(item["otros"])
    _copiable("Comentario", resto)
    with st.expander("📋 Copiar todo el mensaje"):
        st.code(p.mensaje, language=None, wrap_lines=True)


def _producto_en_carga() -> dict:
    r = st.session_state.get("ronda_repo", 0)
    valores = {c: st.session_state.get(f"repo_{c}_{r}") for c, _ in CAMPOS_REPO}
    item = {c: "" if v is None else str(v).strip() for c, v in valores.items()}  # stock 0 también cuenta
    for campo in ("cantidad", "no_encontrado"):
        if item[campo].endswith(".0"):
            item[campo] = item[campo][:-2]
    return item if any(item.values()) else {}


def _elegir_producto(r: int, z: dict) -> None:
    nombre = f"{z['producto']} {z['presentacion']}".strip()
    st.session_state[f"repo_nombre_{r}"] = nombre
    st.session_state[f"repo_codigo_{r}"] = z["ean"]
    st.session_state[f"repo_id_{r}"] = zafiro.id_interno(z["ean"])
    st.session_state[f"repo_elegido_{r}"] = nombre
    st.session_state[f"repo_auto_{r}"] = {"nombre": nombre, "id": st.session_state[f"repo_id_{r}"], "codigo": z["ean"],
                                          "campos": ["id", "codigo"]}  # qué se completó solo (si cambia el nombre, se borra)


def _solo_digitos(texto) -> str:
    return "".join(c for c in str(texto or "") if c.isdigit())


def _al_cambiar_numero(r: int, campo: str) -> None:
    """ID y código de barras: solo números (Edu, 27/12/2026). Si el dato coincide EXACTO con un artículo de Zafiro,
    se completan el nombre y el otro dato (solo los que estén vacíos: nunca se pisa lo que escribió la persona)."""
    ss = st.session_state
    clave = f"repo_{campo}_{r}"
    digitos = _solo_digitos(ss.get(clave))
    ss[clave] = digitos
    ss.pop(f"repo_aviso_{r}", None)
    if len(digitos) < (8 if campo == "codigo" else 3):
        return
    z = zafiro.ficha(digitos)
    if not z:
        ss[f"repo_aviso_{r}"] = f"No encontré ese {'código' if campo == 'codigo' else 'ID'} en la lista de Zafiro. Lo dejo como lo escribiste."
        return
    nombre = f"{z['producto']} {z['presentacion']}".strip()
    escrito = str(ss.get(f"repo_nombre_{r}") or "").strip()
    auto = {"nombre": escrito or nombre, "id": "", "codigo": "", "campos": []}  # si ya había un nombre, ese es el que vale
    otro, valor = ("id", zafiro.id_interno(z["ean"])) if campo == "codigo" else ("codigo", z["ean"])
    if not str(ss.get(f"repo_{otro}_{r}") or "").strip() and valor:
        ss[f"repo_{otro}_{r}"] = valor
        auto["campos"].append(otro)
        auto[otro] = valor
    if not str(ss.get(f"repo_nombre_{r}") or "").strip():
        ss[f"repo_nombre_{r}"] = nombre
        ss[f"repo_elegido_{r}"] = nombre
        auto["campos"].append("nombre")
    if auto["campos"]:
        auto[campo] = digitos
        ss[f"repo_auto_{r}"] = auto


def _limpiar_si_cambio_el_nombre(r: int) -> None:
    """Si después de completar el ID y el código cambia el nombre, esos datos ya no corresponden: se borran."""
    ss = st.session_state
    auto = ss.get(f"repo_auto_{r}")
    if not auto or "nombre" in auto["campos"] or str(ss.get(f"repo_nombre_{r}") or "") == auto["nombre"]:
        return
    borrados = []
    for campo in ("id", "codigo"):
        if campo in auto["campos"] and ss.get(f"repo_{campo}_{r}") == auto[campo]:
            ss[f"repo_{campo}_{r}"] = ""
            borrados.append("ID" if campo == "id" else "código")
    ss.pop(f"repo_auto_{r}", None)
    ss.pop(f"repo_elegido_{r}", None)
    if borrados:
        ss[f"repo_aviso_{r}"] = f"Cambiaste el nombre: borré el {' y el '.join(borrados)} que se habían completado solos."


SCRIPT_REPO = """<script>
const doc = window.parent.document;
const cajaDe = (e) => e.target && e.target.closest ? e.target.closest('[class*="st-key-repo_"]') : null;
function tipo(c) {
  const k = c ? c.className : '';
  return /st-key-repo_nombre_/.test(k) ? 'nombre' : /st-key-repo_id_/.test(k) ? 'id' : /st-key-repo_codigo_/.test(k) ? 'codigo' : '';
}
function ponerTeclado() {
  doc.querySelectorAll('[class*="st-key-repo_id_"] input, [class*="st-key-repo_codigo_"] input').forEach(i => {
    if (i.getAttribute('inputmode') !== 'numeric') { i.setAttribute('inputmode', 'numeric'); i.setAttribute('autocomplete', 'off'); }
  });
}
function al_escribir(e) {
  const c = cajaDe(e), t = tipo(c); if (!t) return;
  const caja = e.target;
  if (t !== 'nombre') {  // ID y código: solo números, no deja escribir letras
    const limpio = (caja.value || '').replace(/[^0-9]+/g, '');
    if (limpio !== caja.value) {
      Object.getOwnPropertyDescriptor(window.parent.HTMLInputElement.prototype, 'value').set.call(caja, limpio);
      caja.dispatchEvent(new Event('input', { bubbles: true }));
    }
  }
  clearTimeout(window.parent.__repo_reloj);
  const n = (caja.value || '').trim().length;
  if (n < (t === 'nombre' ? 3 : t === 'id' ? 5 : 8)) return;
  window.parent.__repo_reloj = setTimeout(() => caja.dispatchEvent(new KeyboardEvent('keydown',
    {key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true})), 500);
}
if (window.parent.__repo_in) doc.removeEventListener('input', window.parent.__repo_in, true);
window.parent.__repo_in = al_escribir;
doc.addEventListener('input', al_escribir, true);
doc.addEventListener('focusin', ponerTeclado, true);
ponerTeclado();
</script>"""


def _sugerir_producto(r: int) -> None:
    """Mientras se escribe el nombre, productos de la lista de Zafiro que coinciden; al tocar uno se completan
    el nombre, el ID y el código de barras (Edu, 19/12/2026)."""
    texto = str(st.session_state.get(f"repo_nombre_{r}") or "").strip()
    if len(texto) < 3 or texto == st.session_state.get(f"repo_elegido_{r}"):
        return
    for z in zafiro.buscar(texto, maximo=5):
        etiqueta = f"{z['producto']} {z['presentacion']}".strip() + (f" · {z['laboratorio']}" if z.get("laboratorio") else "")
        st.button(etiqueta, key=f"repo_sug_{r}_{z['ean']}", use_container_width=True,
                  on_click=_elegir_producto, args=(r, z))


def _productos_reposicion(tipo: str) -> None:
    lista = st.session_state.setdefault("repo_lista", [])
    r = st.session_state.setdefault("ronda_repo", 0)
    _limpiar_si_cambio_el_nombre(r)
    with st.container(border=True, key="repo_german"):
        st.markdown("**🚫 Productos que faltan**" if tipo == "🚫 Faltante" else "**📦 Productos a reponer**",
                    help="Completá lo que sepas (con una 📷 del código de barras se llena solo). "
                         "Para pedir varios, tocá ➕ Agregar otro.")
        st.text_input("Nombre del producto", key=f"repo_nombre_{r}", placeholder="Ej.: Tafirol Duo x 10",
                      help="Escribí el nombre y tocá una sugerencia: se completan solos el ID y el código de barras. "
                           "Si preferís, dejalo escrito como lo pusiste.")
        _sugerir_producto(r)  # Edu, 19/12/2026: sugerencias al escribir el nombre; al elegir una, se completan ID y código
        c1, c2 = st.columns(2)
        c1.text_input("ID", key=f"repo_id_{r}", placeholder="Ej.: 0000044505", max_chars=12, on_change=_al_cambiar_numero,
                      args=(r, "id"), help="Solo números. Si lo escribís, se completa el nombre.")
        c2.text_input("Código de barras", key=f"repo_codigo_{r}", placeholder="Ej.: 7790000000003", max_chars=14,
                      on_change=_al_cambiar_numero, args=(r, "codigo"), help="Solo números. Si lo escribís, se completa el nombre.")
        if st.session_state.get(f"repo_aviso_{r}"):
            st.caption("ℹ️ " + st.session_state[f"repo_aviso_{r}"])
        components.html(SCRIPT_REPO, height=0)
        c3, c4 = st.columns(2)  # a la izquierda lo no encontrado, a su lado el stock actual en Zafiro (Edu, 19/12/2026)
        c3.number_input("Cantidad stock no encontrado", min_value=0, step=1, value=None, key=f"repo_no_encontrado_{r}",
                        placeholder="Ej.: 2")
        c4.number_input("Stock actual en Zafiro", min_value=0, step=1, value=None, key=f"repo_cantidad_{r}", placeholder="Ej.: 0")
        _imprimir_precio(st.session_state.get(f"repo_codigo_{r}") or "")
        if st.button("➕ Agregar otro producto", key="repo_agregar", use_container_width=True):
            item = _producto_en_carga()
            if item:
                lista.append(item)
                st.session_state["ronda_repo"] = r + 1
            st.rerun()
        for i, item in enumerate(lista):
            c1, c2 = st.columns([6, 1], vertical_alignment="center")
            c1.markdown(f"{i + 1}. {linea_de_producto(item)}")
            if c2.button("🗑️", key=f"repo_borrar_{i}", help="Sacar de la lista"):
                lista.pop(i)
                st.rerun()


# ------------------------------------------------------------ dictado natural en el formulario (Edu, 28/12/2026)
# La persona dicta o escribe todo junto, sin elegir el tipo antes; el MISMO motor del chat (dictado.py) decide dónde va, completa
# el formulario y dice "Lo voy a cargar en…". Si duda, pregunta. Nada se manda solo, y nunca se pisa lo que ya escribió a mano.
DESTINO_A_TIPO = {"faltante": "🚫 Faltante", "sobrante": "🚫 Faltante", "reposicion": "📦 Pedido de reposición", "sugerencia": "💡 Sugerencia",
                  "insumos": "🧴 Pedido reposición insumos", "haberes": "💰 Reclamo diferencias en haberes/hs extras",
                  "zafiro": "🧾 Datos clientes Zafiro", "otro": "📝 Otro"}
ROTULO_DESTINO = {"faltante": "🚫 Faltante", "sobrante": "➕ Sobrante", "reposicion": "📦 Reposición", "haberes": "💰 Haberes / horas",
                  "otro": "📝 Otro", "sugerencia": "💡 Sugerencia", "insumos": "🧴 Insumos", "zafiro": "🖥️ Datos clientes Zafiro"}


def _buscar_zafiro(texto: str) -> list[dict]:
    import chat_german
    return chat_german._buscar(texto)


def _campo_vacio(clave: str) -> bool:
    return st.session_state.get(clave) in (None, "")


def _aplicar_dictado(texto: str, destino: str) -> None:
    """Completa el formulario con lo dictado según el destino elegido (por el motor o por la persona)."""
    import dictado
    st.session_state["pedido_tipo"] = DESTINO_A_TIPO[destino]
    lineas = [f"📍 Lo voy a cargar en: **{etiqueta_tipo(DESTINO_A_TIPO[destino])}**"]
    if destino in ("faltante", "sobrante", "reposicion"):
        r = dictado.entender(texto, _buscar_zafiro)
        r["tipo"] = destino
        productos = [dictado.a_producto(it, destino) for it in r["items"]]
        ronda = st.session_state.setdefault("ronda_repo", 0)
        lista = st.session_state.setdefault("repo_lista", [])
        en_carga = bool(_producto_en_carga())  # si ya hay algo escrito a mano en el producto actual, no se pisa: lo dictado va a la lista
        for n, prod in enumerate(productos):
            if n == 0 and not en_carga:
                for campo, _ in CAMPOS_REPO:
                    if campo in prod:
                        valor = int(prod[campo]) if campo in ("cantidad", "no_encontrado") and prod[campo].isdigit() else prod[campo]
                        st.session_state[f"repo_{campo}_{ronda}"] = valor
            else:
                lista.append(prod)
        for it, prod in zip(r["items"], productos):
            lineas.append("📦 " + linea_de_producto(prod))
            if it.get("estado") == "elegir":
                lineas.append("⚠️ Hay varias presentaciones: elegí la que es entre las sugerencias del nombre.")
            elif it.get("estado") in ("no_encontrado", "id_no_esta"):
                lineas.append("⚠️ No lo encontré en Zafiro: revisá el nombre.")
        lineas += ["⚠️ " + d for it in r["items"] for d in it.get("dudas", [])]
    else:
        if destino == "haberes":
            h = dictado.entender_haberes(texto)
            mensaje = dictado.texto_haberes(h)
            lineas += ["⚠️ " + a for a in h.get("avisos", [])] + ["❓ Falta: " + f for f in dictado.pendientes_haberes(h)]
        else:
            libre = dictado.tipo_libre(texto)
            mensaje = libre[1] if libre and libre[0] == destino else texto
        actual = (st.session_state.get("pedido_texto") or "").strip()
        st.session_state["pedido_texto"] = f"{actual}\n{mensaje}".strip() if actual else mensaje  # lo escrito a mano se conserva
        lineas.append(f"✍️ {mensaje}")
    st.session_state["dictado_resumen"] = lineas
    st.session_state["dictado_duda"] = None
    st.session_state["dictado_form"] = ""


def _entender_dictado() -> None:
    import dictado
    texto = (st.session_state.get("dictado_form") or "").strip()
    if not texto:
        return
    destino = dictado.destino(texto, _buscar_zafiro)
    if destino.startswith("duda:"):
        st.session_state["dictado_duda"] = {"texto": texto, "opciones": destino[5:].split("|")}
        st.session_state["dictado_resumen"] = None
    else:
        _aplicar_dictado(texto, destino)


def _elegir_destino_dictado(opcion: str) -> None:
    duda = st.session_state.get("dictado_duda") or {}
    if duda:
        _aplicar_dictado(duda["texto"], opcion)


# 🎤 de "Dictá todo junto" (Edu, 28/12/2026): mismo reconocimiento de voz del navegador que el mensaje y el chat. Al terminar de hablar
# la app entiende sola (toca "Entender y completar"); sin micrófono en el navegador el botón no aparece y se puede escribir igual.
SCRIPT_VOZ_DICTADO = """<script>
const win = window.parent, doc = win.document;
const Reconocer = win.SpeechRecognition || win.webkitSpeechRecognition;
let rec = null, base = '';
function escribir(caja, texto) {
  Object.getOwnPropertyDescriptor(win.HTMLTextAreaElement.prototype, 'value').set.call(caja, texto);
  caja.dispatchEvent(new Event('input', { bubbles: true }));
}
function poner() {
  const caja = doc.querySelector('.st-key-dictado_form textarea');
  if (!Reconocer || !caja || doc.querySelector('.boton-voz-dictado')) return;
  const b = doc.createElement('button');
  b.type = 'button'; b.className = 'boton-voz-dictado'; b.textContent = '🎤 Hablar'; b.title = 'Dictar todo de corrido';
  b.style.cssText = 'width:100%;margin:.3rem 0;padding:.65rem;font-size:1.05rem;font-weight:700;border-radius:12px;border:2px solid #8B5A9E;background:#fff;color:#6b3f7d;cursor:pointer';
  function terminar() {
    b.textContent = '🎤 Hablar'; b.style.background = '#fff'; b.style.color = '#6b3f7d';
    const c = doc.querySelector('.st-key-dictado_form textarea');
    rec = null;
    if (!c || !c.value.trim()) return;
    c.focus(); setTimeout(() => c.blur(), 60);  // así la app toma el texto
    setTimeout(() => { const e = doc.querySelector('.st-key-dictado_entender button'); if (e) e.click(); }, 900);  // y lo entiende sola
  }
  b.onclick = () => {
    if (rec) { rec.stop(); return; }
    const c = doc.querySelector('.st-key-dictado_form textarea');
    base = c.value ? c.value.trimEnd() + ' ' : '';
    rec = new Reconocer(); rec.lang = 'es-AR'; rec.continuous = true; rec.interimResults = true;
    rec.onresult = (ev) => {
      let t = '';
      for (let i = 0; i < ev.results.length; i++) t += ev.results[i][0].transcript;
      const c2 = doc.querySelector('.st-key-dictado_form textarea');
      if (c2) escribir(c2, (base + t).replace(/\\s+/g, ' '));
    };
    rec.onend = terminar; rec.onerror = terminar;
    try { rec.start(); } catch (err) { rec = null; return; }
    b.textContent = '⏹️ Escuchando… tocá cuando termines'; b.style.background = '#c62828'; b.style.color = '#fff';
  };
  const lugar = caja.closest('[data-testid="stTextArea"]') || caja.parentElement;
  lugar.after(b);
}
poner();
new MutationObserver(poner).observe(doc.body, {childList: true, subtree: true});
</script>"""


def _dictado_natural() -> None:
    with st.expander("🎙️ Dictá o escribí todo junto (opcional)", expanded=bool(st.session_state.get("dictado_duda") or st.session_state.get("dictado_resumen"))):
        st.text_area("Contame todo de corrido", key="dictado_form", height=90,
                     placeholder="Ej.: me quedé sin Bayaspirina por 30, en Zafiro hay 7 y físico 3",
                     help="Sin elegir qué es antes: la app decide dónde cargarlo, completa el formulario y te lo muestra. "
                          "Tocá 🎤 Hablar (o usá el micrófono del teclado). Si no está segura, te pregunta. Revisá todo antes de enviar.")
        components.html(SCRIPT_VOZ_DICTADO, height=0)
        st.button("✨ Entender y completar el formulario", key="dictado_entender", use_container_width=True, on_click=_entender_dictado)
        if duda := st.session_state.get("dictado_duda"):
            nombres = " o ".join(ROTULO_DESTINO[o].split(" ", 1)[1].lower() for o in duda["opciones"][:3])
            st.warning(f"No estoy seguro dónde cargarlo: ¿es {nombres}? Tocá una opción y no se pierde lo que dijiste.")
            for o in duda["opciones"][:3]:
                st.button(ROTULO_DESTINO[o], key=f"dictado_dd_{o}", use_container_width=True, on_click=_elegir_destino_dictado, args=(o,))
        elif resumen := st.session_state.get("dictado_resumen"):
            st.info("\n\n".join(resumen))
            st.caption("Revisá y corregí lo que haga falta: nada se manda hasta que toques 🚀 Enviar el reporte a Germán.")


def mandar(usuarios: dict | None = None) -> None:
    persona = elegir_persona("pedido_de", titulo="¿Quién hace el reporte? Tocá tu nombre",
                             desde_app=st.session_state.pop("pedido_de_app", "") or "")
    quien = persona["nombre"] if persona else None
    if not persona:  # primero la persona; recién después las opciones de reporte (pedido de Edu, 2/12)
        return
    _dictado_natural()
    ayuda = ("Un faltante, un pedido de reposición, una sugerencia, un pedido de reposición de insumos o un reclamo: le llega a "
             "Germán con tu nombre, tu puesto y la fecha.")
    elegido = st.session_state.get("pedido_tipo")
    if elegido:
        # Ya eligió: las opciones se esconden en un desplegable y se luce el reporte (pedido de Edu, 4/12/2026).
        fuerte, suave = color_de_tipo(elegido)
        st.markdown(f"<style>[class*=\"st-key-cambiar_tipo_pedido\"] details {{ border: 2px solid {fuerte} !important;"
                    f" border-left: 8px solid {fuerte} !important; border-radius: 12px !important;"
                    f" background: linear-gradient(90deg, {suave}, #ffffff) !important; }}"
                    f" [class*=\"st-key-cambiar_tipo_pedido\"] summary p {{ font-size: 1.3rem !important; font-weight: 800 !important;"
                    f" color: {fuerte} !important; }}</style>", unsafe_allow_html=True)
        # La clave lleva el tipo elegido: al cambiar de opción, el desplegable se vuelve a armar y queda plegado (Edu, 19/12/2026).
        with st.expander(f"{etiqueta_tipo(elegido)} · 🔄 cambiar", key=f"cambiar_tipo_pedido_{TIPOS.index(elegido) if elegido in TIPOS else 0}"):
            tipo = st.pills("¿Qué es?", TIPOS, selection_mode="single", key="pedido_tipo", help=ayuda, format_func=etiqueta_tipo)
    else:
        tipo = st.pills("¿Qué es?", TIPOS, selection_mode="single", key="pedido_tipo", help=ayuda, format_func=etiqueta_tipo)
    es_repo = tipo in TIPOS_CON_PRODUCTOS
    if esc := st.session_state.pop("escaneado", None):
        if es_repo:  # el código escaneado llena los campos del producto
            r = st.session_state.setdefault("ronda_repo", 0)
            st.session_state[f"repo_codigo_{r}"] = esc["codigo"]
            if esc["nombre"]:
                st.session_state[f"repo_nombre_{r}"] = esc["nombre"]
            if esc["id"]:
                st.session_state[f"repo_id_{r}"] = esc["id"]
        else:
            st.session_state["pedido_producto"] = (f"{esc['nombre']} (código {esc['codigo']})" if esc["nombre"]
                                                   else f"Código {esc['codigo']}")
            st.session_state["pedido_codigo"] = esc["codigo"]
    if es_repo:
        _productos_reposicion(tipo)
    if st.session_state.pop("foto_mal", False):
        st.warning("No pude abrir esa foto. Probá con otra.")
    if st.session_state.pop("escaneo_mal", False):
        st.warning("📷 No pude leer el código. Sacá la foto de cerca, derecha y con buena luz, o escribilo.")
    producto = st.session_state.get("pedido_producto", "")
    if producto:
        c1, c2 = st.columns([5, 1], vertical_alignment="center")
        c1.info(f"📦 **Producto:** {producto}")
        if c2.button("🧹", key="sacar_producto", help="Sacar el producto"):
            st.session_state.pop("pedido_producto", None)
            st.session_state.pop("pedido_codigo", None)
            st.rerun()
        _imprimir_precio(st.session_state.get("pedido_codigo") or "")
    _fila_mensaje(es_repo, desactivado=not tipo)

    def enviar():
        texto = st.session_state.get("pedido_texto", "").strip()
        producto = st.session_state.get("pedido_producto", "")
        if producto:
            texto = f"{texto}\n📦 Producto: {producto}".strip()
        es_repo_ = st.session_state.get("pedido_tipo") in TIPOS_CON_PRODUCTOS
        if es_repo_:
            productos = list(st.session_state.get("repo_lista", [])) + ([_producto_en_carga()] if _producto_en_carga() else [])
            if productos:
                texto = "\n".join(f"📦 {linea_de_producto(i)}" for i in productos) + (f"\n{texto}" if texto else "")
        try:
            import fotos_reportes
            grande_ = st.session_state.get("pedido_foto", "")
            r_ = registro.guardar_pedido(persona["nombre"], st.session_state["pedido_tipo"], texto, persona["puesto"],
                                         fotos_reportes.MARCA if grande_ else "")
            if grande_:  # la foto nítida va aparte (Drive o pestaña "Fotos reportes"); en el reporte queda la marca
                try:
                    fotos_reportes.guardar(r_["id"], grande_)
                except Exception:
                    pass  # el reporte ya quedó; sin la foto se avisa en la bandeja
        except Exception:
            # Si la planilla no responde, no se pierde nada: todo queda cargado para volver a tocar 🚀 (Edu, 7/12/2026).
            st.session_state["pedido_no_salio"] = True
            return
        # Recién cuando quedó guardado se limpia lo cargado.
        animacion.listo('Quedó grabado con éxito el reporte a Germán')
        st.session_state.pop("pedido_producto", None)
        st.session_state.pop("pedido_codigo", None)
        st.session_state.pop("pedido_foto", None)
        if es_repo_:
            st.session_state["repo_lista"] = []
            st.session_state["ronda_repo"] = st.session_state.get("ronda_repo", 0) + 1
        st.session_state["pedido_texto"] = ""
        st.session_state["pedido_tipo"] = None
        st.session_state["pedido_enviado"] = True

    def que_falta() -> str:
        tipo_ = st.session_state.get("pedido_tipo")
        repo_ = tipo_ in TIPOS_CON_PRODUCTOS
        hay_algo = (st.session_state.get("pedido_texto", "").strip() or st.session_state.get("pedido_producto")
                    or st.session_state.get("pedido_foto")
                    or (repo_ and (st.session_state.get("repo_lista") or _producto_en_carga())))
        return ("elegí tu nombre" if not quien else "elegí qué es" if not tipo_ else ""
                if hay_algo else "cargá un producto o sacá una 📷 del código" if repo_
                else "escribí el mensaje o sacá una 📷")

    def intentar():
        # El botón siempre se ve activo (pedido de Edu, 1/12/2026): si falta algo, avisa qué.
        if falta_ahora := que_falta():
            st.session_state["aviso_falta"] = falta_ahora
        else:
            enviar()
    falta = que_falta()
    # Botón grande y lindo (pedido de Edu, 2/12/2026); al enviar sale el cartel animado con el nombre.
    st.button("🚀 Enviar el reporte a Germán", type="primary", use_container_width=True, key="btn_pedido", on_click=intentar)
    if aviso := st.session_state.pop("aviso_falta", None):
        st.warning(f"Todavía no se mandó: {aviso}.")
    elif falta:
        st.caption(f"Para mandarlo: {falta}.")
    if st.session_state.pop("pedido_no_salio", False):
        st.error("⏳ No se pudo mandar: la planilla de Google está ocupada en este momento. No se borró nada: "
                 "esperá unos segundos y tocá otra vez 🚀 Enviar el reporte a Germán.")
    if st.session_state.pop("pedido_enviado", False):
        st.success("✅ Reporte enviado. Germán ya lo tiene en su bandeja.")

    if quien:
        try:
            mios = registro.leer_pedidos()
        except registro.PlanillaOcupada:
            return  # "Lo último que mandaste" no es imprescindible: si la planilla no responde, no se muestra
        mios = mios[mios["usuario"] == quien].iloc[::-1].head(10)
        if not mios.empty:
            # Cerrado, para que no ocupe toda la pantalla (pedido de Edu, 2/12/2026).
            with st.expander(f"🕑 Lo último que mandaste, {quien.split()[0]} ({len(mios)})"):
                for p in mios.itertuples():
                    estado = ESTADOS.get(p.estado, p.estado)
                    foto = " · 📸 con foto" if p.foto else ""
                    proceso = f"  \n  {linea_de_proceso(p)}" if linea_de_proceso(p) else ""
                    st.markdown(f"- {p.tipo} · {_fecha_corta(p.fecha)} · **{estado}**{foto}  \n  {p.mensaje}".replace("\n📦", "  \n  📦")
                                + proceso)


# ------------------------------------------------------------ bandeja de Germán (con contraseña)

def pedir_clave(clave: str) -> bool:
    """La contraseña de la bandeja (clave_german en Secrets), una vez por sesión."""
    if st.session_state.get("german_ok"):
        return True
    if not clave:
        st.warning("🔒 La bandeja todavía no tiene contraseña. Hay que cargar **clave_german** en Secrets "
                   "(Streamlit → Settings → Secrets).")
        return False
    import quien_sos

    with st.container(border=True):
        st.markdown("🔒 **Bandeja de Germán:** poné tu contraseña (entra sola cuando esté bien)")
        quien_sos.caja_clave(clave, "german_ok", "clave_german_txt", etiqueta="Contraseña", sin_mayusculas=True)
    return False


def _confirmar_y_borrar(clave: str, etiqueta: str, ids: list[str], aviso: str) -> None:
    """Botón de eliminar que pregunta dos veces antes (se borra para siempre; pedido de Edu, 2/12/2026)."""
    paso = st.session_state.get(f"seguro_{clave}", 0)
    if not paso:
        if st.button(etiqueta, key=f"{clave}_0", use_container_width=True):
            st.session_state[f"seguro_{clave}"] = 1
            st.rerun()
        return
    if paso == 1:
        st.warning("¿Querés eliminarlo?")
        si, etiqueta_si = f"{clave}_1_si", "🗑️ Sí, eliminar"
    else:
        st.error("¿Seguro? Se borra para siempre y **no se puede deshacer**.")
        si, etiqueta_si = f"{clave}_2_si", "🗑️ Sí, eliminar para siempre"
    c1, c2 = st.columns(2)
    if c1.button(etiqueta_si, key=si, type="primary", use_container_width=True):
        if paso == 1:
            st.session_state[f"seguro_{clave}"] = 2
            st.rerun()
        n = registro.eliminar_pedidos(ids)
        animacion.listo(persona="Germán", texto='Eliminado')
        st.session_state.pop(f"seguro_{clave}", None)
        st.session_state["aviso_german"] = aviso.format(n=n)
        st.rerun()
    if c2.button("Cancelar", key=f"{clave}_no", use_container_width=True):
        st.session_state.pop(f"seguro_{clave}", None)
        st.rerun()


def areas() -> list[str]:
    """Las áreas de la empresa a las que Germán deriva los pedidos (areas.json, fácil de editar)."""
    import json
    from pathlib import Path

    try:
        datos = json.loads((Path(__file__).resolve().parent / "areas.json").read_text(encoding="utf-8"))
        return [str(a).strip() for a in datos.get("areas", []) if str(a).strip()]
    except (OSError, ValueError):
        return []


def resumen_del_mensaje(p, largo: int = 55) -> str:
    """Una línea con lo principal del mensaje, para el desplegable de la tarjeta."""
    productos, resto = partir_mensaje(p.mensaje)
    if productos:
        nombres = [i["nombre"] or i["codigo"] or i["id"] for i in productos]
        texto = ", ".join(n for n in nombres if n) or resto
        texto = (f"{len(productos)} productos: " if len(productos) > 1 else "") + texto
    else:
        texto = p.mensaje
    texto = " ".join(str(texto or "").split())
    if len(texto) > largo:
        texto = texto[:largo].rstrip() + "…"
    extra = " · 📸" if p.foto else ""
    return f"💬 {texto or 'Ver mensaje'}{extra}"


def linea_de_proceso(p) -> str:
    """'🏢 Compras · 👤 María' (lo que cargó Germán al ponerlo en proceso), o vacío."""
    partes = ([f"🏢 **{p.area}**"] if p.area else []) + ([f"👤 {p.procesa}"] if p.procesa else [])
    return " · ".join(partes)


def _editar_proceso(p, abierto: bool, sin_desplegable: bool = False) -> None:
    """Área a la que se deriva y quién lo procesa (observaciones). Se puede corregir después.
    Con "Otra" se escribe cuál (queda guardado como "Otra: …")."""
    lugar = (st.container(border=True) if sin_desplegable else
             st.expander("🏢 Área y quién lo procesa" + ("" if (p.area or p.procesa) else " (completalo)"), expanded=abierto))
    with lugar:
        if sin_desplegable:
            st.markdown("**🏢 Área y quién lo procesa**")
        lista = areas()
        actual, otra_actual = p.area, ""
        if actual.startswith("Otra:"):
            actual, otra_actual = "Otra", actual[5:].strip()
        elif actual and actual not in lista:
            lista.append(actual)
        area = st.selectbox("Área que lo procesa", lista, index=lista.index(actual) if actual in lista else None,
                            placeholder="Elegí el área", key=f"area_{p.id}")
        cual = ""
        if area == "Otra" or sin_desplegable:  # dentro del formulario no se recarga al elegir, así que va siempre
            cual = st.text_input("Si elegiste «Otra», ¿cuál área?" if sin_desplegable else "¿Cuál área?", otra_actual,
                                 key=f"otra_{p.id}", placeholder="Ej.: Droguería del Sud")
        st.text_input("¿Quién lo procesa? / Observaciones", p.procesa, key=f"procesa_{p.id}",
                      placeholder="Ej.: María, de Compras, lo pide el lunes",
                      help="Se guarda con los botones de abajo: 💾 Guardar proceso o 🏁 Finalizar / Resuelto.")


def _guardar_proceso(p) -> bool:
    """Anota lo que está escrito en "Área y quién lo procesa" (si se abrió). Devuelve si había algo para guardar."""
    if f"procesa_{p.id}" not in st.session_state:
        return False
    area = st.session_state.get(f"area_{p.id}") or ""
    cual = (st.session_state.get(f"otra_{p.id}") or "").strip()
    guardar = f"Otra: {cual}" if area == "Otra" and cual else area
    registro.anotar_proceso(p.id, guardar, st.session_state.get(f"procesa_{p.id}") or "")
    return True


def _ver_foto(texto: str, ancho: int = 220) -> None:
    import base64

    try:
        st.image(base64.b64decode(texto), width=ancho)
    except Exception:
        st.caption("📸 (no se pudo mostrar la foto)")


def _ver_foto_pedido(p) -> None:
    """La foto del reporte, grande y nítida (se trae sola al abrir ese reporte); tocándola se agranda a pantalla completa."""
    import fotos_reportes
    es_recibo = "haberes" in str(getattr(p, "tipo", "")).lower()
    datos = fotos_reportes.leer_recibo(p.id) if es_recibo else fotos_reportes.leer(p.id, p.foto)
    if datos and es_recibo:
        st.caption("📎 Recibo adjunto: se borra al resolver el reclamo o a los 2 meses como máximo.")
    if datos and datos[:4] == b"%PDF":
        st.download_button("📄 Abrir el recibo (PDF)", datos, file_name="recibo.pdf", mime="application/pdf", key=f"pdf_{p.id}")
    elif datos:
        st.image(datos, width=420)
    else:
        st.caption("📸 (la foto no está disponible)")


def _al_tildar_urgente(id_pedido: str) -> None:
    urgente = bool(st.session_state.get(f"urgente_{id_pedido}"))
    registro.marcar_urgente(id_pedido, urgente)
    st.session_state["aviso_german"] = ("🚨 Marcado como urgente. Lo ves también en 🚨 Urgentes sin finalizar."
                                        if urgente else "Ya no está marcado como urgente.")


RESPUESTAS_RAPIDAS = ["¿Podés darme más detalle?", "Ya lo pedí", "Llega mañana", "Lo reviso", "Gracias, listo"]


SCRIPT_PASOS = r"""
<script>
(function () {
  const W = window.parent, doc = W.document;
  if (W.__pasosGerman) return;
  W.__pasosGerman = true;
  // Se instala en la página (no en este marco, que se destruye en cada recarga) para que siga vivo.
  function instalar() {
  const W = window, doc = document;
  const ESPERA = 700;  // ms: deja tildar varias respuestas seguidas antes de plegar
  function pasoDe(el) { return el.closest('[class*="st-key-paso"]'); }
  function form(el) { return el.closest('[class*="st-key-formu_"]'); }
  function pasos(f) { return [1, 2, 3].map(n => f.querySelector('[class*="st-key-paso' + n + '_"]')); }
  function textoPaso(n, c) {
    if (n === 1) {
      const t = [...c.querySelectorAll('input[type="checkbox"]:checked')].map(i => i.closest('label').innerText.trim());
      const e = c.querySelector('input[type="text"]'); if (e && e.value.trim()) t.push(e.value.trim());
      return t.length ? '✅ Respuesta: ' + t.join(' · ') : '↩️ Respuesta: ninguna';
    }
    if (n === 2) {
      const t = [...c.querySelectorAll('input[type="checkbox"]:checked')].map(i => i.closest('label').innerText.trim());
      return t.length ? '✅ Marcas: ' + t.join(' · ') : '🚩 Marcas: ninguna';
    }
    const r = c.querySelector('input[type="radio"]:checked');
    const quedaTxt = r ? r.closest('label').innerText.trim() : 'Sin cambiar';
    const ar = c.querySelector('[data-baseweb="select"]'); const area = ar ? ar.innerText.trim() : '';
    return '🏁 Queda: ' + quedaTxt + (/^Elegí|^Choose/.test(area) || !area ? '' : ' · ' + area.split('\n')[0]);
  }
  function plegar(f, n, plegado) {
    const c = pasos(f)[n - 1]; if (!c) return;
    c.classList.toggle('paso-plegado', plegado);
    const cab = c.querySelector('.paso-cab');
    if (cab) cab.innerHTML = plegado ? textoPaso(n, c) + ' <span class="paso-lapiz">✏️</span>' : cab.dataset.base || cab.innerHTML;
  }
  function iniciar(f) {
    if (f.dataset.pasos) return; f.dataset.pasos = '1';
    pasos(f).forEach((c, i) => { const cab = c && c.querySelector('.paso-cab'); if (cab) cab.dataset.base = cab.innerHTML; });
    plegar(f, 2, true); plegar(f, 3, true); plegar(f, 1, false);
  }
  function abrirSolo(f, n) { [1, 2, 3].forEach(k => plegar(f, k, k !== n)); }
  const temporizadores = new WeakMap();
  function despues(el) {
    const c = pasoDe(el), f = el.closest('[class*="st-key-formu_"]'); if (!c || !f) return;
    const n = +/st-key-paso([0-9])_/.exec(c.className)[1]; if (n >= 3) return;  // el último paso no se pliega solo
    clearTimeout(temporizadores.get(c));
    temporizadores.set(c, setTimeout(function () {
      const vacio = n === 1 && !c.querySelector('input[type="checkbox"]:checked') && !(c.querySelector('input[type="text"]') || {value: ''}).value.trim();
      if (vacio) return;
      abrirSolo(f, n + 1);
    }, ESPERA));
  }
  doc.addEventListener('click', function (e) {
    const cab = e.target.closest && e.target.closest('.paso-cab');
    if (cab) { const f = form(cab), c = pasoDe(cab); if (c && c.classList.contains('paso-plegado')) abrirSolo(f, +cab.dataset.paso); return; }
    const inp = e.target.closest && e.target.closest('[data-testid="stCheckbox"], [data-testid="stRadio"]');
    if (inp && pasoDe(inp)) despues(inp);
  }, true);
  doc.addEventListener('change', function (e) { if (e.target.matches && e.target.matches('input[type="text"]') && pasoDe(e.target)) despues(e.target); }, true);
  new MutationObserver(function () { doc.querySelectorAll('[class*="st-key-formu_"]').forEach(iniciar); }).observe(doc.body, {childList: true, subtree: true});
  doc.querySelectorAll('[class*="st-key-formu_"]').forEach(iniciar);
  }
  const el = doc.createElement('script');
  el.textContent = '(' + instalar.toString() + ')();';
  doc.head.appendChild(el);
})();
</script>
"""


def _formulario_respuesta(p) -> None:
    """Todo lo que Germán hace con un reporte, en UN formulario (Edu, 27/12/2026: «al responder tiene una demora que molesta»).
    Tildar o escribir no recarga la página ni toca la planilla: recién al apretar el botón de abajo se manda la respuesta y
    se cambia el estado, con una sola lectura y una sola escritura de la planilla (registro.resolver_reporte)."""
    urgente = getattr(p, "urgente", "") == "si"
    components.html(SCRIPT_PASOS, height=0)
    with st.container(key=f"formu_{p.id}"), st.form(key=f"form_{p.id}", border=True):
        # Tres pasos que se pliegan solos al tildar (Edu, 27/12/2026): se ve abierto uno solo y no hace falta bajar con el scroll.
        # El plegado lo hace SCRIPT_PASOS en el navegador: no recarga ni va a la planilla. Todos los pasos son opcionales.
        with st.container(key=f"paso1_{p.id}"):
            st.markdown('<div class="paso-cab" data-paso="1">↩️ Responder a ' + html.escape(p.usuario.split()[0]) + "</div>",
                        unsafe_allow_html=True)
            izq, der = st.columns(2)  # en la PC, en dos columnas
            for i, r in enumerate(RESPUESTAS_RAPIDAS):
                (izq if i % 2 == 0 else der).checkbox(r, key=f"rapida_{p.id}_{i}")
            st.text_input("O escribí otra respuesta", key=f"resp_{p.id}", placeholder="Ej.: Ya lo pedí, llega el martes")
        with st.container(key=f"paso2_{p.id}"):
            st.markdown('<div class="paso-cab" data-paso="2">🚩 Marcas</div>', unsafe_allow_html=True)
            st.checkbox("🚨 Urgente", value=urgente, key=f"urgente_{p.id}")
            st.checkbox("⭐ Para ver después", value=getattr(p, "estrella", "") == "si", key=f"estrella_{p.id}")
        with st.container(key=f"paso3_{p.id}"):
            st.markdown('<div class="paso-cab" data-paso="3">🏁 ¿Cómo queda?</div>', unsafe_allow_html=True)
            st.radio("¿Cómo queda?", ["Sin cambiar", "🔧 En proceso", "✅ Resuelto"], key=f"queda_{p.id}", horizontal=True,
                     index=1 if p.estado in (registro.EN_PROCESO, registro.PROCESADO) else 0, label_visibility="collapsed")
            # 🔧 Procesar: se abre al instante (el desplegable es del navegador, no recarga ni guarda nada)
            with st.expander("🔧 Procesar: área y quién lo procesa", expanded=bool(p.area or p.procesa), key=f"procesar_{p.id}"):
                _editar_proceso(p, abierto=True, sin_desplegable=True)
        enviar = st.form_submit_button("📨 Guardar y enviar", key=f"guardar_{p.id}", type="primary", use_container_width=True,
                                       help="Manda la respuesta y cambia el estado, todo junto.")
    if not enviar:
        return
    ss = st.session_state
    elegidas = [r for i, r in enumerate(RESPUESTAS_RAPIDAS) if ss.get(f"rapida_{p.id}_{i}")]
    escrita = (ss.get(f"resp_{p.id}") or "").strip()
    respuesta = " · ".join(elegidas + ([escrita] if escrita else []))
    estado = {"🔧 En proceso": registro.EN_PROCESO, "✅ Resuelto": registro.FINALIZADO}.get(ss.get(f"queda_{p.id}"), "")
    if estado and estado == p.estado:
        estado = ""
    area = ss.get(f"area_{p.id}") or ""
    cual = (ss.get(f"otra_{p.id}") or "").strip()
    area = f"Otra: {cual}" if area == "Otra" and cual else area
    procesa = ss.get(f"procesa_{p.id}") or ""
    if not estado and (area or procesa) and p.estado in (registro.NUEVO, registro.VISTO):
        estado = registro.EN_PROCESO  # si cargó el proceso, pasa a En proceso (como el viejo «Guardar proceso»)
    cambios = dict(respuesta=respuesta, estado=estado, urgente=bool(ss.get(f"urgente_{p.id}")),
                   estrella=bool(ss.get(f"estrella_{p.id}")), area=area, procesa=procesa)
    huella = (p.id, tuple(cambios.items()))
    ahora = time.monotonic()
    ultimo = ss.get("ultimo_guardado_german")
    if ultimo and ultimo[0] == huella and ahora - ultimo[1] < 8:  # doble toque: no se guarda dos veces
        return
    # El único «cargando» va acá, al grabar (Edu, 27/12/2026); al terminar vuelve solo a la lista para seguir con el próximo.
    try:
        with st.spinner("Se está guardando, aguardá unos instantes…"):
            ok = registro.resolver_reporte(p.id, **cambios)
    except Exception as e:
        st.error(f"❌ No se pudo guardar: {e}. No se guardó nada; lo que tildaste sigue acá, probá de nuevo.")
        return
    if not ok:
        st.error("❌ No encontré este reporte en la planilla. Lo que tildaste sigue acá.")
        return
    ss["ultimo_guardado_german"] = (huella, ahora)  # recién ahora: si falló, se puede reintentar enseguida
    ss["bandeja_abierto"] = False
    ss["aviso_german"] = ("✅ Guardado" + (" y respuesta enviada." if respuesta else ".")
                          + {registro.EN_PROCESO: " Pasó a 🔧 En proceso.", registro.FINALIZADO: " Pasó a ✅ Resueltos."}.get(estado, ""))
    animacion.listo(persona="Germán", texto="Guardado" + (" y respuesta enviada" if respuesta else ""))
    for i in range(len(RESPUESTAS_RAPIDAS)):
        ss.pop(f"rapida_{p.id}_{i}", None)
    ss.pop(f"resp_{p.id}", None)
    st.rerun()


def _detalle(p) -> None:
    """El reporte elegido, entero y a la vista, sin desplegables (opción A, pedido de Edu, 27/12/2026)."""
    finalizado = p.estado == registro.FINALIZADO
    horas = None if finalizado else horas_esperando(p.fecha)
    urgente = getattr(p, "urgente", "") == "si" and not finalizado
    chip_espera = ""
    if urgente:
        st.markdown(f"<style>.st-key-pedido_{p.id} {{ outline: 3px solid #DC2626; outline-offset: -3px; }}</style>",
                    unsafe_allow_html=True)
    import estados_reporte  # mismos colores y palabras que el historial del chat de cada persona (Edu, 27/12/2026)
    color, emoji, palabra = estados_reporte.visual(p.estado, horas_esperando(p.fecha), bool(p.archivado_el))
    st.markdown(f"<style>.st-key-pedido_{p.id} {{ border-left: 8px solid {color} !important; }}</style>", unsafe_allow_html=True)
    chip_espera = (f'<span class="chip-rep" style="background:{color};color:#fff;">{emoji} {palabra}'
                   + (f" · {_cuanto(horas)}" if horas is not None else "") + '</span>')
    with st.container(border=True, key=f"pedido_{p.id}"):
        puesto = f" ({p.puesto})" if p.puesto else ""
        # Encabezado grande y de color según el tipo de reporte (pedido de Edu, 4/12/2026).
        fuerte, suave = color_de_tipo(p.tipo)
        aviso = '<span class="chip-rep" style="background:#DC2626;color:#fff;">🚨 URGENTE</span>' if urgente else ""
        st.markdown(
            f'<div class="cabeza-rep" style="background:linear-gradient(90deg,{suave},#ffffff);border-color:{fuerte};">'
            f'<div class="tipo-rep" style="color:{fuerte};">{html.escape(p.tipo)}</div>'
            f'<div class="chips-rep">{aviso}'
            f'<span class="chip-rep">👤 {html.escape(p.usuario)}{html.escape(puesto)}</span>'
            f'<span class="chip-rep">📅 {_fecha_corta(p.fecha)}</span>{chip_espera}</div></div>',
            unsafe_allow_html=True)
        detalle = [ESTADOS.get(p.estado, p.estado) + (f" el {_fecha_corta(p.cambio_el)}" if p.cambio_el else "")]
        if p.cambio_el:
            st.markdown(f'<div class="estado-rep">{html.escape(" · ".join(detalle))}</div>', unsafe_allow_html=True)
        if linea_de_proceso(p):
            st.markdown(linea_de_proceso(p))
        if getattr(p, "recordado_el", ""):
            st.markdown(f"🔔 **Recordatorio** de {p.usuario.split()[0]}: sigue sin respuesta ({_fecha_corta(p.recordado_el)})")
        if getattr(p, "agregado", ""):
            st.markdown("➕ **Datos agregados por quien reportó:**  \n" + p.agregado.replace(" ¦ ", "  \n"))
        # Primero el mensaje original (y su foto), después lo que hay que hacer (pedido de Edu, 27/12/2026).
        _mensaje_para_copiar(p)
        if p.foto:
            _ver_foto_pedido(p)
        if getattr(p, "respuesta", ""):
            st.markdown(f"↩️ **Le respondiste** ({_fecha_corta(p.respuesta_el)}): {html.escape(p.respuesta)}")
        if finalizado:
            if st.button("↩️ Reabrir", key=f"reabrir_{p.id}", use_container_width=True):
                registro.cambiar_estado_pedidos([p.id], registro.EN_PROCESO)
                animacion.listo(persona="Germán", texto='Volvió a En proceso')
                st.rerun()
        else:
            _formulario_respuesta(p)
        st.divider()
        _confirmar_y_borrar(f"borrar_{p.id}", "🗑️ Eliminar", [p.id], "🗑️ Pedido eliminado.")


def _orden_de_sectores() -> list[str]:
    """Los puestos en el orden de personal.json (Caja, Farmacéutica, Ventas, ...), sin repetir."""
    vistos = []
    for p in personal.cargar():
        if p["puesto"] and p["puesto"] not in vistos:
            vistos.append(p["puesto"])
    return vistos


def _por_sector(df, clave: str):
    """Ver todos juntos o un sector (el puesto de quien lo mandó)."""
    presentes = set(df["puesto"])
    sectores = [s for s in _orden_de_sectores() if s in presentes] + sorted(s for s in presentes - set(_orden_de_sectores()) if s)
    if "" in presentes:
        sectores.append("Sin sector")
    contar = lambda s: int((df["puesto"] == ("" if s == "Sin sector" else s)).sum())
    opciones = ["Todos"] + sectores
    elegido = st.segmented_control("Sector", opciones, default="Todos", key=f"sector_{clave}",
                                   format_func=lambda s: f"{s} ({len(df) if s == 'Todos' else contar(s)})")
    if not elegido or elegido == "Todos":
        return df
    return df[df["puesto"] == ("" if elegido == "Sin sector" else elegido)]


def _filtrar(df, clave: str):
    """Sector, qué es y quién lo mandó. Van abajo, en 🧰 Más herramientas de la bandeja (pedido de Edu, 4/12/2026)."""
    df = _por_sector(df, clave)
    grupos = df["tipo"].map(grupo_de)
    tipos = st.pills("Qué es", list(GRUPOS), selection_mode="multi", key=f"tipo_{clave}",
                     format_func=lambda g: f"{g} ({int((grupos == g).sum())})")
    quienes = st.multiselect("Quién lo mandó", sorted(u for u in df["usuario"].unique() if u), key=f"quien_{clave}",
                             placeholder="Todos")
    if tipos:
        df = df[grupos.isin(tipos)]
    if quienes:
        df = df[df["usuario"].isin(quienes)]
    return df


def _excel(df, nombre: str, clave: str, etiqueta: str = "⬇️ Descargar Excel") -> None:
    tabla = df[["fecha", "usuario", "puesto", "tipo", "mensaje", "estado", "area", "procesa", "cambio_el", "finalizado_el",
                "archivado_el"]].copy()
    tabla["estado"] = tabla["estado"].map(lambda e: ESTADOS.get(e, e))
    tabla = tabla.rename(columns={
        "fecha": "Mandado el", "usuario": "De", "puesto": "Puesto", "tipo": "Qué es", "mensaje": "Mensaje",
        "estado": "Estado", "area": "Área", "procesa": "Quién lo procesa / Observaciones", "cambio_el": "Último cambio", "finalizado_el": "Finalizado el", "archivado_el": "Archivado el"})
    rango = registro.rango_de_fechas(tabla["Mandado el"])
    titulo = f"{nombre} {rango}".strip()
    # El archivo se llama como el botón y con la fecha del día: "Reportes sin procesar - 02-12-2026.xlsx"
    # (pedido de Edu, 2/12/2026). Adentro, el título dice de qué días son los reportes.
    archivo = f"{nombre} - {registro.ahora():%d-%m-%Y}.xlsx"
    st.download_button(etiqueta, exportar.diferido(registro.a_excel, tabla, titulo), archivo,
                       "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", key=f"xlsx_{clave}",
                       use_container_width=True, help="Se baja una planilla de Excel (.xlsx) para abrir o imprimir")
    # 🖨️ Imprimir y PDF de la misma lista, con íconos clásicos (pedido de Omar, 4/12/2026).
    exportar.botones(tabla, titulo, archivo.removesuffix(".xlsx"), f"german_{clave}")


def _leyenda() -> str:
    import estados_reporte
    return estados_reporte.leyenda()


# Como A Registrar de las farmacéuticas (pedido de Edu, 4/12/2026): arriba cuántos hay para resolver, los reportes
# agrupados por día en desplegables (Hoy, Ayer, Miércoles 02/12...), los días atrasados en rojo con "⏰ N días", y
# abajo, en 🧰 Más herramientas de la bandeja, los filtros, el Excel y la ayuda.
# Un color por tipo de reporte, que se distingan entre sí (pedido de Edu, 4/12/2026): (fuerte, suave).
COLOR_TIPO = {
    "🚫 Faltante": ("#DC2626", "#FEE2E2"),
    "📦 Pedido de reposición": ("#2563EB", "#DBEAFE"),
    "💡 Sugerencia": ("#CA8A04", "#FEF9C3"),
    "🧴 Pedido reposición insumos": ("#EA580C", "#FFEDD5"),
    "⚠️ Incidencia": ("#EA580C", "#FFEDD5"),  # reportes viejos
    "💰 Reclamo diferencias en haberes/hs extras": ("#059669", "#D1FAE5"),
    "🧾 Datos clientes Zafiro": ("#7C3AED", "#EDE9FE"),
    "📝 Otro": ("#475569", "#E2E8F0"),
}
PALABRAS_TIPO = [("falt", "🚫 Faltante"), ("repos", "📦 Pedido de reposición"), ("suger", "💡 Sugerencia"),
                 ("insumo", "🧴 Pedido reposición insumos"), ("incid", "⚠️ Incidencia"), ("haber", "💰 Reclamo diferencias en haberes/hs extras"),
                 ("reclam", "💰 Reclamo diferencias en haberes/hs extras"), ("zafiro", "🧾 Datos clientes Zafiro")]


def color_de_tipo(tipo: str) -> tuple[str, str]:
    """(color fuerte, color suave) del tipo; los nombres viejos o parecidos se reconocen por palabra."""
    if tipo in COLOR_TIPO:
        return COLOR_TIPO[tipo]
    bajo = str(tipo or "").lower()
    for palabra, nombre in PALABRAS_TIPO:
        if palabra in bajo:
            return COLOR_TIPO[nombre]
    return COLOR_TIPO["📝 Otro"]


ESTILO_BANDEJA = """<style>
.cabeza-rep { border: 2px solid; border-left-width: 8px; border-radius: 12px; padding: .6rem .8rem; margin-bottom: .4rem; }
.tipo-rep { font-size: 1.35rem; font-weight: 800; line-height: 1.2; margin-bottom: .4rem; }
.chips-rep { display: flex; flex-wrap: wrap; gap: .35rem; }
.chip-rep { background: #ffffffcc; border: 1px solid #d6d3d1; border-radius: 1rem; padding: .15rem .6rem;
  font-size: 1rem; font-weight: 700; color: #374151; }
.estado-rep { font-size: 1.1rem; font-weight: 700; color: #374151; margin: .2rem 0 .4rem; }
[class*="st-key-procesar_"] button { border: 2px solid #EA580C !important; background: #FFF7ED !important;
  min-height: 3rem; border-radius: 12px !important; }
[class*="st-key-procesar_"] button p { font-size: 1.15rem !important; font-weight: 800; color: #C2410C; }
/* Bandeja estilo correo (27/12/2026): menú corto, lista y reporte; en el celular, o la lista o el reporte. */
.st-key-menu_bandeja button { justify-content: flex-start; min-height: 2.6rem; border-radius: 10px !important; }
.st-key-menu_bandeja button > div { width: 100%; justify-content: flex-start !important; }
.st-key-menu_bandeja button p { font-weight: 700; text-align: left; }
.st-key-menu_bandeja [data-testid="stPopover"] button { border-radius: 10px !important; font-weight: 700; }
.st-key-lista_reportes [data-testid="stButton"] button { justify-content: flex-start; text-align: left; width: 100%;
  min-height: 3.6rem; height: auto; padding: .5rem .8rem; border-radius: 10px; background: #fff;
  border: 1px solid #E5E7EB; }
.st-key-lista_reportes [data-testid="stButton"] button > div { width: 100%; justify-content: flex-start !important; }
.st-key-lista_reportes [data-testid="stButton"] button > div > span { width: 100%; }
.st-key-lista_reportes [data-testid="stButton"] button [data-testid="stMarkdownContainer"] { width: 100%; text-align: left; }
.st-key-lista_reportes [data-testid="stButton"] button p { font-size: 1rem; font-weight: 500; text-align: left;
  white-space: normal; line-height: 1.35; }
.st-key-lista_reportes [class*="st-key-fila_sel_"] button { background: #F5F0FF !important; border-color: #7C3AED !important; }
[class*="st-key-rapidas_"] button { border-radius: 999px; min-height: 2rem; padding: .1rem .7rem; background: #FAF7FF;
  border: 1px solid #DDD6FE; }
[class*="st-key-formu_"] label p, [class*="st-key-formu_"] [data-testid="stWidgetLabel"] p { font-size: 1.1rem !important; }
[class*="st-key-formu_"] input { font-size: 1.1rem !important; min-height: 3rem; }
[class*="st-key-formu_"] [data-testid="stCheckbox"] { min-height: 2.8rem; display: flex; align-items: center; }
[class*="st-key-formu_"] [data-testid="stFormSubmitButton"] button { min-height: 3.6rem; }
[class*="st-key-formu_"] [data-testid="stFormSubmitButton"] button p { font-size: 1.2rem !important; font-weight: 800; }
.st-key-detalle_bandeja, [class*="st-key-pedido_"], [class*="st-key-formu_"] {
  position: relative; z-index: 2; background: rgba(255, 255, 255, .97) !important; border-radius: 14px; }  /* nada de sol ni logo detrás de lo que se trabaja */
[class*="st-key-borrar_"] button, .st-key-barra_mensaje button { min-height: 3rem; }
.st-key-barra_mensaje { scroll-margin-top: 5.5rem; }
.paso-cab { font-size: 1.15rem; font-weight: 800; color: #374151; }
[class*="st-key-paso"] { border-top: 1px solid #E5E7EB; padding-top: .3rem; }
[class*="st-key-paso"].paso-plegado .paso-cab { cursor: pointer; background: #F3F4F6; border-radius: 10px; padding: .55rem .8rem; font-weight: 700; }
[class*="st-key-paso"].paso-plegado > *:not(:first-child) { display: none !important; }
.paso-lapiz { float: right; opacity: .6; }
@media (max-width: 640px) {  /* celular: el mensaje y «Guardar y enviar» entran juntos en pantalla (360 x 740) */
  [class*="st-key-formu_"] [data-testid="stFormSubmitButton"] { position: fixed !important; left: 0; right: 0; bottom: 0; z-index: 60;
    padding: .5rem 1rem calc(.5rem + env(safe-area-inset-bottom)); background: #fff; box-shadow: 0 -4px 14px rgba(0,0,0,.18); }
  [class*="st-key-formu_"] { margin-bottom: 4.5rem; }
  .cabeza-rep { padding: .35rem .6rem !important; }
  .tipo-rep { font-size: 1.2rem !important; margin-bottom: .2rem !important; }
  .chips-rep { gap: .25rem !important; }
  .chip-rep { padding: .1rem .55rem !important; font-size: 1rem !important; }
  .st-key-barra_mensaje { flex-wrap: nowrap !important; gap: .4rem !important; }
  .st-key-barra_mensaje button { padding: 0 .7rem !important; }
}
[class*="st-key-formu_"] [data-testid="stFormSubmitButton"] { position: sticky; bottom: 0; z-index: 5; background: #fff; padding: .4rem 0 .2rem; }
[class*="st-key-borrar_"] button p, .st-key-barra_mensaje button p { font-size: 1.05rem !important; }
.st-key-menu_bandeja button p { white-space: nowrap; }
@media (max-width: 640px) {
  .st-key-menu_bandeja { flex-direction: row !important; flex-wrap: wrap; gap: .4rem !important; }
  .st-key-menu_bandeja button { min-height: 2.2rem; padding: .1rem .6rem; }
  .st-key-menu_bandeja button p { font-size: 1rem !important; }
  .st-key-menu_bandeja > div { width: auto !important; flex: 0 0 auto; }
}
.env-fila { background: #fff; border: 1px solid #E5E7EB; border-radius: 10px; padding: .5rem .8rem; margin: .35rem 0; }
.env-cab { display: flex; justify-content: space-between; gap: .5rem; flex-wrap: wrap; font-size: 1rem; }
.env-tit { color: #374151; font-size: 1rem; }
.env-txt { color: #111827; margin-top: .15rem; }
.vista-general { font-size: 1rem; line-height: 1.45; }
.vista-general .vg-rep { border-left: 6px solid; border-radius: 8px; padding: .35rem .6rem; margin: .35rem 0;
  background: #ffffffcc; }
.vista-general .vg-cab { font-weight: 800; }
.vista-general .vg-det { color: #374151; font-size: 1rem; }
.st-key-herramientas_bandeja summary p { font-weight: 700; }
</style>"""
def _cuanto_corto(horas: float) -> str:
    if horas < 1:
        return "hace <1 h"
    return f"hace {int(horas)} h" if horas < 24 else f"hace {int(horas // 24)} d"


def _quien_corto(usuario: str) -> str:
    """'Yesica Guzmán' → 'Yesica G.'"""
    partes = (usuario or "").split()
    return f"{partes[0]} {partes[1][0]}." if len(partes) > 1 else (partes[0] if partes else "—")


def _orden_de_la_lista(df, nav: str):
    """Como Gmail: por fecha de recepción, lo más nuevo arriba, en una sola lista (el estado va como etiqueta en cada tarjeta).
    Atrasados es la excepción: el que más espera, primero (para eso está esa carpeta)."""
    if df.empty:
        return df
    d = df.iloc[::-1].copy() if nav != "atrasados" else df.copy()  # a igual minuto, el último guardado va primero
    d["_horas"] = d["fecha"].map(lambda f: horas_esperando(f) or 0)
    return d.sort_values("_horas", ascending=(nav != "atrasados"), kind="stable").drop(columns=["_horas"])


def _grupo_de_la_lista(p) -> str:
    """Para ordenar y rotular la lista: 🚨 urgentes, los que esperan respuesta y los que están en proceso."""
    if p.estado == registro.FINALIZADO:
        return ""
    if getattr(p, "urgente", "") == "si":
        return "urgente"
    return "espera" if p.estado in (registro.NUEVO, registro.VISTO) else "proceso"


ROTULOS_GRUPO = {"urgente": "🚨 Urgentes", "espera": "⏳ Esperan respuesta", "proceso": "🔧 En proceso"}
PALABRAS_ESTADO = {"enviado": "Nuevo", "visto": "Visto", "proceso": "En proceso", "resuelto": "Resuelto", "sin_respuesta": "Atrasado"}
COLORES_AVATAR = ["#7C3AED", "#2563EB", "#0E9F6E", "#D97706", "#DB2777", "#0891B2", "#65A30D", "#9333EA"]


def _fila_html(p, elegido: bool, marcada: bool, dibujos: dict | None = None) -> str:
    """Un reporte al estilo Gmail: redondel con la inicial, nombre, cuánto hace, tipo, renglón del mensaje y etiquetas con palabras.
    Sin leer (nuevo) = en negrita y fondo blanco; ya visto = letra normal y fondo apenas más suave."""
    import estados_reporte
    finalizado = p.estado == registro.FINALIZADO
    horas = horas_esperando(p.fecha)
    clave = estados_reporte.clave(p.estado, horas, bool(p.archivado_el))
    color = estados_reporte.ESTADOS[clave][0]
    nombre = _quien_corto(p.usuario)
    cuando = _fecha_corta(p.fecha) if finalizado or horas is None else _cuanto_corto(horas)
    etiquetas = ""
    if getattr(p, "urgente", "") == "si" and not finalizado:
        etiquetas += '<span class="pl" style="background:#DC2626">🚨 Urgente</span>'
    etiquetas += f'<span class="pl" style="background:{color}">{PALABRAS_ESTADO[clave]}</span>'
    if not finalizado and horas is not None and horas >= 48 and clave != "sin_respuesta":
        etiquetas += '<span class="pl" style="background:#DC2626">⏰ Atrasado</span>'
    if not finalizado and p.estado in (registro.EN_PROCESO, registro.PROCESADO) and getattr(p, "agregado_el", ""):
        h_dato, h_cambio = horas_esperando(p.agregado_el), horas_esperando(getattr(p, "cambio_el", "") or "")
        if h_dato is not None and (h_cambio is None or h_dato < h_cambio):  # escribió de nuevo después del último cambio
            etiquetas += '<span class="pl" style="background:#2563EB">💬 Dato nuevo</span>'
    estrella = '<span class="fl-est">⭐</span>' if getattr(p, "estrella", "") == "si" else ""
    cls = ("fl-nuevo" if p.estado == registro.NUEVO else "fl-leido") + (" fl-sel" if elegido else "") + (" fl-marcada" if marcada else "")
    fondo = "#16A34A" if marcada else COLORES_AVATAR[sum(map(ord, p.usuario or "?")) % len(COLORES_AVATAR)]
    dibujo = (dibujos or {}).get(p.usuario)
    if marcada:
        redondel = "✓"
    elif dibujo:  # el dibujo de la persona que ya tiene la app; la inicial solo si no hay
        redondel = f'<img src="data:image/svg+xml;base64,{dibujo}" alt="">'
        fondo = "#FFFFFF"
    else:
        redondel = html.escape((nombre[:1] or "?").upper())
    return (f'<div class="fl {cls}" style="border-left-color:{color_de_tipo(p.tipo)[0]}">'
            f'<div class="fl-av" style="background:{fondo}">{redondel}</div>'
            f'<div class="fl-cuerpo"><div class="fl-l1"><span class="fl-nombre">{html.escape(nombre)}</span>'
            f'<span class="fl-fecha">{estrella}{html.escape(cuando)}</span></div>'
            f'<div class="fl-l2">{html.escape(p.tipo)}</div>'
            f'<div class="fl-l3">{html.escape(resumen_del_mensaje(p, 70).removeprefix("💬 "))}</div>'
            f'<div class="fl-pls">{etiquetas}</div></div></div>')


def _dibujos_de(usuarios_reportes) -> dict:
    """{usuario del reporte: dibujo en base64} para el redondel de cada fila (solo de quienes tienen dibujo)."""
    import avatar_propio
    import quien_sos
    try:
        todos = avatar_propio.con_propios(quien_sos.cargar_usuarios())
        dib = quien_sos._dibujos(todos)
    except Exception:
        return {}
    salida = {}
    for u in set(usuarios_reportes):
        n = quien_sos.usuario_de(u or "", todos)
        if n and dib.get(n):
            salida[u] = dib[n]
    return salida


def _leidos_varios(ids: list[str]) -> None:
    """Marca como leídos (vistos) varios reportes juntos."""
    df = registro.leer_pedidos()
    nuevos = [i for i in ids if i in set(df[df["estado"] == registro.NUEVO]["id"])]
    n = registro.cambiar_estado_pedidos(nuevos, registro.VISTO) if nuevos else 0
    for i in ids:
        st.session_state.pop(f"multi_{i}", None)
    st.session_state["bandeja_multi"] = False
    st.session_state["aviso_german"] = f"👁 {n} reporte(s) marcados como leídos."


def _actualizar_multi() -> None:
    ss = st.session_state
    ss["bandeja_multi"] = any(ss.get(k) for k in _claves_multi())


def _claves_multi() -> list[str]:
    return [k for k in list(st.session_state) if k.startswith("multi_") and k not in ("multi_resolver", "multi_cancelar", "multi_leidos")]


def _alternar_marca(id_pedido: str) -> None:
    ss = st.session_state
    ss[f"multi_{id_pedido}"] = not ss.get(f"multi_{id_pedido}")
    _actualizar_multi()


def _tocar_redondel(id_pedido: str) -> None:
    """Tocar el redondel de un reporte empieza a elegir varios (como en Gmail)."""
    _alternar_marca(id_pedido)


def _cancelar_multi() -> None:
    ss = st.session_state
    for k in _claves_multi():
        ss.pop(k, None)
    ss["bandeja_multi"] = False


def _carpetas(cuentas: dict, nav: str, prefijo: str) -> None:
    """Las carpetas como el menú de Gmail: un renglón por carpeta, ícono, nombre y número a la derecha; la elegida, con color y negrita."""
    for k, etiqueta in MENU_BANDEJA:
        icono, _, nombre = etiqueta.partition(" ")
        with st.container(key=f"ov_car_{prefijo}{k}"):
            st.markdown(f'<div class="car {"car-sel" if k == nav else ""}"><span class="car-ic">{icono}</span>'
                        f'<span class="car-n">{html.escape(nombre)}</span><span class="car-c">{cuentas[k]}</span></div>',
                        unsafe_allow_html=True)
            st.button(f"{etiqueta}  {cuentas[k]}", key=f"nav{'m' if prefijo else ''}_{k}", on_click=_ir_menu, args=(k,),
                      help="Más de 48 h sin que se resuelvan." if k == "atrasados" else None)


ESTILO_LISTA = """<style>
/* Lista de la bandeja al estilo Gmail (Edu, 28/12/2026). Cada fila es una tarjeta (HTML) con un botón invisible encima. */
[class*="st-key-ov_"] { position: relative; }
[class*="st-key-ov_"] [class*="st-key-fila_"], [class*="st-key-ov_"] [class*="st-key-nav"] { position: absolute !important; inset: 0; z-index: 3; margin: 0 !important; width: 100% !important; height: 100% !important; }
[class*="st-key-ov_"] [class*="st-key-av_"] { position: absolute !important; left: 0; top: 0; width: 4.2rem; height: 100%; z-index: 4; margin: 0 !important; }
[class*="st-key-ov_"] [data-testid="stButton"] { position: absolute !important; inset: 0; width: 100% !important; height: 100% !important; }
[class*="st-key-ov_"] button { position: absolute !important; inset: 0; width: 100% !important; height: 100% !important; min-height: 0 !important;
  opacity: 0; cursor: pointer; padding: 0 !important; }
.fl { display: flex; gap: .7rem; padding: .7rem .8rem; border-radius: 14px; border-left: 6px solid #d1d5db; margin: .15rem 0;
      border: 1px solid #E5E7EB; border-left-width: 6px; }
.fl-nuevo { background: #FFFFFF; } .fl-nuevo .fl-nombre, .fl-nuevo .fl-l2 { font-weight: 800; color: #111827; }
.fl-leido { background: #F3F4F6; } .fl-leido .fl-nombre { font-weight: 500; color: #374151; }
@media (min-width: 641px) { .fl-sel { background: #EDE9FE !important; border-color: #7C3AED !important; border-left-color: #7C3AED !important; } }
.fl-marcada { background: #DCFCE7 !important; border-color: #16A34A !important; }
.fl-av { flex: 0 0 2.7rem; height: 2.7rem; border-radius: 50%; color: #fff; font-weight: 800; font-size: 1.25rem; display: flex;
         align-items: center; justify-content: center; }
.fl-marcada .fl-av { font-size: 1.6rem; }
.fl-av img { width: 100%; height: 100%; border-radius: 50%; object-fit: cover; }
.fl-cuerpo { flex: 1 1 auto; min-width: 0; }
.fl-l1 { display: flex; justify-content: space-between; gap: .5rem; align-items: baseline; }
.fl-nombre { font-size: 1.1rem; } .fl-fecha { font-size: 1rem; color: #4B5563; white-space: nowrap; }
.fl-est { margin-right: .3rem; }
.fl-l2 { font-size: 1rem; color: #374151; } .fl-l3 { font-size: 1rem; color: #4B5563; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.fl-pls { display: flex; flex-wrap: wrap; gap: .3rem; margin-top: .3rem; }
.pl { color: #fff; font-size: .92rem; font-weight: 700; padding: .05rem .6rem; border-radius: 1rem; }
.fl-sec { font-size: 1rem; font-weight: 800; color: #4B5563; margin: .7rem .2rem .1rem; }
.car { display: flex; align-items: center; gap: .7rem; padding: .65rem .9rem; border-radius: 0 28px 28px 0; font-size: 1.1rem; color: #1F2937; }
.car-ic { font-size: 1.3rem; } .car-n { flex: 1 1 auto; } .car-c { font-weight: 700; color: #4B5563; }
.car-sel { background: #E9D5FF; font-weight: 800; color: #4C1D95; } .car-sel .car-c { color: #4C1D95; }
/* fondo liso detrás de la lista y de las carpetas: nada de nubes, luna ni logo que distraigan */
.st-key-panel_lista, .st-key-menu_bandeja { background: #F7F7FA; border-radius: 16px; padding: .5rem; position: relative; z-index: 2; }
.st-key-barra_multi { background: #EDE9FE; border-radius: 12px; padding: .4rem .6rem; align-items: center; flex-wrap: nowrap !important; gap: .4rem !important; }
.st-key-barra_multi button { padding: .2rem .45rem !important; white-space: nowrap; }
.st-key-barra_multi p { margin: 0; }
.st-key-barra_multi p { white-space: nowrap; }
/* PC y celular */
.st-key-menu_cel { display: none; }
@media (max-width: 640px) {
  .st-key-menu_pc { display: none !important; } .st-key-menu_cel { display: block; }
  .st-key-menu_bandeja { z-index: 20 !important; flex-direction: row !important; flex-wrap: wrap; align-items: flex-start; gap: .4rem !important; }
  .st-key-menu_bandeja > *:has(.st-key-menu_cel) { flex: 1 1 0; min-width: 0; }
  .st-key-menu_bandeja > *:has([class*="st-key-mas_bandeja"]) { flex: 0 0 auto; }
  [class*="st-key-mas_bandeja"] button p { font-size: 0 !important; }  /* en el celular, solo el ícono 📊: la barra de carpetas usa el ancho */
  [class*="st-key-mas_bandeja"] button p::first-letter { font-size: 1.6rem; }
  .st-key-desplegar_carpetas { display: none; }
  .st-key-panel_lista { padding-bottom: 5.5rem; }
  .st-key-nav_redactar_cel { position: fixed !important; left: 1rem; bottom: 1rem; z-index: 60; width: auto !important; }
  .st-key-nav_redactar_cel button { border-radius: 28px; min-height: 3.4rem; padding: 0 1.4rem; font-size: 1.15rem; box-shadow: 0 4px 14px rgba(0,0,0,.3); }
  [class*="st-key-exp_carpetas"] summary p { font-size: 1.15rem !important; font-weight: 800; }
}
</style>"""


def _etiqueta_fila(p) -> str:
    """El reporte en la lista: quién, qué es, hace cuánto y de qué se trata (en dos renglones)."""
    finalizado = p.estado == registro.FINALIZADO
    arriba = [p.tipo, _quien_corto(p.usuario)]
    if getattr(p, "urgente", "") == "si" and not finalizado:
        arriba.insert(0, "🚨")
    horas = None if finalizado else horas_esperando(p.fecha)
    import estados_reporte
    icono = estados_reporte.visual(p.estado, horas_esperando(p.fecha), bool(p.archivado_el))[1]
    arriba.append(f"{icono} {_cuanto_corto(horas)}" if horas is not None else f"{icono} {_fecha_corta(p.fecha)}")
    abajo = resumen_del_mensaje(p, 48).removeprefix("💬 ")
    linea = " · ".join(arriba)
    if p.estado == registro.NUEVO:
        linea = f"**{linea}**"  # lo nuevo, en negrita (como un correo sin leer)
    return linea + "  \n" + abajo


def _resolver_varios(ids: list[str]) -> None:
    """Pasa varios reportes juntos a Resueltos (pedido de Edu, 27/12/2026)."""
    n = registro.cambiar_estado_pedidos(list(ids), registro.FINALIZADO)
    for i in ids:
        st.session_state.pop(f"multi_{i}", None)
    st.session_state["aviso_german"] = f"🏁 Pasaron {n} reporte(s) a Resueltos."


def _al_tildar_estrella(id_pedido: str) -> None:
    registro.marcar_estrella(id_pedido, bool(st.session_state.get(f"estrella_{id_pedido}")))


def _elegir(id_pedido: str) -> None:
    st.session_state["bandeja_sel"] = id_pedido
    st.session_state["bandeja_apertura"] = st.session_state.get("bandeja_apertura", 0) + 1
    st.session_state["bandeja_abierto"] = True  # en el celular se abre el reporte en toda la pantalla


def _volver_a_la_lista() -> None:
    st.session_state["bandeja_abierto"] = False


def _ir_a(vista: str | None) -> None:
    st.session_state["bandeja_vista"] = vista


def _ir_menu(clave: str) -> None:
    st.session_state["bandeja_nav"] = clave
    st.session_state["bandeja_abierto"] = False
    st.session_state["bandeja_vista"] = None
    st.session_state["bandeja_plegada"] = True  # elegida la carpeta, el menú se pliega y deja lugar para trabajar (Edu, 27/12)


def _desplegar_carpetas() -> None:
    st.session_state["bandeja_plegada"] = False


def _vecino(ids: list[str], actual: str, paso: int) -> None:
    """◂ Anterior / Siguiente ▸ sin volver a la lista."""
    i = ids.index(actual) + paso
    if 0 <= i < len(ids):
        st.session_state["bandeja_sel"] = ids[i]
        st.session_state["bandeja_apertura"] = st.session_state.get("bandeja_apertura", 0) + 1


def _menu_mas(activos, sin_procesar, sin_finalizar, base):
    """📊 Excel y más: lo poco usado, en un solo lugar (pedido de Edu, 27/12/2026). Devuelve la lista ya filtrada."""
    with st.popover("📊 Excel y más", key="mas_bandeja"):
        st.button(f"📋 Vista general ({len(activos)})", key="ir_general", use_container_width=True,
                  on_click=_ir_a, args=("general",),
                  help="Todos los reportes en lista compacta, por persona o faltantes repetidos.")
        st.button("📊 Trabajar con Excel", key="ir_excel", use_container_width=True, on_click=_ir_a, args=("excel",),
                  help="Completar estado, área y quién lo procesa en una tabla y confirmar.")
        st.button("📈 Seguimientos de Precios", key="ir_seguimientos", use_container_width=True, on_click=_ir_a,
                  args=("seguimientos",), help="Quién usó Gestión de Precios y qué carteles faltan imprimir.")
        with st.expander("📥 Descargar Excel, imprimir o PDF", key="descargas_bandeja"):
            if not sin_procesar.empty:
                _excel(sin_procesar, "Reportes sin procesar", "sin_procesar", f"📥 Reportes sin procesar ({len(sin_procesar)})")
            if not sin_finalizar.empty:
                _excel(sin_finalizar, "Reportes sin finalizar", "sin_finalizar", f"🔧 Reportes sin finalizar ({len(sin_finalizar)})")
            _excel(activos, "Todos los reportes a Germán", "todos", f"📋 Todos los reportes ({len(activos)})")
        with st.expander("🔎 Filtrar la lista (sector, qué es, quién)", key="herramientas_bandeja"):
            vista = _filtrar(base, "bandeja") if not base.empty else base
        st.markdown("**🎨 Qué significan los colores**",
                    help=f"Cada reporte tiene el color de su estado: {_leyenda()}. "
                         "Los que llevan más de 2 días sin que nadie los vea se ponen en rojo.")
    return vista


def _vista_aparte(vista: str, activos) -> None:
    """Las vistas que ocupan toda la pantalla: se entra desde 📊 Excel y más y se vuelve a la bandeja."""
    import informe_precios
    import trabajar_excel

    st.button("◀ Volver a la bandeja", key="volver_bandeja", on_click=_ir_a, args=(None,))
    if vista == "general":
        st.markdown(f"#### 📋 Vista general ({len(activos)})",
                    help="Todos los reportes, del más nuevo al más viejo, en una línea cada uno.")
        _vista_general(activos)
    elif vista == "excel":
        trabajar_excel.boton(trabajar_excel.GERMAN, "Bandeja de Germán",
                             lambda: trabajar_excel.hojas_german(registro.leer_pedidos(), areas()), "Germán", "german")
    else:
        informe_precios.mostrar("german")  # 📊 quién usó Precios y qué falta imprimir (pedido de Edu, 2/12/2026)


# ------------------------------------------------------------ Redactar y Enviados (Edu, 27/12/2026)
OPCIONES_PARA = {"persona": "👤 Una persona", "sector": "🏢 Un sector", "todos": "👥 Todo el equipo"}


def _destinos() -> tuple[list[str], list[str]]:
    """Personas y sectores (puestos) a quienes Germán puede escribirle; él mismo no figura."""
    gente = [p for p in personal.cargar() if p.get("puesto") != "ROC"]
    return sorted(p["nombre"] for p in gente), sorted({p["puesto"] for p in gente if p.get("puesto")})


def _enviar_mensaje() -> None:
    ss = st.session_state
    tipo = ss.get("redactar_tipo") or "persona"
    para = ss.get("redactar_persona") if tipo == "persona" else ss.get("redactar_sector")
    try:
        fila = registro.mandar_mensaje(tipo, para or "", ss.get("redactar_texto", ""), ss.get("redactar_asunto", ""))
    except registro.PlanillaOcupada:
        ss["redactar_error"] = "⏳ La planilla de Google está ocupada. Probá de nuevo en unos segundos: no se perdió lo que escribiste."
        return
    if not fila:
        ss["redactar_error"] = "Escribí el mensaje antes de enviarlo."
        return
    ss.pop("redactar_error", None)
    for k in ("redactar_texto", "redactar_asunto"):
        ss[k] = ""
    ss["aviso_german"] = f"🚀 Mensaje enviado a {fila['para']}. Le llega al chat de la app, con la campanita."
    _ir_menu("enviados")


def _redactar() -> None:
    """✏️ Mensaje nuevo: a una persona, a un sector o a todo el equipo, sin que haya un reporte antes."""
    st.markdown("#### ✏️ Mensaje nuevo", help="Le llega a esa persona en el chat de la app, con la campanita. "
                "Para contestar un reporte, abrilo en Recibidos y tocá Responder.")
    personas, sectores = _destinos()
    tipo = st.segmented_control("Para", list(OPCIONES_PARA), default="persona", key="redactar_tipo",
                                format_func=OPCIONES_PARA.get) or "persona"
    if tipo == "persona":
        st.selectbox("Persona", personas, key="redactar_persona", placeholder="Elegí a quién", index=None)
    elif tipo == "sector":
        st.selectbox("Sector", sectores, key="redactar_sector", placeholder="Elegí el sector", index=None)
    st.text_input("Asunto (opcional)", key="redactar_asunto", placeholder="Ej.: Cambio de horario del sábado")
    st.text_area("Mensaje", key="redactar_texto", height=140, placeholder="Escribí acá lo que querés decirle")
    listo = tipo == "todos" or bool(st.session_state.get("redactar_persona" if tipo == "persona" else "redactar_sector"))
    if st.session_state.get("redactar_error"):
        st.error(st.session_state["redactar_error"])
    c1, c2 = st.columns(2)
    c1.button("🚀 Enviar", key="redactar_enviar", type="primary", use_container_width=True, disabled=not listo,
              on_click=_enviar_mensaje)
    c2.button("Cancelar", key="redactar_cancelar", use_container_width=True, on_click=_ir_menu, args=("recibidos",))
    st.caption("🔔 Le llega en el chat de la app, con la campanita.")


def _recordar(id_mensaje: str) -> None:
    n = registro.recordar_mensaje(id_mensaje)
    st.session_state["aviso_german"] = (f"🔔 Les volví a avisar a {n} persona(s) que faltaban." if n else
                                        "Ya les avisaste hoy (como mucho una vez por día) o no falta nadie.")


def _responder_charla(id_mensaje: str, persona: str) -> None:
    texto = st.session_state.get(f"charla_{id_mensaje}", "")
    if registro.contestar_mensaje(id_mensaje, "Germán", texto, de_german=True, persona=persona):
        st.session_state[f"charla_{id_mensaje}"] = ""


def _respuestas_a_mis_mensajes() -> None:
    """💬 Lo que contestaron las personas a los mensajes de Germán, dentro de la misma charla (arriba de Recibidos)."""
    pendientes = [m for m in registro.leer_mensajes().itertuples()
                  if m.para_tipo == "persona" and registro.lineas_de_charla(m.charla)
                  and registro.lineas_de_charla(m.charla)[-1][1] != "Germán"]
    if not pendientes:
        return
    with st.container(key="respuestas_mensajes"):
        st.markdown(f"**💬 {len(pendientes)} contestaron a un mensaje tuyo**")
        for m in pendientes:
            with st.expander(f"{_quien_corto(m.para)} · {m.asunto or m.mensaje[:30]}", expanded=True, key=f"charla_exp_{m.id}"):
                st.markdown(f"**Vos:** {html.escape(m.mensaje)}")
                for fecha, quien, texto in registro.lineas_de_charla(m.charla):
                    st.markdown(f"**{'Vos' if quien == 'Germán' else _quien_corto(quien)}:** {html.escape(texto)}")
                st.text_input("↩️ Tu respuesta", key=f"charla_{m.id}", placeholder="Escribí y tocá Responder")
                st.button("↩️ Responder", key=f"charla_env_{m.id}", type="primary", use_container_width=True,
                          on_click=_responder_charla, args=(m.id, m.para))


def _enviados(pedidos) -> None:
    """📤 Lo que Germán le escribió al equipo: respuestas a reportes y mensajes nuevos, con quién ya lo leyó y quién no."""
    from datetime import datetime

    import estados_reporte

    def _f(t):
        try:
            return datetime.strptime(t, registro.FORMATO_FECHA)
        except Exception:
            return datetime(2000, 1, 1)

    items = []
    for p in pedidos[pedidos["respuesta"] != ""].itertuples():
        leido = bool(p.leido_el) and _f(p.leido_el) >= _f(p.respuesta_el)
        items.append((_f(p.respuesta_el), f"Para: {_quien_corto(p.usuario)}", f"Re: {p.tipo} · {resumen_del_mensaje(p, 40).removeprefix('💬 ')}",
                      p.respuesta, leido, None))
    for m in registro.leer_mensajes().itertuples():
        items.append((_f(m.fecha), "Para: " + (m.para if m.para_tipo != "persona" else _quien_corto(m.para)),
                      m.asunto or "Mensaje nuevo", m.mensaje, bool(m.leido_por), m))
    st.markdown("#### 📤 Enviados", help="Lo que le escribiste al equipo. Punto gris: enviado. Punto azul: ya lo leyó. "
                "En los avisos a un sector o a todos, ves quiénes tocaron «Entendido 👍» y a quiénes les falta.")
    if not items:
        st.info("Todavía no enviaste nada. Contestá un reporte o tocá ✏️ Redactar.")
        return
    for fecha, para, titulo, texto, leido, m in sorted(items, key=lambda i: i[0], reverse=True)[:50]:
        color, punto, palabra = estados_reporte.ESTADOS["visto" if leido else "enviado"]
        palabra = "Leído" if leido else "Enviado"
        extra = ""
        if m is not None and m.para_tipo != "persona":
            filaa = {"para_tipo": m.para_tipo, "para": m.para, "entendido_por": m.entendido_por}
            todos = registro.destinatarios(filaa)
            faltan = registro.faltan_entender(filaa)
            palabra = f"👍 {len(todos) - len(faltan)} de {len(todos)} entendieron"
            extra = f'<div class="env-txt" style="color:#6B7280;">Faltan: {html.escape(", ".join(_quien_corto(n) for n in faltan[:5]))}{f" y {len(faltan) - 5} más" if len(faltan) > 5 else ""}</div>' if faltan else ""
        charla = ""
        if m is not None and m.para_tipo == "persona":
            charla = "".join(f'<div class="env-txt" style="color:#5B21B6;">↩️ {html.escape("Vos" if q == "Germán" else _quien_corto(q))}: {html.escape(t)}</div>'
                             for _, q, t in registro.lineas_de_charla(m.charla))
        st.markdown(
            f'<div class="env-fila" style="border-left:5px solid {color};"><div class="env-cab"><b>{html.escape(para)}</b>'
            f'<span style="color:{color};font-weight:700;">{punto} {html.escape(palabra)} · {fecha.strftime("%d/%m %H:%M")}</span></div>'
            f'<div class="env-tit">{html.escape(titulo)}</div><div class="env-txt">{html.escape(texto)}</div>{charla}{extra}</div>',
            unsafe_allow_html=True)
        if m is not None and m.para_tipo != "persona" and registro.faltan_entender(
                {"para_tipo": m.para_tipo, "para": m.para, "entendido_por": m.entendido_por}) and (registro.ahora().replace(tzinfo=None) - fecha).total_seconds() >= 24 * 3600:
            st.button("🔔 Recordarles a los que faltan", key=f"recordar_{m.id}", on_click=_recordar, args=(m.id,),
                      help="Les vuelve a prender la campanita solo a ellos. Como mucho una vez por día.")


MENU_BANDEJA = [("recibidos", "📥 Recibidos"), ("atrasados", "⏰ Atrasados"), ("proceso", "🔧 En proceso"),
                ("estrella", "⭐ Para ver después"), ("enviados", "📤 Enviados"), ("finalizados", "✅ Resueltos")]


def bandeja(clave: str) -> None:
    """Bandeja estilo correo con Redactar, Recibidos, Enviados (pedido de Edu, 27/12/2026): menú corto a la izquierda,
    la lista de reportes al medio (lo urgente y lo que más espera, primero) y el reporte elegido entero a la derecha.
    En el celular: el menú arriba en fila, la lista, y al tocar un reporte se abre en toda la pantalla."""
    if not pedir_clave(clave):
        return
    aviso = st.session_state.pop("aviso_german", None)
    if aviso:
        st.info(aviso)
    import informe_precios

    st.markdown(ESTILO_BANDEJA, unsafe_allow_html=True)
    try:
        activos = registro.leer_pedidos()
    except registro.PlanillaOcupada:
        st.error("⏳ La planilla de Google está ocupada en este momento y no pude traer los reportes. "
                 "Esperá unos segundos y volvé a abrir la bandeja. No se perdió nada.")
        if st.button("🔄 Probar otra vez", key="reintentar_bandeja"):
            st.rerun()
        return
    try:  # recibos de sueldo que se borran solos en unos días (sin nombres): aviso para resolver el reclamo o guardarlos aparte
        import fotos_reportes
        por_vencer = [i for i in fotos_reportes.recibos_por_vencer() if i in set(activos["id"])]
        if por_vencer:
            st.warning(f"⏳ {len(por_vencer)} recibo{'s' if len(por_vencer) > 1 else ''} de sueldo se borra{'n' if len(por_vencer) > 1 else ''} solo"
                       f"{'s' if len(por_vencer) > 1 else ''} en {fotos_reportes.DIAS_AVISO} días o menos (tope de 2 meses). "
                       "Si ya lo resolviste, finalizá el reclamo; si no, guardá lo que necesites antes.")
    except Exception:
        pass
    sin_procesar = activos[activos["estado"].isin([registro.NUEVO, registro.VISTO])]
    sin_finalizar = activos[activos["estado"] != registro.FINALIZADO]
    finalizados = activos[activos["estado"] == registro.FINALIZADO]
    en_proceso = activos[activos["estado"].isin([registro.EN_PROCESO, registro.PROCESADO])]
    # Recibidos muestra solo lo que falta atender (Edu, 28/12/2026); para que también incluya lo «En proceso», poner True.
    RECIBIDOS_INCLUYE_EN_PROCESO = False
    recibidos = sin_finalizar if RECIBIDOS_INCLUYE_EN_PROCESO else sin_procesar
    atrasados = sin_finalizar[[(horas_esperando(f) or 0) >= 48 for f in sin_finalizar["fecha"]]]
    if activos.empty and registro.leer_mensajes().empty:
        st.info("No hay pedidos ni novedades en la bandeja. 🎉")
        informe_precios.mostrar("german")
        return
    if st.session_state.get("bandeja_vista"):
        _vista_aparte(st.session_state["bandeja_vista"], activos)
        return
    nav = st.session_state.get("bandeja_nav")
    if nav not in [k for k, _ in MENU_BANDEJA] + ["redactar"]:
        nav = st.session_state["bandeja_nav"] = "recibidos"
    con_estrella = sin_finalizar[sin_finalizar["estrella"] == "si"]
    cuentas = {"recibidos": len(recibidos), "atrasados": len(atrasados), "proceso": len(en_proceso), "estrella": len(con_estrella),
               "enviados": int((activos["respuesta"] != "").sum()) + len(registro.leer_mensajes()), "finalizados": len(finalizados)}
    abierto_cel = bool(st.session_state.get("bandeja_abierto")) and nav in ("recibidos", "atrasados", "proceso", "finalizados")
    # Plegado (Edu, 27/12/2026): elegida la carpeta se pliega el menú; elegido un mensaje se pliega también la lista y el
    # mensaje ocupa todo el ancho. Es solo CSS sobre lo que ya se dibuja: no suma ninguna lectura de la planilla.
    plegada = bool(st.session_state.get("bandeja_plegada")) and nav not in ("redactar", "enviados")
    col = ".st-key-cols_bandeja > [data-testid='stLayoutWrapper'] > [data-testid='stHorizontalBlock'] > [data-testid='stColumn']"
    reglas = ""
    if abierto_cel:
        reglas = (f"{col}:nth-child(1), {col}:nth-child(2) {{ display: none !important; }} "
                  f"{col}:nth-child(3) {{ flex: 1 1 100% !important; width: 100% !important; }}")
    elif plegada:  # (solo en PC: en el celular las carpetas ya son una barra)
        reglas = ("@media (min-width: 641px) {" + f"{col}:nth-child(1) {{ display: none !important; }} "
                  f"{col}:nth-child(2) {{ flex: 6 1 0 !important; width: auto !important; min-width: 0 !important; }} "
                  f"{col}:nth-child(3) {{ flex: 8 1 0 !important; width: auto !important; min-width: 0 !important; }}" + "}")
    st.markdown("<style>" + reglas + "@media (max-width: 640px) {"
                + ("" if abierto_cel else f"{col}:nth-child(3) {{ display: none !important; }}")
                + "}</style>", unsafe_allow_html=True)
    if plegada and not abierto_cel:
        etiqueta_actual = dict(MENU_BANDEJA).get(nav, "")
        st.button(f"📂 Carpetas · {etiqueta_actual} {cuentas.get(nav, '')}", key="desplegar_carpetas", on_click=_desplegar_carpetas,
                  help="Muestra otra vez todas las carpetas.")
    st.markdown(ESTILO_LISTA, unsafe_allow_html=True)
    st.markdown("### 📬 Bandeja de Germán", help="Recibidos: lo que falta atender, lo más nuevo arriba, como Gmail. Lo que está en proceso, en su carpeta. "
                "Tocá uno para verlo entero y contestarlo. Tocando el redondel de un reporte elegís varios. "
                "✏️ Redactar es para escribirle a alguien sin que haya un reporte.")
    with st.container(key="cols_bandeja"):
        c_menu, c_lista, c_detalle = st.columns([3, 6, 8], gap="medium")
    with c_menu, st.container(key="menu_bandeja"):
        with st.container(key="menu_pc"):  # PC: las carpetas siempre a la vista, como el menú de Gmail
            st.button("✏️ Redactar", key="nav_redactar", type="primary", use_container_width=True, on_click=_ir_menu, args=("redactar",))
            _carpetas(cuentas, nav, "")
        with st.container(key="menu_cel"):  # celular: una sola barra con la carpeta elegida; al tocarla se abren todas
            icono_actual, _, nombre_actual = dict(MENU_BANDEJA).get(nav, "✏️ Redactar").partition(" ")
            with st.expander(f"{icono_actual} {nombre_actual} · {cuentas.get(nav, '')}", key=f"exp_carpetas_{nav}"):
                _carpetas(cuentas, nav, "m_")
            st.button("✏️ Redactar", key="nav_redactar_cel", type="primary", on_click=_ir_menu, args=("redactar",))
        base_activa = {"recibidos": recibidos, "atrasados": atrasados, "proceso": en_proceso, "estrella": con_estrella,
                       "finalizados": finalizados}.get(nav, recibidos)
        vista = _menu_mas(activos, sin_procesar, sin_finalizar, base_activa)
    if nav in ("redactar", "enviados"):
        with c_lista:
            _redactar() if nav == "redactar" else _enviados(activos)
        return
    if base_activa.empty:
        with c_lista:
            if nav == "recibidos":
                _respuestas_a_mis_mensajes()
            st.info({"finalizados": "Todavía no hay reportes resueltos.", "atrasados": "🎉 Nada atrasado.",
                     "proceso": "No hay reportes en proceso.",
                     "estrella": "No marcaste nada con ⭐. Abrí un reporte y tocá «Para ver después»."}.get(
                         nav, "🎉 No hay reportes para resolver. Todo al día."))
        return
    if vista.empty:
        with c_lista:
            st.info("Con esos filtros no queda ningún reporte. Cambialos en 📊 Excel y más.")
        return
    with c_lista, st.container(key="panel_lista"):  # fondo liso: nada de nubes ni logo detrás de lo que se lee
        if nav == "recibidos":
            _respuestas_a_mis_mensajes()
        vista = vista_general.buscador(vista, ["usuario", "tipo", "mensaje", "area", "procesa", "respuesta"], "bandeja",
                                       "Tafirol, Silvia")
        if vista.empty:
            return
        lista = _orden_de_la_lista(vista, nav)
        ids = list(lista["id"])
        if st.session_state.get("bandeja_sel") not in ids:
            st.session_state["bandeja_sel"] = ids[0]
        elegido = st.session_state["bandeja_sel"]
        puede_varios = nav != "finalizados"
        marcadas = [i for i in ids if st.session_state.get(f"multi_{i}")] if puede_varios else []
        multi = bool(marcadas) and puede_varios
        if multi:  # como en Gmail: arriba «2 elegidos» con lo que se puede hacer
            with st.container(horizontal=True, key="barra_multi"):
                st.markdown(f"**{len(marcadas)} elegido{'s' if len(marcadas) > 1 else ''}**")
                st.button("Resolver", key="multi_resolver", type="primary", on_click=_resolver_varios, args=(marcadas,),
                          help="Pasa los elegidos a Resueltos.")
                st.button("Leído", key="multi_leidos", on_click=_leidos_varios, args=(marcadas,),
                          help="Los marca como vistos sin resolverlos.")
                st.button("✖", key="multi_cancelar", on_click=_cancelar_multi, help="Cancelar la elección")
        cuantos = st.session_state.get("bandeja_n", 30)
        dibujos = _dibujos_de(lista.head(cuantos)["usuario"])
        for p in lista.head(cuantos).itertuples():
            with st.container(key=f"ov_fila_{p.id}"):
                st.markdown(_fila_html(p, p.id == elegido, bool(st.session_state.get(f"multi_{p.id}")), dibujos), unsafe_allow_html=True)
                st.button(_etiqueta_fila(p), key=f"fila_{'sel_' if p.id == elegido else ''}{p.id}",
                          on_click=_alternar_marca if multi else _elegir, args=(p.id,))
                if puede_varios:
                    st.button("Elegir", key=f"av_{p.id}", on_click=_tocar_redondel, args=(p.id,),
                              help="Tocá el redondel para elegir varios")
        if len(lista) > cuantos:
            if st.button(f"⬇️ Ver {min(len(lista) - cuantos, 30)} más (quedan {len(lista) - cuantos})", key="bandeja_ver_mas",
                         use_container_width=True):
                st.session_state["bandeja_n"] = cuantos + 30
                st.rerun()
    with c_detalle, st.container(key="detalle_bandeja"):
        if abierto_cel:  # Anterior y Siguiente, para pasar de uno al otro sin volver a la lista
            pos = ids.index(elegido)
            # En el celular el mensaje abre arriba de todo: baja solo hasta «Volver a la lista» (cada vez que cambia el mensaje).
            components.html("<script>(function(){var d=window.parent.document;var k='" + f"{elegido}-{st.session_state.get('bandeja_apertura', 0)}" + "';"
                            "if(window.parent.__ultimoMensaje===k)return;window.parent.__ultimoMensaje=k;"
                            "if(window.parent.innerWidth>900)return;"
                            "var n=0,t=setInterval(function(){var b=d.querySelector('.st-key-barra_mensaje');"
                            "if(b){b.scrollIntoView({block:'start'});clearInterval(t);}if(++n>20)clearInterval(t);},150);})();</script>",
                            height=0)
            with st.container(horizontal=True, key="barra_mensaje"):  # (no columnas: el plegado por CSS cuenta las columnas)
                st.button("◂ Volver a la lista", key="volver_lista", on_click=_volver_a_la_lista, type="primary")
                st.button("◂", key="vecino_ant", help="Mensaje anterior", on_click=_vecino, args=(ids, elegido, -1), disabled=pos == 0)
                st.button("▸", key="vecino_sig", help="Mensaje siguiente", on_click=_vecino, args=(ids, elegido, 1), disabled=pos == len(ids) - 1)
        _detalle(next(p for p in lista.itertuples() if p.id == elegido))


FILTROS_GENERAL = {"sin_finalizar": "🔧 Sin finalizar", "todos": "📚 Todos", "persona": "👥 Por persona",
                   "repetidos": "🔁 Faltantes repetidos"}


def _de_la_semana(df):
    """Los reportes de los últimos 7 días (hoy incluido)."""
    import pandas as pd
    from datetime import timedelta

    dias = pd.to_datetime(df["fecha"].astype(str).str[:10], format="%d/%m/%Y", errors="coerce").dt.date
    return df[dias >= registro.ahora().date() - timedelta(days=6)]


def _reportes_por_persona(df) -> None:
    """👥 Cuántos reportes mandó cada uno en la semana y en qué estado están (pedido de Edu, 7/12/2026)."""
    semana = _de_la_semana(df)
    if semana.empty:
        st.info("En los últimos 7 días no llegaron reportes.")
        return
    st.markdown(f"**📅 Últimos 7 días: {len(semana)} reporte(s)**")
    filas = []
    for quien, suyos in sorted(semana.groupby(semana["usuario"].replace("", "—")), key=lambda g: -len(g[1])):
        cuenta = suyos["estado"].value_counts()
        estados = " · ".join(f"{ESTADOS.get(e, e)} {n}" for e, n in cuenta.items())
        tipos = " · ".join(f"{t} {n}" for t, n in suyos["tipo"].value_counts().items())
        filas.append({"quien": quien, "html": f'<div class="vg-rep" style="border-color:#475569;">'
                      f'<div class="vg-cab">👤 {html.escape(quien)} · {len(suyos)} reporte(s)</div>'
                      f'<div class="vg-det">{html.escape(estados)}</div><div class="vg-det">{html.escape(tipos)}</div></div>'})
    import pandas as pd

    tabla = vista_general.buscador(pd.DataFrame(filas), ["quien"], "german_persona", "nombre")
    st.markdown('<div class="vista-general">' + "".join(tabla["html"]) + "</div>", unsafe_allow_html=True)


def _faltantes_repetidos(df) -> None:
    """🔁 Productos que se reportaron como faltante más de una vez (pedido de Edu, 7/12/2026)."""
    import pandas as pd

    vistos: dict[str, dict] = {}
    for p in df[df["tipo"] == "🚫 Faltante"].itertuples():
        productos, _ = partir_mensaje(p.mensaje)
        for item in productos:
            nombre = (item.get("nombre") or "").strip()
            if not nombre or nombre == "(sin nombre)":
                continue
            dato = vistos.setdefault(nombre.upper(), {"nombre": nombre, "veces": 0, "quienes": set(), "ultima": "",
                                                      "abiertos": 0})
            dato["veces"] += 1
            dato["quienes"].add(p.usuario or "—")
            dato["ultima"] = max(dato["ultima"], str(p.fecha)[6:10] + str(p.fecha)[3:5] + str(p.fecha)[:2] + str(p.fecha)[11:])
            dato["abiertos"] += p.estado != registro.FINALIZADO
    repetidos = sorted((d for d in vistos.values() if d["veces"] > 1), key=lambda d: -d["veces"])
    if not repetidos:
        st.info("🎉 Ningún producto se reportó como faltante más de una vez.")
        return
    st.markdown(f"**🔁 {len(repetidos)} producto(s) reportados como faltante más de una vez**")
    filas = []
    for d in repetidos:
        u = d["ultima"]
        ultima = f"{u[6:8]}/{u[4:6]} {u[8:13]}".strip()
        abiertos = f" · 🔧 {d['abiertos']} sin finalizar" if d["abiertos"] else " · 🏁 todos finalizados"
        filas.append({"nombre": d["nombre"], "quienes": ", ".join(sorted(d["quienes"])),
                      "html": f'<div class="vg-rep" style="border-color:#DC2626;">'
                      f'<div class="vg-cab" style="color:#DC2626;">🚫 {html.escape(d["nombre"])} · {d["veces"]} veces</div>'
                      f'<div class="vg-det">👤 {html.escape(", ".join(sorted(d["quienes"])))} · último {ultima}{abiertos}</div></div>'})
    tabla = vista_general.buscador(pd.DataFrame(filas), ["nombre", "quienes"], "german_repetidos", "producto o nombre")
    st.markdown('<div class="vista-general">' + "".join(tabla["html"]) + "</div>", unsafe_allow_html=True)


def _vista_general(df) -> None:
    """Lista compacta, como "Lo último que mandaste": tipo · quién · fecha · estado y el detalle debajo."""
    if df.empty:
        st.info("Todavía no hay reportes.")
        return
    filtro = st.segmented_control("Mostrar", list(FILTROS_GENERAL), default="sin_finalizar", key="general_filtro",
                                  format_func=FILTROS_GENERAL.get, label_visibility="collapsed")
    if filtro == "persona":
        _reportes_por_persona(df)
        return
    if filtro == "repetidos":
        _faltantes_repetidos(df)
        return
    if filtro != "todos":
        df = df[df["estado"] != registro.FINALIZADO]
    if df.empty:
        st.info("🎉 No hay reportes sin finalizar.")
        return
    df = vista_general.buscador(df, ["tipo", "usuario", "mensaje", "area", "procesa", "estado", "fecha"], "german",
                                "producto o nombre")
    if df.empty:
        return
    filas = []
    for p in df.iloc[::-1].itertuples():
        fuerte, _ = color_de_tipo(p.tipo)
        estado = ESTADOS.get(p.estado, p.estado)
        extras = (" · 🚨 <b>URGENTE</b>" if getattr(p, "urgente", "") == "si" and p.estado != registro.FINALIZADO else "")
        extras += " · 📸" if p.foto else ""
        detalle = "<br>".join(html.escape(l.strip()) for l in str(p.mensaje or "").split("\n") if l.strip())
        proceso = " · ".join(([f"🏢 {html.escape(p.area)}"] if p.area else []) + ([f"👤 {html.escape(p.procesa)}"] if p.procesa else []))
        filas.append(f'<div class="vg-rep" style="border-color:{fuerte};">'
                     f'<div class="vg-cab" style="color:{fuerte};">{html.escape(p.tipo)} · '
                     f'{html.escape(p.usuario or "")} · {_fecha_corta(p.fecha)} · {html.escape(estado)}{extras}</div>'
                     f'<div class="vg-det">{detalle}</div>'
                     + (f'<div class="vg-det">{proceso}</div>' if proceso else "") + "</div>")
    st.markdown('<div class="vista-general">' + "".join(filas) + "</div>", unsafe_allow_html=True)


def olvidar_persona() -> None:
    """Al abrir Reportes a Germán no queda nadie elegido: se vuelven a ver los dibujos de todos."""
    for k in [k for k in st.session_state if k == "pedido_de" or str(k).startswith("pedido_de_")]:
        st.session_state[k] = None


def _estilo_pestanas() -> str:
    """Pestañas grandes, una en cada punta; la Bandeja con el dibujo de Germán (pedido de Edu, 2/12/2026)."""
    import base64

    import quien_sos

    ruta = quien_sos.IMAGENES / "avatares" / "german_roc.svg"
    dibujo = base64.b64encode(ruta.read_bytes()).decode() if ruta.exists() else ""
    # Streamlit nuevo arma las pestañas con [role=tablist] y [role=tab] (no son <button>).
    t = ".st-key-cuerpo_german [role='tablist']"
    tab = "[role='tab']"
    return ("<style>"
            f"{t} {{ display: flex !important; justify-content: space-between; gap: .5rem; width: 100%; }}"
            f"{t} {tab} {{ flex: 1 1 0; display: flex; justify-content: center; align-items: center;"
            f" padding: .7rem .4rem; border-radius: .8rem .8rem 0 0; }}"
            f"{t} {tab} p {{ font-size: 1.08rem !important; font-weight: 700; }}"
            f"{t} {tab}:last-of-type {{ background: #fdeee4; }}"
            f"{t} {tab}:first-of-type {{ background: #f3ecf6; }}"
            + (f"{t} {tab}:last-of-type p::before {{ content: ''; display: inline-block; width: 1.9rem;"
               f" height: 1.9rem; margin-right: .35rem; vertical-align: middle;"
               f" background: url('data:image/svg+xml;base64,{dibujo}') center / contain no-repeat; }}" if dibujo else "")
            + "</style>")


def _salir_de_la_bandeja() -> None:
    st.session_state["german_ok"] = False


def mostrar(usuarios: dict, clave: str, abrir_bandeja: bool = False, con_bandeja: bool = True,
            con_reporte: bool = True, solo_bandeja: bool | None = None) -> None:
    """con_bandeja / con_reporte / solo_bandeja: según el perfil con que se entró (perfiles.py, 4/12/2026).
    solo_bandeja None = sin perfil: como antes (con la clave de Germán puesta, solo la bandeja)."""
    if solo_bandeja is None:
        solo_bandeja = bool(clave and st.session_state.get("german_ok"))
    if con_bandeja and (not con_reporte or solo_bandeja):
        # Germán ya puso su clave: ve solo su bandeja, sin "Hacer un reporte" (pedido de Edu, 2/12/2026).
        # Edu, 19/12/2026: menos hueco entre el Asistente y el saludo.
        st.markdown("<style>.st-key-hola_german { margin-top: -1.4rem; }</style>", unsafe_allow_html=True)
        with st.container(key="hola_german"):
            c1, c2 = st.columns([3, 2], vertical_alignment="center")
        if not st.session_state.get("perfil"):  # con perfil, el saludo ya va arriba de todo (app.py, 30/12/2026)
            c1.markdown("### 👋 Hola, Germán")
        if not st.session_state.get("perfil"):  # con perfil, el Salir es el de arriba de todo
            c2.button("🚪 Salir", key="salir_bandeja", use_container_width=True, on_click=_salir_de_la_bandeja,
                      help="Vuelve a pedir la clave y muestra otra vez Hacer un reporte")
        with st.container(key="bandeja_german"):
            bandeja(clave)
        return
    st.subheader("📢📬 Reportes a Germán ROC")
    if not con_bandeja:  # el perfil no ve la bandeja: solo mandar un reporte
        mandar(usuarios)
        return
    st.markdown(_estilo_pestanas(), unsafe_allow_html=True)
    nombres = ["📢 Hacer un reporte", "Bandeja de Germán"]
    try:
        tab_mandar, tab_bandeja = st.tabs(nombres, default=nombres[1] if abrir_bandeja else nombres[0])
    except TypeError:  # Streamlit viejo, sin "default"
        tab_mandar, tab_bandeja = st.tabs(nombres)
    with tab_mandar:
        mandar(usuarios)
    with tab_bandeja, st.container(key="bandeja_german"):  # los carteles de acá son con Germán
        bandeja(clave)
