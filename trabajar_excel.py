"""📊 Trabajar con Excel (pedido de Edu, 7/12/2026).

En Trazabilidad (A Registrar, solo farmacéuticas y Omar), en la bandeja de Germán y en Gestión de Precios hay un
desplegable "📊 Trabajar con Excel": una tabla estilo Excel adentro de la app, con todo lo que hay para hacer y
columnas para tildar o elegir. Es la otra forma de trabajar (la de siempre, con tarjetas, sigue igual).
Edu lo quiso en un solo paso y adentro de la app, con una tabla distinta por sección para no cruzar datos.

Cuidados:
- Al tocar "Guardar" se muestra "Vas a aplicar X cambios" con la lista, y recién al confirmar se guarda.
- Antes de guardar se vuelve a leer la planilla: si un renglón cambió en la app después de abrir la tabla (o ya no
  está), no se toca y se avisa.
- Se guarda con las mismas funciones que los botones de la app, a nombre de quien entró y con la hora de ese momento.

La comparación y el guardado no usan Streamlit (se prueban en tests/test_trabajar_excel.py).
"""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass, field
from typing import Callable

SI = "Sí"
# En las columnas con opciones (Estado, Área) el título lleva ▼ y lo vacío dice "▼ Elegir", así se nota que se
# toca y se elige (pedido de Edu, 7/12/2026). También evita que lo vacío se vea como "None".
FLECHA = "▼ "
ELEGIR = "▼ Elegir"


@dataclass
class Campo:
    """Una columna para completar. tipo: "tilde" (casilla), "lista" (una de las opciones) o "texto"."""
    clave: str
    columna: str
    tipo: str = "texto"
    opciones: list[str] = field(default_factory=list)
    ancho: str = "small"
    obligatorio: bool = False  # siempre tiene un valor (Estado): sin "▼ Elegir"
    fija: bool = False  # queda a la vista aunque se corra la tabla al costado (pedido de Edu, 7/12/2026)


@dataclass
class Hoja:
    """Una tabla: renglones con su id, columnas para mirar y columnas para completar.
    filas: [{"id": ..., <columna para mirar>: ..., <clave de campo>: valor actual}]."""
    clave: str
    titulo: str
    columnas: list[str]
    campos: list[Campo]
    filas: list[dict]
    describir: Callable[[dict], str] | None = None  # cómo nombrar el renglón en el resumen
    copiar: list[str] = field(default_factory=list)
    campos_primero: bool = False  # las columnas para completar antes que todo (A Registrar: ✔ Revisado primero)  # columnas que se copian con un toque abajo de la tabla


@dataclass
class Cambio:
    hoja: str
    id: str
    campo: str
    columna: str
    antes: str
    despues: str
    renglon: str


@dataclass
class Lectura:
    cambios: list[Cambio] = field(default_factory=list)
    avisos: list[str] = field(default_factory=list)


def _texto(valor) -> str:
    if valor is None:
        return ""
    if isinstance(valor, bool):
        return SI if valor else ""
    if isinstance(valor, float):
        if valor != valor:  # NaN: celda vacía
            return ""
        if valor.is_integer():
            valor = int(valor)
    return str(valor).strip()


def _describir(hoja: Hoja, fila: dict) -> str:
    if hoja.describir:
        return hoja.describir(fila)
    return " · ".join(_texto(fila.get(c)) for c in hoja.columnas[:2] if _texto(fila.get(c)))


def foto(hoja: Hoja) -> dict[tuple[str, str], str]:
    """Cómo estaba cada casilla al abrir la tabla: {(id, campo): valor}."""
    return {(f["id"], c.clave): _texto(f.get(c.clave)) for f in hoja.filas for c in hoja.campos}


def tabla(hoja: Hoja):
    """La hoja como tabla para st.data_editor (el id va de índice; las casillas como verdadero/falso)."""
    import pandas as pd

    filas = []
    for f in hoja.filas:
        fila = {c: _texto(f.get(c)) for c in hoja.columnas}
        for c in hoja.campos:
            valor = _texto(f.get(c.clave))
            if c.tipo == "lista" and not valor:
                valor = ELEGIR
            fila[c.columna] = (valor == SI) if c.tipo == "tilde" else valor
        filas.append(fila)
    # Las columnas fijas (Reporte y Estado) se angostan: Streamlit deja de fijarlas si ocupan más del 60% de la tabla
    # (en el celular). La primera columna (qué es) queda fija y al lado van las de completar: en el celular se ven sin correr la tabla.
    completar = [c.columna for c in hoja.campos]
    orden = (completar + hoja.columnas if hoja.campos_primero
             else hoja.columnas[:1] + completar + hoja.columnas[1:])
    df = pd.DataFrame(filas, columns=orden,
                      index=[f["id"] for f in hoja.filas])
    df.index.name = "id"
    return df


def comparar(hoja: Hoja, originales: dict[tuple[str, str], str], editada, actual: Hoja) -> Lectura:
    """Lo que la persona cambió en la tabla (editada) contra cómo estaba al abrirla (originales),
    controlando contra cómo está ahora en la planilla (actual)."""
    lectura = Lectura()
    ahora = {f["id"]: f for f in actual.filas}
    antes_por_id = {f["id"]: f for f in hoja.filas}
    for id_fila, valores in editada.iterrows():
        id_fila = str(id_fila)
        for c in hoja.campos:
            if (id_fila, c.clave) not in originales:
                continue
            antes = originales[(id_fila, c.clave)]
            despues = _texto(valores.get(c.columna))
            if despues == ELEGIR:
                despues = ""
            if c.obligatorio and not despues:
                continue
            if c.tipo == "lista" and despues and c.opciones and despues not in c.opciones:
                despues = antes  # en la tabla solo se puede elegir de la lista
            if despues == antes:
                continue
            fila_ahora = ahora.get(id_fila)
            renglon = _describir(hoja, fila_ahora or antes_por_id.get(id_fila, {}))
            if fila_ahora is None:
                lectura.avisos.append(f"{renglon}: ya no está (alguien lo terminó en la app). No se aplica.")
                break
            if _texto(fila_ahora.get(c.clave)) != antes:
                lectura.avisos.append(f"{renglon}: {c.columna} lo cambió otra persona en la app mientras tanto. "
                                      "No se toca.")
                continue
            if c.tipo == "tilde" and not despues:
                continue  # destildar algo que ya estaba tildado no se hace desde la tabla
            lectura.cambios.append(Cambio(hoja.clave, id_fila, c.clave, c.columna, antes, despues, renglon))
    return lectura


def agrupar(cambios: list[Cambio], hoja: str) -> dict[str, dict[str, str]]:
    """{id: {campo: valor nuevo}} de una hoja."""
    salida: dict[str, dict[str, str]] = {}
    for c in cambios:
        if c.hoja == hoja:
            salida.setdefault(c.id, {})[c.campo] = c.despues
    return salida


# ------------------------------------------------------------ las hojas de cada sección
TRAZABILIDAD, GERMAN, PRECIOS = "trazabilidad", "german", "precios"
NOMBRE_ESTADO = {"nuevo": "Nuevo", "visto": "Visto", "en proceso": "En proceso", "procesado": "Procesado",
                 "finalizado": "Finalizado"}


def hojas_trazabilidad(pendientes) -> list[Hoja]:
    """A Registrar: un renglón por envase sin revisar; se tilda "Revisado" (queda revisado y archivado)."""
    filas = []
    for r in pendientes.to_dict("records"):
        filas.append({"id": f"{r.get('gtin', '')}|{r.get('serie', '')}", "N° de serie": r.get("serie", ""),
                      "GTIN": r.get("gtin", ""), "Lote": r.get("lote", ""), "Vencimiento": r.get("vencimiento", ""),
                      "Subió": r.get("usuario", ""), "Guardado el": r.get("fecha_registro", ""),
                      "revisado": ""})
    return [Hoja("a_registrar", "A Registrar",
                 ["N° de serie", "GTIN", "Lote", "Vencimiento", "Subió", "Guardado el"],  # sin Avisos (Edu, 7/12)
                 [Campo("revisado", "✔ Revisado", "tilde", fija=True)], filas, copiar=["N° de serie", "GTIN", "Lote"],
                 campos_primero=True)]  # Edu (7/12/2026): Revisado como primera columna


def nombre_corto(nombre: str) -> str:
    """"Omar Giménez" → "Omar G." (pedido de Edu, 7/12/2026: en la tabla de Germán, el apellido solo con la inicial)."""
    partes = str(nombre or "").split()
    if len(partes) < 2:
        return " ".join(partes)
    return f"{partes[0]} {partes[-1][0].upper()}."


def _opciones_area(areas: list[str], filas: list[dict]) -> list[str]:
    """Las áreas de areas.json y las que ya tienen los reportes (ej. "Otra: Droguería del Sud")."""
    opciones = list(areas)
    for f in filas:
        if f.get("area") and f["area"] not in opciones:
            opciones.append(f["area"])
    return opciones


def hojas_german(pedidos, areas: list[str]) -> list[Hoja]:
    """Bandeja de Germán: los reportes sin finalizar (y sin archivar) con Estado, Urgente, Área y Quién lo procesa."""
    filas = []
    for p in pedidos.to_dict("records"):
        if p.get("estado") == "finalizado" or p.get("archivado_el"):
            continue
        filas.append({"id": p["id"], "Reporte": f"{nombre_corto(p.get('usuario', ''))} {p.get('fecha', '')[:5]} · {p.get('tipo', '')}",
                      "Mensaje": p.get("mensaje", ""),
                      "estado": NOMBRE_ESTADO.get(p.get("estado", ""), "Nuevo"),
                      "urgente": SI if p.get("urgente") == "si" else "",
                      "area": p.get("area", ""), "procesa": p.get("procesa", "")})
    campos = [Campo("estado", "Estado", "lista", list(NOMBRE_ESTADO.values()), 85, obligatorio=True, fija=True),
              Campo("urgente", "🚨 Urgente", "tilde"),
              Campo("area", "Área", "lista", _opciones_area(areas, filas), "medium"),
              Campo("procesa", "Quién lo procesa / Observaciones", "texto", ancho="medium")]
    # Edu (7/12/2026): sin las columnas Fecha, Quién lo manda, Puesto y Tipo (ya están en "Reporte").
    return [Hoja("bandeja", "Bandeja", ["Reporte", "Mensaje"], campos, filas,
                 describir=lambda f: f.get("Reporte", ""), copiar=["Mensaje", "area", "procesa"])]


def hojas_precios(rubros: list[dict], borradores=None) -> list[Hoja]:
    """Carteles que faltan imprimir (se tilda Impreso) y, solo para Omar, los borradores (Aprobar o Rechazar)."""
    filas = []
    for r in rubros:
        for nombre, codigo in zip(r.get("faltan", []), r.get("codigos", [""] * len(r.get("faltan", [])))):
            filas.append({"id": f"{codigo}|{nombre}", "Rubro": r["rubro"], "Cartel": nombre, "Código": codigo,
                          "impreso": ""})
    hojas = [Hoja("sin_imprimir", "Carteles sin imprimir", ["Cartel", "Rubro", "Código"],
                  [Campo("impreso", "🖨️ Impreso", "tilde")], filas,
                  describir=lambda f: f.get("Cartel", ""))]
    if borradores is not None:
        filas_b = []
        for b in borradores.to_dict("records"):
            if b.get("estado") not in ("borrador", "temporal"):
                continue
            filas_b.append({"id": b["id"], "Fecha": b.get("fecha", ""), "Propuso": b.get("propuso", ""),
                            "Código": b.get("codigo", ""), "Producto": b.get("producto", ""),
                            "Presentación": b.get("presentacion", ""), "Oferta": b.get("oferta", ""),
                            "Descuento": b.get("descuento", ""), "Nota": b.get("nota", ""),
                            "decision": "", "precio": b.get("precio", ""), "_estado": b.get("estado", "")})
        hojas.append(Hoja("borradores", "Borradores", ["Producto", "Presentación", "Código", "Propuso", "Fecha",
                                                       "Oferta", "Descuento", "Nota"],
                          [Campo("decision", "Decisión", "lista", ["Aprobar", "Rechazar"]),
                           Campo("precio", "Precio $", "texto")], filas_b,
                          describir=lambda f: f"{f.get('Producto', '')} {f.get('Presentación', '')}".strip()))
    return hojas


def _precio(texto: str) -> float | None:
    t = texto.replace("$", "").replace(" ", "")
    if "," in t:
        t = t.replace(".", "").replace(",", ".")
    try:
        valor = float(t)
    except ValueError:
        return None
    return valor if valor > 0 else None


def validar_precios(lectura: Lectura) -> None:
    """Los precios escritos a mano tienen que ser un número; si no, ese cambio sale del resumen."""
    quedan = []
    for c in lectura.cambios:
        if c.hoja == "borradores" and c.campo == "precio" and _precio(c.despues) is None:
            lectura.avisos.append(f"Borradores ({c.renglon}): \"{c.despues}\" no es un precio. No se aplica.")
            continue
        quedan.append(c)
    lectura.cambios = quedan


def aplicar(seccion: str, cambios: list[Cambio], persona: str, hojas: list[Hoja]) -> str:
    """Guarda los cambios con las mismas funciones que usan los botones de la app. Devuelve el texto del aviso."""
    from lector import registro

    if seccion == TRAZABILIDAD:
        claves = [tuple(i.split("|", 1)) for i in agrupar(cambios, "a_registrar")]
        n = registro.marcar_revisados(claves, persona)
        registro.archivar_revisados()
        return "Quedó 1 revisado y archivado" if n == 1 else f"Quedaron {n} revisados y archivados"
    if seccion == GERMAN:
        al_estado = {v: k for k, v in NOMBRE_ESTADO.items()}
        por_id = {}
        for id_p, campos in agrupar(cambios, "bandeja").items():
            c = dict(campos)
            if "estado" in c:
                c["estado"] = al_estado[c["estado"]]
            if "urgente" in c:
                c["urgente"] = bool(c["urgente"])
            por_id[id_p] = c
        n = registro.aplicar_cambios_pedidos(por_id)
        return "Se actualizó 1 reporte" if n == 1 else f"Se actualizaron {n} reportes"
    if seccion == PRECIOS:
        partes = []
        impresos = []
        for id_c in agrupar(cambios, "sin_imprimir"):
            codigo, nombre = id_c.split("|", 1)
            impresos.append((codigo, nombre, 1))
        if impresos:
            registro.anotar_impresos(impresos, persona)
            try:  # igual que al imprimir desde la app: cuenta en el 📊 Informe de Precios
                registro.anotar_uso(persona, registro.IMPRESION, "Desde Excel: " + ", ".join(n for _, n, _ in impresos[:30]),
                                    len(impresos))
            except Exception:
                pass
            partes.append("1 cartel anotado impreso" if len(impresos) == 1
                          else f"{len(impresos)} carteles anotados impresos")
        borradores = {h.clave: h for h in hojas}.get("borradores")
        decididos = 0
        for id_b, campos in agrupar(cambios, "borradores").items():
            decision = campos.get("decision")
            precio = _precio(campos["precio"]) if campos.get("precio") else None
            extra = {"precio": f"{precio:.2f}"} if precio else {}
            if decision:
                registro.cambiar_borrador(id_b, registro.APROBADO if decision == "Aprobar" else registro.RECHAZADO,
                                          extra)
                decididos += 1
            elif extra and borradores is not None:
                actual = next((f for f in borradores.filas if f["id"] == id_b), {})
                estado = "temporal" if actual.get("_estado") == "temporal" else registro.BORRADOR
                registro.cambiar_borrador(id_b, estado, extra)
                decididos += 1
        if decididos:
            partes.append("1 borrador guardado" if decididos == 1 else f"{decididos} borradores guardados")
        return " y ".join(partes) or "No había cambios"
    raise ValueError(seccion)


# ------------------------------------------------------------ la tabla (Streamlit)
AYUDA = """**📊 Trabajar con Excel**

Es la misma información que en las tarjetas, pero en una tabla, como en Excel.

1. Completá **las primeras columnas** (las de la izquierda): tildá la casilla o elegí de la lista (tocá dos veces la celda). Las demás son para mirar.
2. Arriba de la tabla está la 🔎 lupa para buscar.
3. Tocá **💾 Guardar cambios**: la app te muestra **"Vas a aplicar X cambios"**. Revisá y tocá **✅ Confirmar**.

Se guarda igual que si lo hicieras desde las tarjetas, a tu nombre y con la hora en que confirmás.
Si otra persona cambió algo mientras tanto, ese renglón no se toca y te avisa.
Para destildar algo ya guardado, usá las tarjetas."""

ESTILO = """<style>
/* 📊 Trabajar con Excel grande y verde planilla (pedido de Edu, 7/12/2026), como "Descargar trazabilidad a Excel". */
[class*="st-key-tx_"] > .stExpander > details { border: 2px solid #1D6F42 !important; border-radius: 14px !important;
  box-shadow: 0 3px 10px rgba(29, 111, 66, .18); }
[class*="st-key-tx_"] > .stExpander > details > summary { min-height: 3.6rem; padding: .8rem 1rem !important;
  background: linear-gradient(90deg, #E8F5EC, #ffffff); border-radius: 12px; }
[class*="st-key-tx_"] > .stExpander > details > summary p { font-size: 1.3rem !important; font-weight: 800 !important; color: #1D6F42; }
[class*="st-key-txguardar_"] button { min-height: 3rem; }
[class*="st-key-txcopiar_"] summary p { font-weight: 700; }
/* "Bajar esta tabla a Excel" más grande (pedido de Edu, 7/12/2026). */
[class*="st-key-txbajar_"] button p { font-size: 1.15rem !important; font-weight: 700; color: #1D6F42; }
</style>"""


def _config(hoja: Hoja, orden: list[str] | None = None) -> dict:
    """Cómo se ve cada columna. Quedan fijas a la izquierda las primeras del orden (de entrada "Reporte"/"N° de serie"
    y Estado/Revisado; si la persona eligió otro orden con ⚙️, las primeras que eligió), angostas para que Streamlit
    las fije también en el celular (deja de fijarlas si ocupan más del 60% de la tabla)."""
    import streamlit as st

    config = {c: st.column_config.TextColumn(c, disabled=True, width="large" if c == "Mensaje" else None)
              for c in hoja.columnas}
    for c in hoja.campos:
        if c.tipo == "tilde":
            config[c.columna] = st.column_config.CheckboxColumn(c.columna, width=c.ancho)
        elif c.tipo == "lista":
            config[c.columna] = st.column_config.SelectboxColumn(
                FLECHA + c.columna, options=([] if c.obligatorio else [ELEGIR]) + c.opciones, width=c.ancho)
        else:
            config[c.columna] = st.column_config.TextColumn(c.columna, width=c.ancho)
    fijas = hoja.columnas[:1] + [c.columna for c in hoja.campos if c.fija]
    anchos = {hoja.columnas[0]: 105} if hoja.columnas else {}
    anchos.update({c.columna: c.ancho for c in hoja.campos if c.fija and isinstance(c.ancho, int)})
    if orden:
        fijas = orden[:len(fijas)]
    for col in fijas:
        config[col] = dict(config[col], pinned=True, width=anchos.get(col, 95))
    return config


def orden_final(guardado: list[str], columnas: list[str]) -> list[str]:
    """Las columnas elegidas primero (en ese orden) y después las demás como siempre. Las que ya no existen se ignoran."""
    primero = [c for c in guardado if c in columnas]
    return primero + [c for c in columnas if c not in primero]


def _ordenar(hoja: Hoja, columnas: list[str], persona: str, tabla: str) -> list[str]:
    """⚙️ Ordenar columnas (pedido de Edu, 7/12/2026): cada persona acomoda las columnas y queda guardado en la
    planilla (pestaña "Orden columnas"). La tabla no le cuenta a la app si se arrastran las columnas, por eso va acá."""
    import streamlit as st

    from lector import registro

    cache = f"tx_orden_{tabla}_{persona}"
    if cache not in st.session_state:
        try:
            st.session_state[cache] = registro.leer_orden(persona, tabla) if persona else []
        except Exception:
            st.session_state[cache] = []
    orden = orden_final(st.session_state[cache], columnas)
    with st.popover("⚙️ Ordenar columnas", type="tertiary"):
        st.markdown("Tocá las columnas **en el orden en que las querés ver**. Las que no elijas van después. "
                    "Queda guardado para vos.")
        elegidas = st.multiselect("Orden", columnas, default=None, key=f"txorden_{tabla}", label_visibility="collapsed",
                                  placeholder="Primero, segunda, tercera…")
        c1, c2 = st.columns(2)
        if c1.button("💾 Guardar este orden", key=f"txordenok_{tabla}", type="primary", disabled=not (elegidas and persona),
                     use_container_width=True):
            _guardar_orden(persona, tabla, elegidas, cache)
        if c2.button("↩️ Orden de siempre", key=f"txordenno_{tabla}", use_container_width=True,
                     disabled=not st.session_state[cache]):
            _guardar_orden(persona, tabla, [], cache)
        st.caption("Ahora: " + " · ".join(orden))
    return orden


def _guardar_orden(persona: str, tabla: str, columnas: list[str], cache: str) -> None:
    import streamlit as st

    from lector import registro

    try:
        registro.guardar_orden(persona, tabla, columnas)
    except Exception:
        st.error("⏳ La planilla de Google no respondió y el orden no se guardó. Probá de nuevo en unos segundos.")
        return
    st.session_state[cache] = list(columnas)
    st.session_state.pop(f"txorden_{tabla}", None)
    st.rerun()


def _copiar(hoja: Hoja, clave: str) -> None:
    """📋 Copiar con un toque (pedido de Edu, 7/12/2026): la tabla no copia al tocar en el celular, así que se elige el
    renglón y abajo aparecen sus datos (N° de serie, GTIN, mensaje…): al tocar uno se copia, como en toda la app."""
    import streamlit as st

    nombres = {c.clave: c.columna for c in hoja.campos}
    with st.expander("📋 Copiar datos (y leer el mensaje completo)" if "Mensaje" in hoja.copiar else "📋 Copiar datos",
                     key=f"txcopiar_{clave}"):
        por_id = {f["id"]: f for f in hoja.filas}
        elegido = st.selectbox("¿De cuál renglón?", list(por_id), index=None, key=f"txcual_{clave}",
                               format_func=lambda i: _describir(hoja, por_id[i]), placeholder="Tocá y elegí (o escribí para buscar)")
        if not elegido:
            return
        for col in hoja.copiar:
            valor = _texto(por_id[elegido].get(col))
            if valor:
                st.caption(nombres.get(col, col))
                st.code(valor, language=None, wrap_lines=True)


def boton(seccion: str, titulo: str, armar_hojas: Callable[[], list[Hoja]], persona: str, clave: str,
          al_aplicar: Callable[[], None] | None = None) -> None:
    """El desplegable 📊 Trabajar con Excel de una sección: tabla para tildar, resumen y confirmar."""
    import streamlit as st

    import animacion
    from lector import registro
    from textos_ayuda import ayuda_oculta

    st.markdown(ESTILO, unsafe_allow_html=True)
    with st.expander("📊 Trabajar con Excel", key=f"tx_{clave}", on_change="rerun") as caja:
        if not caja.open:
            return
        aviso = st.session_state.pop(f"tx_listo_{clave}", None)
        if aviso:
            st.success(f"✅ {aviso}.")
        ronda = st.session_state.get(f"tx_ronda_{clave}", 0)
        guardadas = f"tx_hojas_{clave}_{ronda}"
        if guardadas not in st.session_state:
            # Lo que se ve queda fijo mientras se trabaja (no se mueve si otro guarda algo); 🔄 lo vuelve a traer.
            try:
                hojas = armar_hojas()
            except registro.PlanillaOcupada:
                st.error("⏳ La planilla de Google está ocupada. Esperá unos segundos y volvé a abrir. No se perdió nada.")
                return
            st.session_state[guardadas] = (hojas, [foto(h) for h in hojas])
        hojas, fotos = st.session_state[guardadas]

        def otra_ronda():
            st.session_state.pop(guardadas, None)
            st.session_state[f"tx_ronda_{clave}"] = ronda + 1
            st.session_state.pop(f"tx_resumen_{clave}", None)

        with st.container(horizontal=True, vertical_alignment="center"):
            st.markdown(f"**{sum(len(h.filas) for h in hojas)} renglón(es) para trabajar**")
            st.button("🔄 Actualizar", key=f"txact_{clave}", type="tertiary", on_click=otra_ronda)
            ayuda_oculta(AYUDA)
        editadas = []
        lugares = st.tabs([h.titulo for h in hojas]) if len(hojas) > 1 else [st.container()]
        for hoja, lugar in zip(hojas, lugares):
            with lugar:
                df = tabla(hoja)
                if df.empty:
                    st.info("🎉 No hay nada pendiente acá.")
                    editadas.append(df)
                    continue
                orden = _ordenar(hoja, list(df.columns), persona, f"{seccion}_{hoja.clave}")
                editadas.append(st.data_editor(df, column_config=_config(hoja, orden), hide_index=True, column_order=orden,
                                               use_container_width=True, num_rows="fixed",
                                               key=f"txtabla_{clave}_{hoja.clave}_{ronda}"))
                if hoja.copiar:
                    _copiar(hoja, f"{clave}_{hoja.clave}_{ronda}")
                st.download_button("⬇️ Bajar esta tabla a Excel", registro.a_excel(df.reset_index(drop=True), hoja.titulo),
                                   f"{titulo} - {hoja.titulo}.xlsx",
                                   "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                                   key=f"txbajar_{clave}_{hoja.clave}_{ronda}", type="tertiary")
        borrador = Lectura()
        for hoja, original, editada in zip(hojas, fotos, editadas):
            parcial = comparar(hoja, original, editada, hoja)
            borrador.cambios += parcial.cambios
        validar_precios(borrador)
        for a in borrador.avisos:
            st.warning(a)
        n = len(borrador.cambios)
        if not st.session_state.get(f"tx_resumen_{clave}"):
            if st.button(f"💾 Guardar cambios ({n})", key=f"txguardar_{clave}", type="primary", disabled=not n,
                         use_container_width=True):
                st.session_state[f"tx_resumen_{clave}"] = True
                st.rerun()
            return
        if not n:
            st.session_state.pop(f"tx_resumen_{clave}", None)
            st.rerun()
        with st.container(border=True):
            st.markdown(f"### Vas a aplicar {n} cambio{'s' if n != 1 else ''}")
            st.caption(f"A nombre de **{persona}**, con la hora de ahora.")
            lineas = [f"- **{c.renglon}**: " + (f"{c.columna}" if c.despues == SI else
                                                 f"{c.columna} " + (f"{c.antes} → " if c.antes else "") + f"**{c.despues}**")
                      for c in borrador.cambios]
            st.markdown("\n".join(lineas[:60]).replace("$", "\\$") + (f"\n\n…y {n - 60} más." if n > 60 else ""))
            c1, c2 = st.columns(2)
            confirmar = c1.button("✅ Confirmar", key=f"txok_{clave}", type="primary", use_container_width=True)
            if c2.button("✏️ Seguir editando", key=f"txno_{clave}", use_container_width=True):
                st.session_state.pop(f"tx_resumen_{clave}", None)
                st.rerun()
        if not confirmar:
            return
        # Justo antes de guardar se vuelve a leer la planilla, por si alguien cambió algo mientras tanto.
        try:
            actuales = {h.clave: h for h in armar_hojas()}
            final = Lectura()
            for hoja, original, editada in zip(hojas, fotos, editadas):
                parcial = comparar(hoja, original, editada, actuales.get(hoja.clave, Hoja(hoja.clave, "", [], [], [])))
                final.cambios += parcial.cambios
                final.avisos += parcial.avisos
            validar_precios(final)
            with st.spinner("Guardando los cambios…"):
                texto = aplicar(seccion, final.cambios, persona, list(actuales.values())) if final.cambios else ""
        except Exception:  # Google no respondió (ya se reintentó): no se cae la app
            st.error("⏳ La planilla de Google está ocupada y no se guardó. Probá Confirmar otra vez en unos segundos.")
            return
        if al_aplicar:
            al_aplicar()
        if texto:
            animacion.listo(texto)
        aviso = texto or "No se guardó nada"
        if final.avisos:
            aviso += ". Ojo: " + " ".join(final.avisos)
        st.session_state[f"tx_listo_{clave}"] = aviso
        otra_ronda()
        st.rerun()
