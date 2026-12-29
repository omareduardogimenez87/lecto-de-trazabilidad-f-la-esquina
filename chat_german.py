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
    "codigo": "¿Y el *código de barras*? Son solo números (de 8 a 14), o tocá 📷 y sacale una foto al código. Si no lo sabés, tocá el botón.",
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


def _con_productos() -> tuple:
    import seccion_german
    return seccion_german.TIPOS_CON_PRODUCTOS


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
    """Sugerencias de Zafiro. Si el nombre no coincide entero (por ejemplo dictado: "valla aspirina" por Bayaspirina), prueba
    juntando palabras pegadas ("baya aspirina" -> "bayaspirina") y, si no, con menos palabras (la más larga primero)."""
    import re

    from lector import zafiro
    # El micrófono escribe "valla / vaya / va y aspirina" cuando se dice Bayaspirina: primero esa, después las Aspirina
    arreglado = re.sub(r"\b(?:valla|vaya|va y|baya|baja|baia|valla y)\s*(aspirina)", r"bay\1", texto, flags=re.I)
    if arreglado != texto:
        primeros = zafiro.buscar(arreglado, maximo=5)
        otros = [z for z in zafiro.buscar(re.sub(r"\b(?:valla|vaya|va y|baya|baja|baia|valla y)\s*", "", texto, flags=re.I), maximo=5)
                 if z["ean"] not in {p["ean"] for p in primeros}]
        return (primeros[:3] + otros)[:5]
    hallados = zafiro.buscar(texto, maximo=5)
    palabras = texto.split()
    if hallados or len(palabras) < 2 or texto.strip().isdigit():
        return hallados
    pruebas = ["".join(palabras[i:i + 2]) for i in range(len(palabras) - 1)]
    pruebas += [" ".join(palabras[:i] + palabras[i + 1:]) for i in range(len(palabras))]
    pruebas += sorted(palabras, key=len, reverse=True)
    for p in pruebas:
        if len(p.replace(" ", "")) >= 4 and (hallados := zafiro.buscar(p, maximo=5)):
            return hallados
    return []


def _elegir_articulo(e: dict, z: dict) -> None:
    from lector import zafiro
    e["prod"].update(nombre=_nombre_de(z), codigo=z["ean"], id=zafiro.id_interno(z["ean"]))
    e["sugeridos"] = []
    e["hist"].append(("bot", f"✅ {e['prod']['nombre']}\nID {e['prod']['id'] or '—'} · Cód. {z['ean']}\n"
                             "Ya completé el ID y el código por vos."))
    _aviso_repetido(e, e["prod"]["nombre"], z["ean"])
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
    if e["tipo"] in seccion_german.TIPOS_CON_PRODUCTOS:  # varios productos en un mismo reporte: una línea 📦 por producto
        lineas = []
        for prod in [*e.get("items", []), e["prod"]]:
            p = {k: ("" if v == "-" else v) for k, v in prod.items()}
            lineas.append("📦 " + seccion_german.linea_de_producto(p))
        return "\n".join(lineas)
    return e["mensaje"]


def _resumir(e: dict) -> None:
    import seccion_german
    e["paso"] = "confirmar"
    sub = (e.get("dict") or {}).get("tipo")  # si ya se sabe que es faltante o sobrante, se dice cuál
    rotulo = {"faltante": "🚫 Faltante", "sobrante": "➕ Sobrante"}.get(sub) if e["tipo"] in seccion_german.TIPOS_CON_PRODUCTOS else None
    e["hist"].append(("bot", f"Listo, esto es lo que voy a mandar:\n{rotulo or seccion_german.etiqueta_tipo(e['tipo'])}\n"
                             f"{resumen_texto(e)}\n¿Enviar y finalizar? Tocá Sí o No."))


def _snap(e: dict) -> None:
    """Guarda cómo estaba el chat antes de una respuesta, para poder corregirla (Edu, 27/12/2026). Empieza de cero en el menú."""
    import copy
    if e["paso"] == "tipo":
        e["pila"] = []
    e.setdefault("pila", []).append(copy.deepcopy({k: e.get(k) for k in ("paso", "tipo", "prod", "items", "mensaje", "sugeridos", "dict")}) | {"hi": len(e["hist"])})
    del e["pila"][:-15]


def _pregunta_de(e: dict) -> str:
    import seccion_german
    p = e["paso"]
    if p == "tipo":
        return MENU_CORTO
    if p == "producto":
        return "¿Qué artículo es? Escribí el nombre, el ID o el código de barras, o sacale una foto 📷 al código."
    if p == "mensaje":
        return "Contame el mensaje para Germán:"
    if p == "verificar":
        return "Verificá lo que entendí 👇"
    if p == "confirmar":
        return f"Esto es lo que voy a mandar:\n{seccion_german.etiqueta_tipo(e['tipo'])}\n{resumen_texto(e)}\n¿Enviar y finalizar? Tocá Sí o No."
    return PREGUNTAS.get(p, "").replace("*", "")


def hay_que_corregir(e: dict) -> bool:
    return e["paso"] not in ("tipo", "fin") and bool(e.get("pila"))


def corregir(e: dict) -> None:
    """Vuelve a la respuesta anterior (sin empezar de nuevo): deshace la última respuesta que cambió algo y la vuelve a preguntar."""
    pila = e.get("pila") or []
    actual = {k: e.get(k) for k in ("paso", "tipo", "prod", "items", "mensaje")}
    while pila:
        antes = pila.pop()
        if {k: antes[k] for k in actual} != actual:
            e.update(antes)
            e["hist"].append(("bot", "↩️ Dale, lo corregimos.\n" + _pregunta_de(e)))
            return


def avanzar(e: dict, texto: str, guardar=None) -> None:
    """Un mensaje del usuario (texto + Enter): lo anota y responde con la próxima pregunta."""
    import seccion_german
    texto = (texto or "").strip()
    paso = e["paso"]
    if paso in ("fin", "verificar"):
        return
    if not texto and paso in ("tipo", "producto", "mensaje", "confirmar"):
        return
    _snap(e)
    e["hist"].append(("yo", texto or "-"))
    i_yo = len(e["hist"]) - 1  # el globo de lo que se acaba de escribir (para su tilde si es el "sí")
    bajo = texto.lower()
    if bajo in ("cancelar", "salir", "empezar de nuevo") and paso != "tipo":
        e["hist"].append(("bot", "Listo, lo dejé sin mandar. Empezamos de nuevo."))
        e.update(paso="tipo", tipo=None, prod={}, items=[], mensaje="", sugeridos=[])
        e["hist"].append(("bot", MENU_CORTO))
        return
    if paso == "tipo":
        e.pop("libre", None)
        e.pop("duda", None)
        tipos = _tipos()
        elegido = tipos[int(texto) - 1] if texto.isdigit() and 1 <= int(texto) <= len(tipos) else next(
            (t for t in tipos if bajo and bajo in seccion_german.etiqueta_tipo(t).lower()), None)
        if not elegido:
            if texto and not texto.isdigit() and len(texto) >= 3:  # un texto libre: se ofrece mandarlo tal cual como "Otro"
                e["libre"] = texto
                e["hist"].append(("bot", "No lo reconocí como una de las opciones. ¿Lo mando tal cual a Germán como 📝 Otro?"))
            else:
                e["hist"].append(("bot", "No te entendí 🙈 Escribí el número de la opción (1 a %d)." % len(tipos)))
            return
        e["tipo"], e["prod"], e["items"], e["mensaje"] = elegido, {}, [], ""
        if elegido in seccion_german.TIPOS_CON_PRODUCTOS:
            e["paso"] = "producto"
            e["hist"].append(("bot", f"{seccion_german.etiqueta_tipo(elegido)} 👍\n¿Qué artículo es? Escribí el nombre, el ID o "
                                     "el código de barras: desde la 3ª letra te voy mostrando cuáles coinciden mientras escribís. También podés tocar 📷 y sacarle una foto al código."))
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
            e.update(paso="tipo", tipo=None, prod={}, items=[], mensaje="", sugeridos=[])
            e["hist"].append(("bot", "¿Querés reportar otra cosa? Tocá una opción 👇"))
            e["enviado"] = tipo_ant
        elif bajo in NO:
            e["hist"].append(("bot", "Ok, no lo mandé. Empezamos de nuevo."))
            e.update(paso="tipo", tipo=None, prod={}, items=[], mensaje="", sugeridos=[])
            e["hist"].append(("bot", MENU_CORTO))
        else:
            e["hist"].append(("bot", "Tocá Sí para enviar o No para cancelar (o escribilo)."))


def buscar_en_vivo(e: dict, texto: str) -> None:
    """Paso 'producto': mientras se escribe (el navegador manda el texto tras una pausa corta, desde la 3ª letra)
    se actualizan las sugerencias sin anotar nada en el chat. Un código de barras entero (6+ cifras) se elige solo."""
    texto = (texto or "").strip()
    e["ultimo_texto"] = texto
    hallados = _buscar(texto) if len(texto) >= 3 else []
    if len(hallados) == 1 and texto.isdigit() and len(texto) >= 6:
        _snap(e)
        e["hist"].append(("yo", texto))
        _elegir_articulo(e, hallados[0])
        return
    e["sugeridos"] = hallados


def usar_lo_escrito(e: dict) -> None:
    texto = e.get("ultimo_texto", "").strip()
    if not texto:
        return
    _snap(e)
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
    _snap(e)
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
.st-key-chat_flotante {{ position: fixed !important; right: 6px; bottom: calc(66px + env(safe-area-inset-bottom, 0px)); z-index: 999990; width: auto !important; opacity: .78;
  transform: translate3d(0, 0, 0); will-change: transform, opacity; backface-visibility: hidden; transition: opacity .25s ease; }}
.st-key-chat_flotante.chat-desliza {{ opacity: .25; }}
.st-key-chat_flotante:hover {{ opacity: 1; }}
.st-key-chat_flotante button {{ width: 44px; height: 44px; min-height: 0; padding: 0; border: 0 !important; border-radius: 16px !important;
  background: url("{{ICONO}}") center/cover no-repeat !important; box-shadow: 0 4px 14px rgba(0,0,0,.35); position: relative; overflow: visible; }}
.st-key-chat_flotante button p, .st-key-chat_flotante button [data-testid="stMarkdownContainer"] {{ display: none !important; }}
.st-key-chat_flotante button:hover {{ filter: brightness(1.06); transform: scale(1.04); }}
/* El texto debajo: se entiende que es para REPORTAR (Edu, 27/12/2026) */
.st-key-chat_flotante::after {{ content: "Reportar a Germán"; display: block; margin: 5px auto 0; width: max-content; background: #fff; color: #075E54;
  font-size:1rem; font-weight: 800; padding: .05rem .45rem; border-radius: 999px; box-shadow: 0 1px 4px rgba(0,0,0,.3);
  animation: chat-cartel 9s ease-in forwards; }}
/* El cartelito se ve unos segundos al entrar y se va con un fundido; queda solo el ícono (Edu, 27/12/2026) */
@keyframes chat-cartel {{ 0%, 70% {{ opacity: 1; }} 100% {{ opacity: 0; visibility: hidden; }} }}
@media (min-width: 900px) {{ .st-key-chat_flotante {{ right: 20px; bottom: 56px; }} .st-key-chat_flotante button {{ width: 50px; height: 50px; border-radius: 15px !important; }}
  .st-key-chat_flotante::after {{ font-size:1rem; }} }}

.st-key-chat_g_pantalla {{ position: fixed !important; inset: 0; z-index: 1000003; width: 100vw !important; max-width: none !important; height: 100dvh;
  background-color: #F4EFE6; background-image: url("data:image/svg+xml;base64,{{FONDO}}"); background-size: 160px 160px;
  display: flex; flex-direction: column; gap: 0 !important; padding: 0 !important; overflow: hidden; }}
@media (min-width: 900px) {{ .st-key-chat_g_pantalla {{ left: auto !important; width: 50vw !important; min-width: 480px; box-shadow: -4px 0 18px rgba(0,0,0,.28); }} }}
.st-key-chat_g_pantalla > [data-testid="stElementContainer"], .st-key-chat_g_pantalla > [data-testid="stVerticalBlock"] {{ width: 100%; }}
.st-key-chat_g_cab {{ flex: none; background: #fff; box-shadow: 0 1px 3px rgba(0,0,0,.15); padding: .35rem .6rem !important; gap: 0 !important; }}
.st-key-chat_g_cab [data-testid="stHorizontalBlock"] {{ flex-wrap: nowrap !important; align-items: center; gap: .3rem; max-width: 760px; margin: 0 auto; }}
.st-key-chat_g_cab [data-testid="stColumn"]:has(.st-key-chat_g_volver) {{ flex: 0 0 3.3rem !important; min-width: 3.3rem !important; width: 3.3rem !important; }}
.st-key-chat_g_cab [data-testid="stColumn"] {{ min-width: 0 !important; }}
.st-key-chat_g_cab [data-testid="stColumn"]:has(.st-key-chat_g_fin) {{ flex: 0 0 auto !important; width: auto !important; }}
.st-key-chat_g_fin button {{ min-height: 2.2rem; padding: .1rem .7rem; border-radius: 999px; border: 1px solid #d0d5d9; background: #fff; }}
.st-key-chat_g_fin button p {{ font-size:1rem !important; font-weight: 700; color: #b91c1c; white-space: nowrap; }}
.st-key-chat_g_volver button {{ border: 0 !important; background: #E7F8EE !important; box-shadow: none; padding: 0; min-height: 3.1rem; width: 3.1rem;
  border-radius: 50% !important; }}
.st-key-chat_g_volver button:active, .st-key-chat_g_volver button:hover {{ background: #CDEFDB !important; }}
.st-key-chat_g_volver button p {{ display: none !important; }}
.st-key-chat_g_volver button [data-testid="stIconMaterial"] {{ font-size: 2.1rem !important; color: #075E54 !important; font-weight: 700; }}
.wa-cab {{ display: flex; align-items: center; gap: 12px; color: #111; }}
.wa-cab img {{ width: 44px; height: 44px; border-radius: 50%; background: #eee; object-fit: cover; flex: none; }}
.wa-cab > div {{ min-width: 0; }}
.wa-cab b {{ font-size: 1.1rem; font-weight: 600; }} .wa-cab small {{ display: block; color: #667781; font-size:1rem; line-height: 1.25;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}

.st-key-chat_g_pantalla > [data-testid="stLayoutWrapper"]:has(> .st-key-chat_g_msgs) {{ flex: 1 1 0 !important; min-height: 0; }}
.st-key-chat_g_pantalla > [data-testid="stLayoutWrapper"]:has(> .st-key-chat_g_cab), .st-key-chat_g_pantalla > [data-testid="stLayoutWrapper"]:has(> .st-key-chat_g_barra) {{ flex: none !important; }}
.st-key-chat_g_msgs > * {{ flex: none !important; }}
.st-key-chat_g_msgs {{ height: 100%; min-height: 0; overflow-y: auto; overscroll-behavior: contain; padding: 10px 10px 14px !important; gap: .45rem !important; }}
.st-key-chat_g_msgs > * {{ width: 100%; max-width: 760px; margin-left: auto; margin-right: auto; }}
.wa-in {{ display: flex; flex-direction: column; gap: 6px; padding-bottom: 1rem; }}
.wa-hist {{ background: #fff; border-radius: 12px; box-shadow: 0 1px 2px rgba(0,0,0,.15); padding: .2rem .6rem; margin-bottom: 1.1rem; }}
.wa-hist > summary {{ font-weight: 700; padding: .5rem .1rem; cursor: pointer; color: #111; }}
.wa-rep {{ border-left: 4px solid #ccc; background: #fff; border: 1px solid #e6e6e6; border-left-width: 4px; border-radius: 8px; margin: .35rem 0; padding: .1rem .6rem; }}
.wa-rep > summary {{ cursor: pointer; padding: .4rem 0; font-size:1rem; color: #111; }}
.wa-rep > summary small {{ display: block; font-weight: 700; font-size:1rem; }}
.wa-rep .wa-in {{ padding: .3rem 0 .5rem; background: #F4EFE6; border-radius: 8px; padding: .5rem; }}
.wa-nuevo {{ background: #DC2626; color: #fff; border-radius: 999px; font-size:1rem; font-weight: 800; padding: .05rem .45rem; margin-left: .3rem; }}
.wa-dia {{ align-self: center; background: #fff; color: #54656f; font-size:1rem; font-weight: 600; padding: 4px 12px; border-radius: 8px;
  box-shadow: 0 1px 1px rgba(0,0,0,.1); margin: 2px 0 4px; }}
.wa-b {{ max-width: 82%; padding: 6px 9px 2px 10px; border-radius: 9px; font-size:1rem; line-height: 1.32;
  box-shadow: 0 1px 1px rgba(0,0,0,.13); white-space: pre-wrap; color: #111; }}
.wa-bot {{ background: #fff; align-self: flex-start; border-top-left-radius: 2px; }}
[class*="st-key-chat_g_eb_"]:not(.st-key-chat_g_eb_si):not(.st-key-chat_g_eb_no) {{ display: none !important; }}
.wa-edit {{ cursor: pointer; }}
.st-key-chat_g_h_meses {{ flex-wrap: nowrap !important; gap: .4rem !important; }}
.st-key-chat_g_h_meses > * {{ flex: 1 1 0 !important; min-width: 0 !important; }}
.st-key-chat_g_h_meses button p {{ font-size:1rem !important; white-space: nowrap; }}
.wa-yo {{ background: #D9FDD3; align-self: flex-end; border-top-right-radius: 2px; }}
[data-testid="stApp"]:has(.st-key-chat_g_pantalla)::after {{ content: ""; position: fixed; inset: 0; background: #EFEAE2; z-index: 1000002; }}
/* Con el chat abierto, la página no arma su propia capa (app.py le da z-index:1 a stMain): si no, el telón de arriba (::after) tapa el
   chat y la pantalla queda en blanco (28/12/2026). */
[data-testid="stApp"]:has(.st-key-chat_g_pantalla) [data-testid="stMain"] {{ z-index: auto !important; }}
@media (min-width: 900px) {{ [data-testid="stApp"]:has(.st-key-chat_g_pantalla)::after {{ display: none; }} }}
.st-key-chat_g_txt [data-testid="stTextInputRootElement"] {{ border: 1px solid #d9dde1 !important; border-radius: 999px !important; background: #fff !important; box-shadow: none !important; overflow: hidden; }}
.st-key-chat_g_txt [data-testid="stTextInputRootElement"]:focus-within {{ border-color: #8B5A9E !important; }}
.st-key-chat_g_txt input, .st-key-chat_g_txt input:focus {{ box-shadow: none !important; outline: none !important; }}
.wa-escribiendo {{ display: inline-flex; gap: 4px; padding: 6px 4px 4px; }}
.wa-escribiendo span {{ width: 8px; height: 8px; border-radius: 50%; background: #8696a0; animation: wa-punto 1s infinite ease-in-out; }}
.wa-escribiendo span:nth-child(2) {{ animation-delay: .15s; }} .wa-escribiendo span:nth-child(3) {{ animation-delay: .3s; }}
@keyframes wa-punto {{ 0%, 60%, 100% {{ transform: translateY(0); opacity: .45; }} 30% {{ transform: translateY(-5px); opacity: 1; }} }}
.st-key-chat_g_pantalla.chat-ocupado [data-testid="stBaseButton-secondary"], .st-key-chat_g_pantalla.chat-ocupado [data-testid="stBaseButton-primary"],
.st-key-chat_g_pantalla.chat-ocupado .st-key-chat_g_barra {{ pointer-events: none; opacity: .55; transition: opacity .15s; }}
.st-key-chat_g_pantalla.chat-ocupado .st-key-chat_g_cab {{ pointer-events: auto; opacity: 1; }}
.wa-foto {{ display: block; width: min(100%, 300px); height: auto; border-radius: 8px; object-fit: contain; }}
.wa-h {{ float: right; margin: 4px 0 -2px 12px; font-size:1rem; color: #667781; line-height: 1; white-space: nowrap; }}
.wa-t {{ color: #8696a0; margin-left: 2px; font-size:1rem; letter-spacing: -2px; }} .wa-t.visto {{ color: #53bdeb; }}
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
  font-size: 1rem; }}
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

# Edu, 27/12/2026: al tocar o escribir una opción se nota al instante (sin esperar al servidor): aparece tu mensaje, salen los tres
# puntitos "escribiendo…", y los botones y la caja quedan bloqueados hasta que llega la respuesta. Así no se toca dos veces.
SCRIPT_OCUPADO = """<script>
const doc = window.parent.document, w = window.parent;
let ocupado = false, fin = null, corrio = false;
const pantalla = () => doc.querySelector('.st-key-chat_g_pantalla');
const app = () => doc.querySelector('[data-testid="stApp"]');
const RESPUESTAS = /st-key-chat_g_(t\\d+|s\\d+|saltar|si|no|tal_cual|t_otro_producto|t_fin_\\w+|libre_\\w+|dd_\\w+|editar|eb_(?:si|no)|d_ok|d\\d+_c\\d+|d\\d+_c[cd]|d\\d+_pf|dt_\\w+|quien_\\w+)\\b/;
function limpiar() {
  ocupado = false; corrio = false; clearTimeout(fin);
  const p = pantalla(); if (p) p.classList.remove('chat-ocupado');
  doc.querySelectorAll('.chat-g-falso').forEach(n => n.remove());
}
function ocupar(texto) {
  const p = pantalla(), m = doc.querySelector('.st-key-chat_g_msgs'); if (!p || !m) return;
  ocupado = true; corrio = false; p.classList.add('chat-ocupado');
  if (texto) { const y = doc.createElement('div'); y.className = 'wa-in chat-g-falso'; y.innerHTML = '<div class="wa-b wa-yo"></div>'; y.firstChild.textContent = texto; m.appendChild(y); }
  const t = doc.createElement('div'); t.className = 'wa-in chat-g-falso';
  t.innerHTML = '<div class="wa-b wa-bot"><span class="wa-escribiendo"><span></span><span></span><span></span></span></div>'; m.appendChild(t);
  m.scrollTop = m.scrollHeight;
  clearTimeout(fin); fin = setTimeout(limpiar, 20000);  // por si algo falla, nunca queda trabado
}
function revisar() {  // cuando Streamlit termina de procesar, se saca lo falso (llega lo de verdad)
  const a = app(); if (!a || !ocupado) return;
  const estado = a.getAttribute('data-test-script-state');
  if (estado === 'running') corrio = true;
  else if (corrio) limpiar();
}
if (w.__chat_g_ocupado_obs) w.__chat_g_ocupado_obs.disconnect();
w.__chat_g_ocupado_obs = new MutationObserver(revisar);
if (app()) w.__chat_g_ocupado_obs.observe(app(), {attributes: true, attributeFilter: ['data-test-script-state']});
function alTocar(ev) {
  const b = ev.target.closest && ev.target.closest('.st-key-chat_g_msgs button, .st-key-chat_g_barra button');
  if (!b || b.closest('[data-testid="stFileUploader"]') || b.classList.contains('chat-g-mic')) return;
  if (ocupado) { ev.preventDefault(); ev.stopImmediatePropagation(); return; }  // segundo toque: se descarta
  if (!ev.isTrusted) return;
  const cont = b.closest('[class*="st-key-chat_g_"]');
  const clase = cont ? cont.className : '';
  if (/st-key-chat_g_enviar/.test(clase)) {
    const c = doc.querySelector('.st-key-chat_g_txt input');
    if (c && c.value.trim() && w.__chat_g_paso !== 'producto') ocupar(c.value.trim()); else if (c && c.value.trim()) ocupar('');
  } else ocupar(RESPUESTAS.test(clase) ? b.innerText.replace(/^\\d+\\.\\s*/, '').trim() : '');
}
function alEscribir(ev) {
  if (ev.key !== 'Enter' || !ev.target.closest || !ev.target.closest('.st-key-chat_g_txt')) return;
  if (ocupado) { ev.preventDefault(); ev.stopImmediatePropagation(); return; }
  if (!ev.isTrusted || !ev.target.value.trim()) return;
  ocupar(w.__chat_g_paso === 'producto' ? '' : ev.target.value.trim());
}
if (w.__chat_g_ocupado_click) doc.removeEventListener('click', w.__chat_g_ocupado_click, true);
if (w.__chat_g_ocupado_tecla) doc.removeEventListener('keydown', w.__chat_g_ocupado_tecla, true);
w.__chat_g_ocupado_click = alTocar; w.__chat_g_ocupado_tecla = alEscribir;
doc.addEventListener('click', alTocar, true); doc.addEventListener('keydown', alEscribir, true);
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
const PALABRAS = {cero: 0, uno: 1, una: 1, dos: 2, tres: 3, cuatro: 4, cinco: 5, seis: 6, siete: 7, ocho: 8, nueve: 9};
function aCifras(t) {
  return t.toLowerCase().split(/[\\s,.\\-]+/).map(p => (p in PALABRAS ? PALABRAS[p] : p)).join('').replace(/\\D/g, '');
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
    if (!c) return;
    if (win.__chat_g_numerico) {  // ID, código o cantidad: "siete siete nueve 1" -> 7791, sin espacios; se ve para confirmar
      const cifras = aCifras(c.value);
      if (cifras) escribir(c, cifras);
    }
    c.focus();  // el dictado NUNCA se envía solo: queda escrito en la caja para corregirlo y mandarlo con Enter o ➤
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


# Teclado del celular (Edu, 27/12/2026): en Android/Chrome el teclado tapa la barra de escribir porque la pantalla no se achica.
# Este script mide el área realmente visible (visualViewport) y le da ese alto al chat, así la barra queda pegada arriba del
# teclado y el último mensaje arriba de ella; al cerrar el teclado, vuelve todo abajo. Además, tocar un botón del chat no le
# saca el cursor a la barra (como en WhatsApp): el teclado no se cierra y se vuelve a abrir.
SCRIPT_TECLADO = """<script>
const doc = window.parent.document, w = window.parent, vv = w.visualViewport;
let ultimoAlto = 0;
// Chrome de Android: que el teclado ACHIQUE la página (así 100% de alto = lo que se ve) en vez de taparla.
try {
  const meta = doc.querySelector('meta[name=viewport]');
  if (meta && !/interactive-widget/.test(meta.content)) meta.content += ', interactive-widget=resizes-content';
} catch (err) {}
function poner(p, k, v) { p.style.setProperty(k, v, 'important'); }
function ajustar() {
  const p = doc.querySelector('.st-key-chat_g_pantalla');
  if (!p) return;
  const celu = w.matchMedia('(max-width: 899px)').matches;
  if (vv && celu) {
    poner(p, 'top', vv.offsetTop + 'px'); poner(p, 'bottom', 'auto'); poner(p, 'height', vv.height + 'px');
    // se calibra con lo que realmente se ve: el borde de abajo del chat tiene que coincidir con el de abajo del área visible
    const falta = (vv.offsetTop + vv.height) - p.getBoundingClientRect().bottom;
    if (Math.abs(falta) > 1) poner(p, 'height', (vv.height + falta) + 'px');
    if (Math.abs(vv.height - ultimoAlto) > 40) {  // se abrió o cerró el teclado: el último mensaje queda a la vista
      ultimoAlto = vv.height;
      const m = doc.querySelector('.st-key-chat_g_msgs');
      if (m) setTimeout(() => { m.scrollTop = m.scrollHeight; }, 60);
    }
    if (/[?&]debug_chat=1/.test(w.location.search)) {  // para mirar en el celular (con ?debug_chat=1 al final del link)
      let d = doc.getElementById('chat-g-debug');
      if (!d) { d = doc.createElement('div'); d.id = 'chat-g-debug'; d.style.cssText = 'position:fixed;left:0;bottom:0;z-index:2000000;background:#000c;color:#0f0;font:11px monospace;padding:2px 4px;pointer-events:none'; doc.body.appendChild(d); }
      const r = p.getBoundingClientRect();
      d.textContent = 'vv ' + Math.round(vv.height) + '+' + Math.round(vv.offsetTop) + ' inner ' + w.innerHeight + ' client ' + doc.documentElement.clientHeight + ' panel ' + Math.round(r.top) + '..' + Math.round(r.bottom);
    }
  } else { ['top', 'bottom', 'height'].forEach(k => p.style.removeProperty(k)); }
}
if (w.__chat_g_ajuste) { clearInterval(w.__chat_g_ajuste); }
if (vv) { if (w.__chat_g_vv) { vv.removeEventListener('resize', w.__chat_g_vv); vv.removeEventListener('scroll', w.__chat_g_vv); }
  w.__chat_g_vv = ajustar; vv.addEventListener('resize', ajustar); vv.addEventListener('scroll', ajustar); }
w.__chat_g_ajuste = setInterval(ajustar, 400);
ajustar();
function sinRobarFoco(e) {
  const b = e.target.closest && e.target.closest('.st-key-chat_g_pantalla button');
  const a = doc.activeElement;
  if (b && a && a.closest && a.closest('.st-key-chat_g_txt')) e.preventDefault();  // el cursor sigue en la barra
}
if (w.__chat_g_foco_btn) doc.removeEventListener('mousedown', w.__chat_g_foco_btn, true);
w.__chat_g_foco_btn = sinRobarFoco; doc.addEventListener('mousedown', sinRobarFoco, true);
</script>"""


# Edu, 27/12/2026: el ícono queda quieto en la pantalla (su propia capa, sin moverse con la página) y se pone transparente
# mientras se desliza, para no tapar lo que se lee; al frenar vuelve a verse normal.
SCRIPT_ICONO_QUIETO = """<script>
const doc = window.parent.document, w = window.parent;
if (w.__chat_g_desliza) doc.removeEventListener('scroll', w.__chat_g_desliza, true);
let t = null;
w.__chat_g_desliza = function (ev) {
  const el = doc.querySelector('.st-key-chat_flotante');
  if (!el || (ev.target && el.contains(ev.target))) return;
  el.classList.add('chat-desliza');
  clearTimeout(t); t = setTimeout(() => el.classList.remove('chat-desliza'), 350);
};
doc.addEventListener('scroll', w.__chat_g_desliza, true);  // captura el scroll de cualquier contenedor de la página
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
    """Dos tildes grises cuando el reporte llegó a la bandeja de Germán; dos azules solo si Germán lo vio de verdad."""
    pedido_id = e.get("enviados", {}).get(i)
    if pedido_id is None:
        return ""
    estado = _estado_del_pedido(pedido_id) if pedido_id else ""
    return '<span class="wa-t visto">✓✓</span>' if estado and estado != "nuevo" else '<span class="wa-t">✓✓</span>'


# ------------------------------------------------------------ 🗂️ Mis reportes (historial de cada persona, Edu 27/12/2026)
# Cada reporte enviado queda como un desplegable con fecha, hora y tipo, y su color según el estado REAL de la bandeja:
# rojo sin respuesta, amarillo si Germán lo vio o lo está procesando, verde si está resuelto. Se lee de los mismos reportes
# guardados en la planilla (no se duplica nada), así aparecen también los anteriores. "Finalizar chat" no lo borra.
# En Haberes y Datos clientes Zafiro se ve solo fecha, tipo y estado: nunca el contenido (en los links se entra sin clave).
PRIVADOS = ("haberes", "zafiro")
SEGUNDOS_CACHE = 60  # la planilla se lee a lo sumo una vez por minuto para toda la app (también para la campanita)
POR_PAGINA = 8
DIAS_CAMPANITA = 7  # solo cuentan como "sin leer" los cambios de la última semana (los viejos no encienden la campanita)



def _fecha(texto: str):
    from datetime import datetime
    try:
        return datetime.strptime(texto, "%d/%m/%Y %H:%M:%S")
    except Exception:
        return None


@st.cache_data(ttl=SEGUNDOS_CACHE, show_spinner=False)
def _mis_pedidos(nombre: str) -> tuple[dict, ...]:
    """Los reportes de esta persona (solo textos simples), el más nuevo primero. Vacío si la planilla no responde."""
    try:
        from lector import registro
        df = registro.leer_pedidos()
    except Exception:
        return ()
    df = df[df["usuario"] == nombre].copy()
    df["_f"] = df["fecha"].map(lambda t: _fecha(t) or _fecha("01/01/2000 00:00:00"))
    df = df.sort_values("_f", ascending=False)
    return tuple({c: str(r[c]) for c in ("id", "fecha", "tipo", "mensaje", "estado", "cambio_el", "respuesta", "respuesta_el",
                                         "leido_el", "archivado_el", "confirmado_el", "recordado_el", "agregado")} for _, r in df.iterrows())


def _clave_de(r: dict) -> str:
    """Estado visual del reporte (colores y palabras en estados_reporte.py, los mismos que usa la bandeja de Germán)."""
    import estados_reporte
    return estados_reporte.clave(r["estado"], _horas_desde(r["fecha"]), bool(r["archivado_el"]))


def _color_de(r: dict) -> str:
    return _clave_de(r)


def _palabra_de(r: dict) -> str:
    import estados_reporte
    return estados_reporte.ESTADOS[_clave_de(r)][2]


def _es_privado(r: dict) -> bool:
    return any(p in r["tipo"].lower() for p in PRIVADOS)


def _ultimo_cambio(r: dict):
    fechas = [f for f in (_fecha(r["cambio_el"]), _fecha(r["respuesta_el"])) if f]
    return max(fechas) if fechas else None


def sin_leer(nombre: str) -> list[dict]:
    """Reportes con un cambio de estado o una respuesta de Germán que la persona todavía no vio (campanita del botón)."""
    from datetime import timedelta

    from lector import registro
    corte = registro.ahora().replace(tzinfo=None) - timedelta(days=DIAS_CAMPANITA)
    salida = []
    for r in _mis_pedidos(nombre):
        cambio = _ultimo_cambio(r)
        if not cambio or cambio < corte:
            continue
        leido = _fecha(r["leido_el"])
        if leido is None or leido < cambio:
            salida.append(r)
    return salida


@st.cache_data(ttl=SEGUNDOS_CACHE, show_spinner=False)
def _mis_mensajes(nombre: str, puesto: str) -> tuple[dict, ...]:
    """Los mensajes que Germán le escribió a esta persona, a su sector o a todos (Redactar de la bandeja), el nuevo primero."""
    try:
        from lector import registro
        df = registro.mensajes_de(nombre, puesto)
    except Exception:
        return ()
    return tuple({c: str(r[c]) for c in ("id", "fecha", "asunto", "mensaje", "leido_por", "para_tipo", "para", "entendido_por", "charla")} for _, r in df.iterrows())


def mensajes_sin_leer(nombre: str, puesto: str = "") -> list[dict]:
    """Mensajes de Germán que esta persona todavía no abrió (suman a la campanita), de la última semana."""
    from datetime import timedelta

    from lector import registro
    corte = registro.ahora().replace(tzinfo=None) - timedelta(days=DIAS_CAMPANITA)
    return [m for m in _mis_mensajes(nombre, puesto)
            if nombre not in m["leido_por"].split(" ¦ ") and (_fecha(m["fecha"]) or corte) >= corte]


def registro_charla(texto: str):
    from lector import registro
    return registro.lineas_de_charla(texto)


def _entender(id_mensaje: str, nombre: str) -> None:
    from lector import registro
    registro.marcar_entendido(id_mensaje, nombre)
    _mis_mensajes.clear()


def _contestar(id_mensaje: str, nombre: str) -> None:
    from lector import registro
    texto = st.session_state.get(f"chat_g_re_{id_mensaje}", "")
    if registro.contestar_mensaje(id_mensaje, nombre, texto):
        st.session_state[f"chat_g_re_{id_mensaje}"] = ""
        _mis_mensajes.clear()


def _acciones_mensajes(persona: dict) -> None:
    """"Entendido 👍" en los avisos a un sector o a todos; contestar cuando Germán le escribe a una sola persona."""
    nombre = persona["nombre"]
    for m in list(_mis_mensajes(nombre, persona.get("puesto", "")))[:3]:
        titulo = m["asunto"] or m["mensaje"][:30]
        if m["para_tipo"] == "persona":
            charla = registro_charla(m["charla"])
            if charla and charla[-1][1] != "Germán":
                continue  # ya contestaste: queda esperando a Germán
            st.text_input(f"↩️ Contestarle a Germán ({titulo})", key=f"chat_g_re_{m['id']}", placeholder="Escribí tu respuesta")
            st.button("↩️ Enviar respuesta", key=f"chat_g_env_{m['id']}", width="stretch", on_click=_contestar, args=(m["id"], nombre))
        elif nombre not in m["entendido_por"].split(" ¦ "):
            st.button(f"Entendido 👍 · {titulo}", key=f"chat_g_ent_{m['id']}", width="stretch", on_click=_entender, args=(m["id"], nombre))


def _mensajes_html(nombre: str, puesto: str, no_leidos: set) -> str:
    mensajes = list(_mis_mensajes(nombre, puesto))
    if not mensajes:
        return ""
    filas = []
    for m in mensajes[:10]:
        nuevo = ' <span class="wa-nuevo">NUEVO</span>' if m["id"] in no_leidos else ""
        titulo = html.escape(m["asunto"]) if m["asunto"] else "Mensaje de Germán"
        filas.append(f'<details class="wa-rep" style="border-left-color:#7C3AED"{" open" if m["id"] in no_leidos else ""}><summary>'
                     f'✉️ {_fecha_corta_hist(m["fecha"])} · {titulo}{nuevo}</summary><div class="wa-in">'
                     f'<div class="wa-b wa-bot">{html.escape(m["mensaje"])}<span class="wa-h">{_fecha_corta_hist(m["fecha"])}</span></div>'
                     + "".join(f'<div class="wa-b {"wa-bot" if quien == "Germán" else "wa-yo"}">{html.escape(texto)}'
                               f'<span class="wa-h">{_fecha_corta_hist(fecha)}</span></div>'
                               for fecha, quien, texto in registro_charla(m["charla"]))
                     + ('<div class="wa-dia">👍 Entendido</div>' if nombre in m["entendido_por"].split(" ¦ ") else "")
                     + '</div></details>')
    resumen = f"✉️ Mensajes de Germán ({len(mensajes)})"
    if no_leidos:
        resumen += f' <span class="wa-nuevo">{len(no_leidos)} NUEVO{"S" if len(no_leidos) > 1 else ""}</span>'
    return f'<details class="wa-hist"{" open" if no_leidos else ""}><summary>{resumen}</summary>{"".join(filas)}</details>'


def _fecha_corta_hist(texto: str) -> str:
    f = _fecha(texto)
    return f.strftime("%d/%m %H:%M") if f else texto


def _historial_html(nombre: str, no_leidos: set, limite: int) -> str:
    pedidos = list(_mis_pedidos(nombre))
    if not pedidos:
        return ""
    abiertos = [r for r in pedidos if _clave_de(r) != "resuelto"]
    resueltos = [r for r in pedidos if _clave_de(r) == "resuelto"]
    ordenados = abiertos + resueltos  # primero los que esperan respuesta, después los resueltos
    filas = []
    for r in ordenados[:limite]:
        import estados_reporte
        color, punto, _ = estados_reporte.ESTADOS[_clave_de(r)]
        privado = _es_privado(r)
        tipo = html.escape(r["tipo"])
        nuevo = ' <span class="wa-nuevo">NUEVO</span>' if r["id"] in no_leidos else ""
        cuerpo = [f'<div class="wa-b wa-yo">{"🔒 Reporte reservado: el contenido no se muestra acá" if privado else html.escape(r["mensaje"])}'
                  f'<span class="wa-h">{_fecha_corta_hist(r["fecha"])} <span class="wa-t{" visto" if r["estado"] != "nuevo" else ""}">✓✓</span></span></div>']
        if r["estado"] != "nuevo":
            cuerpo.append(f'<div class="wa-dia">👀 Germán lo vio · {_fecha_corta_hist(r["cambio_el"])}</div>' if r["cambio_el"] else "")
        if r["estado"] in ("en proceso", "procesado"):
            cuerpo.append('<div class="wa-dia">🔧 En proceso</div>')
        if r["agregado"] and not privado:
            for linea in r["agregado"].split(" ¦ "):
                cuerpo.append(f'<div class="wa-b wa-yo">➕ {html.escape(linea)}</div>')
        if r["respuesta"]:
            texto = "💬 Germán respondió" if privado else html.escape(r["respuesta"])
            cuerpo.append(f'<div class="wa-b wa-bot">{texto}<span class="wa-h">{_fecha_corta_hist(r["respuesta_el"])}</span></div>')
        if _clave_de(r) == "resuelto":
            cuerpo.append('<div class="wa-dia">✅ Resuelto' + (f' · {_fecha_corta_hist(r["cambio_el"])}' if r["cambio_el"] else "") + "</div>")
        filas.append(f'<details class="wa-rep" style="border-left-color:{color}"><summary>{punto} {_fecha_corta_hist(r["fecha"])} · {tipo}'
                     f'<small style="color:{color}">{html.escape(_palabra_de(r))}</small>{nuevo}</summary>'
                     f'<div class="wa-in">{"".join(cuerpo)}</div></details>')
    rojos = sum(_clave_de(r) == "sin_respuesta" for r in pedidos)
    resumen = f"🗂️ Mis reportes ({len(pedidos)})" + (f" · 🔴 {rojos} sin respuesta" if rojos else "")
    if no_leidos:
        resumen += f' <span class="wa-nuevo">{len(no_leidos)} NUEVO{"S" if len(no_leidos) > 1 else ""}</span>'
    return f'<details class="wa-hist"{" open" if no_leidos else ""}><summary>{resumen}</summary>{"".join(filas)}</details>'


# ------------------------------------------------------------ acciones sobre reportes ya enviados (Edu, 27/12/2026)
# ¿Se resolvió? (Sí / Sigue igual), 🔔 recordarle a Germán (más de 48 h en rojo, una vez por día) y ➕ agregar un dato.
HORAS_PARA_RECORDAR = 48  # igual que estados_reporte.HORAS_SIN_RESPUESTA
DIAS_PARA_CONFIRMAR = 14


def _horas_desde(texto: str) -> float:
    from lector import registro
    f = _fecha(texto)
    return (registro.ahora() - f).total_seconds() / 3600 if f else 0.0


def _acciones_pendientes(nombre: str) -> list[tuple[str, dict]]:
    from lector import registro
    hoy = registro.ahora().strftime("%d/%m/%Y")
    salida = []
    for r in _mis_pedidos(nombre):
        color = _clave_de(r)
        if color == "resuelto" and not r["confirmado_el"] and _horas_desde(r["cambio_el"] or r["fecha"]) < DIAS_PARA_CONFIRMAR * 24:
            salida.append(("resuelto", r))
        elif color == "sin_respuesta" and _horas_desde(r["fecha"]) >= HORAS_PARA_RECORDAR and r["recordado_el"][:10] != hoy:
            salida.append(("recordar", r))
    return salida[:4]


def _tras_accion(mensaje: str) -> None:
    _mis_pedidos.clear()
    st.session_state[CLAVE]["hist"].append(("bot", mensaje))


def _accion(que: str, id_pedido: str) -> None:
    from lector import registro
    try:
        if que == "si":
            registro.confirmar_resuelto(id_pedido)
            _tras_accion("🎉 ¡Genial! Lo dejé como resuelto.")
        elif que == "igual":
            registro.reabrir_por_persona(id_pedido)
            _tras_accion("Ok, lo volví a abrir: le va a aparecer a Germán como el mismo reporte, sin repetirlo.")
        elif que == "recordar":
            if registro.recordar_pedido(id_pedido):
                _tras_accion("🔔 Listo, le recordé a Germán. Puedo volver a recordárselo mañana si sigue sin respuesta.")
            else:
                _tras_accion("Hoy ya le recordé este reporte. Probá mañana.")
    except Exception:
        _tras_accion("⚠️ No pude conectar con la planilla. Probá de nuevo en unos segundos.")


def _agregar_elegir() -> None:
    st.session_state[CLAVE]["elegir_agregar"] = True


def _agregar_a(id_pedido: str, titulo: str) -> None:
    e = st.session_state[CLAVE]
    e["elegir_agregar"], e["agregando"] = False, id_pedido
    e["hist"].append(("bot", f"➕ Escribí el dato que querés sumar a «{titulo}». Queda con la fecha y la hora, y Germán lo ve como novedad. "
                             "(Para no agregar nada, escribí cancelar.)"))


def _mis_recibos_ui(nombre: str) -> None:
    """Quien mandó un reclamo de haberes puede abrir el recibo que subió (para comprobar qué adjuntó)."""
    import fotos_reportes
    try:
        con_recibo = set(fotos_reportes.dias_de_recibos())
        mios = [r for r in _mis_pedidos(nombre) if "haberes" in r["tipo"].lower() and r["id"] in con_recibo][:3]
    except Exception:
        return
    if not mios:
        return
    with st.expander("📎 Ver el recibo que adjunté", expanded=False):
        for r in mios:
            st.caption(f"Reclamo del {_fecha_corta_hist(r['fecha'])}")
            datos = fotos_reportes.leer_recibo(r["id"])
            if datos and datos[:4] == b"%PDF":
                st.download_button("📄 Abrir el PDF", datos, file_name="recibo.pdf", mime="application/pdf", key=f"chat_g_pdf_{r['id']}")
            elif datos:
                st.image(datos, width=300)
            else:
                st.caption("(el recibo ya no está: se borra al resolverse o a los 2 meses)")


def _acciones_ui(persona: dict, e: dict) -> None:
    if e["paso"] != "tipo":
        return
    nombre = persona["nombre"]
    _mis_recibos_ui(nombre)
    for i, (que, r) in enumerate(_acciones_pendientes(nombre)):
        tipo = html.escape(r["tipo"])
        if que == "resuelto":
            st.markdown(f'<div class="wa-in"><div class="wa-b wa-bot">✅ Germán marcó como resuelto «{tipo}» ({_fecha_corta_hist(r["fecha"])}). '
                        '¿Se resolvió?</div></div>', unsafe_allow_html=True)
            c1, c2 = st.columns(2)
            c1.button("Sí, se resolvió", key=f"chat_g_t_acc_si_{i}", width="stretch", on_click=_accion, args=("si", r["id"]))
            c2.button("Sigue igual", key=f"chat_g_t_acc_ig_{i}", width="stretch", on_click=_accion, args=("igual", r["id"]))
        else:
            st.markdown(f'<div class="wa-in"><div class="wa-b wa-bot">🔴 «{tipo}» ({_fecha_corta_hist(r["fecha"])}) lleva más de 2 días '
                        'sin respuesta.</div></div>', unsafe_allow_html=True)
            st.button("🔔 Recordarle a Germán", key=f"chat_g_t_acc_rec_{i}", width="stretch", on_click=_accion, args=("recordar", r["id"]))
    abiertos = [r for r in _mis_pedidos(nombre) if _clave_de(r) != "resuelto"][:5]
    if abiertos and not e.get("elegir_agregar"):
        st.button("➕ Agregar un dato a un reporte enviado", key="chat_g_t_agregar", width="stretch", on_click=_agregar_elegir)
    if abiertos and e.get("elegir_agregar"):
        for i, r in enumerate(abiertos):
            st.button(f"{_fecha_corta_hist(r['fecha'])} · {r['tipo']}", key=f"chat_g_t_ag_{i}", width="stretch",
                      on_click=_agregar_a, args=(r["id"], r["tipo"]))


# ------------------------------------------------------------ 🚫 Avisar faltante desde un producto + aviso de repetidos (Edu, 27/12/2026)
@st.cache_data(ttl=SEGUNDOS_CACHE, show_spinner=False)
def _faltantes_abiertos() -> tuple[tuple[str, str, str], ...]:
    """(quién, fecha, mensaje) de los faltantes y pedidos de reposición de la última semana que Germán todavía no finalizó."""
    try:
        from datetime import timedelta

        from lector import registro
        df = registro.leer_pedidos()
        corte = registro.ahora() - timedelta(days=7)
    except Exception:
        return ()
    salida = []
    for r in df.itertuples():
        f = _fecha(r.fecha)
        if f and f >= corte and r.estado != "finalizado" and not r.archivado_el and ("Faltante" in r.tipo or "reposición" in r.tipo.lower()):
            salida.append((r.usuario, r.fecha, r.mensaje))
    return tuple(salida)


def ya_avisaron(nombre: str, codigo: str = "") -> list[tuple[str, str]]:
    """Quién y cuándo ya avisó este mismo producto (por código de barras o por nombre) y sigue abierto."""
    from lector import registro
    cod = "".join(ch for ch in (codigo or "") if ch.isdigit())
    nom = " ".join((nombre or "").lower().split())
    hallados = []
    for usuario, fecha, mensaje in _faltantes_abiertos():
        m = mensaje.lower()
        if (cod and cod in m.replace(" ", "")) or (len(nom) >= 6 and nom in " ".join(m.split())):
            hallados.append((usuario.split()[0] if usuario else "Alguien", fecha))
    return hallados


def _aviso_repetido(e: dict, nombre: str, codigo: str) -> None:
    try:
        previos = ya_avisaron(nombre, codigo)
    except Exception:
        return
    if not previos:
        return
    hoy = _fecha_corta_hist(previos[0][1])
    quien = ", ".join(dict.fromkeys(u for u, _ in previos))
    e["hist"].append(("bot", f"⚠️ {quien} ya avisó este producto ({hoy}) y sigue abierto. Podés enviarlo igual: "
                             "Germán ve los dos avisos juntos."))


def _avisar(nombre: str, codigo: str, id_: str) -> None:
    """Abre el chat con el producto ya cargado (nombre, código e ID): solo falta la cantidad."""
    persona = st.session_state.get("chat_g_persona")
    if not persona:
        return
    e = estado_nuevo(persona)
    st.session_state[CLAVE], st.session_state["chat_g_de"] = e, persona
    tipo = _tipos()[0]
    e["tipo"], e["prod"] = tipo, {"nombre": nombre, "codigo": codigo, "id": id_}
    e["hist"] = [("bot", f"¡Hola {persona.split()[0]}! 👋 Armo el aviso de faltante con lo que escaneaste."),
                 ("yo", f"🚫 Faltante: {nombre}"), ("bot", f"✅ {nombre}\nID {id_ or '—'} · Cód. {codigo or '—'}\nYa lo completé por vos.")]
    _aviso_repetido(e, nombre, codigo)
    _siguiente_pregunta(e)
    _abrir()


def boton_avisar_faltante(nombre: str, codigo: str = "", id_: str = "", lugar: str = "") -> None:
    """🚫 Botón "Avisar faltante a Germán" para un producto buscado o escaneado (no en Consulta Clientes: sin chat no hay botón)."""
    if not st.session_state.get("chat_g_persona") or not (nombre or codigo):
        return
    clave = "".join(ch for ch in f"{lugar}_{codigo or nombre}" if ch.isalnum() or ch == "_")[:60]
    st.button("🚫 Avisar faltante a Germán", key=f"avisar_falt_{clave}", on_click=_avisar, args=(nombre or codigo, codigo, id_))


def _cabecera() -> str:
    return (f'<div class="wa-cab"><img src="{_avatar_uri()}"><div><b>Germán I.</b>'
            f'<small>🤖 Asistente automático</small></div></div>')


def _html(e: dict) -> str:
    """La conversación: el chip "Hoy" y los globos, cada uno con su hora (y sus tildes si es mío)."""
    from lector import registro
    horas = e.setdefault("horas", [])
    while len(horas) < len(e["hist"]):  # la hora de cada globo: la del momento en que apareció, hora de Argentina (no la del servidor)
        horas.append(registro.ahora().strftime("%H:%M"))
    def _cuerpo(i: int, t: str) -> str:
        if i == e.get("foto_i") and e.get("foto_prev"):  # la foto, en un globo de buen tamaño
            return f'<img class="wa-foto" src="data:image/jpeg;base64,{e["foto_prev"]}"><br>{html.escape(t)}'
        return html.escape(t)
    editables = _editables(e)
    burbujas = '<div class="wa-dia">Hoy</div>' + "".join(
        f'<div class="wa-b wa-{q}{" wa-edit" if i in editables and q == "yo" else ""}"{f" data-eb={i}" if i in editables and q == "yo" else ""}>{_cuerpo(i, t)}'
        f'<span class="wa-h">{"✏️ " if i in editables and q == "yo" else ""}{horas[i]}{_tildes(e, i) if q == "yo" else ""}</span></div>'
        for i, (q, t) in enumerate(e["hist"]))
    return f'<div class="wa-in">{burbujas}</div>'


# ---- Editar tocando una burbuja mía antes de enviar (Edu, 27/12/2026) ----
def _editables(e: dict) -> set:
    """Índices de las burbujas mías que se pueden editar: las de un reporte sin enviar (no las ya enviadas)."""
    if e["paso"] in ("tipo", "fin") or e.get("editar_i") is not None:
        return set()
    return {s["hi"] for s in e.get("pila", []) if "hi" in s and s["hi"] < len(e["hist"]) and e["hist"][s["hi"]][0] == "yo"}


def _editar_burbuja(i: int) -> None:
    e = st.session_state[CLAVE]
    if i not in _editables(e):
        return
    despues = [j for j in range(i + 1, len(e["hist"])) if e["hist"][j][0] == "yo"]
    if despues:  # lo que sigue se vuelve a contestar: se avisa antes
        e["editar_i"] = i
        e["hist"].append(("bot", f"⚠️ Si editás ese mensaje, hay que volver a contestar lo que vino después ({len(despues)} respuesta"
                                 f"{'s' if len(despues) > 1 else ''}). ¿Seguimos?"))
    else:
        _aplicar_edicion(i)


def _aplicar_edicion(i: int) -> None:
    e = st.session_state[CLAVE]
    e.pop("editar_i", None)
    pila = e.get("pila", [])
    k = next((n for n, s in enumerate(pila) if s.get("hi") == i), None)
    if k is None:
        return
    antes = pila[k]
    texto = e["hist"][i][1]
    e.update({c: antes[c] for c in ("paso", "tipo", "prod", "items", "mensaje", "sugeridos", "dict")})
    del pila[k:]
    del e["hist"][i:]
    del e.get("horas", [])[i:]
    if (e.get("foto_i") or 0) >= i:
        for c in ("foto", "foto_prev", "foto_i", "foto_pdf"):
            e.pop(c, None)
    e.pop("libre", None)
    st.session_state["chat_g_txt"] = "" if texto in ("-",) or texto.startswith(("✅", "📸", "📄")) else texto
    e["hist"].append(("bot", "✏️ Dale, corregilo y mandalo de nuevo.\n" + _pregunta_de(e)))


def _cancelar_edicion() -> None:
    e = st.session_state[CLAVE]
    e.pop("editar_i", None)
    e["hist"].append(("bot", "Ok, lo dejamos como estaba."))


SCRIPT_EDITAR = """<script>
const doc = window.parent.document;
if (window.parent.__chat_g_eb) doc.removeEventListener('click', window.parent.__chat_g_eb, true);
window.parent.__chat_g_eb = function (ev) {
  const b = ev.target.closest && ev.target.closest('.st-key-chat_g_msgs .wa-edit[data-eb]');
  if (!b || !ev.isTrusted) return;
  const boton = doc.querySelector('.st-key-chat_g_eb_' + b.getAttribute('data-eb') + ' button');
  if (boton) boton.click();
};
doc.addEventListener('click', window.parent.__chat_g_eb, true);
</script>"""


def _guardador(persona: dict, e: dict):
    def guardar(tipo, texto_):
        if GUARDAR_REAL:
            from lector import registro
            import fotos_reportes
            grande = e.get("foto", "")
            r = registro.guardar_pedido(persona["nombre"], tipo, texto_, persona["puesto"], fotos_reportes.MARCA if grande else "")
            if grande:  # la foto nítida va aparte (pestaña "Fotos reportes"); en el reporte queda solo la marca
                try:
                    if "haberes" in str(tipo).lower():  # el recibo de sueldo va a su carpeta, con borrado al resolver y tope de 2 meses
                        fotos_reportes.guardar_recibo(r["id"], grande)
                    else:
                        fotos_reportes.guardar(r["id"], grande)
                except Exception:
                    pass  # el reporte ya quedó; sin la foto se avisa en la bandeja
            for k in ("foto", "foto_prev", "foto_i", "foto_pdf"):
                e.pop(k, None)  # la foto va con este reporte; el próximo arranca sin foto
            _mis_pedidos.clear()  # el reporte nuevo aparece enseguida en "Mis reportes"
            return r
    return guardar


# ---------------------------------------------------------------- dictado de corrido (Edu, 27/12/2026)
CAMPOS_DICTADO = (("nombre", "Artículo"), ("id", "ID"), ("codigo", "Código"), ("zafiro", "Zafiro"), ("fisico", "Físico"))
TIPO_DICTADO = {"faltante": "🚫 Faltante", "sobrante": "🚫 Sobrante", "reposicion": "📦 Reposición"}


def _empezar_dictado(e: dict, texto: str, ya_dicho: bool = False) -> None:
    """Una frase dicha o escrita de corrido: se separa en campos y queda una tarjeta para verificar antes de seguir."""
    import dictado
    if not ya_dicho:
        _snap(e)
        e["hist"].append(("yo", texto))
    r = dictado.entender(texto, _buscar)
    e.update(dict=r, paso="verificar", sugeridos=[], editando=None)
    e["hist"].append(("bot", "Entendí esto 👇 Verificalo: si algo está mal, tocá ✏️ o decime la corrección (por ejemplo «no, " + ("fueron 20 horas de feriados" if r.get("clase") == "haberes" else "el físico es 5") + "»)."))


def _tarjeta(e: dict) -> str:
    """Los datos entendidos, uno por renglón; marca lo que falta o quedó dudoso."""
    import html as _h
    r = e["dict"]
    if r.get("clase") == "haberes":
        return _tarjeta_haberes(r)
    if r.get("tipo"):
        filas = [f"📍 Lo voy a cargar en: <b>{TIPO_DICTADO[r['tipo']]}</b>"]
    elif r.get("duda_tipos"):
        filas = ["❓ <b>¿Es " + " o ".join(TIPO_DICTADO[t].split(" ", 1)[1].lower() for t in r["duda_tipos"]) + "?</b> Tocá una opción para cargarlo."]
    else:
        filas = ["❓ <b>¿Dónde lo cargo?</b> Tocá una opción."]
    falta = "<i>❓ falta</i>"
    for n, it in enumerate(r["items"], 1):
        pref = f"{n}) " if len(r["items"]) > 1 else ""
        nombre = it.get("nombre") or it.get("nombre_dicho")
        marca = " ⚠️ elegí cuál" if it.get("estado") == "elegir" else " ⚠️ no está en Zafiro" if it.get("estado") in ("no_encontrado", "id_no_esta") else ""
        filas.append(f"📦 {pref}<b>{_h.escape(nombre) if nombre else falta}</b>{marca}")
        if it.get("conflicto_nombre"):
            filas.append(f"⚠️ Dijiste «{_h.escape(it['conflicto_nombre'])}», pero ese ID es otro artículo.")
        filas.append(f"ID {_h.escape(it['id']) if it.get('id') else falta} · Cód. {_h.escape(it['codigo']) if it.get('codigo') else falta}")
        if "pedir" in it:
            filas.append(f"Reponer: <b>{it['pedir']}</b>")
        if "zafiro" in it or "fisico" in it or "pedir" not in it:
            prop = " ⚠️ propuesto, confirmalo" if "fisico" in it.get("propuestos", []) else ""
            filas.append(f"Zafiro: <b>{it.get('zafiro', '❓')}</b> · Físico: <b>{it.get('fisico', '❓')}</b>{prop}")
        if it.get("faltan"):
            filas.append(f"➡️ Faltan <b>{it['faltan']}</b>")
        if it.get("sobran"):
            filas.append(f"➡️ Sobran <b>{it['sobran']}</b>")
        if it.get("conflicto"):
            c = it["conflicto"]
            filas.append(f"⚠️ Dijiste que faltan {c['dicho']}, pero de {it['zafiro']} a {it['fisico']} faltan {c['cuenta']}.")
        for extra in ("donde", "ingreso"):
            if it.get(extra):
                filas.append(("Dónde busqué: " if extra == "donde" else "Último ingreso: ") + _h.escape(it[extra]))
        if it.get("equipo") and not it.get("donde"):
            filas.append("Lo buscó todo el equipo")
        for o in it.get("observaciones", []):
            filas.append("📝 " + _h.escape(o))
        for d in it.get("dudas", []):
            filas.append("⚠️ " + _h.escape(d))
    filas.append(f"<span style='opacity:.6'>🗣️ Dijiste: {_h.escape(r['frase'])}</span>")
    return '<div class="wa-in"><div class="wa-b wa-bot">' + "<br>".join(filas) + "</div></div>"


AVISO_RECIBO = ("La foto se guarda en el Drive de la app para que Germán la compare. Se borra al resolverse, o a los 2 meses como máximo. "
                "Consejo: tapá el CUIL y el número de cuenta antes de subirla.")


def _tarjeta_haberes(r: dict) -> str:
    """El reclamo de horas: período, lo que dice el recibo, lo trabajado y la diferencia (solo horas, nada de plata)."""
    import html as _h

    import dictado
    f = ["📍 Lo voy a cargar en: <b>💰 Reclamo de haberes</b>",
         f"🗓️ Recibo de <b>{dictado.nombre_periodo(r['periodo'])}</b>" + ("" if r.get("periodo_dicho") or r.get("periodo_recibo") else " <i>(lo puse por la fecha de hoy)</i>"),
         f"El recibo dice: <b>{r['recibo'] if r.get('recibo') is not None else '❓'}</b> horas extras"]
    det = []
    for clave, rot in (("dom", "domingos"), ("fer", "feriados")):
        if r.get(f"{clave}_n") is not None or r.get(f"{clave}_h") is not None:
            det.append(f"{rot}: {r[f'{clave}_h']} h" if r.get(f"{clave}_h") is not None else f"{r.get(f'{clave}_n')} {rot}")
    f.append(f"Trabajadas: <b>{r['real'] if r.get('real') is not None else '❓'}</b> horas" + (f" ({' · '.join(det)})" if det else ""))
    faltan = dictado.pendientes_haberes(r)
    if faltan:
        f.append("❓ <b>Falta saber " + faltan[-1][0].lower() + faltan[-1][1:] + ".</b> Tocá ✏️ para ponerlo; sin ese dato no calculo la diferencia.")
    if r.get("dif") is not None:
        f.append(f"➡️ Diferencia: <b>{r['dif']} horas</b>" + (" a tu favor" if r["dif"] > 0 else ""))
    for clave, rot in (("dom", "Domingos"), ("fer", "Feriados")):
        if r.get(f"{clave}_dias"):
            f.append(f"📅 {rot}: {', '.join(map(str, r[f'{clave}_dias']))}")
    f += ["⚠️ " + _h.escape(a) for a in r.get("avisos", [])]
    f.append(f"<span style='opacity:.6'>🗣️ Dijiste: {_h.escape(r['frase'])}</span>")
    return '<div class="wa-in"><div class="wa-b wa-bot">' + "<br>".join(f) + "</div></div>"


def _h_editar(campo: str) -> None:
    e = st.session_state[CLAVE]
    e["editando"] = (None, campo)
    rot = {"recibo": "las horas que dice el recibo", "total": "el total de horas trabajadas", "dom": "las horas de domingos", "fer": "las horas de feriados"}[campo]
    e["hist"].append(("bot", f"✏️ Escribí o dictá {rot} (solo el número)."))


def _h_mes(paso: int) -> None:
    import dictado
    dictado.mover_periodo(st.session_state[CLAVE]["dict"], paso)


def _h_dias(clave: str, llave: str) -> None:
    import dictado
    r = st.session_state[CLAVE]["dict"]
    r[f"{clave}_dias"] = sorted(int(x.split()[-1]) for x in st.session_state.get(llave, []))
    dictado.calcular_haberes(r)


def _h_recibo() -> None:
    """Sube el recibo (foto, captura o PDF): solo se lee el mes y el año; lo demás no se guarda ni se muestra."""
    import dictado
    import recibo_periodo
    e = st.session_state[CLAVE]
    r = e["dict"]
    ronda = st.session_state.get("chat_g_ronda_recibo", 0)
    archivo = st.session_state.get(f"chat_g_recibo_{ronda}")
    st.session_state["chat_g_ronda_recibo"] = ronda + 1
    if archivo is None:
        return
    datos = archivo.getvalue()
    es_pdf = archivo.name.lower().endswith(".pdf") or datos[:4] == b"%PDF"
    if es_pdf:  # el PDF se guarda tal cual (hasta 3 MB) como recibo del reclamo
        import base64
        if len(datos) <= 3_000_000:
            e["foto"], e["foto_prev"], e["foto_pdf"] = base64.b64encode(datos).decode("ascii"), "", True
            e["hist"].append(("yo", "📄 Recibo (PDF)"))
            e["foto_i"] = len(e["hist"]) - 1
        else:
            e["hist"].append(("bot", "📄 El PDF pesa más de 3 MB y no lo pude adjuntar. Probá con una captura de pantalla."))
    else:  # la foto o captura queda adjunta al reclamo, igual que las demás fotos del chat
        import fotos_reportes
        grande, previa = fotos_reportes.preparar(datos)
        if grande:
            e["foto"], e["foto_prev"] = grande, previa
            e["hist"].append(("yo", "📸 Recibo"))
            e["foto_i"] = len(e["hist"]) - 1
    periodos = recibo_periodo.periodo_del_recibo(datos, archivo.name)
    if not periodos:
        e["hist"].append(("bot", "No pude ver de qué mes es el recibo. Dejé el mes por la fecha de hoy: si no es, cambialo con ◀ ▶."))
        return
    antes = r["periodo"] if not r.get("periodo_recibo") else None
    r["periodo"], r["periodo_recibo"] = periodos[0], True
    dictado.calcular_haberes(r)
    msg = f"🗓️ El recibo es de {dictado.nombre_periodo(periodos[0])}."
    if len(periodos) > 1:
        msg += " Vi varias fechas: " + ", ".join(dictado.nombre_periodo(p) for p in periodos) + f". Usé {dictado.nombre_periodo(periodos[0])}; si no es, cambialo con ◀ ▶."
    if antes and antes != periodos[0]:
        msg += f" (Por la fecha de hoy sería {dictado.nombre_periodo(antes)}: vale lo que dice el recibo.)"
    e["hist"].append(("bot", msg))


def _botones_haberes(e: dict) -> None:
    import calendar

    import dictado
    r = e["dict"]
    with st.container(key="chat_g_h_meses", horizontal=True):
        st.button("◀ Mes anterior", key="chat_g_h_mes_menos", width="stretch", on_click=_h_mes, args=(-1,))
        st.button("Mes siguiente ▶", key="chat_g_h_mes_mas", width="stretch", on_click=_h_mes, args=(1,))
    st.pills("✏️ Corregir un dato", ["El recibo dice", "Total trabajadas", "Horas domingos", "Horas feriados"], key="chat_g_h_ed", on_change=_h_editar_pill)
    a, m = r["periodo"]
    dias = [f"{['lun', 'mar', 'mié', 'jue', 'vie', 'sáb', 'dom'][calendar.weekday(a, m, d)]} {d}" for d in range(1, calendar.monthrange(a, m)[1] + 1)]
    with st.expander("📅 Fechas de domingos y feriados (opcional)"):
        for clave, rot in (("dom", "Domingos trabajados"), ("fer", "Feriados trabajados")):
            llave = f"chat_g_h_{clave}_{a}_{m}"
            if llave not in st.session_state:
                st.session_state[llave] = [x for x in dias if int(x.split()[-1]) in r.get(f"{clave}_dias", [])]
            st.multiselect(rot, dias, key=llave, on_change=_h_dias, args=(clave, llave), placeholder="Tocá los días")
    with st.expander("📎 Adjuntar el recibo (opcional)"):
        st.caption(AVISO_RECIBO)
        st.file_uploader("Foto, captura o PDF del recibo", type=["jpg", "jpeg", "png", "webp", "heic", "heif", "pdf"],
                         key=f"chat_g_recibo_{st.session_state.get('chat_g_ronda_recibo', 0)}", on_change=_h_recibo)
    falta = dictado.pendientes_haberes(r)
    st.button("✅ Está bien, seguir" if not falta else "Falta: " + ", ".join(falta), key="chat_g_d_ok", type="primary", width="stretch",
              disabled=bool(falta), on_click=_seguir_dictado)
    st.button("🗑️ Empezar de nuevo", key="chat_g_d_no", width="stretch",
              on_click=lambda: avanzar(st.session_state[CLAVE], "cancelar") or st.session_state[CLAVE].update(paso="tipo", dict=None))


def _dic(f, *a) -> None:
    import dictado
    e = st.session_state[CLAVE]
    f(e["dict"], *a)
    e["editando"] = None


def _tipo_dictado(t: str) -> None:
    st.session_state[CLAVE]["dict"]["tipo"] = t


def _editar_campo(i: int, campo: str) -> None:
    e = st.session_state[CLAVE]
    e["editando"] = (i, campo)
    nombre = dict(CAMPOS_DICTADO)[campo]
    e["hist"].append(("bot", f"✏️ {nombre}: escribilo o dictalo." + (" Solo números." if campo != "nombre" else "")))


def _editar_pill(i: int) -> None:
    llave = f"chat_g_d{i}_ed"
    rot = st.session_state.get(llave)
    st.session_state[llave] = None  # queda listo para elegir otro
    campo = next((c for c, r in CAMPOS_DICTADO if r == rot), None)
    if campo:
        _editar_campo(i, campo)


def _h_editar_pill() -> None:
    rot = st.session_state.get("chat_g_h_ed")
    st.session_state["chat_g_h_ed"] = None
    campo = {"El recibo dice": "recibo", "Total trabajadas": "total", "Horas domingos": "dom", "Horas feriados": "fer"}.get(rot)
    if campo:
        _h_editar(campo)


def _confirmar_cuenta(i: int, usar_cuenta: bool) -> None:
    it = st.session_state[CLAVE]["dict"]["items"][i]
    c = it.pop("conflicto", None)
    if c and usar_cuenta:
        it["faltan_dicho"] = str(c["cuenta"])
    elif c:
        it["faltan"] = c["dicho"]  # se deja lo que dijo, a propósito
        it["faltan_forzado"] = True


def _sacar_propuesta(i: int) -> None:
    st.session_state[CLAVE]["dict"]["items"][i].pop("propuestos", None)


def _al_enter_dictado(e: dict, texto: str) -> None:
    """Con la tarjeta a la vista: un dato que se estaba editando, o una corrección dicha ('no, el físico es 5')."""
    import copy

    import dictado
    texto = (texto or "").strip()
    if not texto:
        return
    r = e["dict"]
    e["hist"].append(("yo", texto))
    if e.get("editando"):
        i, campo = e.pop("editando")
        if campo != "nombre" and not _cifras_ok(texto):
            e["hist"].append(("bot", "Ahí van solo números 🙈 Probá de nuevo con ✏️."))
            return
        if i is None:
            dictado.poner_haberes(r, campo, texto)
        else:
            dictado.poner(r, i, campo, texto, _buscar)
        return
    antes = copy.deepcopy(r)
    dictado.corregir(r, texto, _buscar)
    if r == antes:
        e["hist"].append(("bot", "No entendí qué cambiar 🙈 Tocá ✏️ en el dato o decilo de otra forma."))


def _cifras_ok(texto: str) -> bool:
    import dictado
    return bool(dictado.palabras_a_cifras(texto).replace(" ", "").isdigit())


def _seguir_dictado() -> None:
    """Lo verificado pasa al reporte (mismos campos que el formulario) y sigue el resumen para enviar."""
    import dictado
    import seccion_german
    e = st.session_state[CLAVE]
    r = e["dict"]
    if r.get("clase") == "haberes":
        if dictado.pendientes_haberes(r):
            return
        e["tipo"] = next(t for t in _tipos() if "haberes" in t.lower())
        e["items"], e["prod"], e["mensaje"] = [], {}, dictado.texto_haberes(r)
        e["hist"].append(("yo", "✅ Está bien"))
        e["editando"] = None
        _resumir(e)
        return
    if dictado.pendientes(r):
        return
    prods = [dictado.a_producto(it, r["tipo"]) for it in r["items"]]
    e["tipo"] = next(t for t in seccion_german.TIPOS_CON_PRODUCTOS if ("repos" in t.lower()) == (r["tipo"] == "reposicion"))
    e["items"], e["prod"], e["mensaje"] = prods[:-1], prods[-1], ""
    e["hist"].append(("yo", "✅ Está bien"))
    e["editando"] = None
    _resumir(e)


def _tarjeta_botones(e: dict) -> None:
    import dictado
    r = e["dict"]
    if e.get("editando"):
        return
    if r.get("clase") == "haberes":
        _botones_haberes(e)
        return
    if not r.get("tipo"):
        opciones = {t: TIPO_DICTADO[t] for t in r.get("duda_tipos") or TIPO_DICTADO}
        cols = st.columns(len(opciones))
        for col, (t, rot) in zip(cols, opciones.items()):
            col.button(rot, key=f"chat_g_dt_{t}", width="stretch", on_click=_tipo_dictado, args=(t,))
    for i, it in enumerate(r["items"]):
        for j, z in enumerate(it.get("candidatos", [])):
            st.button(f"{j + 1}. {_nombre_de(z)}", key=f"chat_g_d{i}_c{j}", width="stretch", on_click=_dic, args=(dictado.elegir, i, z))
        if it.get("conflicto"):
            c = it["conflicto"]
            st.button(f"Usar {c['cuenta']} (la cuenta)", key=f"chat_g_d{i}_cc", width="stretch", on_click=_confirmar_cuenta, args=(i, True))
            st.button(f"Dejar {c['dicho']} como dije", key=f"chat_g_d{i}_cd", width="stretch", on_click=_confirmar_cuenta, args=(i, False))
        if "fisico" in it.get("propuestos", []):
            st.button(f"✅ Sí, físico {it['fisico']}", key=f"chat_g_d{i}_pf", width="stretch", on_click=_sacar_propuesta, args=(i,))
        st.pills("✏️ Corregir un dato", [rot for _, rot in CAMPOS_DICTADO], key=f"chat_g_d{i}_ed", on_change=_editar_pill, args=(i,))
    falta = dictado.pendientes(r)
    st.button("✅ Está bien, seguir" if not falta else "Falta: " + ", ".join(falta), key="chat_g_d_ok", type="primary", width="stretch",
              disabled=bool(falta), on_click=_seguir_dictado)
    st.button("🗑️ Empezar de nuevo", key="chat_g_d_no", width="stretch",
              on_click=lambda: avanzar(st.session_state[CLAVE], "cancelar") or st.session_state[CLAVE].update(paso="tipo", dict=None))


def _al_enter(persona: dict) -> None:
    e = st.session_state[CLAVE]
    texto = st.session_state.get("chat_g_txt", "")
    if e.get("agregando"):  # sumar un dato a un reporte ya enviado
        e["hist"].append(("yo", texto or "-"))
        if texto.strip().lower() in ("cancelar", ""):
            e["hist"].append(("bot", "Listo, no agregué nada."))
        else:
            from lector import registro
            try:
                registro.agregar_a_pedido(e["agregando"], texto)
                _mis_pedidos.clear()
                e["hist"].append(("bot", "✅ Dato agregado al reporte. Germán lo ve como novedad."))
            except Exception:
                e["hist"].append(("bot", "⚠️ No pude conectar con la planilla. Probá de nuevo en unos segundos."))
                return
        e["agregando"] = None
        st.session_state["chat_g_txt"] = ""
        return
    if texto.strip() and _repetido("texto:" + texto.strip().lower(), 1.2):
        st.session_state["chat_g_txt"] = ""  # el mismo mensaje dos veces seguidas: la segunda no cuenta
        return
    if e["paso"] == "verificar":
        _al_enter_dictado(e, texto)
        st.session_state["chat_g_txt"] = ""
        return
    import dictado as _dic_mod
    if e["paso"] == "tipo" and not e.get("libre") and (libre := _dic_mod.tipo_libre(texto)):
        clave, mensaje = libre  # "tengo una sugerencia: ...": ya se sabe el tipo, se salta el menú
        tipo = next((t for t in _tipos() if clave in t.lower() or (clave == "zafiro" and "zafiro" in t.lower())), None)
        if tipo and tipo not in _con_productos():
            _snap(e)
            e["hist"].append(("yo", texto))
            e["tipo"], e["prod"], e["items"], e["mensaje"] = tipo, {}, [], mensaje
            _resumir(e)
            st.session_state["chat_g_txt"] = ""
            return
    manual = st.session_state.pop("chat_g_envio_manual", False)
    if e["paso"] == "tipo" and not e.get("duda") and len(texto.split()) >= 3 and not texto.strip().isdigit():
        dest = _dic_mod.destino(texto, _buscar)
        if dest == "haberes":
            _empezar_dictado(e, texto)
            st.session_state["chat_g_txt"] = ""
            return
        if dest.startswith("duda:") and (set(dest[5:].split("|")) - {"faltante", "sobrante", "reposicion"} or dest == "duda:otro"):
            _preguntar_destino(e, texto, dest[5:].split("|"))
            st.session_state["chat_g_txt"] = ""
            return
    if e["paso"] in ("tipo", "producto") and _dic_mod.parece(texto, e["paso"]) and (e["paso"] == "tipo" or manual or len(texto.split()) >= 8):
        _empezar_dictado(e, texto)  # en "producto" la pausa al escribir dispara una búsqueda: la frase entra con ➤ o ya larga
        st.session_state["chat_g_txt"] = ""
        return
    if e["paso"] == "producto":
        if len(texto.strip()) == 1 and texto.strip().isdigit() and 1 <= int(texto) <= len(e["sugeridos"]):
            elegir_sugerido(e, int(texto) - 1)
        else:
            buscar_en_vivo(e, texto)
            return  # el texto queda en la caja para seguir escribiendo
    else:
        avanzar(e, texto, _guardador(persona, e))
    st.session_state["chat_g_txt"] = ""


def _repetido(clave: str, ventana: float) -> bool:
    """Edu, 27/12/2026: un toque (o un texto) repetido a los pocos segundos es el mismo toque con el servidor lento: se descarta.
    Un botón que ya no está no se puede volver a tocar a propósito, y un mismo texto dos veces en ~1 s no es una respuesta nueva."""
    import time
    e = st.session_state.get(CLAVE) or {}
    ahora = time.monotonic()
    ant = e.get("_ultimo")
    if ant and ant[0] == clave and ahora - ant[1] < ventana:
        return True
    e["_ultimo"] = (clave, ahora)
    return False


def _al_tocar(n: int) -> None:
    if _repetido(f"sugerido{n}", 3.0):
        return
    elegir_sugerido(st.session_state[CLAVE], n)
    st.session_state["chat_g_txt"] = ""


def _otro_producto() -> None:
    """Suma el producto de ahora al reporte y pide otro (un mismo reporte puede llevar varios productos)."""
    e = st.session_state[CLAVE]
    _snap(e)
    e.setdefault("items", []).append(e["prod"])
    e["prod"], e["sugeridos"], e["paso"] = {}, [], "producto"
    e["hist"].append(("bot", f"➕ Sumado ({len(e['items'])}). ¿Qué otro artículo es? Escribí el nombre, el ID o el código de barras, o sacale una foto 📷."))


ROTULO_DESTINO = {"faltante": "🚫 Faltante", "sobrante": "➕ Sobrante", "reposicion": "📦 Reposición", "haberes": "💰 Haberes / horas",
                  "otro": "📝 Otro", "sugerencia": "💡 Sugerencia", "insumos": "🧴 Insumos", "zafiro": "🖥️ Datos clientes Zafiro"}


def _preguntar_destino(e: dict, texto: str, opciones: list[str]) -> None:
    """No se sabe dónde cargarlo: se pregunta con botones y se guarda lo dictado (no se adivina)."""
    _snap(e)
    e["hist"].append(("yo", texto))
    e["duda"] = {"texto": texto, "opciones": opciones}
    nombres = " o ".join(ROTULO_DESTINO[o].split(" ", 1)[1].lower() for o in opciones[:3])
    e["hist"].append(("bot", f"No estoy seguro dónde cargarlo: ¿es {nombres}? Tocá una opción y no se pierde lo que dijiste."))


def _duda_elegir(opcion: str) -> None:
    e = st.session_state[CLAVE]
    duda = e.pop("duda", None)
    if not duda:
        return
    texto = duda["texto"]
    if opcion == "menu":
        e["hist"].append(("bot", MENU_CORTO))
    elif opcion in ("faltante", "sobrante", "reposicion"):
        _empezar_dictado(e, texto, ya_dicho=True)
        e["dict"]["tipo"] = opcion
        e["dict"].pop("duda_tipos", None)
    elif opcion == "haberes":
        _empezar_dictado(e, texto, ya_dicho=True)
    else:
        tipo = next((t for t in _tipos() if opcion in t.lower()), None)
        if tipo:
            e["tipo"], e["prod"], e["items"], e["mensaje"] = tipo, {}, [], texto
            _resumir(e)


def _libre_si() -> None:
    e = st.session_state[CLAVE]
    texto = e.pop("libre", "")
    otro = next((t for t in _tipos() if "otro" in t.lower()), None)
    if texto and otro:
        _snap(e)
        e["hist"].append(("yo", "✅ Sí, como Otro"))
        e["tipo"], e["prod"], e["items"], e["mensaje"] = otro, {}, [], texto
        _resumir(e)


def _libre_no() -> None:
    e = st.session_state[CLAVE]
    e.pop("libre", None)
    e["hist"].append(("bot", MENU_CORTO))


# ---------------------------------------------------------------- editar lo cargado antes de enviar (Edu, 27/12/2026)
def _editar_resumen() -> None:
    """✏️ Editar, en el resumen final: los artículos vuelven a la tarjeta (con ✏️ por dato) y un mensaje vuelve a la caja."""
    e = st.session_state[CLAVE]
    _snap(e)
    if e["tipo"] in _con_productos():
        r = {"frase": "(lo que ya cargaste)", "tipo": "reposicion" if "repos" in e["tipo"].lower() else "faltante", "items": [], "observaciones": []}
        for p in [*e.get("items", []), e["prod"]]:
            it = {"nombre": p.get("nombre", ""), "id": p.get("id", ""), "codigo": p.get("codigo", ""), "estado": "ok" if p.get("nombre") else "sin_nombre"}
            if p.get("cantidad") not in (None, "", "-"):
                it["zafiro"] = p["cantidad"]
            if p.get("no_encontrado") not in (None, "", "-") and str(p["no_encontrado"]).isdigit():
                it["faltan"] = int(p["no_encontrado"])
            if p.get("otros"):
                it["observaciones"] = [p["otros"]]
            r["items"].append({k: v for k, v in it.items() if v != ""})
        e.update(dict=r, paso="verificar", editando=None)
        e["hist"].append(("bot", "✏️ Dale, editá lo que haga falta con ✏️ y volvé a tocar «Está bien, seguir»."))
    else:
        st.session_state["chat_g_txt"] = e.get("mensaje", "")
        e["paso"] = "mensaje"
        e["hist"].append(("bot", "✏️ Dale: corregí el mensaje en la caja y mandalo de nuevo."))


def _al_tocar_tipo(n: int, persona: dict) -> None:
    if _repetido(f"tipo{n}", 3.0):
        return
    avanzar(st.session_state[CLAVE], str(n))


def _al_foto() -> None:
    """📷: saca o elige una foto; queda adjunta al reporte (chica). Si se pregunta el código de barras, intenta leerlo."""
    ronda = st.session_state.get("chat_g_ronda", 0)
    foto = st.session_state.get(f"chat_g_foto_{ronda}_f")
    st.session_state["chat_g_ronda"] = ronda + 1  # el selector de fotos vuelve a quedar vacío
    if foto is None:
        return
    e = st.session_state[CLAVE]
    import fotos_reportes
    grande, previa = fotos_reportes.preparar(foto.getvalue())  # derecha según cómo se sacó, 1200 px, sin deformar ni recortar
    if not grande:
        e["hist"].append(("bot", "No pude leer esa foto 🙈 Probá con otra."))
        return
    e["foto"], e["foto_prev"] = grande, previa
    e["hist"].append(("yo", "📸 Foto"))
    e["foto_i"] = len(e["hist"]) - 1
    if e["paso"] in ("codigo", "producto"):
        try:
            import io

            from lector.imagen import abrir, leer_codigos_de_producto
            leidos = [c for c in leer_codigos_de_producto(abrir(io.BytesIO(foto.getvalue()))) if _numero_valido("codigo", c)]
        except Exception:
            leidos = []
        if leidos:
            en_producto = e["paso"] == "producto"
            avanzar(e, leidos[0])
            if not en_producto or e["paso"] != "producto":  # si lo encontró en la lista de Zafiro, ya pasó a la próxima pregunta
                e["hist"].append(("bot", "📸 Leí el código de la foto y la dejé adjunta al reporte."))
                return
    e["hist"].append(("bot", "📸 Listo: la foto va adjunta a tu reporte."))


def _sacar_foto() -> None:
    e = st.session_state[CLAVE]
    for k in ("foto", "foto_prev", "foto_i", "foto_pdf"):
        e.pop(k, None)
    e["hist"].append(("bot", "Listo, saqué la foto del reporte."))


def _foto_grande() -> None:
    st.session_state["chat_g_ver_foto"] = True


@st.dialog("📸 Foto del reporte", width="large")
def _dialogo_foto(foto_b64: str) -> None:
    st.image(base64.b64decode(foto_b64), use_container_width=True)


def _cerrar() -> None:
    """Cierra el chat; lo que se estaba escribiendo y la conversación quedan guardados para cuando se vuelva a abrir."""
    st.session_state["chat_g_borrador"] = st.session_state.get("chat_g_txt", "")
    st.session_state["chat_g_abierto"] = False


def _abrir() -> None:
    st.session_state["chat_g_txt"] = st.session_state.get("chat_g_borrador", "")
    st.session_state["chat_g_abierto"] = True
    persona = st.session_state.get("chat_g_persona")
    if persona and not st.session_state.get("chat_g_otra"):  # al abrir, la campanita se apaga: se anota que ya vio lo nuevo (una sola escritura, solo si había algo)
        try:
            nuevos = sin_leer(persona)
            st.session_state["chat_g_no_leidos"] = {r["id"] for r in nuevos}
            if nuevos:
                from lector import registro
                registro.marcar_leidos_pedidos([r["id"] for r in nuevos])
                _mis_pedidos.clear()
        except Exception:
            st.session_state["chat_g_no_leidos"] = set()
        try:
            msgs = mensajes_sin_leer(persona, st.session_state.get("chat_g_puesto", ""))
            st.session_state["chat_g_msgs_no_leidos"] = {m["id"] for m in msgs}
            if msgs:
                from lector import registro
                registro.marcar_leidos_mensajes([m["id"] for m in msgs], persona)
                _mis_mensajes.clear()
        except Exception:
            st.session_state["chat_g_msgs_no_leidos"] = set()


def _a_medio_cargar(e: dict) -> bool:
    """¿Hay un reporte empezado y sin enviar? (el chat está en medio de las preguntas)"""
    return e["paso"] not in ("tipo", "fin")


def _se_puede_enviar_asi(e: dict) -> bool:
    return e["paso"] == "confirmar" or bool(e.get("tipo") and (e["prod"].get("nombre") or e["mensaje"]))


def _finalizar() -> None:
    """Termina la conversación: el panel se cierra solo y la próxima vez el chat arranca de cero."""
    for k in (CLAVE, "chat_g_de", "chat_g_borrador", "chat_g_txt", "chat_g_fin_pregunta", "chat_g_otra", "chat_g_cambiando"):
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


def flotante(persona: dict | None, gente: list | None = None) -> bool:
    """Botón redondo con la cara de Germán, abajo a la derecha. Si el chat está abierto, lo dibuja: en el celular en toda la
    pantalla y en la PC como panel a la derecha (la mitad del ancho, de arriba a abajo) y devuelve True; la página de al lado
    sigue andando. Sin persona (nadie inició sesión) no hace nada."""
    if not persona or not persona.get("nombre"):
        return False
    st.session_state["chat_g_persona"] = persona["nombre"]
    st.session_state["chat_g_puesto"] = persona.get("puesto", "")
    st.session_state["chat_g_gente"] = list(gente or [])
    if st.session_state.get("chat_g_dueno") != persona["nombre"]:  # cambió quien inició sesión: se olvida el cambio de chat
        st.session_state["chat_g_dueno"] = persona["nombre"]
        st.session_state.pop("chat_g_otra", None)
    if not st.session_state.get("chat_g_abierto"):
        try:
            n = len(sin_leer(persona["nombre"])) + len(mensajes_sin_leer(persona["nombre"], persona.get("puesto", "")))
        except Exception:
            n = 0
        st.markdown(_estilo() + (f'<style>.st-key-chat_flotante button::before {{ content: "🔔 {n}"; position: absolute; right: -8px; top: -9px; '
                                 'background: #DC2626; color: #fff; border: 2px solid #fff; border-radius: 999px; font-size:1rem; font-weight: 800; '
                                 'padding: 0 .4rem; line-height: 1.3; z-index: 2; }</style>' if n else ""), unsafe_allow_html=True)
        import streamlit.components.v1 as components
        components.html(SCRIPT_ICONO_QUIETO, height=0)
        st.button("💬", key="chat_flotante", help="Chat con Germán" + (f": {n} novedad{'es' if n > 1 else ''}" if n else ""),
                  on_click=_abrir)
        return False
    otra = st.session_state.get("chat_g_otra")
    chat(persona_de(otra, persona.get("puesto", "")) if otra else persona, ajena=bool(otra), dueno=persona["nombre"])
    return True


def chat(persona: dict, ajena: bool = False, dueno: str = "") -> None:
    """Dibuja el chat en toda la pantalla (para la persona ya elegida; celular: pantalla completa, PC: panel de la derecha)."""
    if CLAVE not in st.session_state or st.session_state.get("chat_g_de") != persona["nombre"]:
        st.session_state[CLAVE] = estado_nuevo(persona["nombre"])
        st.session_state["chat_g_de"] = persona["nombre"]
    e = st.session_state[CLAVE]
    st.markdown(_estilo(), unsafe_allow_html=True)
    with st.container(key="chat_g_pantalla"):
        _chat_adentro(e, persona, ajena, dueno)


def _cambiar_a(nombre: str) -> None:
    """Edu, 27/12/2026: otra persona del mismo link escribe en este chat. Vale solo para este chat (no cambia la sesión)."""
    st.session_state["chat_g_cambiando"] = False
    if nombre == st.session_state.get("chat_g_persona"):
        st.session_state.pop("chat_g_otra", None)
    else:
        st.session_state["chat_g_otra"] = nombre
    for k in (CLAVE, "chat_g_de", "chat_g_borrador", "chat_g_txt", "chat_g_fin_pregunta"):
        st.session_state.pop(k, None)  # el saludo y el reporte arrancan de cero para la elegida


def _cambiando(v: bool) -> None:
    st.session_state["chat_g_cambiando"] = v


def _selector_persona(persona: dict, ajena: bool, dueno: str) -> None:
    """Botón chico "¿No sos X? Cambiar" bajo el saludo y, al tocarlo, los nombres de las personas de ese link."""
    gente = st.session_state.get("chat_g_gente") or []
    if len(gente) < 2:
        return
    primero = persona["nombre"].split()[0]
    if st.session_state.get("chat_g_cambiando"):
        st.markdown('<div class="wa-in"><div class="wa-b wa-bot">¿Quién escribe? Tocá tu nombre 👇</div></div>', unsafe_allow_html=True)
        for g in gente:
            st.button(g if g != dueno else f"{g} (la sesión)", key=f"chat_g_quien_{g}", width="stretch", on_click=_cambiar_a, args=(g,))
        st.button("↩️ Dejar como estaba", key="chat_g_quien_no", width="stretch", on_click=_cambiando, args=(False,))
    else:
        st.button(f"¿No sos {primero}? Cambiar", key="chat_g_quien_cambiar", on_click=_cambiando, args=(True,))


def _chat_adentro(e: dict, persona: dict, ajena: bool = False, dueno: str = "") -> None:
    with st.container(key="chat_g_cab"):
        c1, c2, c3 = st.columns([1, 8, 3], vertical_alignment="center")
        c1.button("\u200b", key="chat_g_volver", icon=":material/arrow_back:", on_click=_cerrar, help="Minimizar: queda guardado lo que escribiste")
        c2.markdown(_cabecera(), unsafe_allow_html=True)
        c3.button("Finalizar chat", key="chat_g_fin", on_click=_al_finalizar, help="Termina la conversación y cierra el chat")
    with st.container(key="chat_g_msgs"):
        limite = st.session_state.get("chat_g_hist_limite", POR_PAGINA)
        if ajena:  # privacidad: la otra persona no ve "Mis reportes" ni las respuestas de Germán de quien tiene la sesión
            hist = ""
            st.markdown('<div class="wa-in"><div class="wa-b wa-bot">🔒 Estás escribiendo como '
                        f'<b>{persona["nombre"].split()[0]}</b>. Tus reportes anteriores no se muestran en este chat.</div></div>',
                        unsafe_allow_html=True)
        else:
            hist = _mensajes_html(persona["nombre"], persona.get("puesto", ""), st.session_state.get("chat_g_msgs_no_leidos", set())) + \
                _historial_html(persona["nombre"], st.session_state.get("chat_g_no_leidos", set()), limite)
        if hist:
            st.markdown(hist, unsafe_allow_html=True)
            if len(_mis_pedidos(persona["nombre"])) > limite:
                st.button("Ver reportes más antiguos", key="chat_g_t_hist_mas", width="stretch",
                          on_click=lambda: st.session_state.update(chat_g_hist_limite=limite + 10))
        if not ajena:
            _acciones_mensajes(persona)
        st.markdown(_html(e), unsafe_allow_html=True)
        for _i in sorted(_editables(e)):
            st.button("✏️", key=f"chat_g_eb_{_i}", on_click=_editar_burbuja, args=(_i,))
        if e.get("editar_i") is not None:
            st.button("✏️ Sí, editar", key="chat_g_eb_si", width="stretch", on_click=lambda: _aplicar_edicion(e["editar_i"]))
            st.button("↩️ No, dejarlo", key="chat_g_eb_no", width="stretch", on_click=_cancelar_edicion)
        if e["paso"] == "tipo" and len(e["hist"]) <= 2:
            _selector_persona(persona, ajena, dueno)
        if st.session_state.get("chat_g_fin_pregunta"):
            st.markdown('<div class="wa-in"><div class="wa-b wa-bot">⚠️ Tenés un reporte sin enviar. Si finalizás así, Germán '
                        'no se entera. ¿Qué hacemos?</div></div>', unsafe_allow_html=True)
            if _se_puede_enviar_asi(e):
                st.button("📤 Enviar a Germán", key="chat_g_t_fin_enviar", width="stretch", on_click=_fin_enviar, args=(persona,))
            st.button("🗑️ Descartar", key="chat_g_t_fin_descartar", width="stretch", on_click=_finalizar)
            st.button("↩️ Seguir", key="chat_g_t_fin_seguir", width="stretch", on_click=_fin_seguir)
        elif e["paso"] == "verificar" and e.get("dict"):
            st.markdown(_tarjeta(e), unsafe_allow_html=True)
            _tarjeta_botones(e)
        elif e["paso"] == "tipo" and e.get("duda"):
            for o in e["duda"]["opciones"][:3]:
                st.button(ROTULO_DESTINO[o], key=f"chat_g_dd_{o}", width="stretch", on_click=_duda_elegir, args=(o,))
            st.button("📋 Elegir del menú", key="chat_g_dd_menu", width="stretch", on_click=_duda_elegir, args=("menu",))
        elif e["paso"] == "tipo" and e.get("libre"):
            st.button("✅ Sí, mandarlo como Otro", key="chat_g_libre_si", width="stretch", on_click=_libre_si)
            st.button("↩️ No, elegir una opción", key="chat_g_libre_no", width="stretch", on_click=_libre_no)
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
        if hay_que_corregir(e) and e["paso"] != "confirmar" and not st.session_state.get("chat_g_fin_pregunta"):
            st.button("↩️ Corregir mi respuesta anterior", key="chat_g_corregir", width="stretch",
                      on_click=lambda: corregir(st.session_state[CLAVE]) or st.session_state.update(chat_g_txt=""))
        if e["paso"] in SALTEOS and e.get("editar_i") is None:
            st.button(SALTEOS[e["paso"]], key="chat_g_saltar", width="stretch",
                      on_click=lambda: avanzar(st.session_state[CLAVE], SALTEOS[st.session_state[CLAVE]["paso"]]))
        if e.get("foto"):
            c1, c2 = st.columns(2)
            c1.button("🔍 Ver la foto grande", key="chat_g_t_foto_grande", width="stretch", on_click=_foto_grande)
            c2.button("🗑️ Sacar la foto", key="chat_g_t_foto_sacar", width="stretch", on_click=_sacar_foto)
        if e["paso"] == "confirmar" and e.get("editar_i") is None:
            st.button("✅ Sí, enviar", key="chat_g_si", type="primary", width="stretch",
                      on_click=lambda: st.session_state.update(chat_g_txt="sí") or _al_enter(persona))
            if e["tipo"] in _con_productos():
                st.button("➕ Agregar otro producto", key="chat_g_t_otro_producto", width="stretch", on_click=_otro_producto)
            st.button("✏️ Editar", key="chat_g_editar", width="stretch", on_click=_editar_resumen)
            st.button("✖ No", key="chat_g_no", width="stretch",
                      on_click=lambda: st.session_state.update(chat_g_txt="no") or _al_enter(persona))
    import streamlit.components.v1 as components
    if st.session_state.pop("chat_g_ver_foto", False) and e.get("foto"):
        _dialogo_foto(e["foto"])
    if e["paso"] == "producto":
        components.html(SCRIPT_EN_VIVO, height=0)
    components.html(SCRIPT_VOZ_CHAT, height=0)
    components.html(SCRIPT_TECLADO, height=0)
    components.html(SCRIPT_OCUPADO, height=0)
    components.html(SCRIPT_EDITAR, height=0)
    with st.container(key="chat_g_barra"):
        c_foto, c_txt, c_env = st.columns([1, 8, 1], vertical_alignment="center")
        with c_foto, st.container(key=f"chat_g_foto_{st.session_state.get('chat_g_ronda', 0)}"):
            st.file_uploader("Foto", type=["jpg", "jpeg", "png", "webp", "heic", "heif"], key=f"chat_g_foto_{st.session_state.get('chat_g_ronda', 0)}_f",
                             label_visibility="collapsed", on_change=_al_foto)
        c_txt.text_input("Escribí tu respuesta y tocá Enter", key="chat_g_txt", on_change=_al_enter, args=(persona,),
                         placeholder="Escribí un mensaje…", label_visibility="collapsed")
        c_env.button("➤", key="chat_g_enviar", on_click=lambda: st.session_state.update(chat_g_envio_manual=True) or _al_enter(persona), help="Enviar")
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
w.__chat_g_paso = '{paso}';
w.__chat_g_numerico = {'true' if paso in SOLO_NUMEROS else 'false'};  // el dictado de números pasa a cifras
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
