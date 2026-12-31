"""Padrón OSDOP: ¿el DNI figura en OSDOP, OSDOP Monotributo o Cobertura especial?

En el repo NO hay nombres, domicilios, fechas ni enfermedades: solo un código (HMAC-SHA256 con
una clave secreta) de cada DNI, en consultas/padron_osdop.json. La clave va en Secrets como
padron_clave. Sin la clave no se puede saber qué DNI hay en el archivo.
Se arma con herramientas/armar_padron.py a partir de los Excel del mes.
"""

from __future__ import annotations

import hashlib
from datetime import datetime
import hmac
import json
import re
from pathlib import Path

ARCHIVO = Path(__file__).resolve().parent.parent / "consultas" / "padron_osdop.json"
LISTAS = ("OSDOP", "OSDOP Monotributo", "Cobertura especial", "ISSPSE")


def codigo(dni: str, clave: str) -> str:
    dni = re.sub(r"\D", "", str(dni)).lstrip("0")
    return hmac.new(clave.encode(), dni.encode(), hashlib.sha256).hexdigest()[:20]


INFORME = "padron_isspse"  # pestaña "Informe padron_isspse" (nube) o registros/informe_padron_isspse.csv (PC)
_guardado: dict = {"hasta": 0.0, "datos": None}


def _isspse_guardado() -> dict | None:
    """ISSPSE subido desde la app (solo códigos, sin DNI). Se relee cada 5 minutos; si falla, se usa el .json."""
    import time
    if time.time() < _guardado["hasta"]:
        return _guardado["datos"]
    datos = None
    try:
        from lector import registro
        df = registro.leer_informe(INFORME)
        if not df.empty and {"codigo", "mes", "control"} <= set(df.columns):
            datos = {"codigos": sorted(set(df["codigo"]) - {""}), "mes": df["mes"].iloc[0], "control": df["control"].iloc[0],
                     "cargado": df["cargado"].iloc[0] if "cargado" in df.columns else ""}
    except Exception:
        datos = None
    _guardado.update(hasta=time.time() + 300, datos=datos)
    return datos


def hoy_argentina_fecha():
    from datetime import datetime
    from zoneinfo import ZoneInfo
    return datetime.now(ZoneInfo("America/Argentina/Buenos_Aires")).date()


def hoy_argentina() -> str:
    """"31/12/2026": el día de hoy en Argentina (para anotar cuándo se cargó cada padrón)."""
    from datetime import datetime
    from zoneinfo import ZoneInfo
    return datetime.now(ZoneInfo("America/Argentina/Buenos_Aires")).strftime("%d/%m/%Y")


def olvidar_guardado() -> None:
    _guardado.update(hasta=0.0, datos=None)


def dnis_de_excel(contenido: bytes) -> list[str]:
    """DNI distintos de la columna "Documento" del Excel (una persona sale varias veces: se cuenta una vez)."""
    import io
    from openpyxl import load_workbook
    filas = list(load_workbook(io.BytesIO(contenido), read_only=True, data_only=True).worksheets[0].iter_rows(values_only=True))
    col = next((i for i, c in enumerate(filas[0]) if str(c or "").strip().lower().startswith("documento")), None)
    if col is None:
        raise ValueError("No encontré la columna 'Documento' en la primera fila.")
    return sorted({re.sub(r"\D", "", str(int(f[col]))).lstrip("0") for f in filas[1:] if len(f) > col and f[col] not in (None, "")})


def guardar_isspse(dnis: list[str], clave: str, mes: str) -> int:
    """Guarda el ISSPSE del mes como códigos, reemplazando la lista anterior (las bajas dejan de figurar)."""
    import pandas as pd
    from lector import registro
    codigos = sorted({codigo(d, clave) for d in dnis})
    registro.guardar_informe(INFORME, pd.DataFrame({"codigo": codigos, "mes": mes, "control": control(clave),
                                                    "cargado": hoy_argentina()}))
    olvidar_guardado()
    return len(codigos)


def leer(archivo: Path = ARCHIVO) -> dict:
    """Junta todos los consultas/padron_*.json (OSDOP, ISSPSE...). Con archivo distinto, solo ese."""
    rutas = sorted(archivo.parent.glob("padron_*.json")) if archivo == ARCHIVO else [archivo]
    junto: dict = {"listas": {}, "meses": {}, "cargas": {}}
    for ruta in rutas:
        datos = aplicar_proximo(json.loads(ruta.read_text(encoding="utf-8")))
        for nombre, codigos in datos.get("listas", {}).items():
            junto["listas"][nombre] = codigos
            junto["meses"][nombre] = datos.get("mes", "")
            junto["cargas"][nombre] = datos.get("cargado", "")
            if datos.get("control"):
                junto.setdefault("controles", {})[nombre] = datos["control"]
        junto.setdefault("mes", datos.get("mes", ""))
    if archivo == ARCHIVO and (subido := _isspse_guardado()):  # el subido desde la app reemplaza al .json
        junto["listas"]["ISSPSE"] = subido["codigos"]
        junto["meses"]["ISSPSE"] = subido["mes"]
        junto["cargas"]["ISSPSE"] = subido.get("cargado", "")
        junto.setdefault("controles", {})["ISSPSE"] = subido["control"]
    if archivo == ARCHIVO:
        _completar_fechas_viejas(junto)
    return junto if junto["listas"] else {}


def _completar_fechas_viejas(junto: dict) -> None:
    """Padrones cargados antes de anotar la fecha: si el índice de archivos subidos la sabe, se usa (solo OSDOP)."""
    if all(junto["cargas"].get(n) for n in junto["cargas"]):
        return
    try:
        import archivos_subidos
        fecha = archivos_subidos._indice().get("osdop", {}).get("fecha", "")  # "2026-12-22 10:30"
        d = datetime.strptime(fecha[:10], "%Y-%m-%d").strftime("%d/%m/%Y") if fecha else ""
    except Exception:
        d = ""
    for n in ("OSDOP", "OSDOP Monotributo", "Cobertura especial"):
        if n in junto["cargas"] and not junto["cargas"][n]:
            junto["cargas"][n] = d


def aplicar_proximo(datos: dict, hoy=None) -> dict:
    """Si el archivo trae un "proximo" (padrón de un mes que todavía no empezó), lo usa recién cuando llega ese mes.

    Así se puede cargar el padrón de enero el 31/12: diciembre sigue valiendo hasta el 31 y enero desde el 1."""
    prox = datos.get("proximo")
    if not prox:
        return datos
    if _año_mes(prox.get("mes")) is not None and _año_mes(prox["mes"]) <= _año_mes(mes_en_curso(hoy)):
        return {"mes": prox["mes"], "control": prox.get("control", datos.get("control")), "listas": prox["listas"],
                "cargado": prox.get("cargado", "")}
    return {k: v for k, v in datos.items() if k != "proximo"}


def dni_de_la_pregunta(pregunta: str) -> str | None:
    """"dni 25333620", "osdop 25.333.620", "issp 25333620" o el número solo -> "25333620".

    El número solo (7 u 8 cifras, con o sin puntos) se toma como DNI (pedido de Edu, 27/11/2026):
    no choca con los códigos de barras (13 cifras) ni con los SKU (10 cifras)."""
    texto = pregunta.lower()
    if re.fullmatch(r"\s*\d{1,2}\.?\d{3}\.?\d{3}\s*", texto):
        return texto.strip().replace(".", "")
    if "dni" not in texto and "osdop" not in texto and "issp" not in texto:
        return None
    m = re.search(r"\b(\d{1,2}\.?\d{3}\.?\d{3})\b", texto)
    return m.group(1).replace(".", "") if m else None


def dni_con_medicamento(pregunta: str) -> tuple[str, str] | None:
    """"25333620 sintrom 4 mg" o "dni 25.333.620 sintrom" -> ("25333620", "sintrom 4 mg").

    Solo si además del DNI hay un medicamento (letras). Un troquel ("troquel 4155803") no es un DNI."""
    texto = pregunta.lower()
    if "troquel" in texto:
        return None
    m = re.search(r"(?<![\d.])(\d{1,2}\.?\d{3}\.?\d{3})(?![\d.]*\d)", texto)
    if not m:
        return None
    resto = (texto[:m.start()] + " " + texto[m.end():])
    resto = re.sub(r"\b(dni|osdop|issp|isspse|documento|cobertura|especial|cronico|cronicos|crónico|crónicos|"
                   r"de|del|la|el|para|con|y)\b", " ", resto)
    resto = " ".join(resto.split())
    return (m.group(1).replace(".", ""), resto) if re.search(r"[a-záéíóúñ]{3,}", resto) else None


CONTROL = "control-de-clave"


def control(clave: str) -> str:
    """Código de una palabra fija: si no coincide con el del archivo, la clave de Secrets es otra."""
    return hmac.new(clave.encode(), CONTROL.encode(), hashlib.sha256).hexdigest()[:20] if clave else ""


def listas_con_otra_clave(padron: dict, clave: str) -> list[str]:
    """Listas armadas con una clave distinta de la de Secrets (o sin control, que no se puede saber)."""
    esperado = control(clave)
    return [n for n, c in padron.get("controles", {}).items() if c != esperado]


def consultar(padron: dict, dni: str, clave: str) -> list[str]:
    """Las listas en las que figura el DNI (vacía si no figura)."""
    c = codigo(dni, clave)
    return [nombre for nombre in LISTAS if c in set(padron.get("listas", {}).get(nombre, []))]


MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
         "septiembre", "octubre", "noviembre", "diciembre")


def mes_en_curso(hoy=None) -> str:
    """"diciembre 2026": el mes de hoy en Argentina (el padrón de OSDOP tiene que ser siempre el del mes en curso)."""
    if hoy is None:
        from datetime import datetime
        from zoneinfo import ZoneInfo
        hoy = datetime.now(ZoneInfo("America/Argentina/Buenos_Aires"))
    return f"{MESES[hoy.month - 1]} {hoy.year}"


def _año_mes(mes) -> tuple[int, int] | None:
    """"enero 2027" o "2027-01" -> (2027, 1). None si no se entiende."""
    texto = " ".join(str(mes or "").lower().split())
    m = re.fullmatch(r"(\d{4})-(\d{1,2})", texto)
    if m and 1 <= int(m.group(2)) <= 12:
        return int(m.group(1)), int(m.group(2))
    m = re.fullmatch(r"([a-záéíóú]+) (\d{4})", texto)
    if m and m.group(1) in MESES:
        return int(m.group(2)), MESES.index(m.group(1)) + 1
    return None


def normalizar_mes(mes: str) -> str:
    """"2027-01" -> "enero 2027" (así se guarda y se compara)."""
    am = _año_mes(mes)
    return f"{MESES[am[1] - 1]} {am[0]}" if am else " ".join(str(mes or "").lower().split())


def esta_al_dia(mes: str, hoy=None) -> bool:
    """True si el padrón es del mes en curso ("diciembre 2026" o "2026-12", sin importar mayúsculas)."""
    return normalizar_mes(mes) == mes_en_curso(hoy)
