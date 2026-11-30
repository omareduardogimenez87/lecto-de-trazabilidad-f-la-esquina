"""Sección "🏷️ Precios": las perfumeras arman los carteles de ofertas para la 3nStar.

1. Escanean con la pistola lectora (escribe el código y manda Enter).
2. Cada artículo aparece con su referencia y su foto en miniatura.
3. Se arma la tanda y un botón baja el .docx (un cartel por hoja) para imprimir desde Word.

Los datos salen del Word de Germán (consultas/Precios_Quincena.docx, manda) y del Excel de
ofertas OTC (consultas/Ofertas_OTC_completo.xlsx). La lógica de los carteles está en
lector/carteles.py. Lo que se carga a mano (un precio que falta, un artículo que no está)
vale solo para la tanda de esa pestaña: no se guarda.
"""

from __future__ import annotations

import hmac
import uuid
from datetime import date, datetime

import streamlit as st
import streamlit.components.v1 as components

from lector import carteles, miniaturas, ofertas, precios, referencias, registro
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
function enfocar() {
  const caja = doc.querySelector('.st-key-pistola input');
  if (!caja) return;
  caja.setAttribute('autocomplete', 'off');
  caja.setAttribute('inputmode', 'numeric');  // en el celular, teclado de números
  const activo = doc.activeElement;
  // Solo si no hay nada elegido (el cursor "en el aire"). Si tocaron otra cosa (un desplegable,
  // un botón, otro campo), se respeta. Y sin mover la pantalla: en la PC, al abrir
  // "Ver ofertas agrupadas" la pantalla saltaba arriba al campo y parecía que no se abría.
  const libre = !activo || activo === doc.body || activo === doc.documentElement;
  if (libre) caja.focus({preventScroll: true});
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
function cargar(caja) {
  caja.dispatchEvent(new KeyboardEvent('keydown', {key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true}));
}
function al_tipear(e) {
  const caja = e.target;
  if (!caja.closest || !caja.closest('.st-key-pistola')) return;
  clearTimeout(espera);
  const c = (caja.value || '').replace(/\\D/g, '');
  if (c.length !== (caja.value || '').trim().length || !verificador_ok(c || '0')) return;
  if (c.length === 13 || c.length === 14) espera = setTimeout(() => cargar(caja), 150);
  else if (c.length === 8 || c.length === 12) espera = setTimeout(() => cargar(caja), 1000);
}
// Un solo "escuchador" aunque la pantalla se dibuje muchas veces: se saca el anterior.
if (window.parent.__pistola_auto) doc.removeEventListener('input', window.parent.__pistola_auto, true);
window.parent.__pistola_auto = al_tipear;
doc.addEventListener('input', al_tipear, true);
enfocar();
setTimeout(enfocar, 300);
new MutationObserver(enfocar).observe(doc.body, {childList: true, subtree: true});
</script>
"""


def hoy() -> date:
    return registro.ahora().date()


def _mtime(ruta) -> float:
    return ruta.stat().st_mtime if ruta.exists() else 0


@st.cache_data(show_spinner=False)
def _del_word(_mt: float) -> list[Oferta]:
    try:
        return precios.leer() if precios.ARCHIVO.exists() else []
    except Exception:
        return []  # si el Word viene con otro formato, que no se caiga la app


@st.cache_data(show_spinner=False)
def _del_excel(_mt: float) -> list[Oferta]:
    return ofertas.leer() if ofertas.ARCHIVO.exists() else []


def listas() -> tuple[list[Oferta], list[Oferta]]:
    return _del_word(_mtime(precios.ARCHIVO)), _del_excel(_mtime(ofertas.ARCHIVO))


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


_n_botones = [0]  # para que cada botón ➕ tenga una clave distinta en cada recarga


def boton_agregar(o: Oferta, lugar: str) -> None:
    """Botón "➕ Agregar a la tanda de carteles" (para el Asistente, Ofertas y Catálogo)."""
    if o.vigencia(hoy()) != "vigente":
        return
    _n_botones[0] += 1

    def sumar():
        agregar(o)
        st.toast(f"🏷️ Agregado a la tanda: {o.producto} ({_cuantos()} en la tanda)")

    st.button("➕ Agregar a la tanda de carteles", key=f"tanda_{lugar}_{o.codigo}_{o.id}_{_n_botones[0]}",
              on_click=sumar)


def al_escanear() -> None:
    """Se llama cuando la pistola manda el Enter."""
    n = st.session_state.get("pistola_n", 0)
    codigo = ofertas.solo_digitos(st.session_state.get(f"pistola_{n}", ""))
    # El campo se limpia solo: en vez de borrarlo, se pone uno nuevo y vacío (en el celular,
    # borrar el texto desde la app no siempre se veía y quedaba el código anterior).
    st.session_state["pistola_n"] = n + 1
    if not codigo:
        return
    # Repetido: se suma igual, sin preguntar (pedido de Edu, 30/11): un cartel más en la misma tarjeta.
    del_word, del_excel = listas()
    n = agregar(carteles.buscar_oferta(codigo, del_word, del_excel), codigo)
    if n > 1:
        st.toast(f"🏷️ Otro cartel del código {codigo}: van {n}.")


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
    lineas = [f"**{o.producto}** · {o.presentacion}".rstrip(" ·")]
    lineas.append(" · ".join(x for x in (o.laboratorio, o.rubro, f"Código {o.codigo}" if o.codigo else "") if x))
    vence = f"del {carteles.dia_mes(o.desde)} al {carteles.dia_mes(o.hasta)}"
    lineas.append(f"🏷️ **{o.texto_oferta()}** · {vence}" + (" · se cartelea 2x1" if o.es_2x1() and o.tipo() != "2x1" else ""))
    regular = precio if precio is not None else o.precio
    if regular is not None:
        lineas.append(f"💲 Precio regular {plata_md(regular)}" + (" _(cargado a mano)_" if precio is not None else ""))
    elif o.precio_oferta is not None:
        lineas.append(f"💲 Precio de oferta {plata_md(o.precio_oferta)}")
    return "  \n".join(l for l in lineas if l)


def _quitar(id_: str) -> None:
    st.session_state["tanda"] = [it for it in _tanda() if it["id"] != id_]


def _formulario_nuevo(it: dict) -> None:
    """❓ El código no está en las listas: se carga a mano (solo para esta tanda)."""
    with st.form(f"nuevo_{it['id']}", border=False):
        c1, c2 = st.columns(2)
        nombre = c1.text_input("Nombre", key=f"n_{it['id']}")
        presentacion = c2.text_input("Presentación", key=f"p_{it['id']}")
        c3, c4, c5 = st.columns(3)
        tipo = c3.selectbox("Oferta", ["Descuento", "2x1"], key=f"t_{it['id']}")
        pct = c4.number_input("% (si es descuento)", 0, 90, 0, 5, key=f"pc_{it['id']}")
        precio = c5.number_input("Precio regular $", 0.0, step=100.0, format="%.2f", key=f"pr_{it['id']}")
        c6, c7 = st.columns(2)
        desde = c6.date_input("Desde", hoy(), format="DD/MM/YYYY", key=f"d_{it['id']}")
        hasta = c7.date_input("Hasta", hoy(), format="DD/MM/YYYY", key=f"h_{it['id']}")
        if st.form_submit_button("Cargar en la tanda", type="primary"):
            if not nombre.strip() or not precio or (tipo == "Descuento" and not pct):
                st.error("Completá el nombre, el precio y el % (si es descuento).")
            else:
                it["oferta"] = Oferta(id="", producto=nombre.strip().upper(), presentacion=presentacion.strip(),
                                      codigo=it["codigo"], laboratorio="", oferta=tipo,
                                      descuento=pct / 100 if tipo == "Descuento" else None, precio=float(precio),
                                      desde=desde, hasta=hasta, nota="Cargado a mano en la tanda")
                st.rerun()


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
            c_txt.markdown(f"{icono} **Código {it['codigo']}: no está en las listas.** Cargalo acá abajo.")
            _formulario_nuevo(it)
            return
        c_txt.markdown(_descripcion(o, it["precio"]))
        if est == carteles.LISTO:
            c_txt.markdown(f"{icono} **Listo para imprimir**")
            st.session_state.setdefault(f"copias_{it['id']}", it.get("copias", 1))
            it["copias"] = c_txt.number_input("Cantidad de carteles", 1, 50, step=1, key=f"copias_{it['id']}")
            it["leyenda"] = c_txt.text_input("Leyenda extra (opcional)", it["leyenda"], key=f"ley_{it['id']}",
                                             placeholder="+ DE REGALO ... (HASTA AGOTAR STOCK)")
        elif est == carteles.FALTA_PRECIO:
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


def _periodo(del_word: list[Oferta], del_excel: list[Oferta]) -> None:
    dia = hoy()
    for nombre, lista in (("Lista de precios (Word de Germán)", del_word), ("Ofertas OTC (Excel)", del_excel)):
        p = carteles.periodo(lista)
        if not p:
            continue
        texto = f"**{nombre}:** ofertas del {carteles.dia_mes(p[0])} al {carteles.dia_mes(p[1])}"
        faltan = (p[1] - dia).days
        if faltan < 0:
            st.error(f"⛔ {texto}: **ya venció**. Hay que subir la lista nueva.")
        elif faltan <= AVISO_DIAS:
            st.warning(f"⏳ {texto}: vence {'hoy' if faltan == 0 else f'en {faltan} día(s)'}.")
        else:
            st.caption("🗓️ " + texto)


def _retirar(del_word: list[Oferta], del_excel: list[Oferta]) -> None:
    dia = hoy()
    lista = carteles.a_retirar(del_word + del_excel, dia, RETIRAR_DIAS)
    if not lista:
        return
    with st.expander(f"🧹 Carteles a retirar ({len(lista)}): vencidos o que vencen en {RETIRAR_DIAS} días"):
        renglones = []
        for o in lista:
            cuando = "**vencida**" if o.hasta < dia else f"vence el {o.hasta.strftime('%d/%m')}"
            renglones.append(f"- {o.producto} {o.presentacion}".rstrip() + f" · {cuando}")
        st.markdown("\n".join(renglones))


def _por_linea(del_word: list[Oferta]) -> None:
    dia = hoy()
    lista = [o for o in carteles.por_linea(del_word) if o.vigencia(dia) == "vigente" and not carteles.por_que_no(o)]
    if not lista:
        return
    with st.expander(f"📋 Ofertas por línea o marca, sin código ({len(lista)})"):
        st.caption("No se escanean: tildá las que quieras y tocá Agregar.")
        nombres = {f"{o.producto} – {o.presentacion or 'sin detalle'} – {o.texto_oferta()} ({o.rubro})": o for o in lista}
        ronda = st.session_state.setdefault("ronda_por_linea", 0)
        elegidas = st.multiselect("Elegí las ofertas", list(nombres), key=f"por_linea_{ronda}",
                                  placeholder="Tocá para elegir")
        if st.button("➕ Agregar a la tanda", key="agregar_por_linea", disabled=not elegidas):
            for n in elegidas:
                agregar(nombres[n])
            st.session_state["ronda_por_linea"] = ronda + 1  # la lista queda vacía para la próxima
            st.rerun()


def _descarga() -> None:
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
    c1, c2 = st.columns([3, 1])
    if listos:
        # Los del mismo artículo, seguidos (uno por cada copia).
        archivo = carteles.generar([carteles.cartel_de(it["oferta"], it["precio"],
                                                       st.session_state.get(f"ley_{it['id']}", it["leyenda"]))
                                    for it in listos for _ in range(copias(it))])
        c1.download_button(f"🖨️ Descargar {total} cartel(es) para imprimir (.docx)", archivo,
                           file_name=f"Carteles {datetime.now():%d-%m-%Y %H%M}.docx", type="primary",
                           mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                           use_container_width=True, key="descargar_carteles",
                           on_click=_anotar_impresos, args=([(it["codigo"], carteles.nombre_del_cartel(
                               it["oferta"].producto, it["oferta"].presentacion), copias(it)) for it in listos],))
    if _tanda() and c2.button("🧹 Limpiar lista", key="vaciar_tanda", use_container_width=True,
                              help="Borra todos los artículos escaneados y empieza una lista nueva"):
        limpiar()
        st.rerun()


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


def _anotar_impresos(lista: list[tuple[str, str, int]]) -> None:
    """Al descargar: anota en la planilla qué carteles se imprimieron (solo fecha y hora, sin usuario)."""
    try:
        registro.anotar_impresos(lista)
        _impresos.clear()
    except Exception:
        pass  # si la planilla no responde, la descarga sigue igual


@st.cache_data(ttl=60, show_spinner=False)
def _impresos() -> set[str]:
    try:
        df = registro.leer_impresos()
    except Exception:
        return set()
    return {ofertas.solo_digitos(c).lstrip("0") for c in df["codigo"] if ofertas.solo_digitos(c)}


@st.cache_data(show_spinner=False)
def _tabla_referencias(_mt: float):
    try:
        return referencias.leer()
    except Exception:
        return []


def _agrupadas(del_word: list[Oferta], del_excel: list[Oferta]) -> None:
    """📊 Opción extra, abajo de todo (pedido de Edu, 30/11): ver las ofertas agrupadas."""
    dia = hoy()
    with st.expander("📊 Ver ofertas agrupadas"):
        c1, c2 = st.columns(2)
        criterio = c1.selectbox("Agrupar por", carteles.AGRUPAR, key="agrupar_por")
        buscar = c2.text_input("Buscar por nombre", key="agrupar_buscar", placeholder="Ej. tafirol")
        con_vencidas = st.toggle("Mostrar también las vencidas", key="agrupar_vencidas",
                                 value=criterio in ("Vigencia", "Estado del cartel", carteles.A_REVISAR))
        lista = del_word + del_excel
        origen = {id(o): "📄 Word de Germán (lista de la quincena)" for o in del_word}
        origen.update({id(o): "📊 Ofertas OTC (Excel)" for o in del_excel})
        if buscar.strip():
            palabras = ofertas.normalizar(buscar).split()
            lista = [o for o in lista if all(w in ofertas.normalizar(f"{o.producto} {o.presentacion} {o.laboratorio}")
                                             for w in palabras)]
        if not con_vencidas:
            lista = [o for o in lista if o.vigencia(dia) != "vencida"]
        tabla = _tabla_referencias(_mtime(referencias.ARCHIVO))
        refs = {}
        if criterio == "Tipo de producto" and tabla:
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
        if criterio == "Tipo de producto":
            st.caption("Los productos del Word salen con el rubro de Germán. Los del Excel OTC no traen rubro: "
                       "se ordenan por su referencia (a revisar).")
        if criterio == "Impresos / falta imprimir":
            st.caption("Se anota cada vez que se toca 🖨️ Descargar (fecha y hora, en la planilla).")
        if criterio == carteles.A_REVISAR:
            st.caption("La app no cambia ningún precio: solo marca los que conviene mirar. Se revisan en el Excel "
                       "o el Word y se suben de nuevo.")
        elegido = st.selectbox("Elegí el grupo", list(grupos), key=f"agrupar_grupo_{criterio}",
                               format_func=lambda g: f"{g} ({len(grupos[g])})")
        filas = grupos[elegido]
        st.dataframe([{
            "Producto": f"{o.producto} {o.presentacion}".strip(),
            "Oferta": o.texto_oferta(),
            "Precio regular": carteles.plata(o.precio) if o.precio is not None else
            (f"oferta {carteles.plata(o.precio_oferta)}" if o.precio_oferta is not None else "—"),
            "Hasta": o.hasta.strftime("%d/%m") if o.hasta else "—",
            "Código": o.codigo or "—",
            **({"Por qué": " · ".join(carteles.motivos_de_revision(o, lista))} if criterio == carteles.A_REVISAR else {}),
        } for o in filas], hide_index=True, use_container_width=True, height=min(38 * len(filas) + 40, 400))
        vigentes = [o for o in filas if o.vigencia(dia) == "vigente"]
        if st.button(f"➕ Agregar todos a la tanda ({len(vigentes)})", key="agregar_grupo", disabled=not vigentes,
                     help="Solo las vigentes. Los que no tienen precio quedan con ⚠️ para cargarlo."):
            for o in vigentes:
                agregar(o)
            st.toast(f"🏷️ Se agregaron {len(vigentes)} artículos a la tanda.")
            st.rerun()


def pedir_clave(clave: str) -> bool:
    """La contraseña de la pestaña Precios (clave_precios en Secrets), una vez por sesión."""
    if not clave or st.session_state.get("precios_ok"):
        return True
    with st.form("form_clave_precios", border=True):
        st.markdown("🔒 **Ingresá la contraseña de Precios**")
        escrita = st.text_input("Contraseña", type="password", key="clave_precios_txt")
        if st.form_submit_button("Entrar", type="primary", use_container_width=True):
            if hmac.compare_digest(escrita.strip(), clave):
                st.session_state["precios_ok"] = True
                st.rerun()
            st.error("Contraseña incorrecta.")
    return False


def mostrar(con_fotos: bool = True) -> None:
    st.subheader("🏷️ Gestión de Precios")
    _juntar_repetidos()
    del_word, del_excel = listas()
    _periodo(del_word, del_excel)
    with st.container(key="pistola"):
        st.text_input("Escaneá el código con la pistola (o escribilo: se carga solo)",
                      key=f"pistola_{st.session_state.get('pistola_n', 0)}", on_change=al_escanear,
                      placeholder="▮▮▮ esperando código…")
    components.html(SCRIPT_FOCO, height=0)
    _descarga()
    for it in reversed(_tanda()):  # el último escaneado, arriba
        _tarjeta(it, con_fotos)
    _por_linea(del_word)
    _retirar(del_word, del_excel)
    _agrupadas(del_word, del_excel)
    with st.expander("❓ Cómo imprimir"):
        st.markdown(
            "1. Escaneá los artículos. Los ✅ entran en el archivo; los ⚠️ necesitan el precio y los ❓ que los cargues.\n"
            "2. Tocá **🖨️ Descargar** y abrí el archivo con **Word**.\n"
            "3. Archivo → Imprimir → elegí la **3nStar**. Sale un cartel por corte.\n\n"
            "Lo que cargás a mano (un precio, un artículo nuevo) vale solo para esta tanda: no se guarda.")
