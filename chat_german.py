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
                              "Germán lo lee después en su bandeja."), ("bot", MENU_CORTO)]}


def _tipos() -> list[str]:
    import seccion_german
    return seccion_german.TIPOS


MENU_CORTO = "¿Qué querés reportar? Tocá una opción 👇"  # las opciones van como botones debajo; escribir el número también sirve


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
        e["hist"].append(("bot", MENU_CORTO))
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
            e["hist"].append(("bot", "¿Querés reportar otra cosa? Tocá una opción 👇"))
            e["enviado"] = tipo_ant
        elif bajo in NO:
            e["hist"].append(("bot", "Ok, no lo mandé. Empezamos de nuevo."))
            e.update(paso="tipo", tipo=None, prod={}, mensaje="", sugeridos=[])
            e["hist"].append(("bot", MENU_CORTO))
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


# Edu (27/12/2026): el chat ya no va en el ☰. Es un botón redondo y chico, con la cara de Germán, flotando abajo a la
# derecha (como los de WhatsApp en las páginas web); al tocarlo, el chat ocupa toda la pantalla como el de WhatsApp:
# arriba la cabecera con la flecha para volver, en el medio la conversación (se desplaza sola, con las opciones como
# botones de respuesta) y abajo la barra para escribir con 📷, 🎤 y el botón redondo de enviar. Sin logo ni fondo de WhatsApp.
ESTILO = f"""<style>
.st-key-chat_flotante {{ position: fixed !important; right: 12px; bottom: 74px; z-index: 999990; width: auto !important; }}
.st-key-chat_flotante button {{ width: 76px; height: 76px; min-height: 0; padding: 0; border: 0 !important; border-radius: 22px !important;
  background: url("{{ICONO}}") center/cover no-repeat !important; box-shadow: 0 4px 14px rgba(0,0,0,.35); position: relative; overflow: visible; }}
.st-key-chat_flotante button p, .st-key-chat_flotante button [data-testid="stMarkdownContainer"] {{ display: none !important; }}
.st-key-chat_flotante button:hover {{ filter: brightness(1.06); transform: scale(1.04); }}
/* El texto debajo: se entiende que es para REPORTAR (Edu, 27/12/2026) */
.st-key-chat_flotante::after {{ content: "Reportar a Germán"; display: block; margin: 5px auto 0; width: max-content; background: #fff; color: #075E54;
  font-size: .68rem; font-weight: 800; padding: .1rem .55rem; border-radius: 999px; box-shadow: 0 1px 4px rgba(0,0,0,.3); }}
@media (min-width: 900px) {{ .st-key-chat_flotante {{ right: 20px; bottom: 56px; }} .st-key-chat_flotante button {{ width: 84px; height: 84px; border-radius: 24px !important; }}
  .st-key-chat_flotante::after {{ font-size: .78rem; }} }}

.st-key-chat_g_pantalla {{ position: fixed !important; inset: 0; z-index: 1000003; width: 100vw !important; max-width: none !important; height: 100dvh;
  background-color: #F4EFE6; background-image: url("data:image/svg+xml;base64,{{FONDO}}"); background-size: 160px 160px;
  display: flex; flex-direction: column; gap: 0 !important; padding: 0 !important; overflow: hidden; }}
@media (min-width: 900px) {{ .st-key-chat_g_pantalla {{ left: auto !important; width: 50vw !important; min-width: 480px; box-shadow: -4px 0 18px rgba(0,0,0,.28); }} }}
.st-key-chat_g_pantalla > [data-testid="stElementContainer"], .st-key-chat_g_pantalla > [data-testid="stVerticalBlock"] {{ width: 100%; }}
.st-key-chat_g_cab {{ flex: none; background: #fff; box-shadow: 0 1px 3px rgba(0,0,0,.15); padding: .35rem .6rem !important; gap: 0 !important; }}
.st-key-chat_g_cab [data-testid="stHorizontalBlock"] {{ flex-wrap: nowrap !important; align-items: center; gap: .3rem; max-width: 760px; margin: 0 auto; }}
.st-key-chat_g_cab [data-testid="stColumn"]:has(.st-key-chat_g_volver) {{ flex: 0 0 2.8rem !important; min-width: 2.8rem !important; width: 2.8rem !important; }}
.st-key-chat_g_cab [data-testid="stColumn"] {{ min-width: 0 !important; }}
.st-key-chat_g_cab [data-testid="stColumn"]:has(.st-key-chat_g_fin) {{ flex: 0 0 auto !important; width: auto !important; }}
.st-key-chat_g_fin button {{ min-height: 2.2rem; padding: .1rem .7rem; border-radius: 999px; border: 1px solid #d0d5d9; background: #fff; }}
.st-key-chat_g_fin button p {{ font-size: .82rem !important; font-weight: 700; color: #b91c1c; white-space: nowrap; }}
.st-key-chat_g_volver button {{ border: 0 !important; background: transparent !important; box-shadow: none; padding: 0; min-height: 2.6rem; width: 2.6rem; border-radius: 50%; }}
.st-key-chat_g_volver button p {{ font-size: 1.6rem !important; line-height: 1; color: #54656f; }}
.wa-cab {{ display: flex; align-items: center; gap: 12px; color: #111; }}
.wa-cab img {{ width: 44px; height: 44px; border-radius: 50%; background: #eee; object-fit: cover; flex: none; }}
.wa-cab b {{ font-size: 1.1rem; font-weight: 600; }} .wa-cab small {{ display: block; color: #667781; font-size: .76rem; line-height: 1.25; }}

.st-key-chat_g_pantalla > [data-testid="stLayoutWrapper"]:has(> .st-key-chat_g_msgs) {{ flex: 1 1 0 !important; min-height: 0; }}
.st-key-chat_g_pantalla > [data-testid="stLayoutWrapper"]:has(> .st-key-chat_g_cab), .st-key-chat_g_pantalla > [data-testid="stLayoutWrapper"]:has(> .st-key-chat_g_barra) {{ flex: none !important; }}
.st-key-chat_g_msgs > * {{ flex: none !important; }}
.st-key-chat_g_msgs {{ height: 100%; min-height: 0; overflow-y: auto; overscroll-behavior: contain; padding: 10px 10px 14px !important; gap: .45rem !important; }}
.st-key-chat_g_msgs > * {{ width: 100%; max-width: 760px; margin-left: auto; margin-right: auto; }}
.wa-in {{ display: flex; flex-direction: column; gap: 6px; padding-bottom: 1rem; }}
.wa-dia {{ align-self: center; background: #fff; color: #54656f; font-size: .8rem; font-weight: 600; padding: 4px 12px; border-radius: 8px;
  box-shadow: 0 1px 1px rgba(0,0,0,.1); margin: 2px 0 4px; }}
.wa-b {{ max-width: 82%; padding: 6px 9px 4px 10px; border-radius: 9px; font-size: .96rem; line-height: 1.32;
  box-shadow: 0 1px 1px rgba(0,0,0,.13); white-space: pre-wrap; color: #111; }}
.wa-bot {{ background: #fff; align-self: flex-start; border-top-left-radius: 2px; }}
.wa-yo {{ background: #D9FDD3; align-self: flex-end; border-top-right-radius: 2px; }}
.wa-h {{ float: right; margin: 6px 0 0 12px; font-size: .68rem; color: #667781; line-height: 1; white-space: nowrap; }}
.wa-t {{ color: #8696a0; margin-left: 2px; font-size: .8rem; letter-spacing: -2px; }} .wa-t.visto {{ color: #53bdeb; }}
/* Botones de respuesta, adentro de la conversación (como los de WhatsApp Business) */
[class*="st-key-chat_g_t"] button, [class*="st-key-chat_g_s"] button, .st-key-chat_g_tal_cual button, .st-key-chat_g_saltar button,
.st-key-chat_g_no button {{ background: #fff !important; color: #00A884 !important; border: 0 !important; border-radius: 999px !important;
  box-shadow: 0 1px 1px rgba(0,0,0,.15); height: auto; min-height: 2.6rem; padding: .35rem .9rem; justify-content: center !important; text-align: center !important; }}
[class*="st-key-chat_g_t"] button p, [class*="st-key-chat_g_s"] button p, .st-key-chat_g_tal_cual button p, .st-key-chat_g_saltar button p,
.st-key-chat_g_no button p {{ white-space: normal !important; overflow: visible !important; text-overflow: clip !important; line-height: 1.25;
  font-weight: 600; text-align: center !important; }}
.st-key-chat_g_si button {{ background: {VERDE} !important; border-color: {VERDE} !important; color: #fff !important; border-radius: 999px !important; }}
.st-key-chat_g_msgs [data-testid="stCaptionContainer"] {{ text-align: center; color: #54656f; }}

.st-key-chat_g_barra {{ flex: none; background: #F0F2F5; padding: .45rem .5rem calc(.45rem + env(safe-area-inset-bottom)) !important; gap: .2rem !important; }}
.st-key-chat_g_barra [data-testid="stHorizontalBlock"] {{ flex-wrap: nowrap !important; align-items: center; gap: .3rem; max-width: 760px; margin: 0 auto; }}
.st-key-chat_g_barra [data-testid="stColumn"] {{ min-width: 0 !important; width: auto !important; flex: 1 1 auto !important; }}
.st-key-chat_g_barra [data-testid="stColumn"]:has([class*="st-key-chat_g_foto_"]), .st-key-chat_g_barra [data-testid="stColumn"]:has(.st-key-chat_g_enviar),
.chat-g-mic {{ flex: 0 0 2.6rem !important; width: 2.6rem !important; min-width: 2.6rem !important; }}
.st-key-chat_g_txt input {{ background: #fff !important; border-radius: 999px !important; border: 0 !important; padding: .7rem 1.1rem !important;
  box-shadow: 0 1px 2px rgba(0,0,0,.2); font-size: 1rem; }}
.st-key-chat_g_txt [data-baseweb="input"], .st-key-chat_g_txt [data-baseweb="base-input"] {{ border-radius: 999px !important; border: 0 !important; background: #fff !important; }}
.st-key-chat_g_enviar button {{ width: 2.7rem; height: 2.7rem; min-height: 0; padding: 0; border-radius: 50% !important; background: {VERDE_OSCURO} !important;
  border: 0 !important; color: #fff !important; box-shadow: 0 1px 3px rgba(0,0,0,.3); }}
.st-key-chat_g_enviar button p {{ font-size: 1.15rem !important; color: #fff !important; }}
[class*="st-key-chat_g_foto_"] [data-testid="stFileUploaderDropzoneInstructions"], [class*="st-key-chat_g_foto_"] [data-testid="stFileChip"],
[class*="st-key-chat_g_foto_"] [data-testid="stFileUploaderFile"], [class*="st-key-chat_g_foto_"] label {{ display: none !important; }}
[class*="st-key-chat_g_foto_"] section {{ padding: 0; background: transparent; border: none; display: block; min-height: 0; }}
[class*="st-key-chat_g_foto_"] section > span, [class*="st-key-chat_g_foto_"] section button {{ display: block !important; width: 100% !important; max-width: none; }}
[class*="st-key-chat_g_foto_"] section button {{ min-height: 2.6rem; padding: 0; font-size: 0 !important; border: none !important; border-radius: 50%; background: transparent !important; }}
[class*="st-key-chat_g_foto_"] section button * {{ display: none !important; }}
[class*="st-key-chat_g_foto_"] section button::before {{ content: "📷"; font-size: 1.3rem; }}
.chat-g-mic {{ height: 2.6rem; border: none; border-radius: 50%; background: transparent; font-size: 1.3rem; cursor: pointer; padding: 0; line-height: 1; }}
.chat-g-mic.grabando {{ background: #c62f3f; animation: voz-latido 1.1s ease-in-out infinite; }}
@keyframes voz-latido {{ 0%,100% {{ box-shadow: 0 0 0 0 rgba(198,47,63,.55); }} 50% {{ box-shadow: 0 0 0 8px rgba(198,47,63,0); }} }}
/* Toda la letra igual en el chat: sin letra de máquina en botones, avisos ni en la caja de escribir */
.st-key-chat_g_pantalla, .st-key-chat_g_pantalla :not([data-testid="stIconMaterial"]):not([data-testid="stIconEmoji"]) {{
  font-family: "Segoe UI", "Helvetica Neue", Roboto, Arial, sans-serif !important; }}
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

# 🎤 del chat: dicta con el reconocimiento de voz del navegador (el mismo recurso de Reportar a Germán). Si el navegador no
# lo trae, el botón no aparece. Lo dicho se escribe en vivo en la caja; al terminar, queda listo para tocar ➤.
SCRIPT_VOZ_CHAT = """<script>
const doc = window.parent.document, win = window.parent;
const Reconocer = win.SpeechRecognition || win.webkitSpeechRecognition;
let r = null, base = '';
function escribir(caja, texto) {
  Object.getOwnPropertyDescriptor(win.HTMLInputElement.prototype, 'value').set.call(caja, texto);
  caja.dispatchEvent(new Event('input', { bubbles: true }));
}
function poner() {
  doc.querySelectorAll('[class*="st-key-chat_g_foto_"] input[type=file]').forEach(i => {
    if (i.getAttribute('accept') !== 'image/*') i.setAttribute('accept', 'image/*');
  });
  const caja = doc.querySelector('.st-key-chat_g_txt input');
  const col = doc.querySelector('.st-key-chat_g_barra [data-testid="stColumn"]:has(.st-key-chat_g_txt)');
  if (!Reconocer || !caja || !col || doc.querySelector('.chat-g-mic')) return;
  const b = doc.createElement('button');
  b.type = 'button'; b.className = 'chat-g-mic'; b.textContent = '🎤'; b.title = 'Dictar el mensaje';
  function terminar() {
    b.classList.remove('grabando'); r = null;
    const c = doc.querySelector('.st-key-chat_g_txt input');
    if (c) { c.focus(); setTimeout(() => c.blur(), 60); }  // así la app toma el texto
  }
  b.onclick = () => {
    if (r) { r.stop(); return; }
    const c = doc.querySelector('.st-key-chat_g_txt input');
    base = c.value ? c.value.trimEnd() + ' ' : '';
    r = new Reconocer(); r.lang = 'es-AR'; r.continuous = true; r.interimResults = true;
    r.onresult = (e) => {
      let t = '';
      for (let i = 0; i < e.results.length; i++) t += e.results[i][0].transcript;
      const c2 = doc.querySelector('.st-key-chat_g_txt input');
      if (c2) escribir(c2, (base + t).replace(/\\s+/g, ' '));
    };
    r.onend = terminar; r.onerror = terminar;
    try { r.start(); } catch (err) { r = null; return; }
    b.classList.add('grabando');
  };
  col.after(b);
}
poner();
new MutationObserver(poner).observe(doc.body, {childList: true, subtree: true});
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


def _icono_uri() -> str:
    """El ícono del botón: cuadrado verde de puntas redondeadas, globo de chat con contorno blanco y colita abajo a la izquierda,
    y adentro la cara de Germán ROC (dibujo propio, parecido en forma al de WhatsApp pero sin su logo; Edu, 27/12/2026)."""
    svg = ("<svg xmlns='http://www.w3.org/2000/svg' xmlns:xlink='http://www.w3.org/1999/xlink' viewBox='0 0 100 100'>"
           "<defs><linearGradient id='g' x1='0' y1='0' x2='0' y2='1'><stop offset='0' stop-color='#34E07A'/><stop offset='1' stop-color='#1DB954'/></linearGradient>"
           "<clipPath id='c'><circle cx='50' cy='47' r='27'/></clipPath></defs>"
           "<rect width='100' height='100' rx='24' fill='url(#g)'/>"
           "<path d='M18 84l5-19a34 34 0 1 1 12 12z' fill='#fff'/>"
           f"<circle cx='50' cy='47' r='27' fill='#fff'/><image href='{_avatar_uri()}' x='21' y='18' width='58' height='58' clip-path='url(#c)'/>"
           "<path d='M18 84l5-19a34 34 0 1 1 12 12z' fill='none' stroke='#fff' stroke-width='3' stroke-linejoin='round'/></svg>")
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()


def _estilo() -> str:
    return ESTILO.replace("{AVATAR}", _avatar_uri()).replace("{FONDO}", _fondo_uri()).replace("{ICONO}", _icono_uri())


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


def _cabecera() -> str:
    return (f'<div class="wa-cab"><img src="{_avatar_uri()}"><div><b>Germán I.</b>'
            f'<small>🤖 Asistente automático · Germán lo lee después</small></div></div>')


def _html(e: dict) -> str:
    """La conversación: el chip "Hoy" y los globos, cada uno con su hora (y sus tildes si es mío)."""
    from datetime import datetime
    horas = e.setdefault("horas", [])
    while len(horas) < len(e["hist"]):  # la hora de cada globo: la del momento en que apareció
        horas.append(datetime.now().strftime("%H:%M"))
    burbujas = '<div class="wa-dia">Hoy</div>' + "".join(
        f'<div class="wa-b wa-{q}">{html.escape(t)}<span class="wa-h">{horas[i]}{_tildes(e, i) if q == "yo" else ""}</span></div>'
        for i, (q, t) in enumerate(e["hist"]))
    return f'<div class="wa-in">{burbujas}</div>'


def _guardador(persona: dict, e: dict):
    def guardar(tipo, texto_):
        if GUARDAR_REAL:
            from lector import registro
            r = registro.guardar_pedido(persona["nombre"], tipo, texto_, persona["puesto"], e.get("foto", ""))
            e.pop("foto", None)  # la foto va con este reporte; el próximo arranca sin foto
            return r
    return guardar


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
        avanzar(e, texto, _guardador(persona, e))
    st.session_state["chat_g_txt"] = ""


def _al_tocar(n: int) -> None:
    elegir_sugerido(st.session_state[CLAVE], n)
    st.session_state["chat_g_txt"] = ""


def _al_tocar_tipo(n: int, persona: dict) -> None:
    avanzar(st.session_state[CLAVE], str(n))


def _al_foto() -> None:
    """📷: saca o elige una foto; queda adjunta al reporte (chica). Si se pregunta el código de barras, intenta leerlo."""
    ronda = st.session_state.get("chat_g_ronda", 0)
    foto = st.session_state.get(f"chat_g_foto_{ronda}")
    st.session_state["chat_g_ronda"] = ronda + 1  # el selector de fotos vuelve a quedar vacío
    if foto is None:
        return
    e = st.session_state[CLAVE]
    try:
        from lector import registro
        e["foto"] = registro.foto_chica(foto.getvalue())
    except Exception:
        e["hist"].append(("bot", "No pude leer esa foto 🙈 Probá con otra."))
        return
    e["hist"].append(("yo", "📸 Foto"))
    if e["paso"] == "codigo":
        try:
            import io

            from lector.imagen import abrir, leer_codigos_de_producto
            leidos = [c for c in leer_codigos_de_producto(abrir(io.BytesIO(foto.getvalue()))) if _numero_valido("codigo", c)]
        except Exception:
            leidos = []
        if leidos:
            avanzar(e, leidos[0])
            e["hist"].append(("bot", "📸 Leí el código de la foto y la dejé adjunta al reporte."))
            return
    e["hist"].append(("bot", "📸 Listo: la foto va adjunta a tu reporte."))


def _cerrar() -> None:
    """Cierra el chat; lo que se estaba escribiendo y la conversación quedan guardados para cuando se vuelva a abrir."""
    st.session_state["chat_g_borrador"] = st.session_state.get("chat_g_txt", "")
    st.session_state["chat_g_abierto"] = False


def _abrir() -> None:
    st.session_state["chat_g_txt"] = st.session_state.get("chat_g_borrador", "")
    st.session_state["chat_g_abierto"] = True


def _a_medio_cargar(e: dict) -> bool:
    """¿Hay un reporte empezado y sin enviar? (el chat está en medio de las preguntas)"""
    return e["paso"] not in ("tipo", "fin")


def _se_puede_enviar_asi(e: dict) -> bool:
    return e["paso"] == "confirmar" or bool(e.get("tipo") and (e["prod"].get("nombre") or e["mensaje"]))


def _finalizar() -> None:
    """Termina la conversación: el panel se cierra solo y la próxima vez el chat arranca de cero."""
    for k in (CLAVE, "chat_g_de", "chat_g_borrador", "chat_g_txt", "chat_g_fin_pregunta"):
        st.session_state.pop(k, None)
    st.session_state["chat_g_abierto"] = False


def _al_finalizar() -> None:
    e = st.session_state[CLAVE]
    if _a_medio_cargar(e):
        st.session_state["chat_g_fin_pregunta"] = True  # antes de cerrar, pregunta qué hacer con lo que falta enviar
    else:
        _finalizar()


def _fin_enviar(persona: dict) -> None:
    e = st.session_state[CLAVE]
    try:
        _guardador(persona, e)(e["tipo"], resumen_texto(e))
    except Exception:
        e["hist"].append(("bot", "⚠️ No se pudo enviar a Germán (la planilla está ocupada o sin conexión). Probá de nuevo en unos segundos."))
        st.session_state["chat_g_fin_pregunta"] = False
        return
    _finalizar()


def _fin_seguir() -> None:
    st.session_state["chat_g_fin_pregunta"] = False


def flotante(persona: dict | None) -> bool:
    """Botón redondo con la cara de Germán, abajo a la derecha. Si el chat está abierto, lo dibuja: en el celular en toda la
    pantalla y en la PC como panel a la derecha (la mitad del ancho, de arriba a abajo) y devuelve True; la página de al lado
    sigue andando. Sin persona (nadie inició sesión) no hace nada."""
    if not persona or not persona.get("nombre"):
        return False
    if not st.session_state.get("chat_g_abierto"):
        st.markdown(_estilo(), unsafe_allow_html=True)
        st.button("💬", key="chat_flotante", help="Chat con Germán", on_click=_abrir)
        return False
    chat(persona)
    return True


def chat(persona: dict) -> None:
    """Dibuja el chat en toda la pantalla (para la persona ya elegida; celular: pantalla completa, PC: panel de la derecha)."""
    if CLAVE not in st.session_state or st.session_state.get("chat_g_de") != persona["nombre"]:
        st.session_state[CLAVE] = estado_nuevo(persona["nombre"])
        st.session_state["chat_g_de"] = persona["nombre"]
    e = st.session_state[CLAVE]
    st.markdown(_estilo(), unsafe_allow_html=True)
    with st.container(key="chat_g_pantalla"):
        _chat_adentro(e, persona)


def _chat_adentro(e: dict, persona: dict) -> None:
    with st.container(key="chat_g_cab"):
        c1, c2, c3 = st.columns([1, 8, 3], vertical_alignment="center")
        c1.button("←", key="chat_g_volver", on_click=_cerrar, help="Minimizar: queda guardado lo que escribiste")
        c2.markdown(_cabecera(), unsafe_allow_html=True)
        c3.button("Finalizar chat", key="chat_g_fin", on_click=_al_finalizar, help="Termina la conversación y cierra el chat")
    with st.container(key="chat_g_msgs"):
        st.markdown(_html(e), unsafe_allow_html=True)
        if st.session_state.get("chat_g_fin_pregunta"):
            st.markdown('<div class="wa-in"><div class="wa-b wa-bot">⚠️ Tenés un reporte sin enviar. Si finalizás así, Germán '
                        'no se entera. ¿Qué hacemos?</div></div>', unsafe_allow_html=True)
            if _se_puede_enviar_asi(e):
                st.button("📤 Enviar a Germán", key="chat_g_t_fin_enviar", width="stretch", on_click=_fin_enviar, args=(persona,))
            st.button("🗑️ Descartar", key="chat_g_t_fin_descartar", width="stretch", on_click=_finalizar)
            st.button("↩️ Seguir", key="chat_g_t_fin_seguir", width="stretch", on_click=_fin_seguir)
        elif e["paso"] == "tipo":
            import seccion_german
            for i, t in enumerate(_tipos()):
                st.button(f"{i + 1}. {seccion_german.etiqueta_tipo(t)}", key=f"chat_g_t{i}", width="stretch",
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
            st.button("✅ Sí, enviar y finalizar", key="chat_g_si", type="primary", width="stretch",
                      on_click=lambda: st.session_state.update(chat_g_txt="sí") or _al_enter(persona))
            st.button("✖ No", key="chat_g_no", width="stretch",
                      on_click=lambda: st.session_state.update(chat_g_txt="no") or _al_enter(persona))
    import streamlit.components.v1 as components
    if e["paso"] == "producto":
        components.html(SCRIPT_EN_VIVO, height=0)
    components.html(SCRIPT_VOZ_CHAT, height=0)
    with st.container(key="chat_g_barra"):
        c_foto, c_txt, c_env = st.columns([1, 8, 1], vertical_alignment="center")
        with c_foto, st.container(key=f"chat_g_foto_{st.session_state.get('chat_g_ronda', 0)}"):
            st.file_uploader("Foto", type=["jpg", "jpeg", "png", "webp", "heic", "heif"], key=f"chat_g_foto_{st.session_state.get('chat_g_ronda', 0)}_f",
                             label_visibility="collapsed", on_change=_al_foto)
        c_txt.text_input("Escribí tu respuesta y tocá Enter", key="chat_g_txt", on_change=_al_enter, args=(persona,),
                         placeholder="Escribí un mensaje…", label_visibility="collapsed")
        c_env.button("➤", key="chat_g_enviar", on_click=_al_enter, args=(persona,), help="Enviar")
    _cursor_en_la_caja(e["paso"])


def persona_de(nombre: str, puesto: str = "") -> dict:
    """La persona que reporta para el chat, a partir de quien ya inició sesión en un link (nombre corto o completo).
    Si no está en personal.json (Mostrador Web, "Otro"...), se usa el nombre tal cual y el puesto del link."""
    from lector import personal
    p = personal.buscar(nombre, personal.cargar())
    return p if p else {"nombre": nombre, "sobrenombres": [], "puesto": puesto}


def _cursor_en_la_caja(paso: str) -> None:
    """Edu, 27/12/2026: el cursor queda solo en "Escribí un mensaje…" al abrir el chat, tras cada respuesta, tras tocar un
    botón y tras enviar. En el celular, mientras se muestran las 7 opciones (paso "tipo") no se abre el teclado: taparía los
    botones. Además baja la conversación hasta el último mensaje. Dentro del marco de streamlit.app el navegador puede no
    dejarlo hasta el primer toque."""
    import streamlit.components.v1 as components
    st.session_state["chat_g_foco"] = st.session_state.get("chat_g_foco", 0) + 1  # un script distinto por recarga
    components.html(f"""<!-- {st.session_state['chat_g_foco']} --><script>
const doc = window.parent.document, w = window.parent;
const tactil = !!(w.matchMedia && w.matchMedia('(pointer: coarse)').matches);
const sinFoco = tactil && {'true' if paso == 'tipo' else 'false'};
let n = 0, listo = sinFoco;
const t = setInterval(() => {{
  const m = doc.querySelector('.st-key-chat_g_msgs');
  if (m && n < 8) m.scrollTop = m.scrollHeight;
  const c = doc.querySelector('.st-key-chat_g_txt input');
  if (!listo && c) {{ w.focus(); c.focus({{preventScroll: true}}); if (doc.activeElement === c) listo = true; }}
  if (++n > 20) clearInterval(t);
}}, 150);
</script>""", height=0)
