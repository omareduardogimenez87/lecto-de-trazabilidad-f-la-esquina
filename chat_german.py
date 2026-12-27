"""Chat para reportar a Germán, con aspecto de WhatsApp (pedido de Edu, 26/12/2026).

- No se conecta a WhatsApp: es un chat dentro de la app, con respuestas fijas (reglas), sin IA y sin costo.
- Hace de a una pregunta por vez (las mismas de cada tipo de reporte); se contesta escribiendo y Enter.
- Para Faltante y Pedido de reposición, el artículo se busca en la lista de Zafiro: si se elige de las sugerencias,
  el ID y el código de barras se completan solos.
- Al final pregunta "¿Enviar y finalizar?" y, con el sí, guarda igual que "Hacer un reporte" y queda listo para otro.
- Edu (27/12/2026): ya guarda de verdad en la bandeja de Germán (GUARDAR_REAL). Si el guardado falla, lo avisa en el chat y
  no lo da por enviado. El "Reportar a Germán" de siempre sigue igual.
"""

from __future__ import annotations

import base64
import html
from pathlib import Path

import streamlit as st

GUARDAR_REAL = True  # Edu, 27/12/2026: activado; cada chat terminado entra en la bandeja de Germán como un reporte más

VERDE = "#25D366"
VERDE_OSCURO = "#075E54"
IMAGENES = Path(__file__).resolve().parent / "imagenes"
CLAVE = "chat_g"
SI = ("si", "sí", "s", "ok", "dale", "enviar", "1")
NO = ("no", "n", "cancelar", "2")
SALTAR = ("", "-", "no", "no sé", "no se", "nada", "ninguno", "ninguna")

# Preguntas de cada producto, en el orden de seccion_german.CAMPOS_REPO
PREGUNTAS = {
    "id": "¿Qué *ID* tiene? (si no lo sabés, escribí -)",
    "codigo": "¿Y el *código de barras*? (si no lo sabés, escribí -)",
    "cantidad": "¿Cuánto *stock actual en Zafiro* tiene?",
    "no_encontrado": "¿Y la *cantidad de stock no encontrado*? (si no hay, escribí -)",
    "otros": "¿Algo más para aclarar? (si no, escribí -)",
}


def estado_nuevo(nombre: str) -> dict:
    primero = nombre.split()[0] if nombre else ""
    return {"paso": "tipo", "tipo": None, "prod": {}, "mensaje": "", "sugeridos": [], "enviado": None,
            "hist": [("bot", f"¡Hola {primero}! 👋 Soy el asistente de Germán.\nTe voy haciendo las preguntas de siempre y "
                              "Germán lo lee después en su bandeja."), ("bot", _menu_tipos())]}


def _tipos() -> list[str]:
    import seccion_german
    return seccion_german.TIPOS


def _menu_tipos() -> str:
    import seccion_german
    nums = ["1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣"]
    return "¿Qué querés reportar? Tocá una opción o escribí el número:\n" + "\n".join(
        f"{nums[i]} {seccion_german.etiqueta_tipo(t)}" for i, t in enumerate(_tipos()))


def _nombre_de(z: dict) -> str:
    return f"{z['producto']} {z['presentacion']}".strip()


def _buscar(texto: str) -> list[dict]:
    from lector import zafiro
    return zafiro.buscar(texto, maximo=5)


def _elegir_articulo(e: dict, z: dict) -> None:
    from lector import zafiro
    e["prod"].update(nombre=_nombre_de(z), codigo=z["ean"], id=zafiro.id_interno(z["ean"]))
    e["sugeridos"] = []
    e["hist"].append(("bot", f"✅ {e['prod']['nombre']}\nID {e['prod']['id'] or '—'} · Cód. {z['ean']}\n"
                             "Ya completé el ID y el código por vos."))
    _siguiente_pregunta(e)


def _siguiente_pregunta(e: dict) -> None:
    """Pasa a la próxima pregunta que falte del producto (si el artículo ya vino de Zafiro, no pide ID ni código)."""
    for campo in ("id", "codigo", "cantidad", "no_encontrado", "otros"):
        if campo not in e["prod"]:
            e["paso"] = campo
            e["hist"].append(("bot", PREGUNTAS[campo].replace("*", "")))
            return
    _resumir(e)


def resumen_texto(e: dict) -> str:
    import seccion_german
    if e["tipo"] in seccion_german.TIPOS_CON_PRODUCTOS:
        p = {k: ("" if v == "-" else v) for k, v in e["prod"].items()}
        return "📦 " + seccion_german.linea_de_producto(p)
    return e["mensaje"]


def _resumir(e: dict) -> None:
    import seccion_german
    e["paso"] = "confirmar"
    e["hist"].append(("bot", f"Listo, esto es lo que voy a mandar:\n{seccion_german.etiqueta_tipo(e['tipo'])}\n"
                             f"{resumen_texto(e)}\n\n¿Enviar y finalizar? Escribí *sí* o *no*.".replace("*", "")))


def avanzar(e: dict, texto: str, guardar=None) -> None:
    """Un mensaje del usuario (texto + Enter): lo anota y responde con la próxima pregunta."""
    import seccion_german
    texto = (texto or "").strip()
    paso = e["paso"]
    if paso == "fin":
        return
    if not texto and paso in ("tipo", "producto", "mensaje", "confirmar"):
        return
    e["hist"].append(("yo", texto or "-"))
    bajo = texto.lower()
    if bajo in ("cancelar", "salir", "empezar de nuevo") and paso != "tipo":
        e["hist"].append(("bot", "Listo, lo dejé sin mandar. Empezamos de nuevo."))
        e.update(paso="tipo", tipo=None, prod={}, mensaje="", sugeridos=[])
        e["hist"].append(("bot", _menu_tipos()))
        return
    if paso == "tipo":
        tipos = _tipos()
        elegido = tipos[int(texto) - 1] if texto.isdigit() and 1 <= int(texto) <= len(tipos) else next(
            (t for t in tipos if bajo and bajo in seccion_german.etiqueta_tipo(t).lower()), None)
        if not elegido:
            e["hist"].append(("bot", "No te entendí 🙈 Escribí el número de la opción (1 a %d)." % len(tipos)))
            return
        e["tipo"], e["prod"], e["mensaje"] = elegido, {}, ""
        if elegido in seccion_german.TIPOS_CON_PRODUCTOS:
            e["paso"] = "producto"
            e["hist"].append(("bot", f"{seccion_german.etiqueta_tipo(elegido)} 👍\n¿Qué artículo es? Escribí el nombre, el ID o "
                                     "el código de barras: desde la 3ª letra te voy mostrando cuáles coinciden mientras escribís."))
        else:
            e["paso"] = "mensaje"
            e["hist"].append(("bot", f"{seccion_german.etiqueta_tipo(elegido)} 👍\nContame el mensaje para Germán:"))
    elif paso == "producto":
        hallados = _buscar(texto)  # (el chat real usa buscar_en_vivo; esto es el respaldo con Enter)
        if len(hallados) == 1 and texto.isdigit():
            _elegir_articulo(e, hallados[0])
        elif hallados:
            e["sugeridos"] = hallados
            lista = "\n".join(f"{i + 1}. {_nombre_de(z)}" for i, z in enumerate(hallados))
            e["hist"].append(("bot", f"Encontré esto. Tocá el artículo (o escribí su número):\n{lista}\n"
                                     "Si no es ninguno, escribí otro nombre o 0 para usar lo que escribiste."))
            e["ultimo_texto"] = texto
        else:
            e["prod"]["nombre"] = texto
            e["sugeridos"] = []
            e["hist"].append(("bot", "No lo encontré en la lista de Zafiro, lo anoto como lo escribiste."))
            _siguiente_pregunta(e)
    elif paso in PREGUNTAS:
        e["prod"][paso] = "-" if bajo in SALTAR else texto
        _siguiente_pregunta(e)
    elif paso == "mensaje":
        e["mensaje"] = texto
        _resumir(e)
    elif paso == "confirmar":
        if bajo in SI:
            if guardar:
                try:
                    guardar(e["tipo"], resumen_texto(e))
                except Exception:  # Google ocupado o sin conexión: se avisa y NO se da por enviado
                    e["hist"].append(("bot", "⚠️ No se pudo enviar a Germán (la planilla está ocupada o sin conexión).\n"
                                             "Tocá *Sí, enviar y finalizar* de nuevo en unos segundos.".replace("*", "")))
                    return
            e["enviado"] = (e["tipo"], resumen_texto(e))
            e["hist"].append(("bot", "✅ ¡Enviado! Germán lo va a leer en su bandeja."))
            tipo_ant = e["enviado"]
            e.update(paso="tipo", tipo=None, prod={}, mensaje="", sugeridos=[])
            e["hist"].append(("bot", "¿Querés reportar otra cosa?\n" + _menu_tipos()))
            e["enviado"] = tipo_ant
        elif bajo in NO:
            e["hist"].append(("bot", "Ok, no lo mandé. Empezamos de nuevo."))
            e.update(paso="tipo", tipo=None, prod={}, mensaje="", sugeridos=[])
            e["hist"].append(("bot", _menu_tipos()))
        else:
            e["hist"].append(("bot", "Escribí *sí* para enviar o *no* para cancelar.".replace("*", "")))


def buscar_en_vivo(e: dict, texto: str) -> None:
    """Paso 'producto': mientras se escribe (el navegador manda el texto tras una pausa corta, desde la 3ª letra)
    se actualizan las sugerencias sin anotar nada en el chat. Un código de barras entero (6+ cifras) se elige solo."""
    texto = (texto or "").strip()
    e["ultimo_texto"] = texto
    hallados = _buscar(texto) if len(texto) >= 3 else []
    if len(hallados) == 1 and texto.isdigit() and len(texto) >= 6:
        e["hist"].append(("yo", texto))
        _elegir_articulo(e, hallados[0])
        return
    e["sugeridos"] = hallados


def usar_lo_escrito(e: dict) -> None:
    texto = e.get("ultimo_texto", "").strip()
    if not texto:
        return
    e["hist"].append(("yo", texto))
    e["prod"]["nombre"] = texto
    e["sugeridos"] = []
    e["hist"].append(("bot", "Lo anoto como lo escribiste."))
    _siguiente_pregunta(e)


def elegir_sugerido(e: dict, n: int) -> None:
    """El toque (o el número escrito) sobre una sugerencia."""
    if e["paso"] != "producto" or not 0 <= n < len(e["sugeridos"]):
        return
    z = e["sugeridos"][n]
    e["hist"].append(("yo", _nombre_de(z)))
    _elegir_articulo(e, z)


# ------------------------------------------------------------------ pantalla

def _avatar_uri() -> str:
    ruta = IMAGENES / "avatares" / "german_roc.svg"
    return "data:image/svg+xml;base64," + base64.b64encode(ruta.read_bytes()).decode()


ESTILO = f"""<style>
.wa-caja {{ border-radius: 14px; overflow: hidden; border: 1px solid #cfd8d3; max-width: 560px; margin: 0 auto; }}
.wa-cab {{ background: {VERDE_OSCURO}; color: #fff; display: flex; align-items: center; gap: 10px; padding: 8px 12px; }}
.wa-cab img {{ width: 42px; height: 42px; border-radius: 50%; background: #fff; }}
.wa-cab b {{ font-size: 1.05rem; }} .wa-cab small {{ display: block; opacity: .85; font-size: .78rem; }}
.wa-fondo {{ background: #ECE5DD; padding: 10px; min-height: 160px; max-height: 460px; overflow-y: auto; display: flex;
  flex-direction: column-reverse; }}
.wa-in {{ display: flex; flex-direction: column; gap: 6px; }}
.wa-b {{ max-width: 82%; padding: 6px 10px; border-radius: 10px; font-size: .95rem; line-height: 1.3;
  box-shadow: 0 1px 1px rgba(0,0,0,.15); white-space: pre-wrap; color: #111; }}
.wa-bot {{ background: #fff; align-self: flex-start; border-top-left-radius: 2px; }}
.wa-yo {{ background: #DCF8C6; align-self: flex-end; border-top-right-radius: 2px; }}
.wa-aviso {{ background: #FFF3C4; color: #6b5300; text-align: center; font-size: .8rem; padding: 4px 8px; }}
[class*="st-key-abrir_chat_german"] button {{ background: {VERDE} !important; color: #fff !important; border: 0 !important;
  font-weight: 800 !important; border-radius: 999px !important; min-height: 3.2rem; position: relative; }}
[class*="st-key-abrir_chat_german"] button::before {{ content: ""; width: 38px; height: 38px; border-radius: 50%;
  background: #fff url("{{AVATAR}}") center/cover; border: 2px solid #fff; margin-right: 10px; flex: none; }}
[class*="st-key-chat_g_si"] button {{ background: {VERDE} !important; border-color: {VERDE} !important; color: #fff !important; }}
</style>"""


# Mientras se escribe el artículo: tras una pausa de 0,45 s y desde la 3ª letra, el navegador "aprieta Enter" solo y la
# app actualiza las sugerencias (mismo recurso que el escáner de Precios). Un solo escuchador por recarga.
SCRIPT_EN_VIVO = """<script>
const doc = window.parent.document;
function al_escribir(e) {
  const caja = e.target;
  if (!caja.closest || !caja.closest('.st-key-chat_g_txt')) return;
  clearTimeout(window.parent.__chat_g_reloj);
  if ((caja.value || '').trim().length < 3) return;
  window.parent.__chat_g_reloj = setTimeout(() => caja.dispatchEvent(new KeyboardEvent('keydown',
    {key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true})), 450);
}
if (window.parent.__chat_g_in) doc.removeEventListener('input', window.parent.__chat_g_in, true);
window.parent.__chat_g_in = al_escribir;
doc.addEventListener('input', al_escribir, true);
</script>"""


def _html(e: dict) -> str:
    burbujas = "".join(f'<div class="wa-b wa-{q}">{html.escape(t)}</div>' for q, t in e["hist"])
    aviso = ""
    return (f'{ESTILO.replace("{AVATAR}", "")}<div class="wa-caja"><div class="wa-cab"><img src="{_avatar_uri()}"><div><b>Germán ROC</b>'
            f'<small>🤖 asistente automático · Germán lo lee después en su bandeja</small></div></div>{aviso}'
            f'<div class="wa-fondo"><div class="wa-in">{burbujas}</div></div></div>')


def _al_enter(persona: dict) -> None:
    e = st.session_state[CLAVE]
    texto = st.session_state.get("chat_g_txt", "")
    if e["paso"] == "producto":
        if len(texto.strip()) == 1 and texto.strip().isdigit() and 1 <= int(texto) <= len(e["sugeridos"]):
            elegir_sugerido(e, int(texto) - 1)
        else:
            buscar_en_vivo(e, texto)
            return  # el texto queda en la caja para seguir escribiendo
    else:
        def guardar(tipo, texto_):
            if GUARDAR_REAL:
                from lector import registro
                registro.guardar_pedido(persona["nombre"], tipo, texto_, persona["puesto"], "")
        avanzar(e, texto, guardar)
    st.session_state["chat_g_txt"] = ""


def _al_tocar(n: int) -> None:
    elegir_sugerido(st.session_state[CLAVE], n)
    st.session_state["chat_g_txt"] = ""


def _al_tocar_tipo(n: int, persona: dict) -> None:
    avanzar(st.session_state[CLAVE], str(n))


def chat(persona: dict) -> None:
    """Dibuja el chat (para la persona ya elegida)."""
    if CLAVE not in st.session_state or st.session_state.get("chat_g_de") != persona["nombre"]:
        st.session_state[CLAVE] = estado_nuevo(persona["nombre"])
        st.session_state["chat_g_de"] = persona["nombre"]
    e = st.session_state[CLAVE]
    st.markdown(_html(e), unsafe_allow_html=True)
    if e["paso"] == "tipo":
        import seccion_german
        cols = st.columns(2)
        for i, t in enumerate(_tipos()):
            cols[i % 2].button(f"{i + 1}. {seccion_german.etiqueta_tipo(t)}", key=f"chat_g_t{i}", width="stretch",
                               on_click=_al_tocar_tipo, args=(i + 1, persona))
    if e["paso"] == "producto":
        if not e["sugeridos"]:
            st.caption("🔎 Escribí el nombre, el ID o el código: busco solo desde la 3ª letra.")
        for i, z in enumerate(e["sugeridos"]):
            st.button(f"{i + 1}. {_nombre_de(z)}" + (f" · {z['laboratorio']}" if z.get("laboratorio") else ""),
                      key=f"chat_g_s{i}", width="stretch", on_click=_al_tocar, args=(i,))
        if len((st.session_state.get("chat_g_txt") or "").strip()) >= 3:
            st.button("✏️ Usar lo que escribí, tal cual", key="chat_g_tal_cual", width="stretch",
                      on_click=lambda: usar_lo_escrito(st.session_state[CLAVE]) or st.session_state.update(chat_g_txt=""))
    if e["paso"] == "confirmar":
        c1, c2 = st.columns(2)
        c1.button("✅ Sí, enviar y finalizar", key="chat_g_si", type="primary", width="stretch",
                  on_click=lambda: st.session_state.update(chat_g_txt="sí") or _al_enter(persona))
        c2.button("✖ No", key="chat_g_no", width="stretch",
                  on_click=lambda: st.session_state.update(chat_g_txt="no") or _al_enter(persona))
    if e["paso"] == "producto":
        import streamlit.components.v1 as components
        components.html(SCRIPT_EN_VIVO, height=0)
    st.text_input("Escribí tu respuesta y tocá Enter", key="chat_g_txt", on_change=_al_enter, args=(persona,),
                  placeholder="Escribí un mensaje…", label_visibility="collapsed")
    st.caption("Escribí *cancelar* en cualquier momento para empezar de nuevo.")


def persona_de(nombre: str, puesto: str = "") -> dict:
    """La persona que reporta para el chat, a partir de quien ya inició sesión en un link (nombre corto o completo).
    Si no está en personal.json (Mostrador Web, "Otro"...), se usa el nombre tal cual y el puesto del link."""
    from lector import personal
    p = personal.buscar(nombre, personal.cargar())
    return p if p else {"nombre": nombre, "sobrenombres": [], "puesto": puesto}


def abrir_chat(persona: dict) -> bool:
    """Botón verde estilo WhatsApp. Devuelve True si el chat está abierto (y ya se dibujó)."""
    st.markdown(ESTILO.replace("{AVATAR}", _avatar_uri()), unsafe_allow_html=True)
    if not st.session_state.get("chat_g_abierto"):
        st.button("💬 Chatear con Germán", key="abrir_chat_german", width="stretch",
                  on_click=lambda: st.session_state.update(chat_g_abierto=True))
        return False
    st.button("✕ Cerrar el chat", key="cerrar_chat_german",
              on_click=lambda: st.session_state.update(chat_g_abierto=False))
    chat(persona)
    return True
