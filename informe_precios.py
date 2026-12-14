"""📊 Informe de Precios (pedido de Edu, 2/12/2026): quién usó 🏷️ Gestión de Precios y qué falta imprimir.

Lo ven Germán (en su bandeja) y Omar (en ✅ Validar). Muestra, por persona, cuántos códigos escaneó, qué buscó y
cuántos carteles bajó para imprimir. Abajo, por rubro, los carteles de los Descuentos comerciales OTC que todavía
nadie imprimió (Edu eligió esto como "lo que le falta hacer", 3/12/2026) y quién imprimió cada uno.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta

import pandas as pd
import streamlit as st

from lector import carteles, ofertas, registro

PERIODOS = {"hoy": "📅 Hoy", "semana": "🗓️ 7 días", "todo": "📚 Todo"}


@st.cache_data(ttl=60, show_spinner=False)
def _uso() -> pd.DataFrame:
    try:
        return registro.leer_uso()
    except Exception:
        return pd.DataFrame(columns=registro.COLUMNAS_USO)


@st.cache_data(ttl=60, show_spinner=False)
def _impresos() -> pd.DataFrame:
    try:
        return registro.leer_impresos()
    except Exception:
        return pd.DataFrame(columns=registro.COLUMNAS_IMPRESOS)


def olvidar() -> None:
    """Después de anotar algo, el informe se vuelve a leer."""
    _uso.clear()
    _impresos.clear()


def _fechas(df: pd.DataFrame) -> pd.Series:
    return pd.to_datetime(df["fecha"].astype(str), format=registro.FORMATO_FECHA, errors="coerce")


def desde_cuando(periodo: str, hoy: datetime) -> datetime | None:
    if periodo == "hoy":
        return datetime.combine(hoy.date(), datetime.min.time())
    if periodo == "semana":
        return datetime.combine(hoy.date() - timedelta(days=6), datetime.min.time())
    return None


def resumen_por_persona(uso: pd.DataFrame, desde: datetime | None) -> list[dict]:
    """[{usuario, escaneos, busquedas, impresos, filas}] de quien más hizo a quien menos."""
    if uso.empty:
        return []
    uso = uso.assign(cuando=_fechas(uso))
    if desde is not None:
        uso = uso[uso["cuando"] >= desde]
    salida = []
    for usuario, filas in uso.groupby("usuario"):
        cant = pd.to_numeric(filas["cantidad"], errors="coerce").fillna(0).astype(int)
        salida.append({
            "usuario": usuario,
            "escaneos": int((filas["accion"] == registro.ESCANEO).sum()),
            "busquedas": int((filas["accion"] == registro.BUSQUEDA).sum()),
            "impresos": int(cant[filas["accion"] == registro.IMPRESION].sum()),
            "filas": filas.sort_values("cuando", ascending=False),
        })
    return sorted(salida, key=lambda r: -(r["escaneos"] + r["busquedas"] + r["impresos"]))


def sin_imprimir(lista: list[ofertas.Oferta], dia: date, impresos: pd.DataFrame) -> list[dict]:
    """Por rubro: [{rubro, faltan: [nombre], hechos: [(nombre, quién, cuándo)]}]. Cuenta lo impreso desde que
    empezó la lista de Descuentos OTC vigente (lo de meses anteriores no vale)."""
    vigentes = [o for o in lista if o.rubro and o.vigencia(dia) == "vigente"]
    if not vigentes:
        return []
    p = carteles.periodo(vigentes)
    # Un día antes: los carteles de la tanda nueva se imprimen el día anterior (Edu, 14/12/2026).
    inicio = datetime.combine(p[0] - timedelta(days=1), datetime.min.time()) if p and p[0] else None
    imp = impresos.assign(cuando=_fechas(impresos))
    if inicio is not None:
        imp = imp[imp["cuando"] >= inicio]
    por_codigo, por_nombre = {}, {}
    for f in imp.sort_values("cuando").itertuples():
        quien = (str(f.usuario or "").strip() or "—", f.cuando)
        codigo = ofertas.solo_digitos(str(f.codigo or "")).lstrip("0")
        if codigo:
            por_codigo[codigo] = quien
        por_nombre[str(f.nombre or "").strip()] = quien
    salida = []
    for rubro in sorted({o.rubro for o in vigentes}):
        con, sin = carteles.carteles_del_mes(vigentes, dia, rubros=[rubro])
        faltan, hechos, codigos = [], [], []
        for c in con + sin:
            codigo, nombre = carteles.clave_cartel(c)
            hecho = por_codigo.get(codigo.lstrip("0")) if codigo else None
            hecho = hecho or por_nombre.get(nombre)
            if hecho:
                hechos.append((nombre, hecho[0], hecho[1]))
            else:
                faltan.append(nombre)
                codigos.append(codigo)  # 📊 Trabajar con Excel lo necesita para anotarlo impreso
        if faltan or hechos:
            salida.append({"rubro": rubro, "faltan": faltan, "hechos": hechos, "codigos": codigos})
    return salida


@st.cache_data(ttl=60, show_spinner=False)
def _sin_imprimir_cache(mt: float, dia: date, n_impresos: int) -> list[dict]:
    import seccion_precios

    _, del_excel = seccion_precios.listas()
    return sin_imprimir(del_excel, dia, _impresos())


def _txt(texto) -> str:
    """Texto seguro para st.markdown (sin HTML y sin que el $ se tome como fórmula)."""
    import html

    return html.escape(str(texto or "")).replace("$", "\\$")


def _cuando(f) -> str:
    return f"{f:%d/%m %H:%M}" if isinstance(f, (datetime, pd.Timestamp)) and not pd.isna(f) else ""


def _tabla_excel(personas: list[dict], rubros: list[dict]) -> pd.DataFrame:
    filas = []
    for r in personas:
        for f in r["filas"].itertuples():
            filas.append({"Fecha": f.fecha, "Quién": r["usuario"], "Qué hizo": f.accion, "Detalle": f.detalle,
                          "Cantidad": f.cantidad})
    for r in rubros:
        for n in r["faltan"]:
            filas.append({"Fecha": "", "Quién": "", "Qué hizo": f"❌ Sin imprimir · {r['rubro']}", "Detalle": n,
                          "Cantidad": ""})
        for n, quien, cuando in r["hechos"]:
            filas.append({"Fecha": _cuando(cuando), "Quién": quien, "Qué hizo": f"✅ Impreso · {r['rubro']}",
                          "Detalle": n, "Cantidad": ""})
    return pd.DataFrame(filas, columns=["Fecha", "Quién", "Qué hizo", "Detalle", "Cantidad"])


def mostrar(donde: str) -> None:
    """El desplegable 📊 Informe de Precios. `donde` es "german" u "omar" (para las claves de los botones)."""
    import quien_sos
    import seccion_precios

    # "Seguimientos de Precios", con más aspecto de botón (pedido de Edu, 4/12/2026).
    st.markdown(f"<style>.st-key-seguimiento_{donde} {{ margin-top: 1.2rem; }}"
                f" .st-key-seguimiento_{donde} details {{ border: 2px solid #1E9AA8 !important; border-left: 8px solid"
                f" #1E9AA8 !important; border-radius: 14px !important; background: linear-gradient(90deg, #e4f5f7,"
                f" #ffffff) !important; }} .st-key-seguimiento_{donde} summary {{ min-height: 3.6rem; }}"
                f" .st-key-seguimiento_{donde} summary p {{ font-size: 1.2rem !important; font-weight: 800;"
                f" color: #156c76; }}"
                # El desplegable de rubros, adentro, más chico y sin el borde del de afuera.
                f" .st-key-seguimiento_{donde} .st-key-rubros_{donde} details {{ border: 1px solid #9fd3d9 !important;"
                f" border-radius: 10px !important; background: #ffffff !important; }}"
                f" .st-key-seguimiento_{donde} .st-key-rubros_{donde} summary {{ min-height: 2.8rem; }}"
                f" .st-key-seguimiento_{donde} .st-key-rubros_{donde} summary p {{ font-size: 1.05rem !important;"
                f" font-weight: 700; color: #156c76; }}"
                f" .st-key-seguimiento_{donde} .st-key-rubros_{donde} details details {{ border: 1px solid #e5e7eb !important; }}"
                f" .st-key-seguimiento_{donde} .st-key-rubros_{donde} details details summary p {{ font-size: 1rem !important;"
                f" font-weight: 600; color: #374151; }}</style>", unsafe_allow_html=True)
    with st.expander("📈 Seguimientos de Precios", key=f"seguimiento_{donde}"):
        cuerpo(donde)


def cuerpo(donde: str) -> None:
    """Lo de adentro del Seguimiento (también es "📋 Precios que faltan" en Gestión de Precios, 5/12/2026)."""
    import quien_sos
    import seccion_precios

    k = f"inf_periodo_{donde}"
    if not st.session_state.get(k):
        st.session_state[k] = "hoy"
    st.segmented_control("Período", list(PERIODOS), key=k, format_func=PERIODOS.get,
                         label_visibility="collapsed", width="stretch")
    periodo = st.session_state.get(k) or "hoy"
    personas = resumen_por_persona(_uso(), desde_cuando(periodo, registro.ahora()))
    try:
        usuarios = quien_sos.de_precios(quien_sos.cargar_usuarios())
    except Exception:
        usuarios = {}
    st.markdown("**👥 Quién usó Gestión de Precios**",
                help="📟 códigos escaneados · 🔎 búsquedas · 🖨️ carteles bajados para imprimir")
    if not personas:
        st.caption("Nadie usó Gestión de Precios en este período.")
    for r in personas:
        try:
            dibujo = quien_sos.dibujo_en_linea(r["usuario"], usuarios)
        except Exception:
            dibujo = ""
        partes = [f"📟 {r['escaneos']}", f"🔎 {r['busquedas']}", f"🖨️ {r['impresos']}"]
        with st.expander(f"{r['usuario']} · " + " · ".join(partes)):
            if dibujo:
                st.markdown(f"{dibujo} **{r['usuario']}**", unsafe_allow_html=True)
            lineas = []
            for f in r["filas"].head(40).itertuples():
                cant = f" ({f.cantidad})" if f.accion == registro.IMPRESION and f.cantidad else ""
                detalle = str(f.detalle or "")
                detalle = detalle if len(detalle) <= 110 else detalle[:110] + "…"  # el resto, en el Excel
                lineas.append(f"{_cuando(f.cuando)} · {f.accion}{cant}: {_txt(detalle)}")
            st.markdown("<small>" + "<br>".join(lineas) + "</small>", unsafe_allow_html=True)

    dia = seccion_precios.hoy()
    rubros = _sin_imprimir_cache(seccion_precios._mtime(ofertas.ARCHIVO_MES), dia, len(_impresos()))
    st.markdown(f"**💸 {carteles.NOMBRE_MES}: carteles que faltan imprimir**")
    if not rubros:
        st.caption("No hay una lista de Ofertas Perfu/Salón vigente.")
    else:
        total = sum(len(r["faltan"]) + len(r["hechos"]) for r in rubros)
        faltan = sum(len(r["faltan"]) for r in rubros)
        if faltan:
            st.warning(f"Faltan **{faltan}** de {total} carteles. Primero, los de mayor descuento en $.")
        else:
            st.success(f"🎉 Están impresos los {total} carteles.")
        # Los rubros, guardados en un solo desplegable: se entiende de un vistazo (pedido de Edu, 4/12/2026).
        with st.expander(f"📋 Ver el detalle por rubro ({len(rubros)} rubros)", key=f"rubros_{donde}"):
            for r in rubros:
                icono = seccion_precios._icono_rubro(r["rubro"])
                estado = f"faltan {len(r['faltan'])}" if r["faltan"] else "✅ completo"
                with st.expander(f"{icono} {r['rubro']} · {estado} de {len(r['faltan']) + len(r['hechos'])}"):
                    # Todo en un solo bloque, renglones juntos, para no estirar la página.
                    lineas = [f"❌ {_txt(n)}" for n in r["faltan"]]
                    lineas += [f"✅ {_txt(n)} · {_txt(quien)} {_cuando(cuando)}" for n, quien, cuando in r["hechos"]]
                    st.markdown("<small>" + "<br>".join(lineas) + "</small>", unsafe_allow_html=True)
    tabla = _tabla_excel(personas, rubros)
    if not tabla.empty:
        titulo = f"Seguimientos de Precios ({PERIODOS[periodo][2:].strip()})"
        st.download_button("📥 Bajar el informe en Excel", registro.a_excel(tabla, titulo),
                           f"Seguimientos de Precios - {registro.ahora():%d-%m-%Y}.xlsx",
                           "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                           key=f"inf_excel_{donde}", use_container_width=True)
