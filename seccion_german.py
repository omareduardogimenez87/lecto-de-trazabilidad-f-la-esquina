"""Sección "📬 Pedidos para Germán" (pedido de Edu, 30/11/2026).

- Cualquiera del equipo le manda a Germán (Repo/Carga) un faltante, un pedido de reposición,
  una sugerencia o una incidencia. Se guarda con la fecha y quién lo mandó.
- Germán entra a su bandeja con su contraseña (clave_german en Secrets), ve todo junto o por sector,
  le marca el estado (👀 Visto, 🔧 En proceso, 📋 Procesado, 🏁 Finalizado), archiva y elimina.
- Mientras no está finalizado, cada pedido cambia de color cada 24 hs, como alerta.

Los datos se guardan con lector/registro.py (pestaña "Pedidos Germán" de la planilla).
"""

from __future__ import annotations

import hmac

import streamlit as st
import streamlit.components.v1 as components

from lector import personal, registro

TIPOS_FOTO = ["jpg", "jpeg", "png", "webp"]

# 🎤 Dictar el mensaje por voz (como en el Asistente): usa el reconocimiento de voz del navegador
# (Chrome en Android lo trae). Lo dictado se agrega al final de lo que ya está escrito.
# Si el navegador no lo tiene, no aparece el 🎤 y se puede usar el micrófono del teclado del celular.
SCRIPT_VOZ_PEDIDO = """
<script>
const doc = window.parent.document;
const win = window.parent;
const Reconocer = win.SpeechRecognition || win.webkitSpeechRecognition;
// Estilo del 🎤 y de la animación "Escuchando…" (pedido de Edu, 30/11/2026).
if (!doc.getElementById('estilo-voz-pedido')) {
  const e = doc.createElement('style'); e.id = 'estilo-voz-pedido';
  e.textContent = `
    .voz-pedido { display:flex; align-items:center; gap:.6rem; flex-wrap:wrap; margin:.35rem 0 .2rem; }
    .voz-pedido button { padding:.45rem 1rem; border-radius:999px; border:1px solid #8B5A9E; background:#fff;
      color:#31333f; font-size:1rem; cursor:pointer; }
    .voz-pedido button.grabando { background:#c62f3f; border-color:#c62f3f; color:#fff; font-weight:700;
      animation: voz-latido 1.1s ease-in-out infinite; }
    .voz-pedido .escuchando { display:none; align-items:center; gap:.45rem; color:#c62f3f; font-weight:600; }
    .voz-pedido.activo .escuchando { display:inline-flex; }
    .voz-pedido .ondas { display:inline-flex; align-items:flex-end; gap:3px; height:18px; }
    .voz-pedido .ondas i { width:4px; background:#c62f3f; border-radius:2px; animation: voz-onda .9s ease-in-out infinite; }
    .voz-pedido .ondas i:nth-child(2) { animation-delay:.15s; } .voz-pedido .ondas i:nth-child(3) { animation-delay:.3s; }
    .voz-pedido .ondas i:nth-child(4) { animation-delay:.45s; }
    @keyframes voz-onda { 0%,100% { height:4px; } 50% { height:18px; } }
    @keyframes voz-latido { 0%,100% { box-shadow:0 0 0 0 rgba(198,47,63,.55); } 50% { box-shadow:0 0 0 8px rgba(198,47,63,0); } }
    .st-key-mensaje_german textarea.dictando { border-color:#c62f3f !important; box-shadow:0 0 0 2px rgba(198,47,63,.25) !important; }`;
  doc.head.appendChild(e);
}
function escribir(caja, texto) {
  const setter = Object.getOwnPropertyDescriptor(win.HTMLTextAreaElement.prototype, 'value').set;
  setter.call(caja, texto);
  caja.dispatchEvent(new Event('input', { bubbles: true }));
}
function poner() {
  const caja = doc.querySelector('.st-key-mensaje_german textarea');
  if (!Reconocer || !caja || doc.querySelector('.voz-pedido')) return;
  const fila = doc.createElement('div'); fila.className = 'voz-pedido';
  const b = doc.createElement('button'); b.type = 'button'; b.textContent = '🎤 Dictar el mensaje';
  const aviso = doc.createElement('span'); aviso.className = 'escuchando';
  aviso.innerHTML = '<span class="ondas"><i></i><i></i><i></i><i></i></span> Escuchando… hablá ahora';
  fila.append(b, aviso);
  let r = null, base = '';
  function terminar() {
    fila.classList.remove('activo'); b.classList.remove('grabando'); b.textContent = '🎤 Dictar el mensaje';
    const c = doc.querySelector('.st-key-mensaje_german textarea');
    if (c) { c.classList.remove('dictando'); c.focus(); setTimeout(() => c.blur(), 60); }  // así la app toma el texto
    r = null;
  }
  b.onclick = () => {
    if (r) { r.stop(); return; }  // ✅ Listo: termina el dictado
    const c = doc.querySelector('.st-key-mensaje_german textarea');
    base = c.value ? c.value.trimEnd() + ' ' : '';
    r = new Reconocer(); r.lang = 'es-AR'; r.continuous = true; r.interimResults = true;
    fila.classList.add('activo'); b.classList.add('grabando'); b.textContent = '✅ Listo';
    c.classList.add('dictando');
    r.onresult = (e) => {
      // Lo que va diciendo se escribe en vivo en el mensaje.
      let final = '', parcial = '';
      for (let i = 0; i < e.results.length; i++) {
        if (e.results[i].isFinal) final += e.results[i][0].transcript; else parcial += e.results[i][0].transcript;
      }
      const caja2 = doc.querySelector('.st-key-mensaje_german textarea');
      if (caja2) escribir(caja2, (base + final + parcial).replace(/\\s+/g, ' '));
    };
    r.onend = terminar;
    r.onerror = terminar;
    r.start();
  };
  caja.closest('.st-key-mensaje_german').appendChild(fila);
}
poner();
new MutationObserver(poner).observe(doc.body, {childList: true, subtree: true});
</script>
"""


# Foto y escaneo en una sola línea de botones chicos, como los de Leer fotos (pedido de Edu, 30/11/2026).
ESTILO_ADJUNTOS = """
<style>
.st-key-adjuntos_german [data-testid="stHorizontalBlock"] { flex-wrap: nowrap !important; gap: .4rem; }
.st-key-adjuntos_german [data-testid="stColumn"] { flex: 1 1 0 !important; min-width: 0 !important; width: auto !important; }
.st-key-adjuntos_german [data-testid="stFileUploaderDropzoneInstructions"],
.st-key-adjuntos_german [data-testid="stFileChip"],
.st-key-adjuntos_german [data-testid="stFileChips"] > div:not(:has(button[aria-label="Add files"])) { display: none !important; }
.st-key-adjuntos_german section { padding: 0; background: transparent; border: none; display: block; }
.st-key-adjuntos_german section > span, .st-key-adjuntos_german [data-testid="stFileChips"],
.st-key-adjuntos_german [data-testid="stFileChips"] > *, .st-key-adjuntos_german section button {
  display: block; width: 100%; max-width: none; }
.st-key-adjuntos_german section button { min-height: 2.7rem; font-size: 0 !important; border-radius: .6rem;
  border: 1px solid rgba(49, 51, 63, .2); background: #fff; color: #31333f !important; opacity: 1 !important; padding: 0 .2rem; }
.st-key-adjuntos_german section button * { display: none !important; }
.st-key-adjuntos_german section button::before { font-size: .95rem; white-space: nowrap; }
[class*="st-key-g_camara_"] section button { background: #c62f3f !important; border-color: #c62f3f !important; color: #fff !important; }
[class*="st-key-g_camara_"] section button::before { content: "📷 Foto"; }
[class*="st-key-g_galeria_"] section button::before { content: "🖼️ Galería"; }
[class*="st-key-g_escanear_"] section button::before { content: "▌▌▌ Código"; }
</style>
"""
# La cámara y el escáner abren directo la cámara trasera del celular; la galería, las fotos guardadas.
SCRIPT_ADJUNTOS = """
<script>
const doc = window.parent.document;
function ajustar() {
  doc.querySelectorAll('[class*="st-key-g_camara_"] input[type=file], [class*="st-key-g_escanear_"] input[type=file]').forEach(i => {
    if (i.getAttribute('capture') !== 'environment') i.setAttribute('capture', 'environment');
    if (i.getAttribute('accept') !== 'image/*') i.setAttribute('accept', 'image/*');
  });
  doc.querySelectorAll('[class*="st-key-g_galeria_"] input[type=file]').forEach(i => {
    if (i.getAttribute('accept') !== 'image/*') i.setAttribute('accept', 'image/*');
  });
}
ajustar();
new MutationObserver(ajustar).observe(doc.body, {childList: true, subtree: true});
</script>
"""


def _adjuntos() -> None:
    """Una línea opcional: 📷 Foto · 🖼️ Galería (se adjunta al pedido) · ▌▌▌ Código (escanea el código del producto)."""
    ronda = st.session_state.setdefault("ronda_adjuntos_german", 0)
    st.markdown(ESTILO_ADJUNTOS, unsafe_allow_html=True)
    st.caption("Opcional: adjuntá una foto o escaneá el código de barras o QR del producto.")
    with st.container(key="adjuntos_german"):
        c1, c2, c3 = st.columns(3)
        with c1, st.container(key=f"g_camara_{ronda}"):
            camara = st.file_uploader("Foto", type=TIPOS_FOTO, key=f"camara_german_{ronda}", label_visibility="collapsed")
        with c2, st.container(key=f"g_galeria_{ronda}"):
            galeria = st.file_uploader("Galería", type=TIPOS_FOTO, key=f"galeria_german_{ronda}", label_visibility="collapsed")
        with c3, st.container(key=f"g_escanear_{ronda}"):
            codigo = st.file_uploader("Código", type=TIPOS_FOTO, key=f"escaneo_german_{ronda}", label_visibility="collapsed")
    components.html(SCRIPT_ADJUNTOS, height=0)
    foto = camara or galeria
    if foto is not None or codigo is not None:
        st.session_state["ronda_adjuntos_german"] = ronda + 1
        if foto is not None:
            _guardar_foto(foto)
        if codigo is not None:
            _leer_codigo(codigo)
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
        st.session_state["pedido_foto"] = registro.foto_chica(foto.getvalue())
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


def _leer_codigo(foto) -> None:
    """▌▌▌ Lee el código de barras o QR del producto: queda anotado en el pedido (la foto no se guarda)."""
    from lector.imagen import abrir, leer_codigos_de_producto

    with st.spinner("Leyendo el código…"):
        try:
            codigos = leer_codigos_de_producto(abrir(foto))
        except Exception:
            codigos = []
    if not codigos:
        st.session_state["escaneo_mal"] = True
        return
    codigo = codigos[0]
    nombre, id_ = datos_del_codigo(codigo)
    st.session_state["escaneado"] = {"codigo": codigo, "nombre": nombre, "id": id_}


TIPOS = ["🚫 Faltante", "📦 Pedido de reposición", "💡 Sugerencia", "⚠️ Incidencia", "📝 Otro"]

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

def elegir_persona(key: str, titulo: str = "¿Quién lo manda?", desde_app: str = "",
                   placeholder: str = "Escribí tu nombre o sobrenombre (ej. Yesi, Gasti, Flor)") -> dict | None:
    """Lista del personal (personal.json). Se ve "Nombre Apellido · Puesto", sin los sobrenombres, pero se
    puede escribir el nombre de pila, el nombre completo o el sobrenombre ("Gasti", "Majo") y tocar Enter:
    la app encuentra a la persona. Devuelve la persona elegida ({nombre, sobrenombres, puesto}) o None."""
    lista = personal.cargar()
    por_etiqueta = {personal.etiqueta(p): p for p in lista}
    if desde_app:  # el nombre tocado arriba en la app ("Yessi") ya deja elegida a la persona
        p = personal.buscar(desde_app, lista)
        if p:
            st.session_state[key] = personal.etiqueta(p)

    escrito = st.session_state.get(key)
    if escrito and escrito not in por_etiqueta:  # escribió un sobrenombre o parte del nombre y tocó Enter
        p = personal.buscar(escrito, lista)
        if p:
            st.session_state[key] = personal.etiqueta(p)
        else:
            st.session_state.pop(key, None)
            st.warning(f"No encontré a «{escrito}». Probá con tu nombre o elegilo de la lista.")

    elegida = st.selectbox(titulo, list(por_etiqueta), index=None, key=key, placeholder=placeholder,
                           accept_new_options=True)
    if elegida and elegida not in por_etiqueta:  # recién escrito: se reconoce en la próxima vuelta
        st.rerun()
    return por_etiqueta.get(elegida)


# ------------------------------------------------------------ 📦 pedido de reposición: producto por producto
# Pedido de Edu (30/11/2026): nombre del producto, ID, código de barras, cantidad y otros, en vez de escribir
# todo en el mensaje. Se pueden cargar varios productos en el mismo pedido.
# Mismos campos para Faltante (pedido de Edu, 30/11/2026).
TIPOS_CON_PRODUCTOS = ("🚫 Faltante", "📦 Pedido de reposición")
CAMPOS_REPO = [("nombre", "Nombre del producto"), ("id", "ID"), ("codigo", "Código de barras"), ("cantidad", "Cantidad (stock actual)"),
               ("otros", "Otros")]


def linea_de_producto(item: dict) -> str:
    """'TAFIROL DUO CPR X 10 · ID 0000044505 · Cód. 7790... · Stock actual 0 · urgente'."""
    partes = [item.get("nombre", "").strip() or "(sin nombre)"]
    if item.get("id"):
        partes.append(f"ID {item['id']}")
    if item.get("codigo"):
        partes.append(f"Cód. {item['codigo']}")
    if item.get("cantidad"):
        partes.append(f"Stock actual {item['cantidad']}")
    if item.get("otros"):
        partes.append(item["otros"].strip())
    return " · ".join(partes)


def _producto_en_carga() -> dict:
    r = st.session_state.get("ronda_repo", 0)
    valores = {c: st.session_state.get(f"repo_{c}_{r}") for c, _ in CAMPOS_REPO}
    item = {c: "" if v is None else str(v).strip() for c, v in valores.items()}  # stock 0 también cuenta
    if item["cantidad"].endswith(".0"):
        item["cantidad"] = item["cantidad"][:-2]
    return item if any(item.values()) else {}


def _productos_reposicion(tipo: str) -> None:
    lista = st.session_state.setdefault("repo_lista", [])
    r = st.session_state.setdefault("ronda_repo", 0)
    with st.container(border=True, key="repo_german"):
        st.markdown("**🚫 Productos que faltan**" if tipo == "🚫 Faltante" else "**📦 Productos a reponer**")
        st.caption("Completá lo que sepas (con ▌▌▌ Código se llena solo). Para pedir varios, tocá ➕ Agregar otro.")
        c1, c2 = st.columns([3, 2])
        c1.text_input("Nombre del producto", key=f"repo_nombre_{r}", placeholder="Ej.: Tafirol Duo x 10")
        c2.text_input("ID", key=f"repo_id_{r}", placeholder="Ej.: 0000044505")
        c3, c4 = st.columns([3, 2])
        c3.text_input("Código de barras", key=f"repo_codigo_{r}", placeholder="Ej.: 7790000000003")
        c4.number_input("Cantidad (stock actual)", min_value=0, step=1, value=None, key=f"repo_cantidad_{r}", placeholder="Ej.: 0")
        st.text_input("Otros", key=f"repo_otros_{r}", placeholder="Ej.: urgente, la de 20 ml, pedir 6")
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


def mandar(usuarios: dict | None = None) -> None:
    st.caption("Un faltante, un pedido de reposición, una sugerencia o una incidencia: le llega a Germán "
               "con tu nombre, tu puesto y la fecha.")
    persona = elegir_persona("pedido_de", desde_app=st.session_state.pop("pedido_de_app", "") or "")
    quien = persona["nombre"] if persona else None
    tipo = st.pills("¿Qué es?", TIPOS, selection_mode="single", key="pedido_tipo")
    es_repo = tipo in TIPOS_CON_PRODUCTOS
    _adjuntos()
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
    if es_repo:
        _productos_reposicion(tipo)
    if st.session_state.pop("foto_mal", False):
        st.warning("No pude abrir esa foto. Probá con otra.")
    if st.session_state.pop("escaneo_mal", False):
        st.warning("📷 No pude leer el código. Sacá la foto de cerca, derecha y con buena luz, o escribilo en el mensaje.")
    producto = st.session_state.get("pedido_producto", "")
    if producto:
        c1, c2 = st.columns([5, 1], vertical_alignment="center")
        c1.info(f"📦 **Producto:** {producto}")
        if c2.button("🧹", key="sacar_producto", help="Sacar el producto"):
            st.session_state.pop("pedido_producto", None)
            st.rerun()
    with st.container(key="mensaje_german"):
        st.text_area("Comentario (opcional)" if es_repo else "Mensaje", key="pedido_texto",
                     placeholder="Ej.: lo necesitamos para el lunes" if es_repo
                     else "Ej.: no hay más Ibupirac 600 x 10, quedan 2 cajas")
    components.html(SCRIPT_VOZ_PEDIDO, height=0)

    def enviar():
        texto = st.session_state.get("pedido_texto", "").strip()
        producto = st.session_state.pop("pedido_producto", "")
        if producto:
            texto = f"{texto}\n📦 Producto: {producto}".strip()
        if st.session_state.get("pedido_tipo") in TIPOS_CON_PRODUCTOS:
            productos = list(st.session_state.get("repo_lista", [])) + ([_producto_en_carga()] if _producto_en_carga() else [])
            if productos:
                texto = "\n".join(f"📦 {linea_de_producto(i)}" for i in productos) + (f"\n{texto}" if texto else "")
            st.session_state["repo_lista"] = []
            st.session_state["ronda_repo"] = st.session_state.get("ronda_repo", 0) + 1
        registro.guardar_pedido(persona["nombre"], st.session_state["pedido_tipo"], texto, persona["puesto"],
                                st.session_state.pop("pedido_foto", ""))
        st.session_state["pedido_texto"] = ""
        st.session_state["pedido_tipo"] = None
        st.session_state["pedido_enviado"] = True

    falta = ("elegí tu nombre" if not quien else "elegí qué es" if not tipo
             else ("cargá un producto, escaneá el código o sacá una foto" if es_repo
                   else "escribí el mensaje, escaneá el producto o sacá una foto")
             if not (st.session_state.get("pedido_texto", "").strip() or producto or st.session_state.get("pedido_foto")
                     or (es_repo and (st.session_state.get("repo_lista") or _producto_en_carga())))
             else "")
    st.button("📨 Mandar a Germán", type="primary", use_container_width=True, key="btn_pedido",
              on_click=enviar, disabled=bool(falta))
    if falta:
        st.caption(f"Para mandarlo: {falta}.")
    if st.session_state.pop("pedido_enviado", False):
        st.success("¡Listo! Germán ya lo tiene en su bandeja.")

    if quien:
        mios = registro.leer_pedidos()
        mios = mios[mios["usuario"] == quien].iloc[::-1].head(10)
        if not mios.empty:
            st.write(f"**Lo último que mandaste, {quien.split()[0]}:**")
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
    with st.form("form_clave_german", border=True):
        st.markdown("🔒 **Bandeja de Germán:** ingresá la contraseña")
        escrita = st.text_input("Contraseña", type="password", key="clave_german_txt")
        if st.form_submit_button("Entrar", type="primary", use_container_width=True):
            # Sin distinguir mayúsculas: el celular a veces pone la primera letra en mayúscula.
            if hmac.compare_digest(escrita.strip().lower().encode(), clave.strip().lower().encode()):
                st.session_state["german_ok"] = True
                st.rerun()
            st.error("Contraseña incorrecta.")
    return False


def _confirmar_y_borrar(clave: str, etiqueta: str, ids: list[str], aviso: str) -> None:
    """Botón de eliminar que pregunta antes (se borra para siempre)."""
    if not st.session_state.get(f"seguro_{clave}"):
        if st.button(etiqueta, key=f"{clave}_0", use_container_width=True):
            st.session_state[f"seguro_{clave}"] = True
            st.rerun()
        return
    st.error("¿Eliminar? Se borra para siempre y **no se puede deshacer**.")
    c1, c2 = st.columns(2)
    if c1.button("🗑️ Sí, eliminar", key=f"{clave}_si", type="primary", use_container_width=True):
        n = registro.eliminar_pedidos(ids)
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


def linea_de_proceso(p) -> str:
    """'🏢 Compras · 👤 María' (lo que cargó Germán al ponerlo en proceso), o vacío."""
    partes = ([f"🏢 **{p.area}**"] if p.area else []) + ([f"👤 {p.procesa}"] if p.procesa else [])
    return " · ".join(partes)


def _editar_proceso(p, abierto: bool) -> None:
    """Área a la que se deriva y quién lo procesa (observaciones). Se puede corregir después.
    Con "Otra" se escribe cuál (queda guardado como "Otra: …")."""
    with st.expander("🏢 Área y quién lo procesa" + ("" if (p.area or p.procesa) else " (completalo)"), expanded=abierto):
        lista = areas()
        actual, otra_actual = p.area, ""
        if actual.startswith("Otra:"):
            actual, otra_actual = "Otra", actual[5:].strip()
        elif actual and actual not in lista:
            lista.append(actual)
        area = st.selectbox("Área que lo procesa", lista, index=lista.index(actual) if actual in lista else None,
                            placeholder="Elegí el área", key=f"area_{p.id}")
        cual = ""
        if area == "Otra":
            cual = st.text_input("¿Cuál área?", otra_actual, key=f"otra_{p.id}", placeholder="Ej.: Droguería del Sud")
        procesa = st.text_input("¿Quién lo procesa? / Observaciones", p.procesa, key=f"procesa_{p.id}",
                                placeholder="Ej.: María, de Compras, lo pide el lunes")
        if st.button("💾 Guardar", key=f"guardar_proceso_{p.id}", use_container_width=True):
            guardar = f"Otra: {cual.strip()}" if area == "Otra" and cual.strip() else (area or "")
            registro.anotar_proceso(p.id, guardar, procesa)
            st.session_state["aviso_german"] = "💾 Quedó anotado el área y quién lo procesa."
            st.rerun()


def _ver_foto(texto: str, ancho: int = 220) -> None:
    import base64

    try:
        st.image(base64.b64decode(texto), width=ancho)
    except Exception:
        st.caption("📸 (no se pudo mostrar la foto)")


def _al_cambiar_estado(id_pedido: str) -> None:
    elegido = st.session_state.get(f"estado_{id_pedido}")
    # Tocar otra vez el estado marcado lo destilda: vuelve a "sin ver".
    registro.cambiar_estado_pedidos([id_pedido], elegido or registro.NUEVO)


def _tarjeta(p, archivado: bool) -> None:
    finalizado = p.estado == registro.FINALIZADO
    # Alerta por color: solo lo que está en la bandeja y no se finalizó.
    horas = None if (finalizado or archivado) else horas_esperando(p.fecha)
    espera = ""
    if horas is not None:
        color, _, emoji = color_de_espera(horas)
        st.markdown(f"<style>.st-key-pedido_{p.id} {{ border-left: 8px solid {color} !important; "
                    f"background: {color}18; }}</style>", unsafe_allow_html=True)
        espera = f" · {emoji} **{_cuanto(horas)}**"
    with st.container(border=True, key=f"pedido_{p.id}"):
        puesto = f" ({p.puesto})" if p.puesto else ""
        st.markdown(f"**{p.tipo}** · de **{p.usuario}**{puesto} · {_fecha_corta(p.fecha)}{espera}")
        st.markdown(p.mensaje.replace("\n", "  \n"))
        if p.foto:
            _ver_foto(p.foto)
        if linea_de_proceso(p):
            st.markdown(linea_de_proceso(p))
        detalle = [ESTADOS.get(p.estado, p.estado) + (f" el {_fecha_corta(p.cambio_el)}" if p.cambio_el else "")]
        if p.archivado_el:
            detalle.append(f"archivado el {_fecha_corta(p.archivado_el)}")
        if archivado:
            st.caption(" · ".join(detalle))
            c1, c2 = st.columns(2)
            if c1.button("↩️ A la bandeja", key=f"volver_{p.id}", use_container_width=True):
                registro.archivar_pedidos([p.id], archivar=False)
                st.rerun()
            with c2:
                _confirmar_y_borrar(f"borrar_{p.id}", "🗑️ Eliminar", [p.id], "🗑️ Pedido eliminado.")
            return
        st.session_state[f"estado_{p.id}"] = p.estado if p.estado != registro.NUEVO else None
        st.segmented_control("Estado", [e for e in ESTADOS if e != registro.NUEVO], key=f"estado_{p.id}",
                             format_func=ESTADOS.get, label_visibility="collapsed",
                             on_change=_al_cambiar_estado, args=(p.id,))
        if p.cambio_el:
            st.caption(" · ".join(detalle))
        # Al ponerlo 🔧 En proceso se abre para elegir el área y escribir quién lo procesa (pedido de Edu).
        if p.estado == registro.EN_PROCESO or p.area or p.procesa:
            _editar_proceso(p, abierto=p.estado == registro.EN_PROCESO and not (p.area or p.procesa))
        c1, c2 = st.columns(2)
        if c1.button("📦 Archivar", key=f"archivar_{p.id}", use_container_width=True):
            registro.archivar_pedidos([p.id])
            st.rerun()
        with c2:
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
    df = _por_sector(df, clave)
    with st.expander("🔎 Más filtros"):
        c1, c2 = st.columns(2)
        tipos = c1.multiselect("Qué es", [t for t in TIPOS if t in set(df["tipo"])], key=f"tipo_{clave}", placeholder="Todos")
        quienes = c2.multiselect("Quién lo mandó", sorted(u for u in df["usuario"].unique() if u), key=f"quien_{clave}",
                                 placeholder="Todos")
    if tipos:
        df = df[df["tipo"].isin(tipos)]
    if quienes:
        df = df[df["usuario"].isin(quienes)]
    return df


def _excel(df, nombre: str, clave: str) -> None:
    tabla = df[["fecha", "usuario", "puesto", "tipo", "mensaje", "estado", "area", "procesa", "cambio_el", "finalizado_el",
                "archivado_el"]].copy()
    tabla["estado"] = tabla["estado"].map(lambda e: ESTADOS.get(e, e))
    tabla = tabla.rename(columns={
        "fecha": "Mandado el", "usuario": "De", "puesto": "Puesto", "tipo": "Qué es", "mensaje": "Mensaje",
        "estado": "Estado", "area": "Área", "procesa": "Quién lo procesa / Observaciones", "cambio_el": "Último cambio", "finalizado_el": "Finalizado el", "archivado_el": "Archivado el"})
    rango = registro.rango_de_fechas(tabla["Mandado el"])
    titulo = f"{nombre} {rango}".strip()
    st.download_button("⬇️ Descargar Excel", registro.a_excel(tabla, titulo), f"{titulo.replace('/', '-')}.xlsx",
                       "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", key=f"xlsx_{clave}")


def _leyenda() -> str:
    cortes, desde = [], 0
    for tope, _, nombre, emoji in SEMAFORO:
        cortes.append(f"{emoji} {nombre} " + (f"de {desde} a {tope} h" if tope and desde else
                                             f"menos de {tope} h" if tope else f"más de {desde} h"))
        desde = tope or desde
    return " · ".join(cortes)


def bandeja(clave: str) -> None:
    if not pedir_clave(clave):
        return
    aviso = st.session_state.pop("aviso_german", None)
    if aviso:
        st.info(aviso)
    todos = registro.leer_pedidos()
    activos = todos[todos["archivado_el"] == ""]
    archivados = todos[todos["archivado_el"] != ""].iloc[::-1]
    pendientes = activos[activos["estado"] != registro.FINALIZADO]
    finalizados = activos[activos["estado"] == registro.FINALIZADO]

    tab_bandeja, tab_archivo = st.tabs([f"📥 Bandeja ({len(pendientes)} sin finalizar)", f"📦 Archivados ({len(archivados)})"])
    with tab_bandeja:
        if activos.empty:
            st.info("No hay pedidos ni novedades en la bandeja. 🎉")
        else:
            atrasados = [h for h in (horas_esperando(f) for f in pendientes["fecha"]) if h is not None and h >= 48]
            if atrasados:
                st.error(f"⚠️ **{len(atrasados)}** pedido(s) llevan **más de 48 h** sin finalizar.")
            st.caption("Marcá cada uno: 👀 Visto → 🔧 En proceso → 📋 Procesado → 🏁 Finalizado. Quien lo mandó ve el estado. "
                       f"Hasta que esté finalizado cambia de color: {_leyenda()}.")
            vista = _filtrar(activos, "bandeja")
            # Arriba lo que falta finalizar, del más viejo (el más urgente) al más nuevo; abajo los finalizados.
            sin_finalizar = vista[vista["estado"] != registro.FINALIZADO]
            sin_finalizar = sin_finalizar.assign(_h=[horas_esperando(f) or 0 for f in sin_finalizar["fecha"]]) \
                .sort_values("_h", ascending=False, kind="stable")
            ya = vista[vista["estado"] == registro.FINALIZADO].iloc[::-1]
            for p in sin_finalizar.itertuples():
                _tarjeta(p, archivado=False)
            if not ya.empty:
                st.markdown(f"**🏁 Finalizados ({len(ya)})**")
                for p in ya.itertuples():
                    _tarjeta(p, archivado=False)
            if not finalizados.empty and st.button(f"📦 Archivar los {len(finalizados)} finalizados", key="archivar_hechos",
                                                   use_container_width=True):
                n = registro.archivar_pedidos(list(finalizados["id"]))
                st.session_state["aviso_german"] = f"📦 Se archivaron {n} pedido(s)."
                st.rerun()
            _excel(vista, "Pedidos y novedades para Germán", "bandeja")
    with tab_archivo:
        if archivados.empty:
            st.info("No hay pedidos archivados.")
        else:
            vista = _filtrar(archivados, "archivo")
            for p in vista.itertuples():
                _tarjeta(p, archivado=True)
            _excel(vista, "Pedidos archivados de Germán", "archivo")
            with st.expander(f"🗑️ Eliminar los {len(archivados)} archivados"):
                st.warning("Borra **para siempre** todos los archivados. Si los querés guardar, bajá antes el Excel.")
                _confirmar_y_borrar("borrar_archivados", f"🗑️ Eliminar {len(archivados)} archivados",
                                    list(archivados["id"]), "🗑️ Se eliminaron {n} pedido(s) archivados.")


def mostrar(usuarios: dict, clave: str, abrir_bandeja: bool = False) -> None:
    st.subheader("📬 Pedidos y novedades para Germán ROC")
    nombres = ["✉️ Mandar a Germán", "🔒 Bandeja de Germán"]
    try:
        tab_mandar, tab_bandeja = st.tabs(nombres, default=nombres[1] if abrir_bandeja else nombres[0])
    except TypeError:  # Streamlit viejo, sin "default"
        tab_mandar, tab_bandeja = st.tabs(nombres)
    with tab_mandar:
        mandar(usuarios)
    with tab_bandeja:
        bandeja(clave)
