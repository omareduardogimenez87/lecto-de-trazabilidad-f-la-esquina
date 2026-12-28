"""Resumen del día al marcar la salida (Edu, 27/12/2026). Solo perfil Omar (prueba).

1) "¿En qué sectores trabajaste hoy?": se tilda todo junto y se guarda UNA vez; se puede saltear y completar después.
2) Resumen automático con lo que la app YA registra por persona (nada estimado):
   - horas trabajadas (marcaje.py)
   - carteles impresos (pestaña Impresos), códigos escaneados y búsquedas (pestaña Uso)
   - reportes enviados a Germán (Pedidos Germán) y trazabilidades cargadas (Registros)
   NO se cuentan: ventas, atenciones, pasos caminados (no hay dato por persona) ni cambios de precio (la carga de Zafiro
los anota de a cientos a nombre de quien la sube y confundiría) (los pasos los anota Omar a mano, opcional).
3) Vista por mes: horas, días por sector y totales, con Excel.
La ubicación NO se sigue durante el día.
"""
from __future__ import annotations

import datetime as dt
from pathlib import Path

import marcaje

SECTORES = ["Mostrador", "Caja", "Depósito", "Góndolas", "Venta web", "Otro"]
PESTANA = "Sectores del día"
COLUMNAS = ["dia", "usuario", "sectores", "principal", "pasos", "guardado_el"]
ARCHIVO_LOCAL = Path(__file__).parent / "registros" / "sectores_dia.csv"
FORMATO = "%d/%m/%Y %H:%M:%S"


def leer() -> list[dict]:
    return marcaje._leer_tabla(PESTANA, COLUMNAS, ARCHIVO_LOCAL)


def vigentes(filas: list[dict], usuario: str) -> dict[str, dict]:
    """Por día, el último guardado (completar de nuevo pisa al anterior)."""
    return {f["dia"]: f for f in filas if f["usuario"] == usuario}


def guardar(usuario: str, dia: str, sectores: list[str], principal: str, pasos, ahora: dt.datetime) -> dict | None:
    """Guarda el cierre del día. Sin sectores válidos no se guarda. Todo junto, una sola vez."""
    sectores = [s for s in SECTORES if s in (sectores or [])]
    if not sectores or usuario not in marcaje.USUARIOS_PRUEBA:
        return None
    try:
        dt.date.fromisoformat(dia)
    except ValueError:
        return None
    if principal not in sectores:
        principal = sectores[0] if len(sectores) == 1 else ""
    try:
        pasos = str(max(0, min(200000, int(pasos)))) if str(pasos or "").strip() else ""
    except (TypeError, ValueError):
        pasos = ""
    fila = {"dia": dia, "usuario": usuario, "sectores": ", ".join(sectores), "principal": principal, "pasos": pasos,
            "guardado_el": ahora.strftime(FORMATO)}
    marcaje._agregar_fila(PESTANA, COLUMNAS, ARCHIVO_LOCAL, fila)
    return fila


def dias_sin_cerrar(registros: list[dict], cerrados: dict, usuario: str, ahora: dt.datetime, dias: int = 7) -> list[str]:
    """Días (más nuevo primero) con alguna salida marcada y sin sectores cargados."""
    desde = (ahora.date() - dt.timedelta(days=dias)).isoformat()
    con_salida = {s.strftime("%Y-%m-%d") for _, s in marcaje.turnos(registros, usuario) if s}
    return sorted((d for d in con_salida if d >= desde and d not in cerrados), reverse=True)


# ------------------------------------------------------------ resumen con datos reales
def _del_dia(df, columna: str, usuario: str, col_usuario: str, dia: dt.date):
    """Filas de ese día y esa persona (compara por el primer nombre, sin mayúsculas)."""
    import pandas as pd

    if df is None or len(df) == 0 or columna not in df or col_usuario not in df:
        return pd.DataFrame()
    primero = usuario.split()[0].lower()
    fechas = df[columna].astype(str).str[:10]
    quien = df[col_usuario].astype(str).str.strip().str.lower().str.split().str[0].fillna("")
    return df[(fechas == dia.strftime("%d/%m/%Y")) & (quien == primero)]


def _suma(df, col: str) -> int:
    total = 0
    for v in df[col] if df is not None and col in df else []:
        try:
            total += int(float(v))
        except (TypeError, ValueError):
            total += 1
    return total


def resumen(usuario: str, dia: dt.date, registros_marcaje: list[dict], impresos, uso, pedidos, trazabilidad) -> list[tuple[str, str]]:
    """[(texto, valor)] solo con lo que se registra de verdad. Lo que da 0 no se muestra, salvo las horas."""
    horas = marcaje.horas_del_dia(registros_marcaje, usuario, dia.isoformat())
    out = [("Horas trabajadas", marcaje.texto_horas(horas))]
    imp = _suma(_del_dia(impresos, "fecha", usuario, "usuario", dia), "cantidad")
    u = _del_dia(uso, "fecha", usuario, "usuario", dia)
    esc = _suma(u[u["accion"] == "📟 Escaneó"], "cantidad") if len(u) else 0
    bus = int((u["accion"] == "🔎 Buscó").sum()) if len(u) else 0
    rep = len(_del_dia(pedidos, "fecha", usuario, "usuario", dia))
    traz = len(_del_dia(trazabilidad, "fecha_registro", usuario, "usuario", dia))
    for texto, n in (("Carteles impresos", imp), ("Códigos escaneados", esc), ("Búsquedas en el Asistente", bus),
                     ("Reportes enviados a Germán", rep), ("Trazabilidades cargadas", traz)):
        if n:
            out.append((texto, str(n)))
    return out


def resumen_del_dia(usuario: str, dia: dt.date) -> list[tuple[str, str]]:
    """Lee las pestañas reales (cada una puede fallar sin romper el resto)."""
    from lector import registro

    def _leer(f):
        try:
            return f()
        except Exception:
            return None

    return resumen(usuario, dia, marcaje.leer_marcas(), _leer(registro.leer_impresos), _leer(registro.leer_uso),
                   _leer(registro.leer_pedidos), _leer(registro.leer))


# ------------------------------------------------------------ vista por mes
def mes(registros_marcaje: list[dict], cerrados: dict, usuario: str, anio: int, nmes: int) -> dict:
    """Horas del mes, días por sector (el principal cuenta aparte) y totales."""
    prefijo = f"{anio:04d}-{nmes:02d}"
    total = dt.timedelta()
    dias_trab = set()
    for e, s in marcaje.turnos(registros_marcaje, usuario):
        if s and e.strftime("%Y-%m") == prefijo:
            total += s - e
            dias_trab.add(e.strftime("%Y-%m-%d"))
    por_sector = {s: 0 for s in SECTORES}
    principal = {s: 0 for s in SECTORES}
    pasos = 0
    for dia, f in cerrados.items():
        if not dia.startswith(prefijo):
            continue
        for s in [x.strip() for x in f["sectores"].split(",") if x.strip()]:
            if s in por_sector:
                por_sector[s] += 1
        if f["principal"] in principal:
            principal[f["principal"]] += 1
        pasos += int(f["pasos"]) if str(f["pasos"]).isdigit() else 0
    return {"horas": total, "dias_trabajados": len(dias_trab), "por_sector": por_sector, "principal": principal,
            "pasos": pasos, "sin_cerrar": len(dias_trab - set(cerrados))}
