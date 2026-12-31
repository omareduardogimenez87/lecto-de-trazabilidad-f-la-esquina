"""Marcaje de entrada y salida por ubicación (Edu, 27/12/2026). PRUEBA solo para Omar.

Reglas:
- La ubicación se pide solo al tocar el botón. NO se guardan coordenadas: solo fecha, hora (la del servidor, Argentina),
  quién, entrada/salida, si fue aceptado, la precisión del GPS y el motivo si se rechazó.
- Se acepta si el celular está a no más de RADIO_M del punto de la farmacia y el GPS no es demasiado impreciso.
- El punto de la farmacia (Mitre 270) se fija parado en la puerta con el botón 📍 del perfil Omar; sin él, rechaza.
- Cada intento guarda la distancia (redondeada al metro) y la precisión del GPS, para ver si 20 m alcanza.
- Limitación: la ubicación de un celular se puede falsear con apps; esto es un control de prueba, no una prueba legal.
"""
from __future__ import annotations

import datetime as dt
import json
import math
from pathlib import Path

RADIO_M = 20          # pedido de Edu (27/12/2026); ajustable acá
PRECISION_MAX_M = 30   # si el GPS dice "±50 m" no alcanza para decidir con un radio de 20 m
ARCHIVO_PUNTO = Path(__file__).parent / "consultas" / "Sucursal_Ubicacion.json"
COLUMNAS = ["fecha", "hora", "usuario", "tipo", "resultado", "motivo", "precision_m", "distancia_m", "manual", "dif_min"]
DIRECCION = "Mitre 270"  # solo referencia: el punto exacto se fija parado en la puerta
USUARIOS_PRUEBA = ("Omar",)
PESTANA = "Marcajes"
PESTANA_PUNTO = "Marcaje punto"
COLUMNAS_PUNTO = ["fecha", "quien", "lat", "lng", "precision_m"]  # el punto de la FARMACIA sí se guarda; el de la persona no
ARCHIVO_LOCAL = Path(__file__).parent / "registros" / "marcajes.csv"
ARCHIVO_LOCAL_PUNTO = Path(__file__).parent / "registros" / "marcaje_punto.csv"


def cargar_punto(archivo: Path = ARCHIVO_PUNTO) -> tuple[float, float] | None:
    """El punto fijado en la puerta (última fila de la tabla). Si no hay, el JSON de respaldo."""
    try:
        filas = _leer_tabla(PESTANA_PUNTO, COLUMNAS_PUNTO, ARCHIVO_LOCAL_PUNTO)
        if filas:
            return float(filas[-1]["lat"]), float(filas[-1]["lng"])
    except Exception:
        pass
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


def evaluar(lat, lng, precision, punto=None, radio: float = RADIO_M) -> tuple[bool, str, int | None]:
    """(aceptado, motivo, distancia en m). Distingue "estás lejos" de "el GPS no es preciso". Nunca devuelve coordenadas."""
    punto = punto if punto is not None else cargar_punto()
    if punto is None:
        return False, "Falta fijar el punto de la farmacia (📍 parado en la puerta)", None
    try:
        lat, lng, precision = float(lat), float(lng), float(precision)
    except (TypeError, ValueError):
        return False, "No se pudo leer la ubicación", None
    if not (-90 <= lat <= 90 and -180 <= lng <= 180) or precision < 0:
        return False, "No se pudo leer la ubicación", None
    d = distancia_m((lat, lng), punto)
    dist = int(round(d))
    if d - precision > radio:  # aun con el mejor error posible del GPS, está afuera
        return False, f"Estás lejos: a unos {int(round(d / 10.0) * 10)} m de la farmacia (se permite hasta {int(radio)} m)", dist
    if precision > PRECISION_MAX_M:
        return False, f"El GPS no es preciso (±{round(precision)} m): probá cerca de la puerta o en un lugar abierto", dist
    if d > radio:
        return False, f"Casi: el GPS marca {dist} m y se permite hasta {int(radio)} m. Acercate a la puerta y probá de nuevo", dist
    return True, "", dist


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
    fila = {"fecha": ahora.strftime("%Y-%m-%d"), "hora": ahora.strftime("%H:%M:%S"), "usuario": usuario, "tipo": "",
            "resultado": "rechazado", "motivo": "", "precision_m": "", "distancia_m": "", "manual": "", "dif_min": ""}
    if usuario not in USUARIOS_PRUEBA:
        fila["motivo"] = "El marcaje está en prueba solo para Omar"
        return fila
    ok, motivo, dist = evaluar(lat, lng, precision, punto)
    try:
        fila["precision_m"] = str(int(round(float(precision))))
    except (TypeError, ValueError):
        pass
    fila.update(tipo=proximo_tipo(registros, usuario, ahora), resultado="ok" if ok else "rechazado", motivo=motivo,
                distancia_m="" if dist is None else str(dist))
    return fila


def marca_manual(usuario: str, momento: dt.datetime, tipo: str, motivo: str, ahora: dt.datetime) -> dict | None:
    """Corrección de una marca olvidada: exige motivo, no puede ser futura y queda anotada como "a mano"."""
    motivo = " ".join((motivo or "").split())
    if usuario not in USUARIOS_PRUEBA or tipo not in ("entrada", "salida") or len(motivo) < 5 or momento > ahora:
        return None
    return {"fecha": momento.strftime("%Y-%m-%d"), "hora": momento.strftime("%H:%M:%S"), "usuario": usuario, "tipo": tipo,
            "resultado": "ok", "motivo": f"A mano ({ahora.strftime('%d/%m %H:%M')}): {motivo[:150]}", "precision_m": "",
            "distancia_m": "", "manual": "1", "dif_min": ""}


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


# ------------------------------------------------------------ guardado (planilla en la nube, CSV en la PC)
def _lugar(pestana: str, columnas: list[str], archivo: Path, crear: bool = False):
    from lector import registro

    if registro._planilla is None:
        return archivo
    libro = registro._planilla.spreadsheet
    hoja = registro._hoja_por_titulo(libro, pestana)
    if hoja is None and crear:
        hoja = registro._nueva_pestana(libro, title=pestana, rows=1000, cols=len(columnas))
        hoja.update([columnas], "A1", value_input_option="RAW")
    return hoja


def _leer_tabla(pestana: str, columnas: list[str], archivo: Path) -> list[dict]:
    import csv

    lugar = _lugar(pestana, columnas, archivo)
    if lugar is None:
        return []
    if isinstance(lugar, Path):
        if not lugar.exists():
            return []
        with open(lugar, newline="", encoding="utf-8-sig") as f:
            filas = list(csv.DictReader(f, delimiter=";"))
    else:
        valores = lugar.get_all_values()
        filas = [dict(zip(valores[0], f + [""] * (len(valores[0]) - len(f)))) for f in valores[1:]] if valores else []
    return [{c: str(f.get(c, "") or "") for c in columnas} for f in filas]


def _agregar_fila(pestana: str, columnas: list[str], archivo: Path, fila: dict) -> None:
    import csv

    lugar = _lugar(pestana, columnas, archivo, crear=True)
    if isinstance(lugar, Path):
        lugar.parent.mkdir(parents=True, exist_ok=True)
        nuevo = not lugar.exists()
        with open(lugar, "a", newline="", encoding="utf-8-sig" if nuevo else "utf-8") as f:
            w = csv.DictWriter(f, fieldnames=columnas, delimiter=";")
            if nuevo:
                w.writeheader()
            w.writerow({c: fila.get(c, "") for c in columnas})
    else:
        if lugar.row_values(1) != columnas:
            lugar.update([columnas], "A1", value_input_option="RAW")
        lugar.append_rows([[fila.get(c, "") for c in columnas]], value_input_option="RAW")


def leer_marcas() -> list[dict]:
    return _leer_tabla(PESTANA, COLUMNAS, ARCHIVO_LOCAL)


def guardar_marca(fila: dict) -> None:
    _agregar_fila(PESTANA, COLUMNAS, ARCHIVO_LOCAL, fila)


def fijar_punto(lat, lng, precision, quien: str, ahora: dt.datetime) -> tuple[bool, str]:
    """Fija el punto de la farmacia. Pide un GPS bueno (±15 m o menos) porque con radio de 20 m todo depende de este punto."""
    try:
        lat, lng, precision = float(lat), float(lng), float(precision)
    except (TypeError, ValueError):
        return False, "No se pudo leer la ubicación"
    if not (-90 <= lat <= 90 and -180 <= lng <= 180):
        return False, "No se pudo leer la ubicación"
    if precision > 15:
        return False, f"El GPS marca ±{round(precision)} m: para fijar el punto hace falta ±15 m o menos. Salí a la vereda y probá de nuevo"
    _agregar_fila(PESTANA_PUNTO, COLUMNAS_PUNTO, ARCHIVO_LOCAL_PUNTO,
                  {"fecha": ahora.strftime("%Y-%m-%d %H:%M"), "quien": quien, "lat": f"{lat:.6f}", "lng": f"{lng:.6f}",
                   "precision_m": str(int(round(precision)))})
    return True, f"Punto de la farmacia fijado (GPS ±{round(precision)} m)"


# ------------------------------------------------------------ hoja de horas y avisos
DIAS = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]


def lunes_de(dia: dt.date) -> dt.date:
    return dia - dt.timedelta(days=dia.weekday())


def hoja_semana(registros: list[dict], usuario: str, lunes: dt.date, ahora: dt.datetime) -> list[dict]:
    """Una fila por día (lunes a domingo): entradas, salidas, horas y aviso. Los turnos de noche cuentan el día que entraron."""
    pares = turnos(registros, usuario)
    filas = []
    for i in range(7):
        dia = lunes + dt.timedelta(days=i)
        del_dia = [(e, s) for e, s in pares if e.date() == dia]
        ent, sal, total = [], [], dt.timedelta()
        aviso = ""
        for e, s in del_dia:
            ent.append(e.strftime("%H:%M"))
            if s is None:
                vencida = ahora - e > dt.timedelta(hours=MAX_TURNO_H)
                sal.append("—")
                aviso = "⚠️ falta la salida" if vencida else "en curso"
            else:
                sal.append(s.strftime("%H:%M") + (f" ({DIAS[s.weekday()].lower()} {s.day})" if s.date() != e.date() else ""))
                total += s - e
        precs = [int(r["precision_m"]) for r in registros if r["usuario"] == usuario and r["fecha"] == dia.isoformat()
                 and r["resultado"] == "ok" and r["precision_m"].isdigit()]
        filas.append({"dia": f"{DIAS[i]} {dia.day}", "fecha": dia.isoformat(), "entradas": " · ".join(ent) or "—",
                      "salidas": " · ".join(sal) or "—", "horas": texto_horas(total) if total else "—", "total": total,
                      "aviso": aviso, "gps": f"±{max(precs)} m" if precs else ""})
    return filas


def rechazados(registros: list[dict], usuario: str, lunes: dt.date) -> list[dict]:
    fin = lunes + dt.timedelta(days=6)
    return [r for r in registros if r["usuario"] == usuario and r["resultado"] == "rechazado"
            and lunes.isoformat() <= r["fecha"] <= fin.isoformat()]


def aviso_salida(registros: list[dict], usuario: str, ahora: dt.datetime, horario: list | None = None) -> str:
    """Texto del aviso si hay una entrada abierta y ya pasó la hora de salida del horario (o, sin horario, 9 h)."""
    marcas = _oks(registros, usuario)
    if not marcas or marcas[-1]["tipo"] != "entrada":
        return ""
    entrada = _momento(marcas[-1])
    if ahora - entrada > dt.timedelta(hours=MAX_TURNO_H):
        return "Quedó una entrada sin salida: corregila con el motivo (✏️ abajo)."
    fin = None
    for ini, f in horario or []:
        ini, f = ini.replace(tzinfo=None), f.replace(tzinfo=None)
        if ini - dt.timedelta(hours=2) <= entrada <= f:
            fin = f
    if fin is None:
        fin = entrada + dt.timedelta(hours=9)
    if ahora >= fin:
        return f"Ya pasó tu hora de salida ({fin.strftime('%H:%M')}) y no marcaste la salida."
    return ""
