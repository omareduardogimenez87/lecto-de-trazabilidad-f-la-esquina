"""Marcaje de entrada y salida por ubicación (Edu, 27/12/2026). PRUEBA solo para Omar.

Reglas:
- La ubicación se pide solo al tocar el botón. NO se guardan coordenadas: solo fecha, hora (la del servidor, Argentina),
  quién, entrada/salida, si fue aceptado, la precisión del GPS y el motivo si se rechazó.
- Se acepta si el celular está a no más de RADIO_M del punto de la farmacia y el GPS no es demasiado impreciso.
- El punto de la farmacia lo carga Edu en consultas/Sucursal_Ubicacion.json ({"lat": .., "lng": ..}); sin él, rechaza.
- Limitación: la ubicación de un celular se puede falsear con apps; esto es un control de prueba, no una prueba legal.
"""
from __future__ import annotations

import datetime as dt
import json
import math
from pathlib import Path

RADIO_M = 80          # ajustable
PRECISION_MAX_M = 100  # si el GPS dice "±150 m" no sirve para decidir
ARCHIVO_PUNTO = Path(__file__).parent / "consultas" / "Sucursal_Ubicacion.json"
COLUMNAS = ["fecha", "hora", "usuario", "tipo", "resultado", "motivo", "precision_m"]
USUARIOS_PRUEBA = ("Omar",)


def cargar_punto(archivo: Path = ARCHIVO_PUNTO) -> tuple[float, float] | None:
    try:
        d = json.loads(Path(archivo).read_text(encoding="utf-8"))
        return float(d["lat"]), float(d["lng"])
    except Exception:
        return None


def distancia_m(a: tuple[float, float], b: tuple[float, float]) -> float:
    """Distancia en metros entre dos puntos (haversine)."""
    r = 6371000.0
    f1, f2 = math.radians(a[0]), math.radians(b[0])
    df, dl = f2 - f1, math.radians(b[1] - a[1])
    h = math.sin(df / 2) ** 2 + math.cos(f1) * math.cos(f2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(h))


def evaluar(lat, lng, precision, punto=None, radio: float = RADIO_M) -> tuple[bool, str]:
    """(aceptado, motivo). El motivo está vacío si se acepta. Nunca devuelve coordenadas."""
    punto = punto if punto is not None else cargar_punto()
    if punto is None:
        return False, "Falta cargar la ubicación de la farmacia"
    try:
        lat, lng = float(lat), float(lng)
        precision = float(precision)
    except (TypeError, ValueError):
        return False, "No se pudo leer la ubicación"
    if not (-90 <= lat <= 90 and -180 <= lng <= 180):
        return False, "No se pudo leer la ubicación"
    if precision > PRECISION_MAX_M:
        return False, f"GPS poco preciso (±{round(precision)} m): salí a un lugar abierto y probá de nuevo"
    d = distancia_m((lat, lng), punto)
    if d > radio + min(precision, 20):  # un margen chico por el error del GPS
        return False, f"Fuera del área (a unos {int(round(d / 50.0) * 50)} m de la farmacia)"
    return True, ""


MAX_TURNO_H = 16  # una entrada sin salida más vieja que esto se toma como salida olvidada


def ahora_ar() -> dt.datetime:
    """Hora de Argentina según el servidor (nunca la del celular)."""
    from zoneinfo import ZoneInfo
    return dt.datetime.now(ZoneInfo("America/Argentina/Buenos_Aires")).replace(tzinfo=None, microsecond=0)


def _momento(r: dict) -> dt.datetime:
    return dt.datetime.strptime(f"{r['fecha']} {r['hora']}", "%Y-%m-%d %H:%M:%S")


def _oks(registros: list[dict], usuario: str) -> list[dict]:
    return sorted((r for r in registros if r["usuario"] == usuario and r["resultado"] == "ok"), key=_momento)


def proximo_tipo(registros: list[dict], usuario: str, ahora: dt.datetime) -> str:
    """'salida' si la última marca aceptada fue una entrada reciente (aunque sea de ayer: turno de noche)."""
    marcas = _oks(registros, usuario)
    if marcas and marcas[-1]["tipo"] == "entrada" and ahora - _momento(marcas[-1]) <= dt.timedelta(hours=MAX_TURNO_H):
        return "salida"
    return "entrada"


def nueva_marca(usuario: str, lat, lng, precision, registros: list[dict], ahora: dt.datetime, punto=None) -> dict:
    """Arma la fila a guardar. `ahora` es la hora del servidor, nunca la del celular."""
    if usuario not in USUARIOS_PRUEBA:
        return {"fecha": ahora.strftime("%Y-%m-%d"), "hora": ahora.strftime("%H:%M:%S"), "usuario": usuario,
                "tipo": "", "resultado": "rechazado", "motivo": "El marcaje está en prueba solo para Omar", "precision_m": ""}
    ok, motivo = evaluar(lat, lng, precision, punto)
    dia = ahora.strftime("%Y-%m-%d")
    try:
        prec = str(int(round(float(precision))))
    except (TypeError, ValueError):
        prec = ""
    return {"fecha": dia, "hora": ahora.strftime("%H:%M:%S"), "usuario": usuario,
            "tipo": proximo_tipo(registros, usuario, ahora), "resultado": "ok" if ok else "rechazado",
            "motivo": motivo, "precision_m": prec}


def turnos(registros: list[dict], usuario: str) -> list[tuple[dt.datetime, dt.datetime | None]]:
    """Pares (entrada, salida) en orden; la salida puede caer al día siguiente. Entrada sin salida = (entrada, None)."""
    pares, abierta = [], None
    for r in _oks(registros, usuario):
        if r["tipo"] == "entrada":
            if abierta is not None:
                pares.append((abierta, None))
            abierta = _momento(r)
        elif r["tipo"] == "salida" and abierta is not None:
            pares.append((abierta, _momento(r)))
            abierta = None
    if abierta is not None:
        pares.append((abierta, None))
    return pares


def horas_del_dia(registros: list[dict], usuario: str, dia: str) -> dt.timedelta:
    """Horas de los turnos que EMPEZARON ese día (varios por día; un turno de noche cuenta en el día en que entró)."""
    return sum((s - e for e, s in turnos(registros, usuario) if s and e.strftime("%Y-%m-%d") == dia), dt.timedelta())


def texto_horas(td: dt.timedelta) -> str:
    m = int(td.total_seconds() // 60)
    return f"{m // 60} h {m % 60:02d} min"
