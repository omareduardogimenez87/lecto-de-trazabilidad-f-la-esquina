"""📨 Fotos de góndola que la app no pudo leer y que lee Claude (Edu, 27/12/2026).

Flujo (sin IA paga, sin API): en el perfil Omar, "Mandar a Claude" deja la foto (achicada, en celdas de texto) en la
pestaña "Góndola pendientes" de la planilla. Cuando Edu escribe "leé las pendientes" en el chat, Claude lee la foto de
ahí, escribe su lectura (grupos con código de Zafiro; lo dudoso aparte) en la columna `respuesta`, pone estado "leída"
y BORRA la foto de las celdas. La app muestra la respuesta y se pasa a la lista de carteles.

Una fila por foto: id, fecha, quien, estado, respuesta, p1..p10 (la foto en base64, 45.000 letras por celda).
"""
from __future__ import annotations

import base64
import csv
import io
import uuid
from pathlib import Path

from . import registro

PESTANA = "Góndola pendientes"
ARCHIVO = registro.CARPETA / "gondola_pendientes.csv"
PARTES = 10
TROZO = 45000
COLUMNAS = ["id", "fecha", "quien", "estado", "respuesta"] + [f"p{i}" for i in range(1, PARTES + 1)]
PENDIENTE, LEIDA, NO_SE_PUDO = "pendiente", "leída", "no se pudo"
MAXIMO_LETRAS = PARTES * TROZO


def foto_para_mandar(contenido: bytes) -> str:
    """Achica la foto (se ven los nombres chicos) hasta que entra en las celdas. "" si no hay forma."""
    from PIL import Image, ImageOps

    img = ImageOps.exif_transpose(Image.open(io.BytesIO(contenido))).convert("RGB")
    for lado, calidad in ((1800, 72), (1600, 66), (1400, 60), (1200, 55), (1000, 50)):
        copia = img.copy()
        copia.thumbnail((lado, lado))
        salida = io.BytesIO()
        copia.save(salida, "JPEG", quality=calidad, optimize=True)
        texto = base64.b64encode(salida.getvalue()).decode("ascii")
        if len(texto) <= MAXIMO_LETRAS:
            return texto
    return ""


def partir(texto: str) -> list[str]:
    return [texto[i:i + TROZO] for i in range(0, len(texto), TROZO)]


def juntar(fila: dict) -> bytes:
    """Foto de una fila (para que Claude la lea)."""
    return base64.b64decode("".join(fila.get(f"p{i}", "") for i in range(1, PARTES + 1)))


def _lugar(crear: bool = False):
    if registro._planilla is None:
        return ARCHIVO
    libro = registro._planilla.spreadsheet
    hoja = registro._hoja_por_titulo(libro, PESTANA)
    if hoja is not None:
        return hoja
    if not crear:
        return None
    hoja = registro._nueva_pestana(libro, title=PESTANA, rows=200, cols=len(COLUMNAS))
    hoja.update([COLUMNAS], "A1", value_input_option="RAW")
    return hoja


@registro.con_reintentos
def leer(con_foto: bool = False) -> list[dict]:
    """Las filas (sin el texto de la foto, salvo con_foto=True), la más nueva primero."""
    lugar = _lugar()
    if lugar is None or (isinstance(lugar, Path) and not lugar.exists()):
        return []
    if isinstance(lugar, Path):
        with open(lugar, encoding="utf-8-sig", newline="") as f:
            filas = list(csv.DictReader(f, delimiter=";"))
    else:
        valores = lugar.get_all_values()
        if len(valores) < 2:
            return []
        filas = [dict(zip(valores[0], f + [""] * (len(valores[0]) - len(f)))) for f in valores[1:]]
    for f in filas:
        f["tiene_foto"] = any(f.get(f"p{i}") for i in range(1, PARTES + 1))
        if not con_foto:
            for i in range(1, PARTES + 1):
                f.pop(f"p{i}", None)
    return filas[::-1]


@registro.con_reintentos
def mandar(contenido: bytes, quien: str) -> str:
    """Guarda la foto como pendiente y devuelve su id. Lanza ValueError si no entra en las celdas."""
    texto = foto_para_mandar(contenido)
    if not texto:
        raise ValueError("La foto es demasiado grande para guardarla.")
    fila = {c: "" for c in COLUMNAS}
    fila.update(id=uuid.uuid4().hex[:8], fecha=registro.ahora().strftime(registro.FORMATO_FECHA), quien=quien,
                estado=PENDIENTE)
    for i, trozo in enumerate(partir(texto), start=1):
        fila[f"p{i}"] = trozo
    lugar = _lugar(crear=True)
    if isinstance(lugar, Path):
        lugar.parent.mkdir(parents=True, exist_ok=True)
        nuevo = not lugar.exists()
        with open(lugar, "a", newline="", encoding="utf-8-sig" if nuevo else "utf-8") as f:
            w = csv.DictWriter(f, fieldnames=COLUMNAS, delimiter=";")
            if nuevo:
                w.writeheader()
            w.writerow(fila)
    else:
        lugar.append_rows([[fila[c] for c in COLUMNAS]], value_input_option="RAW")
    return fila["id"]


@registro.con_reintentos
def borrar(id_foto: str) -> bool:
    """Saca la fila (y con ella lo que quede de la foto)."""
    lugar = _lugar()
    if lugar is None:
        return False
    if isinstance(lugar, Path):
        if not lugar.exists():
            return False
        with open(lugar, encoding="utf-8-sig", newline="") as f:
            filas = list(csv.DictReader(f, delimiter=";"))
        quedan = [f for f in filas if f.get("id") != id_foto]
        with open(lugar, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=COLUMNAS, delimiter=";")
            w.writeheader()
            w.writerows(quedan)
        return len(quedan) != len(filas)
    ids = lugar.col_values(1)
    if id_foto not in ids:
        return False
    lugar.delete_rows(ids.index(id_foto) + 1)
    return True


@registro.con_reintentos
def responder(id_foto: str, respuesta: str, estado: str = LEIDA) -> bool:
    """Lo que hace Claude (acá solo para las pruebas y el uso local): escribe la lectura y BORRA la foto."""
    lugar = _lugar()
    if lugar is None:
        return False
    vacias = [""] * PARTES
    if isinstance(lugar, Path):
        if not lugar.exists():
            return False
        with open(lugar, encoding="utf-8-sig", newline="") as f:
            filas = list(csv.DictReader(f, delimiter=";"))
        hallada = False
        for f in filas:
            if f.get("id") == id_foto:
                f.update(estado=estado, respuesta=respuesta, **{f"p{i}": "" for i in range(1, PARTES + 1)})
                hallada = True
        with open(lugar, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=COLUMNAS, delimiter=";")
            w.writeheader()
            w.writerows(filas)
        return hallada
    ids = lugar.col_values(1)
    if id_foto not in ids:
        return False
    fila = ids.index(id_foto) + 1
    lugar.update([[estado, respuesta] + vacias], f"D{fila}", value_input_option="RAW")
    return True
