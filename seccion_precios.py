"""Sección "🏷️ Precios": las perfumeras arman los carteles de ofertas para la 3nStar.

1. Escanean con la pistola lectora (escribe el código y manda Enter).
2. Cada artículo aparece con su referencia y su foto en miniatura.
3. Se arma la tanda y un botón baja el .docx (los carteles apilados, de a 6 por tira) para imprimir desde Word.

Los datos salen del Word de Germán (consultas/Precios_Quincena.docx, manda) y del Excel de
ofertas OTC (consultas/Ofertas_OTC_completo.xlsx). La lógica de los carteles está en
lector/carteles.py. Lo que se carga a mano (un precio que falta, un artículo que no está)
vale solo para la tanda de esa pestaña: no se guarda.
"""

from __future__ import annotations

import functools
import base64
import json
import copy
import dataclasses
import html
import re

import hmac
import uuid
from pathlib import Path
from datetime import date, datetime, timedelta

import streamlit as st
import streamlit.components.v1 as components

import animacion
import links_propios
from cache_seguro import cache_objetos

import busqueda_animada
from lector import bonos, carteles, linea_por_rubro, miniaturas, ofertas, personal, precios, proveedores, referencias, registro, turnos, zafiro
from lector.ofertas import Oferta

AVISO_DIAS = 2  # avisar cuando falten estos días (o menos) para que venza el período
RETIRAR_DIAS = 3  # "carteles a retirar": los que vencen en estos días

SIN_FOTO = ('<div style="width:64px; height:64px; border-radius:10px; background:#f1ecf4; '
            'display:flex; align-items:center; justify-content:center; font-size:1.8rem;">💊</div>')

# La pistola funciona como un teclado: después de cada lectura Streamlit vuelve a dibujar la
# pantalla y el cursor se pierde. Esto lo vuelve a poner en el campo de la pistola, salvo que
# la perfumera esté usando otra cosa (un precio, la leyenda, un desplegable).
SCRIPT_FOCO = """
<script>
const doc = window.parent.document;
const w = window.parent;
// En el celular no se pone el cursor solo en la pistola: si no, al tocar una nota aparecía el teclado de números
// (pedido de Edu, 2/12/2026). Y en la PC, tampoco si recién se tocó algo (otra caja, un botón).
const ronda = __RONDA__;  // cuántos códigos se escanearon: si cambió, el cursor vuelve solo al escáner
const tactil = !!(w.matchMedia && w.matchMedia('(pointer: coarse)').matches);
// Los "escuchadores" se ponen de nuevo en cada recarga (sacando los de antes): si quedaban los de un cuadro viejo
// de Streamlit, dejaban de andar y el escáner le robaba el cursor al precio (Omar, 7/12/2026: "no me deja poner
// el precio").
function al_tocar() { w.__ultimo_toque = Date.now(); }
function al_enfocar(e) {
  if (e.target.closest && e.target.closest('.st-key-pistola')) return;
  w.__ultimo_toque = Date.now();
  // Se escribió en otra caja (Asistente, Buscar en esta lista, un precio): un rato no se le roba el cursor (7/12/2026).
  if (/^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName)) w.__ultima_caja = Date.now();
}
if (w.__toques_pistola) {
  doc.removeEventListener('pointerdown', w.__toques_pistola[0], true);
  doc.removeEventListener('focusin', w.__toques_pistola[1], true);
}
w.__toques_pistola = [al_tocar, al_enfocar];
doc.addEventListener('pointerdown', al_tocar, true);
doc.addEventListener('focusin', al_enfocar, true);
function enfocar() {
  const caja = doc.querySelector('.st-key-pistola input');
  if (!caja) return;
  caja.setAttribute('autocomplete', 'off');
  caja.setAttribute('inputmode', caja.closest('.st-key-pistola_verificador') ? 'text' : 'numeric');  // en el celular, teclado de números (solo en esta caja)
  // Recién aparece (se entró a 📟 Escanear o se cargó un código): el cursor va directo ahí, también en el
  // celular, listo para escanear (pedido de Edu, 4/12/2026).
  const activo0 = doc.activeElement;
  // Si la persona está escribiendo en otra caja (por ejemplo "🔎 Buscar en esta lista" del Asistente) o recién
  // tocó algo, no se le roba el cursor (Edu, 7/12/2026: al buscar en Médicos e ISSPSE lo llevaba al escáner).
  const escribiendo = activo0 && activo0 !== doc.body && !activo0.closest('.st-key-pistola')
                      && /^(INPUT|TEXTAREA|SELECT)$/.test(activo0.tagName) || !!w.__notasEscribiendo;  // escribiendo una nota del reloj
  // Recién se escaneó un código (Edu, 14/12/2026): el cursor vuelve directo al escáner, aunque se haya tocado otra
  // cosa hace un rato; solo se respeta si la persona está escribiendo en otra caja en este momento.
  if (ronda > 0 && w.__ronda_pistola !== ronda) {
    w.__ronda_pistola = ronda;
    w.__caja_pistola = caja;
    if (!escribiendo) { w.focus(); caja.focus({preventScroll: true}); return; }
  }
  if (w.__caja_pistola !== caja) {
    w.__caja_pistola = caja;
    if (escribiendo || Date.now() - (w.__ultima_caja || 0) < 15000) return;
    w.focus(); caja.focus({preventScroll: true});
    return;
  }
  if (tactil || Date.now() - (w.__ultimo_toque || 0) < 5000 || Date.now() - (w.__ultima_caja || 0) < 15000) return;
  const activo = doc.activeElement;
  // Solo si no hay nada elegido (el cursor "en el aire"). Si tocaron otra cosa (un desplegable,
  // un botón, otro campo), se respeta. Y sin mover la pantalla: en la PC, al abrir
  // "Ver ofertas agrupadas" la pantalla saltaba arriba al campo y parecía que no se abría.
  const libre = !activo || activo === doc.body || activo === doc.documentElement;
  if (libre) w.focus(); caja.focus({preventScroll: true});
}
// Sin Enter (pedido de Edu, 30/11): apenas el código está completo, se carga solo.
// 13 o 14 números con el dígito verificador bien: enseguida. 8 o 12 (EAN-8, UPC): si se deja
// de escribir 1 segundo, por si todavía faltan números de un código más largo.
function verificador_ok(c) {
  const d = c.split('').map(Number), ult = d.pop();
  let suma = 0;
  d.reverse().forEach((x, i) => { suma += x * (i % 2 === 0 ? 3 : 1); });
  return (10 - suma % 10) % 10 === ult;
}
let espera = null;
// Edu, 22/12/2026: la pistola manda su propio Enter enseguida; el Enter automático (150 ms después) llegaba cuando la
// pantalla todavía no había cambiado la caja y mandaba el mismo código dos veces: se perdían escaneos. Ahora el Enter
// automático solo va si no hubo uno de verdad, y solo en la caja actual.
function al_enter(e) { if (e.isTrusted && e.key === 'Enter') w.__enter_real = Date.now(); }
if (w.__al_enter_pistola) doc.removeEventListener('keydown', w.__al_enter_pistola, true);
w.__al_enter_pistola = al_enter;
doc.addEventListener('keydown', al_enter, true);
function cargar(caja, desde) {
  if (!caja.isConnected || caja !== doc.querySelector('.st-key-pistola input')) return;
  if ((w.__enter_real || 0) >= desde) return;  // ya lo mandó la pistola con su Enter
  caja.dispatchEvent(new KeyboardEvent('keydown', {key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true}));
}
function al_tipear(e) {
  const caja = e.target;
  if (!caja.closest || !caja.closest('.st-key-pistola')) return;
  clearTimeout(espera);
  const c = (caja.value || '').replace(/\\D/g, '');
  if (c.length !== (caja.value || '').trim().length || !verificador_ok(c || '0')) return;
  const desde = Date.now();
  if (c.length === 13 || c.length === 14) espera = setTimeout(() => cargar(caja, desde), 150);
  else if (c.length === 8 || c.length === 12) espera = setTimeout(() => cargar(caja, desde), 1000);
}
// Un solo "escuchador" aunque la pantalla se dibuje muchas veces: se saca el anterior.
if (window.parent.__pistola_auto) doc.removeEventListener('input', window.parent.__pistola_auto, true);
window.parent.__pistola_auto = al_tipear;
doc.addEventListener('input', al_tipear, true);

// Al pegar (Ctrl+V o pegar del celular) la búsqueda arranca sola, sin Enter (pedido de Edu, 11/12/2026).
// Un solo "escuchador": se saca el anterior en cada recarga.
function al_pegar(e) {
  const caja = e.target;
  if (!caja.closest || !caja.closest('.st-key-pistola, .st-key-buscador')) return;
  setTimeout(() => {
    if (!(caja.value || '').trim()) return;
    caja.dispatchEvent(new KeyboardEvent('keydown', {key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true}));
  }, 250);
}
if (window.parent.__pegar_auto) doc.removeEventListener('paste', window.parent.__pegar_auto, true);
window.parent.__pegar_auto = al_pegar;
doc.addEventListener('paste', al_pegar, true);
enfocar();
setTimeout(enfocar, 300);
if (w.__mira_pistola) w.__mira_pistola.disconnect();  // uno solo, aunque la pantalla se dibuje muchas veces
w.__mira_pistola = new MutationObserver(enfocar);
w.__mira_pistola.observe(doc.body, {childList: true, subtree: true});
</script>
"""


def hoy() -> date:
    return registro.ahora().date()


def _mtime(ruta) -> float:
    return ruta.stat().st_mtime if ruta.exists() else 0


# Las listas de Oferta se guardan sin pickle (cache_objetos) y se entregan copiadas: después de un merge,
# Streamlit Cloud puede quedar con dos versiones de la clase Oferta y cache_data no la podía guardar
# (PicklingError en la bandeja de Germán y en Gestión de Precios, 4/12/2026). Si cambia el archivo
# (mt = cuándo se modificó), se vuelve a leer.
@cache_objetos()
def _del_word(mt: float) -> list[Oferta]:
    try:
        return precios.leer() if precios.ARCHIVO.exists() else []
    except Exception:
        return []  # si el Word viene con otro formato, que no se caiga la app


@cache_objetos()
def _del_excel(mt: float, mt_mes: float = 0, dia: date | None = None) -> list[Oferta]:
    lista = ofertas.leer() if ofertas.ARCHIVO.exists() else []
    if ofertas.ARCHIVO_MES.exists():
        try:
            lista += ofertas.leer_mes(hoy=dia or hoy())  # ofertas del mes de sucursales (Edu, 1/12)
        except Exception:
            pass
    return lista


@cache_objetos()
def _de_proveedores(mt: float, dia: date) -> list[Oferta]:
    """Acciones de proveedores (Omar, 1/12/2026): las que valen hoy, una por código."""
    if not proveedores.ARCHIVO.exists():
        return []
    try:
        return proveedores.vigentes(proveedores.leer(hoy=dia).ofertas, dia)
    except Exception:
        return []


def listas(solo_leer: bool = False) -> tuple[list[Oferta], list[Oferta]]:
    """(Word de Germán, Excel OTC + Descuentos comerciales OTC + acciones de proveedores).
    solo_leer=True: las listas guardadas tal cual, sin copiar (más rápido; no se pueden cambiar)."""
    dia = hoy()
    if solo_leer:
        return (_del_word.sin_copia(precios.mtime()),
                _del_excel.sin_copia(_mtime(ofertas.ARCHIVO), _mtime(ofertas.ARCHIVO_MES), dia)
                + _de_proveedores.sin_copia(_mtime(proveedores.ARCHIVO), dia))
    return (_del_word(precios.mtime()),
            _del_excel(_mtime(ofertas.ARCHIVO), _mtime(ofertas.ARCHIVO_MES), dia)
            + _de_proveedores(_mtime(proveedores.ARCHIVO), dia))


_precalentado = False


def precalentar() -> None:
    """Deja listos, en segundo plano y una sola vez por arranque, los Excel de Ofertas OTC, Proveedores y 2x1 y el
    Vale Salud, para que la primera vez que alguien los abre no espere (~2 s en frío, 27/12/2026)."""
    global _precalentado
    if _precalentado:
        return
    _precalentado = True
    import threading

    def correr():
        for paso in (listas, _vale_salud, aprobados):
            try:
                paso()
            except Exception:
                pass
        try:
            from lector import zafiro

            zafiro._indice(zafiro._mtime())
        except Exception:
            pass

    threading.Thread(target=correr, daemon=True).start()


@cache_objetos(ttl=30)
def _aprobados_cache() -> list[Oferta]:
    try:
        return carteles.aprobados(registro.leer_borradores().to_dict("records"))
    except Exception:
        return []  # si la planilla no responde, se sigue con el Word y el Excel


def aprobados() -> list[Oferta]:
    """Los precios que Edu validó (lista final). Mandan sobre el Word y el Excel."""
    return _aprobados_cache()


def _borradores() -> list[dict]:
    try:
        return registro.leer_borradores().to_dict("records")
    except Exception:
        return []


def _olvidar_borradores() -> None:
    _aprobados_cache.clear()
    try:
        import quien_cambio

        quien_cambio.olvidar()
    except Exception:
        pass


def _neg(texto: str) -> str:
    """Negrita que no se rompe: un espacio antes del cierre ("**NOMBRE **") deja los asteriscos a la vista (Edu, 29/12/2026)."""
    texto = " ".join(str(texto).split())
    return f"**{texto}**" if texto else ""


def plata_md(valor: float) -> str:
    """$6.850,00 escapado para Markdown (si no, Streamlit lo toma como fórmula)."""
    return carteles.plata(valor).replace("$", "\\$")


# ------------------------------------------------------------ la tanda (en la sesión de cada pestaña)
def _tanda() -> list[dict]:
    return st.session_state.setdefault("tanda", [])


def _mismo_articulo(it: dict, o: Oferta | None, codigo: str) -> bool:
    if codigo:
        return bool(it["codigo"]) and ofertas.mismo_codigo(it["codigo"], codigo)
    otra = it["oferta"]  # ofertas por línea (sin código): mismo nombre y presentación
    return bool(o and otra and not it["codigo"] and (otra.producto, otra.presentacion) == (o.producto, o.presentacion))


def copias(it: dict) -> int:
    return int(st.session_state.get(f"copias_{it['id']}", it.get("copias", 1)) or 1)


def agregar(o: Oferta | None, codigo: str = "") -> int:
    """Suma a la tanda. Si el artículo ya está, le suma un cartel en la misma tarjeta (pedido de Edu,
    30/11: así los del mismo artículo salen juntos al imprimir). Devuelve cuántos carteles tiene."""
    codigo = codigo or (o.codigo if o else "")
    tanda = _tanda()
    for i, it in enumerate(tanda):
        if _mismo_articulo(it, o, codigo):
            it["copias"] = copias(it) + 1
            st.session_state[f"copias_{it['id']}"] = it["copias"]
            tanda.append(tanda.pop(i))  # queda arriba, como el último escaneado
            return it["copias"]
    tanda.append({"id": uuid.uuid4().hex[:8], "codigo": codigo, "oferta": o, "precio": None, "leyenda": "", "copias": 1})
    return 1


def ya_esta(codigo: str) -> bool:
    return any(it["codigo"] and ofertas.mismo_codigo(it["codigo"], codigo) for it in _tanda())


def _cuantos() -> int:
    return sum(copias(it) for it in _tanda())




_n_imprimir: dict[str, int] = {}  # cuántas veces salió cada código en esta pantalla (para las claves)


def boton_agregar(o: Oferta, lugar: str) -> None:
    """Botón "➕ Agregar a la tanda de carteles" (para el Asistente, Ofertas y Catálogo)."""
    if o.codigo:  # la misma que usa 🖨️: con el precio aprobado o temporal si lo hay (7/12/2026)
        o = oferta_del_codigo(o.codigo) or o
    if o.vigencia(hoy()) != "vigente":
        return
    base = f"tanda_{lugar}_{o.codigo}_{o.id}"
    _n_imprimir[base] = _n_imprimir.get(base, 0) + 1  # clave fija entre recargas (7/12/2026)

    def sumar():
        agregar(o)
        st.toast(f"🏷️ Agregado a la lista de carteles: {o.producto} ({_cuantos()} en la lista)")

    st.button("➕ Agregar a la lista para imprimir varios", key=base if _n_imprimir[base] == 1 else f"{base}_{_n_imprimir[base]}",
              on_click=sumar)




_oferta_de_la_pasada: dict[str, Oferta | None] = {}  # el mismo código sale en varias tarjetas: se busca una vez


def oferta_del_codigo(codigo: str) -> Oferta | None:
    """La oferta de ese código de barras, con el código exacto (aprobados y temporales primero)."""
    if not ofertas.solo_digitos(codigo):
        return None
    try:
        if codigo not in _oferta_de_la_pasada:
            del_word, del_excel = listas(solo_leer=True)
            _oferta_de_la_pasada[codigo] = con_vale_salud(carteles.buscar_oferta(
                codigo, del_word, del_excel, _aprobados_cache.sin_copia(), hoy=hoy()))
        o = _oferta_de_la_pasada[codigo]
        return copy.copy(o) if o is not None else None  # una copia: lo guardado no se cambia
    except Exception:
        return None


def _pagina(a4: int | str = 0):
    """0 = térmica; 3 = A4 con 3 por renglón; "isla" = hoja de isla 17,5 x 10 cm; "puntera" = A4 horizontal de puntera
    (manual de Comercial, 31/12/2026)."""
    if a4 == "isla":
        return carteles.html_isla
    if a4 == "puntera":
        return carteles.html_puntera
    return functools.partial(carteles.html_a4, por_renglon=a4) if a4 else carteles.html


def _imprimir_uno(clave: str, o: Oferta, a4: int | str = 0) -> None:
    """Al tocar 🖨️: arma el cartel recién ahí (no en cada recarga) y lo deja listo para la impresora."""
    try:
        c = carteles.cartel_de(o)
    except ValueError:
        return
    nombre = carteles.nombre_del_cartel(o.producto, o.presentacion)
    _pedir_impresion(clave, _pagina(a4)([c]), [(o.codigo, nombre, 1)])


def _pdf_uno(o: Oferta, hoja: str = ""):
    def armar() -> bytes:
        c = [carteles.cartel_de(o)]
        return {"isla": carteles.pdf_isla, "puntera": carteles.pdf_puntera}.get(hoja, carteles.pdf)(c)
    return armar


_lista_ya_mostrada = [False]  # "Imprimir la lista" va una sola vez por pantalla


def nueva_pasada() -> None:
    """Al empezar a dibujar la pantalla (app.py)."""
    _lista_ya_mostrada[0] = False
    _n_imprimir.clear()
    _oferta_de_la_pasada.clear()


def _listos_de_la_tanda() -> tuple[list, list[tuple[str, str, int]], int]:
    """(carteles, para anotar, cuántos) de lo que está listo en la lista de carteles."""
    dia = hoy()
    listos = [it for it in _tanda() if carteles.estado(it["oferta"], dia, it["precio"]) == carteles.LISTO]
    # Manual de Comercial: el precio regular suelto no se imprime (sale de Zafiro) y sin fecha de inicio o sin
    # precio regular tampoco: no se inventa.
    listos = [it for it in listos if not carteles.cartel_de(it["oferta"], it["precio"], "").pendientes()]
    lista = [carteles.cartel_de(it["oferta"], it["precio"], st.session_state.get(f"ley_{it['id']}", it["leyenda"]))
             for it in listos for _ in range(copias(it))]
    anotar = [(it["codigo"], carteles.nombre_del_cartel(it["oferta"].producto, it["oferta"].presentacion), copias(it))
              for it in listos]
    return lista, anotar, len(lista)


def _imprimir_lista(a4: int = 0) -> None:
    lista, anotar, n = _listos_de_la_tanda()
    if n:
        _pedir_impresion("imprimir_lista_suelta", _pagina(a4)(lista), anotar)


def _pdf_lista() -> bytes:
    return carteles.pdf(_listos_de_la_tanda()[0])


def lista_para_imprimir(lugar: str) -> None:
    """🧾 Los que se fueron agregando con ➕: imprimirlos todos juntos sin ir a Gestión de Precios (Omar, 7/12/2026)."""
    _lanzar_impresion("imprimir_lista_suelta")
    if _lista_ya_mostrada[0] or not _tanda():
        return
    _lista_ya_mostrada[0] = True
    _, anotar, n = _listos_de_la_tanda()
    with st.container(border=True, key=f"lista_suelta_{lugar}"):
        st.markdown(f"🧾 **Lista de carteles: {n} listo(s) para imprimir**"
                    + (f" · {_cuantos() - len(anotar)} sin precio o sin terminar" if _cuantos() > len(anotar) else ""))
        c1, c1c, c2, c3 = st.columns(4)
        c1.button(f"Imprimir con térmica ({n})", key=f"lista_suelta_imp_{lugar}", type="primary", use_container_width=True,
                  disabled=not n, on_click=_imprimir_lista)
        c1c.button(f"Imprimir en A4 ({n})", key=f"lista_suelta_a4c_{lugar}", use_container_width=True,
                   disabled=not n, on_click=_imprimir_lista, args=(3,))
        c2.download_button("PDF de la lista", _pdf_lista, mime="application/pdf", use_container_width=True,
                           disabled=not n, file_name=f"Carteles {datetime.now():%d-%m-%Y %H%M}.pdf",
                           key=f"lista_suelta_pdf_{lugar}", on_click=_anotar_impresos, args=(anotar,))
        c3.button("🧹 Vaciar lista", key=f"lista_suelta_vaciar_{lugar}", use_container_width=True, on_click=limpiar)
        st.markdown(_estilo_botones_sueltos(f"lista_suelta_imp_{lugar}", f"lista_suelta_pdf_{lugar}"),
                    unsafe_allow_html=True)


@cache_objetos(ttl=3600)
def _vale_salud() -> dict[str, float]:
    """Código de barras -> % de descuento del vademécum de Vale Salud."""
    from lector import vademecum

    salida: dict[str, float] = {}
    for nombre, ruta in vademecum.fuentes().values():
        if "vale" not in zafiro.normalizar(nombre):
            continue
        for c in vademecum.leer(ruta):
            m = re.search(r"\d+(?:[.,]\d+)?", c.porcentaje or "")
            if c.codigo and m and float(m.group().replace(",", ".")) > 0:
                salida[c.codigo.lstrip("0")] = float(m.group().replace(",", ".")) / 100
    return salida


def _lab_plano(texto: str) -> str:
    """'LAB ENA' -> 'ena' (para comparar el laboratorio de Zafiro con el nombre de una oferta por línea)."""
    t = zafiro.normalizar(texto or "")
    return re.sub(r"^(lab|laboratorios?|lab\.)\s+", "", t).strip()


_SIN_PESO = {"de", "la", "el", "y", "x", "sh", "ac", "pres", "viejas", "nuevas", "todas", "referencias", "linea", "toda"}


def _tokens_oferta(texto: str) -> list[str]:
    toks = [re.sub(r"^x(?=\d)", "", t) for t in re.findall(r"[a-z0-9]+", zafiro.normalizar(texto or ""))]
    return [t for t in toks if t and t not in _SIN_PESO]


def _oferta_de_marca(producto: str, precio: float | None) -> Oferta | None:
    """Ofertas "MARCA ... X360 / Todas las referencias" sin código (ej. Lysoform X360 30%, Dove deo 150 ml): van a los
    artículos de Zafiro que traen todas las palabras y el tamaño de la oferta Y cuyo precio regular x (1 - %) da el
    precio de oferta de la planilla (Edu, 18/12/2026: "todas las referencias" es obvio; el precio confirma el artículo)."""
    if not precio:
        return None
    nombre = zafiro.normalizar(producto or "")
    palabras = set(re.findall(r"[a-z0-9]+", nombre))
    word, excel = listas(solo_leer=True)
    dia = hoy()
    mejores = []
    for o in word + excel:
        if o.codigo or not o.descuento or not o.precio_oferta or o.vigencia(dia) != "vigente":
            continue
        toks = _tokens_oferta(o.producto)
        if len(toks) < 2 or abs(precio * (1 - o.descuento) - o.precio_oferta) > 0.01 * o.precio_oferta + 1:
            continue
        if all(any(p.startswith(t) or t.startswith(p) and len(p) >= 3 or p.endswith(t) and any(c.isdigit() for c in t)
                   for p in palabras) for t in toks):
            mejores.append(o)
    return max(mejores, key=lambda o: o.descuento, default=None)


def oferta_de_linea(laboratorio: str, producto: str = "", precio: float | None = None,
                    presentacion: str = "") -> Oferta | None:
    """La oferta "Toda la línea / Todas las referencias" vigente de ese laboratorio (la de más %), si hay. Va por el
    nombre del laboratorio (ej. ENA 30%, Edu 15/12/2026: Zafiro la aplica a todos sus productos)."""
    marca = _oferta_de_marca(producto, precio) if producto else None
    lab = _lab_plano(laboratorio)
    if not lab:
        return marca
    word, excel = listas(solo_leer=True)
    dia = hoy()
    if lab in linea_por_rubro.LABS_POR_RUBRO:
        # Algabo (Edu, 28/12/2026): el 50% va por rubro del Excel, no a todo el laboratorio (el alcohol en gel, los
        # pañales o Vais no tienen oferta). Lo dudoso queda sin oferta hasta que Edu lo confirme.
        rubro, _estado, _motivo = linea_por_rubro.clasificar(f"{producto} {presentacion}".strip(), lab)
        candidatas = [o for o in word + excel if rubro and not o.codigo and o.descuento and o.vigencia(dia) == "vigente"
                      and o.precio is None and o.precio_oferta is None
                      and any(_lab_plano(o.producto).startswith(m) for m in linea_por_rubro.MARCAS_DE[lab])
                      and linea_por_rubro.rubro_de_oferta(o.rubro) == rubro]
    else:
        candidatas = [o for o in word + excel if not o.codigo and o.descuento and o.vigencia(dia) == "vigente"
                      and o.precio is None and o.precio_oferta is None and _lab_plano(o.producto) == lab]
    if lab in bonos.DESCUENTO_LABORATORIO:  # descuento fijo de todo el laboratorio (ej. Domínguez 35%)
        candidatas.append(Oferta(id="", producto=laboratorio.strip(), presentacion="Todos sus productos", codigo="",
                                 laboratorio=laboratorio, oferta="Descuento", descuento=bonos.DESCUENTO_LABORATORIO[lab],
                                 precio=None, desde=None, hasta=None,
                                 nota="Descuento del laboratorio: se valida en Zafiro", origen="linea"))
    if marca:
        candidatas.append(marca)
    return max(candidatas, key=lambda o: o.descuento, default=None)


def oferta_sin_oferta(codigo: str, producto: str, presentacion: str, laboratorio: str, precio: float) -> Oferta:
    """El artículo de Zafiro que no tiene oferta cargada. Si el laboratorio tiene una oferta por toda la línea o
    Vale Salud le hace descuento (código exacto del vademécum), va como oferta con el MAYOR % (un solo descuento,
    Edu, 15/12/2026); si no, como cartel de precio regular."""
    pct_vale = _vale_salud().get(str(codigo).lstrip("0"))
    linea = oferta_de_linea(laboratorio, producto, precio, presentacion)
    base = dict(id="", producto=producto, presentacion=presentacion, codigo=codigo, laboratorio=laboratorio,
                precio=float(precio))
    fijo = bonos.DESCUENTO_CODIGO.get(str(codigo).lstrip("0"))
    if fijo and fijo >= max(pct_vale or 0, linea.descuento if linea else 0):
        return Oferta(oferta="Descuento", descuento=fijo, desde=None, hasta=None,
                      nota="Descuento vigente, se valida en Zafiro", origen="linea", **base)
    if linea and (not pct_vale or linea.descuento >= pct_vale):
        return Oferta(oferta="Descuento", descuento=linea.descuento, desde=linea.desde, hasta=linea.hasta,
                      nota=f"Oferta por toda la línea {linea.producto}", origen="linea", **base)
    if pct_vale:
        return Oferta(oferta="Descuento", descuento=pct_vale, desde=None, hasta=None,
                      nota="Vale Salud: descuento de Vale Salud, se valida en Zafiro", origen="vale_salud", **base)
    return Oferta(oferta="Precio", descuento=None, desde=None, hasta=None, nota="", origen="precio", **base)


def con_vale_salud(o: Oferta | None) -> Oferta | None:
    """Un solo descuento, el que más le conviene al cliente (Edu, 15/12/2026): si Vale Salud o la oferta por toda
    la línea del laboratorio (código exacto, laboratorio de Zafiro) dan más que la oferta del producto, va esa."""
    if o is None or not o.codigo or o.origen in ("vale_salud", "precio", "linea"):
        return o
    regular = o.precio or zafiro.precio(o.codigo)
    if not regular or o.vigencia(hoy()) != "vigente":
        return o
    z = zafiro.ficha(o.codigo) or {}
    pct_vale = _vale_salud().get(str(o.codigo).lstrip("0"), 0)
    linea = oferta_de_linea(z.get("laboratorio") or o.laboratorio, o.producto, regular, o.presentacion)
    pct_vale = max(pct_vale, bonos.DESCUENTO_CODIGO.get(str(o.codigo).lstrip("0"), 0))
    if max(pct_vale, linea.descuento if linea else 0) > carteles.beneficio(o):
        return oferta_sin_oferta(o.codigo, o.producto, o.presentacion, z.get("laboratorio") or o.laboratorio, regular)
    return o


def boton_imprimir_regular(ean: str, producto: str, presentacion: str, laboratorio: str, precio: float | None,
                           lugar: str) -> None:
    """🖨️ Cartel de precio regular (sin oferta) de cualquier artículo que sale en el Asistente, con el precio de
    Zafiro (Edu, 11/12/2026). Si el código tiene oferta, no se muestra: la oferta ya trae su cartel."""
    import chat_german
    chat_german.boton_avisar_faltante(f"{producto} {presentacion}".strip(), ean, "", lugar)  # Edu, 27/12/2026
    if not precio or not ean or oferta_del_codigo(ean):
        return
    o = oferta_sin_oferta(ean, producto, presentacion, laboratorio, precio)
    boton_imprimir(ean, lugar, oferta=o, con_editar=False, con_agregar=True)


def boton_imprimir(codigo: str = "", lugar: str = "", oferta: Oferta | None = None, lugar_st=None,
                   con_agregar: bool = False, con_editar: bool = True) -> None:
    """🖨️ Imprimir el cartel de precio en cualquier lugar de la app donde se escanea o busca un código de barras
    (pedido de Omar, 7/12/2026). Mismas reglas que Gestión de Precios: solo con el código exacto, precio regular
    tachado, 2x1 con "OFERTA PAGÁS C/U". Sin precio regular: ✏️ para cargar el de Zafiro (queda temporal)."""
    o = oferta_del_codigo(codigo) if codigo else None
    o = o or oferta
    if o is None:
        return
    dia, sitio = hoy(), lugar_st or st
    est = carteles.estado(o, dia)
    # Clave fija entre recargas (si no, el ✏️ perdía lo elegido); si el mismo código sale dos veces, _2, _3…
    base = f"imp_{lugar}_{ofertas.solo_digitos(o.codigo) or re.sub(r'[^0-9A-Za-z]', '', o.id or o.producto)[:30]}"
    _n_imprimir[base] = _n_imprimir.get(base, 0) + 1
    k = base if _n_imprimir[base] == 1 else f"{base}_{_n_imprimir[base]}"
    if est == carteles.LISTO:
        try:
            c_manual = carteles.cartel_de(o)
        except ValueError:
            return
        # Manual de Comercial (31/12/2026): el precio regular sale de Zafiro (formato 8 o 11); la app no lo imprime.
        # Solo se puede la hoja de isla (17,5 x 10 cm). Sin fecha de inicio o sin precio regular, tampoco se inventa.
        estante = not c_manual.pendientes("estante")
        isla = not c_manual.pendientes("isla")
        puntera = not c_manual.pendientes("puntera")
        anotar_uno = [(o.codigo, carteles.nombre_del_cartel(o.producto, o.presentacion), 1)]
        if c_manual.saliente():
            sitio.caption(f"📌 Poné el saliente preimpreso: **{c_manual.saliente()}**")
        if not (estante or isla):
            sitio.caption("⚠️ No se imprime: " + " ".join(c_manual.pendientes("estante")))
        else:
            # Un solo botón "Imprimir" y adentro las formas (Edu, 29/12/2026): la lista de resultados queda más corta.
            with sitio.popover("🖨 Imprimir", use_container_width=True, type="primary"):
                if estante:
                    st.button("Imprimir con térmica", key=f"{k}_imp", type="primary", use_container_width=True,
                              on_click=_imprimir_uno, args=("imprimir_suelto", o))
                    st.button("Imprimir en A4", key=f"{k}_a4c", use_container_width=True,
                              on_click=_imprimir_uno, args=("imprimir_suelto", o, 3))
                    st.download_button("PDF (celular)", _pdf_uno(o), mime="application/pdf", use_container_width=True,
                                       file_name=f"Cartel {ofertas.solo_digitos(o.codigo) or o.producto[:20]}.pdf", key=f"{k}_pdf",
                                       on_click=_anotar_impresos, args=(anotar_uno,))
                else:
                    st.caption("🏷️ El precio regular se saca de Zafiro (formato 8 en góndola, formato 11 en ganchos).")
                if isla:
                    st.button("Hoja de isla (17,5 x 10 cm, A4)", key=f"{k}_isla", use_container_width=True,
                              on_click=_imprimir_uno, args=("imprimir_suelto", o, "isla"))
                if puntera:
                    st.button("Puntera (A4 horizontal)", key=f"{k}_pun", use_container_width=True,
                              on_click=_imprimir_uno, args=("imprimir_suelto", o, "puntera"))
        st.markdown(_estilo_botones_sueltos(f"{k}_imp", f"{k}_pdf"), unsafe_allow_html=True)
        _lanzar_impresion("imprimir_suelto")
    elif est == carteles.VENCIDA:
        sitio.caption("⛔ Oferta vencida: no lleva cartel.")
    elif est == carteles.FALTA_PRECIO and o.codigo:
        sitio.caption("⚠️ Para imprimir el cartel falta el precio regular: cargalo con ✏️ (el de Zafiro).")
    elif est != carteles.LISTO:
        sitio.caption(f"🏷️ {carteles.por_que_no(o)} No se imprime por ahora.")
    if con_editar and o.codigo and _lleva_lapiz(o):
        con_precio = o.precio is not None or o.precio_oferta is not None
        with sitio.popover("⋯ Editar precio" if con_precio else "✏️ Cargar o editar precio",
                           use_container_width=not con_precio, type="tertiary" if con_precio else "secondary"):
            _editar_precio_laboratorio(o, k, k_abierto=f"{k}_abierto")
    if con_agregar:
        boton_agregar(o, lugar)
    lista_para_imprimir(lugar)


def _estilo_botones_sueltos(k_imp: str, k_pdf: str) -> str:
    from exportar import estilo_iconos
    return estilo_iconos({ICONO_IMPRIMIR: [k_imp], ICONO_PDF: [k_pdf]})


def _oferta_de_codigo(codigo: str):
    del_word, del_excel = listas()
    o = con_vale_salud(carteles.buscar_oferta(codigo, del_word, del_excel, aprobados()))
    if o is None and (z := zafiro.ficha(codigo)) and zafiro.precio(codigo):
        # Sin oferta pero en Zafiro (Edu, 14/12/2026): entra solo como cartel de precio regular.
        o = oferta_sin_oferta(codigo, z["producto"], z["presentacion"], z["laboratorio"], zafiro.precio(codigo))
    # Oferta de precio fijo sin precio regular: el regular es el de Zafiro y el % se calcula contra ese precio
    # (Edu, 11/12/2026, opción A; pedido del 18/12/2026 para la consulta y el escáner).
    if (o is not None and o.precio is None and o.precio_oferta is not None
            and o.origen not in ("precio", "vale_salud", "linea")):
        regular = zafiro.precio(codigo) or (zafiro.precio(o.codigo) if o.codigo else None)
        if regular and regular > o.precio_oferta:
            o = dataclasses.replace(o, precio=regular)
    return o


def _sumar_codigo(codigo: str) -> None:
    """Busca el código (oferta, Vale Salud, precio regular de Zafiro) y lo suma a la lista."""
    o = _oferta_de_codigo(codigo)
    n = agregar(o, codigo)
    if (o is None or o.precio is None) and not st.session_state.get("_modo_verificador"):
        # Edu, 30/12/2026: lo escaneado sin precio avisa y queda solo en la lista de Omar (una vez por código y sesión)
        st.toast(f"💲 {codigo} no tiene precio: queda anotado para Omar.")
        vistos = st.session_state.setdefault("_sin_precio_anotados", set())
        if codigo not in vistos:
            vistos.add(codigo)
            registro.anotar_sin_precio(codigo, o.producto if o else "", _nombre_activo() or "")
    import time
    st.session_state["_verif_hasta"] = time.time() + 3  # el verificador muestra el último 3 segundos
    _uso(registro.ESCANEO, f"{codigo} {o.producto if o else '(sin oferta)'}")
    if n > 1:
        st.toast(f"🏷️ Otro cartel del código {codigo}: van {n}.")


def _textos_de_la_pistola() -> list[str]:
    """Lo que se escribió en la caja de escanear y todavía no se procesó, en orden.

    Edu, 22/12/2026: la caja se renueva tras cada lectura (clave pistola_N). Con la nube lenta, el aviso de una lectura
    llegaba cuando ya se había pasado a la caja siguiente, se leía la caja vacía y el producto se perdía. Ahora se
    miran todas las cajas con texto que no se procesaron, sin depender de cuál es la actual."""
    hechas = st.session_state.setdefault("_pistola_hechas", set())
    claves = sorted(int(k[8:]) for k in list(st.session_state.keys()) if re.fullmatch(r"pistola_\d+", str(k)))
    textos = []
    for k in claves:
        if k in hechas:
            continue
        texto = str(st.session_state.get(f"pistola_{k}", "") or "").strip()
        if texto:
            hechas.add(k)
            textos.append(zafiro.id_escrito(texto))  # "id 46942" -> ID interno de Zafiro (Edu, 23/12/2026)
            st.session_state["_ultimo_escaneado"] = textos[-1]  # para mostrar el nombre en la animación de "buscando" (30/12/2026)
    st.session_state["pistola_n"] = max([st.session_state.get("pistola_n", 0)] + [k + 1 for k in claves])
    return textos


def al_escanear() -> None:
    """Se llama cuando la pistola manda el Enter."""
    for escrito in _textos_de_la_pistola():
        _procesar_escaneo(escrito)


def _procesar_escaneo(escrito: str) -> None:
    # Verificador (Edu, 18/12/2026): si escriben un nombre en vez de un código, se buscan sugerencias.
    if st.session_state.get("_modo_verificador") and re.search(r"[A-Za-zÁÉÍÓÚáéíóúÑñ]", escrito):
        st.session_state["_busqueda_nombre"] = escrito
        return
    codigo = ofertas.solo_digitos(escrito)
    if not codigo:
        return
    st.session_state.pop("_busqueda_nombre", None)
    # Escaneado desde el menú: se queda en el menú y se suma a la lista de abajo (Edu, 14/12/2026).
    # Repetido: se suma igual, sin preguntar (pedido de Edu, 30/11): un cartel más en la misma tarjeta.
    _sumar_codigo(codigo)


def _elegir_sugerido(codigo: str) -> None:
    st.session_state.pop("_busqueda_nombre", None)
    _sumar_codigo(codigo)


def _corregir_a(texto: str) -> None:
    st.session_state["_busqueda_nombre"] = texto


@st.cache_data(show_spinner=False)
def _vocabulario_zafiro(mtime: float) -> list[str]:
    palabras: set[str] = set()
    for _, nombre in zafiro._indice(mtime):
        palabras.update(w for w in re.findall(r"[a-z]{4,}", nombre))
    return sorted(palabras)


def _sugerencias_nombre(texto: str, elegir=None) -> None:
    """Lo escrito en el verificador: productos de Zafiro que coinciden (con su precio) y, si no hay ninguno,
    "¿Quisiste decir…?" con palabras parecidas (corrige "ibuprofeno" mal escrito, etc.)."""
    from difflib import get_close_matches

    st.markdown(f"**🔎 \"{html.escape(texto)}\"** · tocá el producto para ver su precio y sumarlo a la lista")
    hallados = zafiro.buscar(texto, maximo=8)
    if hallados:
        for z in hallados:
            precio = f" · {carteles.plata(z['precio'])}" if z.get("precio") else ""
            st.button(f"{z['producto']} {z['presentacion']}".strip() + (f" · {z['laboratorio']}" if z.get("laboratorio") else "")
                      + precio, key=f"sug_{z['ean']}", use_container_width=True,
                      on_click=elegir or _elegir_sugerido, args=(z["ean"],))
        return
    vocab = _vocabulario_zafiro(zafiro._mtime())
    cambios: list[str] = []
    palabras = zafiro.normalizar(texto).split()
    for i, w in enumerate(palabras):
        if len(w) >= 4 and w not in vocab:
            for m in get_close_matches(w, vocab, n=3, cutoff=0.7):
                cambios.append(" ".join(palabras[:i] + [m] + palabras[i + 1:]))
    cambios = [c for c in dict.fromkeys(cambios) if zafiro.buscar(c, maximo=1)][:5]
    if cambios:
        st.caption("¿Quisiste decir…?")
        for c in cambios:
            st.button(c.upper(), key=f"corr_{c}", use_container_width=True, on_click=_corregir_a, args=(c,))
    else:
        st.info("No encontré ese nombre. Probá con otra parte del nombre o escaneá el código.")


# ------------------------------------------------------------ lo que se ve
def _foto(o: Oferta | None, codigo: str, con_fotos: bool) -> tuple[str | None, bool]:
    """(foto, ya_se_busco). Si todavía se está buscando, ya_se_busco es False."""
    if not con_fotos:
        return None, True
    nombre = f"{o.producto} {o.presentacion}".strip() if o else ""
    return miniaturas.foto_sin_esperar(codigo or (o.codigo if o else ""), nombre, o.laboratorio if o else "")


def _dibujar_foto(foto) -> None:
    if foto:
        st.image(foto, width=64)
    else:
        st.markdown(SIN_FOTO, unsafe_allow_html=True)


@st.fragment(run_every=2)
def _foto_que_llega(o: Oferta | None, codigo: str) -> None:
    """Mientras la foto se busca en la web, este cuadrito se vuelve a mirar cada 2 segundos
    (sin recargar el resto de la pantalla, así la pistola no pierde el foco)."""
    _dibujar_foto(_foto(o, codigo, True)[0])


def _descripcion(o: Oferta, precio: float | None) -> str:
    lineas = [f"{_neg(o.producto)} · {o.presentacion.strip()}".rstrip(" ·")]
    lineas.append(" · ".join(x for x in (o.laboratorio, o.rubro, f"Código {o.codigo}" if o.codigo else "") if x))
    vence = f"del {carteles.dia_mes(o.desde)} al {carteles.dia_mes(o.hasta)}"
    lineas.append(f"🏷️ **{o.texto_oferta()}** · {vence}" + (" · se cartelea 2x1" if o.es_2x1() and o.tipo() != "2x1" else ""))
    regular = precio if precio is not None else o.precio
    if regular is not None:
        lineas.append(f"💲 Precio regular {plata_md(regular)}" + (" _(cargado a mano)_" if precio is not None else ""))
    elif o.precio_oferta is not None:
        lineas.append(f"💲 Precio de oferta {plata_md(o.precio_oferta)}")
    try:
        sal = carteles.cartel_de(o, precio).saliente()
    except ValueError:
        sal = ""
    if sal:
        lineas.append(f"📌 **Saliente: {sal}** (el preimpreso)")
    if o.id.startswith("borrador-"):
        lineas.append("⏳ _Precio temporal, falta que Omar lo confirme_" if o.nota.startswith("Precio temporal")
                      else "✅ _Precio validado por Omar_")
    return "  \n".join(l for l in lineas if l)


def _quitar(id_: str) -> None:
    st.session_state["tanda"] = [it for it in _tanda() if it["id"] != id_]


@cache_objetos(ttl=600)
def _ficha_cache(codigo: str, con_web: bool, n_borradores: int):
    from lector import ficha_codigo

    ficha = ficha_codigo.de_la_app(codigo, _borradores())
    return ficha_codigo.de_la_web(ficha) if con_web else ficha


def _ficha(codigo: str, con_fotos: bool):
    return _ficha_cache(codigo, bool(con_fotos), len(_borradores()))


def _formulario_nuevo(it: dict, ficha=None) -> None:
    """❓ El código no está en las listas: viene completo con lo que se encontró; se corrige lo que haga falta
    (Omar, 5/12/2026: "editar o guardar nuevo artículo") y solo se carga el precio regular de Zafiro."""
    k = it["id"]
    with st.form(f"nuevo_{k}", border=False):
        c1, c2 = st.columns(2)
        nombre = c1.text_input("Nombre", (ficha.producto if ficha else "").upper(), key=f"n_{k}")
        presentacion = c2.text_input("Presentación", ficha.presentacion if ficha else "", key=f"p_{k}")
        laboratorio = st.text_input("Laboratorio o marca", ficha.laboratorio if ficha else "", key=f"l_{k}")
        # Si el código está en la lista de Zafiro (código exacto), el precio regular ya viene cargado (11/12/2026).
        de_zafiro = zafiro.precio(it["codigo"])
        precio = st.number_input("💲 Precio regular de Zafiro $", 0.0, value=de_zafiro, step=100.0, format="%.2f",
                                 key=f"pr_{k}", placeholder="Ej. 6850")
        with st.expander("Oferta y fechas (si tiene)"):
            c3, c4 = st.columns(2)
            tipo = c3.selectbox("Oferta", ["Descuento", "2x1", "Sin oferta (precio regular)"], key=f"t_{k}")
            pct = c4.number_input("% (si es descuento)", 0, 90, 0, 5, key=f"pc_{k}")
            c6, c7 = st.columns(2)
            desde = c6.date_input("Desde", hoy(), format="DD/MM/YYYY", key=f"d_{k}")
            hasta = c7.date_input("Hasta", hoy(), format="DD/MM/YYYY", key=f"h_{k}")
        # Un solo uso (Omar, 5/12/2026): vale para este cartel y le llega a Omar para confirmarlo; recién
        # cuando lo aprueba queda como artículo para todos.
        if st.form_submit_button("💾 Usar en este cartel y mandar a Omar", type="primary", use_container_width=True):
            if not nombre.strip() or not precio or (tipo == "Descuento" and not pct):
                st.error("Completá el nombre, el precio regular y el % de la oferta (o elegí 2x1 o Sin oferta).")
                return
            if tipo.startswith("Sin oferta"):  # cartel de precio regular, sin oferta (Edu, 14/12/2026)
                it["oferta"] = Oferta(id="", producto=nombre.strip().upper(), presentacion=presentacion.strip(),
                                      codigo=it["codigo"], laboratorio=laboratorio.strip(), oferta="Precio",
                                      descuento=None, precio=float(precio), desde=None, hasta=None, nota="",
                                      origen="precio")
                st.rerun()
            quien = _nombre_activo()
            if not quien:
                st.error("Tocá tu nombre arriba para poder mandarlo.")
                return
            o = Oferta(id="", producto=nombre.strip().upper(), presentacion=presentacion.strip(),
                       codigo=it["codigo"], laboratorio=laboratorio.strip(), oferta=tipo,
                       descuento=pct / 100 if tipo == "Descuento" else None, precio=float(precio),
                       desde=desde, hasta=hasta, nota="Artículo nuevo: solo para este cartel, Omar lo confirma")
            registro.guardar_borrador({
                "propuso": quien, "codigo": it["codigo"], "producto": o.producto, "presentacion": o.presentacion,
                "laboratorio": o.laboratorio, "oferta": tipo, "descuento": f"{o.descuento:.2f}" if o.descuento else "",
                "precio": f"{float(precio):.2f}", "desde": desde.strftime("%d/%m/%Y"),
                "hasta": hasta.strftime("%d/%m/%Y"),
                "nota": "Artículo nuevo escaneado. " + (f"Datos de: {', '.join(ficha.fuentes)}." if ficha and ficha.fuentes else "")})
            _olvidar_borradores()
            st.toast(f"💾 {o.producto}: listo para este cartel. Le llegó a Omar para confirmarlo.")
            it["oferta"] = o
            st.rerun()


def articulos_manuales(texto: str, maximo: int = 8) -> list[dict]:
    """Artículos agregados a mano (temporales o aprobados) que coinciden con un código exacto o con todas las
    palabras del nombre. Para el Asistente."""
    t = (texto or "").strip()
    if not t:
        return []
    palabras = zafiro.normalizar(t).split()
    vistos, salida = set(), []
    for b in reversed(_borradores()):  # el último cargado primero
        if b.get("estado") not in (registro.APROBADO, registro.TEMPORAL) or "a mano" not in str(b.get("nota", "")):
            continue
        cod = str(b.get("codigo", "")).lstrip("0")
        if cod in vistos:
            continue
        nombre = zafiro.normalizar(f"{b.get('producto', '')} {b.get('presentacion', '')} {b.get('laboratorio', '')}")
        if (t.isdigit() and cod == t.lstrip("0")) or (not t.isdigit() and palabras and all(w in nombre for w in palabras)):
            vistos.add(cod)
            salida.append(b)
    return salida[:maximo]


def formulario_agregar(clave: str, codigo: str = "", nombre: str = "", presentacion: str = "", laboratorio: str = "",
                       precio: float = 0.0, unificar: str = "") -> None:
    """➕ Agregar un artículo a mano (Edu, 11/12/2026): código nuevo, que no está en Zafiro ni en las listas
    (por ejemplo un genérico que se vende por blíster). Queda temporal hasta que Omar lo confirme; si lo carga
    Omar, queda aprobado. "Unificar con" toma el precio de otro código de Zafiro que es el mismo artículo."""
    with st.form(f"agregar_{clave}", border=False):
        c1, c2 = st.columns(2)
        cod = c1.text_input("Código de barras", codigo, key=f"ag_cod_{clave}")
        uni = c2.text_input("Unificar con el código de Zafiro (de barras o interno, con o sin ceros)", unificar,
                            key=f"ag_uni_{clave}", placeholder="Opcional")
        nombre = st.text_input("Nombre", nombre, key=f"ag_nom_{clave}", placeholder="Ej. FABOGESIC IBUPROFENO 600 MG")
        c3, c4 = st.columns(2)
        pres = c3.text_input("Presentación", presentacion, key=f"ag_pre_{clave}", placeholder="Ej. blíster x 10 comp.")
        lab = c4.text_input("Laboratorio o marca", laboratorio, key=f"ag_lab_{clave}")
        precio = st.number_input("💲 Precio regular de Zafiro $ (si unificás, puede quedar en 0)", 0.0, value=float(precio or 0),
                                 step=100.0, format="%.2f", key=f"ag_pr_{clave}")
        with st.expander("Oferta (si tiene)"):
            c5, c6 = st.columns(2)
            pct = c5.number_input("% de descuento", 0, 90, 0, 1, key=f"ag_pc_{clave}")
            hasta = c6.date_input("Hasta", hoy(), format="DD/MM/YYYY", key=f"ag_ha_{clave}")
            sin_fecha = st.checkbox("Sin fecha de vencimiento (por ejemplo, los genéricos)", True, key=f"ag_sf_{clave}")
        if not st.form_submit_button("💾 Guardar artículo", type="primary", use_container_width=True):
            return
    digitos = "".join(ch for ch in cod if ch.isdigit())
    de_otro = zafiro.precio(uni) if uni.strip() else None
    if len(digitos) < 6 or not nombre.strip():
        st.error("Completá el código de barras y el nombre.")
        return
    if uni.strip() and de_otro is None:
        st.error(f"El código {uni.strip()} no está en la lista de Zafiro (probé el de barras y el interno): "
                 "revisalo o dejá el precio a mano.")
        return
    regular = float(precio) or de_otro
    if not regular:
        st.error("Falta el precio regular (o un código de Zafiro con el que unificarlo).")
        return
    quien = _nombre_activo() or "Asistente"
    nota = "Artículo agregado a mano" + (f" · mismo artículo que el código {uni.strip()} de Zafiro" if de_otro else "")
    fila = {"propuso": quien, "codigo": digitos, "producto": nombre.strip().upper(), "presentacion": pres.strip(),
            "laboratorio": lab.strip(), "oferta": "Descuento" if pct else "", "descuento": f"{pct / 100:.2f}" if pct else "",
            "precio": f"{regular:.2f}", "desde": hoy().strftime("%d/%m/%Y") if pct else "",
            "hasta": "" if (not pct or sin_fecha) else hasta.strftime("%d/%m/%Y"), "nota": nota}
    if _es_omar():
        registro.guardar_aprobados([fila], quien)
    else:
        registro.guardar_borrador(fila, registro.TEMPORAL)
    _olvidar_borradores()
    st.success(f"💾 {fila['producto']} guardado" + ("." if _es_omar() else ". Le llega a Omar para confirmarlo."))


def _agregar_articulo() -> None:
    with _caja("➕ Agregar artículo"):
        st.caption("Para un código que no está en Zafiro ni en las listas.")
        formulario_agregar("menu")


# Edu, 29/12/2026: en ?mostrador (Silvia, Yessi y demás) Gestión de Precios trae escáner, ofertas, carteles, reimprimir,
# carteles a retirar y cambios de precio. Lo que confirma o cambia precios para todos queda solo para Omar.
HERRAMIENTAS_MOSTRADOR = {"escanear", "mes", "otc", "prov", "gondola", "dosx1", "rigen", "vencen", "retirar", "suben", "cambiosz",
                          "reimprimir", "notas", "imprimir", "vistas", "cambios", "retiros"}


# Edu, 30/12/2026: lo de control (dudosos, lista a confirmar, productos sin precio, archivo) es solo de la sesión de Omar con su
# contraseña. El resto del equipo ve las promociones con precio, las listas para imprimir y el escáner.
SOLO_OMAR = {"dudosos", "confirmar", "sinprecio", "archivo", "paraconfirmar"}


def _sesion_de_omar(persona: str | None = None) -> bool:
    """La sesión es la de Omar: entró con su perfil y contraseña, o es él quien usa Gestión de Precios."""
    return persona == "Omar" or st.session_state.get("perfil") == "Omar" or _es_omar()


def herramienta_permitida(clave: str, persona: str | None = None) -> bool:
    """¿Esta herramienta de Gestión de Precios se ve en la sesión actual? Lo de control, solo Omar (en todos los perfiles y
    links, también entrando por la dirección directa); en ?mostrador, además, solo las de ese link."""
    if clave in SOLO_OMAR and not _sesion_de_omar(persona):
        return False
    if not st.session_state.get("precios_restringido") or persona == "Omar":
        return True
    return clave in HERRAMIENTAS_MOSTRADOR


def _es_omar() -> bool:
    """El que está usando Gestión de Precios es Omar."""
    p = personal.buscar(st.session_state.get("quien_precios") or "", personal.cargar())
    return bool(p) and p["nombre"].split()[0].lower() == "omar"


def _quienes_del_perfil() -> tuple[list[str], int | None]:
    """Para "¿Quién lo carga?" fuera de Gestión de Precios (Edu, 12/12/2026): solo la gente del perfil con que
    se entró, y ya elegida la persona activa. Sin perfil: todo el personal."""
    import perfiles
    import quien_sos

    gente = personal.cargar()
    perfil = st.session_state.get("perfil")
    cortos = perfiles.personas(perfil, "precios") or perfiles.quienes(perfil) or None
    if cortos:
        elegidos = [p for p in (personal.buscar(c, gente) for c in cortos) if p]
        gente = elegidos or gente

    def rotulo(p: dict) -> str:
        return f"{p['nombre']} ({p['puesto']})" if p.get("puesto") else p["nombre"]

    opciones = [rotulo(p) for p in gente]
    activa = st.session_state.get(quien_sos.ACTIVA) or perfiles.yo(perfil)
    p = personal.buscar(activa, gente) if activa else None
    return opciones, (opciones.index(rotulo(p)) if p and rotulo(p) in opciones else None)


def _nombre_corto() -> str:
    """Primer nombre de quien usa Gestión de Precios ("Omar"), o vacío."""
    p = personal.buscar(st.session_state.get("quien_precios") or "", personal.cargar())
    return p["nombre"].split()[0] if p else ""


def _nombre_activo() -> str:
    p = personal.buscar(st.session_state.get("quien_precios") or "", personal.cargar())
    if not p:
        return ""
    return f"{p['nombre']} ({p['puesto']})" if p.get("puesto") else p["nombre"]


def _abrir_crear(clave: str) -> None:
    st.session_state[clave] = True


def _tarjeta(it: dict, con_fotos: bool) -> None:
    o, dia = it["oferta"], hoy()
    est = carteles.estado(o, dia, it["precio"])
    with st.container(border=True, key=f"cartel_{it['id']}"):
        c_foto, c_txt, c_x = st.columns([1, 5, 1], vertical_alignment="center")
        foto, ya_se_busco = _foto(o, it["codigo"], con_fotos)
        with c_foto:
            if ya_se_busco:
                _dibujar_foto(foto)
            else:
                _foto_que_llega(o, it["codigo"])
        c_x.button("🗑️", key=f"quitar_{it['id']}", help="Sacar de la tanda", on_click=_quitar, args=(it["id"],))
        icono = carteles.ICONOS[est]
        if o is None:
            # Código nuevo (Omar, 5/12/2026): se trae lo que haya en la app y en la web (mismo código exacto)
            # y solo hay que cargar el precio regular de Zafiro.
            ficha = _ficha(it["codigo"], con_fotos)
            en_zafiro = "lista de Zafiro" in ficha.fuentes
            c_txt.markdown(f"{icono} **Código {it['codigo']}: " + ("no tiene oferta cargada, pero sí está en Zafiro.**"
                                                                  if en_zafiro else "no está en las listas.**"))
            if ficha.producto:
                c_txt.markdown(f"🔎 **{ficha.producto}** {ficha.presentacion}".rstrip()
                               + (f" · {ficha.laboratorio}" if ficha.laboratorio else "")
                               + f"  \n_Encontrado en: {', '.join(ficha.fuentes)}_")
            else:
                c_txt.caption("No encontré datos de este código ni en la app ni en la web: completalos a mano.")
            _formulario_nuevo(it, ficha)
            return
        c_txt.markdown(_descripcion(o, it["precio"]))
        if _lleva_lapiz(o, it["precio"]):
            _lapiz_precio_laboratorio(it, o, c_txt)
        elif _es_de_laboratorio(o):
            c_txt.markdown("🏭 **Oferta de laboratorio**")
        if est == carteles.LISTO:
            c_txt.markdown(f"{icono} **Listo para imprimir**")
            st.session_state.setdefault(f"copias_{it['id']}", it.get("copias", 1))
            it["copias"] = c_txt.number_input("Cantidad de carteles", 1, 50, step=1, key=f"copias_{it['id']}")
            it["leyenda"] = c_txt.text_input("Leyenda extra (opcional)", it["leyenda"], key=f"ley_{it['id']}",
                                             placeholder="+ DE REGALO ... (HASTA AGOTAR STOCK)")
        elif est == carteles.FALTA_PRECIO:
            if o.codigo:  # se carga con ✏️ Cargar o editar precio (queda grabado, Omar lo confirma; 5/12/2026)
                c_txt.markdown(f"{icono} **{carteles.por_que_no(o, it['precio'])}** Tocá ✏️ arriba para cargarlo.")
            else:
                c_txt.markdown(f"{icono} **{carteles.por_que_no(o, it['precio'])}** Cargalo acá:")
                precio = c_txt.number_input("Precio regular $", 0.0, step=100.0, format="%.2f", key=f"precio_{it['id']}",
                                            value=None, placeholder="Ej. 6850")
                if precio:
                    it["precio"] = float(precio)
                    st.rerun()
        elif est == carteles.VENCIDA:
            c_txt.markdown(f"{icono} **Oferta {o.vigencia(dia)}**: no se imprime.")
        else:
            c_txt.markdown(f"{icono} **{carteles.por_que_no(o)}** No se imprime por ahora.")


ESTILO_AVISOS = """<style>
.st-key-avisos_precios details { border: none !important; background: transparent !important; }
.st-key-avisos_precios summary p { font-size: 1.2rem !important; font-weight: 800 !important; }  /* Omar, 7/12/2026 */
.st-key-avisos_precios { border: 2px solid #F59E0B; border-left: 8px solid #F59E0B; border-radius: 1rem;
  background: #FFFBEB; padding: .8rem 1rem !important; gap: .35rem; margin-top: 1rem; }
.st-key-avisos_precios .aviso { display: flex; gap: .6rem; align-items: flex-start; padding: .45rem .6rem;
  border-radius: .7rem; font-size: 1rem; line-height: 1.35; }
.st-key-avisos_precios .aviso.urgente { background: #FEE2E2; color: #991B1B; }
.st-key-avisos_precios .aviso.pronto { background: #FEF3C7; color: #92400E; }
.st-key-avisos_precios .aviso.ok { color: #4B5563; }
.st-key-avisos_precios .chip { flex: 0 0 auto; font-size:1rem; font-weight: 800; letter-spacing: .04em;
  padding: .15rem .5rem; border-radius: 1rem; margin-top: .15rem; }
.st-key-avisos_precios .urgente .chip { background: #DC2626; color: #fff; }
.st-key-avisos_precios .pronto .chip { background: #F59E0B; color: #fff; }
.st-key-avisos_precios .ok .chip { background: #D1FAE5; color: #065F46; }
</style>"""


def _periodo(del_word: list[Oferta], del_excel: list[Oferta]) -> None:
    """⚠️ Para revisar: la vigencia de cada lista, abajo de "¿Qué querés hacer?" (pedido de Edu, 4/12/2026). Lo
    vencido sale como URGENTE en rojo, lo que vence pronto en naranja y lo vigente en gris."""
    import html

    dia = hoy()
    avisos = []
    for nombre, lista in (("Lista de precios (Word de Germán)", del_word),
                          ("Ofertas OTC (Excel)", [o for o in del_excel if not o.origen]),
                          (carteles.NOMBRE_MES, [o for o in del_excel if o.origen == "mes"])):
        p = carteles.periodo(lista)
        if not p:
            continue
        texto = f"<b>{html.escape(nombre)}:</b> del {carteles.dia_mes(p[0])} al {carteles.dia_mes(p[1])}"
        faltan = (p[1] - dia).days
        if faltan < 0:
            avisos.append(("urgente", "URGENTE", f"{texto}. <b>Ya venció</b>: hay que subir la lista nueva."))
        elif faltan <= AVISO_DIAS:
            avisos.append(("pronto", "VENCE PRONTO", f"{texto}. Vence {'hoy' if faltan == 0 else f'en {faltan} día(s)'}."))
        else:
            avisos.append(("ok", "VIGENTE", texto))
    if not avisos:
        return
    st.markdown(ESTILO_AVISOS, unsafe_allow_html=True)
    hay = sum(1 for a in avisos if a[0] != "ok")
    # En un desplegable cerrado de entrada (Omar, 5/12/2026); el título dice si hay algo urgente.
    titulo = f"⚠️ Para revisar ({hay})" if hay else "🗓️ Vigencia de las listas"
    with st.container(key="avisos_precios"), st.expander(titulo, key="vigencia_avisos"):
        st.markdown("".join(f'<div class="aviso {c}"><span class="chip">{chip}</span><span>{t}</span></div>'
                            for c, chip, t in sorted(avisos, key=lambda a: ["urgente", "pronto", "ok"].index(a[0]))),
                    unsafe_allow_html=True)


def _caja(titulo: str):
    """El recuadro de la herramienta elegida con los botones de arriba (antes era un desplegable)."""
    st.session_state["_panel_dibujado"] = True
    st.markdown(f"#### {titulo}")
    st.markdown(ESTILO_CAJA, unsafe_allow_html=True)
    clave = re.sub(r"[^a-z0-9]+", "_", ofertas.normalizar(titulo))[:30].strip("_")
    return st.container(border=True, key=f"caja_precios_{clave}")


# Letras más grandes en todas las herramientas de Gestión de Precios (pedido de Edu, 4/12/2026): los
# desplegables (Por rubro, Por marca…), los botones, las cajas para escribir y las aclaraciones.
ESTILO_CAJA = """<style>
[class*="st-key-caja_precios"] { background: rgba(255,255,255,.92); border-radius: .75rem; }  /* la animación de fondo no tapa la lectura (Edu, 29/12/2026) */
[class*="st-key-caja_precios"] summary p { font-size: 1.2rem !important; font-weight: 700; }
[class*="st-key-caja_precios"] summary { min-height: 3.2rem; }
[class*="st-key-caja_precios"] [data-testid="stWidgetLabel"] p { font-size: 1.15rem !important; font-weight: 600; }
[class*="st-key-caja_precios"] input, [class*="st-key-caja_precios"] textarea { font-size: 1.15rem !important; }
[class*="st-key-caja_precios"] button p { font-size: 1.12rem !important; }
[class*="st-key-caja_precios"] [data-testid="stCaptionContainer"] p { font-size: 1.02rem !important; }
[class*="st-key-caja_precios"] [data-testid="stMarkdownContainer"] p { font-size: 1.08rem; }
</style>"""


def _etiqueta_retirar(fecha: date, dia: date, cantidad: int) -> str:
    texto = fecha.strftime("%d/%m")
    if fecha < dia:
        return f"Vencieron el {texto} ({cantidad})"
    if fecha == dia:
        return f"Vencen hoy {texto} ({cantidad})"
    return f"Vencen el {texto} ({cantidad})"


def _retirar(del_word: list[Oferta], del_excel: list[Oferta]) -> None:
    """Un botón por cada fecha de vencimiento (Edu, 10/12/2026). Las vencidas se guardan 30 días en la planilla."""
    dia = hoy()
    todas = del_word + del_excel
    anotado = ("retirar_anotado", dia, len(todas))
    if st.session_state.get("_retirar_anotado") != anotado:  # una vez por día y por cambio de archivos
        try:
            registro.anotar_vencidos_aparte(carteles.vencidas_para_guardar(todas, dia))
            st.session_state["_retirar_anotado"] = anotado
        except Exception:
            pass  # si la planilla no responde, se sigue con lo que hay
    grupos = carteles.retirar_por_fecha(todas, registro.leer_vencidos() + carteles.tanda_anterior(), dia, RETIRAR_DIAS)
    with _caja("⚠️ Carteles a retirar"):
        if not grupos:
            st.caption("No hay carteles vencidos ni por vencer en los próximos días.")
            return
        st.caption(f"Por fecha de vencimiento. Los vencidos quedan de referencia {registro.DIAS_VENCIDOS} días.")
        fechas = [f for f, _ in grupos]
        elegida = st.session_state.get("retirar_fecha")
        if elegida not in fechas:
            elegida = fechas[0]
        for inicio in range(0, len(grupos), 2):
            for col, (fecha, nombres) in zip(st.columns(2), grupos[inicio:inicio + 2]):
                if col.button(_etiqueta_retirar(fecha, dia, len(nombres)), key=f"retirar_{fecha.isoformat()}",
                              type="primary" if fecha == elegida else "secondary", use_container_width=True):
                    st.session_state["retirar_fecha"] = elegida = fecha
                    st.rerun()
        nombres = dict(grupos)[elegida]
        st.markdown(f"**{_etiqueta_retirar(elegida, dia, len(nombres))}**")
        st.markdown("\n".join(f"- {n}" for n in nombres))


def _etiqueta_vencen(fecha: date, dia: date) -> str:
    texto = fecha.strftime("%d/%m")
    return f"Vencen hoy {texto}" if fecha == dia else f"Vencieron el {texto}" if fecha < dia else f"Vencen el {texto}"


def _vencen_por_fecha(del_word: list[Oferta], del_excel: list[Oferta], dia: date) -> dict[date, list[Oferta]]:
    """Las ofertas que vencen hoy o vencieron en la última semana, por fecha (Edu, 14/12/2026): las de las listas
    de ahora y las de la tanda anterior (carteles.tanda_anterior_ofertas), sin repetir."""
    grupos: dict[date, dict[str, Oferta]] = {}
    for o in del_word + del_excel + carteles.tanda_anterior_ofertas():
        if not o.hasta or o.hasta.year >= 2030 or not 0 <= (dia - o.hasta).days <= registro.DIAS_VENCIDOS:
            continue
        clave = ofertas.solo_digitos(o.codigo).lstrip("0") or f"{o.producto} {o.presentacion}"
        grupos.setdefault(o.hasta, {}).setdefault(clave, o)
    return {f: list(d.values()) for f, d in grupos.items()}


def _suben_lista(del_excel: list[Oferta]) -> list[tuple[Oferta, Oferta]]:
    """[(antes, ahora)] de los productos que siguen en oferta pero a más precio que en la tanda anterior."""
    return carteles.suben(carteles.tanda_anterior_ofertas(), [o for o in del_excel if o.origen == "mes"], hoy())


def _lista_simple(nombres: list[str]) -> None:
    """Vista sencilla: un renglón con el nombre de cada producto (Edu, 14/12/2026)."""
    st.markdown("\n".join(f"- {n}" for n in nombres))


def _suben(del_excel: list[Oferta]) -> None:
    """📈 Precios que suben (Edu, 14/12/2026): lo que sigue en oferta pero más caro que antes. Hay que sacar el cartel
    viejo y poner el nuevo desde la fecha del cambio: el cliente puede exigir el precio barato que ve exhibido."""
    pares = _suben_lista(del_excel)
    with _caja("📈 Precios que suben"):
        if not pares:
            st.info("Ningún producto sube de precio con la última tanda.")
            return
        desde = pares[0][1].desde
        st.markdown(f"**A partir del {desde:%d/%m}** · {len(pares)} producto(s). Retirá el cartel viejo y poné el nuevo.")
        vista = st.segmented_control("Ver", ["precios", "simple"], default="precios", key="suben_vista",
                                     format_func=lambda v: "💲 Con precios" if v == "precios" else "📃 Lista simple") or "precios"
        if vista == "simple":
            _lista_simple(sorted(f"{n.producto} {n.presentacion}".strip() for _, n in pares))
            return
        for i, (antes, ahora) in enumerate(pares):
            pa = f" ({round(antes.descuento * 100)}%)" if antes.descuento else ""
            pn = f" ({round(ahora.descuento * 100)}%)" if ahora.descuento else ""
            sube = ahora.precio_oferta - antes.precio_oferta
            with st.container(key=f"suben_fila_{i}"):
                st.markdown(_neg(f"{ahora.producto} {ahora.presentacion}").replace("$", "\\$")
                            + f"  \n❌ Antes {plata_md(antes.precio_oferta)}{pa}  \n✅ Ahora {plata_md(ahora.precio_oferta)}{pn}"
                            f" · sube {plata_md(sube)}  \n🗓️ A partir del {ahora.desde:%d/%m}")
                if ahora.codigo:
                    _copiar_codigos(st, ahora, f"suben_{i}")


def _rigen_por_fecha(del_word: list[Oferta], del_excel: list[Oferta], dia: date) -> dict[date, list[Oferta]]:
    """Las ofertas que empiezan en los próximos días (Edu, 14/12/2026), por fecha de inicio: para preparar los
    carteles antes. Las de la lista de ahora, sin repetir."""
    grupos: dict[date, dict[str, Oferta]] = {}
    for o in del_word + del_excel:
        if not o.desde or not 0 < (o.desde - dia).days <= 7:
            continue
        clave = ofertas.solo_digitos(o.codigo).lstrip("0") or f"{o.producto} {o.presentacion}"
        grupos.setdefault(o.desde, {}).setdefault(clave, o)
    return {f: list(d.values()) for f, d in grupos.items()}


def _etiqueta_rigen(fecha: date, dia: date) -> str:
    return "Rigen desde mañana " + f"{fecha:%d/%m}" if (fecha - dia).days == 1 else f"Rigen desde el {fecha:%d/%m}"


def _rigen_info(del_word: list[Oferta], del_excel: list[Oferta]) -> date | None:
    """La próxima fecha en que empieza una tanda nueva (la del botón), o None si no hay."""
    return min(_rigen_por_fecha(del_word, del_excel, hoy()), default=None)


def _rigen(del_word: list[Oferta], del_excel: list[Oferta]) -> None:
    """🆕 Ofertas que rigen desde mañana (Edu, 14/12/2026): la tanda nueva para preparar e imprimir los carteles antes,
    con las mismas vistas que Perfu/Salón. Igual para cada tanda futura."""
    dia = hoy()
    por_fecha = _rigen_por_fecha(del_word, del_excel, dia)
    if not por_fecha:
        st.info("No hay ofertas nuevas que empiecen en los próximos días.")
        return
    fechas = sorted(por_fecha)
    fecha = fechas[0]
    if len(fechas) > 1:
        fecha = st.segmented_control("Desde", fechas, default=fechas[0], key="rigen_fecha",
                                     format_func=lambda f: _etiqueta_rigen(f, dia)) or fechas[0]
    with _caja(f"🆕 {_etiqueta_rigen(fecha, dia)} ({len(por_fecha[fecha])})"):
        buscar = ""  # Edu, 19/12/2026: se sacó "Buscar por nombre"
        _elegir_uno_por_uno("rigen", por_fecha[fecha], carteles.GRUPOS_MES, FILTROS_MES, {}, buscar.strip(), fecha)


def _a_reimprimir(del_word: list[Oferta], del_excel: list[Oferta], dia: date) -> list[Oferta]:
    """Ofertas vigentes hoy cuyo precio pasó al regular de Zafiro (Edu, 29/12/2026): el cartel impreso con el precio del
    Excel quedó distinto. Primero las que dicen MENOS de lo que cobra la caja, de mayor a menor diferencia."""
    vistos, lista = set(), []
    for o in del_word + del_excel:
        if o.oferta_excel is None or o.precio_oferta is None or abs(o.precio_oferta - o.oferta_excel) < 0.01:
            continue
        if not (o.desde and o.hasta and o.desde <= dia <= o.hasta):
            continue
        clave = ofertas.solo_digitos(o.codigo).lstrip("0") or f"{o.producto} {o.presentacion}"
        if clave not in vistos:
            vistos.add(clave)
            lista.append(o)
    return sorted(lista, key=lambda o: (o.precio_oferta <= o.oferta_excel, -(o.precio_oferta - o.oferta_excel)))


def _reimprimir(del_word: list[Oferta], del_excel: list[Oferta]) -> None:
    """🖨️ Carteles para reimprimir (Edu, 29/12/2026): lo vigente hoy que tiene un precio distinto al del cartel que se
    imprimió con el Excel de comercial. Primero los que dicen menos de lo que cobra la caja."""
    dia = hoy()
    lista = _a_reimprimir(del_word, del_excel, dia)
    with _caja(f"🔺 Ofertas que subieron de precio · {zafiro.cruce_vigente(dia) or dia:%d/%m}"):
        st.caption(f"💲 {zafiro.cartel_actualizado()}")
        if not lista:
            st.success("No hay carteles para reimprimir: los precios coinciden con Zafiro. 🎉")
            return
        menos = [o for o in lista if o.precio_oferta > o.oferta_excel]
        st.markdown(f"**{len(lista)} cartel(es)** con otro precio que el impreso. "
                    f"**{len(menos)}** dicen **menos** de lo que cobra la caja: esos primero.")
        # Imprimir TODOS arriba de la lista, a la vista (Edu, 29/12/2026); abajo, los rubros para tildar solo algunos.
        pend: list = []
        con, sin = carteles.carteles_del_mes(lista, dia, buscar="", filtros={}, grupos_def=carteles.GRUPOS_MES, pendientes=pend)
        todos = con + sin
        if pend:
            st.warning(f"⚠️ {len(pend)} no se imprimen (faltan datos que pide el manual de Comercial): "
                       + "; ".join(carteles.motivos_pendientes(pend)[:5]))
        if todos:
            anotar = [(*carteles.clave_cartel(c), 1) for c in todos]
            st.markdown(f"#### 🖨️ Imprimir los {len(todos)}")
            c1, c3, c4 = st.columns(3)
            k = "reimprimir_imprimir_todos"
            c1.button(f"Térmica ({len(todos)})", key=k, type="primary", use_container_width=True,
                      on_click=_pedir_impresion, args=(k, carteles.html(todos), anotar))
            c3.button(f"A4 ({len(todos)})", key=f"{k}_a4c", use_container_width=True,
                      on_click=_pedir_impresion, args=(k, carteles.html_a4(todos, 3), anotar))
            c4.download_button(f"PDF ({len(todos)})", carteles.pdf(todos), mime="application/pdf",
                               file_name=f"Carteles a reimprimir {dia:%d-%m}.pdf", use_container_width=True,
                               key="reimprimir_pdf_todos", on_click=_anotar_impresos, args=(anotar,))
            _lanzar_impresion(k)
        st.markdown("#### 📋 Lo que cambió")
        for i, o in enumerate(lista):
            dice = "menos" if o.precio_oferta > o.oferta_excel else "más"
            with st.container(key=f"reimp_fila_{i}"):
                st.markdown(_neg(f"{o.producto} {o.presentacion}").replace("$", "\\$")
                            + f"  \n❌ Cartel dice {plata_md(o.oferta_excel)} (regular {plata_md(o.precio_excel)})"
                            f"  \n✅ Tiene que decir {plata_md(o.precio_oferta)} (regular {plata_md(o.precio)}) · dice {dice}")
                if o.codigo:
                    _copiar_codigos(st, o, f"reimp_{i}")
        st.markdown("#### ☑️ O tildá solo algunos")
        st.caption("Abrí un rubro, tildá los que quieras y aparecen arriba sus botones para imprimir solo esos.")
        _elegir_uno_por_uno("rigen", lista, carteles.GRUPOS_MES, FILTROS_MES, {}, "", dia, con_todos=False)  # "Imprimir los N" ya está arriba


def _dudosos(del_word: list[Oferta], del_excel: list[Oferta]) -> None:
    """❓ Dudosos a confirmar (Edu, 29/12/2026): las ofertas vigentes donde el Excel de comercial y Zafiro dan otro regular
    y Zafiro es más viejo que la tanda. Cada precio con su fecha; se elige cuál vale y queda como precio temporal."""
    dia = hoy()
    cargados = {c for c, _ in _precios_cargados()}
    filas = [t for t in zafiro.dudosas_vigentes(del_word + del_excel, dia)
             if ofertas.solo_digitos(t[0].codigo).lstrip("0") not in cargados]
    with _caja(f"❓ Dudosos a confirmar · {zafiro.cruce_vigente(dia) or dia:%d/%m}"):
        st.caption(f"💲 {zafiro.cartel_actualizado()} · el Excel de comercial viene con la fecha de su tanda.")
        if not filas:
            st.success("No hay dudosos para confirmar. 🎉")
            return
        nombre = _nombre_activo()
        st.markdown(f"**{len(filas)} oferta(s)** donde el precio del Excel y el de Zafiro no coinciden. "
                    "Tocá cuál vale: queda guardado y el cartel sale con ese precio.")
        for i, (o, pz, fz) in enumerate(filas):
            fecha_z = f"{fz[8:10]}/{fz[5:7]}/{fz[:4]}" if fz else "sin fecha"
            with st.container(key=f"dudoso_fila_{i}"):
                st.markdown(_neg(f"{o.producto} {o.presentacion}").replace("$", "\\$")
                            + f"  \n📄 Excel de comercial: {plata_md(o.precio)} · tanda desde {o.desde:%d/%m/%Y}"
                            f"  \n🖥️ Zafiro: {plata_md(pz)} · actualizado {fecha_z}")
                if o.codigo:
                    _copiar_codigos(st, o, f"dudoso_{i}")
                c1, c2 = st.columns(2)
                if c1.button("✅ Vale Zafiro", key=f"dudoso_z_{i}", disabled=not nombre):
                    _guardar_precio_temporal(o, pz, nombre)
                    _archivos.clear()
                    st.toast(f"💾 {o.producto}: {carteles.plata(pz)} (Zafiro)")
                    st.rerun()
                if c2.button("✅ Vale el Excel", key=f"dudoso_e_{i}", disabled=not nombre):
                    _guardar_precio_temporal(o, o.precio, nombre)
                    _archivos.clear()
                    st.toast(f"💾 {o.producto}: {carteles.plata(o.precio)} (Excel)")
                    st.rerun()
        if not nombre:
            st.caption("☝️ Tocá tu nombre arriba, en 👤 ¿Quién sos?, para poder guardar.")


ARCHIVO_CARGAS = Path(__file__).parent / "consultas" / "Cargas_Ofertas.json"
BOTONES_PROMO = ("otc", "mes", "prov", "dosx1")


def _fechas_de_carga() -> dict:
    """Cuándo se cargó el archivo de cada promoción. Una fecha ({"otc": "2026-12-10"}) o, si hay tandas, {"mes": {"inicio de la
    tanda": "fecha de carga"}}. Si no figura, no se muestra: no se inventa."""
    try:
        crudo = json.loads(ARCHIVO_CARGAS.read_text(encoding="utf-8"))
        return {k: ({d: date.fromisoformat(f) for d, f in v.items()} if isinstance(v, dict) else date.fromisoformat(v))
                for k, v in crudo.items()}
    except (OSError, ValueError):
        return {}


def fechas_boton(clave: str) -> tuple[str, str]:
    """(vigencia, carga) de un botón de promoción (Edu, 30/12/2026): "del 09/12 al 07/01" y "cargado el 10/12", salidas del
    archivo cargado. Lo que el archivo no trae queda vacío."""
    excel = listas()[1]
    vigentes = [o for o in excel if o.vigencia(hoy()) == "vigente"]
    por = {"otc": [o for o in vigentes if not o.origen], "mes": [o for o in vigentes if o.origen == "mes"],
           "prov": [o for o in vigentes if o.origen == "proveedores"],
           "dosx1": [o for o in vigentes if carteles.va_en_2x1(o)]}.get(clave, [])
    per = carteles.periodo(por) if por else None
    vigencia = f"del {per[0]:%d/%m} al {per[1]:%d/%m}" if per else ""
    carga = _fechas_de_carga().get(clave)
    if isinstance(carga, dict):  # la carga de la tanda que empezó más cerca (sin pasarse) del inicio de la vigencia mostrada
        inicio = date.fromisoformat(f"{per[0]:%Y-%m-%d}") if per else None
        validas = [d for d in carga if inicio and date.fromisoformat(d) <= inicio]
        carga = carga[max(validas)] if validas else None
    return vigencia, (f"cargado el {carga:%d/%m}" if carga else "")


def botones_del_dia() -> dict[str, tuple[str, str]]:
    """Los botones con la fecha del cruce con Zafiro que hoy tienen algo (Edu, 29/12/2026): {clave: (nombre, descripción)}.
    Van arriba de todo en Gestión de Precios y en el ☰. Los que no tienen nada no aparecen."""
    salida = {}
    cruce = zafiro.cruce_vigente(hoy())
    if cruce:
        todas = listas()
        n_reimp = len(_a_reimprimir(*todas, hoy()))
        if n_reimp:
            salida["reimprimir"] = (f"Ofertas que subieron de precio · {cruce:%d/%m}",
                                    f"{n_reimp} con el cartel viejo: primero los que dicen menos de lo que cobra la caja")
        n_dud = len(zafiro.dudosas_vigentes(sum(todas, []), hoy()))
        if n_dud and _sesion_de_omar():  # los dudosos los confirma solo Omar (Edu, 30/12/2026)
            salida["dudosos"] = (f"Dudosos a confirmar · {cruce:%d/%m}", f"{n_dud} para elegir: Excel o Zafiro")
    return salida


def _vencen_info(del_word: list[Oferta], del_excel: list[Oferta]) -> date | None:
    """La fecha de vencimiento más reciente de la semana (la del botón), o None si no hay."""
    return max(_vencen_por_fecha(del_word, del_excel, hoy()), default=None)


def _vencen(del_word: list[Oferta], del_excel: list[Oferta]) -> None:
    """⏰ Carteles que vencen (Edu, 14/12/2026): las mismas vistas que Ofertas Perfu/Salón (por rubro, marca, %,
    2x1, vista general y uno por uno) con los carteles de esa fecha, para ir tildando los que se retiran.
    Cada vencimiento tiene su botón activo una semana desde que vence."""
    dia = hoy()
    por_fecha = _vencen_por_fecha(del_word, del_excel, dia)
    if not por_fecha:
        st.info("No hay carteles que venzan hoy ni que hayan vencido en la última semana.")
        return
    fechas = sorted(por_fecha, reverse=True)
    fecha = fechas[0]
    if len(fechas) > 1:
        fecha = st.segmented_control("Fecha de vencimiento", fechas, default=fechas[0], key="vencen_fecha",
                                     format_func=lambda f: _etiqueta_vencen(f, dia)) or fechas[0]
    with _caja(f"⏰ {_etiqueta_vencen(fecha, dia)} ({len(por_fecha[fecha])})"):
        buscar = ""  # Edu, 19/12/2026: se sacó "Buscar por nombre"
        _elegir_uno_por_uno("vencen", por_fecha[fecha], carteles.GRUPOS_MES, FILTROS_MES, {}, buscar.strip(), fecha)


@st.cache_data(show_spinner="Armando los carteles…")
def _archivos(fuente: str, mt: float, dia: date, filtros: tuple[tuple[str, tuple[str, ...]], ...],
              buscar: str, precios: tuple[tuple[str, float], ...] = ()) -> tuple:
    """Los dos archivos (con $ y solo %) de los Descuentos comerciales OTC ("mes") o de las acciones
    de proveedores ("prov"), con lo elegido."""
    if fuente == "dosx1":
        lista = carteles.con_precios_cargados([o for o in listas()[1] if carteles.va_en_2x1(o)], dict(precios))
        definicion = carteles.GRUPOS_2X1
    elif fuente == "mes":
        lista = carteles.con_precios_cargados([o for o in _del_excel(_mtime(ofertas.ARCHIVO), mt, dia)
                                               if o.origen == "mes"], dict(precios))
        definicion = carteles.GRUPOS_MES
    else:
        # Con los precios regulares que cargó el equipo (temporales) o que validó Omar (5/12/2026).
        lista = carteles.con_precios_cargados(_de_proveedores(mt, dia), dict(precios))
        definicion = carteles.GRUPOS_PROVEEDORES
    if fuente != "dosx1":  # los 2x1 van solo en su botón (Omar, 5/12/2026)
        lista = [o for o in lista if not carteles.va_en_2x1(o)]
        # Omar, 11/12/2026: los artículos con código y sin precio no van en Perfu/Salón ni en Proveedores:
        # están en 💲 Productos sin precio (ahí se escribe el precio y vuelven a estos botones).
        lista = [o for o in lista if not (o.codigo and o.precio is None and o.precio_oferta is None)]
    con, sin = carteles.carteles_del_mes(lista, dia, buscar=buscar, filtros={c: list(g) for c, g in filtros},
                                         grupos_def=definicion)
    return (len(con), carteles.generar(con) if con else None, len(sin), carteles.generar(sin) if sin else None,
            [carteles.clave_cartel(c) for c in con], [carteles.clave_cartel(c) for c in sin],
            carteles.html(con) if con else "", carteles.html(sin) if sin else "",
            carteles.pdf(con) if con else None, carteles.pdf(sin) if sin else None)


def _nombre_eleccion(grupos: list[str], buscar: str) -> str:
    partes = grupos[:3] + ([buscar.strip()] if buscar.strip() else [])
    texto = " ".join(partes).replace("/", "-")[:40]
    return f"({texto}) " if texto else ""


# Íconos de cada rubro de los Descuentos comerciales OTC (pedido de Edu, 2/12/2026). Se busca por palabra.
ICONOS_RUBRO = [("pañal", "👶"), ("leche", "🍼"), ("aliment", "🥣"), ("nutric", "🥣"), ("bebe", "🧸"), ("niño", "🧸"),
                ("capilar", "💇"), ("colora", "🎨"), ("hogar", "🏠"), ("intim", "🌸"), ("dental", "🦷"),
                ("dermo", "🧴"), ("desodor", "🌬️"), ("filo", "🪒"), ("depil", "🪒"), ("jabon", "🧼"),
                ("auxilio", "🩹"), ("primeros", "🩹"), ("femenin", "🌷"), ("solar", "☀️"), ("perfum", "💐"),
                # Rubros de Ofertas Proveedores/Laboratorio (5/12/2026)
                ("labio", "💄"), ("uñas", "💅"), ("ojos", "👁️"), ("rostro", "🎨"), ("limpieza", "💧"),
                ("facial", "🧴"), ("corporal", "🧴"), ("fragan", "💐"), ("accesorio", "🪞"), ("repelen", "🦟"),
                # Rubros de venta libre deducidos por nombre (Edu, 30/12/2026)
                ("analges", "💊"), ("vitamin", "🍊"), ("gripe", "🤧"), ("piel", "🩹"), ("digestiv", "🥛"), ("antialerg", "🌼"),
                ("bucal", "🦷"), ("femenin", "🌷"), ("test", "🧪"), ("leches", "🍼"), ("marcas", "🏷️"),
                ("otros", "📦")]
# Omar, 5/12/2026: en Ofertas Perfu/Salón se sacó "Por proveedor o laboratorio" (queda en Acciones de proveedores).
DOS_X_UNO = "2x1"
FILTROS_2X1 = [("Proveedor o laboratorio", "🏭 Por laboratorio")]
FILTROS_MES = [("Rubro (leches, pañales, capilares…)", "🗂️ Por rubro"), ("Marca", "🏷️ Por marca"),
               ("% de descuento", "％ Por descuento")]
# Omar, 5/12/2026: mismos nombres y mismo orden que en Perfu/Salón (el laboratorio va donde allá está el rubro).
FILTROS_PROVEEDORES = [("Rubro", "🗂️ Por rubro"), ("Proveedor o laboratorio", "🏭 Por laboratorio"), ("Marca o línea", "🏷️ Por marca"),
                       ("% de descuento", "％ Por descuento"), ("Cómo se aplica (Sistema o Valida)", "🔑 Sistema o Valida")]


def _ordenar_grupos(criterio: str, grupos) -> list[str]:
    """Por nombre; los % siempre de mayor a menor (Omar, 5/12/2026), con "Sin %" al final."""
    if not criterio.startswith("% de descuento"):
        return sorted(grupos, key=lambda g: (g == "Otros", g))  # "Otros", al final (Omar, 5/12/2026)

    def pct(g: str) -> float:
        try:
            return -float(g.rstrip("%").replace(",", "."))
        except ValueError:
            return float("inf")
    return sorted(grupos, key=lambda g: (pct(g), g))


def _icono_rubro(rubro: str) -> str:
    r = ofertas.normalizar(rubro)
    for palabra, icono in ICONOS_RUBRO:
        if ofertas.normalizar(palabra) in r:
            return icono
    return "🛍️"


def _limpiar_busqueda(k_buscar: str, lugar: str) -> None:
    """🧹 Limpiar búsqueda (Edu, 15/12/2026): borra lo escrito y esconde el último escaneado de esa sección (sigue en
    la lista para imprimir; un escaneo nuevo lo vuelve a mostrar)."""
    st.session_state[k_buscar] = ""
    st.session_state[f"{lugar}_oculta_en"] = _cuantos()


def _boton_limpiar_busqueda(k_buscar: str, lugar: str) -> None:
    if st.session_state.get(k_buscar) or (_tanda() and st.session_state.get(f"{lugar}_oculta_en") != _cuantos()):
        st.markdown(f"<style>.st-key-{lugar}_limpiar_busqueda button {{ min-height: 2rem; padding: .1rem .8rem; width: auto;"
                    " border: 2px solid #8B5A9E88; background-color: #fff; }}"
                    f".st-key-{lugar}_limpiar_busqueda button p {{ font-size:1rem !important; font-weight: 700; color: #4A2060 !important; }}</style>",
                    unsafe_allow_html=True)
        st.button("🧹 Limpiar", key=f"{lugar}_limpiar_busqueda", on_click=_limpiar_busqueda, args=(k_buscar, lugar))


def _poner_busqueda(clave: str, texto: str) -> None:
    st.session_state[clave] = texto


def _del_mes(del_excel: list[Oferta]) -> None:
    """🖨️ Descuentos comerciales OTC: todos los carteles de una, en dos archivos (Omar, 1/12/2026):
    los que tienen importe en $ y aparte los que son solo % (toda la línea, todas las referencias).
    2/12/2026 (pedido de Edu): arriba Buscar por nombre (con sugerencias si está mal escrito) y abajo un
    desplegable por rubro, marca, proveedor y %, con botones e íconos, que no estiran la página."""
    dia = hoy()
    lista = [o for o in del_excel if o.origen == "mes" and o.vigencia(dia) == "vigente"]  # los 2x1, en su botón de "Ver por"
    if not lista:
        return
    p = carteles.periodo(lista)
    titulo = f"🛍️ {carteles.NOMBRE_MES}" + (f" (del {carteles.dia_mes(p[0])} al {carteles.dia_mes(p[1])})" if p else "")
    _imprimir_por_grupo("mes", lista, titulo, carteles.NOMBRE_MES, carteles.GRUPOS_MES, FILTROS_MES,
                        _mtime(ofertas.ARCHIVO_MES), "Ej. leche, nutrilon, shampoo")


FILTROS_OTC = [("Rubro", "🗂️ Por rubro"), ("Proveedor o laboratorio", "🏭 Por laboratorio"),
               ("% de descuento", "％ Por descuento")]


def _otc(del_excel: list[Oferta]) -> None:
    """💊 Ofertas OTC (Edu, 17/12/2026): las del Excel de comercial (consultas/Ofertas_OTC_completo.xlsx), vigentes,
    con las mismas vistas que las demás: por rubro, laboratorio o %, vista general, elegir uno por uno e imprimir."""
    dia = hoy()
    lista = [o for o in del_excel if not o.origen and o.vigencia(dia) == "vigente"]
    if not lista:
        with _caja("💊 Ofertas OTC"):
            st.info("No hay ofertas OTC vigentes cargadas.")
        return
    p = carteles.periodo(lista)
    titulo = f"💊 Ofertas OTC ({len(lista)})" + (f" · del {carteles.dia_mes(p[0])} al {carteles.dia_mes(p[1])}" if p else "")
    _imprimir_por_grupo("otc", lista, titulo, "Ofertas OTC", carteles.GRUPOS_OTC, FILTROS_OTC,
                        _mtime(ofertas.ARCHIVO), "Ej. tafirol, ibuprofeno, vitamina",
                        "Salen de la lista de ofertas OTC de comercial. Las de Vale Salud se validan en Zafiro con los "
                        "fidelizados de Mi Esquina.")


def _dosx1(del_excel: list[Oferta]) -> None:
    """2️⃣ Todos los 2x1 juntos (Omar, 5/12/2026): de la lista de la quincena, del mes y de proveedores.
    No aparecen en los otros botones."""
    dia = hoy()
    lista = [o for o in del_excel if carteles.va_en_2x1(o) and o.vigencia(dia) == "vigente"]
    if not lista:
        return
    _imprimir_por_grupo("dosx1", lista, "2️⃣ 2x1", "2x1", carteles.GRUPOS_2X1, FILTROS_2X1,
                        _mtime(ofertas.ARCHIVO), "Ej. tafirol, geniol",
                        "Los que dicen \"2x1 / 50%\" no están acá: salen como -50% en sus secciones. "
                        "Si a un 2x1 le falta el precio regular, no sale hasta que se cargue en ✏️.",
                        extra=lambda: _cargar_precio_laboratorio([o for o in lista if o.precio is None]))


def _de_proveedores_seccion(del_excel: list[Oferta]) -> None:
    """🧴 Acciones de proveedores del mes (Omar, 1/12/2026), con los mismos filtros que los Descuentos OTC."""
    lista = [o for o in del_excel if o.origen == "proveedores"]  # los 2x1, en su botón de "Ver por"
    if not lista:
        return
    _imprimir_por_grupo("prov", lista, f"💄💅 {proveedores.NOMBRE} ({len({o.laboratorio for o in lista})} proveedores)",
                        proveedores.NOMBRE, carteles.GRUPOS_PROVEEDORES, FILTROS_PROVEEDORES,
                        _mtime(proveedores.ARCHIVO), "Ej. cerave, solar, effaclar",
                        "El Excel de proveedores no trae precios: los carteles salen con el % y el código. "
                        "Para que salgan con precio, tocá ✏️ Cargar o editar precio.",
                        extra=lambda: _cargar_precio_laboratorio(lista))


ESTILO_BOTONES_GRUPO = """<style>
[class*="_g_"][class*="_imprimir_fila"] [data-testid="stCheckbox"] { background: #fff; border: 1px solid #C9B8EE; border-radius: .5rem;
  padding: .1rem .6rem; min-height: 2.3rem; align-items: center; }
[class*="_g_"][class*="_imprimir_fila"] [data-testid="stCheckbox"] p { font-size: 1rem; font-weight: 700; color: #4C2F96; }
/* Edu, 30/12/2026: los botones de imprimir de cada rubro van en el mismo renglón que el desplegable, a la derecha, en color suave. */
[class*="_g_"][class*="_imprimir_fila"] { height: 0 !important; overflow: visible !important; position: relative; z-index: 5;
  justify-content: flex-end !important; padding-right: 3.2rem; margin: -.7rem 0 -1rem 0 !important; pointer-events: none; }
[class*="_g_"][class*="_imprimir_fila"] > * { pointer-events: auto; transform: translateY(2.4rem); }
[class*="_g_"][class*="_imprimir_fila"] button { background: #EDE7F6 !important; color: #4C2F96 !important;
  border: 1px solid #C9B8EE !important; min-height: 2.3rem; padding: .1rem .7rem; font-size: 1rem; font-weight: 700; }
/* Celular (Edu, 30/12/2026): el nombre del rubro primero y sus botones justo debajo, pegados; en PC van sobre el renglón. */
[data-testid="stLayoutWrapper"]:has(> [class*="_g_"][class*="_imprimir_movil"]) { display: none !important; }
@media (max-width: 640px) {
  [data-testid="stLayoutWrapper"]:has(> [class*="_g_"][class*="_imprimir_fila"]) { display: none !important; }
  [data-testid="stLayoutWrapper"]:has(> [class*="_g_"][class*="_imprimir_movil"]) { display: block !important; }
  [class*="_g_"][class*="_imprimir_movil"] { display: flex !important; flex-wrap: wrap; gap: .4rem; margin: -.5rem 0 .9rem 0 !important; }
  [class*="_g_"][class*="_imprimir_movil"] button { background: #EDE7F6 !important; color: #4C2F96 !important;
    border: 1px solid #C9B8EE !important; min-height: 2.5rem; padding: .1rem .7rem; font-size: 1rem; font-weight: 700; }
  [class*="_g_"][class*="_imprimir_movil"] [data-testid="stCheckbox"] { background: #fff; border: 1px solid #C9B8EE;
    border-radius: .5rem; padding: .1rem .6rem; min-height: 2.5rem; align-items: center; }
  [class*="_g_"][class*="_imprimir_movil"] [data-testid="stCheckbox"] p { font-size: 1rem; font-weight: 700; color: #4C2F96; }
}
</style>"""


def _botones_imprimir(clave: str, lista: list, titulo: str, dia: date, todos: bool = False, tilde: tuple | None = None,
                      movil: bool = False) -> None:
    """🖨️ Imprimir de un grupo, o de todos (Edu, 30/12/2026): Térmica, A4 y PDF siempre a la vista, sin abrir ni tildar nada.
    Los archivos se arman recién al tocar el botón (no al abrir la pantalla). "Todos" va en rojo y arriba; el de cada grupo
    va a la derecha de su desplegable, en color suave."""
    if not lista:
        return
    anotar = [(*carteles.clave_cartel(c), 1) for c in lista]
    n = len(lista)
    sufijo = "m" if movil else ""  # la fila del celular repite los botones con otras claves
    with st.container(horizontal=True, key=f"{clave}_imprimir_{'movil' if movil else 'fila'}"):
        if tilde:  # Edu, 30/12/2026: un tilde en el renglón del rubro que tilda todo el rubro, sin abrirlo
            k_t, k_set, ids, marcado = tilde
            k_w = k_t.removesuffix("_todos") + "_m_todos" if movil else k_t
            st.session_state[k_w] = marcado
            st.checkbox("Tildar", key=k_w, on_change=_tildar_todos, args=(k_w, k_set, ids, k_t.removesuffix("_todos")))
        st.button(f"🖨️ {titulo} ({n}): Térmica" if todos else "🖨️ Térmica", key=f"{clave}_termica{sufijo}",
                  type="primary" if todos else "secondary",
                  on_click=_pedir_impresion, args=(clave, lambda: carteles.html(lista), anotar))
        st.button("A4", key=f"{clave}_a4{sufijo}", on_click=_pedir_impresion,
                  args=(clave, lambda: carteles.html_a4(lista, 3), anotar))
        st.download_button("PDF", lambda: carteles.pdf(lista), mime="application/pdf",
                           file_name=f"Carteles {dia:%d-%m} {n}.pdf", key=f"{clave}_pdf{sufijo}",
                           on_click=_anotar_impresos, args=(anotar,))
    if not movil:  # el lanzador va fuera de la fila (que en el celular está oculta) y una sola vez
        _lanzar_impresion(clave)


def _aviso_pendientes_manual(lista: list[Oferta], dia: date, definicion: dict) -> None:
    """Manual de Comercial (31/12/2026): las ofertas sin fecha de inicio o sin precio regular NO se imprimen y no se
    inventan: se avisa cuáles son para pedirlas a Comercial."""
    pend: list = []
    carteles.carteles_del_mes(lista, dia, buscar="", filtros={}, grupos_def=definicion, pendientes=pend)
    if not pend:
        return
    with st.expander(f"⚠️ {len(pend)} cartel(es) no se imprimen: faltan datos que pide el manual de Comercial"):
        st.caption("No se arman con datos inventados. Pedile a Comercial la fecha o el precio que falta.")
        for linea in carteles.motivos_pendientes(pend)[:40]:
            st.markdown(f"- {linea}")


def _elegir_uno_por_uno(fuente: str, lista: list[Oferta], definicion: dict, filtros_def: list[tuple[str, str]],
                        filtros: dict, buscar: str, dia: date, con_todos: bool = True) -> None:
    """☑️ Cada grupo (rubro o proveedor) se despliega con sus artículos y se tildan los que se quieren
    imprimir o pasar a PDF (pedido de Omar, 5/12/2026). Respeta lo elegido arriba y lo buscado."""
    # ✏️ solo en los que no traen precio en el Excel (Omar, 5/12/2026); sigue si ya tienen uno temporal, para corregirlo.
    lista = carteles.con_precios_cargados(lista, dict(_precios_cargados()))
    # Omar, 11/12/2026: los que ya tienen precio (del Excel o cargado) llevan ✏️ escondido en un desplegable.
    con_precio_propio = {ofertas.solo_digitos(o.codigo).lstrip("0") for o in lista
                         if o.codigo and (o.precio is not None or o.precio_oferta is not None)}
    sin_precio = 0
    if fuente not in ("dosx1", "vencen"):  # los sin precio están en 💲 Productos sin precio (Omar, 11/12/2026)
        antes = len(lista)
        lista = [o for o in lista if not (o.codigo and o.precio is None and o.precio_oferta is None)]
        sin_precio = antes - len(lista)
    etiquetas = dict(filtros_def)
    # "🔑 Sistema o Valida" lo ve solo Omar (pedido de Omar, 5/12/2026).
    if not _es_omar():
        etiquetas.pop("Cómo se aplica (Sistema o Valida)", None)
    # Omar, 5/12/2026: "📦 Toda la línea" se sacó; en su lugar va "2️⃣ 2x1" con los 2x1 de esta sección,
    # que no aparecen en los otros grupos. Los de toda la línea vuelven a sus grupos de siempre.
    hay_2x1 = fuente != "dosx1" and any(carteles.va_en_2x1(o) for o in lista)
    if hay_2x1:
        etiquetas[DOS_X_UNO] = "2️⃣ 2x1"
    etiquetas[VISTA_GENERAL] = "📋 Vista general"  # todo de un vistazo, como la bandeja de Germán (Omar, 7/12/2026)
    if fuente in ("vencen", "rigen"):
        etiquetas[LISTA_SIMPLE] = "📃 Lista simple"  # Edu, 14/12/2026: solo los nombres, como Carteles a retirar
    if st.session_state.get(f"{fuente}_elegir_por") not in etiquetas:
        st.session_state.pop(f"{fuente}_elegir_por", None)
    # Edu, 19/12/2026: con una opción elegida, las demás se pliegan en un botón "Más opciones"; al elegir otra se
    # vuelven a plegar. El control sigue dibujado (solo se esconde), así conserva lo elegido.
    k_abierto = f"{fuente}_ver_abierto"
    abierto_ver = bool(st.session_state.get(k_abierto))
    with st.container(key=f"{fuente}_ver_caja"):
        criterio = st.segmented_control("Ver por", list(etiquetas), format_func=lambda c: etiquetas[c],
                                        key=f"{fuente}_elegir_por", default=filtros_def[0][0],
                                        on_change=lambda: st.session_state.update({k_abierto: False})) or filtros_def[0][0]
    if not abierto_ver:
        st.markdown(f"<style>.st-key-{fuente}_ver_caja {{ display: none !important; }}</style>", unsafe_allow_html=True)
        with st.container(horizontal=True, vertical_alignment="center", key=f"{fuente}_ver_resumen"):
            st.markdown(f"**Ver por:** {etiquetas.get(criterio, criterio)}")
            st.button("➕ Más opciones", key=f"{fuente}_ver_mas",
                      on_click=lambda: st.session_state.update({k_abierto: True}))
    # Edu, 19/12/2026: sin el título "Elegir uno por uno"; la ayuda va chica y discreta, debajo de "Ver por".
    with st.container(key=f"{fuente}_ayuda_chica"):
        _ayuda("Tocá un grupo: se despliega con sus artículos y tildás los que ya retiraste o querés imprimir. "
               "**Imprimir** los manda directo a la impresora; **PDF** es para el celular." if fuente == "vencen" else
               "Tocá un grupo: se despliega con sus artículos y tildás los que quieras. Salen de a 6 por corte. "
               "**Imprimir** los manda directo a la impresora; **PDF** es para el celular.")
    st.markdown("<style>[class*='_ayuda_chica'] { opacity: .9; font-size:1rem; margin: -.4rem 0 -.3rem; }"
                "[class*='_ayuda_chica'] p, [class*='_ayuda_chica'] summary { font-size:1rem !important; }</style>",
                unsafe_allow_html=True)
    if criterio == LISTA_SIMPLE:
        claves_buscar = ofertas.normalizar(buscar) if buscar else ""
        nombres = sorted({f"{o.producto} {o.presentacion}".strip() for o in lista
                          if not claves_buscar or claves_buscar in ofertas.normalizar(f"{o.producto} {o.presentacion}")})
        st.markdown(f"**📃 {len(nombres)} carteles**")
        _lista_simple(nombres)
        return
    if criterio == VISTA_GENERAL:
        _vista_general(lista, definicion, filtros_def[0][0], filtros, buscar, dia)
        return
    definicion = {**definicion, DOS_X_UNO: carteles.GRUPOS_2X1["Proveedor o laboratorio"]}
    if fuente != "dosx1":
        lista = [o for o in lista if carteles.va_en_2x1(o) == (criterio == DOS_X_UNO)]
    if criterio == DOS_X_UNO and not any(not carteles.por_que_no(o) for o in lista):
        st.info("Los 2x1 de esta sección todavía no tienen precio regular: cargalo en ✏️ Cargar o editar precio, "
                "más abajo, y aparecen acá.")
    clave = definicion[criterio]
    if fuente != "vencen":
        _aviso_pendientes_manual(lista, dia, definicion)
    grupos = _ordenar_grupos(criterio, {clave(o) for o in lista if o.vigencia(dia) == "vigente"})
    if filtros.get(criterio):
        grupos = [g for g in grupos if g in filtros[criterio]]
    elegidos: list = []
    # Imprimir / PDF / Destildar van ARRIBA, debajo de "Ver por" (Edu, 15/12/2026); se llenan al final, cuando ya
    # se sabe cuáles están tildados.
    zona_imprimir = st.container(key=f"{fuente}_zona_imprimir")
    zona_todos = st.container(key=f"{fuente}_zona_todos")  # "Imprimir todos", al principio (Edu, 30/12/2026)
    todos_los_carteles: list = []
    con_botones = fuente != "vencen"  # los que vencen son para retirar, no para imprimir
    if con_botones:
        st.markdown(ESTILO_BOTONES_GRUPO, unsafe_allow_html=True)
    ronda = f"{st.session_state.setdefault(f'{fuente}_ronda_elegir', 0)}_{criterio[:6]}"
    # Lo tildado se guarda aparte: así no se pierde al cerrar un grupo (sus casillas dejan de dibujarse).
    tildados = st.session_state.setdefault(f"{fuente}_tildados_{ronda}", set())
    por_codigo = {ofertas.solo_digitos(o.codigo).lstrip("0"): o for o in lista if o.codigo}
    k_ab = f"{fuente}_lapiz_abierto"
    for g in grupos:
        f = {**filtros, criterio: [g]}
        con, sin = carteles.carteles_del_mes(lista, dia, buscar=buscar, filtros=f, grupos_def=definicion)
        # Los de "toda la línea" (sin código) van al final del grupo (Omar, 5/12/2026).
        todos = sorted(con + sin, key=lambda c: not c.linea2.isdigit())
        if not todos:
            continue
        ids = [_id_cartel(c) for c in todos]
        elegidos += [c for c, cid in zip(todos, ids) if cid in tildados]
        listos = list(todos)
        todos_los_carteles += listos
        k_todos = f"{fuente}_el_{ronda}_{g}_todos"
        n_tild = sum(cid in tildados for cid in ids)
        if con_botones:
            _botones_imprimir(f"{fuente}_g_{ronda}_{g}", listos, g, dia,
                              tilde=(k_todos, f"{fuente}_tildados_{ronda}", ids, n_tild == len(ids)))
        icono = _icono_rubro(g) + " " if criterio.startswith("Rubro") else ""
        # El título del desplegable no cambia al tildar: si cambiara, Streamlit lo arma de nuevo y en el
        # celular se cerraba y dejaba de responder (Omar, 5/12/2026). Se dibuja por dentro solo si está abierto.
        # Uno abierto por vez: al abrir otro, el anterior se cierra solo (Omar, 5/12/2026). Lo tildado no se pierde.
        k_g = f"{fuente}_grupo_{ronda}_{g}"
        caja = st.expander(f"{icono}{g} ({len(todos)})", key=k_g, on_change=_uno_por_vez,
                           args=(k_g, f"{fuente}_grupo_{ronda}_"))
        tilde_g = (k_todos, f"{fuente}_tildados_{ronda}", ids, n_tild == len(ids))
        if not caja.open:
            if con_botones:  # celular: el nombre primero y los botones justo debajo (en PC van sobre el renglón)
                _botones_imprimir(f"{fuente}_g_{ronda}_{g}", listos, g, dia, tilde=tilde_g, movil=True)
            continue
        with caja:
            if con_botones:
                _botones_imprimir(f"{fuente}_g_{ronda}_{g}", listos, g, dia, tilde=tilde_g, movil=True)
            # Las fotos del grupo se piden juntas y se esperan un poco, así se ven la primera vez (Omar, 5/12/2026).
            if st.session_state.get("_precios_con_fotos", True):
                miniaturas.esperar_fotos([c.linea2 for c in todos if c.linea2.isdigit()])
            n = sum(cid in tildados for cid in ids)
            if n:
                st.caption(f"☑️ {n} tildado(s) en este grupo")
            if not con_botones:  # con botones, el tilde del rubro está en su renglón
                st.checkbox("Tildar todos", value=n == len(ids), key=k_todos, on_change=_tildar_todos,
                            args=(k_todos, f"{fuente}_tildados_{ronda}", ids))
            for i, (c, cid) in enumerate(zip(todos, ids)):
                precio = (f"PRECIO REGULAR {carteles.plata(c.regular)} · " if c.regular is not None else "")
                oferta = (f"{carteles.plata(c.oferta)}" if c.oferta is not None else "solo %")
                pct = f"{round(c.descuento * 100)}%DTO " if c.descuento else (c.texto_oferta or "")
                # Edu, 14/12/2026: el código ya está abajo para copiar, así que no va en el renglón del nombre;
                # en su lugar, la vigencia de la oferta debajo del precio.
                abajo = "" if c.linea2.isdigit() else " · 📦 " + (c.linea2 or c.leyenda or "TODA LA LÍNEA")
                sal = f" · 📌 Saliente {c.saliente()}" if c.saliente() else ""
                texto = f"{_neg(c.nombre)}{abajo}  \n{precio}{pct}{oferta}{sal}{_vigencia_md(c)}".replace("$", "\\$")
                o = por_codigo.get(c.linea2.lstrip("0")) if c.linea2.isdigit() else None
                k_c = f"{fuente}_el_{ronda}_{g}_{i}"
                # Foto en miniatura al lado (Omar, 5/12/2026), solo por el código exacto. Fila que no se parte en el celular.
                with st.container(key=f"fila_precios_{fuente}_{re.sub(r'[^a-zA-Z0-9]+', '_', g)}_{i}"):
                    c_foto, c_tilde = st.columns([1, 6], vertical_alignment="center")
                    c_lapiz = c_tilde  # el ✏️ va abajo del nombre: así el nombre entra entero en el celular
                    _miniatura(c_foto, c.linea2 if c.linea2.isdigit() else "")
                    c_tilde.checkbox(texto, value=cid in tildados, key=k_c, on_change=_tildar,
                                     args=(k_c, f"{fuente}_tildados_{ronda}", cid))
                    if o is None:
                        continue
                    _copiar_codigos(c_tilde, o, f"{fuente}_{g}_{i}")
                    mostrar_codigo_zafiro(o.laboratorio, c.nombre, f"{fuente}_{g}_{i}", c_tilde)
                    if fuente == "vencen":
                        continue  # para retirar no se edita el precio
                    abierto = st.session_state.get(k_ab) == o.codigo
                    if c.linea2.lstrip("0") not in con_precio_propio:
                        # Sin precio en el Excel: ✏️ a la vista (Omar, 5/12/2026).
                        c_lapiz.button("✖️ Cerrar" if abierto else "✏️ Cargar o editar precio",
                                       key=f"{fuente}_lapiz_{g}_{i}",
                                       on_click=_abrir_lapiz, args=(k_ab, None if abierto else o.codigo))
                    else:
                        # Ya tiene precio: la opción queda escondida en un desplegable chico (Omar, 5/12/2026).
                        with c_lapiz.popover("⋯", type="tertiary"):
                            st.button("✏️ Editar precio", key=f"{fuente}_editar_{g}_{i}",
                                      on_click=_abrir_lapiz, args=(k_ab, o.codigo))
                if abierto:  # solo el que se tocó dibuja el precio (si no, la lista se pone lenta)
                    with st.container(border=True):
                        _editar_precio_laboratorio(o, f"{g}_{i}", k_ab)
    if con_botones and todos_los_carteles:
        with zona_todos:
            if con_todos:
                _botones_imprimir(f"{fuente}_todos_{ronda}", todos_los_carteles, "Imprimir todos", dia, todos=True)
            notas = []
            if sin_precio:
                notas.append(f"{sin_precio} sin precio regular (no se imprimen: están en 💲 Productos sin precio)")
            juntos = len({id(o) for o in lista}) - len(todos_los_carteles)
            if juntos > 0 and not buscar and not any(filtros.values()):
                notas.append(f"{juntos} repetidos (mismo producto y precio) que salen en un solo cartel")
            if notas:
                st.caption("ℹ️ " + " · ".join(notas) + ".")
    if not elegidos:
        if con_botones and todos_los_carteles:
            with zona_imprimir:
                st.caption("☑️ Tildá rubros o productos y acá arriba aparece **Imprimir tildados**.")
        return
    anotar = [(*carteles.clave_cartel(c), 1) for c in elegidos]
    with zona_imprimir:
        c1, c1c, c2, c3 = st.columns([2, 2, 2, 1])
        k_imp = f"{fuente}_imprimir_elegidos"
        c1.button(f"Imprimir tildados ({len(elegidos)}): Térmica", key=k_imp, type="primary", use_container_width=True,
                  on_click=_pedir_impresion, args=(k_imp, carteles.html(elegidos), anotar))
        c1c.button(f"A4 tildados ({len(elegidos)})", key=f"{k_imp}_a4c", use_container_width=True,
                   on_click=_pedir_impresion, args=(k_imp, carteles.html_a4(elegidos, 3), anotar))
        c2.download_button(f"PDF tildados ({len(elegidos)})", carteles.pdf(elegidos), mime="application/pdf",
                           file_name=f"Carteles elegidos {dia:%d-%m}.pdf", use_container_width=True,
                           key=f"{fuente}_pdf_elegidos", on_click=_anotar_impresos, args=(anotar,))
        c3.button("🧹 Destildar", key=f"{fuente}_destildar", use_container_width=True,
                  on_click=_destildar, args=(fuente,))
        _lanzar_impresion(k_imp)


VISTA_GENERAL = "vista_general"
LISTA_SIMPLE = "lista_simple"
ESTILO_VISTA = """<style>
.vista-precios { font-size: 1.125rem; line-height: 1.35; }
.vista-precios .vp-grupo { font-weight: 800; font-size: 1.08rem; margin: .7rem 0 .2rem; padding: .2rem .5rem;
  border-left: 6px solid #7A5AC8; border-radius: 6px; background: #F3EEFC; color: #4C2F96; }
.vista-precios .vp-art { border-bottom: 1px solid #E5E7EB; padding: .28rem .5rem; overflow-wrap: anywhere; }
.vista-precios .vp-nom { font-weight: 700; }
.vista-precios .vp-det { color: #4B5563; font-size:1.125rem; }
.vista-precios .vp-pct { color: #C2185B; font-weight: 800; }
.vista-precios .vp-falta { color: #B45309; font-weight: 700; }
</style>"""


def _vista_general(lista: list[Oferta], definicion: dict, criterio: str, filtros: dict, buscar: str, dia: date) -> None:
    """📋 Vista general (pedido de Omar, 7/12/2026): todos los artículos de la sección en lista compacta, un renglón
    por artículo, agrupados como la primera opción de "Ver por" (rubro o proveedor), con su propio 🔎 buscador
    (vista_general.buscador, el mismo de toda la app). Es solo para mirar: para imprimir se elige otra opción."""
    import html as _html

    import pandas as pd

    import vista_general

    clave = definicion[criterio]
    vigentes = [o for o in lista if o.vigencia(dia) == "vigente"]
    grupos = _ordenar_grupos(criterio, {clave(o) for o in vigentes})
    if filtros.get(criterio):
        grupos = [g for g in grupos if g in filtros[criterio]]
    filas = []
    for g in grupos:
        f = {**filtros, criterio: [g]}
        con, sin = carteles.carteles_del_mes(lista, dia, buscar=buscar, filtros=f, grupos_def=definicion)
        for c in sorted(con + sin, key=lambda c: not c.linea2.isdigit()):
            precio = ""
            pct = (f"{round(c.descuento * 100)}%" if c.descuento else (c.texto_oferta or "")).strip()
            if c.formato == "A":
                pct = "2x1"
                precio = f"paga {carteles.plata(c.regular)} llevando 2" if c.regular is not None else ""
            elif c.regular is not None and c.oferta:
                precio = f"{carteles.plata(c.regular)} → {carteles.plata(c.oferta)}"
            elif c.regular is not None or c.oferta is not None:
                precio = carteles.plata(c.regular if c.regular is not None else c.oferta)
            filas.append({"grupo": g, "nombre": c.nombre, "pct": pct, "precio": precio,
                          "codigo": c.linea2 if c.linea2.isdigit() else "📦 toda la línea",
                          "hasta": (f"{c.desde:%d/%m} al {c.hasta:%d/%m}" if c.desde else f"hasta {c.hasta:%d/%m}")
                          if c.hasta and c.hasta.year < 2030 else ""})
    if not filas:
        st.info("No hay artículos con esa elección.")
        return
    tabla = pd.DataFrame(filas)
    st.markdown(f"**📋 Vista general: {len(tabla)} artículo(s)**", help="Todo de un vistazo, un renglón por artículo. "
                "Para imprimir, tocá otra opción de Ver por y tildá los que quieras.")
    tabla = vista_general.buscador(tabla, ["grupo", "nombre", "pct", "precio", "codigo"], f"precios_{criterio[:12]}",
                                   "aveno, 25%, 779...")
    html_filas = []
    for g, del_grupo in tabla.groupby("grupo", sort=False):
        icono = _icono_rubro(g) + " " if criterio.startswith("Rubro") else ""
        html_filas.append(f'<div class="vp-grupo">{icono}{_html.escape(g)} ({len(del_grupo)})</div>')
        for r in del_grupo.itertuples():
            falta = "" if r.precio else ' · <span class="vp-falta">solo %</span>'
            html_filas.append(f'<div class="vp-art"><span class="vp-nom">{_html.escape(r.nombre)}</span> · '
                              f'<span class="vp-pct">{_html.escape(r.pct)}</span><div class="vp-det">{_html.escape(r.codigo)}'
                              + (f" · {_html.escape(r.precio)}" if r.precio else "")
                              + (f" · 🗓️ {r.hasta}" if r.hasta else "") + f"{falta}</div></div>")
    if html_filas:
        st.markdown(ESTILO_VISTA + '<div class="vista-precios">' + "".join(html_filas) + "</div>", unsafe_allow_html=True)


def _lista_compacta(filas: list[dict], clave: str, ejemplo: str, vacio: str) -> None:
    """Lista de un renglón por ítem, agrupada, con el 🔎 buscador común (vista_general.buscador).
    Cada fila: {"grupo", "titulo", "detalle"}."""
    import html as _html

    import pandas as pd

    import vista_general

    if not filas:
        st.info(vacio)
        return
    tabla = pd.DataFrame(filas)
    st.caption(f"📋 {len(tabla)} en total")
    tabla = vista_general.buscador(tabla, ["grupo", "titulo", "detalle"], clave, ejemplo)
    partes = []
    for g, del_grupo in tabla.groupby("grupo", sort=False):
        partes.append(f'<div class="vp-grupo">{_html.escape(str(g))} ({len(del_grupo)})</div>')
        for r in del_grupo.itertuples():
            partes.append(f'<div class="vp-art"><span class="vp-nom">{_html.escape(str(r.titulo))}</span>'
                          f'<div class="vp-det">{_html.escape(str(r.detalle))}</div></div>')
    if partes:
        st.markdown(ESTILO_VISTA + '<div class="vista-precios">' + "".join(partes) + "</div>", unsafe_allow_html=True)


def _vg_impresos() -> list[dict]:
    """🖨️ Qué se imprimió, cuándo y cuántos (lo que está colgado en el salón)."""
    try:
        df = registro.leer_impresos()
    except Exception:
        return []
    filas = []
    for r in df.iloc[::-1].itertuples():
        fecha = str(r.fecha or "")
        filas.append({"grupo": f"📅 {fecha[:10] or 'sin fecha'}", "titulo": f"{r.nombre or r.codigo} · {r.cantidad or 1} cartel(es)",
                      "detalle": " · ".join(x for x in (str(r.codigo or ""), fecha[11:16], f"👤 {r.usuario}" if r.usuario else "") if x)})
    return filas


def _vg_por_vencer(del_word: list[Oferta], del_excel: list[Oferta], dias: int = 7) -> list[dict]:
    """⏳ Ofertas que vencen en los próximos 7 días."""
    dia, vistos, filas = hoy(), set(), []
    for o in sorted(del_word + del_excel, key=lambda o: (o.hasta or date.max, o.producto)):
        if not o.hasta or o.vigencia(dia) != "vigente" or (o.hasta - dia).days > dias:
            continue
        k = (ofertas.solo_digitos(o.codigo).lstrip("0") or o.producto, o.hasta)
        if k in vistos:
            continue
        vistos.add(k)
        faltan = (o.hasta - dia).days
        filas.append({"grupo": f"⏳ Vence el {o.hasta:%d/%m}" + (" (hoy)" if faltan == 0 else f" (en {faltan} día(s))"),
                      "titulo": f"{o.producto} {o.presentacion}".strip() + f" · {o.texto_oferta()}",
                      "detalle": " · ".join(x for x in (o.codigo or "📦 toda la línea", o.laboratorio) if x)})
    return filas


def _vg_faltan_precio(del_word: list[Oferta], del_excel: list[Oferta]) -> list[dict]:
    """💸 Artículos con oferta y código, sin precio regular cargado (ni en el Excel ni temporal ni aprobado)."""
    dia, vistos, filas = hoy(), set(), []
    lista = carteles.con_precios_cargados(del_word + del_excel, dict(_precios_cargados()))
    for o in sorted(lista, key=lambda o: (o.laboratorio or "", o.producto)):
        c = ofertas.solo_digitos(o.codigo).lstrip("0")
        if not c or c in vistos or o.vigencia(dia) != "vigente" or o.precio is not None or o.precio_oferta is not None:
            continue
        vistos.add(c)
        origen = proveedores.NOMBRE if o.origen == "proveedores" else carteles.NOMBRE_MES
        filas.append({"grupo": f"🏭 {o.laboratorio}" if o.laboratorio else f"🛍️ {origen}",
                      "titulo": f"{o.producto} {o.presentacion}".strip() + f" · {o.texto_oferta()}",
                      "detalle": o.codigo + (f" · hasta {o.hasta:%d/%m}" if o.hasta else "")})
    return filas


def _vg_descuentos() -> list[dict]:
    """🎟️ Cada laboratorio con su % (Ofertas Proveedores/Laboratorio) y su código para escanear."""
    from collections import defaultdict

    from lector import bonos

    dia, filas = hoy(), []
    try:
        lista = bonos.leer()
    except Exception:
        lista = []
    for b in lista:
        codigo = b.codigo if b.tiene_codigo else b.codigo.lower()
        filas.append({"grupo": "🎟️ Códigos para escanear el descuento", "titulo": b.laboratorio + (f" ({b.marcas})" if b.marcas else ""),
                      "detalle": codigo + (" · aplica descuento, el % se ve en Zafiro" if b.sin_porcentaje_cargado else "")})
    por_lab: dict[str, dict] = defaultdict(lambda: {"pct": set(), "n": 0, "hasta": set()})
    for o in _de_proveedores(_mtime(proveedores.ARCHIVO), dia):
        d = por_lab[o.laboratorio or "—"]
        d["n"] += 1
        if o.descuento:
            d["pct"].add(round(o.descuento * 100))
        if o.hasta:
            d["hasta"].add(o.hasta)
    for lab, d in sorted(por_lab.items()):
        pcts = sorted(d["pct"])
        rango = "sin %" if not pcts else f"{pcts[0]}%" if pcts[0] == pcts[-1] else f"{pcts[0]} a {pcts[-1]}%"
        filas.append({"grupo": f"💄💅 {proveedores.NOMBRE}", "titulo": f"{lab} · {rango}",
                      "detalle": f"{d['n']} artículo(s)" + (f" · hasta el {max(d['hasta']):%d/%m}" if d["hasta"] else "")})
    return filas


def _vg_borradores() -> list[dict]:
    """✏️ Borradores de precios: pendientes, temporales, aprobados y rechazados (solo Omar)."""
    nombres = {registro.BORRADOR: "📝 Pendientes", registro.TEMPORAL: "⏳ Temporales (ya se usan)",
               registro.APROBADO: "✅ Aprobados", registro.RECHAZADO: "❌ Rechazados"}
    filas = []
    for b in sorted(_borradores(), key=lambda b: list(nombres).index(b.get("estado")) if b.get("estado") in nombres else 9):
        precio = carteles.plata(float(b["precio"])) if str(b.get("precio") or "").strip() else "sin precio"
        filas.append({"grupo": nombres.get(b.get("estado"), b.get("estado") or "—"),
                      "titulo": f"{b.get('producto', '')} {b.get('presentacion', '')}".strip() + f" · {precio}",
                      "detalle": " · ".join(x for x in (b.get("codigo"), f"👤 {b.get('propuso')}" if b.get("propuso") else "",
                                                        str(b.get("fecha") or "")[:16]) if x)})
    return filas


def _vg_notas() -> list[dict]:
    """📝 Todas las notas para Omar, con quién las mandó (solo Omar)."""
    try:
        df = registro.leer_notas()
    except Exception:
        return []
    return [{"grupo": f"📅 {str(r.fecha or '')[:10] or 'sin fecha'}", "titulo": str(r.nota or ""),
             "detalle": f"👤 {r.usuario}" + (f" · {str(r.fecha)[11:16]}" if len(str(r.fecha or "")) > 11 else "")}
            for r in df.itertuples()]


def _vistas(del_word: list[Oferta], del_excel: list[Oferta]) -> None:
    """🗒️ Vistas generales de Gestión de Precios (pedido de Omar, 7/12/2026): cada una en lista compacta y con buscador.
    Borradores y Notas las ve solo Omar."""
    st.session_state["_panel_dibujado"] = True
    vistas = {"impresos": ("🖨️ Carteles impresos", _vg_impresos, "aveno, Johana, 05/12"),
              "vencer": ("⏳ Por vencer (7 días)", lambda: _vg_por_vencer(del_word, del_excel), "tafirol, 2x1"),
              "faltan": ("💸 Precios que faltan", lambda: _vg_faltan_precio(del_word, del_excel), "vichy, 779..."),
              "descuentos": ("🎟️ Descuentos por laboratorio", _vg_descuentos, "panalab, 25%")}
    if _es_omar():
        vistas["borradores"] = ("✏️ Borradores de precios", _vg_borradores, "pendientes, Johana")
        vistas["notas"] = ("📝 Notas para Omar", _vg_notas, "cartel, Yessi")
    st.markdown("### 🗒️ Vistas generales")
    if st.session_state.get("vista_precios") not in vistas:
        st.session_state["vista_precios"] = "impresos"
    elegida = st.segmented_control("Ver", list(vistas), key="vista_precios", format_func=lambda k: vistas[k][0],
                                   label_visibility="collapsed", width="stretch") or "impresos"
    titulo, armar, ejemplo = vistas[elegida]
    with st.spinner("Armando la lista…"):
        filas = armar()
    _lista_compacta(filas, f"precios_{elegida}", ejemplo, f"No hay nada en {titulo} por ahora.")


ESTILO_COPIAR = """<style>
[class*="st-key-copiar_"] { gap: .3rem !important; }
[class*="st-key-copiar_"] [data-testid="stCode"] pre { padding: .15rem .5rem !important; font-size:1rem !important;
  border-radius: .5rem; background: #F3EEFC !important; }
[class*="st-key-copiar_"] [data-testid="stCode"] pre code { font-size:1rem !important; }
</style>"""


def _manual_de(o: Oferta) -> dict | None:
    """El borrador de un artículo agregado a mano al que corresponde esta oferta (por su id "borrador-xxxx")."""
    if not str(o.id or "").startswith("borrador-"):
        return None
    ident = o.id.removeprefix("borrador-")
    return next((b for b in _borradores() if str(b.get("id")) == ident and "a mano" in str(b.get("nota", ""))), None)


def _id_zafiro_de(b: dict | None) -> str:
    """El ID (código interno de Zafiro) con el que se unificó un artículo a mano, si lo hay."""
    m = re.search(r"código (\S+) de Zafiro", str((b or {}).get("nota", "")))
    return zafiro.id_interno(m.group(1)) if m else ""


def _id_visible(o: Oferta) -> str:
    """El ID a mostrar: nunca "borrador-xxxx"; en los artículos a mano, el interno de Zafiro si está unificado."""
    if str(o.id or "").startswith("borrador-"):
        return _id_zafiro_de(_manual_de(o))
    return str(o.id or "").strip()


def _copiar_codigos(col, o: Oferta, k: str) -> None:
    """📋 Código de barras e ID a la vista: con un toque quedan copiados para pegarlos en Zafiro (Omar, 7/12/2026).
    Usa el "copiar con un toque" de toda la app (los recuadros de st.code, ver SCRIPT_COPIAR en app.py)."""
    st.markdown(ESTILO_COPIAR, unsafe_allow_html=True)
    datos = [("🔢", o.codigo)] + ([("🆔", _id_visible(o))] if _id_visible(o) else [])
    with col.container(horizontal=True, key=f"copiar_{re.sub(r'[^a-zA-Z0-9]+', '_', k)}", vertical_alignment="center"):
        for icono, valor in datos:
            st.markdown(icono)
            st.code(valor, language=None, width="content")


def _ayuda(texto: str) -> None:
    """❓ chico y discreto: los textos de ayuda van escondidos (regla de Omar, 4/12; reforzada el 5/12/2026)."""
    from textos_ayuda import ayuda_oculta as ayuda
    ayuda(texto)


_BONOS: list = []


def _bono_zafiro(laboratorio: str, nombre: str):
    """El bono del laboratorio (con su código para validar en Zafiro) o None."""
    if not _BONOS:
        _BONOS.extend(bonos.leer() or [None])
    return bonos.de_oferta([b for b in _BONOS if b], laboratorio, nombre)


def _linea_zafiro(laboratorio: str, nombre: str) -> str:
    """"🎟️ Código para validar en Zafiro" si la oferta es de un laboratorio con bono (Edu, 14/12/2026).
    Edu, 31/12/2026: el número va aparte (mostrar_codigo_zafiro) en un recuadro que se copia con un toque."""
    return bonos.linea_zafiro(_bono_zafiro(laboratorio, nombre)).replace("`", "")


def mostrar_codigo_zafiro(laboratorio: str, nombre: str, k: str, contenedor=None) -> None:
    """🎟️ Código para validar en Zafiro con el botón de copiar (solo el número), igual que el N° de serie."""
    b = _bono_zafiro(laboratorio, nombre)
    if not b:
        return
    st.markdown(ESTILO_COPIAR, unsafe_allow_html=True)
    destino = contenedor if contenedor is not None else st
    with destino.container(horizontal=True, key=f"zafiro_cod_{re.sub(r'[^a-zA-Z0-9]+', '_', k)}", vertical_alignment="center"):
        st.markdown(f"🎟️ Código para validar en Zafiro ({b.laboratorio})")
        st.code(str(b.codigo), language=None, width="content")


def _vigencia_md(c) -> str:
    """"🗓️ Vigencia: del 15/12 al 03/01" debajo del precio (Edu, 14/12/2026); nada si la oferta no tiene fin real."""
    if not c.hasta or c.hasta.year >= 2030:
        return ""
    texto = f"del {c.desde:%d/%m} al {c.hasta:%d/%m}" if c.desde else f"hasta el {c.hasta:%d/%m}"
    return f"  \n🗓️ Vigencia: {texto}"


def _id_cartel(c) -> str:
    codigo, nombre = carteles.clave_cartel(c)
    return f"{codigo}|{nombre}|{c.regular}|{c.oferta}|{c.descuento}"


def _tildar(k: str, k_set: str, cid: str) -> None:
    conjunto = st.session_state.setdefault(k_set, set())
    (conjunto.add if st.session_state.get(k) else conjunto.discard)(cid)


def _tildar_todos(k_todos: str, k_set: str, ids: list[str], base: str | None = None) -> None:
    conjunto = st.session_state.setdefault(k_set, set())
    for cid in ids:
        (conjunto.add if st.session_state.get(k_todos) else conjunto.discard)(cid)
    # Las casillas de cada artículo toman el valor nuevo
    base = base or k_todos.removesuffix("_todos")
    for k in [k for k in st.session_state if str(k).startswith(base + "_")]:
        if k != k_todos and not str(k).endswith("_todos"):
            del st.session_state[k]


def _destildar(fuente: str) -> None:
    k = f"{fuente}_ronda_elegir"
    st.session_state[k] = st.session_state.get(k, 0) + 1


def _guardar_precio_temporal(o: Oferta, precio: float, nombre: str) -> dict:
    """Graba el precio regular como temporal (Omar lo confirma después). Si la oferta era a precio fijo,
    se guarda el % que da ese precio fijo contra el regular nuevo."""
    descuento = o.descuento
    if not descuento and o.precio_oferta and precio and o.precio_oferta < precio:
        descuento = round(1 - o.precio_oferta / precio, 2)
    fila = registro.guardar_borrador({
        "propuso": nombre, "codigo": o.codigo, "producto": o.producto, "presentacion": o.presentacion,
        "laboratorio": o.laboratorio, "oferta": o.oferta or "Descuento",
        "descuento": f"{descuento:.2f}" if descuento else "", "precio": f"{float(precio):.2f}",
        "desde": o.desde.strftime("%d/%m/%Y") if o.desde else "",
        "hasta": o.hasta.strftime("%d/%m/%Y") if o.hasta else "",
        "nota": "Precio regular de acción de laboratorio."}, estado=registro.TEMPORAL)
    _olvidar_borradores()
    animacion.listo("Precio guardado")
    return fila


def _uno_por_vez(k: str, prefijo: str) -> None:
    """Al abrir un grupo, se cierran los demás de la misma lista (acordeón)."""
    if st.session_state.get(k):
        for otra in [c for c in st.session_state if isinstance(c, str) and c.startswith(prefijo) and c != k]:
            if st.session_state.get(otra) is True:
                st.session_state[otra] = False


CARGANDO_FOTO = """<div class="foto-cargando" title="Cargando foto"></div>
<style>.foto-cargando { width: 44px; height: 44px; border-radius: 10px; background: #f3eefc; position: relative; }
.foto-cargando::after { content: ""; position: absolute; inset: 11px; border-radius: 50%;
  border: 3px solid #d9cdf3; border-top-color: #7A5AC8; animation: girar-foto .8s linear infinite; }
@keyframes girar-foto { to { transform: rotate(360deg); } }</style>"""


def _miniatura(col, codigo: str) -> None:
    """La foto chiquita del artículo (la misma del Asistente), solo con el código de barras exacto.
    Mientras se busca, una ruedita de "cargando foto"; 💊 solo si no hay foto (Omar, 5/12/2026)."""
    foto, listo = None, True
    if codigo and st.session_state.get("_precios_con_fotos", True):
        foto, listo = miniaturas.foto_sin_esperar(codigo)
    if foto:
        col.image(foto, width=44)
    elif not listo:
        col.markdown(CARGANDO_FOTO, unsafe_allow_html=True)
    else:
        col.markdown(SIN_FOTO.replace("64px", "44px").replace("1.8rem", "1.3rem"), unsafe_allow_html=True)


ESTILO_FILAS = """<style>
/* "Ver por": el botón elegido, marcado con color (Omar, 5/12/2026). */
[class*="_elegir_por"] [data-testid="stBaseButton-segmented_controlActive"] { background: #7A5AC8 !important;
  border-color: #7A5AC8 !important; color: #fff !important; }
[class*="_elegir_por"] [data-testid="stBaseButton-segmented_controlActive"] p { color: #fff !important; font-weight: 800; }
[class*="st-key-fila_precios_"] [data-testid="stHorizontalBlock"] { flex-wrap: nowrap !important; gap: .4rem !important; }
[class*="st-key-fila_precios_"] [data-testid="stColumn"] { min-width: 0 !important; }
[class*="st-key-fila_precios_"] [data-testid="stColumn"]:first-child { flex: 0 0 48px !important; }
[class*="st-key-fila_precios_"] [data-testid="stCheckbox"] label,
[class*="st-key-fila_precios_"] [data-testid="stCheckbox"] p,
[class*="st-key-fila_precios_"] [data-testid="stCheckbox"] div { white-space: normal !important; overflow: visible !important;
  text-overflow: clip !important; }
</style>"""


def _abrir_lapiz(k: str, codigo: str | None) -> None:
    st.session_state[k] = codigo


def _editar_precio_laboratorio(o: Oferta, k: str, k_abierto: str = "prov_lapiz_abierto") -> None:
    """Lo de adentro del ✏️ Cargar o editar precio (Elegir uno por uno, Ofertas agrupadas)."""
    st.markdown(_neg(o.producto))
    _copiar_codigos(st, o, f"lapiz_{k}")
    manual = _manual_de(o)
    if manual:  # artículo agregado a mano (Edu, 11/12/2026): se puede corregir el nombre, la presentación y el ID
        nuevo_nombre = st.text_input("Nombre", o.producto, key=f"lab_pop_nom_{k}")
        nueva_pres = st.text_input("Presentación", o.presentacion, key=f"lab_pop_pres_{k}")
        nuevo_id = st.text_input("ID de Zafiro (código interno o de barras; unifica el artículo)",
                                 _id_zafiro_de(manual), key=f"lab_pop_id_{k}", placeholder="Ej. 148336")
    nombre = _nombre_activo()
    if not nombre and k.startswith("imp_"):
        # Desde el Asistente o Reportes (fuera de Gestión de Precios) no hay 👤 ¿Quién sos?: se elige acá.
        opciones, por_defecto = _quienes_del_perfil()
        if por_defecto is not None:  # ya inició sesión: se toma esa persona, sin preguntar (Edu, 12/12/2026)
            nombre = opciones[por_defecto]
            st.caption(f"👤 Lo carga: {nombre}")
        else:  # sin avatar elegido: se pide elegirlo antes (Edu, 12/12/2026: al poner la clave ya lo pide)
            nombre = ""
            st.caption("☝️ Elegí tu avatar al entrar para poder guardar.")
    precio = st.number_input("Precio regular $", 0.0, value=o.precio, step=100.0, format="%.2f",
                             key=f"lab_pop_precio_{k}", placeholder="Ej. 25000")
    if not nombre and not k.startswith("imp_"):
        st.caption("☝️ Tocá tu nombre arriba, en 👤 ¿Quién sos?")
    if st.button("💾 Guardar precio (temporal)", key=f"lab_pop_guardar_{k}", type="primary",
                 disabled=not (precio and nombre)):
        if manual:
            if nuevo_id.strip() and zafiro.ficha(nuevo_id) is None:
                st.error(f"El código {nuevo_id.strip()} no está en la lista de Zafiro.")
                return
            nota = "Artículo agregado a mano" + (f" · mismo artículo que el código {nuevo_id.strip()} de Zafiro"
                                                 if nuevo_id.strip() else "")
            fila = {**manual, "producto": nuevo_nombre.strip().upper() or o.producto, "presentacion": nueva_pres.strip(),
                    "precio": f"{float(precio):.2f}", "nota": nota, "propuso": nombre}
            if _es_omar():
                registro.guardar_aprobados([fila], nombre)
            else:
                registro.guardar_borrador(fila, registro.TEMPORAL)
            _olvidar_borradores()
        else:
            _guardar_precio_temporal(o, precio, nombre)
        st.session_state[k_abierto] = None
        _archivos.clear()
        st.toast(f"💾 {o.producto}: {carteles.plata(precio)}. Ya sale en el cartel; Omar lo confirma después.")
        st.rerun()


def _lleva_lapiz(o: Oferta, precio_a_mano: float | None = None) -> bool:
    """✏️ Cargar o editar precio (Omar, 5/12/2026): solo los artículos con código que no tienen precio
    regular (solo el %), y los que tienen un precio temporal todavía sin confirmar."""
    if not o.codigo:
        return False  # toda una línea o marca: un solo precio no sirve para todos
    # Omar, 11/12/2026: todos los precios se pueden editar (precio mal puesto); los que ya tienen precio, escondido.
    return True


def _es_de_laboratorio(o: Oferta) -> bool:
    """Acción de laboratorio o proveedor, o su precio temporal ya cargado."""
    return o.origen == "proveedores" or o.nota.startswith("Precio temporal")


def _lapiz_precio_laboratorio(it: dict, o: Oferta, col) -> None:
    """🧴 Al escanear un artículo de laboratorio: queda marcado y con ✏️ para cargarle el precio regular
    ahí mismo (pedido de Omar, 5/12/2026). Se graba como temporal, igual que en Acciones de proveedores."""
    if _es_de_laboratorio(o):
        col.markdown("🏭 **Oferta de laboratorio**" + ("" if o.precio else " · sin precio regular (sale solo con el %)"))
    elif o.precio is None:
        col.markdown("✏️ **Sin precio regular**")
    k = f"lapiz_lab_{it['id']}"
    if o.precio is not None and not st.session_state.get(k):
        # Ya tiene precio: editar queda escondido en un desplegable (Omar, 11/12/2026).
        with col.popover("⋯ Editar precio", type="tertiary"):
            st.button("✏️ Editar precio", key=f"btn_{k}", on_click=_abrir_crear, args=(k,))
        return
    if not st.session_state.get(k):
        col.button("✏️ Cargar o editar precio", key=f"btn_{k}", on_click=_abrir_crear, args=(k,))
        return
    nombre = _nombre("lab_tarjeta")
    precio = col.number_input("Precio regular $", 0.0, value=o.precio, step=100.0, format="%.2f",
                              key=f"precio_lab_{it['id']}", placeholder="Ej. 25000")
    if col.button("💾 Guardar precio (temporal)", key=f"guardar_{k}", type="primary", disabled=not (precio and nombre)):
        fila = _guardar_precio_temporal(o, precio, nombre)
        it["oferta"], it["precio"] = carteles.oferta_de_borrador(fila), None
        st.session_state[k] = False
        st.toast(f"💾 {o.producto}: {carteles.plata(precio)}. Ya sale en el cartel; Omar lo confirma después.")
        st.rerun()


def _precios_cargados() -> tuple[tuple[str, float], ...]:
    """(código sin ceros adelante, precio regular) de los validados por Omar y los temporales."""
    return tuple(sorted((ofertas.solo_digitos(o.codigo).lstrip("0"), float(o.precio))
                        for o in aprobados() if o.codigo and o.precio))


def _cargar_precio_laboratorio(lista: list[Oferta]) -> None:
    """✏️ Precio regular de una acción de laboratorio (pedido de Omar, 5/12/2026). Queda grabado como temporal:
    los carteles lo usan enseguida, todo el tiempo que haga falta, y le llega a Omar para confirmarlo
    (si está mal, lo corrige ahí mismo y lo aprueba)."""
    cargados = {c: p for c, p in _precios_cargados()}
    temporales = [b for b in _borradores() if b.get("estado") == registro.TEMPORAL]
    with st.expander("✏️ Cargar o editar precio" + (f" · {len(temporales)} temporal(es) sin confirmar" if temporales else "")):
        if aviso := st.session_state.pop("precio_lab_ok", None):
            st.success(aviso)
        nombre = _nombre("lab_nombre")
        ronda = st.session_state.setdefault("ronda_precio_lab", 0)
        unicos = {}
        for o in lista:
            if o.codigo:
                unicos.setdefault(ofertas.solo_digitos(o.codigo).lstrip("0"), o)

        def etiqueta(c: str) -> str:
            o = unicos[c]
            actual = f" · {carteles.plata(cargados[c])}" if c in cargados else " · sin precio"
            return f"{o.laboratorio} · {o.producto} {o.presentacion}".rstrip() + f" · {o.codigo} · {o.texto_oferta()}{actual}"

        orden = sorted(unicos, key=lambda c: (unicos[c].laboratorio, unicos[c].producto))
        elegido = st.selectbox("Artículo (escribí el nombre o el código)", orden, index=None, format_func=etiqueta,
                               key=f"lab_articulo_{ronda}", placeholder="Ej. effaclar o 3337872411083")
        if not elegido:
            return
        o = unicos[elegido]
        precio = st.number_input("Precio regular $", 0.0, value=cargados.get(elegido), step=100.0, format="%.2f",
                                 key=f"lab_precio_{ronda}", placeholder="Ej. 25000")
        if precio and o.descuento:
            st.caption(f"El cartel va a decir: PRECIO REGULAR {carteles.plata(precio)} · "
                       f"{round(o.descuento * 100)}%DTO {carteles.plata(precio * (1 - o.descuento))}")
        if st.button("💾 Guardar precio (temporal)", key=f"lab_guardar_{ronda}", type="primary",
                     disabled=not (precio and nombre), use_container_width=True):
            _guardar_precio_temporal(o, precio, nombre)
            st.session_state["precio_lab_ok"] = (f"Listo: {o.producto} queda con {carteles.plata(precio)}. Ya sale en "
                                                 "los carteles; Omar lo confirma después.")
            st.session_state["ronda_precio_lab"] = ronda + 1
            st.rerun()


def _imprimir_por_grupo(fuente: str, lista: list[Oferta], titulo: str, nombre: str, definicion: dict,
                        filtros_def: list[tuple[str, str]], mt: float, ejemplo: str, aclaracion: str = "",
                        extra=None) -> None:
    dia = hoy()
    with _caja(titulo):
        # Orden pedido por Omar (5/12/2026), igual en todas las secciones: búsqueda, código de barras y "Ver por".
        k_buscar = f"{fuente}_buscar"
        buscar = ""  # Edu, 19/12/2026: se sacó "Buscar por nombre"; Limpiar va debajo del escáner
        _pistola_compacta(fuente)
        # Los filtros se leen ya (se dibujan más abajo): así "Ver por" queda arriba y igual los respeta.
        filtros = [(c, tuple(st.session_state.get(f"{fuente}_pills_{c}") or ())) for c, _ in filtros_def]
        filtros = [(c, g) for c, g in filtros if g]
        elegidos_todos = [g for _, gs in filtros for g in gs]
        n_con, con, n_sin, sin, claves_con, claves_sin, html_con, html_sin, pdf_con, pdf_sin = _archivos(
            fuente, mt, dia, tuple(filtros), buscar.strip(), _precios_cargados())
        if not (n_con or n_sin):
            parecidas = carteles.sugerencias_del_mes(lista, buscar) if buscar.strip() else []
            if parecidas:
                st.warning(f"No encontré **{buscar.strip()}**. ¿Quisiste decir…?")
                cols = st.columns(min(len(parecidas), 3))
                for i, palabra in enumerate(parecidas):
                    cols[i % len(cols)].button(palabra, key=f"{fuente}_sug_{palabra}", on_click=_poner_busqueda,
                                               args=(k_buscar, palabra), use_container_width=True)
            else:
                st.info("No hay carteles con esa elección.")
        _elegir_uno_por_uno(fuente, lista, definicion, filtros_def, dict(filtros), buscar.strip(), dia)
        # "🧰 Filtrar e imprimir todo junto" se sacó (Omar, 5/12/2026): se imprime desde ☑️ Elegir uno por uno.
        if aclaracion:
            _ayuda(aclaracion)
        if extra:
            extra()


def _descarga(simple: bool = False) -> None:
    """simple=True (perfil Escáner de Precios, Edu 17/12/2026): solo "Imprimir todos" y "Limpiar"."""
    dia = hoy()
    estados = [carteles.estado(it["oferta"], dia, it["precio"]) for it in _tanda()]
    listos = [it for it, e in zip(_tanda(), estados) if e == carteles.LISTO]
    total = sum(copias(it) for it in listos)
    partes = [f"**{total} cartel(es) listo(s)**"]
    for est, texto in ((carteles.FALTA_PRECIO, "sin precio"), (carteles.NO_ESTA, "sin cargar"),
                       (carteles.VENCIDA, "vencido(s)"), (carteles.SIN_MODELO, "sin modelo")):
        n = estados.count(est)
        if n:
            partes.append(f"{n} {texto}")
    st.markdown(" · ".join(partes))
    c0, c3 = st.columns(2)
    c2 = c3 if simple else st.container()  # Imprimir y Limpiar en la misma línea (Edu, 18/12/2026)
    if listos:
        # Los del mismo artículo, seguidos (uno por cada copia).
        lista = [carteles.cartel_de(it["oferta"], it["precio"], st.session_state.get(f"ley_{it['id']}", it["leyenda"]))
                 for it in listos for _ in range(copias(it))]
        anotar = [(it["codigo"], carteles.nombre_del_cartel(it["oferta"].producto, it["oferta"].presentacion), copias(it))
                  for it in listos]
        # 🖨️ Imprimir directo, sin Word (pedido de Omar, 4/12/2026).
        c0.button(f"Imprimir con térmica ({total})", key="imprimir_carteles", type="primary", use_container_width=True,
                  on_click=_pedir_impresion, args=("imprimir_carteles", carteles.html(lista), anotar))
        c0.button(f"Imprimir en A4 ({total})", key="imprimir_carteles_a4c", use_container_width=True,
                  on_click=_pedir_impresion, args=("imprimir_carteles", carteles.html_a4(lista, 3), anotar))
        # 📄 PDF para el celular (Omar, 4/12/2026): se abre con el visor y se imprime o se comparte.
        if not simple:
            c3.download_button("PDF (celular)", carteles.pdf(lista), mime="application/pdf",
                               file_name=f"Carteles {datetime.now():%d-%m-%Y %H%M}.pdf", use_container_width=True,
                               key="pdf_carteles", on_click=_anotar_impresos, args=(anotar,))
        # El Word se sacó (Omar, 5/12/2026): quedan Imprimir y PDF.
    if _tanda() and c2.button("🧹 Limpiar" if simple else "🧹 Limpiar lista", key="vaciar_tanda", use_container_width=True,
                              help="Borra todos los artículos escaneados y empieza una lista nueva"):
        limpiar()
        st.rerun()
    _lanzar_impresion("imprimir_carteles")


def _pedir_impresion(clave: str, pagina: str, anotar: list[tuple[str, str, int]]) -> None:
    """Al tocar 🖨️ Imprimir: anota los carteles y deja la página lista para mandar a la impresora."""
    _anotar_impresos(anotar)
    st.session_state.setdefault("_para_imprimir", {})[clave] = pagina


def _lanzar_impresion(clave: str) -> None:
    """Abre la ventana de imprimir del navegador con los carteles (una sola vez por toque). En la PC de la
    farmacia, con el acceso directo de Chrome con --kiosk-printing, sale directo por la 3nStar sin preguntar."""
    from exportar import lanzar_impresion
    lanzar_impresion(clave)


def limpiar() -> None:
    """Borra la tanda entera (y las cantidades de cada tarjeta)."""
    for it in _tanda():
        for prefijo in ("copias_", "ley_", "precio_"):
            st.session_state.pop(f"{prefijo}{it['id']}", None)
    st.session_state["tanda"] = []


def _juntar_repetidos() -> None:
    """Si quedaron dos tarjetas del mismo artículo (ej. de una versión anterior), las junta en una."""
    nueva: list[dict] = []
    for it in _tanda():
        igual = next((x for x in nueva if _mismo_articulo(x, it["oferta"], it["codigo"])), None)
        if igual is None:
            nueva.append(it)
            continue
        igual["copias"] = copias(igual) + copias(it)
        st.session_state[f"copias_{igual['id']}"] = igual["copias"]
        st.session_state.pop(f"copias_{it['id']}", None)
    st.session_state["tanda"] = nueva


def _quien() -> str:
    """Quién está usando Gestión de Precios (lo que tocó en 👤 ¿Quién sos?)."""
    return str(st.session_state.get("quien_precios") or "")


def _uso(accion: str, detalle: str = "", cantidad: int = 1) -> None:
    """Anota quién hizo qué, para el 📊 Informe de Precios (pedido de Edu, 2/12/2026)."""
    try:
        registro.anotar_uso(_quien(), accion, detalle, cantidad)
        import informe_precios

        informe_precios.olvidar()
    except Exception:
        pass  # si la planilla no responde, la app sigue igual


def _al_buscar(clave: str = "mes_buscar") -> None:
    texto = str(st.session_state.get(clave) or "").strip()
    if texto:
        _uso(registro.BUSQUEDA, texto, 0)


def _anotar_impresos(lista: list[tuple[str, str, int]]) -> None:
    """Al descargar: anota en la planilla qué carteles se imprimieron y quién los bajó (desde 4/12/2026)."""
    try:
        registro.anotar_impresos(lista, _quien())
        _impresos.clear()
    except Exception:
        pass  # si la planilla no responde, la descarga sigue igual
    nombres = ", ".join(n for _, n, _ in lista[:30]) + (f" y {len(lista) - 30} más" if len(lista) > 30 else "")
    _uso(registro.IMPRESION, nombres, sum(int(c or 1) for _, _, c in lista))


@st.cache_data(ttl=60, show_spinner=False)
def _impresos() -> set[str]:
    try:
        df = registro.leer_impresos()
    except Exception:
        return set()
    return {ofertas.solo_digitos(c).lstrip("0") for c in df["codigo"] if ofertas.solo_digitos(c)}


@st.cache_data(show_spinner=False)
def _tabla_referencias(mt: float):
    try:
        return referencias.leer()
    except Exception:
        return []


def _agrupadas(del_word: list[Oferta], del_excel: list[Oferta]) -> None:
    """📊 Opción extra, abajo de todo (pedido de Edu, 30/11): ver las ofertas agrupadas."""
    dia = hoy()
    with _caja("📊 Ver ofertas agrupadas"):
        # Mismo orden que las otras secciones (Omar, 5/12/2026): búsqueda, código de barras y "Ver por".
        buscar = ""  # Edu, 19/12/2026: se sacó "Buscar por nombre"
        _pistola_compacta("agrupadas")
        criterio = st.selectbox("Ver por", carteles.AGRUPAR, key="agrupar_por")
        con_vencidas = st.toggle("Mostrar también las vencidas", key="agrupar_vencidas",
                                 value=criterio == "Estado del cartel")  # Edu, 1/12: las vencidas no se muestran
        validados = aprobados()
        lista = validados + del_word + del_excel
        origen = {id(o): "📄 Word de Germán (lista de la quincena)" for o in del_word}
        origen.update({id(o): {"mes": f"🛍️ {carteles.NOMBRE_MES}", "proveedores": f"💄💅 {proveedores.NOMBRE}"}.get(
            o.origen, "📊 Ofertas OTC (Excel)") for o in del_excel})
        origen.update({id(o): "⏳ Precios temporales (sin confirmar por Omar)" if o.nota.startswith("Precio temporal")
                       else "✅ Validados por Omar (borradores aprobados)" for o in validados})
        if buscar.strip():
            palabras = ofertas.normalizar(buscar).split()
            lista = [o for o in lista if all(w in ofertas.normalizar(f"{o.producto} {o.presentacion} {o.laboratorio}")
                                             for w in palabras)]
        if not con_vencidas:
            lista = [o for o in lista if o.vigencia(dia) != "vencida"]
        tabla = _tabla_referencias(_mtime(referencias.ARCHIVO))
        refs = {}
        if criterio == "Rubro" and tabla:
            for o in lista:
                if not o.rubro:
                    r = referencias.buscar(tabla, f"{o.producto} {o.presentacion}")
                    refs[id(o)] = (r or {}).get("accion", "")
        grupos = carteles.agrupar(lista, criterio, dia, origen=origen, referencias=refs,
                                  impresos=_impresos() if criterio == "Impresos / falta imprimir" else None)
        if not grupos:
            st.info("No hay ofertas con ese filtro.")
            return
        st.caption(" · ".join(f"{g} ({len(v)})" for g, v in grupos.items()))
        if criterio == "Rubro":
            _ayuda("Los productos del Word salen con el rubro de Germán. Los del Excel OTC no traen rubro: "
                   "se ordenan por su referencia (a revisar).")
        if criterio == "Impresos / falta imprimir":
            _ayuda("Se anota cada vez que se toca 🖨️ Imprimir o PDF (fecha y hora, en la planilla).")
        if criterio == carteles.A_REVISAR:
            _ayuda("La app no cambia ningún precio: solo marca los que conviene mirar. Se revisan en el Excel "
                   "o el Word y se suben de nuevo. ☑️ Tildá a la izquierda los que quieras imprimir.")
        elegido = st.selectbox("Elegí el grupo", list(grupos), key=f"agrupar_grupo_{criterio}",
                               format_func=lambda g: f"{g} ({len(grupos[g])})")
        filas = grupos[elegido]
        # Se tildan las filas para imprimir o pasar a PDF solo esas (pedido de Omar, 5/12/2026).
        tabla_grupo = st.dataframe([{
            "Producto": f"{o.producto} {o.presentacion}".strip(),
            "Oferta": o.texto_oferta(),
            "Precio regular": carteles.plata(o.precio) if o.precio is not None else
            (f"oferta {carteles.plata(o.precio_oferta)}" if o.precio_oferta is not None else "—"),
            "Hasta": o.hasta.strftime("%d/%m") if o.hasta else "—",
            "Código": o.codigo or "—",
            **({"Por qué": " · ".join(carteles.motivos_de_revision(o, lista))} if criterio == carteles.A_REVISAR else {}),
        } for o in filas], hide_index=True, use_container_width=True, height=min(38 * len(filas) + 40, 400),
            on_select="rerun", selection_mode="multi-row", key=f"agrupar_tabla_{criterio}_{elegido}")
        marcadas = [filas[i] for i in (tabla_grupo.selection.rows if tabla_grupo else []) if i < len(filas)]
        sin_precio = [o for o in filas if _lleva_lapiz(o) and o.precio is None and o.vigencia(dia) != "vencida"]
        if sin_precio:
            with st.expander(f"✏️ Cargar o editar precio · {len(sin_precio)} sin precio regular"):
                k_ab = "agrupadas_lapiz_abierto"
                for i, o in enumerate(sin_precio):
                    abierto = st.session_state.get(k_ab) == o.codigo
                    c1, c2 = st.columns([3, 2], vertical_alignment="center")
                    c1.markdown(_neg(f"{o.producto} {o.presentacion}") + f" · {o.codigo} · {o.texto_oferta()}")
                    c2.button("✖️ Cerrar" if abierto else "✏️ Cargar o editar precio", key=f"agrupadas_lapiz_{i}",
                              use_container_width=True, on_click=_abrir_lapiz, args=(k_ab, None if abierto else o.codigo))
                    if abierto:
                        with st.container(border=True):
                            _editar_precio_laboratorio(o, f"agr_{i}", k_ab)
        if marcadas:
            listas_ok = [o for o in marcadas if o.vigencia(dia) == "vigente" and not carteles.por_que_no(o)]
            if len(listas_ok) < len(marcadas):
                st.caption(f"⚠️ {len(marcadas) - len(listas_ok)} no se pueden imprimir (vencidas, sin precio o sin modelo).")
            if listas_ok:
                elegidos = [carteles.cartel_de(o) for o in listas_ok]
                anotar = [(*carteles.clave_cartel(c), 1) for c in elegidos]
                c1, c1c, c2 = st.columns(3)
                c1.button(f"Imprimir con térmica ({len(elegidos)})", key="agrupadas_imprimir_elegidos", type="primary",
                          use_container_width=True, on_click=_pedir_impresion,
                          args=("agrupadas_imprimir_elegidos", carteles.html(elegidos), anotar))
                c1c.button(f"Imprimir en A4 ({len(elegidos)})", key="agrupadas_imprimir_a4c", use_container_width=True,
                           on_click=_pedir_impresion,
                           args=("agrupadas_imprimir_elegidos", carteles.html_a4(elegidos, 3), anotar))
                c2.download_button(f"PDF elegidos ({len(elegidos)})", carteles.pdf(elegidos), mime="application/pdf",
                                   file_name=f"Carteles elegidos {dia:%d-%m}.pdf", use_container_width=True,
                                   key="agrupadas_pdf_elegidos", on_click=_anotar_impresos, args=(anotar,))
                _lanzar_impresion("agrupadas_imprimir_elegidos")
        vigentes = [o for o in filas if o.vigencia(dia) == "vigente"]
        if st.button(f"➕ Agregar todos a la tanda ({len(vigentes)})", key="agregar_grupo", disabled=not vigentes,
                     help="Solo las vigentes. Los que no tienen precio quedan con ⚠️ para cargarlo."):
            for o in vigentes:
                agregar(o)
            st.toast(f"🏷️ Se agregaron {len(vigentes)} artículos a la tanda.")
            st.rerun()


# ------------------------------------------------------------ ✏️ borradores y 📝 notas (pedido de Edu, 30/11/2026)
def _nombre(key: str) -> str:
    """Quién propone: el nombre tocado arriba en 👤 ¿Quién sos? (todo el personal, con su dibujo).
    Devuelve "Nombre Apellido (Puesto)"."""
    p = personal.buscar(st.session_state.get("quien_precios") or "", personal.cargar())
    if not p:
        st.caption("☝️ Tocá tu nombre arriba, en **👤 ¿Quién sos?**")
        return ""
    import quien_sos

    solo_uno = len(quien_sos.de_precios(quien_sos.cargar_usuarios())) == 1  # perfil de una persona: no hay a quién cambiar
    st.caption(f"👤 Lo manda **{personal.etiqueta(p)}**" + ("" if solo_uno else " (cambialo arriba, en Cambiar de usuario)"))
    return f"{p['nombre']} ({p['puesto']})" if p["puesto"] else p["nombre"]


def _texto_oferta_md(o: Oferta) -> str:
    regular = f" · regular {plata_md(o.precio)}" if o.precio is not None else (
        f" · oferta {plata_md(o.precio_oferta)}" if o.precio_oferta is not None else " · sin precio")
    fechas = f" · del {carteles.dia_mes(o.desde)} al {carteles.dia_mes(o.hasta)}" if o.desde and o.hasta else ""
    return f"{o.texto_oferta()}{regular}{fechas}"


def _proponer(del_word: list[Oferta], del_excel: list[Oferta]) -> None:
    """✏️ Crear un artículo nuevo o corregir uno que ya está. Queda como borrador hasta que Edu lo valida."""
    pendientes = [b for b in _borradores() if b.get("estado") == registro.BORRADOR]
    titulo = "✏️ Crear o editar artículo (queda como borrador)"
    with _caja(titulo + (f" · {len(pendientes)} esperando validación" if pendientes else "")):
        st.caption("Proponé un artículo nuevo o una corrección de precio. **No cambia nada todavía**: queda "
                   "como borrador y recién cuando Omar lo valida pasa a la lista final de los carteles.")
        if aviso := st.session_state.pop("borrador_enviado", None):
            st.success(aviso)
        nombre = _nombre("borr_nombre")
        ronda = st.session_state.setdefault("ronda_borrador", 0)
        codigo = ofertas.solo_digitos(st.text_input("Código de barras (escanealo o escribilo)", key=f"borr_codigo_{ronda}",
                                                    placeholder="Ej. 7790000000000"))
        if not codigo:
            return
        o = carteles.buscar_oferta(codigo, del_word, del_excel, aprobados())
        if o:
            st.markdown(f"✏️ **Ya está en la lista:** {o.producto} {o.presentacion}".rstrip() +
                        f"  \n{_texto_oferta_md(o)}  \nCambiá lo que haga falta.")
        k = f"{codigo}_{ronda}"
        if not o:
            st.markdown("❓ **Ese código no está en las listas.**")
            if not st.session_state.get(f"crear_borr_{k}"):
                st.button("🆕 Crear artículo nuevo", key=f"btn_crear_borr_{k}", on_click=_abrir_crear,
                          args=(f"crear_borr_{k}",))
                return
            st.markdown("🆕 **Artículo nuevo:** completá los datos.")
        es_2x1 = bool(o and o.es_2x1())
        with st.form(f"borrador_{k}", border=False):
            c1, c2 = st.columns(2)
            producto = c1.text_input("Nombre del producto", o.producto if o else "", key=f"b_prod_{k}")
            presentacion = c2.text_input("Presentación", o.presentacion if o else "", key=f"b_pres_{k}")
            laboratorio = st.text_input("Laboratorio o marca (opcional)", o.laboratorio if o else "", key=f"b_lab_{k}")
            c3, c4, c5 = st.columns(3)
            tipo = c3.selectbox("Oferta", ["Descuento", "2x1"], index=1 if es_2x1 else 0, key=f"b_tipo_{k}")
            pct_actual = int(round(o.descuento * 100)) if o and o.descuento and not es_2x1 else 0
            pct = c4.number_input("% (si es descuento)", 0, 90, pct_actual, 5, key=f"b_pct_{k}")
            precio = c5.number_input("Precio regular $", 0.0, value=float(o.precio) if o and o.precio else None,
                                     step=100.0, format="%.2f", key=f"b_precio_{k}", placeholder="Ej. 6850")
            c6, c7 = st.columns(2)
            desde = c6.date_input("Desde", o.desde if o and o.desde else hoy(), format="DD/MM/YYYY", key=f"b_desde_{k}")
            hasta = c7.date_input("Hasta", o.hasta if o and o.hasta else hoy(), format="DD/MM/YYYY", key=f"b_hasta_{k}")
            nota = st.text_area("¿Qué cambia o por qué? (opcional)", key=f"b_nota_{k}",
                                placeholder="Ej. el precio en góndola es otro; cambió la presentación")
            if st.form_submit_button("📨 Enviar a Omar para validar", type="primary"):
                faltan = [t for t, ok in (("tu nombre", nombre), ("el nombre del producto", producto.strip()),
                                          ("el precio regular", precio), ("el %", tipo == "2x1" or pct)) if not ok]
                if len(codigo) < 8:
                    st.error("El código tiene que tener al menos 8 números (el de la caja, exacto).")
                elif faltan:
                    st.error("Falta completar: " + ", ".join(faltan) + ".")
                elif hasta < desde:
                    st.error("La fecha «Hasta» es anterior a «Desde».")
                else:
                    animacion.listo('Enviado para validar')
                    registro.guardar_borrador({
                        "propuso": nombre, "codigo": codigo, "producto": producto.strip().upper(),
                        "presentacion": presentacion.strip(), "laboratorio": laboratorio.strip(), "oferta": tipo,
                        "descuento": "" if tipo == "2x1" else f"{pct / 100:.2f}", "precio": f"{float(precio):.2f}",
                        "desde": desde.strftime("%d/%m/%Y"), "hasta": hasta.strftime("%d/%m/%Y"),
                        "nota": ("Corrección. " if o else "Artículo nuevo. ") + nota.strip()})
                    st.session_state["borrador_enviado"] = (f"Listo: {producto.strip().upper()} quedó como borrador. "
                                                            "Omar lo valida y recién ahí pasa a la lista final.")
                    st.session_state["ronda_borrador"] = ronda + 1
                    st.rerun()


def _notas() -> None:
    """📝 Para pedirle a Edu correcciones, cambios u opciones nuevas para la app."""
    with _caja("📝 Notas para mejorar la app"):
        _ayuda("¿Algo para corregir, cambiar o agregar a la app o a los carteles? Escribilo acá: "
               "queda guardado con tu nombre y la fecha.")
        if st.session_state.pop("nota_precios_enviada", False):
            st.success("¡Gracias! La nota le llega a Omar.")
        nombre = _nombre("nota_nombre")
        ronda = st.session_state.setdefault("ronda_nota_precios", 0)
        texto = st.text_area("Tu nota", key=f"nota_precios_{ronda}",
                             placeholder="Ej. que el cartel muestre también el precio por unidad")
        if st.button("📨 Enviar nota", key="enviar_nota_precios", disabled=not (texto.strip() and nombre)):
            registro.guardar_nota(f"{nombre} (Precios)", texto)
            animacion.listo('Nota enviada')
            st.session_state["nota_precios_enviada"] = True
            st.session_state["ronda_nota_precios"] = ronda + 1
            st.rerun()
        if texto.strip() and not nombre:
            st.caption("☝️ Escribí tu nombre para poder enviarla.")


def _decidir(b: dict, estado: str, precio: float | None, pct: int | None) -> None:
    if estado == registro.APROBADO:  # lo último que escribió Edu en los campos
        precio = st.session_state.get(f"v_precio_{b['id']}", precio)
        pct = st.session_state.get(f"v_pct_{b['id']}", pct)
    cambios = {}
    if precio:
        cambios["precio"] = f"{float(precio):.2f}"
    if pct is not None and b.get("oferta") != "2x1":
        cambios["descuento"] = f"{pct / 100:.2f}"
    registro.cambiar_borrador(b["id"], estado, cambios, persona="Omar")
    animacion.listo('Aprobado' if estado == registro.APROBADO else 'Guardado')
    _olvidar_borradores()


def validar_en_trazabilidad(clave: str) -> None:
    """✅ Para Omar, en su pestaña de Trazabilidad (pedido de Edu, 2/12/2026)."""
    del_word, del_excel = listas()
    _validar(clave, del_word, del_excel)
    if st.session_state.get("validar_ok"):
        import informe_precios

        informe_precios.mostrar("omar")
        import quien_cambio

        quien_cambio.mostrar("omar")  # 🕵️ Trazabilidad de precios (pedido de Edu, 18/12/2026)
        import experiencia

        experiencia.mostrar("omar")  # 😊 Experiencia de clientes (pedido de Edu, 23/12/2026)
        import comparar_zafiro  # pantalla temporal del 11/12/2026: borrar cuando Omar termine

        comparar_zafiro.mostrar()


def _validar(clave: str, del_word: list[Oferta], del_excel: list[Oferta]) -> None:
    """✅ Edu aprueba o rechaza los borradores y ve las notas. Se pide la clave de la app (o clave_validar)."""
    with _caja("✅ Validar borradores y ver notas (solo Omar)"):
        if not clave:
            st.info("Para activar esta parte hace falta la clave de la app (`clave_app` en Streamlit Secrets).")
            return
        if not st.session_state.get("validar_ok"):
            import quien_sos

            quien_sos.caja_clave(clave, "validar_ok", "clave_validar_txt", etiqueta="Clave de la app")
            return
        todos = _borradores()
        pendientes = [b for b in todos if b.get("estado") in (registro.BORRADOR, registro.TEMPORAL)]
        st.markdown(f"**Borradores para validar ({len(pendientes)})**" if pendientes else "**No hay borradores para validar.**")
        validados = aprobados()
        for b in reversed(pendientes):
            propuesta = carteles.oferta_de_borrador(b)
            temporal = b.get("estado") == registro.TEMPORAL
            actual = None if temporal else carteles.buscar_oferta(b["codigo"], del_word, del_excel, validados)
            with st.container(border=True, key=f"validar_{b['id']}"):
                st.markdown(_neg(f"{propuesta.producto} {propuesta.presentacion}") +
                            f" · Código {b['codigo']}  \n_" + ("Cargó" if temporal else "Propuso") +
                            f" {b['propuso']} el {b['fecha']}_")
                if temporal:
                    st.markdown(f"⏳ **Precio temporal de laboratorio** ({b['laboratorio']}): ya se usa en los carteles. "
                                "Si está mal, corregilo acá y aprobalo.")
                else:
                    st.markdown(("🔁 **Ahora:** " + _texto_oferta_md(actual)) if actual else "🆕 **Artículo nuevo** (no está en las listas)")
                st.markdown("✏️ **Propone:** " + _texto_oferta_md(propuesta))
                if b.get("nota"):
                    st.caption("📝 " + b["nota"])
                motivos = carteles.motivos_de_revision(propuesta, [propuesta])
                if motivos:
                    st.warning("🔎 Ojo: " + " · ".join(motivos))
                c1, c2 = st.columns(2)
                precio = c1.number_input("Precio regular $ (podés corregirlo)", 0.0,
                                         value=propuesta.precio, step=100.0, format="%.2f", key=f"v_precio_{b['id']}")
                pct = None
                if propuesta.tipo() != "2x1":
                    pct = c2.number_input("%", 0, 90, int(round((propuesta.descuento or 0) * 100)), 5,
                                          key=f"v_pct_{b['id']}")
                c3, c4 = st.columns(2)
                c3.button("✅ Aprobar: pasa a la lista final", key=f"aprobar_{b['id']}", type="primary",
                          use_container_width=True, on_click=_decidir, args=(b, registro.APROBADO, precio, pct),
                          disabled=not precio)
                if not temporal:  # el temporal no se rechaza: Omar lo corrige y lo aprueba (5/12/2026)
                    c4.button("❌ Rechazar", key=f"rechazar_{b['id']}", use_container_width=True,
                              on_click=_decidir, args=(b, registro.RECHAZADO, None, None))
        aprob = [b for b in todos if b.get("estado") == registro.APROBADO]
        if aprob:
            st.divider()
            st.markdown(f"**En la lista final ({len(validados)} artículos validados)**")
            st.dataframe([{"Producto": f"{b['producto']} {b['presentacion']}".strip(), "Código": b["codigo"],
                           "Oferta": carteles.oferta_de_borrador(b).texto_oferta(),
                           "Precio regular": carteles.plata(float(b["precio"])) if b["precio"] else "—",
                           "Hasta": b["hasta"], "Propuso": b["propuso"], "Validado": b["validado_el"]}
                          for b in reversed(aprob)], hide_index=True, use_container_width=True)
            nombres = {f"{b['producto']} {b['presentacion']} · {b['codigo']} ({b['validado_el']})": b for b in reversed(aprob)}
            elegido = st.selectbox("Sacar uno de la lista final (vuelve a borrador)", list(nombres), index=None,
                                   key="sacar_aprobado", placeholder="Elegí si hace falta")
            if elegido and st.button("↩️ Volver a borrador", key="volver_borrador"):
                _decidir(nombres[elegido], registro.BORRADOR, None, None)
                st.rerun()
        st.divider()
        try:
            notas = registro.leer_notas()
        except Exception:
            notas = None
        if notas is None:
            st.warning("No se pudieron leer las notas (la planilla no respondió).")
            return
        st.markdown(f"**Notas del equipo ({len(notas)})**" if len(notas) else "**No hay notas del equipo.**")
        for n in notas.itertuples():
            c1, c2 = st.columns([5, 2])
            c1.markdown(f"**{n.usuario}** · {n.fecha}  \n{n.nota}")
            if c2.button("✅ Resuelta (se borra)", key=f"resuelta_{n.id}", use_container_width=True):
                registro.borrar_nota(n.id)
                animacion.listo('Nota resuelta')
                st.rerun()


def pedir_clave(clave: str) -> bool:
    """La contraseña de la pestaña Precios (clave_precios en Secrets), una vez por sesión."""
    if not clave or st.session_state.get("precios_ok"):
        return True
    import quien_sos

    with st.container(border=True):
        st.markdown("🔒 **Ingresá la contraseña de Precios** (entra sola cuando esté bien)")
        quien_sos.caja_clave(clave, "precios_ok", "clave_precios_txt", etiqueta="Contraseña")
    return False


def olvidar_persona() -> None:
    """Al abrir Gestión de Precios no queda nadie elegido: se vuelven a ver los dibujos (como en Reportes)."""
    for k in [k for k in st.session_state if k == "quien_precios" or str(k).startswith("quien_precios_")]:
        st.session_state[k] = None
    st.session_state["herramienta_precios"] = None  # se vuelve a ver el menú ¿Qué querés hacer?


def _quien_sos(claves: dict | None = None) -> bool:
    """👤 Todo el personal, con su dibujo y por sector (pedido de Edu, 30/11/2026). Devuelve si ya puede entrar:
    eligió su nombre y, si es Germán, Claudia o Fernanda, puso su clave (se pide apenas tocan el dibujo)."""
    import quien_sos

    claves = {n: c for n, c in (claves or {}).items() if c[0]}  # sin clave en Secrets, entra directo
    usuarios = quien_sos.de_precios(quien_sos.cargar_usuarios())

    def al_elegir(n):
        if n in claves and not st.session_state.get(claves[n][1]):
            st.session_state["_pedir_clave_precios"] = True

    quien_sos.sincronizar(usuarios, "quien_precios")  # el que se eligió en otra sección (Edu, 4/12/2026)
    if len(usuarios) == 1:  # el perfil tiene una sola persona (Germán): ya queda elegida, sin tocar el dibujo
        unico = next(iter(usuarios))
        st.session_state["quien_precios"] = unico
        quien_sos.fila_de_avatares(unico, usuarios, "quien_precios", "_precios")  # con su dibujo (5/12/2026)
        return not (unico in claves and not st.session_state.get(claves[unico][1]))
    import perfiles

    yo = perfiles.yo(st.session_state.get("perfil"))
    if yo in usuarios and not st.session_state.get("quien_precios"):  # perfil de Omar: ya queda elegido él
        quien_sos._poner(usuarios, "quien_precios", yo)
    elegido = st.session_state.get("quien_precios")
    falta_clave = elegido in claves and not st.session_state.get(claves[elegido][1])
    texto = quien_sos.sos(elegido, usuarios) if elegido in usuarios and not falta_clave else ""
    if texto:  # ya eligió: su dibujo y nombre, y abajo 🔄 Cambiar de usuario (pedido de Edu, 4/12/2026)
        quien_sos.fila_de_avatares(elegido, usuarios, "quien_precios", "_precios", al_elegir=al_elegir)
        return True
    # Todavía no eligió (o falta su clave): los dibujos a la vista, sin desplegable, igual que en Reportes a Germán
    # (pedido de Edu, 4/12/2026).
    elegido = quien_sos.botones(usuarios, "quien_precios", al_elegir=al_elegir)
    if elegido in claves and not st.session_state.get(claves[elegido][1]):
        correcta, marca = claves[elegido]
        nombre = usuarios[elegido].get("boton", elegido)
        if st.session_state.pop("_pedir_clave_precios", False):
            quien_sos.dialogo_clave(nombre, correcta, marca)
        st.markdown(f"🔒 **{nombre}, poné tu clave para entrar**")
        quien_sos._formulario_clave(nombre, correcta, marca, f"clave_precios_{marca}")
        return False
    return bool(elegido)


# Íconos clásicos en los botones de imprimir, PDF (pedido de Omar, 4/12/2026), en vez de emojis.
from exportar import ICONO_IMPRIMIR, ICONO_PDF, estilo_iconos  # noqa: E402

_BOTONES_CON_ICONO = {
    ICONO_IMPRIMIR: ["imprimir_carteles"] + [f"{f}_imprimir_{k}" for f in ("mes", "otc", "prov", "vencen", "rigen") for k in ("con", "sin", "elegidos")]
    + ["agrupadas_imprimir_elegidos"],
    ICONO_PDF: ["pdf_carteles", "agrupadas_pdf_elegidos"]
    + [f"{f}_pdf_{k}" for f in ("mes", "otc", "prov", "vencen", "rigen") for k in ("con", "sin", "elegidos")],
}
ESTILO_ICONOS = estilo_iconos(_BOTONES_CON_ICONO)


def mostrar(con_fotos: bool = True, clave_validar: str = "", claves: dict | None = None) -> None:
    st.subheader("🏷️ Gestión de Precios")
    st.session_state["_precios_con_fotos"] = con_fotos
    st.markdown(ESTILO_FILAS, unsafe_allow_html=True)
    if not _quien_sos(claves):
        # Primero el dibujo de quien usa Precios; recién al elegirlo aparecen las opciones (pedido de Edu, 2/12/2026).
        if not st.session_state.get("quien_precios"):
            st.info("👆 Tocá tu nombre para ver las opciones de Gestión de Precios.")
        return
    _juntar_repetidos()
    st.markdown(ESTILO_ICONOS, unsafe_allow_html=True)
    del_word, del_excel = listas()
    # Como las pantallas de autogestión (pedido de Edu, 2/12/2026): primero "¿Qué querés hacer?" con botones grandes
    # y de colores; al tocar uno se ve solo eso, con un "◀ Volver" grande arriba. Una cosa por vez.
    abierta = st.session_state.get("herramienta_precios")
    if abierta not in {c for c, *_ in HERRAMIENTAS} | {"notas", "imprimir"}:
        _inicio(con_fotos)  # primero ¿Qué querés hacer?, y abajo los avisos (pedido de Edu, 4/12/2026)
        _periodo(del_word, del_excel)
        return
    st.markdown(_estilo_herramientas(), unsafe_allow_html=True)
    st.button("◀ Volver al menú", key="volver_precios", on_click=_ir_a, args=(None,), use_container_width=True)
    if abierta == "escanear":
        _escanear(con_fotos)
    else:
        if _tanda():
            st.button(f"🧾 Tenés {_cuantos()} cartel(es) en la lista: ver e imprimir", key="ir_a_lista",
                      on_click=_ir_a, args=("escanear",), use_container_width=True)
        _herramientas(clave_validar, del_word, del_excel, abierta)
    _atajos(abierta)


ESTILO_ATAJOS = """<style>
.st-key-atajos_precios details { border: 2px solid #7A5AC8 !important; border-radius: 1rem !important; background: #F7F3FD; }
.st-key-atajos_precios summary p { font-size: 1.15rem !important; font-weight: 800 !important; color: #4C2F96; }
.st-key-atajos_precios button p { font-size: 1.05rem !important; font-weight: 700 !important; }
</style>"""


def _atajos(abierta: str) -> None:
    """🔀 Al final de cada pantalla de Precios, un desplegable con las otras opciones del menú, para pasar
    directo de una a otra sin volver a ¿Qué querés hacer? (pedido de Omar, 7/12/2026)."""
    otras = [h for h in HERRAMIENTAS if h[0] != abierta and h[0] not in SIN_BOTON]
    st.markdown(ESTILO_ATAJOS, unsafe_allow_html=True)
    with st.container(key="atajos_precios"), st.expander("🔀 Ir a otra opción de Precios", key="atajos_abierto"):
        for fila in range(0, len(otras), 2):
            columnas = st.columns(2)
            for col, (clave, icono, nombre, _, color) in zip(columnas, otras[fila:fila + 2]):
                col.button(f"{icono} {nombre.replace(chr(0x200b), '')}", key=f"atajo_{clave}",
                           use_container_width=True, on_click=_ir_a, args=(clave,))
        st.button("🏠 Volver al menú de Precios", key="atajo_menu", use_container_width=True, on_click=_ir_a, args=(None,))


# Una pistola lectora de códigos de barras con su rayo rojo (dibujo propio).
ICONO_PISTOLA = """<svg viewBox="0 0 64 64" width="56" height="56" aria-hidden="true">
<rect x="2" y="10" width="34" height="20" rx="6" fill="#1E9AA8"/>
<path d="M14 28h14l-4 26a4 4 0 0 1-4 3.4h-4a3 3 0 0 1-3-3.6z" fill="#156c76"/>
<rect x="22" y="31" width="6" height="8" rx="2" fill="#FBBF24"/>
<rect x="6" y="14" width="18" height="8" rx="2" fill="#e4f5f7"/>
<g stroke="#156c76" stroke-width="1.6"><line x1="9" y1="15.5" x2="9" y2="20.5"/><line x1="12" y1="15.5" x2="12" y2="20.5"/>
<line x1="14" y1="15.5" x2="14" y2="20.5"/><line x1="17" y1="15.5" x2="17" y2="20.5"/><line x1="20" y1="15.5" x2="20" y2="20.5"/></g>
<path d="M36 14 L62 6 M36 20 L62 20 M36 26 L62 34" stroke="#EF4444" stroke-width="2.4" stroke-linecap="round" class="rayo"/>
</svg>"""
_BARRAS = [(0,3),(5,1),(8,2),(12,1),(15,3),(21,1),(24,2),(28,1),(31,1),(34,3),(40,1),(43,2),(47,1),(50,3),(56,1),(59,2),(63,1),(66,3),(72,1),(75,2),(79,1),(82,3)]
ICONO_BARRAS = ('<svg viewBox="0 0 88 40" width="190" height="86" aria-hidden="true" style="display:block;margin:0 auto">'
                + "".join(f'<rect x="{x}" y="2" width="{w}" height="36" fill="#156c76"/>' for x, w in _BARRAS)
                + '<rect x="0" y="19" width="88" height="2.4" fill="#EF4444" class="rayo"/></svg>')

ESTILO_PISTOLA = """<style>
.st-key-pistola { border: 3px solid #1E9AA8; border-radius: 1.2rem; padding: .9rem 1rem 1rem !important;
  background: linear-gradient(135deg, #e4f5f7, #ffffff); box-shadow: 0 4px 14px rgba(30, 154, 168, .25); gap: .6rem; }
.st-key-pistola .cabeza-pistola { display: flex; align-items: center; gap: .8rem; }
.st-key-pistola .cabeza-pistola b { display: block; font-size: 1.35rem; color: #156c76; line-height: 1.15; }
.st-key-pistola .cabeza-pistola span { display: block; font-size:1rem; color: #4b6b70; }
.st-key-pistola .rayo { animation: rayo 1.4s ease-in-out infinite; }
@keyframes rayo { 0%, 100% { opacity: .25; } 50% { opacity: 1; } }
.st-key-pistola input { font-size: 1.6rem !important; font-weight: 700; letter-spacing: .08em; min-height: 3.6rem;
  text-align: center; }
.st-key-pistola input::placeholder { font-size: 1.1rem; font-weight: 500; letter-spacing: 0; }
.st-key-pistola [data-baseweb="input"] { border: 2px solid #1E9AA8 !important; border-radius: .9rem !important; }
.st-key-pistola [data-baseweb="input"]:focus-within { box-shadow: 0 0 0 4px rgba(30, 154, 168, .3); }
</style>"""


def _nombre_buscado() -> str:
    """Dato oculto para la animación "Buscando…": el nombre del producto que se acaba de escanear (30/12/2026)."""
    return busqueda_animada.marca_nombre(st.session_state.get("_ultimo_escaneado", ""))


def _caja_pistola(placeholder: str = "▮▮▮ esperando código", al_cambiar=None, barras: bool = False) -> None:
    st.markdown(ESTILO_PISTOLA, unsafe_allow_html=True)
    with st.container(key="pistola"):
        if barras:  # consultas: el dibujo de un código de barras, grande, arriba de la caja (Edu, 18/12/2026)
            st.markdown(f'<div class="dibujo-barras">{ICONO_BARRAS}</div>' + _nombre_buscado(), unsafe_allow_html=True)
        else:
            st.markdown(f'<div class="cabeza-pistola">{ICONO_PISTOLA}<div><b>Escaneá el código</b>'
                        '<span>Con la pistola o escribilo: se carga solo</span></div></div>' + _nombre_buscado(), unsafe_allow_html=True)
        st.text_input("Escaneá el código con la pistola (o escribilo: se carga solo)",
                      key=f"pistola_{st.session_state.get('pistola_n', 0)}", on_change=al_cambiar or al_escanear,
                      placeholder=placeholder, label_visibility="collapsed")
    components.html(SCRIPT_FOCO.replace("__RONDA__", str(st.session_state.get("pistola_n", 0))) + busqueda_animada.script_html(), height=0)
    if not barras and al_cambiar is None:  # Gestión de Precios: 📷 para sacar foto o cargar de la galería (Edu, 19/12/2026)
        _escanear_con_foto(_sumar_codigo)


def _cartel_del_ultimo(it: dict) -> None:
    """Gestión de Precios: arriba de la tarjeta de trabajo, el cartel como se ve en pantalla (foto, regular tachado, % DTO y
    precio grande, en una línea): Edu, 19/12/2026, "todo escáner de precios"; en el Asistente, por ahora no."""
    if it["oferta"] is not None and carteles.estado(it["oferta"], hoy(), it["precio"]) == carteles.LISTO:
        st.markdown(ESTILO_VERIFICADOR + _datos_verificador(it), unsafe_allow_html=True)


def _pistola_compacta(lugar: str) -> None:
    """📟 El mismo código de barras de "Escanear y armar carteles", en cada sección de Gestión de Precios
    (Omar, 5/12/2026). Lo escaneado va a la misma lista; acá se ve el último, con su ✏️ si le falta el precio."""
    _caja_pistola()
    _boton_limpiar_busqueda(f"{lugar}_buscar", lugar)  # justo debajo del escáner (Edu, 19/12/2026)
    if not _tanda():
        return
    if st.session_state.get(f"{lugar}_oculta_en") != _cuantos():  # 🧹 Limpiar búsqueda lo esconde
        _cartel_del_ultimo(_tanda()[-1])
        _tarjeta(_tanda()[-1], False)
    st.button(f"📋 Ver la lista e imprimir ({_cuantos()} cartel(es))", key=f"ir_lista_{lugar}",
              use_container_width=True, on_click=_ir_a, args=("escanear",))


def _escanear(con_fotos: bool) -> None:
    """📟 La pistola, la lista de carteles y el botón para imprimir."""
    # La caja de escanear, grande y con su ícono, que se note que es lo principal (pedido de Edu, 4/12/2026).
    _caja_pistola()
    _descarga()
    # Edu, 15/12/2026: solo el último agregado se ve abierto; los anteriores quedan minimizados en un desplegable
    # abajo, en orden (el más reciente primero).
    todos = list(reversed(_tanda()))  # el último escaneado, arriba
    if todos:
        _cartel_del_ultimo(todos[0])
        _tarjeta(todos[0], con_fotos)
    if len(todos) > 1:
        with st.expander(f"📋 Anteriores ({len(todos) - 1})", key="escanear_anteriores"):
            for it in todos[1:]:
                _tarjeta(it, con_fotos)


def _como_imprimir() -> None:
    with _caja("❓ Cómo imprimir"):
        _pasos_imprimir()


def _gondola() -> None:
    """📸 Góndolas (Edu, 26/12/2026): artículos de una foto agrupados para los carteles, y el croquis de armado
    (lo ve todo el equipo de Gestión de Precios)."""
    import gondola

    with _caja("📸 Góndolas"):
        def a_mano(codigo: str, nombre: str, precio: float) -> None:
            agregar(oferta_sin_oferta(codigo, nombre, "", "", precio), codigo)

        foto, armado, lado = st.tabs(["📷 Desde foto", "🧭 Armado", "↔️ Antes y después"])
        with foto:
            gondola.mostrar(_sumar_codigo, zafiro.ficha, carteles.plata, a_mano)
        with armado:
            gondola.mostrar_armado()
        with lado:
            gondola.antes_y_despues()


def _archivo_drive() -> None:
    """☁️ Archivo en Drive (Edu, 27/12/2026): respaldo de Zafiro, historial de Excel, carteles PDF y manuales. Solo Omar."""
    import archivo_drive

    with _caja("☁️ Archivo en Drive"):
        archivo_drive.mostrar()


def _lista_a_confirmar() -> None:
    """📝 Lista a confirmar (Omar, 11/12/2026): los precios que no cerraban con Zafiro, todos tildados."""
    import lista_confirmar

    with _caja("📝 Lista a confirmar"):
        if not _es_omar():
            st.info("Esta lista la confirma Omar.")
            return
        lista_confirmar.mostrar(_nombre_activo() or "Omar", al_guardar=_olvidar_borradores)


def _productos_sin_precio(del_word: list[Oferta], del_excel: list[Oferta]) -> None:
    """💲 Productos sin precio (Omar, 11/12/2026): el informe de lo que falta cargar, con el precio de Zafiro de
    arranque (código exacto) o $0 listo para escribir. Se guarda directo en la lista final."""
    import lista_confirmar

    with _caja("💲 Productos sin precio"):
        if not _es_omar():
            st.info("Esta lista la confirma Omar.")
            return
        try:
            esc = registro.leer_sin_precio()
        except Exception:
            esc = None
        if esc is not None and len(esc):
            with st.expander(f"📟 Escaneados sin precio · {esc['codigo'].nunique()} códigos"):
                st.caption("Los que se escanearon y no tenían precio. Cuando cargues el precio, dejan de ser un problema.")
                st.dataframe(esc.iloc[::-1], hide_index=True, width="stretch")
        filas = lista_confirmar.filas_sin_precio(del_word + del_excel, hoy(), dict(_precios_cargados()))
        if not filas:
            st.success("No falta ningún precio. 🎉")
            return
        st.markdown(f"**Faltan {len(filas)} precios.** Los que están en Zafiro ya usan su precio solos "
                    "(no hace falta guardarlos); estos no están, vienen en $0 para escribirlo.")
        lista_confirmar.mostrar(_nombre_activo() or "Omar", al_guardar=_olvidar_borradores, propias=filas,
                                clave="sinprecio", marca=lista_confirmar.MARCA_SIN)


def _nombre_de_cambio(descripcion: str) -> str:
    """"NOMBRE | shampoo x 350 ml |" -> "NOMBRE · shampoo x 350 ml" (nombre completo, sin barras)."""
    return " · ".join(p.strip() for p in descripcion.split("|") if p.strip())


def _cambios_zafiro() -> None:
    """💲 Cambios de precio de Zafiro (Edu, 26/12/2026; 29/12 simplificado, se veía confuso en el celular): una línea con
    la fecha del último listado y cuánto cambió, las cargas anteriores y la aclaración escondidas, y una lista de tarjetas
    (nombre completo, precio, antes y cuánto subió o bajó) que entra en el celular sin correrla de costado."""
    import textos_ayuda
    import vista_general

    with _caja("💲 Cambios de precio de Zafiro"):
        todas = zafiro.cargas()
        if not todas:
            st.info("Todavía no se cargó ningún reporte de cambios de precio.")
            return
        ultima = todas[0]
        filas = zafiro.cambios(ultima["carga"])
        st.markdown(f"**💲 {zafiro.cartel_actualizado()}**")
        st.markdown(f"{ultima['cantidad']:,} productos cambiaron de precio ({zafiro.rotulo_carga(ultima).split(' · ', 1)[1]})"
                    .replace(",", "."))
        c1, c2 = st.columns([6, 1], vertical_alignment="center")
        with c1.expander("Cargas anteriores"):
            for c in todas[1:] or []:
                st.markdown(f"{zafiro.rotulo_carga(c)} · {c['cantidad']:,} precios".replace(",", "."))
            if len(todas) == 1:
                st.caption("No hay cargas anteriores.")
        textos_ayuda.ayuda_oculta("La fecha de carga es cuando entraron los precios a la app; el período es cuando "
                                  "cambiaron en Zafiro. El precio de antes se muestra solo cuando está guardado.", c2)
        if not filas:
            st.info("No hay detalle de artículos para esta carga.")
            return
        datos = []
        for f in filas:
            nuevo_p = float(f["nuevo"])
            antes = float(f["anterior"]) if f["anterior"] else None
            datos.append({"nombre": _nombre_de_cambio(f["descripcion"]), "lab": f["laboratorio"], "nuevo": nuevo_p,
                          "antes": antes, "pct": (nuevo_p / antes - 1) * 100 if antes else None,
                          "dia": f["fecha_cambio"][8:10] + "/" + f["fecha_cambio"][5:7], "fecha": date.fromisoformat(f["fecha_cambio"])})
        datos.sort(key=lambda d: (d["pct"] is None, -(d["pct"] or 0)))
        semana = st.segmented_control("Qué cambios ver", ["Cambiaron esta semana", "Todos"], default="Cambiaron esta semana",
                                      key="cambiosz_filtro") or "Todos"
        if semana != "Todos":  # Edu, 30/12/2026: los últimos 7 días, igual que la flecha al escanear
            corte = hoy() - timedelta(days=zafiro.DIAS_DE_FLECHA)
            datos = [d for d in datos if d["fecha"] >= corte]
            if not datos:
                st.info("En los últimos 7 días no cambió ningún precio. Elegí \"Todos\" para ver los anteriores.")
                return
        import pandas as pd
        tabla = pd.DataFrame({"Artículo": [d["nombre"] for d in datos], "Laboratorio": [d["lab"] for d in datos],
                              "i": range(len(datos))})
        vista = vista_general.buscador(tabla, ["Artículo", "Laboratorio"], "cambiosz", "ibuprofeno")
        indices = list(vista["i"])
        pagina = st.session_state.get("cambiosz_n", 30)
        for i in indices[:pagina]:
            d = datos[i]
            if d["pct"] is None:
                flecha = ""
            else:
                flecha = f" · {'🔺 subió' if d['pct'] > 0 else '🔻 bajó'} {abs(d['pct']):.1f}%".replace(".", ",")
            antes = f" (antes {plata_md(d['antes'])})" if d["antes"] else ""
            st.markdown(f"**{d['nombre']}**  \n**{plata_md(d['nuevo'])}**{antes}{flecha} · cambió {d['dia']}")
        st.caption(f"Mostrando {min(pagina, len(indices))} de {len(indices)}.")
        if len(indices) > pagina:
            st.button("➕ Ver 30 más", key="cambiosz_mas", on_click=lambda: st.session_state.update({"cambiosz_n": pagina + 30}))


def _faltan() -> None:
    """📋 Precios que faltan (Omar, 5/12/2026): los carteles del mes que nadie imprimió, por rubro, y lo que
    hizo cada persona con su dibujo. Es lo mismo del Seguimiento de Precios de Omar y Germán."""
    import informe_precios

    with _caja("📋 Precios que faltan"):
        informe_precios.cuerpo("precios")


def _pasos_imprimir() -> None:
    st.markdown(
        "1. Escaneá los artículos. Los ✅ entran en el archivo; los ⚠️ necesitan el precio y los ❓ que los cargues.\n"
        "2. Tocá **🖨️ Imprimir**: se abre la ventana de imprimir con los carteles. Elegí la **3nStar** y tocá "
        "Imprimir. Salen uno abajo del otro, de a 6 por corte.\n"
        "3. **Desde el celular:** tocá **PDF**, abrilo y desde ahí imprimilo o compartilo (ya viene armado "
        "con el ancho de la 3nStar).\n\n"
        "**Para que imprima directo, sin la ventana (solo en la PC de la farmacia):**\n"
        "1. Poné la **3nStar** como impresora predeterminada de Windows (Configuración → Impresoras).\n"
        "2. En el escritorio, clic derecho en el acceso directo de **Google Chrome** → Copiar y Pegar. "
        "Al nuevo, clic derecho → Cambiar nombre: **Chrome para carteles**.\n"
        "3. Clic derecho en *Chrome para carteles* → **Propiedades**. En **Destino**, al final, dejá un espacio "
        "y agregá `--kiosk-printing`. Aceptar.\n"
        "4. Cerrá **todas** las ventanas de Chrome y abrí la app desde *Chrome para carteles*. Desde ahí, "
        "🖨️ Imprimir sale directo por la 3nStar.\n\n"
        "Un artículo nuevo (código que no está en las listas) vale solo para ese cartel y le llega a Omar: "
        "cuando lo aprueba, queda para todos.")


# Botones grandes con ícono en vez de la lista de desplegables (pedido de Edu, 2/12/2026). Tipo autogestión: cada uno
# con su color y una línea que dice para qué sirve. Se toca uno y se ve solo esa pantalla.
HERRAMIENTAS = [
    ("escanear", "📟", "Escanear y armar carteles", "Con la pistola, uno por uno", "#1E9AA8"),
    ("mes", "🛍️", "Ofertas Perfu/Salón", "Todos los del mes, por rubro", "#E07A1F"),
    ("otc", "💊", "Ofertas OTC", "Del Excel de comercial, por rubro o laboratorio", "#1565C0"),  # Edu, 17/12/2026
    ("prov", "💄💅", "Ofertas Proveedores/\u200bLaboratorio", "Por laboratorio, marca o %", "#C2185B"),
    ("gondola", "📸", "Góndolas", "Artículos de una foto, agrupados", "#6A1B9A"),  # Edu, 26/12/2026
    ("dosx1", "2️⃣", "2x1", "Todos los 2x1 juntos", "#2E7D32"),  # Omar, 5/12/2026
    # "📋 Ofertas por línea" se sacó (pedido de Omar, 5/12/2026).
    # Omar, 5/12/2026: se sacó "📊 Ofertas agrupadas"; "Cómo imprimir" pasó a un ❓ chico y "Notas" a un
    # botoncito abajo, para que no ocupen tanto lugar. Se sumó "Precios que faltan".
    ("faltan", "📋", "Precios que faltan", "Lo que falta imprimir y quién hizo qué", "#2E86DE"),  # sin botón desde el 14/12
    # "✏️ Crear o editar artículo" se sacó (Omar, 5/12/2026): el alta es al escanear un código nuevo.
    # Omar, 11/12/2026: Lista a confirmar (raros de Zafiro) y Productos sin precio; solo los ve Omar.
    ("confirmar", "📝", "Lista a confirmar", "Raros y dudosos: tildar y guardar", "#00897B"),
    ("sinprecio", "💲", "Productos sin precio", "Lo que falta: escribir el precio y guardar", "#8E24AA"),
    ("archivo", "☁️", "Archivo en Drive", "Respaldo de Zafiro, historial, PDF y manuales", "#546E7A"),  # Edu, 27/12/2026
    ("agregar", "➕", "Agregar artículo", "Uno nuevo, a mano", "#F57C00"),  # Edu, 11/12/2026
    ("rigen", "🆕", "Ofertas que rigen desde mañana", "La tanda nueva, para preparar los carteles", "#00897B"),  # Edu, 14/12/2026
    ("vencen", "⏰", "Carteles que vencen", "Los de hoy, para retirar", "#5D4037"),  # Edu, 14/12/2026
    ("cambiosz", "💲", "Cambios de precio de Zafiro", "Los precios que cambiaron, con la fecha en que se cargaron", "#3949AB"),  # Edu, 26/12/2026
    ("reimprimir", "🔺", "Ofertas que subieron de precio", "El cartel viejo dice menos", "#C62828"),  # Edu, 29/12/2026
    ("dudosos", "❓", "Dudosos a confirmar", "El Excel y Zafiro no coinciden", "#EF6C00"),  # Edu, 29/12/2026
    ("suben", "📈", "Precios que suben", "Sacar el cartel viejo y poner el nuevo", "#B26A00"),  # Edu, 14/12/2026
    ("retirar", "⚠️", "Carteles a retirar", "Los que vencen o ya vencieron", "#D64545"),
    ("vistas", "🗒️", "Vistas generales", "Todo de un vistazo, con buscador", "#7A5AC8"),  # Omar, 7/12/2026
    # Edu, 30/12/2026: menú más corto. Los botones repetidos se juntan en uno con solapas (siguen andando por su clave).
    ("cambios", "🔺", "Precios que cambiaron", "Subieron, cambios de Zafiro y los que suben", "#C62828"),
    ("retiros", "⚠️", "Carteles a retirar", "Los que vencen y los que ya vencieron", "#D64545"),
    ("paraconfirmar", "📝", "Para confirmar", "Dudosos, lista a confirmar y sin precio", "#EF6C00"),
    # "✅ Validar borradores y ver notas" pasó a Trazabilidad, en la pestaña de Omar (pedido de Edu, 2/12/2026).
]


# Edu (14/12/2026): se sacó el botón "📋 Precios que faltan" (el informe sigue en 🗒️ Vistas generales y en el Asistente).
# Edu, 30/12/2026: los juntados y los de "Más opciones" ya no llevan botón propio en el menú (siguen andando por su clave).
AGRUPADAS = {"reimprimir": "cambios", "cambiosz": "cambios", "suben": "cambios", "vencen": "retiros", "retirar": "retiros",
             "dudosos": "paraconfirmar", "confirmar": "paraconfirmar", "sinprecio": "paraconfirmar"}
MAS_OPCIONES = ("vistas", "faltan", "agregar")
SIN_BOTON = {"faltan"} | set(AGRUPADAS) | set(MAS_OPCIONES)
SOLAPAS = {"cambios": (("reimprimir", "🔺 Subieron de precio"), ("cambiosz", "💲 Cambios de Zafiro"), ("suben", "📈 Los que suben")),
           "retiros": (("vencen", "⏰ Vencen"), ("retirar", "⚠️ A retirar")),
           "paraconfirmar": (("dudosos", "❓ Dudosos"), ("confirmar", "📝 Lista a confirmar"), ("sinprecio", "💲 Sin precio"))}


def solapas_disponibles(clave: str) -> list[tuple[str, str]]:
    """Las solapas de un botón juntado que hoy tienen algo para mostrar (y que esta persona puede ver)."""
    dia = botones_del_dia()
    hay = {"reimprimir": "reimprimir" in dia, "dudosos": "dudosos" in dia, "cambiosz": bool(zafiro.cargas()),
           "suben": bool(_suben_lista(listas()[1])), "vencen": _vencen_info(*listas()) is not None}
    return [(c, r) for c, r in SOLAPAS.get(clave, ()) if hay.get(c, True) and herramienta_permitida(c, _nombre_corto())]


def rotulo_menu(clave: str) -> tuple[str, str] | None:
    """(nombre, ayuda) de un botón juntado, con la fecha del cruce; None si hoy no tiene nada."""
    sol = solapas_disponibles(clave)
    if not sol:
        return None
    dia = botones_del_dia()
    if clave == "cambios":
        return dia["reimprimir"] if "reimprimir" in dia else ("Precios que cambiaron", "Cambios de Zafiro y los que suben")
    if clave == "retiros":
        v = _vencen_info(*listas())
        return (f"Carteles a retirar · {_etiqueta_vencen(v, hoy())}" if v else "Carteles a retirar"), "Los que vencen y los que ya vencieron"
    if clave == "paraconfirmar":
        return "Para confirmar", (dia["dudosos"][1] if "dudosos" in dia else "Dudosos, lista a confirmar y sin precio")
    return None


def botones_menu(persona: str | None = None) -> list[tuple[str, str, str]]:
    """Los botones del menú ☰ de Gestión de Precios, en orden: (clave, ícono, nombre con fechas). Los juntados, con
    su fecha; los de "Más opciones" al final (Edu, 30/12/2026)."""
    salida = []
    claves = ["cambios", "retiros", "paraconfirmar"] + [h[0] for h in HERRAMIENTAS
                                                         if h[0] not in SIN_BOTON and h[0] not in SOLAPAS] + list(MAS_OPCIONES)
    hs = {h[0]: h for h in HERRAMIENTAS}
    for c in claves:
        if c == "faltan" or not herramienta_permitida(c, persona):
            continue
        h = hs[c]
        nombre = h[2]
        if c in SOLAPAS:
            r = rotulo_menu(c)
            if r is None:
                continue
            nombre = r[0]
        elif c in BOTONES_PROMO:
            vig = fechas_boton(c)[0]
            nombre = f"{nombre} · {vig}" if vig else nombre
        elif c == "rigen":
            info = _rigen_info(*listas())
            if info is None:
                continue
            nombre = _etiqueta_rigen(info, hoy())
        salida.append((c, h[1], nombre.replace("\u200b", "")))
    return salida


def _con_solapas(clave: str, dibujar: dict) -> None:
    sol = solapas_disponibles(clave)
    if not sol:
        st.info("Por ahora no hay nada para mostrar acá.")
        return
    nombres = dict(sol)
    elegido = st.segmented_control("Qué querés ver", [c for c, _ in sol], default=sol[0][0], key=f"solapa_{clave}",
                                   format_func=lambda c: nombres[c]) or sol[0][0]
    dibujar[elegido]()

# Frasco de perfume propio (Omar, 5/12/2026: labial, esmalte y un perfume para Ofertas Proveedores/Laboratorio).
_SVG_PERFUME = Path(__file__).parent / "imagenes" / "iconos" / "perfume.svg"
ICONO_PERFUME = ("data:image/svg+xml;base64," + base64.b64encode(_SVG_PERFUME.read_bytes()).decode()
                 if _SVG_PERFUME.exists() else "")


def _estilo_herramientas() -> str:
    colores = "\n".join(
        f".st-key-herr_{c} button {{ background: {color} !important; border-color: {color} !important; }}"
        for c, _, _, _, color in HERRAMIENTAS)
    return f"""<style>
.st-key-herramientas_precios [data-testid="stHorizontalBlock"] {{ flex-wrap: nowrap !important; gap: .6rem !important; }}
.st-key-herramientas_precios [data-testid="stColumn"] {{ min-width: 0 !important; flex: 1 1 0 !important; }}
.st-key-herramientas_precios button {{ min-height: 6.2rem; border-radius: 1.1rem; flex-direction: column;
  box-shadow: 0 3px 10px rgba(0, 0, 0, .14); border: none; }}
.st-key-herramientas_precios button:active {{ transform: scale(.97); }}
.st-key-herramientas_precios button p {{ color: #fff !important; font-size: 1.05rem !important; font-weight: 800;
  line-height: 1.2; white-space: normal; }}
.st-key-herramientas_precios button p em {{ display: block; font-style: normal; font-weight: 500; font-size:1rem;
  opacity: .92; margin-top: .25rem; }}
.st-key-herr_escanear button {{ min-height: 5.2rem; }}
.st-key-volver_precios button {{ min-height: 3.4rem; border-radius: 1rem; font-weight: 800; background: #f1f3f6;
  border: 2px solid #c9d1db; }}
.st-key-volver_precios button p {{ font-size: 1.15rem !important; font-weight: 800; }}
.st-key-ir_a_lista button {{ border-radius: .9rem; background: #e4f5f7; border: 1.5px solid #1E9AA8; }}
{colores}
.st-key-herr_prov button p::before {{ content: ""; display: inline-block; width: 1.35em; height: 1.35em;
  vertical-align: -.25em; margin-right: .05em; background: url("{ICONO_PERFUME}") center / contain no-repeat;
  filter: drop-shadow(0 0 1.5px #fff) drop-shadow(0 0 1px #fff); }}
</style>"""


def _ir_a(clave: str | None) -> None:
    st.session_state["herramienta_precios"] = clave


def _lista_del_escaner(con_fotos: bool = False) -> None:
    """Lo escaneado en el menú se va juntando acá para imprimir (Edu, 14/12/2026): un renglón por artículo, con un
    desplegable a los detalles (precio, cantidad, leyenda), y abajo Imprimir / PDF."""
    dia = hoy()
    with st.container(key="lista_compacta"):
        _descarga()
        for it in reversed(_tanda()):  # el último escaneado, arriba
            o = it["oferta"]
            icono = carteles.ICONOS[carteles.estado(o, dia, it["precio"])]
            if o is None:
                titulo = f"{icono} Código {it['codigo']} · falta cargarlo"
            else:
                titulo = (f"{icono} {o.producto} {o.presentacion}".rstrip() + f" · {o.texto_oferta()}"
                          + (f" · ×{copias(it)}" if copias(it) > 1 else ""))
            if (flecha := _flecha_html(it["codigo"] or (o.codigo if o else ""), o, False)):
                st.markdown(flecha, unsafe_allow_html=True)  # 🔺/🔻 a la vista apenas se escanea (Edu, 30/12/2026)
            with st.expander(titulo, key=f"detalle_{it['id']}"):
                _tarjeta(it, con_fotos)


ESTILO_VERIFICADOR = """<style>
.st-key-verificador { background: #fff; border-radius: 1.4rem; box-shadow: 0 4px 18px rgba(0,0,0,.18); overflow: hidden;
  padding: 0 !important; gap: 0 !important; }
.verif-cartel { container-type: inline-size; margin: .8rem; padding: .7rem .6rem 3rem; border-top: 6px double #000; border-bottom: 6px double #000;
  text-align: center; background: #fff; font-family: Arial, Helvetica, sans-serif; color: #000; }
.verif-cartel .nom { font-size: 1.5rem; font-weight: 700; line-height: 1.15; }
.verif-cartel .cod { font-size: 1.15rem; margin-top: .15rem; }
.verif-cartel .reg { font-size: 1.6rem; font-weight: 700; margin-top: .5rem; }
.verif-cartel .pct { font-size: 2.3rem; font-weight: 700; text-decoration: underline; margin-top: .2rem; }
.verif-cartel .pct small { font-size: 1.6rem; }
.verif-cartel .grande { font-size: clamp(2.1rem, 10.5vw, 3.6rem); font-weight: 700; letter-spacing: .03em; line-height: 1.15; white-space: nowrap; }
.verif-cartel .chico { font-size: 1.3rem; font-weight: 700; margin-top: .4rem; }
.verif-cartel .vig { font-size: 1rem; font-weight: 700; margin-top: .5rem; }
.verif-cartel .con-foto { display: flex; align-items: center; gap: .7rem; text-align: left; }
.verif-cuenta { position: absolute; bottom: .6rem; right: .7rem; top: auto; min-width: 2.4rem; height: 2.4rem; border-radius: 1.2rem;
  background: #1E9AA8; color: #fff; font-size: 1.5rem; font-weight: 900; display: flex; align-items: center;
  justify-content: center; padding: 0 .5rem; }
.st-key-verificador { position: relative; }
.verif-nombre { padding: 1.1rem 1.2rem .6rem; font-size: 1.9rem; font-weight: 800; color: #111; line-height: 1.15;
  border-bottom: 3px solid #e3e8ea; }
.verif-nombre small { display: block; font-size: 1rem; font-weight: 600; color: #4a5a60; margin-top: .35rem; }
.verif-precio { container-type: inline-size; margin: 1rem; background: #111; border-radius: 1rem; color: #fff; text-align: center; padding: 1rem .5rem; }
.verif-precio .etiqueta { font-size: 1.1rem; font-weight: 800; color: #f5b800; letter-spacing: .02em; }
.verif-precio .etiqueta.regular { color: #9fe0e8; }
.verif-precio .importe { font-family: Arial, Helvetica, sans-serif; font-size: 3.6rem; font-weight: 900;
  letter-spacing: .04em; line-height: 1.15; word-break: break-word; }
.verif-precio .tachado { font-size: 2.1rem; font-weight: 700; color: #ccc; font-family: Arial, Helvetica, sans-serif; }
.verif-precio .tachado s { text-decoration-thickness: 3px; text-decoration-color: #ff5252; }
.verif-precio .pct-equipo { display: inline-block; margin: .5rem 0 .3rem; padding: .15rem 1.1rem; border-radius: 1rem;
  background: #f5b800; color: #111; font-family: Arial, Helvetica, sans-serif; font-size: 3.4rem; font-weight: 900; line-height: 1.15; }
.verif-precio .pct-equipo small { font-size: 1.1rem; font-weight: 800; letter-spacing: .03em; }
.verif-codigo { margin: 0 1rem .4rem; background: #eef2f4; border-radius: .8rem; text-align: center; padding: .6rem;
  font-size: 1.2rem; color: #445; }
.verif-vigencia { text-align: center; color: #556b70; font-size:1rem; padding-bottom: .8rem; }
.verif-espera { text-align: center; padding: 2.2rem 1rem; color: #156c76; }
.verif-espera .ico { font-size: 4.5rem; line-height: 1.1; }
.verif-espera b { display: block; font-size: 1.9rem; line-height: 1.15; margin-top: .4rem; }
.verif-aviso { margin: 1rem; padding: 1rem; border-radius: 1rem; background: #fff4e5; color: #8a4b00; font-size: 1.3rem;
  font-weight: 700; text-align: center; }
.st-key-pistola_verificador .cabeza-pistola { display: none; }
/* El escáner grande y que llame la atención (Edu, 18/12/2026) */
/* Menos larga (no de lado a lado), más ancha/gruesa y con el dibujo del código de barras (Edu, 18/12/2026) */
.st-key-pistola_verificador { max-width: 620px; margin-left: auto; margin-right: auto; }
.st-key-pistola_verificador .dibujo-barras { text-align: center; padding-bottom: 1.1rem; }
.st-key-pistola_verificador .st-key-pistola [data-baseweb="input"] { min-height: 6.5rem; }
.st-key-pistola_verificador .st-key-pistola { border-width: 4px; padding: 1.4rem 1.2rem 1.6rem !important;
  animation: latido 1.6s ease-in-out infinite; }
.st-key-pistola_verificador .st-key-pistola input { font-size: 2.1rem !important; min-height: 6.5rem; }
.st-key-pistola_verificador .st-key-pistola input::placeholder { font-size: 1.25rem; font-weight: 700; color: #156c76; }
@keyframes latido { 0%, 100% { box-shadow: 0 0 0 0 rgba(30,154,168,.55); } 50% { box-shadow: 0 0 0 10px rgba(30,154,168,0); } }
</style>"""

SEGUNDOS_VERIFICADOR = 3
# Decoración navideña (Edu, 18/12/2026): para sacarla después de las fiestas, FESTIVO = False.
# Se apaga solo después del 6/1/2027 (Edu, 31/12/2026); para apagarla antes, poné False.
import datetime as _dt
FESTIVO = (_dt.datetime.now(_dt.timezone(_dt.timedelta(hours=-3))).date() <= _dt.date(2027, 1, 6))
LOGO_PUBLICO = ""  # lo arma app.py: "Farmacia La Esquina · Sucursal MITRE" (va debajo del reloj en las consultas de precios)
_CINTA_FESTIVA = (
    '<style>.cinta-fiestas{position:relative;overflow:hidden;isolation:isolate;border-radius:14px;margin-bottom:.5rem;text-align:center;'
    'padding:1rem .5rem;color:#fff;font-weight:800;font-size:1.3rem;background:#12301d;text-shadow:0 2px 6px rgba(0,0,0,.55)}'
    # Fondo difuso, como una foto fuera de foco: luces (bokeh) rojas, doradas y verdes
    '.cinta-fiestas:before{content:"";position:absolute;inset:-24px;z-index:-2;filter:blur(10px);'
    'background:radial-gradient(circle at 8% 35%,#ff5252 0 16px,transparent 17px),radial-gradient(circle at 22% 75%,#ffd54f 0 12px,transparent 13px),'
    'radial-gradient(circle at 38% 25%,#66bb6a 0 18px,transparent 19px),radial-gradient(circle at 55% 70%,#ff8a65 0 14px,transparent 15px),'
    'radial-gradient(circle at 70% 30%,#ffd54f 0 17px,transparent 18px),radial-gradient(circle at 85% 72%,#ff5252 0 15px,transparent 16px),'
    'radial-gradient(circle at 95% 28%,#81c784 0 13px,transparent 14px),linear-gradient(100deg,#7f1d1d,#14532d)}'
    # Motivos navideños borrosos encima
    '.cinta-fiestas:after{content:"🎄 ❄️ 🎁 ⭐ 🎄 ❄️ 🎁 ⭐ 🎄";position:absolute;inset:0;z-index:-1;display:flex;align-items:center;justify-content:space-around;'
    'font-size:2.3rem;opacity:.42;filter:blur(2.5px);white-space:nowrap;overflow:hidden}</style>'
    '<div class="cinta-fiestas">¡Felices Fiestas!</div>')
_PIE_FESTIVO = ('<div style="text-align:center;color:#c62828;font-weight:700;margin-top:.5rem">'
                '❄️ Una Navidad llena de salud ❄️</div>')
# Al entrar, el cursor va solo a la caja de escanear (Edu, 18/12/2026); en el celular también.
_SCRIPT_FOCO_INICIAL = """<script>
const doc = window.parent.document, w = window.parent;
const tactil = !!(w.matchMedia && w.matchMedia('(pointer: coarse)').matches);
function caja() { return doc.querySelector('.st-key-pistola input'); }
function libre() {
  const a = doc.activeElement;
  if (w.__notasEscribiendo) return false;
  return !a || a === doc.body || a === doc.documentElement || !/^(INPUT|TEXTAREA|SELECT|BUTTON|A|SUMMARY)$/.test(a.tagName);
}
function enfocar() { const c = caja(); if (c && libre()) { w.focus(); c.focus({preventScroll: true}); return true; } return false; }
// Al entrar: reintenta unos 15 segundos (en la nube la caja puede tardar en aparecer).
let n = 0;
const t = setInterval(() => {
  const c = caja(), a = doc.activeElement;
  const escribiendo = (a && a !== doc.body && !a.closest('.st-key-pistola') && /^(INPUT|TEXTAREA|SELECT)$/.test(a.tagName)) || !!w.__notasEscribiendo;
  if (c && !escribiendo) { w.focus(); c.focus({preventScroll: true}); if (doc.activeElement === c) clearInterval(t); }
  if (++n > 60) clearInterval(t);
}, 250);
// En la PC, si el cursor quedó en el aire (se hizo clic en el fondo, o la ventana recién se abrió) y se
// escribe o escanea, el cursor va solo a la caja (Edu, 18/12/2026: "no está el cursor para escanear").
if (!tactil) {
  if (w.__foco_ini) {
    doc.removeEventListener('keydown', w.__foco_ini[0], true);
    doc.removeEventListener('pointerup', w.__foco_ini[1], true);
    w.removeEventListener('focus', w.__foco_ini[2], true);
  }
  const al_tecla = (e) => { if (!e.ctrlKey && !e.metaKey && !e.altKey) enfocar(); };
  const al_clic = (e) => { if (!e.target.closest || !e.target.closest('input,textarea,select,button,a,[role=button],[data-testid=stFileUploader]')) setTimeout(enfocar, 0); };
  const al_ventana = () => setTimeout(enfocar, 0);
  w.__foco_ini = [al_tecla, al_clic, al_ventana];
  doc.addEventListener('keydown', al_tecla, true);
  doc.addEventListener('pointerup', al_clic, true);
  w.addEventListener('focus', al_ventana, true);
}
</script>"""


def _cinta() -> None:
    """La cinta festiva ahora va arriba de todo, sobre el logo, en todas las pantallas (la pone app.py)."""
    return


def _foco_inicial() -> None:
    if not st.session_state.get("_foco_inicial"):
        st.session_state["_foco_inicial"] = True
        components.html(_SCRIPT_FOCO_INICIAL, height=0)
# Edu, 23/12/2026: reloj y encabezado del Asistente en una sola línea (también en el celular); con un QR a la vista el
# reloj vuelve a ocupar todo el ancho (clase "grande", la pone el propio reloj).
ESTILO_RELOJ_Y_ASISTENTE = """<style>
.st-key-consultas { flex-flow: row wrap !important; align-items: center; column-gap: .8rem; }
.st-key-consultas > * { flex: 1 1 100%; min-width: 0; }
.st-key-consultas > :has(> .st-key-reloj_visible) { flex: 0 0 auto; width: auto !important; }
.st-key-consultas > :has(> .st-key-encabezado_asistente) { flex: 1 1 100%; width: auto !important; }  /* renglón finito arriba del buscador (Edu, 24/12/2026) */
.st-key-consultas > :has(> .st-key-icono_qr) { flex: 0 0 auto; width: 166px !important; }  /* ícono de los QR (Edu, 24/12/2026): al lado del reloj, del MISMO tamaño (Edu, 27/12/2026) */
/* Reloj a la izquierda y QR a la derecha en la MISMA línea (también en el celular): lo demás va debajo, aunque esté antes en la pantalla. */
.st-key-consultas > * { order: 3; }
.st-key-consultas > :has(> .st-key-reloj_visible), .st-key-consultas .st-key-ofertas_clientes { order: 1; }
.st-key-consultas > :has(> .st-key-icono_qr) { order: 2; }
.st-key-consultas > :has(> .st-key-reloj_visible[style*="display: none"]) { display: none !important; }  /* mientras la oferta ocupa su lugar, el reloj no deja un hueco */
@media (max-width: 640px) {
  .st-key-consultas { column-gap: 0 !important; }
  .st-key-consultas > :has(> .st-key-reloj_visible):not(:has(> .st-key-reloj_visible.grande)), .st-key-consultas > :has(> .st-key-icono_qr),
  .st-key-consultas .st-key-ofertas_clientes { flex: 0 0 50% !important; max-width: 166px; min-width: 0; width: auto !important; }
  .st-key-consultas .st-key-reloj_visible:not(.grande) iframe, .st-key-consultas .st-key-ofertas_clientes iframe { width: 100% !important; }
  [data-testid="stMainBlockContainer"] { padding-bottom: 7rem !important; }  /* el ícono del chat no tapa el escáner al llegar al final */
  .st-key-chat_flotante { bottom: 10px !important; }
}
.st-key-icono_qr button { padding: .15rem .5rem; min-height: 0; }
.st-key-consultas .st-key-icono_qr button { padding: .4rem .8rem; font-size: 1.15rem; }
.st-key-consultas .st-key-icono_qr button::before { width: 3.6rem !important; height: 2rem !important; }
.st-key-consultas .st-key-icono_qr .qr-iconos svg { width: 1.7rem; height: 1.7rem; }
.st-key-consultas .st-key-icono_qr .qr-texto { font-size:1rem; }
.st-key-consultas .st-key-reloj_visible [data-testid="stElementContainer"] { flex: 0 0 auto !important; height: auto !important; }
.st-key-consultas .st-key-reloj_visible iframe { width: 166px !important; height: 222px !important; }  /* reloj más grande + mini íconos y nota "Tocá › para ver más" abajo (Edu, 24/12/2026) */
.st-key-consultas > :has(> .st-key-reloj_visible.grande) { flex: 1 1 100%; }
.st-key-consultas .st-key-reloj_visible.grande iframe { width: 100% !important; height: 320px !important; }
.st-key-consultas .st-key-encabezado_asistente img { height: 1.6rem !important; width: 1.6rem !important; padding: .15rem !important; }
.st-key-consultas .st-key-encabezado_asistente [data-testid="stMarkdownContainer"] > div { margin-bottom: 0 !important; gap: .45rem !important; }
.st-key-consultas .st-key-encabezado_asistente [style*="1.2rem"] { font-size:1rem !important; }
.st-key-consultas .st-key-encabezado_asistente [style*=".85rem"] { display: none !important; }
/* PC (Edu, 27/12/2026): reloj y QR a la izquierda y el Asistente (encabezado, buscador y accesos rápidos) a su derecha, en vez de
   debajo: la tarjeta se achica a la mitad y el escáner entra sin deslizar. En el celular sigue como estaba (uno debajo del otro). */
@media (min-width: 1100px) { .st-key-consultas { column-gap: 1.6rem; } }
/* Ojo: NO usar container-type en un ancestro: vuelve "relativo" todo lo que es position: fixed (ofertas del QR, calculadora, chat) */
@media (min-width: 1100px) {
  /* Edu, 28/12/2026: reloj a la izquierda, Asistente con la búsqueda en el medio y QR a la derecha, con aire entre los tres. */
  .st-key-consultas { display: grid !important; grid-template-columns: auto minmax(0, 1fr) auto; column-gap: 2rem; align-items: center; align-content: center; }
  .st-key-consultas > :has(> .st-key-reloj_visible) { grid-column: 1; grid-row: 1 / span 4; }
  .st-key-consultas:not(:has(.st-key-ofertas_faltante_caja)):not(:has(.st-key-reloj_visible.grande)) .st-key-encabezado_asistente { margin-top: 2.6rem; }  /* el bloque del Asistente queda centrado frente al reloj, como en Mostrador */
  .st-key-consultas > :has(> .st-key-icono_qr) { grid-column: 3; grid-row: 1 / span 4; justify-self: end; }
  .st-key-consultas > :not(:has(> .st-key-reloj_visible)):not(:has(> .st-key-icono_qr)) { grid-column: 2; min-width: 0; }
  /* Reloj desplegado con la flecha ›: ocupa su renglón y el resto baja, sin montarse. */
  .st-key-consultas > :has(> .st-key-reloj_visible.grande) { grid-column: 1 / -1; grid-row: auto; }
  .st-key-consultas:has(.st-key-reloj_visible.grande) > :not(:has(> .st-key-reloj_visible)) { grid-column: 1 / -1; }
  .st-key-consultas:has(.st-key-reloj_visible.grande) > :has(> .st-key-icono_qr) { grid-row: auto; grid-column: 1 / -1; order: 99; justify-self: center; }
}
</style>"""
def reloj_se_esconde() -> None:
    """Edu, 24/12/2026: el reloj ya NO se esconde al usar el Asistente (ni al tocar el QR): con el encabezado en un renglón
    finito hay lugar de sobra. Queda la función vacía porque app.py la llama."""
    return


_RELOJ = """<div id="raiz" style="font-family:Arial,Helvetica,sans-serif;display:flex;justify-content:center;zoom:.71">
<div style="position:relative;width:230px;height:230px">
<div id="vista-reloj" style="position:relative;overflow:hidden;width:230px;height:230px;border-radius:50%;box-sizing:border-box;border:2px solid rgba(21,108,118,.35);
 background:radial-gradient(circle at 30% 25%,rgba(255,255,255,.85),rgba(255,255,255,.35));box-shadow:0 6px 18px rgba(21,108,118,.18);
 display:flex;flex-direction:column;align-items:center;justify-content:center;color:#156c76;text-align:center">
<div id="cielo" aria-hidden="true"></div>
<div id="f" style="font-size:19px;font-weight:800;letter-spacing:3px;color:#37474f"></div>
<div style="line-height:1;margin:2px 0"><span id="h" style="font-size:56px;font-weight:900;letter-spacing:0"></span><span id="s" style="font-size:17px;font-weight:700;color:#4a5a60"></span></div>
<div id="c" style="font-size:20px;font-weight:700;color:#33691E;min-height:26px"></div>
<div id="t" style="line-height:1.15;margin-top:2px"><div id="te" style="font-size:16px;font-weight:700;color:#8a5a2b"></div>
<div id="tf" style="display:none;align-items:center;justify-content:center;gap:6px">
<svg id="arena" width="22" height="26" viewBox="0 0 24 28" aria-hidden="true">
<polygon class="a-arriba" points="7.5,5 16.5,5 12,13" fill="#E8A33D"/>
<polygon class="a-abajo" points="12,17 7,23.5 17,23.5" fill="#E8A33D"/>
<line class="a-hilo" x1="12" y1="13" x2="12" y2="23" stroke="#E8A33D" stroke-width="1.4" stroke-dasharray="2 2"/>
<path d="M5 3H19M5 25H19M6 4L12 14L6 24M18 4L12 14L18 24" fill="none" stroke="#C2570C" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
</svg>
<div id="tc" style="font-size:20px;font-weight:800;color:#C2570C"></div></div></div></div>
__QRS__
<button id="atras" type="button" aria-label="Volver atrás" onclick="anterior()"
 style="display:none;position:absolute;left:2px;top:176px;width:46px;height:46px;border-radius:50%;border:2px solid rgba(21,108,118,.55);
 background:#fff;color:#156c76;font-size:30px;font-weight:900;line-height:1;cursor:pointer;box-shadow:0 2px 8px rgba(21,108,118,.3);padding:0">&#8249;</button>
<button id="flecha" type="button" aria-label="Cambiar: reloj, calculadora, calendario, notas" onclick="siguiente()"
 style="position:absolute;right:2px;top:176px;width:46px;height:46px;border-radius:50%;border:2px solid rgba(21,108,118,.55);
 background:#fff;color:#156c76;font-size:30px;font-weight:900;line-height:1;cursor:pointer;box-shadow:0 2px 8px rgba(21,108,118,.3);padding:0">&#8250;</button>
</div></div>
<div id="minis" style="display:flex;justify-content:center;gap:10px;margin-top:5px"></div>
<div id="pista" style="text-align:center;font:700 11px Arial,Helvetica,sans-serif;color:#4f6b70;margin-top:3px;white-space:nowrap">Tocá &#8250; para ver más</div>
<style>
/* Arena de tiempo animada del contador de turno (Edu, 19/12/2026): la arena baja, se da vuelta y vuelve a empezar */
#arena { animation: a-giro 5s ease-in-out infinite; }
#arena .a-arriba, #arena .a-abajo { transform-box: fill-box; transform-origin: 50% 100%; }
#arena .a-arriba { animation: a-sube 5s linear infinite; }
#arena .a-abajo { animation: a-baja 5s linear infinite; }
#arena .a-hilo { animation: a-cae 5s linear infinite; }
@keyframes a-giro { 0%, 88% { transform: rotate(0deg); } 100% { transform: rotate(180deg); } }
@keyframes a-sube { 0% { transform: scaleY(1); } 88%, 100% { transform: scaleY(0); } }
@keyframes a-baja { 0% { transform: scaleY(0); } 88%, 100% { transform: scaleY(1); } }
@keyframes a-cae { 0% { stroke-dashoffset: 0; opacity: 1; } 86% { stroke-dashoffset: -16; opacity: 1; } 88%, 100% { stroke-dashoffset: -16; opacity: 0; } }
</style>
<script>
const TURNOS = __TURNOS__;  // [[inicio, fin], ...] en milisegundos: los turnos de quien se identificó (vacío si nadie)
function dos(n) { return String(n).padStart(2, '0'); }
// Cuánto falta para que termine el turno que está en curso o para que empiece el próximo (Edu, 19/12/2026).
function turno() {
  const ahora = Date.now(), z = {timeZone: 'America/Argentina/Buenos_Aires'};
  const e = document.getElementById('te'), c = document.getElementById('tc');
  const actual = TURNOS.find(t => ahora >= t[0] && ahora < t[1]);
  const proximo = actual ? null : TURNOS.find(t => t[0] > ahora);
  const fila = document.getElementById('tf');
  if (!actual && !proximo) { e.textContent = ''; c.textContent = ''; fila.style.display = 'none'; return; }
  fila.style.display = 'flex';
  const falta = (actual ? actual[1] : proximo[0]) - ahora;
  if (actual) e.textContent = 'Termina tu turno en';
  else e.textContent = falta >= 86400000 ? 'Tu próximo turno' : 'Empieza tu turno en';
  if (falta >= 86400000) {
    const d = new Date(proximo[0]);
    c.textContent = d.toLocaleDateString('es-AR', {...z, weekday: 'short', day: 'numeric'}).replace('.', '') + ' ' +
      d.toLocaleTimeString('es-AR', {...z, hour: '2-digit', minute: '2-digit', hour12: false});
    c.style.fontSize = '16px';
  } else {
    const t = Math.floor(falta / 1000);
    c.textContent = dos(Math.floor(t / 3600)) + ':' + dos(Math.floor(t % 3600 / 60)) + ':' + dos(t % 60);
    c.style.fontSize = '20px';
  }
}
// Flecha ›: reloj → calculadora → calendario → notas rápidas → reloj (Edu, 24/12/2026; los QR pasaron a su propio ícono)
const VISTAS = __VISTAS__;
let vista = 0;
// Mini íconos de lo que hay detrás de la flecha (Edu, 24/12/2026): tocar uno va directo a esa cara.
const MINI = {'vista-calculadora': ['🧮', 'Calculadora'], 'vista-calendario': ['📅', 'Calendario'], 'vista-notas': ['📝', 'Notas']};
document.getElementById('minis').innerHTML = VISTAS.map((id, i) => MINI[id] ? '<button type="button" title="' + MINI[id][1] + '" aria-label="' + MINI[id][1] +
  '" onmousedown="event.preventDefault()" onclick="mostrar(' + i + ')" style="width:30px;height:30px;border-radius:50%;border:1.5px solid rgba(21,108,118,.45);' +
  'background:#fff;font-size:16px;line-height:1;padding:0;cursor:pointer;box-shadow:0 1px 4px rgba(21,108,118,.25)">' + MINI[id][0] + '</button>' : '').join('');
// Si la app vuelve a dibujar el reloj (por ejemplo al guardar una nota) se queda en la misma cara (hasta 1 minuto después).
let guardada = null;
try { guardada = JSON.parse(window.parent.sessionStorage.getItem('relojCara') || 'null'); } catch (e) {}
function mostrar(n) {
  const veniaDeHerramienta = VISTAS[vista] === 'vista-calculadora' || VISTAS[vista] === 'vista-calendario';
  vista = n;
  if (VISTAS[n] === 'vista-calculadora') calcUso = Date.now();  // abierta: el teclado ya responde
  VISTAS.forEach((id, i) => { document.getElementById(id).style.display = i === vista ? 'flex' : 'none'; });
  // Con un QR a la vista el reloj se agranda (Edu, 21/12/2026) hasta que se toque otra cosa de la app.
  const grande = vista > 0;
  try { if (grande) window.parent.sessionStorage.setItem('relojCara', JSON.stringify({id: VISTAS[vista], t: Date.now()})); else window.parent.sessionStorage.removeItem('relojCara'); } catch (e) {}
  let caja = null, enAsistente = false;
  try { caja = window.frameElement.closest('.st-key-reloj_visible'); enAsistente = !!(caja && caja.closest('.st-key-consultas')); } catch (e) {}
  let esquina = false;
  try { esquina = !!window.frameElement.closest('.st-key-fila_flechas'); } catch (e) {}
  // En la esquina (Consulta clientes) se achica para entrar en el hueco de la derecha de las flechas: se ajusta al ancho
  // de la columna (celular o PC a pantalla completa).
  let zAlto = 9;  // en PC el alto de la pantalla manda (Edu, 27/12/2026): el reloj ocupa ~22 % del alto
  try { if (window.parent.innerWidth >= 900) zAlto = window.parent.innerHeight * .22 / 230; } catch (e) {}
  const zEsquina = Math.max(.42, Math.min(.85, (window.innerWidth || 120) / 236, zAlto));
  const z = grande ? (esquina ? 1.15 : 1.3) : (enAsistente ? .7 : (esquina ? zEsquina : .71));  // en el recuadro del Asistente va chico, en el mismo renglón
  document.getElementById('raiz').style.zoom = z;
  document.getElementById('atras').style.display = grande ? 'block' : 'none';
  document.getElementById('pista').style.display = grande ? 'none' : 'block';  // Edu, 24/12/2026: la nota va solo con el reloj a la vista
  document.getElementById('minis').style.display = grande ? 'none' : 'flex';
  try {
    if (caja) { caja.classList.toggle('grande', grande); }
    if (!enAsistente && !(esquina && grande)) { window.frameElement.style.height = Math.round((esquina ? 252 : 246) * z) + (grande ? 0 : 56) + 'px'; }  // reloj suelto (Consulta clientes)
  } catch (e) {}
  armar();
  if (n === 0 && veniaDeHerramienta && typeof devolverFoco === 'function') devolverFoco();  // el cursor vuelve al escáner
}
function siguiente() { mostrar((vista + 1) % VISTAS.length); }
function anterior() { mostrar((vista + VISTAS.length - 1) % VISTAS.length); }
// 1 minuto sin usar los QR: vuelve solo al reloj (Edu, 21/12/2026)
let reposo = null;
function armar() { clearTimeout(reposo); if (vista > 0) reposo = setTimeout(() => mostrar(0), 60000); }
document.addEventListener('pointerdown', armar, true);
document.addEventListener('keydown', armar, true);
// Tocar cualquier otra cosa de la app (fuera del reloj) lo vuelve a su tamaño normal.
try {
  const w = window.parent;
  if (w.__relojAtras) w.document.removeEventListener('pointerdown', w.__relojAtras, true);
  w.__relojAtras = () => { if (vista > 0) mostrar(0); };
  w.document.addEventListener('pointerdown', w.__relojAtras, true);
} catch (e) {}
function tic() {
  const d = new Date(), z = {timeZone: 'America/Argentina/Buenos_Aires'};
  const t = d.toLocaleTimeString('es-AR', {...z, hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: false});
  document.getElementById('h').textContent = t.slice(0, 5);
  document.getElementById('s').textContent = ':' + t.slice(6, 8);
  // "VIE 18 DIC" arriba y la hora abajo (Edu, 19/12/2026)
  const dia = d.toLocaleDateString('es-AR', {...z, weekday: 'short'}).replace('.', '');
  const num = d.toLocaleDateString('es-AR', {...z, day: 'numeric'});
  const mes = d.toLocaleDateString('es-AR', {...z, month: 'short'}).replace('.', '');
  document.getElementById('f').textContent = (dia + ' ' + num + ' ' + mes).toUpperCase();
}
tic(); turno(); setInterval(function () { tic(); turno(); }, 1000);
mostrar(0);
if (guardada && Date.now() - guardada.t < 60000 && VISTAS.indexOf(guardada.id) > 0) mostrar(VISTAS.indexOf(guardada.id));
// El reloj de la esquina se re-mide un instante después (el celular termina de acomodar las columnas)
setTimeout(() => { if (vista === 0) mostrar(0); }, 400); setTimeout(() => { if (vista === 0) mostrar(0); }, 1500);
__CLIMA__
(function(){ const r = document.getElementById('raiz'); if (!r) return;
  function ajustar(){ r.style.zoom = Math.min(.71, Math.max(.4, (window.innerWidth - 2) / 230)); }  // en el celular angosto, el reloj entra en media fila
  ajustar(); window.addEventListener('resize', ajustar); })();
</script>"""
# Cielo animado dentro del reloj (Edu, 27/12/2026): fondo según el momento del día (amanecer, día, atardecer, noche, con el
# sol o la luna recorriendo el cielo) y el clima de Santiago del Estero (nubes, niebla, llovizna, lluvia, tormenta con rayos).
# Todo corre en el navegador con CSS; si no hay datos del clima usa un horario de verano aproximado y cielo despejado.
_CIELO = """
let CODE = 0, TEMP = 20, SR = 390, SS = 1170;  // amanecer y atardecer (minutos del día); los reemplaza el clima real
function minAhora() {
  const p = new Intl.DateTimeFormat('en-GB', {timeZone: 'America/Argentina/Buenos_Aires', hour: '2-digit', minute: '2-digit', hour12: false}).formatToParts(new Date());
  return (+p.find(x => x.type === 'hour').value % 24) * 60 + +p.find(x => x.type === 'minute').value;
}
function fase() {
  const m = minAhora();
  if (Math.abs(m - SR) <= 40) return 'amanecer';
  if (Math.abs(m - SS) <= 40) return 'atardecer';
  return (m > SR && m < SS) ? 'dia' : 'noche';
}
function tipoClima(c) {
  if (c <= 1) return 'sereno'; if (c === 2) return 'parcial'; if (c === 45 || c === 48) return 'niebla';
  if (c >= 51 && c <= 57) return 'llovizna'; if ((c >= 61 && c <= 67) || (c >= 80 && c <= 82)) return 'lluvia';
  if (c >= 95) return 'tormenta'; return 'nublado';
}
const CIELOS = {
  dia: ['#5fb8f5', '#cfeeff'], amanecer: ['#7f8fd6', '#ffb27a'], atardecer: ['#5b4b99', '#ff8a5c'], noche: ['#0a1630', '#27457d'],
  gris: ['#8fa3b0', '#dce5ea'], lluvia: ['#6b838f', '#b4c3cb'], tormenta: ['#2f3d46', '#5f7380']
};
let cieloClave = '';
function pintarCielo() {
  const el = document.getElementById('cielo'), caja = document.getElementById('vista-reloj');
  if (!el || !caja) return;
  const f = fase(), w = tipoClima(CODE), m = minAhora();
  // Posición del sol (de día) o de la luna (de noche) sobre un arco: sale a la izquierda y se pone a la derecha.
  const largoDia = SS - SR, p = f === 'noche'
    ? Math.min(1, ((m >= SS ? m - SS : m + 1440 - SS)) / (1440 - largoDia))
    : Math.max(0, Math.min(1, (m - SR) / largoDia));
  const x = 14 + 72 * p, y = 74 - 56 * Math.sin(Math.PI * p);
  const tapado = (w === 'nublado' || w === 'lluvia' || w === 'llovizna' || w === 'tormenta' || w === 'niebla');
  const calor = (TEMP > 40 && w !== 'lluvia' && w !== 'tormenta') ? 2 : (TEMP > 35 && w !== 'lluvia' && w !== 'tormenta' ? 1 : 0);  // Edu, 27/12/2026: más de 35° = mucho calor; más de 40° = exagerado
  const frio = TEMP < 10;  // Edu, 27/12/2026: menos de 10° ya es helada en Santiago: nieve y un pingüino con bufanda
  const clave = [f, w, calor, frio, Math.round(p * 100)].join('|');
  if (clave === cieloClave) return;
  cieloClave = clave;
  let col = CIELOS[f];
  if (f !== 'noche') { if (w === 'tormenta') col = CIELOS.tormenta; else if (w === 'lluvia' || w === 'llovizna') col = CIELOS.lluvia; else if (w === 'nublado' || w === 'niebla') col = CIELOS.gris; }
  else if (w === 'tormenta') col = ['#05080f', '#26323f'];
  if (calor && f !== 'noche') col = calor === 2 ? ['#d8431c', '#ffb43a'] : ['#f08a2c', '#ffd27a'];
  else if (calor) col = calor === 2 ? ['#2a0d0d', '#8a2a14'] : ['#1a1026', '#6a2a2a'];
  if (frio) col = f === 'noche' ? ['#0a1a36', '#40639a'] : ['#8ec5ee', '#eef8ff'];
  const oscuro = f === 'noche' || w === 'tormenta';
  caja.classList.toggle('oscuro', oscuro);
  const nubeCol = oscuro ? (w === 'tormenta' ? '#46525c' : '#56688c') : (w === 'tormenta' ? '#6d7e88' : (w === 'lluvia' || w === 'llovizna' ? '#a7b6be' : (w === 'nublado' ? '#e9eef1' : '#ffffff')));
  const cant = {sereno: 0, parcial: 2, nublado: 4, niebla: 0, llovizna: 3, lluvia: 4, tormenta: 5}[w];
  let h = '<div class="cl-fondo" style="background:linear-gradient(180deg,' + col[0] + ',' + col[1] + ')"></div>';
  if (f === 'noche' && !(w === 'lluvia' || w === 'tormenta' || w === 'llovizna')) {
    for (let i = 0; i < 16; i++) {
      const a = (i * 53 % 100), b = (i * 37 % 62), t = (i % 3) + 1.5;
      h += '<i class="cl-est" style="left:' + a + '%;top:' + b + '%;width:' + t + 'px;height:' + t + 'px;animation-delay:-' + (i * 0.7).toFixed(1) + 's;opacity:' + (tapado ? .35 : 1) + '"></i>';
    }
  }
  if (f === 'noche') h += '<div class="cl-luna" style="left:' + x + '%;top:' + y + '%;opacity:' + (tapado ? .45 : 1) + '"></div>';
  else h += '<div class="cl-sol' + (f === 'dia' ? '' : ' bajo') + (calor ? ' grande' : '') + '" style="left:' + x + '%;top:' + y + '%;opacity:' + (tapado ? .4 : 1) + '">' +
    (calor === 2 ? '<i class="cl-sudor" style="left:22%"></i><i class="cl-sudor" style="left:70%;animation-delay:-.6s"></i><i class="cl-sudor" style="left:46%;animation-delay:-1.1s"></i>' : '') + '</div>';
  if (f === 'amanecer' || f === 'atardecer') h += '<div class="cl-horizonte"></div>';
  for (let i = 0; i < cant; i++) {
    const ancho = 46 + (i * 17 % 30), alto = 10 + (i * 7 % 6), arriba = 6 + (i * 29 % 62), dur = 38 + (i * 13 % 30);
    h += '<div class="cl-nube" style="width:' + ancho + 'px;height:' + alto + 'px;top:' + arriba + '%;background:' + nubeCol +
         ';animation-duration:' + dur + 's;animation-delay:-' + (i * 11 % dur) + 's;opacity:' + (w === 'parcial' ? .9 : .95) + '"></div>';
  }
  if (w === 'niebla') for (let i = 0; i < 4; i++) h += '<div class="cl-niebla" style="top:' + (22 + i * 17) + '%;animation-duration:' + (14 + i * 5) + 's;animation-delay:-' + (i * 4) + 's"></div>';
  const gotas = frio ? 0 : ({llovizna: 10, lluvia: 22, tormenta: 28}[w] || 0);
  for (let i = 0; i < gotas; i++) {
    h += '<i class="cl-gota" style="left:' + ((i * 41 % 100) + 1) + '%;animation-duration:' + (w === 'llovizna' ? 1.3 : .75 + (i % 4) * .08).toFixed(2) + 's;animation-delay:-' + ((i * 0.37) % 1.2).toFixed(2) + 's"></i>';
  }
  if (frio) {  // nieve cayendo y, cada tanto, un pingüino con bufanda cruzando por una franja finita abajo
    for (let i = 0; i < 24; i++) h += '<i class="cl-copo" style="left:' + ((i * 37 % 100) + 1) + '%;width:' + (3 + i % 3) + 'px;height:' + (3 + i % 3) + 'px;animation-duration:' + (3.2 + (i % 5) * .6).toFixed(1) + 's;animation-delay:-' + ((i * 0.53) % 4).toFixed(2) + 's"></i>';
    h += '<div class="cl-nieve"></div><div class="cl-ping"><span>&#128039;</span><u></u></div>';
  }
  if (w === 'tormenta') h += '<div class="cl-rayo"></div>';
  if (calor) {  // aire que ondula; con más de 40° además llamitas y un termómetro a punto de explotar
    for (let i = 0; i < 3; i++) h += '<div class="cl-onda" style="bottom:' + (6 + i * 9) + '%;animation-delay:-' + (i * 0.6) + 's"></div>';
    if (calor === 2) {
      for (let i = 0; i < 6; i++) h += '<i class="cl-llama" style="left:' + (10 + i * 15) + '%;animation-delay:-' + (i * 0.23).toFixed(2) + 's">&#128293;</i>';
      h += '<div class="cl-termo"><b></b></div><div class="cl-igua"><span>&#129422;</span><em>&#128293;</em></div>';  // la iguana cruza cada tanto: le quema el piso
    }
  }
  el.innerHTML = h;
  fondoPagina(f, w, calor, frio, x, y, col, tapado, clave);
}
// Fondo difuminado detrás de TODA la pantalla (Edu, 27/12/2026): una capa fija muy tenue entre el fondo de la app y el contenido
// (los paneles con texto, precios y campos conservan su fondo). No captura toques ni cambia tamaños. Los animales van por el borde de abajo.
const FONDO_CSS = `#cielo-fondo { position:fixed; inset:0; z-index:0; pointer-events:none; overflow:hidden; contain:strict; }
#cielo-fondo .fp-c { position:absolute; inset:0; }
#cielo-fondo .fp-c > * { filter:blur(1.5px); }
#cielo-fondo.quieto *, #cielo-fondo.quieto { animation-play-state:paused !important; }
#cielo-fondo .fp-sol { position:absolute; width:120px; height:120px; margin:-60px 0 0 -60px; border-radius:50%; background:radial-gradient(circle,#fff6c4,#ffcf4d 60%,rgba(255,190,40,0)); animation:fp-pulso 6s ease-in-out infinite; }
#cielo-fondo .fp-sol.grande { width:200px; height:200px; margin:-100px 0 0 -100px; background:radial-gradient(circle,#fff0b0,#ff9f1c 60%,rgba(255,120,20,0)); }
#cielo-fondo .fp-luna { position:absolute; width:80px; height:80px; margin:-40px 0 0 -40px; border-radius:50%; background:#f7f4d4; box-shadow:0 0 40px 14px rgba(247,244,212,.5); }
#cielo-fondo .fp-nube { position:absolute; left:0; height:34px; border-radius:30px; animation:fp-viaja linear infinite; }
#cielo-fondo .fp-nube:before, #cielo-fondo .fp-nube:after { content:''; position:absolute; background:inherit; border-radius:50%; }
#cielo-fondo .fp-nube:before { left:14%; top:-55%; width:42%; height:150%; }
#cielo-fondo .fp-nube:after { left:46%; top:-35%; width:34%; height:120%; }
#cielo-fondo .fp-gota { position:absolute; top:-30px; width:2px; height:20px; background:#cfe6ff; transform:rotate(12deg); animation:fp-cae linear infinite; }
#cielo-fondo .fp-copo { position:absolute; top:-10px; border-radius:50%; background:#fff; animation:fp-nevar linear infinite; }
#cielo-fondo .fp-est { position:absolute; border-radius:50%; background:#fff; animation:fp-brillo 3s ease-in-out infinite; }
#cielo-fondo .fp-niebla { position:absolute; left:-10vw; width:120vw; height:60px; border-radius:30px; background:rgba(255,255,255,.7); animation:fp-niebla ease-in-out infinite alternate; }
#cielo-fondo .fp-ani { position:absolute; left:0; bottom:6px; font-size:34px; line-height:1; }
#cielo-fondo .fp-ping { animation:fp-cruza-ping 40s linear infinite; }
#cielo-fondo .fp-igua { animation:fp-cruza-igua 28s linear infinite; }
#cielo-fondo .fp-llama { position:absolute; bottom:-6px; font-size:30px; animation:fp-llamear .5s ease-in-out infinite alternate; }
@keyframes fp-viaja { from { transform:translateX(-300px); } to { transform:translateX(110vw); } }
@keyframes fp-cae { from { transform:translateY(0) rotate(12deg); } to { transform:translateY(112vh) rotate(12deg); } }
@keyframes fp-nevar { from { transform:translate(0,0); } to { transform:translate(40px,112vh); } }
@keyframes fp-brillo { 0%, 100% { opacity:.25; } 50% { opacity:1; } }
@keyframes fp-niebla { from { transform:translateX(-4vw); } to { transform:translateX(4vw); } }
@keyframes fp-pulso { 0%, 100% { transform:scale(1); } 50% { transform:scale(1.07); } }
@keyframes fp-llamear { from { transform:scale(.85,.9); } to { transform:scale(1.15,1.2); } }
@keyframes fp-cruza-ping { 0% { transform:translateX(105vw); } 25% { transform:translateX(-60px); } 100% { transform:translateX(-60px); } }
@keyframes fp-cruza-igua { 0% { transform:translateX(-60px); } 22% { transform:translateX(105vw); } 100% { transform:translateX(105vw); } }
@media (prefers-reduced-motion: reduce) { #cielo-fondo * { animation:none !important; } }`;
function fondoPagina(f, w, calor, frio, x, y, col, tapado, clave) {
  let doc, app;
  try { doc = window.parent.document; app = doc.querySelector('[data-testid="stApp"]'); } catch (e) { return; }
  if (!app) return;
  if (!doc.getElementById('cielo-fondo-css')) { const st = doc.createElement('style'); st.id = 'cielo-fondo-css'; st.textContent = FONDO_CSS; doc.head.appendChild(st); }
  let capa = doc.getElementById('cielo-fondo');
  if (!capa) { capa = doc.createElement('div'); capa.id = 'cielo-fondo'; capa.setAttribute('aria-hidden', 'true'); app.appendChild(capa); }
  if (capa.dataset.clave === clave) return;  // misma escena: no se reinicia la animación
  capa.dataset.clave = clave;
  const clientes = /consulta(-clientes)?(&|$)/.test(window.parent.location.search);  // Consulta clientes ya tiene su foto de fondo: más tenue
  capa.style.opacity = clientes ? '.16' : '.2';
  const oscuro = f === 'noche' || w === 'tormenta';
  const nubeCol = oscuro ? '#56688c' : (w === 'lluvia' || w === 'llovizna' || w === 'tormenta' ? '#9fb0b8' : '#ffffff');
  let h = '<div class="fp-c" style="background:linear-gradient(180deg,' + col[0] + ',' + col[1] + ')"></div><div class="fp-c">';
  if (f === 'noche' && !tapado) for (let i = 0; i < 20; i++) h += '<i class="fp-est" style="left:' + (i * 53 % 100) + '%;top:' + (i * 37 % 60) + '%;width:' + (2 + i % 3) + 'px;height:' + (2 + i % 3) + 'px;animation-delay:-' + (i * .7).toFixed(1) + 's"></i>';
  if (f === 'noche') h += '<div class="fp-luna" style="left:' + x + '%;top:' + (y * .7) + '%;opacity:' + (tapado ? .4 : 1) + '"></div>';
  else h += '<div class="fp-sol' + (calor ? ' grande' : '') + '" style="left:' + x + '%;top:' + (y * .7) + '%;opacity:' + (tapado ? .4 : 1) + '"></div>';
  const cant = {sereno: 0, parcial: 2, nublado: 4, niebla: 0, llovizna: 3, lluvia: 4, tormenta: 5}[w];
  for (let i = 0; i < cant; i++) h += '<div class="fp-nube" style="width:' + (150 + i * 40 % 120) + 'px;top:' + (6 + i * 17 % 40) + '%;background:' + nubeCol + ';animation-duration:' + (70 + i * 23 % 50) + 's;animation-delay:-' + (i * 19 % 70) + 's"></div>';
  if (w === 'niebla') for (let i = 0; i < 3; i++) h += '<div class="fp-niebla" style="top:' + (25 + i * 22) + '%;animation-duration:' + (16 + i * 5) + 's"></div>';
  const gotas = frio ? 0 : ({llovizna: 14, lluvia: 30, tormenta: 40}[w] || 0);
  for (let i = 0; i < gotas; i++) h += '<i class="fp-gota" style="left:' + (i * 41 % 100) + '%;animation-duration:' + (w === 'llovizna' ? 1.8 : 1.1 + (i % 4) * .1).toFixed(2) + 's;animation-delay:-' + ((i * .37) % 1.5).toFixed(2) + 's"></i>';
  if (frio) {
    for (let i = 0; i < 30; i++) h += '<i class="fp-copo" style="left:' + (i * 37 % 100) + '%;width:' + (4 + i % 4) + 'px;height:' + (4 + i % 4) + 'px;animation-duration:' + (7 + (i % 5)) + 's;animation-delay:-' + ((i * .9) % 9).toFixed(1) + 's"></i>';
    h += '<div class="fp-ani fp-ping">&#128039;<u style="position:absolute;left:5px;top:14px;width:22px;height:6px;border-radius:3px;background:#e53935"></u></div>';
  }
  if (calor === 2) {
    for (let i = 0; i < 12; i++) h += '<i class="fp-llama" style="left:' + (4 + i * 8.3) + '%;font-style:normal;animation-delay:-' + (i * .21).toFixed(2) + 's">&#128293;</i>';
    h += '<div class="fp-ani fp-igua"><span style="display:inline-block;transform:scaleX(-1)">&#129422;</span></div>';
  }
  capa.innerHTML = h + '</div>';
}
pintarCielo(); setInterval(pintarCielo, 30000);
// Edu, 27/12/2026: el fondo no distrae. Mientras alguien escribe en la página, el cielo queda quieto.
setInterval(function () {
  try { const a = window.parent.document.activeElement, e = !!a && /^(INPUT|TEXTAREA)$/.test(a.tagName);
    document.getElementById('cielo').classList.toggle('quieto', e);
    const c = window.parent.document.getElementById('cielo-fondo'); if (c) c.classList.toggle('quieto', e); } catch (x) {}
}, 700);
"""
_CIELO_ESTILO = """<style>
#cielo { position:absolute; inset:0; border-radius:50%; overflow:hidden; pointer-events:none; z-index:0; }
#vista-reloj > :not(#cielo) { position:relative; z-index:1; }
#cielo .cl-fondo { position:absolute; inset:0; opacity:.6; }
#cielo > :not(.cl-fondo) { filter:blur(.5px); }
#cielo.quieto * { animation-play-state:paused !important; }
#cielo .cl-copo, #cielo .cl-gota, #cielo .cl-nube, #cielo .cl-onda { opacity:.6; }
#cielo .cl-ping, #cielo .cl-igua, #cielo .cl-llama, #cielo .cl-termo { opacity:.55; }
#cielo .cl-sol { position:absolute; width:44px; height:44px; margin:-22px 0 0 -22px; border-radius:50%;
  background:radial-gradient(circle,#fffbe0 0,#ffe066 55%,#ffb300 100%); box-shadow:0 0 18px 8px rgba(255,214,64,.55); animation:cl-pulso 4s ease-in-out infinite; }
#cielo .cl-sol.grande { width:70px; height:70px; margin:-35px 0 0 -35px; box-shadow:0 0 26px 14px rgba(255,170,30,.65); }
#cielo .cl-sudor { position:absolute; top:70%; width:6px; height:9px; border-radius:50% 50% 50% 50% / 65% 65% 35% 35%; background:#7fd3ff; animation:cl-sudar 1.6s ease-in infinite; }
#cielo .cl-onda { position:absolute; left:-10%; width:120%; height:10px; border-radius:50%; background:rgba(255,255,255,.28); filter:blur(3px); animation:cl-ondular 1.4s ease-in-out infinite alternate; }
#cielo .cl-llama { position:absolute; bottom:-4px; font-size:20px; font-style:normal; transform-origin:50% 100%; animation:cl-llamear .5s ease-in-out infinite alternate; }
#cielo .cl-termo { position:absolute; right:6%; top:30%; width:10px; height:46px; border-radius:6px; background:#fff; border:2px solid #b71c1c; animation:cl-tiembla .18s linear infinite; }
#cielo .cl-termo b { position:absolute; left:1px; right:1px; bottom:0; top:2px; border-radius:4px; background:#e53935; }
#cielo .cl-termo:after { content:''; position:absolute; left:-5px; bottom:-10px; width:16px; height:16px; border-radius:50%; background:#e53935; border:2px solid #b71c1c; box-sizing:border-box; }
#cielo .cl-copo { position:absolute; top:-6px; border-radius:50%; background:#fff; box-shadow:0 0 3px #fff; animation:cl-nevar linear infinite; }
#cielo .cl-nieve { position:absolute; left:0; right:0; bottom:0; height:12%; background:linear-gradient(0deg,#fff,rgba(255,255,255,0)); }
#cielo .cl-ping { position:absolute; left:0; bottom:1%; font-size:22px; line-height:1; animation:cl-cruza-ping 24s linear infinite; }
#cielo .cl-ping span { display:block; animation:cl-anda .5s ease-in-out infinite alternate; }
#cielo .cl-ping u { position:absolute; left:3px; top:9px; width:16px; height:4px; border-radius:2px; background:#e53935; }
#cielo .cl-igua { position:absolute; left:0; bottom:0; font-size:22px; line-height:1; animation:cl-cruza-igua 16s linear infinite; }
#cielo .cl-igua span { display:inline-block; transform:scaleX(-1); animation:cl-salta .32s ease-out infinite alternate; }
#cielo .cl-igua em { position:absolute; left:-14px; top:4px; font-style:normal; font-size:16px; animation:cl-llamear .25s ease-in-out infinite alternate; }
#cielo .cl-sol.bajo { background:radial-gradient(circle,#fff3d0 0,#ffb347 55%,#ff7043 100%); box-shadow:0 0 22px 10px rgba(255,138,76,.6); }
#cielo .cl-luna { position:absolute; width:34px; height:34px; margin:-17px 0 0 -17px; border-radius:50%; background:#f7f4d4;
  box-shadow:inset -8px -3px 0 rgba(140,140,120,.35), 0 0 16px 5px rgba(247,244,212,.45); }
#cielo .cl-horizonte { position:absolute; left:0; right:0; bottom:0; height:38%; background:linear-gradient(0deg,rgba(255,150,80,.55),rgba(255,150,80,0)); }
#cielo .cl-est { position:absolute; border-radius:50%; background:#fff; animation:cl-brillo 3s ease-in-out infinite; }
#cielo .cl-nube { position:absolute; left:0; border-radius:20px; animation:cl-viaja linear infinite; }
#cielo .cl-nube:before, #cielo .cl-nube:after { content:''; position:absolute; background:inherit; border-radius:50%; }
#cielo .cl-nube:before { left:14%; top:-60%; width:42%; height:150%; }
#cielo .cl-nube:after { left:46%; top:-40%; width:34%; height:120%; }
#cielo .cl-niebla { position:absolute; left:-40px; width:310px; height:16px; border-radius:10px; background:rgba(255,255,255,.5); filter:blur(4px); animation:cl-niebla ease-in-out infinite alternate; }
#cielo .cl-gota { position:absolute; top:-14px; width:2px; height:13px; border-radius:2px; background:rgba(210,232,255,.8); transform:rotate(12deg); animation:cl-cae linear infinite; }
#cielo .cl-rayo { position:absolute; inset:0; background:#fff; opacity:0; animation:cl-rayo 6s linear infinite; }
#vista-reloj.oscuro #f, #vista-reloj.oscuro #h, #vista-reloj.oscuro #s, #vista-reloj.oscuro #c, #vista-reloj.oscuro #te { color:#eef3ff !important; text-shadow:0 1px 3px rgba(0,0,0,.45); }
#vista-reloj #t { background: rgba(255,255,255,.86); border-radius: 10px; padding: 2px 8px; }
#vista-reloj #f, #vista-reloj #h, #vista-reloj #s { background: rgba(255,255,255,.8); border-radius: 8px; padding: 0 6px; }
#vista-reloj #f { color:#263238 !important; display: inline-block; padding: 0 8px 0 11px; font-size:16px !important; }
#vista-reloj #h { color:#0b4650 !important; } #vista-reloj #s { color:#37474f !important; }
#vista-reloj.oscuro #f, #vista-reloj.oscuro #h, #vista-reloj.oscuro #s { background: rgba(8,18,40,.62); color:#eef3ff !important; }
#vista-reloj #tc { color:#A8470A !important; }
#vista-reloj.oscuro #t { background: rgba(8,18,40,.62); }
#vista-reloj.oscuro #tc { color:#FFD9A8 !important; }
@keyframes cl-viaja { from { transform:translateX(-70px); } to { transform:translateX(300px); } }
@keyframes cl-niebla { from { transform:translateX(-30px); } to { transform:translateX(40px); } }
@keyframes cl-cae { from { transform:translate(0,0) rotate(12deg); } to { transform:translate(-40px,260px) rotate(12deg); } }
@keyframes cl-sudar { from { transform:translateY(0); opacity:1; } to { transform:translateY(34px); opacity:0; } }
@keyframes cl-ondular { from { transform:translateX(-10px) scaleY(1); } to { transform:translateX(10px) scaleY(1.8); } }
@keyframes cl-llamear { from { transform:scale(.85,.9) rotate(-5deg); } to { transform:scale(1.15,1.2) rotate(5deg); } }
@keyframes cl-tiembla { 0% { transform:translate(0,0); } 25% { transform:translate(1px,-1px); } 50% { transform:translate(-1px,1px); } 100% { transform:translate(0,0); } }
@keyframes cl-nevar { from { transform:translate(0,0); } to { transform:translate(14px,240px); } }
@keyframes cl-cruza-ping { 0%, 100% { transform:translateX(250px); } 22% { transform:translateX(-30px); } 23% { transform:translateX(250px); } }
@keyframes cl-cruza-igua { 0% { transform:translateX(-50px); } 20% { transform:translateX(260px); } 100% { transform:translateX(260px); } }
@keyframes cl-anda { from { transform:rotate(-8deg); } to { transform:rotate(8deg); } }
@keyframes cl-salta { from { transform:scaleX(-1) translateY(0); } to { transform:scaleX(-1) translateY(-9px); } }
@keyframes cl-pulso { 0%, 100% { transform:scale(1); } 50% { transform:scale(1.08); } }
@keyframes cl-brillo { 0%, 100% { opacity:.25; } 50% { opacity:1; } }
@keyframes cl-rayo { 0%, 86%, 92%, 100% { opacity:0; } 87% { opacity:.75; } 89% { opacity:.1; } 90% { opacity:.6; } }
@media (prefers-reduced-motion: reduce) { #cielo * { animation:none !important; } }
</style>
"""
# Clima de Santiago del Estero (Open-Meteo, sin clave; solo se piden las coordenadas de la ciudad) - Edu, 18/12/2026.
_CLIMA = """
const CODIGOS = {0:['☀️','Despejado'],1:['🌤️','Casi despejado'],2:['⛅','Parcialmente nublado'],3:['☁️','Nublado'],45:['🌫️','Niebla'],48:['🌫️','Niebla'],
  51:['🌦️','Llovizna'],53:['🌦️','Llovizna'],55:['🌦️','Llovizna'],61:['🌧️','Lluvia'],63:['🌧️','Lluvia'],65:['🌧️','Lluvia fuerte'],
  80:['🌦️','Chubascos'],81:['🌧️','Chubascos'],82:['⛈️','Chubascos fuertes'],95:['⛈️','Tormenta'],96:['⛈️','Tormenta'],99:['⛈️','Tormenta']};
function clima() {
  fetch('https://api.open-meteo.com/v1/forecast?latitude=-27.7951&longitude=-64.2615&current=temperature_2m,weather_code&daily=sunrise,sunset&forecast_days=1&timezone=America%2FArgentina%2FBuenos_Aires')
    .then(r => r.json()).then(j => {
      const t = Math.round(j.current.temperature_2m), cod = j.current.weather_code, c = CODIGOS[cod] || ['🌡️', ''];
      try { const hm = x => +x.slice(11, 13) * 60 + +x.slice(14, 16); SR = hm(j.daily.sunrise[0]); SS = hm(j.daily.sunset[0]); } catch (e) {}
      CODE = cod; TEMP = j.current.temperature_2m; pintarCielo();
      const icono = (fase() === 'noche' && cod <= 1) ? '🌙' : c[0];  // de noche no hay sol
      document.getElementById('c').textContent = icono + ' ' + t + '° ' + c[1];
    }).catch(() => {});
}
clima(); setInterval(clima, 600000);
"""

# Calculadora y calendario del mes: dos caras más del reloj (Edu, 24/12/2026), solo del equipo. Todo corre en el navegador
# (sin pedidos al servidor). Los botones no le sacan el cursor al escáner: se evita el foco y, si el celular igual se lo
# lleva, se devuelve a la caja de la pistola.
_CARAS_HERRAMIENTAS = """<div id="vista-calculadora" style="display:none;width:230px;height:230px;border-radius:28px;box-sizing:border-box;border:2px solid rgba(21,108,118,.35);
 background:#fff;box-shadow:0 6px 18px rgba(21,108,118,.18);flex-direction:column;align-items:stretch;padding:6px 8px 0;color:#156c76;position:relative">
<div id="calc-pantalla" style="height:30px;background:#eef6f7;border-radius:8px;text-align:right;font-size:22px;font-weight:800;color:#263238;
 line-height:30px;padding:0 8px;overflow:hidden;white-space:nowrap">0</div>
<div id="calc-teclas" style="display:grid;grid-template-columns:repeat(4,1fr);gap:3px;margin-top:3px"></div>
<div id="calc-desc" style="text-align:center;font-size:16px;font-weight:800;color:#C2570C;line-height:1.25;margin-top:5px;min-height:30px"></div>
<div id="calc-pie" style="position:absolute;left:50px;right:50px;bottom:7px;display:grid;grid-template-columns:repeat(3,1fr);gap:3px"></div>
</div>
<div id="vista-calendario" style="display:none;width:230px;height:230px;border-radius:28px;box-sizing:border-box;border:2px solid rgba(21,108,118,.35);
 background:#fff;box-shadow:0 6px 18px rgba(21,108,118,.18);flex-direction:column;align-items:stretch;padding:8px 8px 0;color:#156c76;position:relative">
<div id="cal-cuerpo"><div style="display:flex;align-items:center;justify-content:space-between;height:26px">
<button type="button" class="cal-nav" onmousedown="event.preventDefault()" onclick="mesCal(-1)" aria-label="Mes anterior">&#8249;</button>
<div id="cal-titulo" onclick="mesCal(0)" title="Volver a este mes" style="font-size:16px;font-weight:800;color:#37474f;cursor:pointer;letter-spacing:.5px"></div>
<button type="button" class="cal-nav" onmousedown="event.preventDefault()" onclick="mesCal(1)" aria-label="Mes siguiente">&#8250;</button></div>
<div id="cal-grilla" style="display:grid;grid-template-columns:repeat(7,1fr);gap:1px;margin-top:3px;text-align:center"></div>
</div>
<div id="cal-dia" style="display:none;flex-direction:column;flex:1;min-height:0;padding-bottom:6px">
<div style="display:flex;align-items:center;justify-content:space-between;height:26px">
<button id="ag-volver" type="button" class="cal-nav" onmousedown="event.preventDefault()" onclick="agVolver()" style="width:auto;padding:0 8px;font-size:16px;font-weight:800">&#8249; Mes</button>
<div id="ag-titulo" style="font-size:16px;font-weight:800;color:#37474f"></div><span style="width:46px"></span></div>
<div id="ag-lista" style="height:126px;overflow-y:auto;margin-top:3px"></div>
<div id="ag-form" style="display:none;margin-top:3px">
<input id="ag-texto" maxlength="100" placeholder="&iquest;Qu&eacute; anot&aacute;s?" style="width:100%;box-sizing:border-box;height:28px;font-size:16px;font-family:inherit;border-radius:8px;border:1px solid rgba(21,108,118,.4);padding:2px 6px">
<div style="display:flex;gap:4px;margin-top:4px;align-items:center">
<input id="ag-hora" type="time" oninput="agHoraCambio()" style="flex:1;min-width:0;box-sizing:border-box;height:26px;font-size:16px;font-family:inherit;border-radius:8px;border:1px solid rgba(21,108,118,.4);padding:0 4px">
<button id="ag-aviso" type="button" class="al" onmousedown="event.preventDefault()" onclick="agAvisoCambio()">&#128276; Avisarme</button></div>
<div style="display:flex;gap:4px;margin-top:4px">
<button id="ag-al-personal" type="button" class="al on" onmousedown="event.preventDefault()" onclick="agAlcance('personal')">&#128274; Solo para m&iacute;</button>
<button id="ag-al-equipo" type="button" class="al" onmousedown="event.preventDefault()" onclick="agAlcance('equipo')">&#128101; Para el equipo</button></div></div>
<div id="ag-error" style="display:none;font-size:16px;font-weight:700;color:#c62828;text-align:center;margin-top:2px"></div>
<div style="margin-top:auto;padding:0 42px"><button id="ag-boton" type="button" class="ct-grande" onmousedown="event.preventDefault()" onclick="agBoton()">&#65291; Agregar</button></div>
</div>
</div>
<style>
.ct-grande { width:100%; height:34px; border:1px solid rgba(21,108,118,.4); border-radius:10px; background:#156c76; color:#fff; font-size:16px; font-weight:800; cursor:pointer; padding:0; font-family:inherit; }
.al { flex:1; height:26px; border:1px solid rgba(21,108,118,.35); border-radius:8px; background:#f6fafb; color:#37474f; font-size:16px; font-weight:800; padding:0; cursor:pointer; font-family:inherit; }
.al.on { background:#e1f1f3; border-color:#156c76; color:#156c76; }
.nota { border-left:4px solid #156c76; background:#f6fafb; border-radius:6px; padding:3px 6px; margin-bottom:3px; font-size:16px; color:#263238; white-space:pre-wrap; word-break:break-word; }
.nota.eq { border-left-color:#1a7f3c; }
.nota .nc { display:flex; justify-content:space-between; font-size:16px; color:#4a5a60; font-weight:700; }
.nota .nx { border:0; background:none; color:#c62828; font-weight:900; font-size:16px; cursor:pointer; padding:0 2px; }
#vista-calculadora button.ct { height:25px; border:1px solid rgba(21,108,118,.3); border-radius:8px; background:#f6fafb; color:#263238;
  font-size:16px; font-weight:800; padding:0; cursor:pointer; font-family:inherit; }
#vista-calculadora button.ct.op { background:#e1f1f3; color:#156c76; }
#vista-calculadora button.ct.ig { background:#156c76; color:#fff; }
#vista-calculadora #calc-pie button.ct { height:34px; font-size:17px; }
#vista-calculadora button.ct:active { filter:brightness(.9); }
.cal-nav { width:30px; height:26px; border:1px solid rgba(21,108,118,.3); border-radius:8px; background:#f6fafb; color:#156c76;
  font-size:20px; font-weight:900; line-height:1; padding:0; cursor:pointer; }
.cal-d { font-size:16px; line-height:21px; height:21px; font-weight:700; color:#37474f; border-radius:50%; }
.cal-sem { font-size:16px; font-weight:800; color:#4a5a60; line-height:16px; }
.cal-dom { color:#C2570C; }
.cal-hoy { background:#156c76; color:#fff !important; }
.cal-d.tiene { position:relative; }
.cal-d.tiene:after { content:""; position:absolute; left:50%; bottom:0; width:5px; height:5px; margin-left:-2.5px; border-radius:50%; background:#C2570C; }
.cal-d.toca { cursor:pointer; }
.ag { border-left:4px solid #156c76; background:#f6fafb; border-radius:6px; padding:3px 6px; margin-bottom:3px; font-size:16px; color:#263238; word-break:break-word; }
.ag.eq { border-left-color:#1a7f3c; }
.ag .nc { display:flex; justify-content:space-between; align-items:center; font-size:16px; color:#4a5a60; font-weight:700; }
.ag button { border:0; background:none; font-weight:900; font-size:16px; cursor:pointer; padding:0 3px; color:#156c76; }
.ag button.x { color:#c62828; }
</style>
<script>
let AGENDA = __AGENDA__;  // anotaciones del calendario (null = solo se mira, sin sesión)
// ---- Calculadora ----
let calcUso = 0, ultimaTecla = 0;  // calcUso: última vez que se abrió o usó la calculadora (para el teclado)
let cA = '0', cOp = null, cPrev = null, cNuevo = true, cResultado = false;
function cMostrar() { document.getElementById('calc-pantalla').textContent = cA.replace('.', ','); }
// Tecla % de comercio (Edu, 26/12/2026): 50 − 25 % da 37,50 y 50 + 25 % da 62,50 (el % se aplica sobre el número que venía);
// con × y ÷ el % es "por ciento de" (50 × 10 % = 5); sola, divide por 100. Se muestra cuánto se sumó o restó.
function cPlata(n) { return n.toFixed(2).replace('.', ','); }
function cDescuento(texto) { document.getElementById('calc-desc').innerHTML = texto || ''; }
function cPorciento() {
  const b = parseFloat(cA);
  if (cOp && cPrev !== null && cA !== 'Error' && !cNuevo) {
    const a = parseFloat(cPrev), monto = a * b / 100;
    if (cOp === '+' || cOp === '-') {
      const final = cOp === '+' ? a + monto : a - monto;
      cDescuento((cOp === '+' ? 'Recargo +' : 'Descuento −') + cPlata(Math.abs(monto)) + ' (' + String(b).replace('.', ',') + ' %)<br>Precio final: ' + cPlata(final));
      cA = String(parseFloat(final.toFixed(2))); cOp = null; cPrev = null; cNuevo = true; cMostrar(); return;
    }
    const r = cOp === '*' ? monto : (b ? a / (b / 100) : NaN);  // × y ÷: 50 × 10 % = 5 ; 50 ÷ 10 % = 500
    cA = isNaN(r) ? 'Error' : String(parseFloat(r.toPrecision(12))); cOp = null; cPrev = null; cNuevo = true; cMostrar(); return;
  }
  cA = String(parseFloat((b / 100).toPrecision(12))); cNuevo = true; cMostrar();
}
function cNum(x) {
  if (cNuevo) { cA = x === '.' ? '0.' : x; cNuevo = false; }
  else if (x === '.') { if (!cA.includes('.')) cA += '.'; }
  else if (cA.replace(/[-.]/g, '').length < 12) cA = cA === '0' ? x : cA + x;
  cMostrar();
}
function cCalcular(a, b, op) {
  a = parseFloat(a); b = parseFloat(b);
  let r = op === '+' ? a + b : op === '-' ? a - b : op === '*' ? a * b : (b === 0 ? NaN : a / b);
  if (!isFinite(r)) return 'Error';
  return String(parseFloat(r.toPrecision(12)));
}
function cOperar(op) {
  if (cA === 'Error') return;
  if (cOp && !cNuevo) { cA = cCalcular(cPrev, cA, cOp); }
  cPrev = cA; cOp = op; cNuevo = true; cMostrar();
}
function cIgual() {
  if (!cOp || cA === 'Error') return;
  cA = cCalcular(cPrev, cA, cOp); cOp = null; cNuevo = true; cMostrar();
}
function cTecla(t) {
  calcUso = Date.now();
  if (cA === 'Error' && t !== 'C') return;
  if (t !== '%' && t !== '=') cDescuento('');  // el aviso del descuento queda hasta tocar otra cosa
  if (t === 'C') { cA = '0'; cOp = null; cPrev = null; cNuevo = true; cMostrar(); }
  else if (t === '<') { cA = (cNuevo || cA.length <= 1 || (cA.length === 2 && cA[0] === '-')) ? '0' : cA.slice(0, -1); cNuevo = cA === '0'; cMostrar(); }
  else if (t === '%') cPorciento();
  else if (['+', '-', '*', '/'].includes(t)) cOperar(t);
  else if (t === '=') cIgual();
  else cNum(t);
  devolverFoco();
}
// El cursor vuelve a la caja del escáner si el celular se lo llevó (no si se está escribiendo en otra caja).
function devolverFoco() {
  try {
    const d = window.parent.document, a = d.activeElement;
    if (!a || a === d.body || a.tagName === 'IFRAME') { const c = d.querySelector('.st-key-pistola input'); if (c) c.focus({preventScroll: true}); }
  } catch (e) {}
}
(function () {
  const filas = [['C','op'],['<','op'],['%','op'],['/','op'],['7'],['8'],['9'],['*','op'],['4'],['5'],['6'],['-','op'],['1'],['2'],['3'],['+','op']];
  const nombre = {'<': '⌫', '*': '×', '/': '÷', '-': '−', '+': '+', '.': ','};
  const boton = (t, k) => '<button type="button" class="ct ' + (k || '') + '" onmousedown="event.preventDefault()" onclick="cTecla(\\'' + t + '\\')">' + (nombre[t] || t) + '</button>';
  document.getElementById('calc-teclas').innerHTML = filas.map(f => boton(f[0], f[1])).join('');
  document.getElementById('calc-pie').innerHTML = boton('0') + boton('.') + boton('=', 'ig');
  cMostrar();
})();

// ---- Teclado (PC): números (también el numérico), coma o punto, + - * /, Enter, Backspace y Esc ----
// Solo responde mientras la calculadora está a la vista y se abrió o usó hace menos de 45 s, y nunca si se escribe en otra caja
// (Asistente, notas). El lector de códigos escribe como un teclado muy rápido (menos de 40 ms entre teclas): esas teclas pasan de
// largo y siguen yendo al escáner.
function calcActiva() { return typeof VISTAS !== 'undefined' && VISTAS[vista] === 'vista-calculadora' && Date.now() - calcUso < 45000; }
let pendiente = null;
function teclaCalc(e, doc) {
  const ahora = Date.now(), rapido = ahora - ultimaTecla < 40; ultimaTecla = ahora;
  if (rapido && pendiente) {  // era el lector de códigos: la primera tecla que se retuvo vuelve a la caja donde iba
    clearTimeout(pendiente.timer);
    const p = pendiente; pendiente = null;
    if (p.caja && p.tecla.length === 1 && p.caja.tagName === 'INPUT') {
      try {
        Object.getOwnPropertyDescriptor(doc.defaultView.HTMLInputElement.prototype, 'value').set.call(p.caja, p.caja.value + p.tecla);
        p.caja.dispatchEvent(new Event('input', {bubbles: true}));
      } catch (x) {}
    }
    return;
  }
  if (rapido || !calcActiva() || e.ctrlKey || e.metaKey || e.altKey) return;
  const a = doc.activeElement;
  if (a && a !== doc.body && !(a.closest && a.closest('.st-key-pistola')) && /^(INPUT|TEXTAREA|SELECT)$/.test(a.tagName)) return;
  const k = e.key; let t = null;
  if (/^[0-9]$/.test(k)) t = k; else if (k === '.' || k === ',') t = '.'; else if ('+-*/'.includes(k) && k.length === 1) t = k;
  else if (k === 'Enter' || k === '=') t = '='; else if (k === 'Backspace') t = '<'; else if (k === 'Escape' || k === 'Delete') t = 'C'; else if (k === '%') t = '%';
  if (!t) return;
  e.preventDefault(); e.stopPropagation();
  // Se espera 45 ms: si enseguida llega otra tecla rápida, era el lector y la tecla se devuelve (ver arriba).
  pendiente = {tecla: k, caja: a, timer: setTimeout(() => { pendiente = null; cTecla(t); }, 45)};
}
document.addEventListener('keydown', (e) => teclaCalc(e, document), true);
try {
  const w = window.parent;
  if (w.__calcTeclado) w.document.removeEventListener('keydown', w.__calcTeclado, true);
  w.__calcTeclado = (e) => teclaCalc(e, w.document);
  w.document.addEventListener('keydown', w.__calcTeclado, true);
} catch (e) {}
// ---- Calendario ----
const MESES = ['ENERO','FEBRERO','MARZO','ABRIL','MAYO','JUNIO','JULIO','AGOSTO','SEPTIEMBRE','OCTUBRE','NOVIEMBRE','DICIEMBRE'];
let calMes = null;  // {a, m}
function hoyAR() {
  const p = new Intl.DateTimeFormat('en-CA', {timeZone: 'America/Argentina/Buenos_Aires', year: 'numeric', month: '2-digit', day: '2-digit'}).format(new Date()).split('-');
  return {a: +p[0], m: +p[1] - 1, d: +p[2]};
}
function mesCal(n) {
  const h = hoyAR();
  if (n === 0 || !calMes) calMes = {a: h.a, m: h.m};
  else { let m = calMes.m + n, a = calMes.a; if (m < 0) { m = 11; a--; } if (m > 11) { m = 0; a++; } calMes = {a: a, m: m}; }
  const primero = new Date(Date.UTC(calMes.a, calMes.m, 1)), dias = new Date(Date.UTC(calMes.a, calMes.m + 1, 0)).getUTCDate();
  const desfase = (primero.getUTCDay() + 6) % 7;  // la semana empieza el lunes
  let t = ['L','M','M','J','V','S','D'].map((x, i) => '<div class="cal-sem' + (i === 6 ? ' cal-dom' : '') + '">' + x + '</div>').join('');
  for (let i = 0; i < desfase; i++) t += '<div class="cal-d"></div>';
  for (let d = 1; d <= dias; d++) {
    const esHoy = d === h.d && calMes.m === h.m && calMes.a === h.a, dom = (desfase + d - 1) % 7 === 6;
    const k = agClave(calMes.a, calMes.m, d), tiene = AGENDA && AGENDA.some(e => e.dia === k);
    t += '<div class="cal-d' + (dom ? ' cal-dom' : '') + (esHoy ? ' cal-hoy' : '') + (tiene ? ' tiene' : '') + (AGENDA ? ' toca' : '') + '"' +
      (AGENDA ? ' onclick="diaCal(' + d + ')"' : '') + '>' + d + '</div>';
  }
  document.getElementById('cal-grilla').innerHTML = t;
  document.getElementById('cal-titulo').textContent = MESES[calMes.m] + ' ' + calMes.a;
}
// ---- Agenda del día (solo con sesión; en Auto Consultas Clientes AGENDA es null y el calendario solo se mira) ----
let agDia = null, agModo = 'lista', agEditar = null, agAlc = 'personal', agAvisa = false, agBorrando = null, agVista = [];
function agEsc(t) { return String(t).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c])); }
function agClave(a, m, d) { return a + '-' + String(m + 1).padStart(2, '0') + '-' + String(d).padStart(2, '0'); }
function agEnviarOrden(o) { return typeof notaEnviar === 'function' && notaEnviar(o); }
function diaCal(d) { if (!AGENDA) return; agDia = agClave(calMes.a, calMes.m, d); agModo = 'lista'; agBorrando = null; agPintar(); }
function agVolver() {
  if (agModo === 'form') { agModo = 'lista'; agPintar(); return; }
  agDia = null; agPintar(); mesCal(1); mesCal(-1);
}
function agPintar() {
  const abierto = agDia !== null;
  document.getElementById('cal-cuerpo').style.display = abierto ? 'none' : 'block';
  document.getElementById('cal-dia').style.display = abierto ? 'flex' : 'none';
  try { if (abierto) window.parent.sessionStorage.setItem('relojDia', JSON.stringify({dia: agDia, t: Date.now()})); else window.parent.sessionStorage.removeItem('relojDia'); } catch (e) {}
  if (!abierto) return;
  const f = agDia.split('-'), dsem = ['dom', 'lun', 'mar', 'mié', 'jue', 'vie', 'sáb'][new Date(Date.UTC(+f[0], +f[1] - 1, +f[2])).getUTCDay()];
  document.getElementById('ag-titulo').textContent = dsem + ' ' + f[2] + '/' + f[1];
  const lista = document.getElementById('ag-lista'), form = document.getElementById('ag-form'), enForm = agModo === 'form';
  lista.style.display = enForm ? 'none' : 'block'; form.style.display = enForm ? 'block' : 'none';
  document.getElementById('ag-volver').innerHTML = enForm ? 'Cancelar' : '&#8249; Mes';
  document.getElementById('ag-boton').innerHTML = enForm ? 'Guardar' : '&#65291; Agregar';
  document.getElementById('ag-error').style.display = 'none';
  if (enForm) return;
  agVista = AGENDA.filter(e => e.dia === agDia).sort((x, y) => (x.hora || '99:99').localeCompare(y.hora || '99:99'));
  lista.innerHTML = agVista.length ? agVista.map((e, i) => '<div class="ag' + (e.alcance === 'equipo' ? ' eq' : '') + '"><div class="nc"><span>' +
    (e.hora ? agEsc(e.hora) + ' ' : '') + (e.aviso ? '&#128276; ' : '') + (e.alcance === 'equipo' ? '&#128101; ' + agEsc(e.autor || 'Yo') : '&#128274; Solo yo') + '</span>' +
    (e.mia ? '<span><button type="button" onmousedown="event.preventDefault()" onclick="agEditarUna(' + i + ')">&#9998;</button>' +
    '<button type="button" class="x" onmousedown="event.preventDefault()" onclick="agBorrar(' + i + ')">' + (agBorrando === e.id ? '¿Borrar?' : '&#10005;') + '</button></span>' : '') +
    '</div>' + agEsc(e.texto) + '</div>').join('') : '<div style="font-size:16px;color:#4a5a60;text-align:center;margin-top:30px">Sin anotaciones.<br>Tocá ＋ Agregar.</div>';
}
function agAlcance(a) {
  agAlc = a;
  document.getElementById('ag-al-personal').classList.toggle('on', a === 'personal');
  document.getElementById('ag-al-equipo').classList.toggle('on', a === 'equipo');
}
function agAvisoPintar() {
  const hay = !!document.getElementById('ag-hora').value, b = document.getElementById('ag-aviso');
  if (!hay) agAvisa = false;
  b.classList.toggle('on', agAvisa); b.style.opacity = hay ? 1 : .45;
}
function agHoraCambio() { agAvisoPintar(); }
function agAvisoCambio() {
  const err = document.getElementById('ag-error');
  if (!document.getElementById('ag-hora').value) { err.textContent = 'Para el aviso, poné una hora.'; err.style.display = 'block'; return; }
  err.style.display = 'none'; agAvisa = !agAvisa; agAvisoPintar();
}
function agAbrirForm(e) {
  agModo = 'form'; agEditar = e ? e.id : null; agPintar();
  document.getElementById('ag-texto').value = e ? e.texto : '';
  document.getElementById('ag-hora').value = e ? e.hora : '';
  agAvisa = e ? !!e.aviso : false; agAvisoPintar(); agAlcance(e ? e.alcance : 'personal');  // arranca "Solo para mí"
  document.getElementById('ag-texto').focus();
}
function agEditarUna(i) { agAbrirForm(agVista[i]); }
function agBoton() {
  if (agModo === 'lista') { agAbrirForm(null); return; }
  const err = document.getElementById('ag-error'), texto = document.getElementById('ag-texto').value.trim(), hora = document.getElementById('ag-hora').value;
  if (!texto) { err.textContent = 'Escribí algo para guardar.'; err.style.display = 'block'; return; }
  const o = {op: agEditar ? 'agenda_edit' : 'agenda_add', id: agEditar, dia: agDia, hora: hora, aviso: agAvisa && !!hora, alcance: agAlc, texto: texto};
  if (!agEnviarOrden(o)) { err.textContent = 'No se pudo guardar. Probá de nuevo.'; err.style.display = 'block'; return; }
  if (agEditar) AGENDA = AGENDA.filter(e => e.id !== agEditar);
  AGENDA.push({id: 'nueva' + Date.now(), dia: agDia, hora: hora, aviso: o.aviso, alcance: agAlc, autor: '', texto: texto, mia: false});
  agModo = 'lista'; agPintar(); if (typeof devolverFoco === 'function') devolverFoco();
}
function agBorrar(i) {
  const e = agVista[i];
  if (agBorrando !== e.id) { agBorrando = e.id; agPintar(); return; }  // primer toque: pregunta; segundo: borra
  if (agEnviarOrden({op: 'agenda_del', id: e.id})) AGENDA = AGENDA.filter(x => x.id !== e.id);
  agBorrando = null; agPintar();
}
// Recordatorios: solo suenan con la app abierta. Cada anotación con 🔔 avisa una vez, desde su hora, el mismo día.
function agToast(e) {
  try {
    const d = window.parent.document;
    let caja = d.getElementById('ag-avisos');
    if (!caja) { caja = d.createElement('div'); caja.id = 'ag-avisos'; caja.style.cssText = 'position:fixed;top:12px;right:12px;z-index:2147483000;display:flex;flex-direction:column;gap:6px;max-width:300px;font-family:Arial,sans-serif'; d.body.appendChild(caja); }
    const t = d.createElement('div');
    t.style.cssText = 'background:#fff8e1;border:2px solid #C2570C;border-radius:12px;padding:8px 10px;box-shadow:0 4px 14px rgba(0,0,0,.25);color:#263238;font-size:16px;font-weight:700';
    t.innerHTML = '&#128276; ' + agEsc(e.hora) + (e.alcance === 'equipo' && e.autor ? ' &middot; ' + agEsc(e.autor) : '') + '<br><span style="font-weight:600">' + agEsc(e.texto) + '</span>';
    const x = d.createElement('button'); x.textContent = 'Listo'; x.style.cssText = 'display:block;margin-top:6px;border:0;border-radius:8px;background:#C2570C;color:#fff;font-weight:800;padding:3px 12px;cursor:pointer';
    x.onclick = () => t.remove(); t.appendChild(x); caja.appendChild(t);
  } catch (err) {}
}
function agRevisar() {
  if (!AGENDA) return;
  const h = hoyAR(), k = agClave(h.a, h.m, h.d);
  const ahora = new Intl.DateTimeFormat('en-GB', {timeZone: 'America/Argentina/Buenos_Aires', hour: '2-digit', minute: '2-digit', hourCycle: 'h23'}).format(new Date());
  AGENDA.filter(e => e.aviso && e.hora && e.dia === k && e.hora <= ahora).forEach(e => {
    try { const c = 'agAvisado:' + e.id; if (window.parent.localStorage.getItem(c)) return; window.parent.localStorage.setItem(c, '1'); } catch (x) { return; }
    agToast(e);
  });
}
['ag-texto', 'ag-hora'].forEach(id => {  // mientras se escribe, el escáner no le roba el cursor (igual que las notas)
  const el = document.getElementById(id);
  el.addEventListener('focus', () => { try { window.parent.__notasEscribiendo = true; } catch (e) {} });
  el.addEventListener('blur', () => { try { window.parent.__notasEscribiendo = false; } catch (e) {} });
});
agRevisar(); setInterval(agRevisar, 20000);
mesCal(0);
try {  // si la app dibujó el reloj de nuevo (al guardar), se vuelve al mismo día
  const g = JSON.parse(window.parent.sessionStorage.getItem('relojDia') || 'null');
  if (AGENDA && g && Date.now() - g.t < 60000) { agDia = g.dia; agModo = 'lista'; agPintar(); }
} catch (e) {}

</script>"""

_CARA_NOTAS = """<div id="vista-notas" style="display:none;width:230px;height:230px;border-radius:28px;box-sizing:border-box;border:2px solid rgba(21,108,118,.35);
 background:#fff;box-shadow:0 6px 18px rgba(21,108,118,.18);flex-direction:column;align-items:stretch;padding:8px 8px 0;color:#156c76;position:relative">
<div style="display:flex;align-items:center;justify-content:space-between;height:24px">
<div style="font-size:16px;font-weight:800;color:#37474f;letter-spacing:.5px">&#128221; NOTAS</div>
<button id="nota-cancelar" type="button" class="cal-nav" onmousedown="event.preventDefault()" onclick="notaVer()" style="display:none;width:auto;padding:0 8px;font-size:16px;font-weight:800">Cancelar</button></div>
<div id="nota-lista" style="margin-top:3px;height:138px;overflow-y:auto"></div>
<div id="nota-nueva" style="display:none;margin-top:3px">
<textarea id="nota-texto" maxlength="300" placeholder="Escribí tu nota..." style="width:100%;box-sizing:border-box;height:76px;font-size:16px;font-family:inherit;resize:none;border-radius:8px;border:1px solid rgba(21,108,118,.4);padding:4px 6px"></textarea>
<div style="display:flex;gap:4px;margin-top:4px">
<button id="al-personal" type="button" class="al on" onmousedown="event.preventDefault()" onclick="notaAlcance('personal')">&#128274; Solo para m&iacute;</button>
<button id="al-equipo" type="button" class="al" onmousedown="event.preventDefault()" onclick="notaAlcance('equipo')">&#128101; Para el equipo</button></div></div>
<div id="nota-error" style="display:none;position:absolute;left:8px;right:8px;bottom:50px;font-size:16px;font-weight:700;color:#c62828;text-align:center"></div>
<div style="position:absolute;left:50px;right:50px;bottom:7px"><button id="nota-boton" type="button" class="ct-grande" onmousedown="event.preventDefault()" onclick="notaBoton()">&#65291; Nueva</button></div>
</div>
"""

_JS_NOTAS = """<script>
// ---- Notas rápidas (solo si la sesión tiene nombre; las guarda la app por la caja escondida "nota_envio") ----
let NOTAS = __NOTAS__, notaModo = 'ver', notaAlc = 'personal', notaBorrando = null;
function esc(t) { return String(t).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c])); }
function notaVer(conservar) {
  notaModo = 'ver'; if (conservar !== true) notaBorrando = null;
  document.getElementById('nota-lista').style.display = 'block';
  document.getElementById('nota-nueva').style.display = 'none';
  document.getElementById('nota-cancelar').style.display = 'none';
  document.getElementById('nota-error').style.display = 'none';
  document.getElementById('nota-boton').textContent = '＋ Nueva';
  const l = document.getElementById('nota-lista');
  l.innerHTML = NOTAS.length ? NOTAS.map(n => '<div class="nota' + (n.alcance === 'equipo' ? ' eq' : '') + '"><div class="nc"><span>' +
    (n.alcance === 'equipo' ? '&#128101; ' + esc(n.autor || 'Yo') : '&#128274; Solo yo') + ' · ' + esc(n.fecha.slice(0, 5) + ' ' + n.fecha.slice(11, 16)) +
    '</span>' + (n.mia ? '<button type="button" class="nx" onmousedown="event.preventDefault()" onclick="notaBorrar(\\'' + n.id + '\\')">' +
    (notaBorrando === n.id ? '¿Borrar?' : '&#10005;') + '</button>' : '') + '</div>' + esc(n.texto) + '</div>').join('')
    : '<div style="font-size:16px;color:#4a5a60;text-align:center;margin-top:30px">Sin notas todavía.<br>Tocá ＋ Nueva.</div>';
}
function notaAlcance(a) {
  notaAlc = a;
  document.getElementById('al-personal').classList.toggle('on', a === 'personal');
  document.getElementById('al-equipo').classList.toggle('on', a === 'equipo');
}
function notaEnviar(orden) {
  try {
    const d = window.parent.document, i = d.querySelector('.st-key-nota_envio input');
    if (!i) return false;
    Object.getOwnPropertyDescriptor(window.parent.HTMLInputElement.prototype, 'value').set.call(i, JSON.stringify(orden) + '#' + Date.now());
    i.dispatchEvent(new Event('input', {bubbles: true}));
    i.dispatchEvent(new KeyboardEvent('keydown', {key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true}));
    return true;
  } catch (e) { return false; }
}
function notaBoton() {
  const err = document.getElementById('nota-error');
  if (notaModo === 'ver') {
    notaModo = 'nueva'; notaAlcance('personal');  // siempre arranca "Solo para mí"
    document.getElementById('nota-lista').style.display = 'none';
    document.getElementById('nota-nueva').style.display = 'block';
    document.getElementById('nota-cancelar').style.display = 'block';
    document.getElementById('nota-boton').textContent = 'Guardar';
    const t = document.getElementById('nota-texto'); t.value = ''; t.focus();
    return;
  }
  const texto = document.getElementById('nota-texto').value.trim();
  if (!texto) { err.textContent = 'Escribí algo para guardar.'; err.style.display = 'block'; return; }
  if (!notaEnviar({op: 'add', alcance: notaAlc, texto: texto})) { err.textContent = 'No se pudo guardar. Probá de nuevo.'; err.style.display = 'block'; return; }
  const d = new Date(), z = {timeZone: 'America/Argentina/Buenos_Aires'};
  const f = d.toLocaleDateString('es-AR', {...z, day: '2-digit', month: '2-digit', year: 'numeric'}) + ' ' + d.toLocaleTimeString('es-AR', {...z, hour: '2-digit', minute: '2-digit', hour12: false});
  NOTAS.unshift({id: 'nueva' + Date.now(), fecha: f, autor: '', alcance: notaAlc, texto: texto, mia: false});
  notaVer(); devolverFoco();
}
function notaBorrar(id) {
  if (notaBorrando !== id) { notaBorrando = id; notaVer(true); return; }  // primer toque: pregunta; segundo: borra
  if (notaEnviar({op: 'del', id: id})) NOTAS = NOTAS.filter(n => n.id !== id);
  notaVer();
}
document.getElementById('nota-texto').addEventListener('focus', () => { try { window.parent.__notasEscribiendo = true; } catch (e) {} });
document.getElementById('nota-texto').addEventListener('blur', () => { try { window.parent.__notasEscribiendo = false; } catch (e) {} });
notaVer();
</script>"""



def _caras_qr(con_wifi: bool, con_imprimir: bool) -> tuple[str, list[str]]:
    """Las otras caras del reloj (Edu, 21/12/2026): QR del WiFi de la sucursal y QR del WhatsApp de ventas web,
    con la flecha ›. Devuelve (html de las caras, lista JS de ids). Clientes: solo WhatsApp; el equipo: WiFi y WhatsApp
    (+ botón Imprimir el cartel del WhatsApp)."""
    import json
    from lector import ticket_whatsapp
    cara = ("display:none;width:230px;height:230px;border-radius:50%;box-sizing:border-box;border:2px solid rgba(21,108,118,.35);"
            "background:#fff;box-shadow:0 6px 18px rgba(21,108,118,.18);flex-direction:column;align-items:center;"
            "justify-content:center;color:#156c76;text-align:center")
    partes, ids = [], []
    foto = Path(__file__).parent / "imagenes" / "qr_wifi.png"
    if con_wifi and foto.exists():
        b64 = base64.b64encode(foto.read_bytes()).decode()
        partes.append(f'<div id="vista-wifi" style="{cara}"><div style="font-size:16px;font-weight:800;color:#37474f;margin-bottom:4px">'
                      f'&#128246; WiFi de la sucursal</div><img src="data:image/png;base64,{b64}" alt="QR del WiFi" '
                      'style="width:150px;height:150px;image-rendering:pixelated"><div style="font-size:16px;font-weight:700;'
                      'margin-top:4px">Escaneá para conectarte</div></div>')
        ids.append("vista-wifi")
    def cara_wa(vista: str, titulo: str, numero: str, url: str, recetas: bool) -> str:
        fn = "imprimir_recetas" if recetas else "imprimir"
        # Tocar el QR de Ventas Web imprime 1 cartel, en todos los links (Edu, 21/12/2026); el botón Imprimir con el
        # selector de copias es solo del equipo. La página trae un ticket entre marcas <!--UNO-->, que se repite n veces.
        con_script = not recetas  # Edu, 21/12/2026: solo el cartel de ventas online se imprime (el de recetas no)
        toca = not recetas
        pagina = json.dumps(ticket_whatsapp.html(1, recetas=recetas)).replace("</", "<\\/") if con_script else ""
        script = ('<script>const PAGINA_' + fn + ' = ' + pagina + ';\nfunction ' + fn + '(n1) {\n'
                  "  const sel = document.getElementById('n_" + fn + "');\n"
                  "  const n = n1 || parseInt(sel && sel.value) || 1, P = PAGINA_" + fn + ";\n"
                  "  const i = P.indexOf('<!--UNO-->') + 10, j = P.indexOf('<!--/UNO-->');\n"
                  "  const doc = P.slice(0, j + 11) + P.slice(i, j).repeat(n - 1) + P.slice(j + 11);\n"
                  "  const f = document.createElement('iframe'); f.style.cssText = 'position:fixed;width:0;height:0;border:0;';\n"
                  "  document.body.appendChild(f);\n"
                  "  f.onload = () => setTimeout(() => { const v = f.contentWindow; v.focus(); v.print(); }, 200);\n"
                  "  f.srcdoc = doc; setTimeout(() => f.remove(), 60000);\n}</script>") if con_script else ""
        boton = ""
        if con_imprimir and not recetas:
            boton = ('<div style="display:flex;gap:6px;align-items:center;justify-content:center;margin-top:4px">'
                     '<select id="n_' + fn + '" aria-label="Copias" style="border:2px solid #25D366;border-radius:10px;background:#fff;'
                     'color:#1a7f3c;font-weight:800;font-size:16px;padding:2px 2px">'
                     + "".join(f'<option value="{n}">{n}</option>' for n in (1, 2, 3, 5, 10, 20)) + '</select>'
                     '<button type="button" onclick="' + fn + '()" style="border:2px solid #25D366;border-radius:14px;'
                     'background:#fff;color:#1a7f3c;font-weight:800;font-size:16px;padding:3px 12px;cursor:pointer">&#128424;&#65039; Imprimir</button></div>')
        qr = ticket_whatsapp._qr_svg(url).replace("<svg ", "<svg width=140 height=140 ")
        toque = f' onclick="{fn}(1)" title="Tocá el QR para imprimir 1 cartel"' if toca else ""
        return (f'<div id="{vista}" style="{cara}"><div style="font-size:16px;font-weight:800;color:#1a7f3c;margin-bottom:4px">'
                f'{titulo}</div><div style="width:140px;height:140px{";cursor:pointer" if toca else ""}"{toque}>{qr}</div>'
                f'<div style="font-size:16px;font-weight:800;margin-top:3px">{numero}</div>{boton}{script}</div>')

    partes.append(cara_wa("vista-wa", "WhatsApp Ventas Web", ticket_whatsapp.NUMERO_VISTO, ticket_whatsapp.URL, False))
    ids.append("vista-wa")
    partes.append(cara_wa("vista-recetas", "Recetas a MITRE (WhatsApp)", ticket_whatsapp.NUMERO_RECETAS_VISTO,
                          ticket_whatsapp.URL_RECETAS, True))
    ids.append("vista-recetas")
    return "".join(partes), ids


def _vistas_reloj(notas_json: str | None, agenda_json: str | None = None) -> tuple[str, str]:
    """Las caras del reloj a las que se llega con la flecha (Edu, 24/12/2026): calculadora, calendario y, si la sesión tiene
    nombre, notas rápidas. Devuelve (html de las caras, lista JS de ids)."""
    import json
    caras, ids = _CARAS_HERRAMIENTAS.replace("__AGENDA__", agenda_json or "null"), ["vista-reloj", "vista-calculadora", "vista-calendario"]
    if notas_json is not None:
        caras += _CARA_NOTAS + _JS_NOTAS.replace("__NOTAS__", notas_json)
        ids.append("vista-notas")
    return caras, json.dumps(ids)


_PANEL_QR = """<div style="font-family:Arial,Helvetica,sans-serif;text-align:center">
<div id="tabs" style="display:flex;gap:6px;justify-content:center;margin-bottom:6px">__TABS__</div>
<div style="display:flex;justify-content:center">__CARAS__</div></div>
<style>.tq { border:2px solid rgba(21,108,118,.55); border-radius:14px; background:#fff; color:#156c76; font-weight:800; font-size:16px; padding:4px 8px; cursor:pointer; white-space:nowrap; }
.tq.on { background:#156c76; color:#fff; }</style>
<script>
const IDS = __IDS__;
function ver(n) {
  IDS.forEach((id, i) => { document.getElementById(id).style.display = i === n ? 'flex' : 'none'; document.getElementById('t_' + id).classList.toggle('on', i === n); });
  try { window.frameElement.style.height = (document.body.scrollHeight + 4) + 'px'; } catch (e) {}
}
ver(0);
</script>"""
_TITULOS_QR = {"vista-wifi": "&#128246; WiFi", "vista-wa": "WhatsApp ventas", "vista-recetas": "Recetas"}


_ESTILO_ICONO_QR = """<style>.st-key-icono_qr button::before { content: ''; display: inline-block; width: 2.6rem; height: 1.5rem; margin-right: .35rem; vertical-align: middle; background: url("data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 52 30%22%3E%3Crect x=%222%22 y=%224%22 width=%2211%22 height=%2222%22 rx=%222.5%22 fill=%22%2337474f%22/%3E%3Crect x=%224%22 y=%227%22 width=%227%22 height=%2214%22 rx=%221%22 fill=%22%2390caf9%22/%3E%3Ccircle cx=%227.5%22 cy=%2223.5%22 r=%221%22 fill=%22%2390caf9%22/%3E%3Cpath d=%22M14 11 L29 6 M14 17 L29 24%22 stroke=%22%23156c76%22 stroke-width=%221.6%22 stroke-dasharray=%222.5 2%22 stroke-linecap=%22round%22 fill=%22none%22/%3E%3Crect x=%2230%22 y=%223%22 width=%2220%22 height=%2224%22 rx=%222%22 fill=%22%23fff%22 stroke=%22%23263238%22 stroke-width=%221.6%22/%3E%3Crect x=%2233%22 y=%226%22 width=%226%22 height=%226%22 fill=%22%23263238%22/%3E%3Crect x=%2241%22 y=%226%22 width=%226%22 height=%226%22 fill=%22%23263238%22/%3E%3Crect x=%2233%22 y=%2218%22 width=%226%22 height=%226%22 fill=%22%23263238%22/%3E%3Crect x=%2241%22 y=%2215%22 width=%222.5%22 height=%222.5%22 fill=%22%23263238%22/%3E%3Crect x=%2244.5%22 y=%2218%22 width=%222.5%22 height=%222.5%22 fill=%22%23263238%22/%3E%3Crect x=%2241%22 y=%2221%22 width=%222.5%22 height=%222.5%22 fill=%22%23263238%22/%3E%3Crect x=%2245%22 y=%2214.5%22 width=%222%22 height=%222%22 fill=%22%23263238%22/%3E%3C/svg%3E") center/contain no-repeat; }
 .st-key-icono_qr [data-testid="stPopoverButton"] [data-testid="stIconMaterial"], .st-key-icono_qr [data-testid="stPopoverButton"] svg:not(.x) { display: none !important; }
 .st-key-icono_qr, .st-key-icono_qr [data-testid="stVerticalBlock"] { gap: 0 !important; }
 .st-key-icono_qr .qr-rotulo { text-align: center; line-height: 1.1; margin-top: .15rem; }
 .st-key-icono_qr .qr-iconos { display: flex; gap: .3rem; justify-content: center; align-items: center; }
 .st-key-icono_qr .qr-iconos svg { width: 1.1rem; height: 1.1rem; }
 .st-key-icono_qr .qr-texto { font-size:1rem; font-weight: 800; color: #156c76; }
/* El QR es un círculo del MISMO diámetro que el del reloj (Edu, 27/12/2026): ícono, "QR" y los logos adentro; todo el círculo se toca. */
.st-key-icono_qr.st-key-icono_qr { width: min(163px, 100%) !important; aspect-ratio: 1; height: auto !important; min-height: 0 !important; margin: 8px auto 0 !important; position: relative;
  box-sizing: border-box; border-radius: 50%; border: 2px solid rgba(21,108,118,.35); box-shadow: 0 6px 18px rgba(21,108,118,.18);
  background: radial-gradient(circle at 30% 25%, rgba(255,255,255,.9), rgba(255,255,255,.4)); display: flex !important; flex-direction: column;
  align-items: center; justify-content: center !important; gap: 0; overflow: hidden; padding-bottom: .5rem; }
.st-key-icono_qr.st-key-icono_qr [data-testid="stPopover"], .st-key-icono_qr.st-key-icono_qr [data-testid="stPopoverButton"] { width: auto; }
.st-key-icono_qr.st-key-icono_qr button { background: transparent !important; border: 0 !important; box-shadow: none !important; padding: 0 !important; min-height: 0 !important;
  font-size:1rem !important; display: flex !important; flex-direction: column; align-items: center; gap: 0; line-height: 1.1; }
.st-key-icono_qr.st-key-icono_qr button::before { width: 2.6rem !important; height: 1.5rem !important; margin: 0 !important; }
.st-key-icono_qr.st-key-icono_qr button::after { content: ''; position: absolute; inset: 0; border-radius: 50%; }
.st-key-icono_qr.st-key-icono_qr > * { pointer-events: none; }  /* todo el círculo se toca: lo de abajo deja pasar el toque al botón */
.st-key-icono_qr.st-key-icono_qr button { pointer-events: auto; }
.st-key-icono_qr.st-key-icono_qr .qr-rotulo { margin-top: .1rem; pointer-events: none; }
.st-key-icono_qr.st-key-icono_qr .qr-iconos svg { width: 1.25rem !important; height: 1.25rem !important; }
.st-key-icono_qr.st-key-icono_qr .qr-texto { font-size:1rem !important; }
.st-key-consultas > :has(> .st-key-icono_qr), .st-key-fila_flechas [data-testid='stColumn']:has(.st-key-icono_qr) { align-self: flex-start !important; align-items: flex-start !important; }
</style>"""


_ROTULO_QR = (
    '<div class="qr-rotulo" translate="no"><div class="qr-iconos">'
    # logo del WiFi
    '<svg viewBox="0 0 24 24" aria-label="WiFi"><path d="M2 9a15 15 0 0 1 20 0M5 13a10 10 0 0 1 14 0M8.5 16.5a5 5 0 0 1 7 0" '
    'fill="none" stroke="#156c76" stroke-width="2.4" stroke-linecap="round"/><circle cx="12" cy="20" r="1.8" fill="#156c76"/></svg>'
    # icono de WhatsApp
    '<svg viewBox="0 0 24 24" aria-label="WhatsApp"><circle cx="12" cy="12" r="11" fill="#25D366"/>'
    '<path d="M12 5.2a6.8 6.8 0 0 0-5.8 10.3L5.2 18.8l3.4-1a6.8 6.8 0 1 0 3.4-12.6z" fill="none" stroke="#fff" stroke-width="1.6" stroke-linejoin="round"/>'
    '<path d="M9.3 8.8c.3 2.2 2.6 4.6 5 5.2l1-1.2-1.7-.9-.7.6c-.9-.4-1.6-1.1-2-2l.6-.7-.9-1.7z" fill="#fff"/></svg>'
    '</div><div class="qr-texto">Ventas Web</div><div class="qr-texto">Sucursal</div><div class="qr-texto">Mitre</div></div>')


def _icono_qr(con_wifi: bool, con_imprimir: bool) -> None:
    """Los QR (WiFi, WhatsApp de ventas web y recetas) salieron del reloj y van en un ícono aparte con su desplegable
    (Edu, 24/12/2026). Tocar el QR de ventas imprime 1 cartel; el botón Imprimir con copias es solo del equipo."""
    caras, ids = _caras_qr(con_wifi, con_imprimir)
    tabs = "".join(f'<button type="button" class="tq" id="t_{i}" onclick="ver({n})">{_TITULOS_QR.get(i, i)}</button>' for n, i in enumerate(ids))
    import json
    panel = _PANEL_QR.replace("__TABS__", tabs).replace("__CARAS__", caras).replace("__IDS__", json.dumps(ids))
    with st.container(key="icono_qr"):
        # Edu, 24/12/2026: el dibujo del ícono es un celular apuntando a un QR (SVG por CSS; el texto es solo "QR")
        st.markdown(_ESTILO_ICONO_QR, unsafe_allow_html=True)
        with st.popover("QR", help=None):
            with st.container(key="qr_cuerpo"):  # app.py no esconde el iframe de esta caja (scripts de alto 0 sí)
                components.html(panel, height=320)
        # Edu, 24/12/2026: sin flecha en el botón; abajo el logo del WiFi, el de WhatsApp y "Ventas Web · Sucursal Mitre"
        st.markdown(_ROTULO_QR, unsafe_allow_html=True)


def _panel_ofertas(modo: str, imprime: bool = True) -> None:
    """Ofertas animadas que se alternan con el reloj (Edu, 27/12/2026): modo "clientes" (solo mirar) o "equipo" (Precios
    Salón/Repo: tocar una la suma a la lista para imprimir, con "Sin cartel" en las que nadie imprimió)."""
    import ofertas_clientes
    import informe_precios
    try:
        del_word, del_excel = listas(solo_leer=True)
        firma = (precios.mtime(), _mtime(ofertas.ARCHIVO), _mtime(ofertas.ARCHIVO_MES), _mtime(proveedores.ARCHIVO),
                 _mtime(ofertas_clientes.oc.APROBADOS))
        ofertas_clientes.panel([del_word, del_excel, aprobados()], hoy(), firma, modo,
                               informe_precios._impresos() if (modo == "equipo" and imprime) else None, imprime)
    except Exception:
        pass  # las ofertas animadas nunca tiran la pantalla


def _reloj(con_clima: bool = False, con_wifi: bool = False, con_imprimir: bool = False, con_notas: bool = False,
           con_qr: bool = True, ofertas_animadas: str | None = None, ofertas_imprime: bool = True) -> None:
    """Reloj con la hora de Argentina, que se actualiza solo (Edu, 18/12/2026). En Consulta clientes lleva también la fecha con el
    día y el clima de Santiago del Estero. La flecha › pasa a la calculadora, al calendario del mes y (con sesión) a las notas
    rápidas; los QR van en un ícono aparte."""
    import notas_rapidas
    autor = _autor_notas() if con_notas else None
    with st.container(key="reloj_visible"):  # el único iframe con alto: no se saca del flujo (app.py)
        caras, ids = _vistas_reloj(notas_rapidas.para_reloj(autor) if autor else None,
                                  notas_rapidas.agenda_para_reloj(autor) if autor else None)
        html_reloj = ((_CIELO_ESTILO + _RELOJ).replace("__CLIMA__", _CIELO + (_CLIMA if con_clima else "")).replace("__TURNOS__", _turnos_de_la_sesion())
                      .replace("__QRS__", caras).replace("__VISTAS__", ids))
        components.html(html_reloj, height=175)  # 29 % más chico (Edu, 20/12/2026): 246 px × 0,71
    if ofertas_animadas:
        _panel_ofertas(ofertas_animadas, ofertas_imprime)
    if autor:
        notas_rapidas.caja_oculta(autor)
    if con_qr:
        _icono_qr(con_wifi, con_imprimir)


def _persona_de_la_sesion() -> str | None:
    """Quien se identificó (sesión o ficha de la compu), o None."""
    import perfiles
    persona = st.session_state.get("persona_activa")
    if not persona:
        try:
            ficha = st.context.cookies.get("trz_ficha")
            if perfiles.leer_ficha(ficha, st.secrets.to_dict()):
                persona = perfiles.persona_de_ficha(ficha)
                if (perfiles.leer_ficha(ficha, st.secrets.to_dict()) or "") == "Germán":
                    persona = None
        except Exception:
            persona = None
    return persona


def _autor_notas() -> str | None:
    """Quién firma las notas: la persona identificada; el ROC (Germán Ibarra) entra como "Germán ROC". Sin sesión, nadie
    (Auto Consultas Clientes no tiene notas)."""
    if st.session_state.get("perfil") == "Germán":
        return "Germán ROC"
    return _persona_de_la_sesion()


def _turnos_de_la_sesion() -> str:
    """Los turnos de quien se identificó (sesión o ficha de la compu), como lista JSON para el contador del reloj.
    "[]" si nadie se identificó o no tiene horario cargado (Edu, 19/12/2026)."""
    persona = _persona_de_la_sesion()
    if st.session_state.get("perfil") == "Germán":  # el ROC (Germán Ibarra) no figura en la tabla: no es Germán Francavilla
        return "[]"
    return turnos.para_reloj(persona)


SEGUNDOS_CONSULTA = 60  # ?consulta (clientes): más tiempo para leer (Edu, 18/12/2026: 6 → 15 → 60)
_SCRIPT_VOLVER_AL_ESCANER = """<script>
const doc = window.parent.document;
const caja = doc.querySelector('.st-key-pistola input');
const a = doc.activeElement;
// Si se está escribiendo en otra caja (por ejemplo el Asistente), no se le roba el cursor.
const escribiendo = a && a !== doc.body && !a.closest('.st-key-pistola') && /^(INPUT|TEXTAREA|SELECT)$/.test(a.tagName);
if (caja && !escribiendo && !doc.defaultView.__notasEscribiendo) caja.focus({preventScroll: true});
</script>"""


def _cuenta(hasta: float) -> str:
    import math
    import time
    return f'<div class="verif-cuenta">{max(1, math.ceil(hasta - time.time()))}</div>'


def _fin_del_cuadro() -> None:
    """Cuando el cuadro desaparece, el cursor vuelve solo al escáner para seguir escaneando (Edu, 18/12/2026)."""
    if st.session_state.pop("_verif_mostrando", False):
        components.html(_SCRIPT_VOLVER_AL_ESCANER, height=0)


def _foto_html(o, codigo: str) -> str:
    """La foto del producto (la misma del Asistente), si ya está; si todavía se busca, el cuadro se completa solo
    en la próxima vuelta del reloj."""
    try:
        nombre = f"{o.producto} {o.presentacion}".strip()
        foto, _ = miniaturas.foto_sin_esperar(codigo or o.codigo, nombre, o.laboratorio or "")
    except Exception:
        return ""
    if not foto:
        return ""
    if not str(foto).startswith("http"):
        try:
            ruta = Path(str(foto))
            tipo = "png" if ruta.suffix.lower() == ".png" else "jpeg"
            foto = f"data:image/{tipo};base64," + base64.b64encode(ruta.read_bytes()).decode()
        except OSError:
            return ""
    return f'<img src="{html.escape(str(foto))}" alt="" style="height:7.5rem;max-width:7.5rem;object-fit:contain;border-radius:.6rem">'


def _grande(texto: str) -> str:
    """El precio grande del cartel, siempre en una línea: la letra se achica según el largo (Edu, 19/12/2026)."""
    letra = f"min(3.6rem, {90 / (max(len(texto), 6) * 0.62):.1f}cqw)"
    return f'<div class="grande" style="font-size:{letra}">{texto}</div>'


def _cartel_pantalla(c, foto: str = "") -> str:
    """El resultado con el mismo formato del cartel impreso (Edu, 18/12/2026): nombre, código, PRECIO REGULAR
    tachado, % DTO y el precio grande, y la vigencia al pie."""
    e = html.escape
    # La descripción siempre en un renglón: la letra se achica según el largo (Edu, 19/12/2026)
    ancho = 58 if foto else 90
    letra = f"min(1.5rem, {ancho / (max(len(c.nombre), 8) * 0.6):.1f}cqw)"
    texto = (f'<div class="nom" style="font-size:{letra};white-space:nowrap">{e(c.nombre)}</div>'
             f'<div class="cod">{e(c.linea2)}</div>')
    if foto:  # con el aviso de que la foto es ilustrativa (la presentación puede ser otra)
        foto = (f'<div style="text-align:center;line-height:1.1">{foto}<div style="font-size:1rem;color:#666;margin-top:.15rem">'
                'Imagen ilustrativa</div></div>')
        texto = f'<div class="con-foto">{foto}<div style="flex:1;min-width:0">{texto}</div></div>'
    if c.formato == "P":
        cuerpo = f'<div class="reg">PRECIO REGULAR</div>{_grande(carteles.plata(c.regular))}'
    elif c.formato == "A":  # 2x1: arriba chico "OFERTA PAGÁS C/U $mitad", abajo grande "2X1 PAGÁS $precio"
        cuerpo = (f'<div class="chico">OFERTA PAGÁS C/U {carteles.plata(c.regular / 2)}</div>'
                  f'<div class="pct" style="text-decoration:none">2X1 PAGÁS</div>'
                  f'{_grande(carteles.plata(c.regular))}')
    elif c.formato == "linea":
        cuerpo = f'<div class="grande">{e(c.texto_oferta)}</div>'
    else:
        reg = (f'<div class="reg">PRECIO REGULAR <s>{carteles.plata(c.regular)}</s></div>' if c.regular else "")
        pct = (f'<div class="pct">{round(c.descuento * 100):g}%<small>DTO</small></div>' if c.descuento
               else '<div class="pct" style="text-decoration:none">OFERTA</div>')
        cuerpo = reg + pct + f'{_grande(carteles.plata(c.oferta))}'
    vig = c.vigencia()
    return (f'<div class="verif-cartel">{texto}{cuerpo}' + (f'<div class="vig">{e(vig)}</div>' if vig else "")
            + (_PIE_FESTIVO if FESTIVO else "") + "</div>")


def _avisar_faltante_de(it: dict) -> None:
    import chat_german
    o = it.get("oferta")
    chat_german.boton_avisar_faltante(f"{o.producto} {o.presentacion}".strip() if o else "", it["codigo"], (o.id if o else "") or "", "esc")


@st.cache_data(ttl=300, show_spinner=False)
def _codigos_dudosos(dia: date) -> tuple[str, ...]:
    """Códigos con oferta dudosa (Excel y Zafiro no coinciden) sin confirmar: no llevan flecha hasta que se confirmen."""
    try:
        return tuple(o.codigo for o, _, _ in zafiro.dudosas_vigentes(sum(listas(), []), dia))
    except Exception:
        return ()


def _flecha_html(codigo: str, o, publico: bool) -> str:
    a = aviso_de_cambio(codigo, o, publico)
    return ESTILO_FLECHA + a if a else ""


def aviso_de_cambio(codigo: str, o: Oferta | None, publico: bool = False) -> str:
    """La flechita de precio de los últimos 7 días (Edu, 30/12/2026). Siempre flecha + palabra, no solo color.
    Equipo: sube (rojo) y baja (verde), con "Revisá el cartel". Clientes: solo las bajas, sin nada interno.
    Si solo empezó o terminó una oferta, lo dice y no habla de aumento. Sin dato confiable, vacío."""
    dia = hoy()
    c = zafiro.cambio_reciente(codigo, dia)
    if c is None or codigo in _codigos_dudosos(dia) or (o is not None and o.codigo in _codigos_dudosos(dia)):
        return ""
    fecha = f"{c['fecha']:%d/%m}"
    if o is not None and o.precio_oferta is not None:
        if o.desde and 0 <= (dia - o.desde).days <= zafiro.DIAS_DE_FLECHA and abs(c["nuevo"] - o.precio_oferta) <= 1:
            return "" if publico else f'<div class="flecha-precio oferta">🏷️ Empezó una oferta · {fecha} (no es un aumento)</div>'
        if c["sentido"] == "sube" and o.hasta and 0 <= (dia - o.hasta).days <= zafiro.DIAS_DE_FLECHA \
                and abs(c["anterior"] - o.precio_oferta) <= 1:
            return "" if publico else f'<div class="flecha-precio oferta">🏷️ Terminó una oferta · {fecha} (volvió al regular)</div>'
    if c["sentido"] == "baja":
        texto = f"🔻 Bajó {c['pct']}% · {fecha} · antes {carteles.plata(c['anterior'])}"
        return f'<div class="flecha-precio baja">{texto}</div>'
    if publico:
        return ""
    texto = f"🔺 Subió {c['pct']}% · {fecha} · antes {carteles.plata(c['anterior'])}"
    return f'<div class="flecha-precio sube">{texto} · Revisá el cartel</div>'


ESTILO_FLECHA = """<style>
.flecha-precio { margin: .5rem .8rem 0; padding: .45rem .7rem; border-radius: .7rem; font-weight: 800; font-size: 1.15rem; text-align: center; }
.flecha-precio.sube { background: #fdecec; color: #b71c1c; border: 2px solid #b71c1c; }
.flecha-precio.baja { background: #e6f6e9; color: #1b6e2d; border: 2px solid #1b6e2d; }
.flecha-precio.oferta { background: #fff5dc; color: #7a5200; border: 2px solid #b27b00; }
</style>"""


def _datos_verificador(it: dict, publico: bool = False) -> str:
    """El cuadro del verificador (nombre grande, precio enorme y código) de un artículo escaneado."""
    o, dia = it["oferta"], hoy()
    if publico:  # clientes (?consulta): sin textos internos, solo "consultá en el mostrador"
        if o is None or carteles.estado(o, dia, it["precio"]) != carteles.LISTO:
            nom = html.escape(f"{o.producto} {o.presentacion}".strip()) if o else f"Código {html.escape(it['codigo'])}"
            return (f'<div class="verif-nombre">{nom}</div>'
                    '<div class="verif-aviso">Este precio no está disponible acá. Consultalo en el mostrador 🙂</div>')
    if o is None:
        return (f'<div class="verif-nombre">Código {html.escape(it["codigo"])}<small>No está en las listas</small></div>'
                '<div class="verif-aviso">⚠️ Cargalo abajo para poder imprimirlo</div>')
    nombre = html.escape(f"{o.producto} {o.presentacion}".strip())
    lab = f"<small>{html.escape(o.laboratorio)}</small>" if o.laboratorio else ""
    cabeza = f'<div class="verif-nombre">{nombre}{lab}</div>'
    if (publico or st.session_state.get("_modo_equipo")) and (foto := _foto_html(o, it["codigo"])):  # con la foto del producto (Edu, 18/12/2026)
        cabeza = (f'<div style="display:flex;align-items:center;gap:.8rem;border-bottom:3px solid #e3e8ea">{foto}'
                  f'<div class="verif-nombre" style="flex:1;border:none">{nombre}{lab}</div></div>')
    estado = carteles.estado(o, dia, it["precio"])
    if estado != carteles.LISTO:
        motivo = carteles.por_que_no(o, it["precio"]) or ("Oferta vencida." if estado == carteles.VENCIDA else "Sin modelo de cartel.")
        return cabeza + f'<div class="verif-aviso">⚠️ {html.escape(motivo)} Completalo abajo.</div>'
    c = carteles.cartel_de(o, it["precio"], it["leyenda"])
    # El mismo formato del cartel impreso, con la foto si está, en TODAS las pantallas donde se ve un precio escaneado
    # (clientes, Precios Equipo Mitre y Escáner de Precios): Edu, 19/12/2026.
    return _cartel_pantalla(c, _foto_html(o, it["codigo"])) + _flecha_html(it["codigo"] or o.codigo, o, publico)
    pie = f'<div class="verif-codigo">Código: {html.escape(it["codigo"] or o.codigo or "")}</div>'
    if c.formato == "P":
        etiqueta, importe, tachado = '<div class="etiqueta regular">PRECIO REGULAR</div>', carteles.plata(c.regular), ""
    elif c.formato == "A":  # 2x1: se paga el precio de una unidad (Edu, 5/12/2026)
        etiqueta, importe = '<div class="etiqueta">2X1 · LLEVÁS 2 Y PAGÁS 1</div>', carteles.plata(c.regular)
        tachado = ""
    elif c.formato == "linea":
        etiqueta, importe, tachado = '<div class="etiqueta">OFERTA</div>', html.escape(c.texto_oferta), ""
    else:
        # Precios Equipo Mitre (Edu, 18/12/2026): el % de descuento bien destacado y el precio anterior grande, para
        # comparar de un vistazo.
        pct = (f'<div class="pct-equipo">{round(c.descuento * 100):g}% <small>DE DESCUENTO</small></div>' if c.descuento else "")
        etiqueta = f'<div class="etiqueta">OFERTA</div>{pct}'
        importe = carteles.plata(c.oferta)
        tachado = (f'<div class="tachado">Antes <s>{carteles.plata(c.regular)}</s></div>' if c.regular else "")
    vig = c.vigencia()
    # El precio siempre en una sola línea: la letra se achica según el largo (Edu, 19/12/2026)
    letra = f"min(3.6rem, {92 / (max(len(importe), 6) * 0.68):.1f}cqw)"
    return (cabeza + f'<div class="verif-precio">{etiqueta}<div class="importe" style="font-size:{letra};white-space:nowrap">{importe}</div>{tachado}</div>' + pie
            + (f'<div class="verif-vigencia">{html.escape(vig)}</div>' if vig else ""))


def _cuadro_vigente(equipo: bool = True) -> bool:
    """¿Hay un precio a la vista (con su cuenta regresiva)? Solo entonces la pantalla se actualiza sola."""
    import time
    if equipo:
        return bool(_tanda()) and time.time() < st.session_state.get("_verif_hasta", 0)
    return bool(st.session_state.get("_pub_item")) and time.time() < st.session_state.get("_pub_hasta", 0)


def _actualizable(cuerpo, vivo: bool, cada: float = 0.5):
    """Cada pantalla abierta se actualizaba sola cada medio segundo aunque no hubiera nada para mostrar: con varias PC
    a la vez el servidor gratis se saturaba y el 2º escaneo no entraba (Edu, 22/12/2026). Ahora solo se actualiza
    sola mientras el precio está a la vista; después se queda quieta."""
    return st.fragment(run_every=cada if vivo else None)(cuerpo)


def _pantalla_verificador() -> None:
    vivo = _cuadro_vigente(True)
    _actualizable(_pantalla_verificador_cuerpo, vivo)(vivo)


def _pantalla_verificador_cuerpo(vivo: bool = False) -> None:
    """Como un verificador de precios de supermercado (Edu, 18/12/2026): al escanear se ve 3 segundos el nombre, el
    precio enorme y el código; después vuelve a "Escaneá el código"."""
    import time

    st.markdown(ESTILO_VERIFICADOR, unsafe_allow_html=True)
    tanda = _tanda()
    mostrar = bool(tanda) and time.time() < st.session_state.get("_verif_hasta", 0)
    if mostrar:  # sin el recuadro de espera (Edu, 18/12/2026): cuando no hay resultado, no se ve nada
        with st.container(key="verificador"):
            st.session_state["_verif_mostrando"] = True
            st.markdown(_cuenta(st.session_state["_verif_hasta"]) + _datos_verificador(tanda[-1]), unsafe_allow_html=True)
    else:
        if vivo:  # se terminó el tiempo: una pasada completa y la pantalla queda quieta
            st.rerun()
        _fin_del_cuadro()


def _consultar_codigo(codigo: str) -> None:
    import time
    if st.session_state.get("_modo_equipo"):  # Precios Equipo Mitre: se ve 1 minuto y se suma a la lista para imprimir
        _sumar_codigo(codigo)
        st.session_state["_verif_hasta"] = time.time() + SEGUNDOS_EQUIPO
        st.session_state["_eq_asist_hasta"] = 0  # se escaneó: el escáner queda abierto aunque el Asistente tenga algo
        st.session_state.pop("_busqueda_nombre", None)
        return
    st.session_state["_pub_item"] = {"oferta": _oferta_de_codigo(codigo), "precio": None, "codigo": codigo, "leyenda": ""}
    st.session_state["_pub_hasta"] = time.time() + st.session_state.get("_pub_segundos", SEGUNDOS_VERIFICADOR)
    st.session_state.pop("_busqueda_nombre", None)


def _al_consultar() -> None:
    if not st.session_state.get("_modo_equipo"):  # Consulta clientes: al escanear, se corta el "¡Gracias por responder!"
        import experiencia

        experiencia.cortar_gracias()
    for escrito in _textos_de_la_pistola():
        _procesar_consulta(escrito)


def _procesar_consulta(escrito: str) -> None:
    if re.search(r"[A-Za-zÁÉÍÓÚáéíóúÑñ]", escrito):
        st.session_state["_busqueda_nombre"] = escrito
        return
    if codigo := ofertas.solo_digitos(escrito):
        _consultar_codigo(codigo)


SEGUNDOS_EQUIPO = 60  # Precios Equipo Mitre: el precio escaneado se ve 1 minuto en el lugar del reloj (Edu, 18/12/2026)
SEGUNDOS_EQUIPO_ASISTENTE = 60  # el escáner vuelve a abrirse tras 1 minuto sin usar el Asistente (Edu, 18/12/2026)


def plegar_escaner_si_asistente(selector: str = ".st-key-escaner_equipo", rotulo: str = "📷 Abrir el escáner de precios",
                                con_cursor: bool = True) -> None:
    import time
    vivo = time.time() < st.session_state.get("_eq_asist_hasta", 0)  # solo se revisa sola mientras está plegado
    _actualizable(_plegar_escaner_cuerpo, vivo, 2)(selector, rotulo, con_cursor, vivo)


def _plegar_escaner_cuerpo(selector: str = ".st-key-escaner_equipo", rotulo: str = "📷 Abrir el escáner de precios",
                           con_cursor: bool = True, vivo: bool = False) -> None:
    """Precios Equipo Mitre y planilla: mientras se usa el Asistente (abajo de todo), lo de arriba se pliega y queda un
    botón para abrirlo; tras 1 minuto sin usar el Asistente se abre solo (Edu, 18-19/12/2026)."""
    import time
    if time.time() < st.session_state.get("_eq_asist_hasta", 0):
        st.markdown(f"<style>{selector} {{ display: none !important; }}</style>", unsafe_allow_html=True)
        if st.button(rotulo, key="abrir_escaner_eq", width="stretch"):
            st.session_state["_eq_asist_hasta"] = 0
            st.rerun(scope="fragment")
        st.session_state["_eq_plegado"] = True
    elif st.session_state.get("_eq_plegado", False):
        if vivo:  # pasó el minuto: una pasada completa y se detiene
            st.rerun()
        st.session_state.pop("_eq_plegado", None)
        if con_cursor:
            components.html(_SCRIPT_VOLVER_AL_ESCANER, height=0)  # se abrió de nuevo: el cursor vuelve al escáner


def _reloj_o_precio(equipo: bool = True, con_clima: bool = False, con_reloj: bool = True) -> None:
    vivo = _cuadro_vigente(equipo)
    _actualizable(_reloj_o_precio_cuerpo, vivo)(equipo, con_clima, con_reloj, vivo)


def _reloj_o_precio_cuerpo(equipo: bool = True, con_clima: bool = False, con_reloj: bool = True,
                           vivo: bool = False) -> None:
    """El precio escaneado ocupa el lugar del reloj (Edu, 18/12/2026): el reloj desaparece mientras se ve el precio.
    Precios Equipo Mitre: 1 minuto y se suma a la lista. Consultar Precios (clientes): el tiempo de clientes."""
    import time

    st.markdown(ESTILO_VERIFICADOR, unsafe_allow_html=True)
    if equipo:
        tanda = _tanda()
        item, hasta = (tanda[-1] if tanda else None), st.session_state.get("_verif_hasta", 0)
    else:
        item, hasta = st.session_state.get("_pub_item"), st.session_state.get("_pub_hasta", 0)
    if item and time.time() < hasta:
        with st.container(key="verificador"):
            st.session_state["_verif_mostrando"] = True
            if equipo:  # Edu, 20/12/2026: al mostrar un precio se esconden al instante el reloj y el Asistente (vuelven tras 1 minuto sin usar)
                st.markdown("<style>.st-key-consultas { display: none !important; }</style>", unsafe_allow_html=True)
            if not equipo:  # clientes: mientras dura el cartel, desde Felices Fiestas hasta "Escaneá tu producto" se esconde (Edu, 19/12/2026)
                st.markdown("<style>[data-testid='stElementContainer']:has(.logo-publico),"
                            " .st-key-reloj_clientes, .st-key-ofertas_clientes, .kiosco-hola, .kiosco-nombre, .kiosco-esc { display: none !important; }</style>", unsafe_allow_html=True)
            st.markdown(_cuenta(hasta) + _datos_verificador(item, publico=not equipo), unsafe_allow_html=True)
            if equipo:  # Edu, 27/12/2026: avisar el faltante de lo escaneado, con nombre y código ya cargados
                _avisar_faltante_de(item)
    else:
        if vivo:  # se terminó el tiempo: una pasada completa y la pantalla queda quieta
            st.rerun()
        _fin_del_cuadro()
        if con_reloj:
            _reloj(con_clima=con_clima, con_wifi=equipo, con_imprimir=equipo, con_notas=equipo)


def _lista_para_imprimir(con_fotos: bool = True) -> None:
    """Lo escaneado se va agrupando (el último arriba) con "Imprimir todos" y "Limpiar"."""
    if not _tanda():
        return
    _descarga(simple=True)
    dia = hoy()
    for pos, it in enumerate(reversed(_tanda())):
        o = it["oferta"]
        est = carteles.estado(o, dia, it["precio"])
        icono = carteles.ICONOS[est]
        titulo = (f"{icono} Código {it['codigo']} · falta cargarlo" if o is None else
                  f"{icono} {o.producto} {o.presentacion}".rstrip() + f" · {o.texto_oferta()}"
                  + (f" · ×{copias(it)}" if copias(it) > 1 else ""))
        with st.expander(titulo, expanded=(pos == 0 and est != carteles.LISTO), key=f"detalle_{it['id']}"):
            _tarjeta(it, con_fotos)


@st.fragment(run_every=0.5)
def _pantalla_publica() -> None:
    import time

    st.markdown(ESTILO_VERIFICADOR, unsafe_allow_html=True)
    item = st.session_state.get("_pub_item")
    if item and time.time() < st.session_state.get("_pub_hasta", 0):
        with st.container(key="verificador"):
            st.session_state["_verif_mostrando"] = True
            st.markdown(_cuenta(st.session_state["_pub_hasta"]) + _datos_verificador(item, publico=True),
                        unsafe_allow_html=True)
    else:
        _fin_del_cuadro()


def _escanear_con_foto(destino=None) -> None:
    """Opción de foto para leer el código de barras con la cámara del celular (Edu, 18/12/2026).
    destino: qué hacer con el código leído (por defecto, consultarlo; en Gestión de Precios, sumarlo a la lista)."""
    from lector.imagen import abrir, leer_codigos_de_producto

    ronda = st.session_state.get("_foto_pub_n", 0)
    # El botón de subir queda escondido: se abre con el 📷 de adentro de la caja (lector/barra.py) y se lee solo.
    # 19/12/2026 (Edu): la foto va solo como 📷 dentro del escáner; el botón rojo suelto abajo "no tiene sentido".
    st.markdown("<style>.st-key-foto_pub { position: absolute; width: 1px; height: 1px; overflow: hidden; opacity: 0; }</style>",
                unsafe_allow_html=True)
    # En el celular el 📷 abre directo la cámara trasera (capture) y la foto se lee sola (Edu, 19/12/2026).
    components.html("<script>const d=window.parent.document;function aj(){d.querySelectorAll('.st-key-foto_pub input[type=file]')"
                    ".forEach(i=>{if(i.getAttribute('capture')!=='environment')i.setAttribute('capture','environment');"
                    "i.setAttribute('accept','image/*');});}aj();new MutationObserver(aj).observe(d.body,{childList:true,subtree:true});</script>",
                    height=0)
    with st.container(key="foto_pub"):
        foto = st.file_uploader("📷 Escanear con una foto", type=["jpg", "jpeg", "png", "webp", "heic", "heif"],
                                key=f"foto_pub_{ronda}")
    ultima = st.session_state.get("_foto_pub_ultima")
    if ultima is not None:  # solo Omar y solo si Drive está listo: la foto escaneada se guarda si él lo pide
        import guardar_en_drive
        if guardar_en_drive.boton("Precios", "ultima", ultima, "☁️ Guardar la última foto escaneada en Drive"):
            st.session_state.pop("_foto_pub_ultima", None)
    if foto is None:
        return
    try:
        import guardar_en_drive
        if guardar_en_drive.disponible():
            st.session_state["_foto_pub_ultima"] = foto.getvalue()
    except Exception:
        pass
    try:
        codigos = leer_codigos_de_producto(abrir(foto))
    except Exception:
        codigos = []
    st.session_state["_foto_pub_n"] = ronda + 1  # vacía la foto para la próxima
    if codigos:
        (destino or _consultar_codigo)(codigos[0])
    else:
        st.warning("No se pudo leer el código. Sacá la foto de cerca, derecha y con buena luz, o escribilo arriba.")
        return
    st.rerun()


def _lector_con_barras() -> None:
    """El lector con las barras de un código de barras de fondo, la línea roja y la caja con el cursor en el centro
    (Edu, 19/12/2026: vale para Auto Consultas Clientes y Precios Equipo Mitre)."""
    import base64
    import random
    azar, x, barras = random.Random(4), 0, []
    while x < 360:  # barras de fondo del lector (dibujo de un código de barras)
        w = azar.choice([2, 3, 4, 6])
        barras.append(f'<rect x="{x}" y="0" width="{w}" height="100" fill="#156c76"/>')
        x += w + azar.choice([2, 3, 5, 7])
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="360" height="100" preserveAspectRatio="none" viewBox="0 0 360 100">'
           + "".join(barras) + "</svg>")
    barras_b64 = base64.b64encode(svg.encode()).decode()
    st.markdown("<style>"
                ".st-key-pistola_verificador .dibujo-barras { display: none; }"
                ".st-key-pistola_verificador .st-key-pistola { position: relative; overflow: hidden; padding: 3rem 1.4rem !important; }"
                ".st-key-pistola_verificador .st-key-pistola::before { content: ''; position: absolute; inset: 0; opacity: .16;"
                f" background: url(data:image/svg+xml;base64,{barras_b64}) center/100% 100%; pointer-events: none; }}"
                ".st-key-pistola_verificador .st-key-pistola::after { content: ''; position: absolute; left: 0; right: 0; top: 50%;"
                " height: 3px; background: rgba(229,57,53,.65); pointer-events: none; }"
                ".st-key-pistola_verificador .st-key-pistola [data-testid='stElementContainer'] { position: relative; z-index: 2; }"
                ".st-key-pistola_verificador .st-key-pistola input { text-align: center; }"
                ".kiosco-flechas { text-align: center; font-size: 2.8rem; line-height: .6; color: #e53935; font-weight: 900; margin: -.6rem 0 1rem; }"
                "</style>", unsafe_allow_html=True)


ESTILO_FILA_RELOJ = """<style>
.st-key-fila_flechas [data-testid='stHorizontalBlock'] { flex-wrap: nowrap !important; align-items: stretch; gap: .3rem; }  /* las dos columnas del mismo alto: el QR queda centrado frente al reloj */
.st-key-fila_flechas [data-testid='stColumn'] { min-width: 0 !important; }
.st-key-fila_flechas .kiosco-flechas { margin: 0; }
.st-key-fila_flechas .st-key-icono_qr { width: 100%; display: flex; flex-direction: column; align-items: center; margin-top: .8rem; }
.st-key-fila_flechas .st-key-icono_qr button { padding: .4rem .8rem; min-height: 0; font-size: 1.15rem; }
.st-key-fila_flechas .st-key-icono_qr button::before { width: 3.6rem !important; height: 2rem !important; }
.st-key-fila_flechas .st-key-icono_qr .qr-iconos svg { width: 1.8rem; height: 1.8rem; }
.st-key-fila_flechas .st-key-icono_qr .qr-texto { font-size:1rem; }
.st-key-fila_flechas [data-testid='stColumn'] { display: flex; align-items: center; }
.st-key-fila_flechas [data-testid='stColumn'] > div { width: 100%; }
@media (max-width: 640px) { .st-key-fila_flechas { margin-bottom: .4rem; } }  /* lugar para el rótulo bajo el ícono de QR */
.st-key-fila_flechas { margin-bottom: .4rem; max-width: 40rem; margin-left: auto; margin-right: auto; }  /* en PC, QR y reloj junto al ancho del escáner */
.st-key-fila_flechas .st-key-reloj_visible { margin-top: -.4rem; }
.st-key-fila_flechas .st-key-reloj_visible [data-testid="stElementContainer"] { height: auto !important; }  /* que la fila ocupe todo el reloj, con los mini íconos y la nota */
/* calculadora / calendario a la vista (Edu, 27/12/2026): se ve SOLO la herramienta, centrada, sin el panel blanco gigante de antes */
.st-key-fila_flechas .st-key-reloj_visible.grande iframe { position: fixed !important; z-index: 1000; left: 50% !important; right: auto !important;
  transform: translate(-50%, -50%); top: 50%; width: 320px !important; max-width: 94vw; margin: 0; height: 310px !important;
  background: transparent !important; border-radius: 0; box-shadow: none; }
</style>"""


# Auto Consultas Clientes en una sola pantalla de notebook (Edu, 27/12/2026): título, reloj, QR, escáner y encuesta sin deslizar.
# Todo se mide con el alto de la pantalla (vh); en el celular (angosto) queda como estaba.
ESTILO_CLIENTES_UNA_PANTALLA = """<style>
@media (min-width: 900px) {
  [data-testid='stHeader'] { backdrop-filter: none !important; -webkit-backdrop-filter: none !important; }
  [data-testid='stMainBlockContainer'] { padding-top: 1rem !important; padding-bottom: .4rem !important; }
  .kiosco-hola { font-size: clamp(1.8rem, 6vh, 3.6rem) !important; margin-top: 0 !important; }
  .kiosco-nombre { font-size: clamp(.8rem, 2.1vh, 1.05rem) !important; }
  .kiosco-esc { font-size: clamp(1.35rem, 4.4vh, 2.4rem) !important; margin-top: .1rem !important; }
  .st-key-fila_flechas { max-width: 34rem !important; margin-bottom: .1rem !important; }
  /* Edu, 28/12/2026: en PC, en la misma fila: reloj a la izquierda, escáner (la búsqueda) al medio y QR a la derecha, como en los demás links.
     La fila del reloj y el QR no ocupa alto (height 0, desborda) y el escáner sube a su misma altura. */
  @media (min-width: 1000px) {
    .st-key-fila_flechas { max-width: min(60rem, 94vw) !important; margin-bottom: -13rem !important; position: relative; z-index: 2; }
    .st-key-fila_flechas [data-testid='stHorizontalBlock'] { justify-content: space-between; }
    .st-key-fila_flechas [data-testid='stColumn'] { flex: 0 0 12rem !important; width: 12rem !important; min-width: 0 !important; }
    .st-key-fila_flechas [data-testid='stColumn']:last-child { justify-content: flex-end; }
    .st-key-pistola_verificador { max-width: 34rem !important; margin-top: .4rem !important; }
  }
  .st-key-fila_flechas [data-testid='stColumn'] { justify-content: center; }
  .st-key-fila_flechas .st-key-icono_qr { margin-top: 0 !important; }
  .st-key-fila_flechas .st-key-icono_qr button { font-size: clamp(1.2rem, 3.2vh, 1.9rem) !important; padding: .55rem 1.1rem !important; }
  .st-key-fila_flechas .st-key-icono_qr button::before { width: clamp(4rem, 9.6vh, 6.4rem) !important; height: clamp(2.2rem, 5.6vh, 3.6rem) !important; }
  .st-key-fila_flechas .st-key-icono_qr .qr-iconos svg { width: clamp(2rem, 4.6vh, 3.1rem) !important; height: clamp(2rem, 4.6vh, 3.1rem) !important; }
  .st-key-fila_flechas .st-key-icono_qr .qr-texto { font-size: clamp(.95rem, 2.5vh, 1.35rem) !important; }
  .st-key-pistola_verificador { margin-top: -.3rem; }
  .logo-publico { justify-content: center; font-size: clamp(.9rem, 2.3vh, 1.15rem) !important; margin: .1rem 0 !important; }
  .logo-publico img { height: 1.6rem !important; width: 1.6rem !important; }
  .fiesta-fondo span { font-size: clamp(1.2rem, 3.4vh, 2rem) !important; }
  .st-key-experiencia { margin-top: .1rem !important; }
  .st-key-experiencia .exp-t { font-size: clamp(1rem, 2.6vh, 1.25rem) !important; padding: 0 !important; line-height: 1.3 !important; }
  .st-key-experiencia .exp-prev { min-height: clamp(2.4rem, 6vh, 4rem) !important; font-size: clamp(1rem, 2.4vh, 1.4rem) !important; }
  .st-key-experiencia .exp-prev .cara { font-size: clamp(2rem, 5vh, 3.2rem) !important; }
  .st-key-experiencia [data-testid='stVerticalBlock'] { gap: .2rem !important; }
  .st-key-exp_estrellas button { min-height: clamp(2.6rem, 7vh, 4.4rem) !important; }
  .st-key-exp_estrellas button p, .st-key-exp_estrellas button span { font-size: clamp(2rem, 5.6vh, 3.6rem) !important; }
}
</style>"""


def _saludo_clientes() -> str:
    """Edu, 27/12/2026: en Clientes "¡Bienvenido!" pasa a "¡Buenos días!", "¡Buenas tardes!" o "¡Buenas noches!" según la hora de Argentina."""
    from lector import registro

    h = registro.ahora().hour
    return "¡Buenos días!" if h < 12 else "¡Buenas tardes!" if h < 20 else "¡Buenas noches!"


_JS_FRANJA = """<script>
const d = window.parent.document.documentElement, w = window.parent;
function franja() {
  const h = +new Date().toLocaleString('en-US', {timeZone: 'America/Argentina/Buenos_Aires', hour: 'numeric', hour12: false}) % 24;
  d.setAttribute('data-franja', h < 12 ? 'dia' : h < 20 ? 'tarde' : 'noche');
}
franja();
if (!w.__franjaSaludo) { w.__franjaSaludo = true; setInterval(franja, 30000); }
</script>"""


def _kiosco(titulo: str) -> None:
    """Auto Consultas Clientes: fondo difuminado de La Esquina, "¡Bienvenido!" y "Escaneá tu producto" (Edu, 18/12/2026)."""
    import base64
    from pathlib import Path
    foto = Path(__file__).parent / "imagenes" / "fondo_menu_a.jpg"
    fondo = ""
    if foto.exists():
        b64 = base64.b64encode(foto.read_bytes()).decode()
        fondo = ("[data-testid='stApp']::before { content: ''; position: fixed; inset: -24px; z-index: 0; pointer-events: none;"
                 " background: linear-gradient(rgba(255,255,255,.70), rgba(255,255,255,.70)),"
                 f" url(data:image/jpeg;base64,{b64}) center/cover; filter: blur(9px); }}"
                 "[data-testid='stAppViewContainer'], [data-testid='stHeader'] { background: transparent !important; }"
                 "[data-testid='stAppViewContainer'] { position: relative; z-index: 1; }")
    # Los títulos se dibujan con CSS (::before): el traductor automático del celular no los toca (Edu, 19/12/2026).
    st.markdown(f"<style>{fondo}"
                f".kiosco-hola::before {{ content: '{_saludo_clientes()}'; }}"
                "html[data-franja='dia'] .kiosco-hola::before { content: '¡Buenos días!'; }"
                "html[data-franja='tarde'] .kiosco-hola::before { content: '¡Buenas tardes!'; }"
                "html[data-franja='noche'] .kiosco-hola::before { content: '¡Buenas noches!'; }"
                ".kiosco-esc::before { content: 'Escaneá tu producto'; }"
                f".kiosco-nombre::before {{ content: '{titulo}'; }}"
                ".kiosco-hola { text-align: center; font-size: clamp(2.4rem, 11vw, 3.6rem); font-weight: 900; color: #0D47A1;"
                " line-height: 1.1; margin-top: .6rem; }"
                ".kiosco-nombre { text-align: center; font-size: 1.05rem; font-weight: 700; color: #37474f; }"
                ".kiosco-esc { text-align: center; font-size: clamp(1.7rem, 8vw, 2.4rem); font-weight: 900; color: #0D47A1; margin-top: .4rem; }"
                ".kiosco-flechas { text-align: center; font-size: 2.8rem; line-height: .6; color: #e53935; font-weight: 900; margin: -.6rem 0 1rem; }"
                "</style>"
                '<div class="kiosco-hola" translate="no"></div><div class="kiosco-nombre" translate="no"></div>'
                '<div class="kiosco-esc" translate="no"></div>', unsafe_allow_html=True)
    components.html(_JS_FRANJA, height=0)  # el saludo sigue la hora aunque la pantalla quede abierta
    # El traductor automático del navegador del celular lo cambiaba a "Escaneará tu producto" (Edu, 19/12/2026): la
    # página se marca en español y "no traducir".
    components.html("<script>const d=window.parent.document.documentElement;d.setAttribute('lang','es');d.setAttribute('translate','no');"
                    "if(!window.parent.document.querySelector('meta[name=google]')){const m=window.parent.document.createElement('meta');"
                    "m.name='google';m.content='notranslate';window.parent.document.head.appendChild(m);}</script>", height=0)


def mostrar_verificador_publico(al_ingresar=None, titulo: str = "", segundos: int = SEGUNDOS_VERIFICADOR,
                                resultado_arriba: bool = False, con_foto: bool = True, subtitulo: str = "",
                                equipo: bool = False) -> None:
    """Verificador de precios con enlace propio (?verificador), sin contraseña (Edu, 18/12/2026): solo consultar el
    precio. Nada se guarda ni se imprime. Abajo, "Ingresar a App Compa IA" abre el login de siempre."""
    st.markdown(ESTILO_PISTOLA, unsafe_allow_html=True)
    st.session_state["_modo_verificador"] = True
    st.session_state["_pub_segundos"] = segundos
    st.session_state["_modo_equipo"] = equipo
    if equipo:
        st.markdown(ESTILO_FILAS, unsafe_allow_html=True)
        st.markdown(ESTILO_ICONOS, unsafe_allow_html=True)
        _juntar_repetidos()
    if resultado_arriba:  # clientes: pantalla estilo verificador de supermercado (Edu, 18/12/2026, fondo 3 "fachada clara")
        _kiosco(titulo)
    elif titulo and equipo:
        # Edu, 19/12/2026: el título sube a la barra de arriba, al lado del ☰ Menú, centrado y con letra más linda.
        # Se dibuja con CSS (::after) para que el traductor del celular no lo toque.
        st.markdown("<style>[data-testid='stHeader']::after { content: '" + titulo.replace("'", "") + "'; position: absolute;"
                    " left: 10rem; right: 3.4rem; top: .75rem; text-align: center; white-space: nowrap; overflow: hidden;"
                    " text-overflow: ellipsis; font-family: 'Palatino Linotype', Georgia, 'Times New Roman', serif;"
                    " font-style: italic; font-weight: 800; font-size: 1.2rem; letter-spacing: .02em; color: #0D47A1;"
                    " pointer-events: none; }</style>", unsafe_allow_html=True)
    elif titulo:  # ?consulta: "Consulta de precios", sin botón para ingresar (Edu, 18/12/2026)
        st.markdown(f"## {titulo}")
    if subtitulo and not resultado_arriba:
        st.markdown(f'<div style="font-size:1.15rem;font-weight:700;margin-top:-.8rem;opacity:.85">{html.escape(subtitulo)}</div>',
                    unsafe_allow_html=True)
    if resultado_arriba and not equipo:
        st.markdown(ESTILO_CLIENTES_UNA_PANTALLA, unsafe_allow_html=True)
    if resultado_arriba:  # clientes: sin la lupa ni el micrófono (dictar por voz) adentro de la caja (Edu, 18/12/2026)
        st.markdown("<style>.st-key-pistola_verificador .barra-lupa, .st-key-pistola_verificador .barra-mic, "
                    ".st-key-pistola_verificador .barra-sep { display: none !important; }</style>", unsafe_allow_html=True)
    # El precio ocupa el lugar del reloj (Edu, 18/12/2026). El fragmento que se actualiza solo (cada 0,5 s) se
    # dibuja AL FINAL, dentro de este lugar reservado: si se dibujaba acá, en una carga lenta el primer refresco
    # cortaba la pantalla y la caja de escanear no aparecía (Edu, 18/12/2026).
    if not equipo and resultado_arriba:  # Edu, 24/12/2026: al tocar una carita, la encuesta ocupa el lugar del escáner
        import experiencia

        if experiencia.activa():
            st.markdown("<style>.kiosco-hola, .kiosco-esc, .kiosco-nombre { display: none !important; }</style>",
                        unsafe_allow_html=True)
            experiencia.pantalla()
            return
    zona_reloj = st.container()
    _lector_con_barras()
    if not equipo:  # Precios Equipo Mitre (Edu, 19/12/2026): sin las flechas rojas, para que el escáner suba
        # Edu, 24/12/2026: el reloj sube al hueco de la derecha de las flechas rojas y deja lugar a las caritas
        st.markdown(ESTILO_FILA_RELOJ, unsafe_allow_html=True)
        with st.container(key="fila_flechas"):
            # Edu, 24/12/2026: sin las flechas rojas; el QR a la izquierda y el reloj a la derecha, parejos y completos
            _izq, _der = st.columns(2)  # Edu, 27/12/2026: reloj a la izquierda y QR a la derecha, del mismo tamaño y en la misma línea
            with _izq:
                with st.container(key="reloj_clientes"):
                    _reloj(con_clima=True, con_qr=False)
                _panel_ofertas("clientes")  # afuera de reloj_clientes: ese contenedor se esconde cuando le toca a las ofertas
            with _der:
                _icono_qr(True, False)
    with st.container(key="pistola_verificador"):
        _caja_pistola("Escaneá o escribí", al_cambiar=_al_consultar, barras=True)
    # Felices Fiestas y la marca de la sucursal, debajo del reloj (Edu, 19/12/2026)
    if LOGO_PUBLICO:
        st.markdown(LOGO_PUBLICO, unsafe_allow_html=True)
    if not equipo and resultado_arriba:  # Edu, 23/12/2026: los clientes cuentan su experiencia con 5 caritas
        import experiencia

        (experiencia.agradecer if experiencia.agradeciendo() else experiencia.pedir)()
    if con_foto:  # Edu (18/12/2026): en Consulta clientes no va "Escanear con una foto"
        _escanear_con_foto()
    _cinta()  # "Felices Fiestas" abajo del escáner
    _foco_inicial()
    if st.session_state.get("_busqueda_nombre"):
        _sugerencias_nombre(st.session_state["_busqueda_nombre"], elegir=_consultar_codigo)
    if equipo:
        _lista_para_imprimir()
    with zona_reloj:
        _reloj_o_precio(equipo=equipo, con_clima=resultado_arriba, con_reloj=False)
    # Edu (18/12/2026): sin los botones grandes "Consulta clientes" ni "Ingresar a App Compa IA" en la página;
    # quedan en el menú escondido de arriba a la izquierda (app.py).


def mostrar_escaner(con_fotos: bool = True) -> None:
    """Perfil "Escáner de Precios" (Edu, 17/12/2026), estilo verificador de supermercado (18/12/2026): el lector,
    el cuadro con el nombre y el precio grande 3 segundos, Imprimir todos / Limpiar y, abajo, un desplegable
    minimizado por cada artículo escaneado (el último arriba)."""
    st.markdown(ESTILO_FILAS, unsafe_allow_html=True)
    st.markdown(ESTILO_ICONOS, unsafe_allow_html=True)
    st.markdown(ESTILO_PISTOLA, unsafe_allow_html=True)
    _juntar_repetidos()
    st.session_state["_modo_verificador"] = True
    _cinta()
    # El reloj va adentro del recuadro del Asistente (Edu, 19/12/2026).
    with st.container(key="pistola_verificador"):
        _caja_pistola("Escaneá o escribí el nombre")
    _foco_inicial()
    if st.session_state.get("_busqueda_nombre"):
        _sugerencias_nombre(st.session_state["_busqueda_nombre"])
    _pantalla_verificador()
    if not _tanda():
        return
    _descarga(simple=True)
    dia = hoy()
    for pos, it in enumerate(reversed(_tanda())):
        o = it["oferta"]
        est = carteles.estado(o, dia, it["precio"])
        icono = carteles.ICONOS[est]
        titulo = (f"{icono} Código {it['codigo']} · falta cargarlo" if o is None else
                  f"{icono} {o.producto} {o.presentacion}".rstrip() + f" · {o.texto_oferta()}"
                  + (f" · ×{copias(it)}" if copias(it) > 1 else ""))
        # Minimizados; solo se abre el último si falta algo para poder completarlo.
        with st.expander(titulo, expanded=(pos == 0 and est != carteles.LISTO), key=f"detalle_{it['id']}"):
            _tarjeta(it, con_fotos)


TABLA_ORDEN_MENU = "menu_precios"


def _orden_menu() -> list[str]:
    """El orden de botones que guardó esta persona ([] = el de siempre). Se lee una vez por sesión y persona."""
    persona = _quien()
    cache = f"orden_menu_{persona}"
    if cache not in st.session_state:
        try:
            st.session_state[cache] = registro.leer_orden(persona, TABLA_ORDEN_MENU) if persona else []
        except Exception:
            st.session_state[cache] = []
    return st.session_state[cache]


def _guardar_orden_menu(orden: list[str]) -> None:
    persona = _quien()
    try:
        registro.guardar_orden(persona, TABLA_ORDEN_MENU, orden)
    except Exception:
        st.toast("⏳ La planilla de Google no respondió y el orden no se guardó. Probá de nuevo.")
        return
    st.session_state[f"orden_menu_{persona}"] = list(orden)


def _mover_boton(orden: list[str], clave: str, paso: int) -> None:
    i = orden.index(clave)
    j = i + paso
    if 0 <= j < len(orden):
        orden = list(orden)
        orden[i], orden[j] = orden[j], orden[i]
        _guardar_orden_menu(orden)


def _ordenar_botones(orden: list[str], por_clave: dict) -> None:
    """⚙️ Cada persona ordena los botones a su gusto (Edu, 18/12/2026): lista con ⬆️ ⬇️ al lado de cada botón, queda
    guardado para esa persona. "Orden de siempre" vuelve al de Omar."""
    with st.popover("⚙️ Ordenar mis botones", type="tertiary"):
        if not _quien():
            st.info("Tocá tu nombre arriba para poder guardar tu orden.")
            return
        st.caption("Subí o bajá cada botón con las flechas. Queda guardado para vos.")
        for i, c in enumerate(orden):
            _, icono, nombre, _, _ = por_clave[c]
            c_nom, c_sube, c_baja = st.columns([6, 1, 1], vertical_alignment="center")
            c_nom.markdown(f"{icono} **{nombre.replace(chr(0x200b), '')}**")
            c_sube.button("⬆️", key=f"ord_sube_{c}", disabled=i == 0, on_click=_mover_boton, args=(orden, c, -1))
            c_baja.button("⬇️", key=f"ord_baja_{c}", disabled=i == len(orden) - 1, on_click=_mover_boton,
                          args=(orden, c, 1))
        st.button("↩️ Orden de siempre", key="ord_siempre", use_container_width=True,
                  disabled=not _orden_menu(), on_click=_guardar_orden_menu, args=([],))


def _inicio(con_fotos: bool = False) -> None:
    """La pantalla de entrada: ¿Qué querés hacer? El de escanear, solo y ancho; los demás, de a dos."""
    st.markdown(_estilo_herramientas(), unsafe_allow_html=True)
    # El lector de códigos va primero de todo (Edu, 14/12/2026), antes de "¿Qué querés hacer?": lo escaneado se
    # suma solo a la lista para imprimir de abajo.
    _caja_pistola()
    if _tanda():
        _lista_del_escaner(con_fotos)
        st.button(f"📋 Ver la lista e imprimir ({_cuantos()} cartel(es))", key="ir_lista_menu",
                  use_container_width=True, on_click=_ir_a, args=("escanear",))
    st.markdown("### ¿Qué querés hacer?")
    with st.container(key="herramientas_precios"):
        resto = [h for h in HERRAMIENTAS[1:] if h[0] not in SIN_BOTON and herramienta_permitida(h[0], _nombre_corto())]
        info_vencen = _vencen_info(*listas())
        info_rigen = _rigen_info(*listas())
        if info_rigen is None:
            resto = [h for h in resto if h[0] != "rigen"]
        else:  # primero y con la fecha: así se ve (Edu, 14/12/2026)
            etiqueta = _etiqueta_rigen(info_rigen, hoy())
            resto = [(c, i, etiqueta, a, col) if c == "rigen" else (c, i, n, a, col) for c, i, n, a, col in resto]
        del_dia = botones_del_dia()  # cada cruce con Zafiro tiene su botón con fecha, una semana (Edu, 29/12/2026)
        resto = [(c, i, del_dia[c][0], del_dia[c][1], col) if c in del_dia else (c, i, n, a, col)
                 for c, i, n, a, col in resto if c not in ("reimprimir", "dudosos") or c in del_dia]
        if zafiro.cargas():  # el botón dice cuándo se cargaron los últimos cambios (Edu, 26/12/2026)
            rotulo = zafiro.rotulo_carga(zafiro.cargas()[0])
            resto = [(c, i, n, rotulo, col) if c == "cambiosz" else (c, i, n, a, col) for c, i, n, a, col in resto]
        else:
            resto = [h for h in resto if h[0] != "cambiosz"]
        suben = _suben_lista(listas()[1])
        if not suben:
            resto = [h for h in resto if h[0] != "suben"]
        else:  # el botón dice desde cuándo rige el cambio
            resto = [(c, i, n, f"A partir del {suben[0][1].desde:%d/%m}: sacar el cartel viejo", col) if c == "suben"
                     else (c, i, n, a, col) for c, i, n, a, col in resto]
        # Edu, 19/12/2026: los botones de ofertas dicen la vigencia ("del 09-12 al 07-01").
        _excel = listas()[1]
        _vig = {"otc": [o for o in _excel if not o.origen and o.vigencia(hoy()) == "vigente"],
                "mes": [o for o in _excel if o.origen == "mes" and o.vigencia(hoy()) == "vigente"],
                "prov": [o for o in _excel if o.origen == "proveedores" and o.vigencia(hoy()) == "vigente"]}
        _per = {c: carteles.periodo(l) for c, l in _vig.items() if l}
        def _con_fechas(c, a):
            vig, carga = fechas_boton(c)
            return " · ".join(x for x in (a, vig, carga) if x)
        resto = [(c, i, n, _con_fechas(c, a), col) if c in BOTONES_PROMO else (c, i, n, a, col) for c, i, n, a, col in resto]
        if info_vencen is None:
            resto = [h for h in resto if h[0] != "vencen"]
        else:  # el botón dice la fecha: "Vencen hoy 14/12" o "Vencieron el 14/12" (activo una semana)
            resto = [(c, i, f"{_etiqueta_vencen(info_vencen, hoy())}", a, col) if c == "vencen" else (c, i, n, a, col)
                     for c, i, n, a, col in resto]
        # Orden de Edu (18/12/2026): OTC | Perfu/Salón; Proveedores/Laboratorio | 2x1; Vencieron | Carteles a retirar;
        # Precios que suben solo y centrado; y después el resto de a dos (Rigen desde mañana va primero ahí).
        resto = [(c, i, *(rotulo_menu(c) or (None, None)), col) if c in SOLAPAS else (c, i, n, a, col) for c, i, n, a, col in resto]
        resto = [h for h in resto if h[2] is not None]
        por_clave = {h[0]: h for h in resto}
        filas = [[c for c in fila if c in por_clave] for fila in (
            ("cambios", "retiros"), ("otc", "mes"), ("prov", "dosx1"), ("gondola", "paraconfirmar"), ("archivo",))]
        usados = {c for fila in filas for c in fila}
        siguen = [h for h in resto if h[0] not in usados]
        siguen.sort(key=lambda h: h[0] != "rigen")  # la tanda nueva, primero entre el resto (Edu, 14/12)

        def boton(sitio, h):
            clave, icono, nombre, ayuda, _ = h
            sitio.button(f"{icono} {nombre}  \n*{ayuda}*", key=f"herr_{clave}", use_container_width=True,
                         on_click=_ir_a, args=(clave,))

        propio = _orden_menu()  # el orden que armó esta persona con ⚙️ Ordenar mis botones (Edu, 18/12/2026)
        if propio:
            mostrados = [c for c in propio if c in por_clave] + [h[0] for h in resto if h[0] not in propio]
            for i in range(0, len(mostrados), 2):
                for col, c in zip(st.columns(2), mostrados[i:i + 2]):
                    boton(col, por_clave[c])
        else:
            mostrados = [c for fila in filas for c in fila] + [h[0] for h in siguen]
            for fila in filas:
                if len(fila) == 1:  # solo: centrado, del ancho de un botón
                    boton(st.columns([1, 2, 1])[1], por_clave[fila[0]])
                elif fila:
                    for col, c in zip(st.columns(2), fila):
                        boton(col, por_clave[c])
            for i in range(0, len(siguen), 2):
                for col, h in zip(st.columns(2), siguen[i:i + 2]):
                    boton(col, h)
    with st.expander("➕ Más opciones", key="mas_opciones_precios"):  # Edu, 30/12/2026
        for _c in MAS_OPCIONES:
            _h = next(h for h in HERRAMIENTAS if h[0] == _c)
            st.button(f"{_h[1]} {_h[2]}  \n*{_h[3]}*", key=f"herr_{_c}", use_container_width=True, on_click=_ir_a, args=(_c,))
    # 📊 Trabajar con Excel (pedido de Edu, 7/12/2026): carteles que faltan imprimir (y los borradores, solo Omar).
    _trabajar_con_excel()
    # ❓ Cómo imprimir, chiquito, y 📝 Notas en un botoncito discreto (Omar, 5/12/2026).
    # Los nombres, más grandes (Omar, 7/12/2026): se leían muy chicos.
    st.markdown("<style>.st-key-extras_precios button p { font-size: 1.15rem !important; font-weight: 700 !important; }"
                "</style>", unsafe_allow_html=True)
    with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center",
                      key="extras_precios"):
        with st.popover("❓ Cómo imprimir", type="tertiary"):
            _pasos_imprimir()
        # 🎟️ Resumen de descuentos por laboratorio, chico y desplegable (Omar, 5/12/2026).
        with st.popover("🎟️ Descuentos por laboratorio", type="tertiary"):
            import resumen_descuentos
            st.markdown(resumen_descuentos.texto(hoy(), resumen_descuentos._mtime(resumen_descuentos.consultas.ARCHIVO),
                                                 _mtime(proveedores.ARCHIVO), _mtime(ofertas.ARCHIVO_MES)))
        _ordenar_botones(mostrados, {h[0]: h for h in resto})
        st.button("📝 Notas para Omar", key="herr_notas", type="tertiary", on_click=_ir_a, args=("notas",))


def _trabajar_con_excel() -> None:
    import informe_precios
    import trabajar_excel

    def hojas():
        _, del_excel = listas()
        rubros = informe_precios.sin_imprimir(del_excel, hoy(), registro.leer_impresos())
        return trabajar_excel.hojas_precios(rubros, registro.leer_borradores() if _es_omar() else None)

    def al_aplicar():
        _impresos.clear()
        _olvidar_borradores()
        informe_precios.olvidar()

    trabajar_excel.boton(trabajar_excel.PRECIOS, "Gestión de Precios", hojas, _quien(), "precios", al_aplicar)


def _herramientas(clave_validar: str, del_word: list[Oferta], del_excel: list[Oferta], abierta: str) -> None:
    dibujar = {
        "mes": lambda: _del_mes(del_excel), "otc": lambda: _otc(del_excel), "prov": lambda: _de_proveedores_seccion(del_excel),
        "dosx1": lambda: _dosx1(del_excel),
        "retirar": lambda: _retirar(del_word, del_excel), "faltan": _faltan,
        "vencen": lambda: _vencen(del_word, del_excel), "suben": lambda: _suben(del_excel),
        "rigen": lambda: _rigen(del_word, del_excel),
        "cambiosz": _cambios_zafiro,
        "reimprimir": lambda: _reimprimir(del_word, del_excel),
        "dudosos": lambda: _dudosos(del_word, del_excel),
        "confirmar": _lista_a_confirmar,
        "sinprecio": lambda: _productos_sin_precio(del_word, del_excel),
        "agregar": _agregar_articulo,
        "gondola": _gondola,
        "archivo": _archivo_drive,
        "notas": _notas,
        "vistas": lambda: _vistas(del_word, del_excel),
        "imprimir": _como_imprimir,
    }
    for _k in SOLAPAS:
        dibujar[_k] = (lambda k=_k: _con_solapas(k, dibujar))
    if abierta in dibujar and not herramienta_permitida(abierta, _nombre_corto()):
        st.info("Esta herramienta es solo de Omar.")
    elif abierta in dibujar:
        st.session_state["_panel_dibujado"] = False
        dibujar[abierta]()
        if not st.session_state.pop("_panel_dibujado", False):
            st.info("Por ahora no hay nada para mostrar acá.")
