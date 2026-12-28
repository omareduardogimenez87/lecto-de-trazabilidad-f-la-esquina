"""Fotos de los reportes a Germán, nítidas y bien orientadas (Edu, 27/12/2026).

TODO el guardado y la lectura pasan por estas tres funciones: preparar(), guardar() y leer(). Hoy guardan en una pestaña
aparte de la planilla ("Fotos reportes"); cuando esté el módulo de Drive, se cambia solo el cuerpo de guardar() y leer().

- preparar(): endereza según cómo se sacó la foto (EXIF), la achica a 1200 px de lado mayor, en JPG (sin deformar ni recortar),
  y devuelve también una vista previa chica para el globo del chat.
- guardar(): la foto grande va partida en filas de la pestaña "Fotos reportes" (una celda admite hasta 50.000 letras);
  en el reporte queda solo la marca "@fotos" (así la bandeja no se vuelve lenta). Devuelve esa marca.
- leer(): trae la foto grande SOLO al abrir ese reporte (y la deja en caché un rato).
"""

from __future__ import annotations

import base64
import io

import streamlit as st

from lector import fotos_drive, registro

MARCA = "@fotos"
LADO = 1200
LADO_PREVIA = 480
MAXIMO = 330_000  # letras en base64 (~245 KB): con 1200 px y calidad 78 entra casi siempre
TROZO = 45_000
PESTANA = "Fotos reportes"
ARCHIVO = registro.CARPETA / "fotos_reportes.csv"
CABECERA = ["id", "orden", "datos"]


def preparar(contenido: bytes) -> tuple[str, str]:
    """(foto grande, vista previa), las dos en base64. Si la foto no se puede leer, ("", "")."""
    from PIL import Image, ImageOps

    try:
        img = ImageOps.exif_transpose(Image.open(io.BytesIO(contenido))).convert("RGB")
    except Exception:
        return "", ""

    def jpg(lado: int, calidad: int) -> str:
        copia = img.copy()
        copia.thumbnail((lado, lado))
        salida = io.BytesIO()
        copia.save(salida, "JPEG", quality=calidad, optimize=True, progressive=True)
        return base64.b64encode(salida.getvalue()).decode("ascii")

    grande = ""
    for lado, calidad in ((LADO, 78), (LADO, 70), (1000, 70), (800, 65), (640, 60)):
        grande = jpg(lado, calidad)
        if len(grande) <= MAXIMO:
            break
    return grande, jpg(LADO_PREVIA, 70)


def _lugar(crear: bool = False):
    if registro._planilla is None:
        return ARCHIVO
    libro = registro._planilla.spreadsheet
    hoja = registro._hoja_por_titulo(libro, PESTANA)
    if hoja is None and crear:
        hoja = registro._nueva_pestana(libro, title=PESTANA, rows=200, cols=3)
        hoja.update([CABECERA], "A1")
    return hoja


def _drive_listo() -> bool:
    """Drive se usa solo si están los Secrets fotos_drive_url y fotos_drive_clave; si no, todo sigue en la planilla."""
    if not fotos_drive.activo():
        try:
            fotos_drive.configurar_desde(st.secrets.to_dict())
        except Exception:
            pass
    return fotos_drive.activo()


@registro.con_reintentos
def guardar(id_pedido: str, grande: str, uso: str = "") -> str:
    """Guarda la foto grande del reporte y devuelve la marca que queda en el reporte ("" si no había foto).
    Con Drive configurado la foto va a la carpeta privada de Edu y en la pestaña queda solo "drive:<id>"; si Drive falla,
    cae a la planilla como siempre."""
    if not grande:
        return ""
    if _drive_listo():
        import estado_drive
        try:
            crudo = base64.b64decode(grande)
            if crudo[:4] == b"%PDF":  # un PDF (recibo) va como archivo, no como foto
                grande = fotos_drive.subir_archivo(crudo, id_pedido + ".pdf", "application/pdf", uso)
            else:
                grande = fotos_drive.subir(crudo, id_pedido, uso)
            estado_drive.anotar("ok")
        except Exception as e:
            fotos_drive.ultimo_error = str(e)[:200]
            estado_drive.anotar("planilla")  # Drive no respondió: la foto cae a la planilla
    _agregar_filas([[id_pedido, str(i), grande[p:p + TROZO]] for i, p in enumerate(range(0, len(grande), TROZO))])
    return MARCA


def _agregar_filas(filas: list[list[str]]) -> None:
    lugar = _lugar(crear=True)
    if isinstance(lugar, registro.Path):
        import csv
        lugar.parent.mkdir(parents=True, exist_ok=True)
        nuevo = not lugar.exists()
        with open(lugar, "a", newline="", encoding="utf-8-sig" if nuevo else "utf-8") as f:
            w = csv.writer(f, delimiter=";")
            if nuevo:
                w.writerow(CABECERA)
            w.writerows(filas)
    else:
        lugar.append_rows(filas, value_input_option="RAW")


@st.cache_data(ttl=600, show_spinner=False, max_entries=40)
def _leer_trozos(id_pedido: str) -> str:
    lugar = _lugar()
    if lugar is None or (isinstance(lugar, registro.Path) and not lugar.exists()):
        return ""
    if isinstance(lugar, registro.Path):
        import csv
        with open(lugar, newline="", encoding="utf-8-sig") as f:
            valores = list(csv.reader(f, delimiter=";"))
    else:
        valores = lugar.get_all_values()
    partes = sorted((int(f[1]), f[2]) for f in valores[1:] if len(f) >= 3 and f[0] == id_pedido and f[1].isdigit())
    return "".join(t for _, t in partes)


def finalizada(id_pedido: str) -> None:
    """Reporte finalizado: avisa a Drive que su foto ya se puede limpiar si falta espacio."""
    if _drive_listo():
        texto = _leer_trozos(id_pedido)
        if fotos_drive.es_de_drive(texto):
            fotos_drive.finalizada(texto)


def leer(id_pedido: str, foto: str) -> bytes | None:
    """La foto de un reporte, lista para mostrar. `foto` es lo que quedó en el reporte: la marca (foto grande) o la foto
    chica de los reportes viejos (base64 directo). None si no se encuentra."""
    try:
        texto = _leer_trozos(id_pedido) if foto == MARCA else foto
        if fotos_drive.es_de_drive(texto):
            _drive_listo()
            return fotos_drive.leer(texto)
        return base64.b64decode(texto) if texto else None
    except Exception:
        return None


# ---- Recibos de sueldo (reclamos de haberes, Edu 27/12/2026) --------------------------------------------------------
# Van a «Uso - Recibos» de Drive (o a la pestaña "Fotos reportes" si Drive falla), con la clave "recibo-<id del reclamo>"
# (el nombre del archivo NUNCA lleva el nombre de la persona). Se borran SOLAS cuando el reclamo pasa a finalizado y no
# entran en ninguna copia ni en la limpieza mensual. Si el reclamo se reabre, se puede adjuntar otro recibo.
RECIBO = "recibo-"


def guardar_recibo(id_pedido: str, grande: str) -> str:
    """Guarda el recibo del reclamo: foto o PDF en base64 (reemplaza el anterior si había). Devuelve la marca."""
    if not grande:
        return ""
    borrar_recibos([id_pedido])
    marca = guardar(RECIBO + id_pedido, grande, uso="Recibos")
    _poner_fecha(RECIBO + id_pedido)
    return marca


DIAS_TOPE = 60  # un recibo sin resolver se borra a los 2 meses desde que se subió
DIAS_AVISO = 7  # se avisa en la bandeja de Germán ROC unos días antes


def _poner_fecha(clave: str) -> None:
    """Anota (en la 4.ª columna de la primera fila de ese recibo) el día en que se subió, para el tope de 2 meses."""
    hoy = registro.ahora().strftime("%Y-%m-%d")
    lugar = _lugar()
    if isinstance(lugar, registro.Path):
        import csv
        valores = _filas()
        for r in valores[1:]:
            if r and r[0] == clave and len(r) < 4:
                r.append(hoy)
        with open(lugar, "w", newline="", encoding="utf-8-sig") as f:
            csv.writer(f, delimiter=";").writerows(valores)
    else:
        valores = lugar.get_all_values()
        for i, r in enumerate(valores, start=1):
            if r and r[0] == clave:
                lugar.update_cell(i, 4, hoy)
    _leer_trozos.clear()


def dias_de_recibos() -> dict[str, int]:
    """{id del reclamo: días desde que se subió el recibo} (de la planilla; los de Drive también se anotan acá)."""
    import datetime as dt
    hoy = registro.ahora().date()
    salida = {}
    for r in _filas()[1:]:
        if len(r) >= 4 and r[0].startswith(RECIBO) and r[3]:
            try:
                clave = r[0][len(RECIBO):]
                salida[clave] = max(salida.get(clave, 0), (hoy - dt.date.fromisoformat(r[3])).days)
            except ValueError:
                pass
    return salida


def recibos_por_vencer() -> list[str]:
    """Reclamos cuyo recibo se borra solo en DIAS_AVISO días o menos: para avisar en la bandeja de Germán ROC."""
    return [i for i, d in dias_de_recibos().items() if DIAS_TOPE - DIAS_AVISO <= d < DIAS_TOPE]


def borrar_recibos_vencidos() -> int:
    """Borra los recibos que pasaron el tope (por si nadie los resolvió). Devuelve cuántos quedaron sin borrar."""
    viejos = [i for i, d in dias_de_recibos().items() if d >= DIAS_TOPE]
    return borrar_recibos(viejos) if viejos else 0


def leer_recibo(id_pedido: str) -> bytes | None:
    """El recibo del reclamo (lo ven quien lo mandó y Germán ROC; la pantalla decide quién)."""
    _leer_trozos.clear()
    return leer(RECIBO + id_pedido, MARCA)


def _filas() -> list[list[str]]:
    lugar = _lugar()
    if lugar is None or (isinstance(lugar, registro.Path) and not lugar.exists()):
        return []
    if isinstance(lugar, registro.Path):
        import csv
        with open(lugar, newline="", encoding="utf-8-sig") as f:
            return list(csv.reader(f, delimiter=";"))
    return lugar.get_all_values()


def _sacar_filas(claves: set[str]) -> None:
    lugar = _lugar()
    if isinstance(lugar, registro.Path):
        import csv
        valores = _filas()
        with open(lugar, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f, delimiter=";")
            w.writerows([valores[0]] + [r for r in valores[1:] if not (r and r[0] in claves)])
    else:
        valores = lugar.get_all_values()
        for i in range(len(valores), 1, -1):  # de abajo para arriba, así no se corren los números
            if valores[i - 1] and valores[i - 1][0] in claves:
                lugar.delete_rows(i)
    _leer_trozos.clear()


@registro.con_reintentos
def borrar_recibos(ids_reclamos: list[str]) -> int:
    """Borra los recibos de esos reclamos: la foto de Drive (definitivo si el script lo permite; si no, a la papelera) y la
    fila de la planilla. Si Drive no responde, deja todo como está para reintentar (no se pierde el rastro). Devuelve
    cuántos recibos quedaron sin borrar."""
    claves = {RECIBO + i for i in ids_reclamos}
    filas = [r for r in _filas()[1:] if len(r) >= 3 and r[0] in claves]
    if not filas:
        return 0
    _drive_listo()
    por_clave: dict[str, str] = {}
    for r in sorted(filas, key=lambda r: int(r[1]) if r[1].isdigit() else 0):
        por_clave[r[0]] = por_clave.get(r[0], "") + r[2]
    sacar, fallaron = set(), 0
    for clave, texto in por_clave.items():
        if fotos_drive.es_de_drive(texto) and not fotos_drive.borrar(texto, definitivo=True):
            fallaron += 1
            continue
        sacar.add(clave)
    if sacar:
        _sacar_filas(sacar)
    return fallaron


def recibos_sin_borrar(ids_finalizados: list[str]) -> int:
    """Cuántos recibos de reclamos YA finalizados siguen guardados (para avisar en el Tablero de Omar, sin nombres)."""
    finales = {RECIBO + i for i in ids_finalizados}
    return len({r[0] for r in _filas()[1:] if r and r[0] in finales})


def reintentar_borrados(ids_finalizados: list[str]) -> int:
    """Vuelve a borrar los recibos de reclamos finalizados que quedaron. Devuelve cuántos siguen sin poder borrarse."""
    borrar_recibos_vencidos()
    pendientes = [i for i in ids_finalizados if (RECIBO + i) in {r[0] for r in _filas()[1:] if r}]
    return borrar_recibos(pendientes) if pendientes else 0
