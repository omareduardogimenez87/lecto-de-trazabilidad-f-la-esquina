"""Guardar las lecturas en el registro y exportarlas a Excel.

Hay dos lugares posibles donde se guarda:
- En la PC (app con Windows): un archivo CSV en la carpeta `registros/`. El CSV usa
  ";" como separador y UTF-8 con BOM, que es lo que espera el Excel en español.
- En la nube (app con Android): una planilla de Google Sheets, porque en la nube
  los archivos locales se borran cada vez que la app se reinicia. Se activa
  llamando a `usar_planilla()` (lo hace app.py si encuentra la planilla configurada).
"""

from __future__ import annotations

import csv
import io
import json
import time
from datetime import datetime
from pathlib import Path

import pandas as pd

from .cache_tabla import por_tabla

try:
    from zoneinfo import ZoneInfo

    ZONA = ZoneInfo("America/Argentina/Buenos_Aires")
except Exception:  # pragma: no cover - sin datos de zona horaria: hora de la compu
    ZONA = None

CARPETA = Path(__file__).resolve().parent.parent / "registros"
ARCHIVO = CARPETA / "registros.csv"

COLUMNAS = [
    "fecha_registro",  # cuándo se guardó en el sistema
    "fecha_foto",  # cuándo se sacó la foto
    "origen_fecha_foto",  # EXIF de la foto / nombre del archivo / fecha de carga
    "usuario",
    "rol",
    "sucursal",
    "archivo_foto",  # nombre original de la foto
    "gtin",
    "serie",
    "lote",
    "vencimiento",
    "elaboracion",
    "fuente",  # DataMatrix o Texto (OCR)
    "estado",  # Leído del DataMatrix / Revisado por el usuario / Corregido a mano
    "gtin_valido",
    "avisos",
    "revisado_por",  # farmacéutica que lo vio y lo dio por bueno (vacío = pendiente)
    "revisado_el",
]

FORMATO_FECHA = "%d/%m/%Y %H:%M:%S"

# Planilla de Google (hoja) donde guardar en la nube. None = guardar en el CSV.
_planilla = None
LECTURAS_GOOGLE = 0  # cuántas veces se le pidió la planilla o las pestañas a Google (para el cronómetro de Omar)
_cache: tuple[float, pd.DataFrame] | None = None
SEGUNDOS_CACHE = 15  # para no pedirle a Google la planilla entera en cada toque


def ahora() -> datetime:
    """Fecha y hora de Argentina (los servidores de la nube usan la hora de otro país)."""
    if ZONA is None:
        return datetime.now()
    return datetime.now(ZONA).replace(tzinfo=None)


def usar_planilla(hoja) -> None:
    """Desde ahora se guarda en esta hoja de Google Sheets (un objeto Worksheet de gspread)."""
    global _planilla, _cache
    if hoja is _planilla:  # app.py la vuelve a avisar en cada toque: no hay que tirar el caché (11/12/2026)
        return
    _planilla, _cache = hoja, None


_encabezado_ok: set[int] = set()
_encabezados_ok: set[tuple] = set()  # (pestaña, columnas) cuyo encabezado ya se verificó: no se vuelve a pedir en cada guardado


def _id_de(lugar):
    return getattr(lugar, "id", None) or id(lugar)


def _encabezado_igual(lugar, columnas: list[str]) -> bool:
    """Si el encabezado de la pestaña es el esperado. Se pregunta una sola vez (antes era 1 ida a Google en cada guardado)."""
    clave = (_id_de(lugar), tuple(columnas))
    if clave in _encabezados_ok:
        return True
    if lugar.row_values(1) == columnas:
        _encabezados_ok.add(clave)
        return True
    return False
class _CacheLecturas(dict):
    """Caché de lecturas de Google. Cada vez que se limpia (porque alguien grabó) sube la "generación": una lectura que
    empezó antes y termina después NO puede volver a guardar su dato viejo (carrera hallada el 28/12/2026)."""

    gen = 0

    def clear(self):
        self.gen += 1
        super().clear()


_notas_cache: dict[int, tuple[float, list]] = {}
_pestanas_cache: dict[int, tuple[float, list]] = {}
SEGUNDOS_PESTANAS = 120  # cada cuánto se le vuelve a preguntar a Google qué pestañas hay


def _pestanas(libro, refrescar: bool = False) -> list:
    """Las pestañas de la planilla, sin preguntarle a Google en cada acción (11/12/2026: era 1 viaje de más)."""
    guardado = _pestanas_cache.get(id(libro))
    if guardado and not refrescar and time.monotonic() - guardado[0] < SEGUNDOS_PESTANAS:
        return guardado[1]
    global LECTURAS_GOOGLE
    LECTURAS_GOOGLE += 1
    hojas = libro.worksheets()
    _pestanas_cache[id(libro)] = (time.monotonic(), hojas)
    return hojas


def _hoja_por_titulo(libro, titulo: str):
    """La pestaña con ese título o None. Si no estaba en lo guardado, se vuelve a preguntar una vez."""
    for hoja in _pestanas(libro):
        if hoja.title == titulo:
            return hoja
    guardado = _pestanas_cache.get(id(libro))
    if guardado and time.monotonic() - guardado[0] < 20:  # recién preguntado: no insistir en cada toque
        return None
    for hoja in _pestanas(libro, refrescar=True):
        if hoja.title == titulo:
            return hoja
    return None


def _nueva_pestana(libro, **datos):
    hoja = libro.add_worksheet(**datos)
    _pestanas(libro, refrescar=True)
    return hoja


def _en_segundo_plano(funcion, *args) -> None:
    """En la nube, anotar (uso, impresos) va aparte para que nadie espere a Google (11/12/2026). Si falla, la
    herramienta igual funciona: son solo estadísticas. En la PC (archivos) se hace en el momento."""
    if _planilla is None:
        funcion(*args)
        return
    import threading

    def correr():
        try:
            funcion(*args)
        except Exception:
            pass

    threading.Thread(target=correr, daemon=True).start()


def en_la_nube() -> bool:
    return _planilla is not None


def _destino(archivo):
    if archivo is not None:
        return archivo
    return _planilla if _planilla is not None else ARCHIVO


# ------------------------------------------------------------ Google Sheets

_cache_pidiendo = False
_gen_planilla = 0


def _refrescar_planilla_aparte(hoja) -> None:
    global _cache_pidiendo
    import threading

    _cache_pidiendo = True

    def correr():
        global _cache_pidiendo, _cache
        try:
            gen = _gen_planilla
            df = _bajar_planilla(hoja)
            if hoja is _planilla and gen == _gen_planilla:  # si grabaron en el medio, este dato ya es viejo: no se guarda
                _cache = (time.monotonic(), df)
        except Exception:
            pass
        finally:
            _cache_pidiendo = False

    threading.Thread(target=correr, daemon=True).start()


def _bajar_planilla(hoja) -> pd.DataFrame:
    global LECTURAS_GOOGLE
    LECTURAS_GOOGLE += 1
    valores = hoja.get_all_values()
    if not valores:
        return pd.DataFrame(columns=COLUMNAS)
    encabezado, filas = valores[0], valores[1:]
    filas = [f + [""] * (len(encabezado) - len(f)) for f in filas]
    return pd.DataFrame(filas, columns=encabezado, dtype=str).reindex(columns=COLUMNAS, fill_value="")


def _leer_planilla(hoja) -> pd.DataFrame:
    global _cache
    if hoja is _planilla and _cache and time.monotonic() - _cache[0] < SEGUNDOS_CACHE:
        return _cache[1].copy()
    if hoja is _planilla and _cache and time.monotonic() - _cache[0] < 45:
        if not _cache_pidiendo:  # se muestra lo último al instante y se trae lo nuevo en segundo plano
            _refrescar_planilla_aparte(hoja)
        return _cache[1].copy()
    df = _bajar_planilla(hoja)
    if hoja is _planilla:
        _cache = (time.monotonic(), df)
    return df.copy()


def _olvidar_cache() -> None:
    global _cache, _gen_planilla
    _gen_planilla += 1
    _cache = None


def _escribir_planilla(df: pd.DataFrame, hoja) -> None:
    df = df.reindex(columns=COLUMNAS, fill_value="").fillna("").astype(str)
    hoja.clear()
    # RAW: se guarda tal cual, como texto (así el GTIN no pierde el 0 de adelante).
    hoja.update([COLUMNAS] + df.values.tolist(), "A1", value_input_option="RAW")
    _olvidar_cache()


def _agregar_planilla(filas: list[list[str]], hoja) -> None:
    primera = COLUMNAS if id(hoja) in _encabezado_ok else hoja.row_values(1)
    if primera != COLUMNAS:
        if primera:  # planilla de otra versión: se pasa al formato actual
            _escribir_planilla(_leer_planilla(hoja), hoja)
        else:
            hoja.update([COLUMNAS], "A1", value_input_option="RAW")
    hoja.append_rows(filas, value_input_option="RAW")
    _encabezado_ok.add(id(hoja))  # el encabezado ya está bien: no hace falta volver a preguntarlo en cada guardado
    _olvidar_cache()


# ------------------------------------------------------------ CSV y funciones comunes

def leer(archivo=None) -> pd.DataFrame:
    """Devuelve todos los registros guardados (o una tabla vacía)."""
    archivo = _destino(archivo)
    if not isinstance(archivo, Path):
        return _leer_planilla(archivo)
    if not archivo.exists():
        return pd.DataFrame(columns=COLUMNAS)
    df = pd.read_csv(archivo, sep=";", encoding="utf-8-sig", dtype=str, keep_default_na=False)
    # Los archivos de versiones anteriores no tienen las columnas nuevas: se agregan vacías.
    return df.reindex(columns=COLUMNAS, fill_value="")


def _escribir(df: pd.DataFrame, archivo) -> None:
    if not isinstance(archivo, Path):
        return _escribir_planilla(df, archivo)
    archivo.parent.mkdir(parents=True, exist_ok=True)
    df.reindex(columns=COLUMNAS, fill_value="").to_csv(archivo, sep=";", index=False, encoding="utf-8-sig")


def _migrar(archivo: Path) -> None:
    """Si el archivo es de una versión anterior (otras columnas), lo pasa al formato actual."""
    if not archivo.exists():
        return
    with open(archivo, encoding="utf-8-sig") as f:
        encabezado = f.readline().strip().split(";")
    if encabezado != COLUMNAS:
        _escribir(leer(archivo), archivo)


def marcar_revisados(claves: list[tuple[str, str]], farmaceutica: str, archivo=None) -> int:
    """Marca registros (GTIN + serie) como vistos y aprobados por una farmacéutica."""
    archivo = _destino(archivo)
    _olvidar_cache()  # antes de grabar se lee lo que hay AHORA en Google, no lo guardado en memoria
    df = leer(archivo)
    elegidos = pd.Series(False, index=df.index)
    for gtin, serie in claves:
        elegidos |= (df["gtin"] == gtin) & (df["serie"] == serie)
    elegidos &= df["revisado_por"] == ""
    df.loc[elegidos, "revisado_por"] = farmaceutica
    df.loc[elegidos, "revisado_el"] = ahora().strftime(FORMATO_FECHA)
    _escribir(df, archivo)
    return int(elegidos.sum())


def desmarcar_revisado(gtin: str, serie: str, archivo=None) -> None:
    """Vuelve un registro a pendientes (por si se tildó por error)."""
    archivo = _destino(archivo)
    _olvidar_cache()  # antes de grabar se lee lo que hay AHORA en Google, no lo guardado en memoria
    df = leer(archivo)
    fila = (df["gtin"] == gtin) & (df["serie"] == serie)
    df.loc[fila, ["revisado_por", "revisado_el"]] = ""
    _escribir(df, archivo)


def ya_registrado(gtin: str, serie: str, archivo=None) -> bool:
    """GTIN + serie identifican una unidad única. Si ya está, es un duplicado."""
    archivo = _destino(archivo)
    if not gtin or not serie:
        return False
    return buscar(gtin, serie, archivo) is not None


def buscar(gtin: str, serie: str, archivo=None) -> dict | None:
    """Devuelve el registro anterior de esa unidad (GTIN + serie), si existe."""
    archivo = _destino(archivo)
    if not gtin or not serie:
        return None
    df = leer(archivo)
    previo = df[(df["gtin"] == gtin) & (df["serie"] == serie)]
    if not previo.empty:
        return previo.iloc[-1].to_dict()
    try:
        return _buscar_en_archivo(gtin, serie, archivo)
    except Exception:  # si no se puede leer el archivo, no frenar el guardado
        return None


def reemplazar(fila: dict, archivo=None) -> None:
    """Borra el registro anterior de esa unidad (GTIN + serie) y guarda el nuevo."""
    archivo = _destino(archivo)
    _olvidar_cache()  # antes de grabar se lee lo que hay AHORA en Google, no lo guardado en memoria
    df = leer(archivo)
    df = df[~((df["gtin"] == fila["gtin"]) & (df["serie"] == fila["serie"]))]
    _escribir(df, archivo)
    guardar([fila], archivo)


def guardar(filas: list[dict], archivo=None) -> int:
    """Agrega filas al final del registro. Devuelve cuántas guardó."""
    archivo = _destino(archivo)
    momento = ahora().strftime(FORMATO_FECHA)
    filas = [{c: str(fila.get(c, "") or "") for c in COLUMNAS} for fila in filas]
    for fila in filas:
        fila["fecha_registro"] = fila["fecha_registro"] or momento
    if not isinstance(archivo, Path):
        _agregar_planilla([[f[c] for c in COLUMNAS] for f in filas], archivo)
        return len(filas)
    archivo.parent.mkdir(parents=True, exist_ok=True)
    _migrar(archivo)
    nuevo = not archivo.exists()
    with open(archivo, "a", newline="", encoding="utf-8-sig" if nuevo else "utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNAS, delimiter=";", extrasaction="ignore")
        if nuevo:
            w.writeheader()
        w.writerows(filas)
    return len(filas)


# ------------------------------------------------------------ archivo por mes y borrado de revisados
# Los revisados se pueden "archivar por mes": salen de Revisados y pasan a un archivo de
# ese mes (según la fecha en que se guardaron). En la PC es registros/archivo/AAAA-MM.csv;
# en la nube, una pestaña "Revisados AAAA-MM" en la misma planilla de Google.

PREFIJO_PESTANA = "Revisados "
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
         "septiembre", "octubre", "noviembre", "diciembre"]
_cache_archivo: dict[str, tuple[float, pd.DataFrame]] = {}


def nombre_del_mes(mes: str) -> str:
    """'2026-11' -> 'noviembre 2026'."""
    anio, m = mes.split("-")
    return f"{MESES[int(m) - 1]} {anio}"


def _mes_de(fecha: str) -> str:
    try:
        return datetime.strptime(fecha, FORMATO_FECHA).strftime("%Y-%m")
    except (TypeError, ValueError):
        return ahora().strftime("%Y-%m")


def _carpeta_archivo(archivo):
    """Dónde van los meses archivados de este registro (carpeta o planilla de Google)."""
    if isinstance(archivo, Path):
        return archivo.parent / "archivo"
    return archivo.spreadsheet


def _destino_mes(lugar, mes: str, crear: bool = False):
    if isinstance(lugar, Path):
        return lugar / f"{mes}.csv"
    titulo = PREFIJO_PESTANA + mes
    hoja = _hoja_por_titulo(lugar, titulo)
    if hoja is not None:
        return hoja
    return _nueva_pestana(lugar, title=titulo, rows=1000, cols=len(COLUMNAS)) if crear else None


def meses_archivados(archivo=None) -> list[str]:
    """Meses que tienen archivo, del más nuevo al más viejo (ej. ['2026-11', '2026-10'])."""
    lugar = _carpeta_archivo(_destino(archivo))
    if isinstance(lugar, Path):
        meses = [p.stem for p in lugar.glob("*.csv")] if lugar.exists() else []
    else:
        meses = [h.title[len(PREFIJO_PESTANA):] for h in _pestanas(lugar) if h.title.startswith(PREFIJO_PESTANA)]
    return sorted(meses, reverse=True)


def leer_mes(mes: str, archivo=None) -> pd.DataFrame:
    """Los revisados archivados de un mes."""
    clave = f"{id(_destino(archivo))}:{mes}"
    guardado = _cache_archivo.get(clave)
    if guardado and time.monotonic() - guardado[0] < SEGUNDOS_CACHE:
        return guardado[1].copy()
    destino = _destino_mes(_carpeta_archivo(_destino(archivo)), mes)
    df = pd.DataFrame(columns=COLUMNAS) if destino is None else leer(destino)
    _cache_archivo[clave] = (time.monotonic(), df)
    return df.copy()


def archivar_revisados(archivo=None) -> dict[str, int]:
    """Pasa todos los revisados a su archivo del mes y los saca de Revisados.
    Devuelve cuántos fueron a cada mes, ej. {'2026-11': 12}."""
    archivo = _destino(archivo)
    _olvidar_cache()  # antes de grabar se lee lo que hay AHORA en Google, no lo guardado en memoria
    df = leer(archivo)
    revisados = df[df["revisado_por"] != ""]
    if revisados.empty:
        return {}
    lugar = _carpeta_archivo(archivo)
    cuantos = {}
    for mes, grupo in revisados.groupby(revisados["fecha_registro"].map(_mes_de)):
        destino = _destino_mes(lugar, mes, crear=True)
        guardar(grupo.to_dict("records"), destino)  # primero se copia al archivo...
        cuantos[mes] = len(grupo)
    _escribir(df[df["revisado_por"] == ""], archivo)  # ...y recién después se saca de Revisados
    _cache_archivo.clear()
    return cuantos


def volver_a_pendientes(mes: str, gtin: str, serie: str, archivo=None) -> bool:
    """Saca un registro del archivo de su mes y lo vuelve a "A Registrar" sin revisar (por si se archivó por
    error; pedido de Edu, 2/12/2026). Primero se copia a los pendientes y recién después se saca del mes."""
    archivo = _destino(archivo)
    destino = _destino_mes(_carpeta_archivo(archivo), mes)
    if destino is None:
        return False
    _olvidar_cache()  # leer lo actual antes de grabar
    df = leer(destino)
    fila = (df["gtin"] == gtin) & (df["serie"] == serie)
    if not fila.any():
        return False
    registro = df[fila].iloc[-1].to_dict()
    registro.update(revisado_por="", revisado_el="")
    guardar([registro], archivo)
    _escribir(df[~fila], destino)
    _cache_archivo.clear()
    return True


def eliminar_revisados(archivo=None) -> int:
    """Borra para siempre todos los revisados (no toca los pendientes ni los meses archivados)."""
    archivo = _destino(archivo)
    _olvidar_cache()  # antes de grabar se lee lo que hay AHORA en Google, no lo guardado en memoria
    df = leer(archivo)
    quedan = df[df["revisado_por"] == ""]
    _escribir(quedan, archivo)
    return len(df) - len(quedan)


def mes_cerrado(mes: str) -> bool:
    """True si el mes ya terminó (es anterior al mes actual de Argentina)."""
    return mes < ahora().strftime("%Y-%m")


def eliminar_mes(mes: str, archivo=None) -> int:
    """Borra para siempre el archivo de un mes que ya terminó. Devuelve cuántos registros tenía."""
    if not mes_cerrado(mes):
        raise ValueError("Solo se pueden eliminar meses que ya terminaron.")
    lugar = _carpeta_archivo(_destino(archivo))
    destino = _destino_mes(lugar, mes)
    if destino is None:
        return 0
    _olvidar_cache()  # leer lo actual antes de grabar
    n = len(leer(destino))
    if isinstance(destino, Path):
        destino.unlink()
    else:
        lugar.del_worksheet(destino)
        _pestanas(lugar, refrescar=True)
    _cache_archivo.clear()
    return n


def _buscar_en_archivo(gtin: str, serie: str, archivo) -> dict | None:
    """Busca la unidad también en los meses archivados (para avisar duplicados)."""
    for mes in meses_archivados(archivo):
        df = leer_mes(mes, archivo)
        previo = df[(df["gtin"] == gtin) & (df["serie"] == serie)]
        if not previo.empty:
            return previo.iloc[-1].to_dict()
    return None


# ------------------------------------------------------------ notas u observaciones para mejorar la app
# Cada usuario puede dejar una nota (algo para cambiar o agregar). Solo Omar las ve todas y las borra.
# En la PC: registros/notas.csv · En la nube: pestaña "Notas" de la planilla.

COLUMNAS_NOTAS = ["id", "fecha", "usuario", "nota"]
PESTANA_NOTAS = "Notas"


def _lugar_notas(archivo=None, crear: bool = False):
    archivo = _destino(archivo)
    if isinstance(archivo, Path):
        return archivo.parent / "notas.csv"
    libro = archivo.spreadsheet
    hoja = _hoja_por_titulo(libro, PESTANA_NOTAS)
    if hoja is not None:
        return hoja
    return _nueva_pestana(libro, title=PESTANA_NOTAS, rows=500, cols=len(COLUMNAS_NOTAS)) if crear else None


def leer_notas(archivo=None) -> pd.DataFrame:
    """Todas las notas, de la más nueva a la más vieja."""
    lugar = _lugar_notas(archivo)
    if lugar is None:
        return pd.DataFrame(columns=COLUMNAS_NOTAS)
    if isinstance(lugar, Path):
        if not lugar.exists():
            return pd.DataFrame(columns=COLUMNAS_NOTAS)
        df = pd.read_csv(lugar, sep=";", encoding="utf-8-sig", dtype=str, keep_default_na=False)
    else:
        guardado = _notas_cache.get(id(lugar))
        if guardado and time.monotonic() - guardado[0] < SEGUNDOS_CACHE:
            valores = guardado[1]
        else:
            valores = lugar.get_all_values()
            _notas_cache[id(lugar)] = (time.monotonic(), valores)
        if not valores:
            return pd.DataFrame(columns=COLUMNAS_NOTAS)
        filas = [f + [""] * (len(valores[0]) - len(f)) for f in valores[1:]]
        df = pd.DataFrame(filas, columns=valores[0], dtype=str)
    return df.reindex(columns=COLUMNAS_NOTAS, fill_value="").iloc[::-1].reset_index(drop=True)


def guardar_nota(usuario: str, texto: str, archivo=None) -> dict:
    """Guarda una nota nueva y la devuelve (con su id, para poder mostrarla después)."""
    import uuid

    nota = {"id": uuid.uuid4().hex[:10], "fecha": ahora().strftime(FORMATO_FECHA), "usuario": usuario, "nota": texto.strip()}
    lugar = _lugar_notas(archivo, crear=True)
    if isinstance(lugar, Path):
        lugar.parent.mkdir(parents=True, exist_ok=True)
        nuevo = not lugar.exists()
        with open(lugar, "a", newline="", encoding="utf-8-sig" if nuevo else "utf-8") as f:
            w = csv.DictWriter(f, fieldnames=COLUMNAS_NOTAS, delimiter=";")
            if nuevo:
                w.writeheader()
            w.writerow(nota)
    else:
        if not _encabezado_igual(lugar, COLUMNAS_NOTAS):
            lugar.update([COLUMNAS_NOTAS], "A1", value_input_option="RAW")
            _encabezados_ok.add((_id_de(lugar), tuple(COLUMNAS_NOTAS)))
        lugar.append_rows([[nota[c] for c in COLUMNAS_NOTAS]], value_input_option="RAW")
        _notas_cache.clear()
    return nota


def borrar_nota(id_nota: str, archivo=None) -> None:
    """Borra una nota (cuando Omar ya aplicó el cambio)."""
    lugar = _lugar_notas(archivo)
    if lugar is None:
        return
    _notas_cache.clear()  # se lee la lista al día antes de reescribirla
    df = leer_notas(archivo).iloc[::-1]
    df = df[df["id"] != id_nota]
    if isinstance(lugar, Path):
        df.to_csv(lugar, sep=";", index=False, encoding="utf-8-sig")
    else:
        lugar.clear()
        lugar.update([COLUMNAS_NOTAS] + df.values.tolist(), "A1", value_input_option="RAW")
        _notas_cache.clear()


# ------------------------------------------------------------ búsquedas del asistente ("más buscados de la semana")
# Se anota qué se buscó (en minúsculas), cuándo, quién y si encontró algo. Los números (DNI, matrícula,
# códigos) no se anotan. En la PC: registros/busquedas.csv · En la nube: pestaña "Búsquedas" de la planilla.

COLUMNAS_BUSQUEDAS = ["fecha", "usuario", "busqueda", "encontro"]
PESTANA_BUSQUEDAS = "Búsquedas"
ARCHIVO_BUSQUEDAS = CARPETA / "busquedas.csv"


def _lugar_busquedas(crear: bool = False):
    if _planilla is None:
        return ARCHIVO_BUSQUEDAS
    libro = _planilla.spreadsheet
    hoja = _hoja_por_titulo(libro, PESTANA_BUSQUEDAS)
    if hoja is not None:
        return hoja
    return _nueva_pestana(libro, title=PESTANA_BUSQUEDAS, rows=1000, cols=len(COLUMNAS_BUSQUEDAS)) if crear else None


def anotar_busqueda(busqueda: str, usuario: str, encontro: bool) -> bool:
    """Anota una búsqueda. Devuelve False si no se anota (vacía o con números, que pueden ser un DNI)."""
    texto = " ".join(busqueda.lower().split())
    if len(texto) < 2 or any(ch.isdigit() for ch in texto):
        return False
    fila = [ahora().strftime(FORMATO_FECHA), usuario or "", texto, "Sí" if encontro else "No"]
    lugar = _lugar_busquedas(crear=True)
    if isinstance(lugar, Path):
        lugar.parent.mkdir(parents=True, exist_ok=True)
        nuevo = not lugar.exists()
        with open(lugar, "a", newline="", encoding="utf-8-sig" if nuevo else "utf-8") as f:
            w = csv.writer(f, delimiter=";")
            if nuevo:
                w.writerow(COLUMNAS_BUSQUEDAS)
            w.writerow(fila)
    else:
        if not _encabezado_igual(lugar, COLUMNAS_BUSQUEDAS):
            lugar.update([COLUMNAS_BUSQUEDAS], "A1", value_input_option="RAW")
            _encabezados_ok.add((_id_de(lugar), tuple(COLUMNAS_BUSQUEDAS)))
        lugar.append_rows([fila], value_input_option="RAW")
    return True


def leer_busquedas() -> pd.DataFrame:
    lugar = _lugar_busquedas()
    if lugar is None or (isinstance(lugar, Path) and not lugar.exists()):
        return pd.DataFrame(columns=COLUMNAS_BUSQUEDAS)
    if isinstance(lugar, Path):
        df = pd.read_csv(lugar, sep=";", encoding="utf-8-sig", dtype=str, keep_default_na=False)
    else:
        valores = lugar.get_all_values()
        if not valores:
            return pd.DataFrame(columns=COLUMNAS_BUSQUEDAS)
        df = pd.DataFrame([f + [""] * (len(valores[0]) - len(f)) for f in valores[1:]], columns=valores[0], dtype=str)
    return df.reindex(columns=COLUMNAS_BUSQUEDAS, fill_value="")


def mas_buscados(df: pd.DataFrame, dias: int = 7, hoy: datetime | None = None, tope: int = 10) -> dict:
    """Lo más buscado en los últimos `dias` días: {"todas": [(texto, veces)], "sin_resultado": [(texto, veces)], "total": n}."""
    hoy = hoy or ahora()
    fechas = pd.to_datetime(df["fecha"], format=FORMATO_FECHA, errors="coerce")
    reciente = df[fechas >= hoy - pd.Timedelta(days=dias)]
    cuenta = lambda d: [(t, int(n)) for t, n in d["busqueda"].value_counts().head(tope).items()]
    return {"todas": cuenta(reciente), "sin_resultado": cuenta(reciente[reciente["encontro"] == "No"]),
            "total": len(reciente)}


DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]


# Agrupar por día (pedido de Edu, 2/12/2026): "Hoy", "Ayer", "Lunes 30/11"... para no deslizar tanto.
def nombre_del_dia(dia, hoy) -> str:
    """'Hoy', 'Ayer' o 'Lunes 30/11' (con el año si no es este año)."""
    if dia == hoy:
        return "Hoy"
    if (hoy - dia).days == 1:
        return "Ayer"
    texto = f"{DIAS[dia.weekday()].capitalize()} {dia:%d/%m}"
    return texto if dia.year == hoy.year else f"{texto}/{dia:%Y}"


def por_dia(vista, columna: str = "fecha_registro") -> list[tuple[str, object]]:
    """Agrupa los registros por el día de `columna` (lo más nuevo primero): [("Hoy", filas), ("Ayer", filas), ...]."""
    dias = pd.to_datetime(vista[columna].astype(str).str[:10], format="%d/%m/%Y", errors="coerce").dt.date
    hoy = ahora().date()
    grupos = []
    for dia in sorted(set(dias.dropna()), reverse=True):
        grupos.append((nombre_del_dia(dia, hoy), vista[dias == dia]))
    sin_fecha = vista[dias.isna()]
    if not sin_fecha.empty:
        grupos.append(("Sin fecha", sin_fecha))
    return grupos


def rango_de_fechas(fechas) -> str:
    """Ej.: 'desde el domingo 22/11 al viernes 27/11' (o 'del domingo 22/11' si es un solo día).
    `fechas` son textos con el formato de FORMATO_FECHA; los que no se entienden se ignoran."""
    dias = pd.to_datetime(pd.Series(list(fechas), dtype=str), format=FORMATO_FECHA, errors="coerce").dropna()
    if dias.empty:
        return ""
    desde, hasta = dias.min(), dias.max()
    texto = lambda d: f"{DIAS[d.weekday()]} {d:%d/%m}"
    if desde.date() == hasta.date():
        return f"del {texto(desde)}"
    return f"desde el {texto(desde)} al {texto(hasta)}"


VIOLETA = "8B5A9E"  # el mismo violeta de la app (.streamlit/config.toml)


@por_tabla()
def a_excel(df: pd.DataFrame, titulo: str = "") -> bytes:
    """Convierte la tabla a un archivo Excel (.xlsx) en memoria, para descargar.
    Si hay título, va en la primera fila, destacado en violeta, y la tabla empieza en la fila 3."""
    from openpyxl.styles import Alignment, Font, PatternFill

    buffer = io.BytesIO()
    inicio = 2 if titulo else 0  # filas que quedan arriba de la tabla
    with pd.ExcelWriter(buffer, engine="openpyxl") as xl:
        df.to_excel(xl, index=False, sheet_name="Registros", startrow=inicio)
        hoja = xl.sheets["Registros"]
        for i, col in enumerate(df.columns, start=1):
            ancho = max([len(str(col))] + [len(str(v)) for v in df[col].head(200)]) + 2
            hoja.column_dimensions[hoja.cell(row=1, column=i).column_letter].width = min(ancho, 45)
        # Todo como texto: así Excel no muestra el GTIN o la serie como 7,79531E+12 ni borra el 0 de adelante.
        for fila in hoja.iter_rows(min_row=inicio + 2):
            for celda in fila:
                celda.number_format = "@"
        if titulo:
            ultima = max(len(df.columns), 1)
            hoja.merge_cells(start_row=1, start_column=1, end_row=1, end_column=ultima)
            celda = hoja.cell(row=1, column=1, value=titulo)
            celda.font = Font(size=16, bold=True, color="FFFFFF")
            celda.fill = PatternFill("solid", fgColor=VIOLETA)
            celda.alignment = Alignment(horizontal="left", vertical="center", indent=1)
            hoja.row_dimensions[1].height = 30
            for c in range(1, len(df.columns) + 1):  # títulos de columna en violeta clarito
                hoja.cell(row=inicio + 1, column=c).fill = PatternFill("solid", fgColor="E9DDEE")
        hoja.freeze_panes = hoja.cell(row=inicio + 2, column=1)
    return buffer.getvalue()


# ------------------------------------------------------------ carteles impresos (sección 🏷️ Gestión de Precios)
# Sin usuario: solo la fecha y hora, el código y el nombre del cartel (pedido de Edu, 29/11/2026).
COLUMNAS_IMPRESOS = ["fecha", "codigo", "nombre", "cantidad", "usuario"]  # usuario: desde 4/12/2026
PESTANA_IMPRESOS = "Carteles impresos"
ARCHIVO_IMPRESOS = CARPETA / "carteles_impresos.csv"


def _lugar_impresos(crear: bool = False):
    if _planilla is None:
        return ARCHIVO_IMPRESOS
    libro = _planilla.spreadsheet
    hoja = _hoja_por_titulo(libro, PESTANA_IMPRESOS)
    if hoja is not None:
        return hoja
    return _nueva_pestana(libro, title=PESTANA_IMPRESOS, rows=1000, cols=len(COLUMNAS_IMPRESOS)) if crear else None


def anotar_impresos(carteles: list[tuple[str, str, int]], usuario: str = "") -> None:
    _en_segundo_plano(_anotar_impresos, carteles, usuario)


def _anotar_impresos(carteles: list[tuple[str, str, int]], usuario: str = "") -> None:
    """Anota los carteles descargados para imprimir: [(código, nombre, cantidad), ...] y quién los bajó."""
    if not carteles:
        return
    fecha = ahora().strftime(FORMATO_FECHA)
    filas = [[fecha, codigo, nombre, str(cantidad), usuario] for codigo, nombre, cantidad in carteles]
    lugar = _lugar_impresos(crear=True)
    if isinstance(lugar, Path):
        lugar.parent.mkdir(parents=True, exist_ok=True)
        if lugar.exists():  # un archivo viejo (sin la columna usuario): se le agrega la columna
            viejo = pd.read_csv(lugar, sep=";", encoding="utf-8-sig", dtype=str, keep_default_na=False)
            if list(viejo.columns) != COLUMNAS_IMPRESOS:
                viejo.reindex(columns=COLUMNAS_IMPRESOS, fill_value="").to_csv(lugar, sep=";", index=False,
                                                                              encoding="utf-8-sig")
        nuevo = not lugar.exists()
        with open(lugar, "a", newline="", encoding="utf-8-sig" if nuevo else "utf-8") as f:
            w = csv.writer(f, delimiter=";")
            if nuevo:
                w.writerow(COLUMNAS_IMPRESOS)
            w.writerows(filas)
    else:
        if lugar.row_values(1) != COLUMNAS_IMPRESOS:
            if lugar.col_count < len(COLUMNAS_IMPRESOS):  # la pestaña vieja tenía 4 columnas
                lugar.add_cols(len(COLUMNAS_IMPRESOS) - lugar.col_count)
            lugar.update([COLUMNAS_IMPRESOS], "A1", value_input_option="RAW")
        lugar.append_rows(filas, value_input_option="RAW")


def leer_impresos() -> pd.DataFrame:
    lugar = _lugar_impresos()
    if lugar is None or (isinstance(lugar, Path) and not lugar.exists()):
        return pd.DataFrame(columns=COLUMNAS_IMPRESOS)
    if isinstance(lugar, Path):
        df = pd.read_csv(lugar, sep=";", encoding="utf-8-sig", dtype=str, keep_default_na=False)
    else:
        valores = lugar.get_all_values()
        if not valores:
            return pd.DataFrame(columns=COLUMNAS_IMPRESOS)
        ancho = len(valores[0])
        df = pd.DataFrame([(f + [""] * ancho)[:ancho] for f in valores[1:]], columns=valores[0], dtype=str)
    return df.reindex(columns=COLUMNAS_IMPRESOS, fill_value="")


# ------------------------------------------------------------ escaneados sin precio (Edu, 30/12/2026)
# Lo que se escanea y no tiene precio queda anotado, solo para la lista "Productos sin precio" de Omar.
COLUMNAS_SIN_PRECIO = ["fecha", "codigo", "nombre", "usuario"]
PESTANA_SIN_PRECIO = "Escaneados sin precio"
ARCHIVO_SIN_PRECIO = CARPETA / "escaneados_sin_precio.csv"


def _lugar_sin_precio(crear: bool = False):
    if _planilla is None:
        return ARCHIVO_SIN_PRECIO
    libro = _planilla.spreadsheet
    hoja = _hoja_por_titulo(libro, PESTANA_SIN_PRECIO)
    if hoja is not None:
        return hoja
    return _nueva_pestana(libro, title=PESTANA_SIN_PRECIO, rows=1000, cols=len(COLUMNAS_SIN_PRECIO)) if crear else None


def anotar_sin_precio(codigo: str, nombre: str = "", usuario: str = "") -> None:
    _en_segundo_plano(_anotar_sin_precio, codigo, nombre, usuario)


def _anotar_sin_precio(codigo: str, nombre: str = "", usuario: str = "") -> None:
    fila = [ahora().strftime(FORMATO_FECHA), codigo, nombre, usuario]
    lugar = _lugar_sin_precio(crear=True)
    if isinstance(lugar, Path):
        lugar.parent.mkdir(parents=True, exist_ok=True)
        nuevo = not lugar.exists()
        with open(lugar, "a", newline="", encoding="utf-8-sig" if nuevo else "utf-8") as f:
            w = csv.writer(f, delimiter=";")
            if nuevo:
                w.writerow(COLUMNAS_SIN_PRECIO)
            w.writerow(fila)
    else:
        if not lugar.row_values(1):
            lugar.update([COLUMNAS_SIN_PRECIO], "A1", value_input_option="RAW")
        lugar.append_rows([fila], value_input_option="RAW")


def leer_sin_precio() -> pd.DataFrame:
    lugar = _lugar_sin_precio()
    if lugar is None or (isinstance(lugar, Path) and not lugar.exists()):
        return pd.DataFrame(columns=COLUMNAS_SIN_PRECIO)
    if isinstance(lugar, Path):
        df = pd.read_csv(lugar, sep=";", encoding="utf-8-sig", dtype=str, keep_default_na=False)
    else:
        valores = lugar.get_all_values()
        if not valores:
            return pd.DataFrame(columns=COLUMNAS_SIN_PRECIO)
        ancho = len(valores[0])
        df = pd.DataFrame([(f + [""] * ancho)[:ancho] for f in valores[1:]], columns=valores[0], dtype=str)
    return df.reindex(columns=COLUMNAS_SIN_PRECIO, fill_value="")


# ------------------------------------------------------------ carteles vencidos (referencia de "Carteles a retirar")
# Edu (10/12/2026): las ofertas vencidas se guardan, aunque se reemplace el Excel, para ver
# "Vencieron el 07/12" como referencia. Una fila por oferta; las de más de 7 días se borran al anotar.
# Edu (13/12/2026): cada vencimiento tiene su botón activo una semana desde que vence (antes eran 30 días).
COLUMNAS_VENCIDOS = ["hasta", "codigo", "producto", "presentacion", "laboratorio", "oferta"]
PESTANA_VENCIDOS = "Carteles vencidos"
ARCHIVO_VENCIDOS = CARPETA / "carteles_vencidos.csv"
DIAS_VENCIDOS = 7


def _lugar_vencidos(crear: bool = False):
    if _planilla is None:
        return ARCHIVO_VENCIDOS
    libro = _planilla.spreadsheet
    hoja = _hoja_por_titulo(libro, PESTANA_VENCIDOS)
    if hoja is not None:
        return hoja
    return _nueva_pestana(libro, title=PESTANA_VENCIDOS, rows=1000, cols=len(COLUMNAS_VENCIDOS)) if crear else None


_vencidos_cache = _CacheLecturas()


def _filas_vencidos(lugar) -> list[list[str]]:
    if lugar is None:
        return []
    if isinstance(lugar, Path):
        if not lugar.exists():
            return []
        df = pd.read_csv(lugar, sep=";", encoding="utf-8-sig", dtype=str, keep_default_na=False)
        return df.reindex(columns=COLUMNAS_VENCIDOS, fill_value="").values.tolist()
    valores = _valores_sin_esperar(lugar, _vencidos_cache)[1:]
    n = len(COLUMNAS_VENCIDOS)
    return [(f + [""] * n)[:n] for f in valores if any(f)]


def _vigentes_vencidos(filas: list[list[str]], hoy_) -> list[list[str]]:
    """Solo las de la última semana (y que ya vencieron o vencen hoy)."""
    salida = []
    for f in filas:
        try:
            d = datetime.strptime(f[0], "%Y-%m-%d").date()
        except ValueError:
            continue
        if 0 <= (hoy_ - d).days <= DIAS_VENCIDOS:
            salida.append(f)
    return salida


def anotar_vencidos_aparte(ofertas_vencidas: list) -> None:
    """Abrir "Carteles a retirar" no espera a Google: se anota en segundo plano, con reintentos (27/12/2026)."""
    _en_segundo_plano(con_reintentos(anotar_vencidos), [tuple(o) for o in ofertas_vencidas])


def anotar_vencidos(ofertas_vencidas: list[tuple[str, str, str, str, str, str]]) -> int:
    """Guarda [(hasta ISO, código, producto, presentación, laboratorio, oferta), ...] sin repetir; borra las de más de
    7 días. Devuelve cuántas nuevas anotó."""
    hoy_ = ahora().date()
    lugar = _lugar_vencidos(crear=True)
    viejas = _filas_vencidos(lugar)
    filas = _vigentes_vencidos(viejas, hoy_)
    claves = {tuple(f[:4]) for f in filas}
    nuevas = []
    for o in _vigentes_vencidos([list(o) for o in ofertas_vencidas], hoy_):
        if tuple(o[:4]) not in claves:
            claves.add(tuple(o[:4]))
            nuevas.append(o)
    if not nuevas and len(filas) == len(viejas):
        return 0
    todas = filas + nuevas
    if isinstance(lugar, Path):
        lugar.parent.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(todas, columns=COLUMNAS_VENCIDOS).to_csv(lugar, sep=";", index=False, encoding="utf-8-sig")
    else:
        lugar.clear()
        lugar.update([COLUMNAS_VENCIDOS] + todas, "A1", value_input_option="RAW")
        _vencidos_cache.clear()
    return len(nuevas)


def leer_vencidos() -> list[list[str]]:
    """Las guardadas de la última semana: [hasta ISO, código, producto, presentación, laboratorio, oferta]."""
    try:
        return _vigentes_vencidos(_filas_vencidos(_lugar_vencidos()), ahora().date())
    except Exception:
        return []


# ------------------------------------------------------------ borradores de precios (🏷️ Gestión de Precios)
# Pedido de Edu (30/11/2026): cualquiera del equipo propone crear o corregir un artículo y su precio.
# Queda como "borrador" hasta que Edu lo valida: recién ahí pasa a la lista final (los carteles lo usan).
# En la PC: registros/precios_borradores.csv · En la nube: pestaña "Precios borradores" de la planilla.
COLUMNAS_BORRADORES = ["id", "fecha", "propuso", "codigo", "producto", "presentacion", "laboratorio", "oferta",
                       "descuento", "precio", "desde", "hasta", "nota", "estado", "validado_el"]
PESTANA_BORRADORES = "Precios borradores"
ARCHIVO_BORRADORES = CARPETA / "precios_borradores.csv"
BORRADOR, APROBADO, RECHAZADO = "borrador", "aprobado", "rechazado"
# Precio regular de una acción de laboratorio cargado por el equipo (Omar, 5/12/2026): se usa enseguida en los
# carteles, todo el tiempo que haga falta, y le llega a Omar para confirmarlo (o corregirlo y aprobarlo).
TEMPORAL = "temporal"


def _lugar_borradores(crear: bool = False):
    if _planilla is None:
        return ARCHIVO_BORRADORES
    libro = _planilla.spreadsheet
    hoja = _hoja_por_titulo(libro, PESTANA_BORRADORES)
    if hoja is not None:
        return hoja
    return _nueva_pestana(libro, title=PESTANA_BORRADORES, rows=500, cols=len(COLUMNAS_BORRADORES)) if crear else None


_borradores_cache = _CacheLecturas()


def _valores_sin_esperar(lugar, cache: dict) -> list:
    """Lee una pestaña de Google sin hacer esperar a nadie (27/12/2026): si se leyó hace menos de 15 s se usa eso; si
    se leyó hace menos de 45 s se muestra eso AL INSTANTE y se actualiza en segundo plano (la próxima pantalla ya
    lo trae al día). Solo la primera vez, o después de grabar algo, se espera a Google."""
    import threading

    clave = id(lugar)
    guardado = cache.get(clave)
    ahora_ = time.monotonic()
    if guardado and ahora_ - guardado["t"] < SEGUNDOS_CACHE:
        return guardado["valores"]
    if guardado and ahora_ - guardado["t"] < 45:
        if not guardado.get("pidiendo"):
            guardado["pidiendo"] = True

            def refrescar():
                global LECTURAS_GOOGLE
                try:
                    gen = getattr(cache, "gen", 0)
                    LECTURAS_GOOGLE += 1
                    nuevos = lugar.get_all_values()
                    if getattr(cache, "gen", 0) == gen:  # si grabaron mientras tanto, este dato ya es viejo
                        cache[clave] = {"t": time.monotonic(), "valores": nuevos}
                except Exception:
                    guardado["pidiendo"] = False

            threading.Thread(target=refrescar, daemon=True).start()
        return guardado["valores"]
    global LECTURAS_GOOGLE
    LECTURAS_GOOGLE += 1
    valores = lugar.get_all_values()
    cache[clave] = {"t": time.monotonic(), "valores": valores}
    return valores


def leer_borradores() -> pd.DataFrame:
    """Todos los borradores (en el orden en que se cargaron)."""
    lugar = _lugar_borradores()
    if lugar is None or (isinstance(lugar, Path) and not lugar.exists()):
        return pd.DataFrame(columns=COLUMNAS_BORRADORES)
    if isinstance(lugar, Path):
        df = pd.read_csv(lugar, sep=";", encoding="utf-8-sig", dtype=str, keep_default_na=False)
    else:
        valores = _valores_sin_esperar(lugar, _borradores_cache)
        if not valores:
            return pd.DataFrame(columns=COLUMNAS_BORRADORES)
        df = pd.DataFrame([f + [""] * (len(valores[0]) - len(f)) for f in valores[1:]], columns=valores[0], dtype=str)
    return df.reindex(columns=COLUMNAS_BORRADORES, fill_value="").reset_index(drop=True)


def guardar_borrador(datos: dict, estado: str = BORRADOR) -> dict:
    """Guarda una propuesta nueva (estado "borrador", o "temporal") y la devuelve con su id y fecha."""
    import uuid

    fila = {c: str(datos.get(c, "") if datos.get(c) is not None else "") for c in COLUMNAS_BORRADORES}
    fila.update(id=uuid.uuid4().hex[:10], fecha=ahora().strftime(FORMATO_FECHA), estado=estado, validado_el="")
    _anotar_cambios_de([fila], fila["propuso"], "Cargó precio" if estado == TEMPORAL else "Propuso precio")
    lugar = _lugar_borradores(crear=True)
    if isinstance(lugar, Path):
        lugar.parent.mkdir(parents=True, exist_ok=True)
        nuevo = not lugar.exists()
        with open(lugar, "a", newline="", encoding="utf-8-sig" if nuevo else "utf-8") as f:
            w = csv.DictWriter(f, fieldnames=COLUMNAS_BORRADORES, delimiter=";")
            if nuevo:
                w.writeheader()
            w.writerow(fila)
    else:
        if not _encabezado_igual(lugar, COLUMNAS_BORRADORES):
            lugar.update([COLUMNAS_BORRADORES], "A1", value_input_option="RAW")
            _encabezados_ok.add((_id_de(lugar), tuple(COLUMNAS_BORRADORES)))
        lugar.append_rows([[fila[c] for c in COLUMNAS_BORRADORES]], value_input_option="RAW")
        _borradores_cache.clear()
    return fila


def guardar_aprobados(lista: list[dict], valido: str) -> int:
    """Guarda de una vez varios precios ya aprobados por Omar (lista final), con una sola escritura.

    Pedido de Omar (11/12/2026): "Lista a confirmar". Cada dict lleva las columnas de borradores.
    """
    import uuid

    if not lista:
        return 0
    ahora_ = ahora().strftime(FORMATO_FECHA)
    filas = []
    for datos in lista:
        fila = {c: str(datos.get(c, "") if datos.get(c) is not None else "") for c in COLUMNAS_BORRADORES}
        fila.update(id=uuid.uuid4().hex[:10], fecha=ahora_, propuso=valido, estado=APROBADO, validado_el=ahora_)
        filas.append(fila)
    _anotar_cambios_de(filas, valido, "Precio aprobado")
    lugar = _lugar_borradores(crear=True)
    if isinstance(lugar, Path):
        lugar.parent.mkdir(parents=True, exist_ok=True)
        nuevo = not lugar.exists()
        with open(lugar, "a", newline="", encoding="utf-8-sig" if nuevo else "utf-8") as f:
            w = csv.DictWriter(f, fieldnames=COLUMNAS_BORRADORES, delimiter=";")
            if nuevo:
                w.writeheader()
            w.writerows(filas)
    else:
        if not _encabezado_igual(lugar, COLUMNAS_BORRADORES):
            lugar.update([COLUMNAS_BORRADORES], "A1", value_input_option="RAW")
            _encabezados_ok.add((_id_de(lugar), tuple(COLUMNAS_BORRADORES)))
        lugar.append_rows([[f[c] for c in COLUMNAS_BORRADORES] for f in filas], value_input_option="RAW")
        _borradores_cache.clear()
    return len(filas)


def cambiar_borrador(id_borrador: str, estado: str, cambios: dict | None = None, persona: str = "") -> None:
    """Edu aprueba, rechaza o vuelve a borrador una propuesta (y puede corregirle el precio antes)."""
    lugar = _lugar_borradores()
    if lugar is None:
        return
    _borradores_cache.clear()  # antes de reescribir la lista se lee lo que hay AHORA en Google
    df = leer_borradores()
    fila = df["id"] == id_borrador
    if not fila.any():
        return
    if "precio" in (cambios or {}):
        previo = df[fila].iloc[0]
        _anotar_cambios_de([{**previo.to_dict(), "precio": cambios["precio"]}], persona or "Omar",
                           "Corrigió precio", anterior=str(previo["precio"]))
    for col, valor in (cambios or {}).items():
        if col in COLUMNAS_BORRADORES:
            df.loc[fila, col] = "" if valor is None else str(valor)
    df.loc[fila, "estado"] = estado
    df.loc[fila, "validado_el"] = ahora().strftime(FORMATO_FECHA) if estado != BORRADOR else ""
    df = df.fillna("").astype(str)
    if isinstance(lugar, Path):
        df.to_csv(lugar, sep=";", index=False, encoding="utf-8-sig")
    else:
        lugar.clear()
        lugar.update([COLUMNAS_BORRADORES] + df.values.tolist(), "A1", value_input_option="RAW")
        _borradores_cache.clear()


# ------------------------------------------------------------ pedidos y novedades para Germán
# Pedido de Edu (30/11/2026): cualquiera del equipo le manda a Germán (Repo/Carga) un faltante, un pedido
# de reposición, una sugerencia o una incidencia. Germán entra con su contraseña, le va marcando el estado
# (visto, en proceso, procesado, finalizado), lo archiva o lo elimina.
# En la PC: registros/pedidos_german.csv · En la nube: pestaña "Pedidos Germán" de la planilla.
COLUMNAS_PEDIDOS = ["id", "fecha", "usuario", "puesto", "tipo", "mensaje", "estado", "cambio_el", "finalizado_el",
                    "archivado_el", "area", "procesa", "foto", "urgente", "respuesta", "respuesta_el", "leido_el",
                    "confirmado_el", "recordado_el", "agregado", "agregado_el", "estrella"]
# "respuesta" y "respuesta_el": la línea con que Germán le contesta a quien reportó (se ve en el chat de esa persona).
# "leido_el": cuándo la persona vio en su chat el último cambio de estado o respuesta (apaga la campanita; Edu, 27/12/2026).
# "confirmado_el": la persona tocó "Sí, se resolvió". "recordado_el": cuándo le recordó a Germán (máximo una vez por día).
# "agregado" y "agregado_el": datos que la persona sumó después a un reporte ya enviado (cada uno con su fecha y hora).
# "urgente": "si" cuando Germán lo tilda 🚨 Urgente (pedido de Edu, 4/12/2026).
# "area" y "procesa": a qué área de la empresa lo derivó Germán y quién lo está procesando o una observación
# (pedido de Edu, 30/11/2026: se cargan al ponerlo 🔧 En proceso).
# "foto": la foto adjunta, achicada (como una miniatura) y guardada como texto en la misma fila (elección de Edu,
# 30/11/2026). Se borra junto con el pedido. Una celda de Google Sheets admite hasta 50.000 letras.
MAXIMO_FOTO = 45000
PESTANA_PEDIDOS = "Pedidos Germán"
ARCHIVO_PEDIDOS = CARPETA / "pedidos_german.csv"
NUEVO, VISTO, EN_PROCESO, PROCESADO, FINALIZADO = "nuevo", "visto", "en proceso", "procesado", "finalizado"
ESTADOS_PEDIDO = [NUEVO, VISTO, EN_PROCESO, PROCESADO, FINALIZADO]
# Archivar no es un estado: el pedido guarda el suyo (casi siempre "finalizado") y se anota archivado_el.


# Google a veces contesta "probá de nuevo" (límite de lecturas por minuto o un corte momentáneo). En vez de que se
# caiga la app, se reintenta unas veces esperando un poco más cada vez (pedido de Edu, 7/12/2026).
ESPERAS_REINTENTO = (1.5, 4, 8)
_CODIGOS_REINTENTO = {408, 429, 500, 502, 503, 504}


class PlanillaOcupada(RuntimeError):
    """La planilla de Google no respondió después de reintentar: lo cargado no se guardó."""


def _se_puede_reintentar(error: Exception) -> bool:
    try:
        from gspread.exceptions import APIError
    except Exception:  # sin gspread (versión local): nada que reintentar
        return False
    if isinstance(error, APIError):
        codigo = getattr(getattr(error, "response", None), "status_code", None)
        return codigo is None or codigo in _CODIGOS_REINTENTO
    return isinstance(error, (ConnectionError, TimeoutError))


def con_reintentos(funcion):
    """Decorador: si Google falla por un rato, espera y vuelve a probar; si sigue, avisa con PlanillaOcupada."""
    import functools

    @functools.wraps(funcion)
    def envoltura(*args, **kwargs):
        for espera in (*ESPERAS_REINTENTO, None):
            try:
                return funcion(*args, **kwargs)
            except Exception as error:
                if not _se_puede_reintentar(error):
                    raise
                if espera is None:
                    raise PlanillaOcupada(str(error)) from error
                time.sleep(espera)

    return envoltura


def _lugar_pedidos(crear: bool = False):
    if _planilla is None:
        return ARCHIVO_PEDIDOS
    libro = _planilla.spreadsheet
    hoja = _hoja_por_titulo(libro, PESTANA_PEDIDOS)
    if hoja is not None:
        return hoja
    return _nueva_pestana(libro, title=PESTANA_PEDIDOS, rows=500, cols=len(COLUMNAS_PEDIDOS)) if crear else None


@con_reintentos
def leer_pedidos() -> pd.DataFrame:
    """Todos los pedidos, en el orden en que se mandaron (el más viejo primero)."""
    lugar = _lugar_pedidos()
    if lugar is None or (isinstance(lugar, Path) and not lugar.exists()):
        return pd.DataFrame(columns=COLUMNAS_PEDIDOS)
    if isinstance(lugar, Path):
        df = pd.read_csv(lugar, sep=";", encoding="utf-8-sig", dtype=str, keep_default_na=False)
    else:
        valores = lugar.get_all_values()
        if not valores:
            return pd.DataFrame(columns=COLUMNAS_PEDIDOS)
        df = pd.DataFrame([f + [""] * (len(valores[0]) - len(f)) for f in valores[1:]], columns=valores[0], dtype=str)
    # Formato de la primera versión (estados nuevo / hecho / archivado y columna hecho_el): se traduce.
    if "hecho_el" in df.columns and "finalizado_el" not in df.columns:
        df["finalizado_el"] = df["hecho_el"]
    df = df.reindex(columns=COLUMNAS_PEDIDOS, fill_value="").fillna("")
    df.loc[df["estado"].isin(["hecho", "archivado"]), "estado"] = FINALIZADO
    df.loc[~df["estado"].isin(ESTADOS_PEDIDO), "estado"] = NUEVO
    return df.reset_index(drop=True)


@con_reintentos
def _escribir_pedidos(df: pd.DataFrame) -> None:
    lugar = _lugar_pedidos(crear=True)
    df = df.reindex(columns=COLUMNAS_PEDIDOS, fill_value="").fillna("").astype(str)
    if isinstance(lugar, Path):
        lugar.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(lugar, sep=";", index=False, encoding="utf-8-sig")
    else:
        lugar.clear()
        if getattr(lugar, "col_count", len(COLUMNAS_PEDIDOS)) < len(COLUMNAS_PEDIDOS):  # columnas nuevas: se agranda la pestaña
            lugar.resize(cols=len(COLUMNAS_PEDIDOS))
        lugar.update([COLUMNAS_PEDIDOS] + df.values.tolist(), "A1", value_input_option="RAW")


def foto_chica(contenido: bytes) -> str:
    """Achica la foto hasta que entra en una celda de la planilla y la devuelve como texto (JPEG en base64)."""
    import base64

    from PIL import Image, ImageOps

    img = ImageOps.exif_transpose(Image.open(io.BytesIO(contenido))).convert("RGB")
    for lado, calidad in ((640, 60), (520, 55), (420, 50), (320, 45), (240, 40)):
        copia = img.copy()
        copia.thumbnail((lado, lado))
        salida = io.BytesIO()
        copia.save(salida, "JPEG", quality=calidad, optimize=True)
        texto = base64.b64encode(salida.getvalue()).decode("ascii")
        if len(texto) <= MAXIMO_FOTO:
            return texto
    return ""


@con_reintentos
def guardar_pedido(usuario: str, tipo: str, mensaje: str, puesto: str = "", foto: str = "") -> dict:
    """Guarda un pedido nuevo para Germán (con la fecha, quién lo mandó, su puesto y la foto chica) y lo devuelve."""
    import uuid

    fila = {c: "" for c in COLUMNAS_PEDIDOS}
    fila.update(id=uuid.uuid4().hex[:10], fecha=ahora().strftime(FORMATO_FECHA), usuario=usuario, puesto=puesto,
                tipo=tipo, mensaje=mensaje.strip(), estado=NUEVO, foto=foto)
    lugar = _lugar_pedidos(crear=True)
    # Pestaña o archivo de una versión anterior (otras columnas): se pasa al formato nuevo sin perder nada.
    if isinstance(lugar, Path):
        viejo = lugar.exists() and lugar.read_text(encoding="utf-8-sig").split("\n", 1)[0].strip() != ";".join(COLUMNAS_PEDIDOS)
    else:
        primera = lugar.row_values(1)
        viejo = bool(primera) and primera != COLUMNAS_PEDIDOS
    if viejo:
        _escribir_pedidos(leer_pedidos())
    if isinstance(lugar, Path):
        lugar.parent.mkdir(parents=True, exist_ok=True)
        nuevo = not lugar.exists()
        with open(lugar, "a", newline="", encoding="utf-8-sig" if nuevo else "utf-8") as f:
            w = csv.DictWriter(f, fieldnames=COLUMNAS_PEDIDOS, delimiter=";")
            if nuevo:
                w.writeheader()
            w.writerow(fila)
    else:
        if viejo or primera != COLUMNAS_PEDIDOS:
            lugar.update([COLUMNAS_PEDIDOS], "A1", value_input_option="RAW")
        lugar.append_rows([[fila[c] for c in COLUMNAS_PEDIDOS]], value_input_option="RAW")
    return fila


def cambiar_estado_pedidos(ids: list[str], estado: str) -> int:
    """Germán marca visto, en proceso, procesado o finalizado (o lo vuelve a nuevo). Devuelve cuántos cambió."""
    if estado not in ESTADOS_PEDIDO:
        raise ValueError(f"Estado desconocido: {estado}")
    df = leer_pedidos()
    filas = df["id"].isin(list(ids))
    if not filas.any():
        return 0
    cuando = ahora().strftime(FORMATO_FECHA)
    df.loc[filas, "estado"] = estado
    df.loc[filas, "cambio_el"] = cuando if estado != NUEVO else ""
    df.loc[filas, "finalizado_el"] = cuando if estado == FINALIZADO else ""
    _escribir_pedidos(df)
    if estado == FINALIZADO and "foto" in df.columns:  # la foto de Drive queda "finalizada": ya se puede limpiar
        try:
            import fotos_reportes
            for _id, _foto in zip(df.loc[filas, "id"], df.loc[filas, "foto"]):
                if _foto == fotos_reportes.MARCA:
                    fotos_reportes.finalizada(_id)
            # Recibos de sueldo: se borran solos al finalizar el reclamo; de paso se reintentan los que quedaron
            fotos_reportes.reintentar_borrados(list(df.loc[df["estado"] == FINALIZADO, "id"]))
        except Exception:
            pass  # la foto es un extra: nunca frena el cambio de estado
    return int(filas.sum())


def anotar_proceso(id_pedido: str, area: str, procesa: str) -> bool:
    """Guarda el área a la que se derivó el pedido y quién lo procesa (o una observación)."""
    df = leer_pedidos()
    fila = df["id"] == id_pedido
    if not fila.any():
        return False
    df.loc[fila, "area"] = (area or "").strip()
    df.loc[fila, "procesa"] = (procesa or "").strip()
    _escribir_pedidos(df)
    return True


def marcar_urgente(id_pedido: str, urgente: bool) -> bool:
    """🚨 Germán tilda (o destilda) un reporte como urgente."""
    df = leer_pedidos()
    fila = df["id"] == id_pedido
    if not fila.any():
        return False
    df.loc[fila, "urgente"] = "si" if urgente else ""
    _escribir_pedidos(df)
    return True


def aplicar_en_memoria(df: pd.DataFrame, id_pedido: str, respuesta: str = "", estado: str = "", urgente: bool | None = None,
                       estrella: bool | None = None, area: str | None = None, procesa: str | None = None) -> bool:
    """Aplica a la tabla (en memoria) lo que se tildó en un reporte. Lo usa resolver_reporte para guardar y la bandeja para
    mostrar el cambio ya hecho mientras la planilla de Google todavía se está escribiendo."""
    if estado and estado not in ESTADOS_PEDIDO:
        raise ValueError(f"Estado desconocido: {estado}")
    fila = df["id"] == id_pedido
    if not fila.any():
        return False
    cuando = ahora().strftime(FORMATO_FECHA)
    respuesta = (respuesta or "").strip()
    if respuesta:
        df.loc[fila, "respuesta"] = respuesta
        df.loc[fila, "respuesta_el"] = cuando
        if not estado and (df.loc[fila, "estado"] == NUEVO).any():
            df.loc[fila & (df["estado"] == NUEVO), "estado"] = VISTO
            df.loc[fila & (df["cambio_el"] == ""), "cambio_el"] = cuando
    if estado:
        df.loc[fila, "estado"] = estado
        df.loc[fila, "cambio_el"] = cuando if estado != NUEVO else ""
        df.loc[fila, "finalizado_el"] = cuando if estado == FINALIZADO else ""
    if urgente is not None:
        df.loc[fila, "urgente"] = "si" if urgente else ""
    if estrella is not None:
        df.loc[fila, "estrella"] = "si" if estrella else ""
    if area is not None:
        df.loc[fila, "area"] = area.strip()
    if procesa is not None:
        df.loc[fila, "procesa"] = procesa.strip()
    return True


def resolver_reporte(id_pedido: str, respuesta: str = "", estado: str = "", urgente: bool | None = None,
                     estrella: bool | None = None, area: str | None = None, procesa: str | None = None) -> bool:
    """Bandeja de Germán (27/12/2026): todo lo que se tildó en un reporte se guarda JUNTO, con una sola lectura y una
    sola escritura de la planilla (antes eran hasta 5 idas y vueltas, y por eso la respuesta demoraba).
    Mismas reglas que responder_pedido, cambiar_estado_pedidos, marcar_urgente, marcar_estrella y anotar_proceso."""
    df = leer_pedidos()
    if not aplicar_en_memoria(df, id_pedido, respuesta, estado, urgente, estrella, area, procesa):
        return False
    _escribir_pedidos(df)
    if estado == FINALIZADO:
        try:  # la foto de Drive queda "finalizada" (igual que cambiar_estado_pedidos)
            import fotos_reportes
            if (df.loc[df["id"] == id_pedido, "foto"] == fotos_reportes.MARCA).any():
                fotos_reportes.finalizada(id_pedido)
            fotos_reportes.reintentar_borrados(list(df.loc[df["estado"] == FINALIZADO, "id"]))
        except Exception:
            pass
    return True


def aplicar_cambios_pedidos(cambios: dict[str, dict[str, str]]) -> int:
    """📊 Trabajar con Excel (7/12/2026): varios cambios de una vez, con una sola lectura y escritura de la planilla.
    cambios = {id: {"estado": ..., "urgente": "si"/"", "area": ..., "procesa": ...}}. Hace lo mismo que los botones
    de la bandeja (cambio_el y finalizado_el incluidos). Devuelve cuántos reportes cambió."""
    df = leer_pedidos()
    cuando = ahora().strftime(FORMATO_FECHA)
    tocados = 0
    for id_pedido, campos in cambios.items():
        fila = df["id"] == id_pedido
        if not fila.any():
            continue
        tocados += 1
        estado = campos.get("estado")
        if estado:
            if estado not in ESTADOS_PEDIDO:
                raise ValueError(f"Estado desconocido: {estado}")
            df.loc[fila, "estado"] = estado
            df.loc[fila, "cambio_el"] = cuando if estado != NUEVO else ""
            df.loc[fila, "finalizado_el"] = cuando if estado == FINALIZADO else ""
        if "urgente" in campos:
            df.loc[fila, "urgente"] = "si" if campos["urgente"] else ""
        for col in ("area", "procesa"):
            if col in campos:
                df.loc[fila, col] = (campos[col] or "").strip()
    if tocados:
        _escribir_pedidos(df)
    return tocados


def responder_pedido(id_pedido: str, texto: str) -> bool:
    """Germán le contesta una línea a quien reportó (se ve en el chat de esa persona). Si estaba "nuevo", pasa a "visto"."""
    texto = (texto or "").strip()
    df = leer_pedidos()
    fila = df["id"] == id_pedido
    if not texto or not fila.any():
        return False
    cuando = ahora().strftime(FORMATO_FECHA)
    df.loc[fila, "respuesta"] = texto
    df.loc[fila, "respuesta_el"] = cuando
    if (df.loc[fila, "estado"] == NUEVO).any():
        df.loc[fila & (df["estado"] == NUEVO), "estado"] = VISTO
        df.loc[fila & (df["cambio_el"] == ""), "cambio_el"] = cuando
    _escribir_pedidos(df)
    return True


def _ahora_txt() -> str:
    return ahora().strftime(FORMATO_FECHA)


def confirmar_resuelto(id_pedido: str) -> bool:
    """La persona confirma que el reporte quedó resuelto de verdad (el verde pasa a ser definitivo)."""
    df = leer_pedidos()
    fila = df["id"] == id_pedido
    if not fila.any():
        return False
    df.loc[fila, "confirmado_el"] = _ahora_txt()
    _escribir_pedidos(df)
    return True


def reabrir_por_persona(id_pedido: str) -> bool:
    """La persona dice "Sigue igual": el MISMO reporte vuelve a la bandeja como nuevo (no se crea otro)."""
    df = leer_pedidos()
    fila = df["id"] == id_pedido
    if not fila.any():
        return False
    df.loc[fila, ["estado", "cambio_el", "finalizado_el", "archivado_el", "confirmado_el"]] = [NUEVO, "", "", "", ""]
    df.loc[fila, "agregado"] = df.loc[fila, "agregado"].map(lambda t: (t + " ¦ " if t else "") + f"{_ahora_txt()[:16]}: Sigue igual")
    df.loc[fila, "agregado_el"] = _ahora_txt()
    _escribir_pedidos(df)
    return True


def recordar_pedido(id_pedido: str) -> bool:
    """🔔 Le recuerda a Germán un reporte sin respuesta. Como máximo una vez por día por reporte; devuelve si lo anotó."""
    df = leer_pedidos()
    fila = df["id"] == id_pedido
    if not fila.any():
        return False
    ultimo = str(df.loc[fila, "recordado_el"].iloc[0])
    if ultimo[:10] == _ahora_txt()[:10]:
        return False
    df.loc[fila, "recordado_el"] = _ahora_txt()
    _escribir_pedidos(df)
    return True


def agregar_a_pedido(id_pedido: str, texto: str) -> bool:
    """Suma un dato a un reporte ya enviado (con su fecha y hora); a Germán le vuelve a aparecer como novedad."""
    texto = (texto or "").strip()
    df = leer_pedidos()
    fila = df["id"] == id_pedido
    if not texto or not fila.any():
        return False
    df.loc[fila, "agregado"] = df.loc[fila, "agregado"].map(lambda t: (t + " ¦ " if t else "") + f"{_ahora_txt()[:16]}: {texto}")
    df.loc[fila, "agregado_el"] = _ahora_txt()
    pasa = fila & (df["estado"].isin([VISTO]))
    df.loc[pasa, "estado"] = NUEVO
    df.loc[pasa, "cambio_el"] = ""
    _escribir_pedidos(df)
    return True


def marcar_leidos_pedidos(ids: list[str]) -> int:
    """La persona abrió en su chat esos reportes: se anota cuándo, para apagar la campanita."""
    df = leer_pedidos()
    filas = df["id"].isin(list(ids))
    if filas.any():
        df.loc[filas, "leido_el"] = ahora().strftime(FORMATO_FECHA)
        _escribir_pedidos(df)
    return int(filas.sum())


# ------------------------------------------------------------ mensajes de Germán (Redactar, Edu, 27/12/2026)
# Germán le escribe a una persona, a un sector (por puesto, como en personal.json) o a todo el equipo, sin que haya un
# reporte antes. Le llega en el chat de la app, con la campanita. "leido_por": quiénes ya lo abrieron (separados por ¦).
COLUMNAS_MENSAJES = ["id", "fecha", "de", "para_tipo", "para", "asunto", "mensaje", "leido_por", "entendido_por", "charla", "recordado_el"]
# "entendido_por": quiénes tocaron "Entendido 👍" (avisos a un sector o a todos). "charla": las respuestas de ida y vuelta cuando
# Germán le escribe a una sola persona ("fecha|quién|texto" separadas por ¦). "recordado_el": el último recordatorio a los que faltan.
PESTANA_MENSAJES = "Mensajes Germán"
ARCHIVO_MENSAJES = CARPETA / "mensajes_german.csv"
TODOS = "Todo el equipo"


def _lugar_mensajes(crear: bool = False):
    if _planilla is None:
        return ARCHIVO_MENSAJES
    libro = _planilla.spreadsheet
    hoja = _hoja_por_titulo(libro, PESTANA_MENSAJES)
    if hoja is not None:
        return hoja
    return _nueva_pestana(libro, title=PESTANA_MENSAJES, rows=500, cols=len(COLUMNAS_MENSAJES)) if crear else None


@con_reintentos
def leer_mensajes() -> pd.DataFrame:
    """Los mensajes que escribió Germán, en el orden en que los mandó (el más viejo primero)."""
    lugar = _lugar_mensajes()
    if lugar is None or (isinstance(lugar, Path) and not lugar.exists()):
        return pd.DataFrame(columns=COLUMNAS_MENSAJES)
    if isinstance(lugar, Path):
        df = pd.read_csv(lugar, sep=";", encoding="utf-8-sig", dtype=str, keep_default_na=False)
    else:
        valores = lugar.get_all_values()
        if not valores:
            return pd.DataFrame(columns=COLUMNAS_MENSAJES)
        df = pd.DataFrame([f + [""] * (len(valores[0]) - len(f)) for f in valores[1:]], columns=valores[0], dtype=str)
    return df.reindex(columns=COLUMNAS_MENSAJES, fill_value="").fillna("").reset_index(drop=True)


@con_reintentos
def _escribir_mensajes(df: pd.DataFrame) -> None:
    lugar = _lugar_mensajes(crear=True)
    df = df.reindex(columns=COLUMNAS_MENSAJES, fill_value="").fillna("").astype(str)
    if isinstance(lugar, Path):
        lugar.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(lugar, sep=";", index=False, encoding="utf-8-sig")
    else:
        lugar.clear()
        if getattr(lugar, "col_count", len(COLUMNAS_MENSAJES)) < len(COLUMNAS_MENSAJES):
            lugar.resize(cols=len(COLUMNAS_MENSAJES))
        lugar.update([COLUMNAS_MENSAJES] + df.values.tolist(), "A1", value_input_option="RAW")


def mandar_mensaje(para_tipo: str, para: str, mensaje: str, asunto: str = "", de: str = "Germán") -> dict | None:
    """Germán le escribe a una persona ("persona"), a un sector ("sector") o a todos ("todos"). None si no hay texto."""
    import uuid

    mensaje = (mensaje or "").strip()
    if not mensaje or para_tipo not in ("persona", "sector", "todos"):
        return None
    fila = {c: "" for c in COLUMNAS_MENSAJES}
    fila.update(id=uuid.uuid4().hex[:10], fecha=_ahora_txt(), de=de, para_tipo=para_tipo,
                para=TODOS if para_tipo == "todos" else para, asunto=(asunto or "").strip(), mensaje=mensaje)
    df = leer_mensajes()
    _escribir_mensajes(pd.concat([df, pd.DataFrame([fila])], ignore_index=True))
    return fila


def para_esta_persona(fila, nombre: str, puesto: str = "") -> bool:
    """¿Este mensaje le toca a esta persona? (a ella, a su sector o a todos)"""
    tipo, para = fila["para_tipo"], fila["para"]
    return tipo == "todos" or (tipo == "persona" and para == nombre) or (tipo == "sector" and bool(puesto) and para == puesto)


def mensajes_de(nombre: str, puesto: str = "") -> pd.DataFrame:
    """Los mensajes de Germán para esta persona, el más nuevo primero."""
    df = leer_mensajes()
    if df.empty:
        return df
    return df[df.apply(lambda f: para_esta_persona(f, nombre, puesto), axis=1)].iloc[::-1]


def destinatarios(fila) -> list[str]:
    """Las personas a quienes les llega este mensaje (a ella, a su puesto o a todos; Germán no cuenta)."""
    from . import personal

    gente = [p for p in personal.cargar() if p.get("puesto") != "ROC"]
    if fila["para_tipo"] == "persona":
        return [fila["para"]]
    if fila["para_tipo"] == "sector":
        return [p["nombre"] for p in gente if p.get("puesto") == fila["para"]]
    return [p["nombre"] for p in gente]


def _lista(texto: str) -> list[str]:
    return [t for t in (texto or "").split(" ¦ ") if t]


def lineas_de_charla(texto: str) -> list[tuple[str, str, str]]:
    """[(fecha, quién, texto)] de la charla de un mensaje."""
    salida = []
    for linea in _lista(texto):
        partes = linea.split("|", 2)
        if len(partes) == 3:
            salida.append((partes[0], partes[1], partes[2]))
    return salida


def marcar_entendido(id_mensaje: str, nombre: str) -> bool:
    """La persona tocó "Entendido 👍" (también cuenta como leído)."""
    df = leer_mensajes()
    fila = df["id"] == id_mensaje
    if not fila.any():
        return False
    for col in ("entendido_por", "leido_por"):
        df.loc[fila, col] = df.loc[fila, col].map(lambda t: t if nombre in _lista(t) else (t + " ¦ " if t else "") + nombre)
    _escribir_mensajes(df)
    return True


def contestar_mensaje(id_mensaje: str, autor: str, texto: str, de_german: bool = False, persona: str = "") -> bool:
    """Suma una línea a la charla. Si contesta Germán, a la persona le vuelve a prender la campanita."""
    texto = " ".join((texto or "").split())
    df = leer_mensajes()
    fila = df["id"] == id_mensaje
    if not texto or not fila.any():
        return False
    df.loc[fila, "charla"] = df.loc[fila, "charla"].map(lambda t: (t + " ¦ " if t else "") + f"{_ahora_txt()}|{autor}|{texto}")
    if de_german and persona:
        df.loc[fila, "leido_por"] = df.loc[fila, "leido_por"].map(lambda t: " ¦ ".join(x for x in _lista(t) if x != persona))
    _escribir_mensajes(df)
    return True


def faltan_entender(fila) -> list[str]:
    return [n for n in destinatarios(fila) if n not in _lista(fila["entendido_por"])]


def recordar_mensaje(id_mensaje: str) -> int:
    """🔔 Les vuelve a avisar solo a los que no tocaron "Entendido" (como mucho una vez por día por aviso). Devuelve a cuántos."""
    df = leer_mensajes()
    fila = df["id"] == id_mensaje
    if not fila.any():
        return 0
    f = df[fila].iloc[0]
    ultimo = f["recordado_el"]
    if ultimo and (ahora().replace(tzinfo=None) - datetime.strptime(ultimo, FORMATO_FECHA)).total_seconds() < 24 * 3600:
        return 0
    faltan = faltan_entender(f)
    if not faltan:
        return 0
    df.loc[fila, "leido_por"] = df.loc[fila, "leido_por"].map(lambda t: " ¦ ".join(x for x in _lista(t) if x not in faltan))
    df.loc[fila, "recordado_el"] = _ahora_txt()
    _escribir_mensajes(df)
    return len(faltan)


def marcar_estrella(id_pedido: str, activa: bool) -> bool:
    """⭐ Para ver después."""
    df = leer_pedidos()
    fila = df["id"] == id_pedido
    if not fila.any():
        return False
    df.loc[fila, "estrella"] = "si" if activa else ""
    _escribir_pedidos(df)
    return True


def marcar_leidos_mensajes(ids: list[str], nombre: str) -> int:
    """Esta persona abrió esos mensajes: se anota quién, para apagar la campanita."""
    df = leer_mensajes()
    filas = df["id"].isin(list(ids)) & ~df["leido_por"].map(lambda t: nombre in t.split(" ¦ "))
    if filas.any():
        df.loc[filas, "leido_por"] = df.loc[filas, "leido_por"].map(lambda t: (t + " ¦ " if t else "") + nombre)
        _escribir_mensajes(df)
    return int(filas.sum())


def archivar_pedidos(ids: list[str], archivar: bool = True) -> int:
    """Pasa pedidos a Archivados (o los devuelve a la bandeja, con el estado que tenían)."""
    df = leer_pedidos()
    filas = df["id"].isin(list(ids))
    if filas.any():
        df.loc[filas, "archivado_el"] = ahora().strftime(FORMATO_FECHA) if archivar else ""
        _escribir_pedidos(df)
    return int(filas.sum())


def eliminar_pedidos(ids: list[str]) -> int:
    """Borra pedidos para siempre. Devuelve cuántos borró."""
    df = leer_pedidos()
    filas = df["id"].isin(list(ids))
    if filas.any():
        _escribir_pedidos(df[~filas])
    return int(filas.sum())


# ------------------------------------------------------------ dibujos elegidos por cada uno (pedido de Edu, 2/12/2026)
# Cada cambio es una fila (fecha, usuario, receta). La receta es un texto JSON corto con cómo es el dibujo
# (piel, pelo, peinado, anteojos, barba) o {"emoji": "🙂"}. Vale la última fila de cada uno.
# Se puede cambiar hasta CAMBIOS_POR_DIA veces por día.
PESTANA_AVATARES = "Avatares"
ARCHIVO_AVATARES = CARPETA / "avatares.csv"
COLUMNAS_AVATARES = ["fecha", "usuario", "receta"]
CAMBIOS_POR_DIA = 2


def _lugar_avatares(crear: bool = False):
    if _planilla is None:
        return ARCHIVO_AVATARES
    libro = _planilla.spreadsheet
    hoja = _hoja_por_titulo(libro, PESTANA_AVATARES)
    if hoja is not None:
        return hoja
    if not crear:
        return None
    hoja = _nueva_pestana(libro, title=PESTANA_AVATARES, rows=200, cols=len(COLUMNAS_AVATARES))
    hoja.update([COLUMNAS_AVATARES], "A1", value_input_option="RAW")
    return hoja


def leer_avatares() -> pd.DataFrame:
    lugar = _lugar_avatares()
    if lugar is None or (isinstance(lugar, Path) and not lugar.exists()):
        return pd.DataFrame(columns=COLUMNAS_AVATARES)
    if isinstance(lugar, Path):
        df = pd.read_csv(lugar, sep=";", encoding="utf-8-sig", dtype=str, keep_default_na=False)
    else:
        valores = lugar.get_all_values()
        if len(valores) < 2:
            return pd.DataFrame(columns=COLUMNAS_AVATARES)
        df = pd.DataFrame([f + [""] * (len(valores[0]) - len(f)) for f in valores[1:]], columns=valores[0], dtype=str)
    return df.reindex(columns=COLUMNAS_AVATARES, fill_value="").fillna("").reset_index(drop=True)


def avatares_elegidos(df: pd.DataFrame | None = None) -> dict[str, dict]:
    """{usuario: receta} con el último dibujo que eligió cada uno."""
    df = leer_avatares() if df is None else df
    elegidos = {}
    for _, f in df.iterrows():
        try:
            elegidos[f["usuario"]] = json.loads(f["receta"])
        except (ValueError, TypeError):
            continue
    return elegidos


def cambios_de_hoy(usuario: str, df: pd.DataFrame | None = None) -> int:
    df = leer_avatares() if df is None else df
    hoy_txt = ahora().strftime("%d/%m/%Y")
    return int(((df["usuario"] == usuario) & df["fecha"].str.startswith(hoy_txt)).sum())


def guardar_avatar(usuario: str, receta: dict) -> bool:
    """Anota el dibujo nuevo. False si ya hizo los cambios del día."""
    df = leer_avatares()
    if cambios_de_hoy(usuario, df) >= CAMBIOS_POR_DIA:
        return False
    fila = [ahora().strftime(FORMATO_FECHA), usuario, json.dumps(receta, ensure_ascii=False)]
    lugar = _lugar_avatares(crear=True)
    if isinstance(lugar, Path):
        lugar.parent.mkdir(parents=True, exist_ok=True)
        pd.concat([df, pd.DataFrame([fila], columns=COLUMNAS_AVATARES)]).to_csv(
            lugar, sep=";", index=False, encoding="utf-8-sig")
    else:
        lugar.append_row(fila, value_input_option="RAW")
    return True


# ------------------------------------------------------------ uso de 🏷️ Gestión de Precios (pedido de Edu, 2/12/2026)
# Quién hizo qué: escaneó, buscó o descargó carteles para imprimir. Para el informe de Germán y Omar.
PESTANA_USO = "Uso de Precios"
ARCHIVO_USO = CARPETA / "uso_precios.csv"
COLUMNAS_USO = ["fecha", "usuario", "accion", "detalle", "cantidad"]
ESCANEO, BUSQUEDA, IMPRESION = "📟 Escaneó", "🔎 Buscó", "🖨️ Descargó para imprimir"


def _lugar_uso(crear: bool = False):
    if _planilla is None:
        return ARCHIVO_USO
    libro = _planilla.spreadsheet
    hoja = _hoja_por_titulo(libro, PESTANA_USO)
    if hoja is not None:
        return hoja
    if not crear:
        return None
    hoja = _nueva_pestana(libro, title=PESTANA_USO, rows=2000, cols=len(COLUMNAS_USO))
    hoja.update([COLUMNAS_USO], "A1", value_input_option="RAW")
    return hoja


def anotar_uso(usuario: str, accion: str, detalle: str = "", cantidad: int = 1) -> None:
    _en_segundo_plano(_anotar_uso, usuario, accion, detalle, cantidad)


def _anotar_uso(usuario: str, accion: str, detalle: str = "", cantidad: int = 1) -> None:
    fila = [ahora().strftime(FORMATO_FECHA), usuario or "—", accion, str(detalle)[:500], str(int(cantidad or 0))]
    lugar = _lugar_uso(crear=True)
    if isinstance(lugar, Path):
        lugar.parent.mkdir(parents=True, exist_ok=True)
        nuevo = not lugar.exists()
        with open(lugar, "a", newline="", encoding="utf-8-sig" if nuevo else "utf-8") as f:
            w = csv.writer(f, delimiter=";")
            if nuevo:
                w.writerow(COLUMNAS_USO)
            w.writerow(fila)
    else:
        lugar.append_row(fila, value_input_option="RAW")


def leer_uso() -> pd.DataFrame:
    lugar = _lugar_uso()
    if lugar is None or (isinstance(lugar, Path) and not lugar.exists()):
        return pd.DataFrame(columns=COLUMNAS_USO)
    if isinstance(lugar, Path):
        df = pd.read_csv(lugar, sep=";", encoding="utf-8-sig", dtype=str, keep_default_na=False)
    else:
        valores = lugar.get_all_values()
        if len(valores) < 2:
            return pd.DataFrame(columns=COLUMNAS_USO)
        df = pd.DataFrame([f + [""] * (len(valores[0]) - len(f)) for f in valores[1:]], columns=valores[0], dtype=str)
    return df.reindex(columns=COLUMNAS_USO, fill_value="").fillna("").reset_index(drop=True)


# ------------------------------------------------------------ notas rápidas del reloj (pedido de Edu, 24/12/2026)
# Cada nota es una fila "nueva"; borrar es otra fila "borrar" con el mismo id (así solo se agregan filas).
# alcance "personal": la ve solo quien la escribió · "equipo": la ve todo el equipo, con el nombre de quien la escribió.
# En la PC: registros/notas_rapidas.csv · En la nube: pestaña "Notas rapidas".
PESTANA_NOTAS_RELOJ = "Notas rapidas"
ARCHIVO_NOTAS_RELOJ = CARPETA / "notas_rapidas.csv"
COLUMNAS_NOTAS_RELOJ = ["id", "fecha", "autor", "alcance", "texto", "accion"]


def _lugar_notas_reloj(crear: bool = False):
    if _planilla is None:
        return ARCHIVO_NOTAS_RELOJ
    libro = _planilla.spreadsheet
    hoja = _hoja_por_titulo(libro, PESTANA_NOTAS_RELOJ)
    if hoja is not None:
        return hoja
    if not crear:
        return None
    hoja = _nueva_pestana(libro, title=PESTANA_NOTAS_RELOJ, rows=2000, cols=len(COLUMNAS_NOTAS_RELOJ))
    hoja.update([COLUMNAS_NOTAS_RELOJ], "A1", value_input_option="RAW")
    return hoja


def _agregar_fila_notas_reloj(fila: list[str]) -> None:
    lugar = _lugar_notas_reloj(crear=True)
    if isinstance(lugar, Path):
        lugar.parent.mkdir(parents=True, exist_ok=True)
        nuevo = not lugar.exists()
        with open(lugar, "a", newline="", encoding="utf-8-sig" if nuevo else "utf-8") as f:
            w = csv.writer(f, delimiter=";")
            if nuevo:
                w.writerow(COLUMNAS_NOTAS_RELOJ)
            w.writerow(fila)
    else:
        lugar.append_row(fila, value_input_option="RAW")


def anotar_nota_reloj(autor: str, alcance: str, texto: str) -> str:
    """Guarda una nota nueva y devuelve su id."""
    import uuid
    id_nota = uuid.uuid4().hex[:10]
    texto = str(texto or "").strip()[:300]
    _agregar_fila_notas_reloj([id_nota, ahora().strftime(FORMATO_FECHA), str(autor)[:60],
                         "equipo" if alcance == "equipo" else "personal", texto, "nueva"])
    return id_nota


def borrar_nota_reloj(id_nota: str, autor: str) -> None:
    _agregar_fila_notas_reloj([str(id_nota)[:20], ahora().strftime(FORMATO_FECHA), str(autor)[:60], "", "", "borrar"])


def leer_notas_reloj() -> pd.DataFrame:
    lugar = _lugar_notas_reloj()
    if lugar is None or (isinstance(lugar, Path) and not lugar.exists()):
        return pd.DataFrame(columns=COLUMNAS_NOTAS_RELOJ)
    if isinstance(lugar, Path):
        df = pd.read_csv(lugar, sep=";", encoding="utf-8-sig", dtype=str, keep_default_na=False)
    else:
        valores = lugar.get_all_values()
        if len(valores) < 2:
            return pd.DataFrame(columns=COLUMNAS_NOTAS_RELOJ)
        df = pd.DataFrame([f + [""] * (len(valores[0]) - len(f)) for f in valores[1:]], columns=valores[0], dtype=str)
    return df.reindex(columns=COLUMNAS_NOTAS_RELOJ, fill_value="").fillna("").reset_index(drop=True)


# ------------------------------------------------------------ "Otro": personas temporales del link Mostrador (Edu, 26/12/2026)
# Una persona que no está en la lista escribe su nombre y queda como avatar 1 semana. Cada cambio es una fila nueva:
# "nuevo" (alta), "sigue" (Omar la renueva otra semana) o "borrar". En la PC: registros/otros_temporales.csv ·
# En la nube: pestaña "Otros temporales".
PESTANA_OTROS = "Otros temporales"
ARCHIVO_OTROS = CARPETA / "otros_temporales.csv"
COLUMNAS_OTROS = ["id", "fecha", "nombre", "accion"]


def _lugar_otros(crear: bool = False):
    if _planilla is None:
        return ARCHIVO_OTROS
    libro = _planilla.spreadsheet
    hoja = _hoja_por_titulo(libro, PESTANA_OTROS)
    if hoja is not None:
        return hoja
    if not crear:
        return None
    hoja = _nueva_pestana(libro, title=PESTANA_OTROS, rows=500, cols=len(COLUMNAS_OTROS))
    hoja.update([COLUMNAS_OTROS], "A1", value_input_option="RAW")
    return hoja


def anotar_otro(nombre: str, accion: str, id_otro: str | None = None) -> str:
    """Anota un cambio ("nuevo", "sigue" o "borrar") y devuelve el id de esa persona."""
    import uuid
    id_otro = id_otro or uuid.uuid4().hex[:10]
    fila = [str(id_otro)[:20], ahora().strftime(FORMATO_FECHA), str(nombre)[:40], accion]
    lugar = _lugar_otros(crear=True)
    if isinstance(lugar, Path):
        lugar.parent.mkdir(parents=True, exist_ok=True)
        nuevo = not lugar.exists()
        with open(lugar, "a", newline="", encoding="utf-8-sig" if nuevo else "utf-8") as f:
            w = csv.writer(f, delimiter=";")
            if nuevo:
                w.writerow(COLUMNAS_OTROS)
            w.writerow(fila)
    else:
        lugar.append_row(fila, value_input_option="RAW")
    return id_otro


def leer_otros() -> pd.DataFrame:
    lugar = _lugar_otros()
    if lugar is None or (isinstance(lugar, Path) and not lugar.exists()):
        return pd.DataFrame(columns=COLUMNAS_OTROS)
    if isinstance(lugar, Path):
        df = pd.read_csv(lugar, sep=";", encoding="utf-8-sig", dtype=str, keep_default_na=False)
    else:
        valores = lugar.get_all_values()
        if len(valores) < 2:
            return pd.DataFrame(columns=COLUMNAS_OTROS)
        df = pd.DataFrame([f + [""] * (len(valores[0]) - len(f)) for f in valores[1:]], columns=valores[0], dtype=str)
    return df.reindex(columns=COLUMNAS_OTROS, fill_value="").fillna("").reset_index(drop=True)


# ------------------------------------------------------------ agenda del calendario del reloj (pedido de Edu, 26/12/2026)
# Cada anotación es una fila "nueva" (dia AAAA-MM-DD, hora HH:MM opcional, aviso "1" si hay recordatorio); borrar es otra fila
# "borrar" con el mismo id. Editar = borrar la vieja y anotar una nueva. En la PC: registros/agenda_reloj.csv · En la nube:
# pestaña "Agenda reloj".
PESTANA_AGENDA_RELOJ = "Agenda reloj"
ARCHIVO_AGENDA_RELOJ = CARPETA / "agenda_reloj.csv"
COLUMNAS_AGENDA_RELOJ = ["id", "fecha", "autor", "alcance", "dia", "hora", "aviso", "texto", "accion"]


def _lugar_agenda_reloj(crear: bool = False):
    if _planilla is None:
        return ARCHIVO_AGENDA_RELOJ
    libro = _planilla.spreadsheet
    hoja = _hoja_por_titulo(libro, PESTANA_AGENDA_RELOJ)
    if hoja is not None:
        return hoja
    if not crear:
        return None
    hoja = _nueva_pestana(libro, title=PESTANA_AGENDA_RELOJ, rows=2000, cols=len(COLUMNAS_AGENDA_RELOJ))
    hoja.update([COLUMNAS_AGENDA_RELOJ], "A1", value_input_option="RAW")
    return hoja


def _agregar_fila_agenda_reloj(fila: list[str]) -> None:
    lugar = _lugar_agenda_reloj(crear=True)
    if isinstance(lugar, Path):
        lugar.parent.mkdir(parents=True, exist_ok=True)
        nuevo = not lugar.exists()
        with open(lugar, "a", newline="", encoding="utf-8-sig" if nuevo else "utf-8") as f:
            w = csv.writer(f, delimiter=";")
            if nuevo:
                w.writerow(COLUMNAS_AGENDA_RELOJ)
            w.writerow(fila)
    else:
        lugar.append_row(fila, value_input_option="RAW")


def anotar_agenda_reloj(autor: str, alcance: str, dia: str, hora: str, aviso: bool, texto: str) -> str:
    """Guarda una anotación de la agenda y devuelve su id."""
    import uuid
    id_ = uuid.uuid4().hex[:10]
    _agregar_fila_agenda_reloj([id_, ahora().strftime(FORMATO_FECHA), str(autor)[:60], "equipo" if alcance == "equipo" else "personal",
                                str(dia)[:10], str(hora or "")[:5], "1" if aviso and hora else "", str(texto or "").strip()[:100], "nueva"])
    return id_


def borrar_agenda_reloj(id_: str, autor: str) -> None:
    _agregar_fila_agenda_reloj([str(id_)[:20], ahora().strftime(FORMATO_FECHA), str(autor)[:60], "", "", "", "", "", "borrar"])


def leer_agenda_reloj() -> pd.DataFrame:
    lugar = _lugar_agenda_reloj()
    if lugar is None or (isinstance(lugar, Path) and not lugar.exists()):
        return pd.DataFrame(columns=COLUMNAS_AGENDA_RELOJ)
    if isinstance(lugar, Path):
        df = pd.read_csv(lugar, sep=";", encoding="utf-8-sig", dtype=str, keep_default_na=False)
    else:
        valores = lugar.get_all_values()
        if len(valores) < 2:
            return pd.DataFrame(columns=COLUMNAS_AGENDA_RELOJ)
        df = pd.DataFrame([f + [""] * (len(valores[0]) - len(f)) for f in valores[1:]], columns=valores[0], dtype=str)
    return df.reindex(columns=COLUMNAS_AGENDA_RELOJ, fill_value="").fillna("").reset_index(drop=True)


# ------------------------------------------------------------ experiencia de los clientes (pedido de Edu, 23/12/2026)
# El cliente toca una carita (1 enojada ... 5 encantada) en ?consulta-clientes. No se pide ningún dato personal.
# En la PC: registros/experiencia_clientes.csv · En la nube: pestaña "Experiencia clientes".
PESTANA_EXPERIENCIA = "Experiencia clientes"
ARCHIVO_EXPERIENCIA = CARPETA / "experiencia_clientes.csv"
COLUMNAS_EXPERIENCIA = ["fecha", "puntaje", "comentario", "celular", "nombre", "contactar", "tipo", "punto", "area", "motivos"]


def _lugar_experiencia(crear: bool = False):
    if _planilla is None:
        return ARCHIVO_EXPERIENCIA
    libro = _planilla.spreadsheet
    hoja = _hoja_por_titulo(libro, PESTANA_EXPERIENCIA)
    if hoja is not None:
        return hoja
    if not crear:
        return None
    hoja = _nueva_pestana(libro, title=PESTANA_EXPERIENCIA, rows=2000, cols=len(COLUMNAS_EXPERIENCIA))
    hoja.update([COLUMNAS_EXPERIENCIA], "A1", value_input_option="RAW")
    return hoja


def anotar_experiencia(puntaje: int, comentario: str = "", celular: str = "", nombre: str = "",
                       contactar: bool = False, tipo: str = "carita", punto: str = "", area: str = "", motivos: str = "") -> None:
    """tipo "carita": el toque en la carita. tipo "detalle": lo que el cliente suma después (sugerencia y contacto,
    todo opcional); no cuenta como una opinión más."""
    _en_segundo_plano(_anotar_experiencia, puntaje, comentario, celular, nombre, contactar, tipo, punto, area, motivos)


def _anotar_experiencia(puntaje: int, comentario: str = "", celular: str = "", nombre: str = "",
                        contactar: bool = False, tipo: str = "carita", punto: str = "", area: str = "", motivos: str = "") -> None:
    fila = [ahora().strftime(FORMATO_FECHA), str(max(1, min(5, int(puntaje)))), " ".join(str(comentario or "").split())[:500],
            "".join(c for c in str(celular) if c.isdigit())[:15], " ".join(str(nombre or "").split())[:60],
            "SI" if contactar else "", tipo, " ".join(str(punto or "").split())[:40],
            " ".join(str(area or "").split())[:40],  # "area" y "motivos": columnas nuevas al final (Edu, 27/12/2026)
            " ".join(str(motivos or "").split())[:200]]
    lugar = _lugar_experiencia(crear=True)
    if isinstance(lugar, Path):
        lugar.parent.mkdir(parents=True, exist_ok=True)
        nuevo = not lugar.exists()
        if not nuevo:  # el archivo viejo no tiene la columna "area": se le suma al encabezado, sin tocar lo guardado
            with open(lugar, encoding="utf-8-sig", newline="") as f:
                cab, sep, resto = f.read().partition("\n")
            if "motivos" not in cab:
                with open(lugar, "w", encoding="utf-8-sig", newline="") as f:
                    f.write(";".join(COLUMNAS_EXPERIENCIA) + sep + resto)
        with open(lugar, "a", newline="", encoding="utf-8-sig" if nuevo else "utf-8") as f:
            w = csv.writer(f, delimiter=";")
            if nuevo:
                w.writerow(COLUMNAS_EXPERIENCIA)
            w.writerow(fila)
    else:
        try:  # la planilla ya existía sin la columna "punto" (Edu, 24/12/2026): se le agrega al encabezado
            if "motivos" not in lugar.row_values(1):
                lugar.update([COLUMNAS_EXPERIENCIA], "A1", value_input_option="RAW")
        except Exception:
            pass
        lugar.append_row(fila, value_input_option="RAW")


def leer_experiencia() -> pd.DataFrame:
    lugar = _lugar_experiencia()
    if lugar is None or (isinstance(lugar, Path) and not lugar.exists()):
        return pd.DataFrame(columns=COLUMNAS_EXPERIENCIA)
    if isinstance(lugar, Path):
        df = pd.read_csv(lugar, sep=";", encoding="utf-8-sig", dtype=str, keep_default_na=False)
    else:
        valores = lugar.get_all_values()
        if len(valores) < 2:
            return pd.DataFrame(columns=COLUMNAS_EXPERIENCIA)
        ancho = max(len(valores[0]), len(COLUMNAS_EXPERIENCIA))
        cab = valores[0] + [c for c in COLUMNAS_EXPERIENCIA[len(valores[0]):]]
        df = pd.DataFrame([f + [""] * (ancho - len(f)) for f in valores[1:]], columns=cab[:ancho] if len(cab) >= ancho else cab + [""] * (ancho - len(cab)), dtype=str)
    return df.reindex(columns=COLUMNAS_EXPERIENCIA, fill_value="").fillna("").reset_index(drop=True)


# ------------------------------------------------------------ "Quién cambió precios" (pedido de Edu, 18/12/2026)
# Una fila por cada precio cargado o corregido en la app: quién, qué producto, precio anterior y nuevo, cuándo.
# Para que Omar vea quién se equivocó. En la PC: registros/cambios_precio.csv · En la nube: pestaña "Cambios de precio".
PESTANA_CAMBIOS = "Cambios de precio"
ARCHIVO_CAMBIOS = CARPETA / "cambios_precio.csv"
COLUMNAS_CAMBIOS = ["fecha", "usuario", "codigo", "producto", "presentacion", "anterior", "nuevo", "accion"]


def _lugar_cambios(crear: bool = False):
    if _planilla is None:
        return ARCHIVO_CAMBIOS
    libro = _planilla.spreadsheet
    hoja = _hoja_por_titulo(libro, PESTANA_CAMBIOS)
    if hoja is not None or not crear:
        return hoja
    hoja = _nueva_pestana(libro, title=PESTANA_CAMBIOS, rows=2000, cols=len(COLUMNAS_CAMBIOS))
    hoja.update([COLUMNAS_CAMBIOS], "A1", value_input_option="RAW")
    return hoja


def _anotar_cambios_de(filas: list[dict], usuario: str, accion: str, anterior: str | None = None) -> None:
    """Anota el cambio de precio de cada fila, todo en segundo plano (también la lectura de los precios anteriores):
    guardar aprobados queda en una sola ida a Google (27/12/2026)."""
    _en_segundo_plano(_anotar_cambios_ahora, [dict(f) for f in filas], usuario, accion, anterior)


def _anotar_cambios_ahora(filas: list[dict], usuario: str, accion: str, anterior: str | None = None) -> None:
    """Anota (sin frenar el guardado) el cambio de precio de cada fila. El precio anterior es el último
    cargado para el mismo código; si no hay, queda vacío (es el primero)."""
    try:
        previos: dict[str, str] = {}
        if anterior is None:
            df = leer_borradores()
            for _, f in df.iterrows():
                if f["precio"] and f["estado"] != RECHAZADO:
                    previos[str(f["codigo"])] = str(f["precio"])
        ahora_ = ahora().strftime(FORMATO_FECHA)
        nuevas = []
        for f in filas:
            nuevo = str(f.get("precio") or "")
            if not nuevo:
                continue
            ant = anterior if anterior is not None else previos.get(str(f.get("codigo", "")), "")
            if ant and _numero(ant) == _numero(nuevo):
                continue
            nuevas.append([ahora_, usuario or "—", str(f.get("codigo", "")), str(f.get("producto", "")),
                           str(f.get("presentacion", "")), ant, nuevo, accion])
        if nuevas:
            _en_segundo_plano(_escribir_cambios_seguro, nuevas)
    except Exception:
        pass


def _numero(texto) -> float | None:
    try:
        return float(str(texto).replace(",", "."))
    except ValueError:
        return None


CAMBIOS_SIN_GUARDAR: list[list[str]] = []  # cambios de precio que Google no recibió: se reintentan y se avisa


def _escribir_cambios_seguro(filas: list[list[str]]) -> None:
    """Anota los cambios de precio con reintentos. Si Google sigue sin responder, quedan en CAMBIOS_SIN_GUARDAR
    (la app los reintenta en cada pantalla y le avisa a Omar): no se pierden en silencio."""
    try:
        con_reintentos(_escribir_cambios)(filas)
    except Exception:
        CAMBIOS_SIN_GUARDAR.extend(filas)


def reintentar_cambios_pendientes() -> int:
    """Vuelve a mandar los cambios de precio que no se pudieron anotar. Devuelve cuántos siguen sin guardar."""
    if not CAMBIOS_SIN_GUARDAR:
        return 0
    pendientes = CAMBIOS_SIN_GUARDAR[:]
    del CAMBIOS_SIN_GUARDAR[:len(pendientes)]
    try:
        _escribir_cambios(pendientes)
    except Exception:
        CAMBIOS_SIN_GUARDAR[:0] = pendientes
    return len(CAMBIOS_SIN_GUARDAR)


def _escribir_cambios(filas: list[list[str]]) -> None:
    lugar = _lugar_cambios(crear=True)
    if isinstance(lugar, Path):
        lugar.parent.mkdir(parents=True, exist_ok=True)
        nuevo = not lugar.exists()
        with open(lugar, "a", newline="", encoding="utf-8-sig" if nuevo else "utf-8") as f:
            w = csv.writer(f, delimiter=";")
            if nuevo:
                w.writerow(COLUMNAS_CAMBIOS)
            w.writerows(filas)
    else:
        lugar.append_rows(filas, value_input_option="RAW")


def leer_cambios() -> pd.DataFrame:
    lugar = _lugar_cambios()
    if lugar is None or (isinstance(lugar, Path) and not lugar.exists()):
        return pd.DataFrame(columns=COLUMNAS_CAMBIOS)
    if isinstance(lugar, Path):
        df = pd.read_csv(lugar, sep=";", encoding="utf-8-sig", dtype=str, keep_default_na=False)
    else:
        valores = lugar.get_all_values()
        if len(valores) < 2:
            return pd.DataFrame(columns=COLUMNAS_CAMBIOS)
        df = pd.DataFrame([f + [""] * (len(valores[0]) - len(f)) for f in valores[1:]], columns=valores[0], dtype=str)
    return df.reindex(columns=COLUMNAS_CAMBIOS, fill_value="").fillna("").reset_index(drop=True)


# ------------------------------------------------------------ orden de columnas de "📊 Trabajar con Excel" (Edu, 7/12/2026)
# Cada persona acomoda las columnas de cada tabla a su gusto (⚙️ Ordenar columnas) y queda guardado.
# Una fila por cambio (fecha, usuario, tabla, columnas en JSON); vale la última de cada persona y tabla.
# Columnas vacías = volvió al orden de siempre.
PESTANA_ORDEN = "Orden columnas"
ARCHIVO_ORDEN = CARPETA / "orden_columnas.csv"
COLUMNAS_ORDEN = ["fecha", "usuario", "tabla", "columnas"]


def _lugar_orden(crear: bool = False):
    if _planilla is None:
        return ARCHIVO_ORDEN
    libro = _planilla.spreadsheet
    hoja = _hoja_por_titulo(libro, PESTANA_ORDEN)
    if hoja is not None:
        return hoja
    if not crear:
        return None
    hoja = _nueva_pestana(libro, title=PESTANA_ORDEN, rows=200, cols=len(COLUMNAS_ORDEN))
    hoja.update([COLUMNAS_ORDEN], "A1", value_input_option="RAW")
    return hoja


@con_reintentos
def leer_orden(usuario: str, tabla: str) -> list[str]:
    """El orden de columnas que guardó esta persona para esta tabla ([] = el de siempre)."""
    lugar = _lugar_orden()
    if lugar is None or (isinstance(lugar, Path) and not lugar.exists()):
        return []
    if isinstance(lugar, Path):
        filas = pd.read_csv(lugar, sep=";", encoding="utf-8-sig", dtype=str, keep_default_na=False).values.tolist()
    else:
        filas = lugar.get_all_values()[1:]
    elegido = []
    for f in filas:
        f = list(f) + [""] * 4
        if f[1] == usuario and f[2] == tabla:
            try:
                elegido = [str(c) for c in json.loads(f[3] or "[]")]
            except (ValueError, TypeError):
                elegido = []
    return elegido


@con_reintentos
def guardar_orden(usuario: str, tabla: str, columnas: list[str]) -> None:
    fila = [ahora().strftime(FORMATO_FECHA), usuario, tabla, json.dumps(list(columnas), ensure_ascii=False)]
    lugar = _lugar_orden(crear=True)
    if isinstance(lugar, Path):
        lugar.parent.mkdir(parents=True, exist_ok=True)
        nuevo = not lugar.exists()
        with open(lugar, "a", newline="", encoding="utf-8-sig" if nuevo else "utf-8") as f:
            w = csv.writer(f, delimiter=";")
            if nuevo:
                w.writerow(COLUMNAS_ORDEN)
            w.writerow(fila)
    else:
        lugar.append_row(fila, value_input_option="RAW")


# ------------------------------------------------------------ informes cargados por Omar (ventas, stock) - 20/12/2026
# Tablero de Omar: el informe de ventas y de stock/vencimientos de Zafiro se sube como Excel/CSV y queda guardado
# (reemplaza al anterior). En la PC: registros/informe_<nombre>.csv · En la nube: pestaña "Informe <nombre>".
def _lugar_informe(nombre: str, crear: bool = False):
    if _planilla is None:
        return CARPETA / f"informe_{nombre}.csv"
    libro = _planilla.spreadsheet
    hoja = _hoja_por_titulo(libro, f"Informe {nombre}")
    if hoja is not None or not crear:
        return hoja
    return _nueva_pestana(libro, title=f"Informe {nombre}", rows=1000, cols=12)


def guardar_informe(nombre: str, df: pd.DataFrame) -> None:
    """Guarda (reemplazando) el informe `nombre` ("ventas" o "stock")."""
    lugar = _lugar_informe(nombre, crear=True)
    if isinstance(lugar, Path):
        lugar.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(lugar, sep=";", index=False, encoding="utf-8-sig")
        return
    filas = [list(df.columns)] + df.astype(str).values.tolist()
    lugar.clear()
    if len(filas) > lugar.row_count:
        lugar.add_rows(len(filas) - lugar.row_count)
    lugar.update(filas, "A1", value_input_option="RAW")
    _olvidar_cache()


def leer_informe(nombre: str) -> pd.DataFrame:
    lugar = _lugar_informe(nombre)
    if lugar is None or (isinstance(lugar, Path) and not lugar.exists()):
        return pd.DataFrame()
    if isinstance(lugar, Path):
        return pd.read_csv(lugar, sep=";", encoding="utf-8-sig", dtype=str, keep_default_na=False)
    valores = lugar.get_all_values()
    if len(valores) < 2:
        return pd.DataFrame()
    return pd.DataFrame([f + [""] * (len(valores[0]) - len(f)) for f in valores[1:]], columns=valores[0], dtype=str)
