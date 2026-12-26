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


def leer_stock_mitre(datos: bytes, nombre: str) -> tuple[pd.DataFrame, dict] | None:
    """Informe de stock de la sucursal Mitre exportado de Zafiro (Edu, 26/12/2026): Excel .xls SIN encabezados.
    Columnas (de 0): 1 código interno, 2 código de barras, 3 producto, 4 laboratorio, 9 precio de lista, 14 stock.
    Devuelve (solo los artículos con stock mayor a 0, resumen) o None si el archivo no tiene esa forma."""
    try:
        crudo = pd.read_excel(io.BytesIO(datos), header=None, dtype=object) if nombre.lower().endswith((".xls", ".xlsx")) else None
    except Exception:
        return None
    if crudo is None or crudo.shape[1] < 16 or crudo.empty:
        return None
    if not crudo[1].astype(str).str.strip().str.fullmatch(r"\d{6,10}").mean() > 0.9:
        return None
    n = crudo[14].map(lambda v: numero(v) if v == v else None)
    n = n.map(lambda v: 0.0 if v is None or abs(v) < 0.01 else v)  # -1,6e-16 y parecidos son cero
    con = crudo[n > 0]
    sal = pd.DataFrame({
        "codigo": con[1].astype(str).str.strip(), "ean": con[2].fillna("").astype(str).str.strip(),
        "producto": con[3].fillna("").astype(str).str.strip(), "laboratorio": con[4].fillna("").astype(str).str.strip(),
        "stock": n[con.index].map(lambda v: f"{v:g}"), "minimo": "", "vencimiento": "",
        "precio": con[9].map(lambda v: "" if numero(v) is None else f"{numero(v):.2f}")})
    resumen = {"filas": int(len(crudo)), "con_stock": int(len(sal)), "unidades": float(n[n > 0].sum()),
               "negativos": int((n < 0).sum()), "valor": float((n[con.index] * con[9].map(lambda v: numero(v) or 0)).sum())}
    return sal.reset_index(drop=True), resumen


def fecha_en_nombre(nombre: str, hoy: date) -> date:
    """'... 26-12.xls' -> 26/12 de este año (o del anterior si caería en el futuro). Sin fecha en el nombre: hoy."""
    m = re.search(r"(?<!\d)(\d{1,2})[-_.](\d{1,2})(?!\d)", nombre)
    if m:
        try:
            d = date(hoy.year, int(m.group(2)), int(m.group(1)))
            return d if d <= hoy else date(hoy.year - 1, d.month, d.day)
        except ValueError:
            pass
    return hoy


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


def _solapa_indicadores(lista, hoy: date) -> None:
    ventas = _leer("ventas")
    st.markdown("##### 💰 Ventas por día")
    if ventas.empty:
        st.info("Falta el informe de ventas. Subilo en la solapa 📥 Cargar informes y acá aparece el gráfico.")
    else:
        v = ventas_por_dia(ventas)
        if v.empty:
            st.warning("El informe de ventas no tiene fechas que pueda leer. Revisá las columnas en 📥 Cargar informes.")
        else:
            ult = v.tail(30).set_index("dia")
            a, b, c = st.columns(3)
            a.metric("Ayer / último día", _pesos(ult["importe"].iloc[-1]))
            b.metric("Promedio diario", _pesos(ult["importe"].mean()))
            c.metric("Días con datos", len(v))
            st.bar_chart(ult["importe"], height=220)
    stock = _leer("stock")
    if not stock.empty and fecha_del_stock():
        st.markdown("##### 📦 Stock de la sucursal Mitre")
        aviso_fecha_stock()
        meta = _leer("stock_meta").iloc[0]
        sin_precio = sum(1 for c in stock["codigo"] if not (zafiro.ficha(c) or {}).get("precio"))
        a, b, c, d = st.columns(4)
        a.metric("Artículos con stock", f"{len(stock):,}".replace(",", "."))
        b.metric("Unidades", f"{numero(meta.get('unidades')) or 0:,.0f}".replace(",", "."))
        c.metric("Sin precio en Zafiro", sin_precio)
        d.metric("Negativos (no cargados)", meta.get("negativos", "0"))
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


def fecha_del_stock() -> str:
    """'26/12/2026' si hay un stock de sucursal cargado, o ''."""
    meta = _leer("stock_meta")
    return str(meta["fecha"].iloc[0]) if not meta.empty and "fecha" in meta else ""


def aviso_fecha_stock() -> None:
    """Siempre que se muestra stock: de qué día es (es una foto, no se actualiza sola)."""
    f = fecha_del_stock()
    if f:
        st.caption(f"📅 Stock de la sucursal Mitre **al {f}** (foto del informe de Zafiro: no se actualiza sola).")


def _solapa_alertas(lista, hoy: date) -> None:
    dias = st.slider("Avisar vencimientos de los próximos (días)", 15, 180, DIAS_VENCIMIENTO, step=15, key="tab_dias_vto")
    st.markdown("##### ⏳ Vencimientos")
    stock = _leer("stock")
    if stock.empty:
        st.info("Falta el informe de stock con vencimientos (📥 Cargar informes).")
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
        st.info("Falta el informe de stock.")
    else:
        aviso_fecha_stock()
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


def _cargar_stock_mitre(arch) -> bool:
    """Si el archivo es el stock de la sucursal Mitre de Zafiro (sin encabezados), lo muestra resumido y deja guardarlo."""
    leido = leer_stock_mitre(arch.getvalue(), arch.name)
    if leido is None:
        return False
    df, r = leido
    dia = st.date_input("Fecha del stock", value=fecha_en_nombre(arch.name, date.today()), key="tab_fecha_stock", format="DD/MM/YYYY")
    a, b, c = st.columns(3)
    a.metric("Artículos con stock", f"{r['con_stock']:,}".replace(",", "."))
    b.metric("Unidades", f"{r['unidades']:,.0f}".replace(",", "."))
    c.metric("Con stock negativo (a revisar)", r["negativos"])
    st.caption("Solo se guardan los artículos con stock mayor a 0. Los negativos no se guardan: suelen ser errores de carga en Zafiro.")
    if st.button("💾 Guardar stock de la sucursal Mitre", key="tab_guardar_stock_mitre", type="primary"):
        registro.guardar_informe("stock", df)
        registro.guardar_informe("stock_meta", pd.DataFrame([{**{k: str(v) for k, v in r.items()}, "fecha": dia.strftime("%d/%m/%Y")}]))
        olvidar()
        st.success(f"Listo: {r['con_stock']} artículos con stock al {dia:%d/%m/%Y}.")
    return True


def _solapa_cargar(clave: str = "") -> None:
    _CLAVE_PADRON[0] = clave
    _archivos_periodicos()
    st.divider()
    _ayuda("Subí el informe de Zafiro como Excel o CSV. La app adivina las columnas; si alguna está mal, cambiala acá. "
           "Al guardar, reemplaza el informe anterior.")
    for tipo, titulo in (("ventas", "💰 Informe de ventas"), ("stock", "📦 Informe de stock y vencimientos")):
        st.markdown(f"##### {titulo}")
        actual = _leer(tipo)
        st.caption(f"Cargado: {len(actual)} filas." if not actual.empty else "Todavía no hay informe cargado.")
        if tipo == "stock":
            aviso_fecha_stock()
        arch = st.file_uploader("Archivo", type=["xlsx", "xls", "csv"], key=f"tab_sub_{tipo}", label_visibility="collapsed")
        if not arch:
            continue
        if tipo == "stock" and _cargar_stock_mitre(arch):
            continue
        try:
            df = leer_archivo(arch.getvalue(), arch.name)
        except Exception as e:
            st.error(f"No pude leer el archivo: {e}")
            continue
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
        elif st.button(f"💾 Guardar informe de {tipo}", key=f"tab_guardar_{tipo}", type="primary"):
            registro.guardar_informe(tipo, normalizar_informe(df, tipo, elegidas))
            olvidar()
            st.success(f"Listo: {len(df)} filas guardadas.")
    st.divider()
    _padron_isspse(clave)


def _osdop(av, a) -> None:
    clave = _CLAVE_PADRON[0]
    arch = st.file_uploader("Los 3 Excel", type=list(a.tipos), accept_multiple_files=True, key="av_osdop", label_visibility="collapsed")
    if arch:
        mes = st.text_input("Mes", value=date.today().strftime("%Y-%m"), key="av_osdop_mes")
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


_CLAVE_PADRON = [""]
_COLOR = {"verde": "#2e9e44", "naranja": "#e8900c", "rojo": "#d33", "gris": "#999"}


def _archivos_periodicos() -> None:
    """Un botón por archivo que Omar sube cada tanto (Zafiro, ofertas...): dice qué subir y cuándo se cargó por última vez."""
    import archivos_subidos as av
    st.markdown("##### 📂 Archivos periódicos")
    _ayuda("Tocá el archivo que quieras actualizar. La app lo revisa y te muestra qué cambia antes de guardar. "
           "Si algo no cuadra, no guarda nada. Siempre podés volver a la versión anterior.")
    av.sincronizar()
    for clave, a in av.ARCHIVOS.items():
        color, texto = av.estado(clave)
        with st.expander(av.etiqueta(clave), expanded=False):
            st.markdown(f"<span style='color:{_COLOR[color]};font-weight:bold'>●</span> {texto}", unsafe_allow_html=True)
            if st.session_state.get("av_aviso", ("", ""))[0] == clave:
                st.success(st.session_state["av_aviso"][1])
            st.caption(f"{a.que_subir} · {a.frecuencia.capitalize()}.")
            if clave == "osdop":
                _osdop(av, a)
                continue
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


def mostrar(lista_ofertas, vademecums: dict, hoy: date, clave_padron: str = "") -> None:
    """Pantalla del tablero. vademecums = {nombre de obra: lista de Cobertura}."""
    st.markdown("### 📊 Tablero de información")
    nombres = ["📈 Indicadores", "🔔 Alertas", "👥 Uso por persona", "⚡ Modo rápido", "📥 Cargar informes"]
    sel = st.segmented_control("Tablero", nombres, default=nombres[0], key="tab_solapa", label_visibility="collapsed") or nombres[0]
    if sel == nombres[0]:
        _solapa_indicadores(lista_ofertas, hoy)
    elif sel == nombres[1]:
        _solapa_alertas(lista_ofertas, hoy)
    elif sel == nombres[2]:
        _solapa_uso(hoy)
    elif sel == nombres[3]:
        _solapa_rapido(lista_ofertas, vademecums, hoy)
    else:
        _solapa_cargar(clave_padron)
