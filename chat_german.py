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
SALTAR = ("", "-", "no", "no sé", "no se", "nada", "ninguno", "ninguna", "nada más", "nada mas", "no lo sé", "no lo se")

# Preguntas de cada producto, en el orden de seccion_german.CAMPOS_REPO
# Edu (27/12/2026): sin "escribí -": en su lugar va un botón para saltear la pregunta (SALTEOS).
PREGUNTAS = {
    "id": "¿Qué *ID* tiene? Son solo números, como 0000044505. Si no lo sabés, tocá el botón.",
    "codigo": "¿Y el *código de barras*? Son solo números (de 8 a 14). Si no lo sabés, tocá el botón.",
    "cantidad": "¿Cuánto *stock actual en Zafiro* tiene? Escribí solo el número.",
    "no_encontrado": "¿Cuántas unidades no encontraste en la góndola o el depósito? Escribí el número. Si las encontraste todas, tocá el botón.",
    "otros": "¿Algo más para aclarar? Si no, tocá el botón.",
}
# Botón de cada pregunta que se puede saltear (la respuesta que manda es la palabra del botón)
SALTEOS = {"id": "No lo sé", "codigo": "No lo sé", "no_encontrado": "Ninguno", "otros": "Nada más"}
# Preguntas que piden un número: cuál es el error si no lo es
SOLO_NUMEROS = {
    "id": "El ID tiene solo números (por ejemplo 0000044505).",
    "codigo": "El código de barras tiene solo números, de 8 a 14.",
    "cantidad": "Ahí va solo un número (por ejemplo 19).",
    "no_encontrado": "Ahí va solo un número (por ejemplo 2).",
}


def _numero_valido(campo: str, texto: str) -> bool:
    t = texto.strip().replace(" ", "")
    if not t.isdigit():
        return False
    return 8 <= len(t) <= 14 if campo == "codigo" else True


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
    i_yo = len(e["hist"]) - 1  # el globo de lo que se acaba de escribir (para su tilde si es el "sí")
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
        if paso in SALTEOS and bajo in SALTAR:
            e["prod"][paso] = "-"
        elif paso in SOLO_NUMEROS and not _numero_valido(paso, texto):
            # Edu, 27/12/2026: no acepta "prueba" ni "1231413+": avisa y vuelve a preguntar, con la opción de saltear
            extra = f' O tocá "{SALTEOS[paso]}".' if paso in SALTEOS else ""
            e["hist"].append(("bot", f"No es un número válido 🙈 {SOLO_NUMEROS[paso]} Escribilo de nuevo.{extra}"))
            return
        else:
            e["prod"][paso] = texto.replace(" ", "") if paso in SOLO_NUMEROS else texto
        _siguiente_pregunta(e)
    elif paso == "mensaje":
        e["mensaje"] = texto
        _resumir(e)
    elif paso == "confirmar":
        if bajo in SI:
            if guardar:
                try:
                    r = guardar(e["tipo"], resumen_texto(e))
                    e.setdefault("enviados", {})[i_yo] = str(r.get("id", "")) if isinstance(r, dict) else ""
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
.wa-caja {{ border-radius: 14px; overflow: hidden; border: 1px solid #ddd6c8; max-width: 560px; margin: 0 auto; background: #fff; }}
.wa-cab {{ background: #fff; color: #111; display: flex; align-items: center; gap: 12px; padding: 10px 14px; box-shadow: 0 1px 3px rgba(0,0,0,.12);
  position: relative; z-index: 1; }}
.wa-cab img {{ width: 44px; height: 44px; border-radius: 50%; background: #eee; object-fit: cover; flex: none; }}
.wa-cab b {{ font-size: 1.1rem; font-weight: 600; }} .wa-cab small {{ display: block; color: #667781; font-size: .78rem; line-height: 1.25; }}
.wa-fondo {{ background-color: #F4EFE6; background-image: url("data:image/svg+xml;base64,{{FONDO}}"); background-size: 160px 160px;
  padding: 10px 10px 12px; min-height: 160px; max-height: 460px; overflow-y: auto; display: flex; flex-direction: column-reverse; }}
.wa-in {{ display: flex; flex-direction: column; gap: 6px; }}
.wa-dia {{ align-self: center; background: #fff; color: #54656f; font-size: .8rem; font-weight: 600; padding: 4px 12px; border-radius: 8px;
  box-shadow: 0 1px 1px rgba(0,0,0,.1); margin: 2px 0 4px; }}
.wa-b {{ max-width: 82%; padding: 6px 9px 4px 10px; border-radius: 9px; font-size: .96rem; line-height: 1.32;
  box-shadow: 0 1px 1px rgba(0,0,0,.13); white-space: pre-wrap; color: #111; }}
.wa-bot {{ background: #fff; align-self: flex-start; border-top-left-radius: 2px; }}
.wa-yo {{ background: #D9FDD3; align-self: flex-end; border-top-right-radius: 2px; }}
.wa-h {{ float: right; margin: 6px 0 0 12px; font-size: .68rem; color: #667781; line-height: 1; white-space: nowrap; }}
.wa-t {{ color: #8696a0; margin-left: 2px; font-size: .8rem; letter-spacing: -2px; }} .wa-t.visto {{ color: #53bdeb; }}
.wa-aviso {{ background: #FFF3C4; color: #6b5300; text-align: center; font-size: .8rem; padding: 4px 8px; }}
/* Toda la letra igual en el chat (Edu, 27/12/2026): sin letra de máquina en botones, avisos ni en la caja de escribir */
.st-key-chat_g_todo, .st-key-chat_g_todo :not([data-testid="stIconMaterial"]):not([data-testid="stIconEmoji"]) {{
  font-family: "Segoe UI", "Helvetica Neue", Roboto, Arial, sans-serif !important; }}
.st-key-chat_g_txt input {{ background: #fff !important; border-radius: 999px !important; border: 0 !important; padding: .75rem 1.2rem !important;
  box-shadow: 0 1px 4px rgba(0,0,0,.2); font-size: 1rem; }}
.st-key-chat_g_txt [data-baseweb="input"], .st-key-chat_g_txt [data-baseweb="base-input"] {{ border-radius: 999px !important; border: 0 !important;
  background: #fff !important; }}
[class*="st-key-abrir_chat_german"] button {{ background: {VERDE} !important; color: #fff !important; border: 0 !important;
  font-weight: 800 !important; border-radius: 999px !important; min-height: 3.2rem; position: relative; }}
[class*="st-key-abrir_chat_german"] button::before {{ content: ""; width: 38px; height: 38px; border-radius: 50%;
  background: #fff url("{{AVATAR}}") center/cover; border: 2px solid #fff; margin-right: 10px; flex: none; }}
[class*="st-key-chat_g_t"] button p, [class*="st-key-chat_g_s"] button p {{ white-space: normal !important; overflow: visible !important;
  text-overflow: clip !important; line-height: 1.25; }}
[class*="st-key-chat_g_t"] button, [class*="st-key-chat_g_s"] button {{ height: auto; min-height: 3rem; padding-top: .35rem; padding-bottom: .35rem; }}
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


def _fondo_uri() -> str:
    """Dibujitos propios de farmacia (cruz, cápsula, gota, corazón, termómetro, jeringa, frasco, pastilla), suaves, en mosaico."""
    svg = ("<svg xmlns='http://www.w3.org/2000/svg' width='160' height='160' viewBox='0 0 160 160' fill='none' stroke='#cdbfa9' "
           "stroke-width='1.6' stroke-linecap='round' stroke-linejoin='round' opacity='.6'>"
           "<path d='M24 14v22M13 25h22'/>"
           "<g transform='rotate(-35 100 30)'><rect x='84' y='22' width='32' height='16' rx='8'/><path d='M100 22v16'/></g>"
           "<path d='M138 12c8 10 12 16 12 22a12 12 0 0 1-24 0c0-6 4-12 12-22z'/>"
           "<path d='M30 98c-10-8-18-14-18-24a10 10 0 0 1 18-6 10 10 0 0 1 18 6c0 10-8 16-18 24z'/>"
           "<path d='M92 76v34a8 8 0 1 0 8 0V76a4 4 0 0 0-8 0z'/>"
           "<g transform='rotate(40 130 100)'><rect x='112' y='94' width='34' height='12' rx='3'/><path d='M146 100h8M112 100h-10M122 94v-6M122 106v6'/></g>"
           "<path d='M30 124h20v26H30zM34 124v-6h12v6'/><circle cx='80' cy='142' r='9'/><path d='M74 142h12'/></svg>")
    return base64.b64encode(svg.encode()).decode()


@st.cache_data(ttl=20, show_spinner=False)
def _estado_del_pedido(pedido_id: str) -> str:
    """Estado del pedido en la bandeja de Germán ("nuevo", "visto"…), para las tildes. Vacío si no se pudo leer."""
    try:
        from lector import registro
        df = registro.leer_pedidos()
        hallado = df[df["id"] == pedido_id]
        return str(hallado.iloc[0]["estado"]) if len(hallado) else ""
    except Exception:
        return ""


def _tildes(e: dict, i: int) -> str:
    """Una tilde cuando el reporte se guardó en la bandeja; dos (azules) solo si Germán lo vio de verdad."""
    pedido_id = e.get("enviados", {}).get(i)
    if pedido_id is None:
        return ""
    estado = _estado_del_pedido(pedido_id) if pedido_id else ""
    return '<span class="wa-t visto">✓✓</span>' if estado and estado != "nuevo" else '<span class="wa-t">✓</span>'


def _html(e: dict) -> str:
    from datetime import datetime
    horas = e.setdefault("horas", [])
    while len(horas) < len(e["hist"]):  # la hora de cada globo: la del momento en que apareció
        horas.append(datetime.now().strftime("%H:%M"))
    burbujas = '<div class="wa-dia">Hoy</div>' + "".join(
        f'<div class="wa-b wa-{q}">{html.escape(t)}<span class="wa-h">{horas[i]}{_tildes(e, i) if q == "yo" else ""}</span></div>'
        for i, (q, t) in enumerate(e["hist"]))
    estilo = ESTILO.replace("{AVATAR}", _avatar_uri()).replace("{FONDO}", _fondo_uri())
    return (f'{estilo}<div class="wa-caja"><div class="wa-cab"><img src="{_avatar_uri()}"><div><b>Germán I.</b>'
            f'<small>🤖 Contesta el asistente automático · Germán lo lee después en su bandeja</small></div></div>'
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
                return registro.guardar_pedido(persona["nombre"], tipo, texto_, persona["puesto"], "")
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
    with st.container(key="chat_g_todo"):
        _chat_adentro(e, persona)


def _chat_adentro(e: dict, persona: dict) -> None:
    st.markdown(_html(e), unsafe_allow_html=True)
    if e["paso"] == "tipo":
        import seccion_german
        tipos = _tipos()
        for fila in range(0, len(tipos), 2):  # de a dos por fila: en el celu queda en orden 1, 2, 3…
            cols = st.columns(2)
            for j, i in enumerate(range(fila, min(fila + 2, len(tipos)))):
                cols[j].button(f"{i + 1}. {seccion_german.etiqueta_tipo(tipos[i])}", key=f"chat_g_t{i}", width="stretch",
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
    if e["paso"] in SALTEOS:
        st.button(SALTEOS[e["paso"]], key="chat_g_saltar", width="stretch",
                  on_click=lambda: avanzar(st.session_state[CLAVE], SALTEOS[st.session_state[CLAVE]["paso"]]))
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
    _cursor_en_la_caja(e["paso"])
    st.caption("Escribí *cancelar* en cualquier momento para empezar de nuevo.")


def persona_de(nombre: str, puesto: str = "") -> dict:
    """La persona que reporta para el chat, a partir de quien ya inició sesión en un link (nombre corto o completo).
    Si no está en personal.json (Mostrador Web, "Otro"...), se usa el nombre tal cual y el puesto del link."""
    from lector import personal
    p = personal.buscar(nombre, personal.cargar())
    return p if p else {"nombre": nombre, "sobrenombres": [], "puesto": puesto}


def _cursor_en_la_caja(paso: str) -> None:
    """Edu, 27/12/2026: el cursor queda solo en "Escribí un mensaje…" al abrir el chat, tras cada respuesta, tras tocar un
    botón y tras enviar. En el celular, mientras se muestran las 7 opciones (paso "tipo") no se abre el teclado: taparía los
    botones. Dentro del marco de streamlit.app el navegador puede no dejarlo hasta el primer toque."""
    import streamlit.components.v1 as components
    st.session_state["chat_g_foco"] = st.session_state.get("chat_g_foco", 0) + 1  # un script distinto por recarga
    components.html(f"""<!-- {st.session_state['chat_g_foco']} --><script>
const doc = window.parent.document, w = window.parent;
const tactil = !!(w.matchMedia && w.matchMedia('(pointer: coarse)').matches);
if (!(tactil && {'true' if paso == 'tipo' else 'false'})) {{
  let n = 0;
  const t = setInterval(() => {{
    const c = doc.querySelector('.st-key-chat_g_txt input');
    if (c) {{ w.focus(); c.focus({{preventScroll: true}}); if (doc.activeElement === c) clearInterval(t); }}
    if (++n > 20) clearInterval(t);
  }}, 150);
}}
</script>""", height=0)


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
