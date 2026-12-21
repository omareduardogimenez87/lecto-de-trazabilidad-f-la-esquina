"""Pedidos de informes al Asistente con frases, sin IA (pedido de Edu, 7/12/2026).

Se escribe el título de una opción de la app y, si se quiere, el día: "A Registrar de ayer", "faltantes de hoy",
"carteles impresos esta semana", "novedades". Cada perfil entiende solo los títulos de las opciones que ya ve.
Este archivo no usa Streamlit: entiende la frase y arma los números; app.py los dibuja.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from datetime import date, datetime, timedelta

import pandas as pd

FORMATO_FECHA = "%d/%m/%Y %H:%M:%S"
DIAS_SEMANA = ["lunes", "martes", "miercoles", "jueves", "viernes", "sabado", "domingo"]


def normalizar(texto: str) -> str:
    texto = unicodedata.normalize("NFKD", texto or "")
    texto = "".join(c for c in texto if not unicodedata.combining(c)).lower()
    return re.sub(r"\s+", " ", re.sub(r"[^\w/ ]", " ", texto)).strip()


@dataclass(frozen=True)
class Opcion:
    clave: str  # nombre interno
    titulo: str  # como se ve en la app
    permiso: str  # palabra de perfiles.py ("ve") que hace falta
    frases: tuple[str, ...]  # formas de pedirla (ya normalizadas)


# Edu, 7/12/2026: la información de trazabilidad (A Registrar, Archivados, Lo grabado) solo la ven las farmacéuticas
# en su sesión: permiso "farmaceuticas" (app.py lo da solo a ese perfil). Los atajos que abren la sección no cambian.
# El orden importa: primero las frases más largas (para que "pedido de reposición" no caiga en otra).
OPCIONES = [
    Opcion("novedades", "📰 Novedades", "", ("novedades", "novedad", "resumen", "que hay de nuevo")),
    Opcion("a_registrar", "📝 A Registrar", "farmaceuticas", ("a registrar", "para registrar", "sin registrar",
                                                           "pendientes de registrar")),
    Opcion("archivados", "📦 Archivados", "farmaceuticas", ("archivados", "archivado", "revisados")),
    Opcion("lo_grabado", "📄 Lo grabado", "farmaceuticas", ("lo grabado", "lo que grabe", "grabados",
                                                           "trazabilidad", "control de trazabilidad")),
    Opcion("reposicion", "📦 Pedido de reposición", "bandeja", ("pedido de reposicion", "pedidos de reposicion",
                                                               "reposicion", "reposiciones")),
    Opcion("faltantes", "🚫 Faltantes", "bandeja", ("faltantes", "faltante", "diferencia de stock",
                                                    "reporte de stock", "stock faltante")),
    Opcion("haberes", "💰 Diferencias en haberes", "bandeja", ("haberes", "horas extras", "hs extras")),
    Opcion("zafiro", "🧾 Datos clientes Zafiro", "bandeja", ("datos clientes zafiro", "datos clientes",
                                                             "clientes zafiro")),
    Opcion("bandeja", "📬 Bandeja", "bandeja", ("bandeja", "urgentes", "reportes nuevos")),
    Opcion("mis_reportes", "📢 Reportes a Germán", "reportes", ("reportes a german", "reportes", "reporte",
                                                               "mis reportes", "lo que mande")),
    Opcion("impresos", "🖨️ Carteles impresos", "precios", ("carteles impresos", "carteles", "impresos")),
    Opcion("precios_faltan", "📋 Precios que faltan", "precios", ("precios que faltan", "sin precio",
                                                                   "precios faltantes")),
    Opcion("validar", "✅ Validar", "validar", ("validar", "para validar", "borradores")),
    Opcion("notas", "📝 Notas", "validar", ("notas", "observaciones")),
]
POR_CLAVE = {o.clave: o for o in OPCIONES}

# Palabras que anuncian un pedido (si la frase no trae un título, no es un pedido: sigue la búsqueda de siempre).
_FRASES = sorted(((f, o) for o in OPCIONES for f in o.frases), key=lambda par: -len(par[0]))


@dataclass
class Pedido:
    opcion: Opcion
    desde: date
    hasta: date  # incluido
    periodo: str  # "hoy", "ayer", "el lunes 30/11", "esta semana", "del 1/12 al 5/12"
    dia_pedido: bool  # True si la persona nombró un día (si no, se toma hoy)


def _periodo(texto: str, hoy: date) -> tuple[date, date, str, bool]:
    t = f" {texto} "
    if " anteayer " in t or " antes de ayer " in t:
        d = hoy - timedelta(days=2)
        return d, d, "anteayer", True
    if " ayer " in t:
        d = hoy - timedelta(days=1)
        return d, d, "ayer", True
    if " semana pasada " in t:
        lunes = hoy - timedelta(days=hoy.weekday() + 7)
        return lunes, lunes + timedelta(days=6), "la semana pasada", True
    if " semana " in t:
        return hoy - timedelta(days=hoy.weekday()), hoy, "esta semana", True
    if " mes " in t:
        return hoy.replace(day=1), hoy, "este mes", True
    fechas = re.findall(r"\b(\d{1,2})/(\d{1,2})(?:/(\d{2,4}))?\b", texto)
    dias = []
    for d, m, a in fechas:
        anio = int(a) + (2000 if a and len(a) == 2 else 0) if a else hoy.year
        try:
            dia = date(anio, int(m), int(d))
        except ValueError:
            continue
        if not a and dia > hoy:  # "25/12" en enero es del año pasado
            dia = dia.replace(year=anio - 1)
        dias.append(dia)
    if len(dias) >= 2:
        a, b = sorted(dias[:2])
        return a, b, f"del {a:%d/%m} al {b:%d/%m}", True
    if dias:
        return dias[0], dias[0], f"el {dias[0]:%d/%m}", True
    for i, nombre in enumerate(DIAS_SEMANA):
        if f" {nombre} " in t:
            atras = (hoy.weekday() - i) % 7 or 7  # "el lunes" = el último lunes que pasó
            if " hoy " in t or atras == 0:
                atras = 0
            d = hoy - timedelta(days=atras)
            return d, d, f"el {nombre} {d:%d/%m}".replace("miercoles", "miércoles").replace("sabado", "sábado"), True
    return hoy, hoy, "hoy", " hoy " in t


def entender(texto: str, hoy: date) -> Pedido | None:
    """El pedido que hay en la frase, o None si no nombra ninguna opción (entonces es una búsqueda común)."""
    t = normalizar(texto)
    if not t or len(t.split()) > 9:  # una frase larga es una pregunta, no un pedido de informe
        return None
    for frase, opcion in _FRASES:
        if re.search(rf"\b{re.escape(frase)}\b", t):
            resto = re.sub(rf"\b{re.escape(frase)}\b", " ", t)
            # Si sobra algo que no es un día ni palabras de relleno, es una búsqueda (por ej. "faltante ibuprofeno").
            sobra = [p for p in resto.split() if p not in _RELLENO and not re.fullmatch(r"[\d/]+", p)]
            if sobra:
                return None
            desde, hasta, periodo, dia_pedido = _periodo(t, hoy)
            return Pedido(opcion, desde, hasta, periodo, dia_pedido)
    return None


_RELLENO = set(("de del la las los el lo un una que hay hoy ayer anteayer antes esta este semana pasada mes "
                "ver stock dame pasame mostrame quiero informe reporte y en para al a mi mis " + " ".join(DIAS_SEMANA)
                ).split())


def puede(opcion: Opcion, ve) -> bool:
    """Si el perfil ve esa opción. `ve` es la función ve() de app.py (o un set de palabras)."""
    if not opcion.permiso:
        return True
    return ve(opcion.permiso) if callable(ve) else opcion.permiso in ve


def opciones_del_perfil(ve) -> list[Opcion]:
    return [o for o in OPCIONES if puede(o, ve)]


def en_periodo(df: pd.DataFrame, columna: str, desde: date, hasta: date) -> pd.DataFrame:
    """Las filas cuya fecha (texto dd/mm/aaaa hh:mm:ss) cae entre desde y hasta (incluidos)."""
    if df is None or df.empty or columna not in df.columns:
        return df.iloc[0:0] if df is not None else pd.DataFrame()
    fechas = pd.to_datetime(df[columna].astype(str), format=FORMATO_FECHA, errors="coerce")
    if fechas.isna().all():  # algunas pestañas guardan sin segundos
        fechas = pd.to_datetime(df[columna].astype(str), dayfirst=True, errors="coerce")
    dias = fechas.dt.date
    return df[(dias >= desde) & (dias <= hasta)]


def hoy_argentina() -> date:
    try:
        from zoneinfo import ZoneInfo

        return datetime.now(ZoneInfo("America/Argentina/Buenos_Aires")).date()
    except Exception:  # noqa: BLE001
        return date.today()


# ---------------------------------------------------------------------------------------------------------------
# Los informes. Cada uno recibe las tablas de la planilla que necesita y devuelve un Informe para dibujar.

@dataclass
class Informe:
    titulo: str  # el cartel grande: "📝 A Registrar de ayer: 12"
    detalle: str = ""  # la línea chica del cartel
    lineas: list[str] | None = None  # lista corta debajo
    tabla: pd.DataFrame | None = None  # para bajar en Excel
    hay: bool = True  # False = el cartel sale en gris ("no hay")
    opciones: list[str] | None = None  # en Novedades: la opción de cada renglón (para los accesos del tablero)


# Qué tablas necesita cada opción (app.py las lee de la planilla solo si hacen falta).
TABLAS = {
    "a_registrar": ("registros",), "archivados": ("archivados",), "lo_grabado": ("registros", "archivados"),
    "reposicion": ("pedidos",), "faltantes": ("pedidos",), "haberes": ("pedidos",), "zafiro": ("pedidos",),
    "bandeja": ("pedidos",), "mis_reportes": ("pedidos",), "impresos": ("impresos",), "precios_faltan": (),
    "validar": ("borradores",), "notas": ("notas",),
}
TIPO_DE = {"faltantes": "🚫 Faltante", "reposicion": "📦 Pedido de reposición",
           "haberes": "💰 Reclamo diferencias en haberes/hs extras", "zafiro": "🧾 Datos clientes Zafiro"}
ESTADOS = {"nuevo": "🆕 Nuevo", "visto": "👀 Visto", "en proceso": "🔧 En proceso", "procesado": "✅ Procesado",
           "finalizado": "🏁 Finalizado"}
TOPE_LINEAS = 15


def tablas_para(pedido: Pedido, ve) -> set[str]:
    if pedido.opcion.clave != "novedades":
        return set(TABLAS.get(pedido.opcion.clave, ()))
    return {t for o in opciones_del_perfil(ve) for t in TABLAS.get(o.clave, ())}


def _cuando(p: Pedido) -> str:
    return p.periodo


def _vacia(df) -> bool:
    return df is None or df.empty


def _contar_por(df: pd.DataFrame, columna: str) -> list[str]:
    if _vacia(df) or columna not in df.columns:
        return []
    cuenta = df[columna].astype(str).replace("", "(sin nombre)").value_counts()
    return [f"**{quien}**: {n}" for quien, n in cuenta.items()]


def _por_dia(df: pd.DataFrame, columna: str) -> list[str]:
    fechas = pd.to_datetime(df[columna].astype(str), format=FORMATO_FECHA, errors="coerce").dt.date
    cuenta = fechas.value_counts().sort_index()
    return [f"**{d:%d/%m}** ({DIAS_SEMANA[d.weekday()][:3].replace('mie', 'mié').replace('sab', 'sáb')}): {n}"
            for d, n in cuenta.items() if pd.notna(d)]


def _de_personas(df: pd.DataFrame, columna: str, personas) -> pd.DataFrame:
    if _vacia(df) or not personas or columna not in df.columns:
        return df
    nombres = {normalizar(p) for p in personas}
    return df[df[columna].astype(str).map(lambda n: normalizar(n.split(" (")[0]) in nombres)]


def informe(p: Pedido, datos: dict, personas=None, ve=None) -> Informe:
    """El informe de la frase. `personas`: los nombres del perfil (para Reportes a Germán y Lo grabado)."""
    f = globals().get("_i_" + p.opcion.clave)
    if f is None:
        return Informe(f"{p.opcion.titulo}", "Esta opción se ve abajo, en su sección.", hay=False)
    return f(p, datos, personas, ve)


def _i_a_registrar(p, datos, personas, ve):
    df = datos.get("registros")
    pend = df[df["revisado_por"].astype(str) == ""] if not _vacia(df) else df
    if p.dia_pedido:
        pend = en_periodo(pend, "fecha_registro", p.desde, p.hasta)
        titulo = f"📝 A Registrar de {_cuando(p)}: {len(pend)}"
    else:
        titulo = f"📝 Faltan registrar: {len(pend)}"
    if _vacia(pend):
        return Informe(titulo, "No hay nada pendiente. 👏", hay=False)
    return Informe(titulo, "Por día en que se cargaron. Se registran en Control de trazabilidad → 📝 A Registrar.",
                   _por_dia(pend, "fecha_registro"), pend)


def _i_archivados(p, datos, personas, ve):
    df = en_periodo(datos.get("archivados"), "revisado_el", p.desde, p.hasta)
    titulo = f"📦 Archivados de {_cuando(p)}: {0 if _vacia(df) else len(df)}"
    if _vacia(df):
        return Informe(titulo, "Ninguna farmacéutica archivó registros en ese período.", hay=False)
    return Informe(titulo, "Quién los revisó:", _contar_por(df, "revisado_por"), df)


def _i_lo_grabado(p, datos, personas, ve):
    partes = [d for d in (datos.get("registros"), datos.get("archivados")) if not _vacia(d)]
    df = pd.concat(partes, ignore_index=True) if partes else pd.DataFrame(columns=["fecha_registro", "usuario"])
    df = _de_personas(en_periodo(df, "fecha_registro", p.desde, p.hasta), "usuario", personas)
    titulo = f"📄 Trazabilidad grabada {_cuando(p)}: {len(df)}"
    if _vacia(df):
        return Informe(titulo, "No se grabó ningún envase en ese período.", hay=False)
    return Informe(titulo, "Quién lo grabó:", _contar_por(df, "usuario"), df)


def _lineas_de_pedidos(df: pd.DataFrame) -> list[str]:
    salida = []
    for r in df.tail(TOPE_LINEAS).iloc[::-1].itertuples():
        urg = "🚨 " if str(getattr(r, "urgente", "")).strip().lower() == "si" else ""
        msj = str(r.mensaje or "").replace("\n", " ")
        msj = msj[:90] + ("…" if len(msj) > 90 else "")
        salida.append(f"{urg}**{str(r.fecha)[:5]}** · {r.usuario} · {ESTADOS.get(str(r.estado), r.estado)} · {msj}")
    return salida


def _sin_archivar(df):
    return df[df["archivado_el"].astype(str) == ""] if "archivado_el" in df.columns else df


def _i_tipo(p, datos, personas, ve):
    df = datos.get("pedidos")
    if _vacia(df):
        df = pd.DataFrame(columns=["fecha", "tipo", "usuario", "estado", "mensaje"])
    df = df[df["tipo"].astype(str) == TIPO_DE[p.opcion.clave]]
    df = en_periodo(df, "fecha", p.desde, p.hasta)
    titulo = f"{p.opcion.titulo} de {_cuando(p)}: {len(df)}"
    if _vacia(df):
        return Informe(titulo, "No llegó ninguno en ese período.", hay=False)
    estados = df["estado"].astype(str).map(lambda e: ESTADOS.get(e, e)).value_counts()
    return Informe(titulo, " · ".join(f"{e}: {n}" for e, n in estados.items()), _lineas_de_pedidos(df), df)


_i_faltantes = _i_reposicion = _i_haberes = _i_zafiro = _i_tipo


def _i_bandeja(p, datos, personas, ve):
    df = datos.get("pedidos")
    if _vacia(df):
        return Informe("📬 Bandeja vacía", "No hay reportes.", hay=False)
    df = _sin_archivar(df)
    if p.dia_pedido:
        df = en_periodo(df, "fecha", p.desde, p.hasta)
        titulo = f"📬 Reportes de {_cuando(p)}: {len(df)}"
    else:
        df = df[df["estado"].astype(str) != "finalizado"]
        titulo = f"📬 Bandeja: {len(df)} sin finalizar"
    if _vacia(df):
        return Informe(titulo, "No hay reportes en ese período.", hay=False)
    nuevos = int((df["estado"].astype(str) == "nuevo").sum())
    urgentes = int((df.get("urgente", pd.Series(dtype=str)).astype(str).str.lower() == "si").sum())
    tipos = df["tipo"].astype(str).value_counts()
    detalle = f"🆕 Nuevos: {nuevos} · 🚨 Urgentes: {urgentes} · " + " · ".join(f"{t}: {n}" for t, n in tipos.items())
    return Informe(titulo, detalle, _lineas_de_pedidos(df), df)


def _i_mis_reportes(p, datos, personas, ve):
    df = datos.get("pedidos")
    if _vacia(df):
        df = pd.DataFrame(columns=["fecha", "tipo", "usuario", "estado", "mensaje"])
    df = _de_personas(df, "usuario", personas)
    if p.dia_pedido:
        df = en_periodo(df, "fecha", p.desde, p.hasta)
        titulo = f"📢 Reportes a Germán de {_cuando(p)}: {len(df)}"
    else:
        df = _sin_archivar(df)
        df = df[df["estado"].astype(str) != "finalizado"]
        titulo = f"📢 Reportes a Germán sin terminar: {len(df)}"
    if _vacia(df):
        return Informe(titulo, "No hay reportes en ese período.", hay=False)
    estados = df["estado"].astype(str).map(lambda e: ESTADOS.get(e, e)).value_counts()
    return Informe(titulo, " · ".join(f"{e}: {n}" for e, n in estados.items()), _lineas_de_pedidos(df), df)


def _i_impresos(p, datos, personas, ve):
    df = en_periodo(datos.get("impresos"), "fecha", p.desde, p.hasta)
    if _vacia(df):
        return Informe(f"🖨️ Carteles impresos {_cuando(p)}: 0", "No se imprimió ningún cartel.", hay=False)
    cant = pd.to_numeric(df["cantidad"], errors="coerce").fillna(1)
    titulo = f"🖨️ Carteles impresos {_cuando(p)}: {int(cant.sum())}"
    if "usuario" in df.columns:
        por = cant.groupby(df["usuario"].astype(str).replace("", "(sin nombre)")).sum().sort_values(ascending=False)
        lineas = [f"**{u}**: {int(n)}" for u, n in por.items()]
    else:
        lineas = []
    return Informe(titulo, f"{df['codigo'].nunique()} artículos distintos. Quién los imprimió:", lineas, df)


def _i_validar(p, datos, personas, ve):
    df = datos.get("borradores")
    if _vacia(df):
        return Informe("✅ Validar: 0 esperando", "No hay precios para validar.", hay=False)
    esperan = df[df["estado"].astype(str).isin(["borrador", "temporal"])]
    titulo = f"✅ Validar: {len(esperan)} esperando"
    if _vacia(esperan):
        return Informe(titulo, "No hay precios para validar. 👏", hay=False)
    lineas = [f"**{str(r.fecha)[:5]}** · {r.propuso} · {r.producto} · ${r.precio}"
              for r in esperan.tail(TOPE_LINEAS).iloc[::-1].itertuples()]
    return Informe(titulo, "Se validan en ✅ Validar (Control de trazabilidad).", lineas, esperan)


def _i_notas(p, datos, personas, ve):
    df = datos.get("notas")
    if p.dia_pedido:
        df = en_periodo(df, "fecha", p.desde, p.hasta)
    n = 0 if _vacia(df) else len(df)
    titulo = f"📝 Notas para Omar{' de ' + _cuando(p) if p.dia_pedido else ''}: {n}"
    if not n:
        return Informe(titulo, "No hay notas.", hay=False)
    lineas = [f"**{str(r.fecha)[:5]}** · {r.usuario} · {str(r.nota)[:90]}" for r in df.head(TOPE_LINEAS).itertuples()]
    return Informe(titulo, "", lineas, df)


def _i_novedades(p, datos, personas, ve):
    """Un resumen con lo del perfil: un renglón por opción (el título de cada informe)."""
    lineas, claves = [], []
    for o in opciones_del_perfil(ve if ve is not None else set()):
        if o.clave in ("novedades", "precios_faltan"):
            continue
        if o.clave in TIPO_DE and not puede(POR_CLAVE["bandeja"], ve):
            continue
        sub = Pedido(o, p.desde, p.hasta, p.periodo, True if o.clave not in ("a_registrar", "validar", "bandeja")
                     else p.dia_pedido)
        try:
            i = informe(sub, datos, personas, ve)
        except Exception:  # noqa: BLE001 - una tabla rota no tapa el resto
            continue
        lineas.append(("" if i.hay else "▫️ ") + i.titulo)
        claves.append(o.clave)
    return Informe(f"📰 Novedades de {_cuando(p)}", "Escribí cualquiera de estos títulos para ver el detalle.",
                   lineas, None, opciones=claves)


# ---------------------------------------------------------------------------------------------------------------
# Atajos a cada botón (Edu, 7/12/2026: "que el Asistente trabaje con cada botón de todas las opciones").
# Se escribe el nombre del botón y el Asistente abre esa opción ya elegida. Guardar, archivar, imprimir o
# mandar lo sigue tocando la persona: el atajo solo lleva hasta ahí.

TAB_TRAZ = "tab_trazabilidad"  # key de las pestañas de Control de trazabilidad
TAB_PEDIDA = TAB_TRAZ + "_pedida"  # la pestaña que pidió el atajo (app.py la elige al dibujarlas)


@dataclass(frozen=True)
class Atajo:
    clave: str
    titulo: str  # "🏷️ Gestión de Precios → 2️⃣ 2x1"
    permiso: str  # palabra de perfiles.py
    frases: tuple[str, ...]
    seccion: str  # "modo_trazabilidad", "modo_precios", "modo_german" o "modo_entrada" ("" = no abre una sección)
    estado: tuple = ()  # (clave de session_state, valor) que se ponen antes de abrir
    con_verbo: bool = False  # True: solo si la frase trae "mandar", "hacer", "cargar"... (si no, es un informe)
    link: str = ""  # para lo que abre otra página (Equipo TI)


_REP = "📢📬 Reportes a Germán ROC → "
_PRE = "🏷️ Gestión de Precios → "
_TRA = "💊 Control de trazabilidad → "
ATAJOS = [
    # Reportes a Germán: "mandar faltante" abre el reporte con el tipo ya elegido.
    Atajo("rep_faltante", _REP + "🚫 Faltante", "reportes", ("faltante", "faltantes", "falta stock",
          "diferencia de stock"), "modo_german", (("pedido_tipo", "🚫 Faltante"),), True),
    Atajo("rep_reposicion", _REP + "📦 Pedido de reposición", "reportes", ("pedido de reposicion", "reposicion"),
          "modo_german", (("pedido_tipo", "📦 Pedido de reposición"),), True),
    Atajo("rep_sugerencia", _REP + "💡 Sugerencia", "reportes", ("sugerencia",), "modo_german",
          (("pedido_tipo", "💡 Sugerencia"),), True),
    Atajo("rep_incidencia", _REP + "🧴 Pedido reposición insumos", "reportes", ("insumos", "reposicion de insumos", "incidencia"), "modo_german",
          (("pedido_tipo", "🧴 Pedido reposición insumos"),), True),
    Atajo("rep_haberes", _REP + "💰 Reclamo diferencias en haberes/hs extras", "reportes",
          ("reclamo diferencias en haberes", "reclamo de haberes", "haberes", "horas extras", "hs extras"),
          "modo_german", (("pedido_tipo", "💰 Reclamo diferencias en haberes/hs extras"),), True),
    Atajo("rep_zafiro", _REP + "🧾 Datos clientes Zafiro", "reportes", ("datos clientes zafiro", "datos clientes"),
          "modo_german", (("pedido_tipo", "🧾 Datos clientes Zafiro"),), True),
    Atajo("rep_otro", _REP + "📝 Otro", "reportes", ("otro reporte",), "modo_german", (("pedido_tipo", "📝 Otro"),)),
    Atajo("rep_hacer", _REP + "📢 Hacer un reporte", "reportes", ("hacer un reporte", "reporte a german",
          "reportes a german", "reportes a german roc", "reportar a german", "mandar a german"), "modo_german"),
    Atajo("rep_bandeja", _REP + "Bandeja de Germán", "bandeja", ("bandeja de german", "bandeja"), "modo_german",
          (("abrir_bandeja", True),), True),
    # Gestión de Precios: cada botón del menú ¿Qué querés hacer?
    Atajo("pre_menu", "🏷️ Gestión de Precios", "precios", ("gestion de precios", "precios"), "modo_precios",
          (("herramienta_precios", None),)),
    Atajo("pre_escanear", _PRE + "📟 Escanear y armar carteles", "precios", ("escanear y armar carteles",
          "armar carteles", "escanear", "hacer carteles", "carteles"), "modo_precios",
          (("herramienta_precios", "escanear"),)),
    Atajo("pre_mes", _PRE + "🛍️ Ofertas Perfu/Salón", "precios", ("ofertas perfu salon", "ofertas perfu",
          "perfu salon", "ofertas salon", "perfu"), "modo_precios", (("herramienta_precios", "mes"),)),
    Atajo("pre_prov", _PRE + "💄💅 Ofertas Proveedores/Laboratorio", "precios", (
          "ofertas proveedores laboratorio", "ofertas proveedores", "ofertas laboratorio", "ofertas de laboratorio",
          "proveedores"), "modo_precios", (("herramienta_precios", "prov"),)),
    Atajo("pre_2x1", _PRE + "2️⃣ 2x1", "precios", ("2x1", "2 x 1", "dos por uno"), "modo_precios",
          (("herramienta_precios", "dosx1"),)),
    Atajo("pre_faltan", _PRE + "📋 Precios que faltan", "precios", ("precios que faltan",), "modo_precios",
          (("herramienta_precios", "faltan"),), True),
    Atajo("pre_retirar", _PRE + "⚠️ Carteles a retirar", "precios", ("carteles a retirar", "retirar carteles",
          "carteles vencidos", "a retirar"), "modo_precios", (("herramienta_precios", "retirar"),)),
    Atajo("pre_notas", _PRE + "📝 Notas para Omar", "precios", ("notas para omar", "nota para omar"),
          "modo_precios", (("herramienta_precios", "notas"),)),
    Atajo("pre_imprimir", _PRE + "❓ Cómo imprimir", "precios", ("como imprimir", "como se imprime"), "modo_precios",
          (("herramienta_precios", "imprimir"),)),
    # Control de trazabilidad: cada pestaña.
    Atajo("tra_leer", _TRA + "📷 Leer fotos", "trazabilidad", ("leer fotos", "cargar fotos", "subir fotos",
          "cargar trazabilidad", "control de trazabilidad", "trazabilidad", "leer datamatrix"), "modo_trazabilidad",
          ((TAB_PEDIDA, "📷 Leer fotos"),)),
    Atajo("tra_grabado", _TRA + "📄 Lo grabado", "trazabilidad", ("lo grabado", "lo que grabe"), "modo_trazabilidad",
          ((TAB_PEDIDA, "📄 Lo grabado"),), True),
    Atajo("tra_registrar", _TRA + "📝 A Registrar", "registros", ("a registrar",), "modo_trazabilidad",
          ((TAB_PEDIDA, "📝 A Registrar"),), True),
    Atajo("tra_archivados", _TRA + "📦 Archivados", "registros", ("archivados",), "modo_trazabilidad",
          ((TAB_PEDIDA, "📦 Archivados"),), True),
    Atajo("tra_validar", "📥 Bandeja de entrada → ✅ Validar", "validar", ("validar", "bandeja de entrada"),
          "modo_entrada", (), True),
    # Equipo TI: abre la página de tickets.
    Atajo("ti", "🛠️ Reportar incidencia a Equipo TI", "", ("reportar incidencia a equipo ti", "equipo ti",
          "soporte ti", "area ti", "ticket ti", "sistemas"), "", link="https://area-t-i-tickets.vercel.app/"),
]

# Palabras que dicen "quiero ir a hacerlo" (y no "quiero ver el informe").
VERBOS = set(("abrir abri abrime ir ir a vamos mandar manda mandale enviar envia reportar reporta cargar carga "
              "cargo hacer hace armar arma nuevo nueva quiero tengo pasar pasa entrar entra registrar "
              "imprimir anotar").split())
_FRASES_ATAJO = sorted(((f, a) for a in ATAJOS for f in a.frases), key=lambda par: -len(par[0]))
_RELLENO_ATAJO = _RELLENO | VERBOS | {"boton", "opcion", "seccion", "menu", "pantalla", "la", "por", "favor", "x1"}


def atajo(texto: str) -> Atajo | None:
    """El botón que nombra la frase ("mandar faltante", "2x1", "carteles a retirar"), o None."""
    t = normalizar(texto)
    if not t or len(t.split()) > 8:
        return None
    if re.search(r"\b(ayer|hoy|anteayer|semana|mes|\d{1,2}/\d{1,2})\b", t):
        return None  # "a registrar de ayer" es un informe
    for frase, a in _FRASES_ATAJO:
        if not re.search(rf"(?<!\w){re.escape(frase)}(?!\w)", t):
            continue
        resto = re.sub(rf"(?<!\w){re.escape(frase)}(?!\w)", " ", t)
        if a.con_verbo and not set(resto.split()) & VERBOS:
            continue
        if any(p not in _RELLENO_ATAJO for p in resto.split()):
            continue  # "carteles de ibuprofeno" es una búsqueda
        return a
    return None


def atajos_del_perfil(ve) -> list[Atajo]:
    return [a for a in ATAJOS if puede(a, ve)]


def texto_de_ayuda(ve) -> str:
    """Lo que se le puede pedir al Asistente con este perfil (va detrás de un ❓)."""
    informes = ", ".join(f'"{o.frases[0]}"' for o in opciones_del_perfil(ve))
    botones = ", ".join(f'"{"abrir " if a.con_verbo else ""}{a.frases[0]}"' for a in atajos_del_perfil(ve))
    ejemplo = next((o.frases[0] for o in opciones_del_perfil(ve) if o.clave != "novedades"), "novedades")
    return ("**Pedile al Asistente con una frase:**\n\n"
            f"📊 **Informes**: {informes}. Sumale el día: hoy, ayer, el lunes, 5/12 o esta semana "
            f"(por ejemplo \"{ejemplo} de ayer\").\n\n"
            f"👉 **Abrir un botón**: {botones}. "
            "Guardar, imprimir o mandar lo seguís tocando vos.")
