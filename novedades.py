"""🔔 Campanitas de novedades en el ☰ Menú (pedido de Edu, 26/12/2026).

Una campanita al lado de una opción del menú avisa que hay algo nuevo ahí. Se apaga para esa persona cuando abre la sección
(queda anotado en su sesión). Cada uno ve solo las campanitas de las secciones que ya puede ver.

Para no sumar llamadas a Google en cada toque, lo que viene de la planilla se lee a lo sumo una vez por minuto para toda la
app (st.cache_data con ttl) y devuelve solo textos simples (ids), nunca objetos propios.
"""

from __future__ import annotations

import streamlit as st

from lector import registro

CAMPANITA = "🔔"
SEGUNDOS = 60


@st.cache_data(ttl=SEGUNDOS, show_spinner=False)
def _pedidos_nuevos() -> tuple[str, ...]:
    """Reportes a Germán que nadie tocó todavía (estado "nuevo", sin archivar)."""
    try:
        df = registro.leer_pedidos()
    except Exception:
        return ()
    nuevos = df[(df["estado"] == registro.NUEVO) & (df["archivado_el"] == "")]
    return tuple(nuevos["id"])


@st.cache_data(ttl=SEGUNDOS, show_spinner=False)
def _borradores_pendientes() -> tuple[str, ...]:
    """Precios cargados por el equipo que Omar todavía no validó."""
    try:
        df = registro.leer_borradores()
    except Exception:
        return ()
    pendientes = df[df["estado"].isin([registro.BORRADOR, registro.TEMPORAL])]
    return tuple(pendientes["id"])


def cambios_de_precio_hoy() -> tuple[str, ...]:
    """Precios cargados o corregidos hoy en la app (se lee con la misma caché de 1 minuto de quien_cambio)."""
    try:
        import quien_cambio

        hoy = quien_cambio.filtrar(quien_cambio._leer(), "hoy", registro.ahora())
    except Exception:
        return ()
    return tuple(f"cambio:{f.fecha}|{f.codigo}|{f.nuevo}" for f in hoy.itertuples())


def zafiro_cargado_hoy() -> tuple[str, ...]:
    """Reporte de cambios de precio de Zafiro cargado hoy (Edu, 26/12/2026)."""
    try:
        from lector import zafiro

        hoy = registro.ahora().date().isoformat()
        return tuple(f"zafiro:{c['carga']}" for c in zafiro.cargas() if c["carga"] == hoy)
    except Exception:
        return ()


def cruce_de_precios(hoy) -> tuple[str, ...]:
    """Un solo aviso por carga de precios de Zafiro cruzada con las ofertas (Edu, 30/12/2026): dura la semana del cruce."""
    try:
        from lector import zafiro

        f = zafiro.cruce_vigente(hoy)
        return (f"cruce:{f.isoformat()}",) if f else ()
    except Exception:
        return ()


def ofertas_del_dia(ofertas, hoy) -> tuple[str, ...]:
    """Ofertas que empiezan hoy o terminan hoy (sin llamadas a Google: salen de los Excel ya cargados)."""
    ids = []
    for o in ofertas:
        if o.desde == hoy:
            ids.append(f"empieza:{o.id}")
        elif o.hasta == hoy:
            ids.append(f"termina:{o.id}")
    return tuple(ids)


def avisos(secciones: list[str], es_german: bool, ofertas, hoy) -> dict[str, tuple[str, ...]]:
    """Qué hay de nuevo en cada sección del menú que la persona ve. Solo se lee lo que esa persona puede ver."""
    novedades: dict[str, tuple[str, ...]] = {}
    if "modo_german" in secciones and es_german:
        novedades["modo_german"] = _pedidos_nuevos()
    if "modo_entrada" in secciones:
        novedades["modo_entrada"] = _borradores_pendientes()
    if "modo_tablero" in secciones:  # la Experiencia de clientes va dentro del Tablero (Edu, 27/12/2026); opiniones de 1 o 2 estrellas (Edu, 27/12/2026); sin datos del cliente en el aviso
        try:
            import experiencia

            novedades["modo_tablero"] = experiencia.bajas_recientes()
        except Exception:
            pass
    if "modo_marcaje" in secciones:  # aviso si pasó la hora de salida y no marcó (Edu, 27/12/2026)
        try:
            import marcaje
            from lector import turnos

            ahora = marcaje.ahora_ar()
            if marcaje.aviso_salida(marcaje.leer_marcas(), "Omar", ahora, turnos.turnos("Omar")):
                novedades["modo_marcaje"] = (f"salida:{ahora.strftime('%Y-%m-%d')}",)
        except Exception:
            pass
    if "modo_precios" not in secciones:  # Edu, 30/12/2026: el equipo sin Precios igual se entera (solo texto, sin enlace)
        novedades["aviso_precios"] = cruce_de_precios(hoy)
    if "modo_precios" in secciones:
        novedades["modo_precios"] = cruce_de_precios(hoy) + ofertas_del_dia(ofertas, hoy) + cambios_de_precio_hoy() + zafiro_cargado_hoy()
    return {clave: ids for clave, ids in novedades.items() if ids}


def _vistas() -> dict[str, set]:
    return st.session_state.setdefault("_campanitas_vistas", {})


def _actuales() -> dict[str, tuple[str, ...]]:
    return st.session_state.setdefault("_campanitas_actuales", {})


def guardar(novedades: dict[str, tuple[str, ...]]) -> None:
    """Deja anotado lo que hay ahora, para apagar la campanita cuando la persona abre la sección."""
    st.session_state["_campanitas_actuales"] = dict(novedades)


def sin_ver(clave: str) -> int:
    """Cuántas novedades de esa sección esta persona todavía no vio."""
    return len(set(_actuales().get(clave, ())) - _vistas().get(clave, set()))


def marcar_visto(clave: str | None) -> None:
    """La persona abrió la sección: se apaga su campanita."""
    if clave:
        _vistas()[clave] = _vistas().get(clave, set()) | set(_actuales().get(clave, ()))


def con_campanita(nombre: str, clave: str, con_numero: bool = True) -> str:
    """El rótulo del menú con la campanita (y la cantidad) si hay novedades sin ver."""
    n = sin_ver(clave)
    if not n:
        return nombre
    return f"{nombre} {CAMPANITA} {n}" if con_numero else f"{nombre} {CAMPANITA}"


def texto_aviso_precios(hoy) -> str:
    """"🔔 Cambiaron los precios · 29/12" para quien no tiene Gestión de Precios; vacío si no hay o ya lo vio."""
    if not sin_ver("aviso_precios"):
        return ""
    ids = _actuales().get("aviso_precios", ())
    fecha = ids[0].split(":", 1)[1] if ids else ""
    try:
        from datetime import date

        d = date.fromisoformat(fecha)
        return f"{CAMPANITA} Cambiaron precios de ofertas · {d:%d/%m}. Hay carteles nuevos para imprimir."
    except ValueError:
        return f"{CAMPANITA} Cambiaron precios de ofertas."
