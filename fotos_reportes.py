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
def guardar(id_pedido: str, grande: str) -> str:
    """Guarda la foto grande del reporte y devuelve la marca que queda en el reporte ("" si no había foto).
    Con Drive configurado la foto va a la carpeta privada de Edu y en la pestaña queda solo "drive:<id>"; si Drive falla,
    cae a la planilla como siempre."""
    if not grande:
        return ""
    if _drive_listo():
        try:
            grande = fotos_drive.subir(base64.b64decode(grande), id_pedido)
        except Exception as e:
            fotos_drive.ultimo_error = str(e)[:200]
    filas = [[id_pedido, str(i), grande[p:p + TROZO]] for i, p in enumerate(range(0, len(grande), TROZO))]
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
    return MARCA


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
