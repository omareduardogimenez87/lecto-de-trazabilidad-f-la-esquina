"""📊 Tablero de información (pedido de Edu, 20/12/2026): solo el perfil Omar, en el ☰ Menú.

Cuatro solapas: Indicadores, Alertas, Uso por persona y Modo rápido de mostrador. Ventas y stock/vencimientos no
salen de la app: Omar sube el informe de Zafiro (Excel o CSV) en "Cargar informes" y queda guardado. Hasta
entonces esas partes avisan que falta el informe; lo demás (búsquedas, escaneos, ofertas, trazabilidad) ya funciona.
"""
from __future__ import annotations

import io
import re
import unicodedata
from datetime import date, datetime, timedelta

import pandas as pd
import streamlit as st

from lector import ofertas, registro, zafiro

DIAS_VENCIMIENTO = 90  # "vence pronto" = dentro de 90 días
STOCK_BAJO = 3  # sin mínimo en el informe, se considera bajo el que tiene 3 o menos

# Qué nombres de columna sirven para cada dato (sin tildes, minúsculas). El primero que aparezca gana.
SINONIMOS = {
    "fecha": ("fecha", "dia", "fecha venta", "fecha comprobante"),
    "codigo": ("codigo", "cod", "ean", "codigo de barras", "cod barras", "sku", "id"),
    "producto": ("producto", "descripcion", "articulo", "nombre", "detalle"),
    "cantidad": ("cantidad", "cant", "unidades", "unid"),
    "importe": ("importe", "total", "monto", "venta", "ventas", "facturacion", "subtotal"),
    "stock": ("stock", "existencia", "existencias", "saldo", "stock actual"),
    "minimo": ("minimo", "stock minimo", "stock min", "min", "punto de pedido"),
    "vencimiento": ("vencimiento", "vto", "fecha vto", "fecha vencimiento", "vence", "fecha de vencimiento"),
}
CAMPOS = {"ventas": ["fecha", "codigo", "producto", "cantidad", "importe"],
          "stock": ["codigo", "producto", "stock", "minimo", "vencimiento"]}
OBLIGATORIOS = {"ventas": ["fecha"], "stock": ["producto"]}


def _plano(t) -> str:
    t = "".join(c for c in unicodedata.normalize("NFD", str(t).lower()) if unicodedata.category(c) != "Mn")
    return " ".join(re.sub(r"[^a-z0-9]+", " ", t).split())


def leer_archivo(datos: bytes, nombre: str) -> pd.DataFrame:
    """Excel o CSV (coma, punto y coma o tabulación) como texto."""
    if nombre.lower().endswith((".xlsx", ".xlsm", ".xls")):
        return pd.read_excel(io.BytesIO(datos), dtype=str).fillna("")
    texto = datos.decode("utf-8-sig", errors="replace")
    sep = max(";,\t", key=lambda s: texto.split("\n", 1)[0].count(s))
    return pd.read_csv(io.StringIO(texto), sep=sep, dtype=str, keep_default_na=False)


def adivinar_columnas(df: pd.DataFrame, tipo: str) -> dict[str, str | None]:
    """Para cada dato del informe, la columna del archivo que mejor le queda (o None)."""
    planas = {c: _plano(c) for c in df.columns}
    salida: dict[str, str | None] = {}
    for campo in CAMPOS[tipo]:
        salida[campo] = next((c for s in SINONIMOS[campo] for c, p in planas.items() if p == s), None)
    return salida


def numero(valor) -> float | None:
    """'1.234,56' o '1234.56' o '$ 1.200' -> número."""
    t = re.sub(r"[^\d,.\-]", "", str(valor))
    if not re.search(r"\d", t):
        return None
    if "," in t and "." in t:
        t = t.replace(".", "").replace(",", ".") if t.rfind(",") > t.rfind(".") else t.replace(",", "")
    elif "," in t:
        t = t.replace(",", ".")
    elif t.count(".") > 1 or re.fullmatch(r"-?\d{1,3}\.\d{3}", t):
        t = t.replace(".", "")
    try:
        return float(t)
    except ValueError:
        return None


def fecha(valor) -> date | None:
    t = str(valor).strip()[:19]
    for f in ("%d/%m/%Y", "%d/%m/%y", "%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y %H:%M:%S", "%Y-%m-%d %H:%M:%S", "%m/%Y", "%m/%y"):
        try:
            d = datetime.strptime(t, f).date()
            if f.startswith("%m/"):  # mes/año: vence el último día del mes
                d = (d.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
            return d
        except ValueError:
            continue
    return None


def normalizar_informe(df: pd.DataFrame, tipo: str, columnas: dict[str, str | None]) -> pd.DataFrame:
    """Deja el informe con las columnas estándar (las que no se eligieron quedan vacías)."""
    return pd.DataFrame({c: (df[columnas[c]].astype(str).str.strip() if columnas.get(c) else "") for c in CAMPOS[tipo]})


# ------------------------------------------------------------ indicadores
def ventas_por_dia(ventas: pd.DataFrame) -> pd.DataFrame:
    """Importe y unidades por día (lo más nuevo abajo). Vacío si no hay informe."""
    if ventas.empty or "fecha" not in ventas:
        return pd.DataFrame(columns=["dia", "importe", "unidades"])
    d = pd.DataFrame({"dia": ventas["fecha"].map(fecha), "importe": ventas["importe"].map(numero),
                      "unidades": ventas["cantidad"].map(numero)}).dropna(subset=["dia"])
    return d.groupby("dia", as_index=False).sum(numeric_only=True).sort_values("dia")


def mas_consultados(uso: pd.DataFrame, lista: list[ofertas.Oferta], dias: int = 30, hoy: datetime | None = None,
                    tope: int = 10) -> dict:
    """Productos más escaneados en 🏷️ Precios: {"todos": [(producto, veces)], "otc": [(producto, veces)]}."""
    hoy = hoy or registro.ahora().replace(tzinfo=None)
    if uso.empty:
        return {"todos": [], "otc": []}
    cuando = pd.to_datetime(uso["fecha"], format=registro.FORMATO_FECHA, errors="coerce")
    esc = uso[(uso["accion"] == registro.ESCANEO) & (cuando >= hoy - timedelta(days=dias))]
    otc_codigos = {ofertas.solo_digitos(o.codigo).lstrip("0") for o in lista if o.otc and o.codigo}
    todos: dict[str, int] = {}
    otc: dict[str, int] = {}
    for det in esc["detalle"]:
        codigo, _, nombre = str(det).partition(" ")
        nombre = nombre.strip() or codigo
        if nombre == "(sin oferta)":
            nombre = codigo
        todos[nombre] = todos.get(nombre, 0) + 1
        if ofertas.solo_digitos(codigo).lstrip("0") in otc_codigos:
            otc[nombre] = otc.get(nombre, 0) + 1
    orden = lambda d: sorted(d.items(), key=lambda x: -x[1])[:tope]
    return {"todos": orden(todos), "otc": orden(otc)}


# ------------------------------------------------------------ alertas
def vencimientos_proximos(df: pd.DataFrame, hoy: date, dias: int = DIAS_VENCIMIENTO, col: str = "vencimiento",
                          nombre: str = "producto") -> pd.DataFrame:
    """Filas que vencen en los próximos `dias` (o ya vencidas), las más urgentes primero. Agrega 'vence' y 'faltan'."""
    if df.empty or col not in df:
        return pd.DataFrame()
    v = df[col].map(fecha)
    sal = df.assign(vence=v, faltan=v.map(lambda d: (d - hoy).days if d else None)).dropna(subset=["faltan"])
    return sal[sal["faltan"] <= dias].sort_values("faltan")


def stock_bajo(stock: pd.DataFrame, umbral: int = STOCK_BAJO) -> pd.DataFrame:
    """Productos con stock en o debajo de su mínimo (o del umbral si el informe no trae mínimo)."""
    if stock.empty:
        return pd.DataFrame()
    s = stock["stock"].map(numero)
    m = stock["minimo"].map(numero)
    tope = m.where(m.notna(), umbral)
    return stock.assign(stock_n=s, tope=tope)[(s.notna()) & (s <= tope)].sort_values("stock_n")


def ofertas_por_vencer(lista: list[ofertas.Oferta], hoy: date, dias: int = 7) -> list[ofertas.Oferta]:
    """Ofertas vigentes que terminan dentro de `dias` (para ir sacando los carteles)."""
    vistas, salida = set(), []
    for o in lista:
        if o.hasta and o.vigencia(hoy) == "vigente" and (o.hasta - hoy).days <= dias and (o.codigo or o.producto, o.hasta) not in vistas:
            vistas.add((o.codigo or o.producto, o.hasta))
            salida.append(o)
    return sorted(salida, key=lambda o: o.hasta)


# ------------------------------------------------------------ uso por persona
def uso_por_persona(uso: pd.DataFrame, busquedas: pd.DataFrame, cambios: pd.DataFrame, desde: datetime | None) -> pd.DataFrame:
    """Una fila por acción de cada persona (Precios, Asistente, cambios de precio), lo más nuevo primero."""
    partes = []
    if not uso.empty:
        partes.append(pd.DataFrame({"fecha": uso["fecha"], "quién": uso["usuario"], "qué": uso["accion"], "detalle": uso["detalle"]}))
    if not busquedas.empty:
        partes.append(pd.DataFrame({"fecha": busquedas["fecha"], "quién": busquedas["usuario"], "qué": "🔎 Asistente",
                                    "detalle": busquedas["busqueda"] + busquedas["encontro"].map({"No": " (sin resultado)"}).fillna("")}))
    if not cambios.empty:
        partes.append(pd.DataFrame({"fecha": cambios["fecha"], "quién": cambios["usuario"], "qué": "💲 Cambió precio",
                                    "detalle": cambios["producto"] + ": " + cambios["anterior"] + " → " + cambios["nuevo"]}))
    if not partes:
        return pd.DataFrame(columns=["fecha", "quién", "qué", "detalle"])
    t = pd.concat(partes, ignore_index=True)
    t["_c"] = pd.to_datetime(t["fecha"], format=registro.FORMATO_FECHA, errors="coerce")
    if desde is not None:
        t = t[t["_c"] >= desde]
    t["quién"] = t["quién"].replace("", "—")
    return t.sort_values("_c", ascending=False).drop(columns="_c").reset_index(drop=True)


# ------------------------------------------------------------ modo rápido
def consulta_rapida(texto: str, lista: list[ofertas.Oferta], hoy: date, maximo: int = 6) -> list[dict]:
    """Por producto: precio regular de Zafiro + oferta vigente (si hay). La cobertura se agrega en la pantalla."""
    salida = []
    for z in zafiro.buscar(texto, maximo):
        mias = [o for o in ofertas.por_codigo(lista, z["ean"]) if o.vigencia(hoy) == "vigente"] if z.get("ean") else []
        salida.append({"zafiro": z, "ofertas": mias})
    if not salida:  # sin Zafiro: una oferta por nombre
        for o in ofertas.buscar(lista, texto, maximo):
            if o.vigencia(hoy) == "vigente":
                salida.append({"zafiro": {"ean": o.codigo, "producto": o.producto, "presentacion": o.presentacion,
                                          "laboratorio": o.laboratorio, "precio": o.precio}, "ofertas": [o]})
    return salida


# ------------------------------------------------------------ pantalla
def _pesos(v) -> str:
    return ofertas.pesos(v) if v is not None else "—"


def _tabla(df: pd.DataFrame) -> None:
    st.dataframe(df, hide_index=True, width="stretch")


@st.cache_data(ttl=60, show_spinner=False)
def _leer(nombre: str) -> pd.DataFrame:
    try:
        if nombre == "uso":
            return registro.leer_uso()
        if nombre == "busquedas":
            return registro.leer_busquedas()
        if nombre == "cambios":
            return registro.leer_cambios()
        if nombre == "registros":
            return registro.leer()
        return registro.leer_informe(nombre)
    except Exception:
        return pd.DataFrame()


def olvidar() -> None:
    _leer.clear()


def _ayuda(texto: str) -> None:
    with st.popover("❓", help="Ayuda"):  # la ayuda va escondida detrás del ❓ (regla de Edu, 4/12/2026)
        st.markdown(texto)


def _bloque_ventas() -> None:
    ventas = _leer("ventas")
    st.markdown("##### 💰 Ventas por día")
    if ventas.empty:
        st.info("Falta el informe de ventas. Tocá 📥 Cargar ventas, arriba, y acá aparece el gráfico.")
    else:
        v = ventas_por_dia(ventas)
        if v.empty:
            st.warning("El informe de ventas no tiene fechas que pueda leer. Revisá las columnas al cargarlo.")
        else:
            ult = v.tail(30).assign(dia=lambda d: pd.to_datetime(d["dia"])).set_index("dia")
            a, b, c = st.columns(3)
            a.metric("Ayer / último día", _pesos(ult["importe"].iloc[-1]))
            b.metric("Promedio diario", _pesos(ult["importe"].mean()))
            c.metric("Días con datos", len(v))
            maximo = float(ult["importe"].max() or 1)
            filas = "".join(
                f"<div style='display:flex;align-items:center;gap:.5rem;margin:.25rem 0;font-size:1rem;color:#1b1b1b'>"
                f"<span style='flex:0 0 3.2rem'>{d:%d/%m}</span>"
                f"<span style='flex:1;background:#e3f4f4;border-radius:6px'><span style='display:block;height:1.2rem;border-radius:6px;"
                f"background:#0F8B8D;width:{max(2.0, imp / maximo * 100):.0f}%'></span></span>"
                f"<span style='flex:0 0 7.2rem;text-align:right;font-weight:600'>{_pesos(imp)}</span></div>"
                for d, imp in ult["importe"].items())
            st.markdown(filas, unsafe_allow_html=True)  # barras propias: se leen grandes y no dependen del gráfico


def _solapa_indicadores(lista, hoy: date) -> None:
    _bloque_ventas()
    st.markdown("##### 🔎 Lo más buscado")
    dias = st.segmented_control("Período", [7, 30, 90], default=30, key="tab_dias", format_func=lambda d: f"{d} días",
                                label_visibility="collapsed") or 30
    busq = registro.mas_buscados(_leer("busquedas"), dias=dias, tope=10) if not _leer("busquedas").empty else {"todas": [], "sin_resultado": [], "total": 0}
    cons = mas_consultados(_leer("uso"), lista, dias=dias)
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**En Precios (escaneados)**")
        _tabla(pd.DataFrame(cons["todos"], columns=["Producto", "Veces"])) if cons["todos"] else st.caption("Sin escaneos en el período.")
        st.markdown("**Ofertas OTC más consultadas**")
        _tabla(pd.DataFrame(cons["otc"], columns=["Producto OTC", "Veces"])) if cons["otc"] else st.caption("Sin consultas OTC en el período.")
    with c2:
        st.markdown(f"**En el Asistente** ({busq['total']} búsquedas)")
        _tabla(pd.DataFrame(busq["todas"], columns=["Búsqueda", "Veces"])) if busq["todas"] else st.caption("Sin búsquedas en el período.")
        st.markdown("**Buscado y no encontrado**")
        _tabla(pd.DataFrame(busq["sin_resultado"], columns=["Búsqueda", "Veces"])) if busq["sin_resultado"] else st.caption("Nada sin resultado.")


def _solapa_alertas(lista, hoy: date) -> None:
    dias = st.slider("Avisar vencimientos de los próximos (días)", 15, 180, DIAS_VENCIMIENTO, step=15, key="tab_dias_vto")
    st.markdown("##### ⏳ Vencimientos")
    stock = _leer("stock")
    if stock.empty:
        st.info("Falta el informe de stock. Tocá 📥 Cargar stock, arriba.")
    else:
        v = vencimientos_proximos(stock, hoy, dias)
        if v.empty:
            st.success("No hay productos del informe de stock por vencer.")
        else:
            st.warning(f"{len(v)} productos vencen en {dias} días o ya vencieron.")
            _tabla(v[["producto", "stock", "vence", "faltan"]].rename(columns={"faltan": "días"}))
    reg = _leer("registros")
    if not reg.empty:
        pend = vencimientos_proximos(reg, hoy, dias, nombre="gtin")
        pend = pend[pend["revisado_por"].astype(str).str.strip() == ""] if "revisado_por" in pend and not pend.empty else pend
        st.markdown("**De la trazabilidad (cajas leídas sin revisar)**")
        if pend.empty:
            st.caption("Ninguna caja leída vence en el período.")
        else:
            _tabla(pend[["gtin", "serie", "lote", "vence", "faltan", "usuario"]].rename(columns={"faltan": "días"}))
    st.markdown("##### 📉 Stock bajo")
    if stock.empty:
        st.info("Falta el informe de stock. Tocá \"📥 Cargar stock\" arriba.")
    else:
        umbral = st.number_input("Si el informe no trae mínimo, es bajo con", 0, 50, STOCK_BAJO, key="tab_umbral")
        b = stock_bajo(stock, int(umbral))
        if b.empty:
            st.success("Ningún producto con stock bajo.")
        else:
            st.warning(f"{len(b)} productos con stock bajo.")
            _tabla(b[["producto", "stock", "minimo"]])
    st.markdown("##### 🏷️ Ofertas que vencen esta semana")
    por = ofertas_por_vencer(lista, hoy)
    if not por:
        st.caption("Ninguna oferta vence en los próximos 7 días.")
    else:
        _tabla(pd.DataFrame([{"Producto": f"{o.producto} {o.presentacion}".strip(), "Oferta": o.texto_oferta(),
                              "Hasta": o.hasta.strftime("%d/%m/%Y")} for o in por]))


def _solapa_uso(hoy: date) -> None:
    c1, c2 = st.columns(2)
    per = c1.segmented_control("Período", ["Hoy", "7 días", "Todo"], default="7 días", key="tab_uso_per") or "7 días"
    desde = {"Hoy": datetime.combine(hoy, datetime.min.time()), "7 días": datetime.combine(hoy - timedelta(days=6), datetime.min.time())}.get(per)
    t = uso_por_persona(_leer("uso"), _leer("busquedas"), _leer("cambios"), desde)
    if t.empty:
        st.info("Todavía no hay movimientos en ese período.")
        return
    quien = c2.selectbox("Persona", ["Todas"] + sorted(t["quién"].unique()), key="tab_uso_quien")
    if quien != "Todas":
        t = t[t["quién"] == quien]
    st.metric("Movimientos", len(t))
    resumen = t.groupby(["quién", "qué"]).size().unstack(fill_value=0)
    _tabla(resumen.reset_index())
    with st.expander("Ver uno por uno (quién, qué y cuándo)"):
        _tabla(t.head(500))
    st.download_button("⬇️ Descargar a Excel", registro.a_excel(t, "Uso por persona"), "uso_por_persona.xlsx",
                       mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


def _solapa_rapido(lista, vademecums, hoy: date) -> None:
    from lector import respuesta
    texto = st.text_input("Producto o código de barras", key="tab_rapido", placeholder="Ej: ibuprofeno 400 o escaneá el código")
    if len(texto.strip()) < 3:
        st.caption("Escribí o pegá el código: sale el precio, la oferta y quién lo cubre, todo junto.")
        return
    hallados = consulta_rapida(texto.strip(), lista, hoy)
    if not hallados:
        st.warning("No encontré ese producto en la lista de Zafiro ni en las ofertas.")
    for h in hallados:
        z = h["zafiro"]
        with st.container(border=True):
            st.markdown(f"**{z['producto']}** · {z.get('presentacion', '')}  \n{z.get('laboratorio', '')}")
            st.markdown(f"💲 Precio regular **{_pesos(z.get('precio'))}**")
            for o in h["ofertas"]:
                st.markdown(f"🏷️ **{o.texto_oferta()}** · hasta {o.hasta:%d/%m/%Y}" if o.hasta else f"🏷️ **{o.texto_oferta()}**")
            if not h["ofertas"]:
                st.caption("Sin oferta vigente.")
            cubre = []
            for obra, lista_v in vademecums.items():
                v = respuesta.cobertura(lista_v, z.get("ean") or "", limite=20)
                if v.estado != "si":  # sin código en el vademécum: por nombre y presentación (solo si coincide todo)
                    v = respuesta.cobertura(lista_v, f"{z['producto']} {z.get('presentacion', '')}", limite=20)
                if v.estado == "si":
                    cubre.append(f"✅ **{obra}** {respuesta.texto_porcentaje(v.porcentajes)}")
            st.markdown("  \n".join(cubre) if cubre else "🩺 Ninguna obra social cargada lo cubre (o no está en sus vademécum).")


def _padron_isspse(clave: str) -> None:
    """Sube el Excel mensual de ISSPSE: cifra los DNI con padron_clave y reemplaza la lista (las bajas dejan de figurar)."""
    from lector import padron
    st.markdown("##### 🪪 Padrón ISSPSE del mes")
    _ayuda("Subí el Excel de afiliados al día que manda el ISSPSE (una persona puede salir varias veces: se cuenta una vez). "
           "La app guarda solo códigos cifrados, nunca DNI ni nombres, y reemplaza la lista anterior: "
           "quien no figura en el nuevo deja de dar ISSPSE al buscar.")
    datos = padron.leer()
    actual = datos.get("listas", {}).get("ISSPSE", [])
    st.caption(f"Cargado: {len(actual)} DNI (mes {datos.get('meses', {}).get('ISSPSE', '—')})." if actual
               else "Todavía no hay padrón ISSPSE cargado.")
    if not clave:
        st.error("🔑 Falta la clave del padrón (padron_clave) en Secrets.")
        return
    arch = st.file_uploader("Excel ISSPSE", type=["xlsx"], key="tab_isspse", label_visibility="collapsed")
    if not arch:
        return
    try:
        dnis = padron.dnis_de_excel(arch.getvalue())
    except Exception as e:
        st.error(f"No pude leer el archivo: {e}")
        return
    nuevos = {padron.codigo(d, clave) for d in dnis}
    st.info(f"El Excel tiene **{len(dnis)}** DNI distintos. Altas: **{len(nuevos - set(actual))}** · "
            f"Bajas (dejan de dar ISSPSE): **{len(set(actual) - nuevos)}**.")
    mes = st.text_input("Mes", value=date.today().strftime("%Y-%m"), key="tab_isspse_mes")
    if st.button("💾 Guardar padrón ISSPSE", key="tab_isspse_guardar", type="primary"):
        st.success(f"Listo: {padron.guardar_isspse(dnis, clave, mes.strip())} DNI guardados.")


def _cargar_informe(tipo: str, titulo: str) -> None:
    st.markdown(f"##### {titulo}")
    actual = _leer(tipo)
    st.caption(f"Cargado: {len(actual)} filas." if not actual.empty else "Todavía no hay informe cargado.")
    arch = st.file_uploader("Archivo", type=["xlsx", "xls", "csv"], key=f"tab_sub_{tipo}", label_visibility="collapsed")
    if not arch:
        return
    try:
        df = leer_archivo(arch.getvalue(), arch.name)
    except Exception as e:
        st.error(f"No pude leer el archivo: {e}")
        return
    sug = adivinar_columnas(df, tipo)
    elegidas = {}
    cols = st.columns(len(CAMPOS[tipo]))
    for col, campo in zip(cols, CAMPOS[tipo]):
        opciones = ["(ninguna)"] + list(df.columns)
        elegidas[campo] = col.selectbox(campo.capitalize(), opciones, key=f"tab_col_{tipo}_{campo}",
                                        index=opciones.index(sug[campo]) if sug[campo] in opciones else 0)
        elegidas[campo] = None if elegidas[campo] == "(ninguna)" else elegidas[campo]
    _tabla(df.head(5))
    faltan = [c for c in OBLIGATORIOS[tipo] if not elegidas.get(c)]
    if faltan:
        st.warning(f"Falta elegir la columna: {', '.join(faltan)}.")
    elif tipo == "stock" and not st.checkbox("Confirmo que este informe es SOLO de la sucursal Mitre (no el stock total)",
                                              key="tab_stock_solo_mitre"):
        st.info("Tildá la confirmación para poder guardar.")
    elif st.button(f"💾 Guardar informe de {tipo}", key=f"tab_guardar_{tipo}", type="primary"):
        registro.guardar_informe(tipo, normalizar_informe(df, tipo, elegidas))
        olvidar()
        st.success(f"Listo: {len(df)} filas guardadas.")


def _solapa_cargar(clave: str = "") -> None:
    _CLAVE_PADRON[0] = clave
    _archivos_periodicos()
    st.divider()
    _ayuda("Subí el informe de Zafiro como Excel o CSV. La app adivina las columnas; si alguna está mal, cambiala acá. "
           "Al guardar, reemplaza el informe anterior.")
    for tipo, titulo in (("ventas", "💰 Informe de ventas"), ("stock", "📦 Informe de stock y vencimientos")):
        _cargar_informe(tipo, titulo)
    st.divider()
    _padron_isspse(clave)


def _osdop(av, a) -> None:
    clave = _CLAVE_PADRON[0]
    arch = st.file_uploader("Los 3 archivos (.dbf o Excel)", type=list(a.tipos), accept_multiple_files=True, key="av_osdop", label_visibility="collapsed")
    if arch:
        from lector import padron
        hoy = date.today()
        sig = date(hoy.year + (hoy.month == 12), hoy.month % 12 + 1, 1)  # desde el día 20 se carga el del mes que viene
        mes = st.text_input("Mes del padrón", value=padron.normalizar_mes((sig if hoy.day >= 20 else hoy).strftime("%Y-%m")),
                            key="av_osdop_mes")
        rev = av.revisar_osdop([(f.name, f.getvalue()) for f in arch], clave, mes.strip(), av.actual("osdop"))
        for e in rev.errores:
            st.error(e)
        for linea in rev.resumen:
            st.markdown("- " + linea)
        if rev.ok and st.button("💾 Guardar", key="av_g_osdop", type="primary"):
            av.guardar("osdop", rev, ", ".join(f.name for f in arch), "Omar")
            st.session_state["av_aviso"] = ("osdop", "Listo: guardado. Ya se usa en el Asistente.")
            st.session_state.pop("av_osdop", None)
            st.rerun()
    if av.hay_anterior("osdop") and st.button("↩️ Volver a la versión anterior", key="av_v_osdop"):
        if av.volver_a_anterior("osdop", "Omar"):
            st.session_state["av_aviso"] = ("osdop", "Listo, volvió a la versión anterior.")
            st.rerun()
        st.error("No hay versión anterior.")


def _leer_horarios(datos: bytes, candidatos: list[str], hoy: date):
    """Lee una imagen de horario (tarda unos segundos): se recuerda por imagen para no repetir en cada toque."""
    from lector import horarios_imagen as hi
    cache = st.session_state.setdefault("av_hor_cache", {})
    clave = (hash(datos), hoy)
    if clave not in cache:
        with st.spinner("Leyendo la imagen..."):
            cache[clave] = hi.leer_imagen(datos, candidatos, hoy)
    return cache[clave]


def _horarios(av, a) -> None:
    """Horarios del personal desde la imagen que manda Germán: la app la lee (sin IA) y Omar corrige la tabla."""
    from lector import consultas, horarios_imagen as hi
    arch = st.file_uploader("Imágenes del horario", type=list(a.tipos), accept_multiple_files=True, key="av_horarios",
                            label_visibility="collapsed")
    if arch:
        if not hi.disponible():
            st.error("El lector de imágenes no está disponible en este equipo. Probá en la app de la nube o pasame la imagen por el chat.")
            return
        base = consultas.leer()
        actuales = [f for f in (base.tabla_horario[1] if base.tabla_horario else [])]
        candidatos = [f[0] for f in actuales]
        lecturas = [_leer_horarios(f.getvalue(), candidatos, registro.ahora().date()) for f in arch]
        for lec in lecturas:
            for av_ in lec.avisos:
                st.warning(av_)
        fechas = sorted({d for lec in lecturas for d in lec.fechas})
        if not fechas:
            st.error("No pude leer las fechas de la imagen. Tiene que verse completa, de frente y con el título («SABADO 26/12»).")
            return
        filas_leidas = sum(len(lec.filas) for lec in lecturas)
        dudosas = sum(1 for lec in lecturas for f in lec.filas if f.dudosa)
        st.info(f"Leí {filas_leidas} filas de {len(arch)} imagen(es), del {fechas[0]:%d/%m} al {fechas[-1]:%d/%m}. "
                + (f"**{dudosas} quedaron marcadas para revisar.**" if dudosas else "Ninguna quedó marcada, pero igual revisá la tabla."))
        inicio = st.date_input("Primer día de la tabla (7 días desde acá)", value=fechas[0], format="DD/MM/YYYY", key="av_hor_ini")
        filas, avisos, dudas = hi.armar_tabla(lecturas, actuales, inicio)
        for w in avisos:
            st.warning(w)
        dias = [inicio + timedelta(days=i) for i in range(7)]
        cols = ["Persona", "Puesto"] + [hi.etiqueta_dia(d) for d in dias]
        df = pd.DataFrame(filas, columns=cols)
        df["⚠️ Revisar"] = [("⚠️ " + d) if d else "" for d in dudas]
        # primero lo marcado, así se ve arriba
        df = df.iloc[sorted(range(len(df)), key=lambda i: (not dudas[i], i))].reset_index(drop=True)
        st.caption("Corregí lo que haga falta tocando la casilla. Formato: 9–13 / 18–22 · VAC · FRANCO · — (sin dato).")
        editado = st.data_editor(df, key=f"av_hor_tabla_{hash(tuple(f.name for f in arch))}_{inicio}", hide_index=True,
                                 num_rows="dynamic", use_container_width=True, disabled=["⚠️ Revisar"],
                                 column_config={c: st.column_config.TextColumn(c, width="medium") for c in cols[2:]})
        titulos = " ".join(lec.titulo for lec in lecturas)
        sugerido = ", ".join(re.findall(r"\((\d{1,2}/\d{1,2}[^)]*)\)", titulos))
        feriados = st.text_input("Feriados o días sin trabajar (si hay)", value=sugerido, key="av_hor_fer")
        notas = st.text_area("Notas de esta semana (una por renglón)", value="\n".join(
            [f"Cargado desde la imagen que mandó Germán, leída por la app y revisada por Omar."]
            + [f"{f.nombre_leido.title()}: {f.observacion}" for lec in lecturas for f in lec.filas if f.observacion]), key="av_hor_notas")
        rev = av.revisar_horarios(editado[cols].fillna("").values.tolist(), inicio,
                                  f"horario de Germán Ibarra (ROC), {len(arch)} imagen(es) leída(s) por la app", feriados,
                                  [n for n in notas.splitlines() if n.strip()], av.actual("horarios"))
        for e in rev.errores:
            st.error(e)
        for linea in rev.resumen:
            st.markdown("- " + linea)
        for w in rev.avisos:
            st.warning(w)
        seguro = st.checkbox("Revisé la tabla contra la imagen", key="av_hor_ok")
        if rev.confirmar:
            st.error(rev.confirmar)
            seguro = seguro and st.checkbox("Sé lo que hago, guardar igual", key="av_hor_ok2")
        if rev.ok and seguro and st.button("💾 Guardar", key="av_g_horarios", type="primary"):
            try:
                av.guardar("horarios", rev, ", ".join(f.name for f in arch), "Omar")
                st.session_state["av_aviso"] = ("horarios", "Listo: guardado. Ya se usa en el Asistente y en el reloj.")
                st.session_state.pop("av_horarios", None)
                st.rerun()
            except Exception as e:
                st.error(f"No se pudo guardar: {e}")
    if av.hay_anterior("horarios") and st.button("↩️ Volver a la versión anterior", key="av_v_horarios"):
        if av.volver_a_anterior("horarios", "Omar"):
            st.session_state["av_aviso"] = ("horarios", "Listo, volvió a la versión anterior.")
            st.rerun()
        st.error("No hay versión anterior.")


_CLAVE_PADRON = [""]
_COLOR = {"verde": "#2e9e44", "naranja": "#e8900c", "rojo": "#d33", "gris": "#999"}


def _archivo_periodico(av, clave: str, a, abierto: bool = False) -> None:
    """Un archivo periódico: botón que se abre con qué subir, cuándo se cargó y cómo guardarlo."""
    color, texto = av.estado(clave)
    with st.expander(av.etiqueta(clave), expanded=abierto):
        st.markdown(f"<span style='color:{_COLOR[color]};font-weight:bold'>●</span> {texto}", unsafe_allow_html=True)
        if st.session_state.get("av_aviso", ("", ""))[0] == clave:
            st.success(st.session_state["av_aviso"][1])
        st.caption(f"{a.que_subir} · {a.frecuencia.capitalize()}.")
        if clave == "osdop":
            _osdop(av, a)
            return
        if clave == "horarios":
            _horarios(av, a)
            return
        arch = st.file_uploader("Archivo", type=list(a.tipos), key=f"av_{clave}", label_visibility="collapsed")
        if arch:
            datos = arch.getvalue()
            try:
                rev = a.revisar(datos, arch.name, av.actual(clave))
                if rev.pide_vigencia:
                    for linea in rev.resumen:
                        st.info(linea)
                    c1, c2 = st.columns(2)
                    desde = c1.date_input("Vigente desde", value=date.today(), format="DD/MM/YYYY", key=f"av_d_{clave}")
                    hasta = c2.date_input("Vigente hasta", value=date.today() + timedelta(days=14), format="DD/MM/YYYY", key=f"av_h_{clave}")
                    rev = a.revisar(datos, arch.name, av.actual(clave), vigencia=(desde, hasta))
            except Exception as e:
                rev = av.Revision(errores=[f"No pude revisar el archivo: {e}"])
            for e in rev.errores:
                st.error(e)
            for linea in rev.resumen:
                st.markdown("- " + linea)
            for w in rev.avisos:
                st.warning(w)
            seguro = True
            if rev.confirmar:
                st.error(rev.confirmar)
                seguro = st.checkbox("Sé lo que hago, guardar igual", key=f"av_c_{clave}")
            if rev.ok and seguro and st.button("💾 Guardar", key=f"av_g_{clave}", type="primary"):
                try:
                    av.guardar(clave, rev, arch.name, "Omar")
                    olvidar()
                    st.session_state["av_aviso"] = (clave, "Listo: guardado. Ya se usa en toda la app.")
                    st.session_state.pop(f"av_{clave}", None)
                    st.rerun()
                except Exception as e:
                    st.error(f"No se pudo guardar: {e}")
        if av.hay_anterior(clave) and st.button("↩️ Volver a la versión anterior", key=f"av_v_{clave}"):
            if av.volver_a_anterior(clave, "Omar"):
                st.session_state["av_aviso"] = (clave, "Listo, volvió a la versión anterior.")
                st.rerun()
            st.error("No hay versión anterior.")


def _archivos_periodicos() -> None:
    """Un botón por archivo que Omar sube cada tanto (Zafiro, ofertas...): dice qué subir y cuándo se cargó por última vez."""
    import archivos_subidos as av
    st.markdown("##### 📂 Archivos periódicos")
    _ayuda("Tocá el archivo que quieras actualizar. La app lo revisa y te muestra qué cambia antes de guardar. "
           "Si algo no cuadra, no guarda nada. Siempre podés volver a la versión anterior.")
    av.sincronizar()
    for clave, a in av.ARCHIVOS.items():
        _archivo_periodico(av, clave, a)


SOLAPA_EXPERIENCIA = "😊 Experiencia de clientes"
SOLAPA_RESUMEN = "📅 Resumen semanal"
DIA_CIERRE_RESUMEN = 6  # 0 lunes … 6 domingo: día en que termina la semana (a confirmar con Edu)


def _solapa_experiencia(solo_experiencia: bool) -> None:
    import experiencia

    experiencia.mostrar("omar_menu", abierto=True, resumen_primero=solo_experiencia)


# ------------------------------------------------------------ portada (Edu, 28/12/2026)
# Un botón por tema, con la fecha de su último dato. Omar carga y mira; Germán ROC solo mira.
TEMAS = [("ventas", "💰", "Ventas"), ("stock", "📦", "Stock"), ("precios", "💲", "Cambios de precio"),
         ("novedades", "📰", "Novedades"), ("horarios", "🗓️", "Horarios"), ("clientes", "😊", "Clientes"),
         ("semana", "📅", "Semana"), ("drive", "☁️", "Drive")]
SOLO_OMAR = ("drive",)


def _dmy(d) -> str:
    return d.strftime("%d/%m/%Y")


def _ultima_fecha(df: pd.DataFrame, col: str = "fecha") -> str:
    """Fecha (dd/mm/aaaa) del dato más nuevo de la tabla, o 'sin datos'."""
    if df.empty or col not in df:
        return "sin datos"
    f = df[col].map(fecha).dropna()
    return _dmy(max(f)) if len(f) else "sin datos"


def ultimo_dato(tema: str, hoy: date, es_omar: bool = True) -> str:
    """Texto chico de cada botón de la portada: de cuándo es lo último que hay."""
    vacio = "Falta cargar · tocá para subir" if es_omar else "Todavía sin datos"
    try:
        if tema == "ventas":
            v = _leer("ventas")
            return vacio if v.empty else "Último día " + _ultima_fecha(v)
        if tema == "stock":
            f = _leer("stock_meta")
            return vacio if _leer("stock").empty else ("Al " + str(f["fecha"].iloc[0]) if not f.empty and "fecha" in f else "Cargado")
        if tema == "precios":
            return "Último cambio " + _ultima_fecha(_leer("cambios"))
        if tema == "novedades":
            import novedades
            n = len(novedades._pedidos_nuevos())
            return f"{n} reportes nuevos" if n else "Al día"
        if tema == "horarios":
            import archivos_subidos as av
            u = av.ultima_carga("horarios")
            return "Cargado el " + _dmy(u["fecha"].date()) if u else vacio
        if tema == "clientes":
            import experiencia
            o = _ultima_fecha(experiencia._leer())
            return "Todavía sin opiniones" if o == "sin datos" else "Última opinión " + o
        if tema == "semana":
            import resumen_semanal
            d, h = resumen_semanal.semana_cerrada(hoy, DIA_CIERRE_RESUMEN)
            return f"Semana del {d:%d/%m} al {h:%d/%m}"
    except Exception:
        return "No se pudo leer"
    return "Estado de las copias"


def _abrir_tema(tema) -> None:
    st.session_state["tab_tema"] = tema


def _portada(es_omar: bool, hoy: date, pie=None) -> None:
    temas = [t for t in TEMAS if es_omar or t[0] not in SOLO_OMAR]
    # Todo sobre un panel blanco y letra oscura y grande (que lo lea quien ve mal). Cada tarjeta es UN botón entero:
    # el nombre arriba y, debajo, el estado del último dato. En el celular se fuerzan 2 tarjetas por fila.
    st.markdown("<style>.st-key-tab_portada_grilla { background: #ffffff; border: 1px solid #cfd8dc; border-radius: 16px;"
                " padding: .9rem .8rem 1rem; }"
                ".st-key-tab_portada_grilla [data-testid='stHorizontalBlock'] { flex-direction: row !important;"
                " flex-wrap: nowrap !important; gap: .6rem !important; margin-bottom: .6rem; }"
                ".st-key-tab_portada_grilla [data-testid='stColumn'] { min-width: 0 !important; width: 50% !important; flex: 1 1 50% !important; }"
                ".st-key-tab_portada_grilla button { min-height: 6.2rem; width: 100%; border: 2px solid #0F8B8D; border-left: 8px solid #0F8B8D;"
                " background: #f2fafa; border-radius: 12px; padding: .5rem .4rem; }"
                ".st-key-tab_portada_grilla button p { white-space: pre-line !important; overflow: visible !important; text-overflow: clip !important;"
                " line-height: 1.3; text-align: center; color: #1b1b1b !important; font-size: 1.02rem !important; margin: 0; }"
                ".st-key-tab_portada_grilla button strong { font-size: 1.15rem; display: block; margin-bottom: .25rem; }</style>",
                unsafe_allow_html=True)
    with st.container(key="tab_portada_grilla"):
        st.markdown("**Tocá un tema.**" + ("" if es_omar else " Acá solo se mira."))
        for fila in range(0, len(temas), 2):
            cols = st.columns(2)
            for col, (clave, icono, nombre) in zip(cols, temas[fila:fila + 2]):
                col.button(f"**{icono} {nombre}**\n{ultimo_dato(clave, hoy, es_omar)}", key=f"tab_tema_{clave}",
                           width="stretch", on_click=_abrir_tema, args=(clave,))
    if es_omar:
        with st.expander("🧰 Más herramientas"):
            for clave, rotulo in HERRAMIENTAS.items():
                st.button(rotulo, key=f"tab_tema_{clave}", width="stretch", on_click=_abrir_tema, args=(clave,))
            if pie:
                st.caption(pie())


HERRAMIENTAS = {"h_indicadores": "📈 Lo más buscado y consultado", "h_uso": "👥 Uso por persona", "h_rapido": "⚡ Modo rápido",
                "h_archivos": "📂 Archivos periódicos y padrones"}


def _novedades(lista, hoy: date) -> None:
    import novedades
    a, b, c = st.columns(3)
    a.metric("Reportes nuevos", len(novedades._pedidos_nuevos()))
    b.metric("Precios por validar", len(novedades._borradores_pendientes()))
    c.metric("Cambios de precio hoy", len(novedades.cambios_de_precio_hoy()))
    st.markdown("##### 🏷️ Ofertas que vencen esta semana")
    por = ofertas_por_vencer(lista, hoy)
    if not por:
        st.caption("Ninguna oferta vence en los próximos 7 días.")
    else:
        _tabla(pd.DataFrame([{"Producto": f"{o.producto} {o.presentacion}".strip(), "Oferta": o.texto_oferta(),
                              "Hasta": o.hasta.strftime("%d/%m/%Y")} for o in por]))


def _horarios_hoy(hoy: date, es_omar: bool) -> None:
    from lector import consultas
    base = consultas.leer()
    r = consultas.quien_trabaja(base, hoy)
    if r:
        columna, gente = r
        st.markdown(f"**🕒 ¿Quién trabaja hoy? ({columna})**")
        st.markdown("\n".join(f"- **{p}** ({puesto}): {h}" for p, puesto, h in gente))
    else:
        st.caption("No hay horario cargado para hoy.")


# Qué carga cada tema (solo Omar): ("informe", tipo, título) o ("archivo", clave de archivos_subidos).
CARGAS = {"ventas": ("📥 Cargar ventas", [("informe", "ventas", "💰 Informe de ventas")]),
          "stock": ("📥 Cargar stock", [("informe", "stock", "📦 Informe de stock y vencimientos")]),
          "precios": ("📥 Cargar lista de precios de Zafiro", [("archivo", "zafiro")]),
          "novedades": ("📥 Cargar ofertas", [("archivo", "ofertas_sucursales"), ("archivo", "ofertas_otc"), ("archivo", "proveedores")]),
          "horarios": ("📥 Cargar horario", [("archivo", "horarios")])}


def _alternar_carga(tema: str) -> None:
    k = f"tab_cargando_{tema}"
    st.session_state[k] = not st.session_state.get(k)


def _boton_cargar(tema: str) -> None:
    """El botón de cargar de cada tema (solo Omar): abre abajo lo que corresponde."""
    rotulo, items = CARGAS[tema]
    abierto = bool(st.session_state.get(f"tab_cargando_{tema}"))
    st.button(("✖️ Cerrar" if abierto else rotulo), key=f"tab_cargar_{tema}", width="stretch", type="primary",
              on_click=_alternar_carga, args=(tema,))
    if not abierto:
        return
    with st.container(border=True):
        if tema == "stock":
            st.warning("Falta el informe de stock de Zafiro **solo de la sucursal Mitre**. El que trae el stock total "
                       "(todas las sucursales) no sirve: da cantidades dobles. Antes de guardar vas a tener que confirmarlo.")
        if any(i[0] == "archivo" for i in items):
            import archivos_subidos as av
            av.sincronizar()
        for it in items:
            if it[0] == "informe":
                _cargar_informe(it[1], it[2])
            else:
                _archivo_periodico(av, it[1], av.ARCHIVOS[it[1]], abierto=True)


def _tema(clave: str, lista, vademecums, hoy: date, clave_padron: str, es_omar: bool) -> None:
    """El contenido de un tema, abierto al entrar; el botón de cargar solo lo ve Omar."""
    if es_omar and clave in CARGAS:
        _boton_cargar(clave)
    if clave == "ventas":
        _bloque_ventas()
    elif clave == "stock":
        _solapa_alertas(lista, hoy)
    elif clave == "precios":
        import quien_cambio
        quien_cambio.mostrar("tablero", abierto=True)
    elif clave == "novedades":
        _novedades(lista, hoy)
    elif clave == "horarios":
        _horarios_hoy(hoy, es_omar)
    elif clave == "clientes":
        _solapa_experiencia(not es_omar)
    elif clave == "semana":
        import resumen_semanal
        resumen_semanal.mostrar(dia_cierre=DIA_CIERRE_RESUMEN)
    elif clave == "drive" and es_omar:
        import estado_drive
        estado_drive.tarjeta()
    elif clave == "h_indicadores" and es_omar:
        _solapa_indicadores(lista, hoy)
    elif clave == "h_uso" and es_omar:
        _solapa_uso(hoy)
    elif clave == "h_rapido" and es_omar:
        _solapa_rapido(lista, vademecums, hoy)
    elif clave == "h_archivos" and es_omar:
        _solapa_cargar(clave_padron)


def mostrar(lista_ofertas, vademecums: dict, hoy: date, clave_padron: str = "", solo_experiencia: bool = False, pie=None) -> None:
    """Pantalla del tablero: portada con un botón por tema. vademecums = {nombre de obra: lista de Cobertura}.
    solo_experiencia = Germán ROC (Edu, 28/12/2026): ve los temas para mirar, sin cargar nada ni Drive."""
    es_omar = not solo_experiencia
    st.markdown("### 📊 Tablero de información")
    validos = {t[0] for t in TEMAS if es_omar or t[0] not in SOLO_OMAR} | (set(HERRAMIENTAS) if es_omar else set())
    tema = st.session_state.get("tab_tema")
    if tema not in validos:
        _portada(es_omar, hoy, pie)
        return
    st.button("◂ Portada", key="tab_portada", on_click=_abrir_tema, args=(None,), width="stretch")
    nombre = next((f"{i} {n}" for c, i, n in TEMAS if c == tema), HERRAMIENTAS.get(tema, ""))
    st.markdown(f"#### {nombre}")
    st.markdown("<style>.st-key-tab_contenido { background: #ffffff; border: 1px solid #cfd8dc; border-radius: 16px; padding: .9rem .8rem; }"
                ".st-key-tab_contenido, .st-key-tab_contenido p, .st-key-tab_contenido label { color: #1b1b1b; }</style>", unsafe_allow_html=True)
    with st.container(key="tab_contenido"):
        _tema(tema, lista_ofertas, vademecums, hoy, clave_padron, es_omar)
