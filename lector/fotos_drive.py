"""📸 Fotos de reportes en el Google Drive de Edu (27/12/2026).

Cómo funciona: un Apps Script de Edu (apps_script/fotos_reportes.gs) corre COMO ÉL y guarda cada foto en la carpeta
"Fotos app La Esquina" (una subcarpeta por día). La cuenta de servicio de la app no sirve para esto: no tiene espacio
propio en Drive y Google rechaza lo que sube. Las fotos quedan privadas: la app las pide al script con una clave
(Secrets: fotos_drive_url y fotos_drive_clave) y nunca se comparten por link.

Lo que se guarda en el reporte (campo `foto`): "drive:<id>" si subió a Drive, o la foto chica en base64 de siempre si
Drive no está configurado o falló (así el reporte nunca se pierde). `leer`/`borrar` entienden las dos formas.
"""
from __future__ import annotations

import base64
import io
import json
import urllib.request

PREFIJO = "drive:"
ESPERA = 25  # segundos; el script de Google puede tardar en despertar
_url = ""
_clave = ""
ultimo_error = ""


def configurar(url: str = "", clave: str = "") -> None:
    global _url, _clave
    _url, _clave = (url or "").strip(), (clave or "").strip()


def configurar_desde(secretos: dict) -> None:
    configurar(secretos.get("fotos_drive_url", ""), secretos.get("fotos_drive_clave", ""))


def activo() -> bool:
    return bool(_url and _clave)


def es_de_drive(ref: str) -> bool:
    return bool(ref) and ref.startswith(PREFIJO)


def _llamar(datos: dict) -> dict:
    cuerpo = json.dumps({"clave": _clave, **datos}).encode()
    req = urllib.request.Request(_url, data=cuerpo, headers={"Content-Type": "text/plain;charset=utf-8"})
    with urllib.request.urlopen(req, timeout=ESPERA) as r:  # sigue solo la redirección de Google
        respuesta = json.loads(r.read().decode("utf-8"))
    if not respuesta.get("ok"):
        raise RuntimeError(str(respuesta.get("error", "sin respuesta")))
    return respuesta


def foto_buena(contenido: bytes, lado: int = 1800, calidad: int = 82) -> bytes:
    """Foto derecha (según el celular), hasta 1800 px y con buena calidad: se lee bien la letra chica."""
    from PIL import Image, ImageOps

    img = ImageOps.exif_transpose(Image.open(io.BytesIO(contenido))).convert("RGB")
    img.thumbnail((lado, lado))
    salida = io.BytesIO()
    img.save(salida, "JPEG", quality=calidad, optimize=True)
    return salida.getvalue()


def subir(jpeg: bytes, nombre: str = "foto", uso: str = "") -> str:
    """Sube un JPEG ya preparado y devuelve "drive:<id>". Falla con error si no se puede (el que llama decide)."""
    r = _llamar({"accion": "guardar", "nombre": f"{nombre}.jpg", "mime": "image/jpeg",
                 "uso": uso, "datos": base64.b64encode(jpeg).decode("ascii")})
    return PREFIJO + r["id"]


def guardar(contenido: bytes, nombre: str = "foto", uso: str = "") -> str:
    """Sube la foto a Drive y devuelve "drive:<id>". Si no se puede, devuelve la foto chica en base64 (planilla).
    Devuelve "" solo si la foto no se pudo ni abrir."""
    global ultimo_error
    from . import registro

    if activo():
        try:
            buena = foto_buena(contenido)
            ref = subir(buena, nombre, uso)  # uso: carpeta aparte ("Góndolas", "Precios"); sin uso, la de reportes
            ultimo_error = ""
            return ref
        except Exception as e:  # sin internet, script caído, clave mal: cae a la planilla
            ultimo_error = str(e)[:200]
    return registro.foto_chica(contenido)


def leer(ref: str) -> bytes | None:
    """Los bytes de la foto (JPEG), de Drive o de la planilla. None si no se pudo."""
    if not ref:
        return None
    if not es_de_drive(ref):
        try:
            return base64.b64decode(ref)
        except Exception:
            return None
    if not activo():
        return None
    try:
        return base64.b64decode(_llamar({"accion": "leer", "id": ref[len(PREFIJO):]})["datos"])
    except Exception:
        return None


def borrar(ref: str, definitivo: bool = False) -> bool:
    """Manda a la papelera de Drive la foto del reporte borrado (las de planilla se van con la fila)."""
    if not (es_de_drive(ref) and activo()):
        return False
    try:
        _llamar({"accion": "borrar", "id": ref[len(PREFIJO):], "definitivo": definitivo})
        return True
    except Exception:
        return False


def finalizada(ref: str) -> bool:
    """Marca la foto de un reporte ya finalizado: solo esas las puede limpiar el script el día 1 si falta espacio."""
    if not (es_de_drive(ref) and activo()):
        return False
    try:
        _llamar({"accion": "finalizada", "id": ref[len(PREFIJO):]})
        return True
    except Exception:
        return False


def listo() -> bool:
    """True si Drive está configurado (Secrets fotos_drive_url y fotos_drive_clave). Lee los Secrets la primera vez."""
    if not activo():
        try:
            import streamlit as st
            configurar_desde(st.secrets.to_dict())
        except Exception:
            pass
    return activo()


def subir_archivo(contenido: bytes, nombre: str, mime: str, uso: str) -> str:
    """Sube cualquier archivo (Excel, PDF, manual) a «Uso - <uso>». Devuelve "drive:<id>"; lanza error si no se puede."""
    r = _llamar({"accion": "guardar", "nombre": nombre, "mime": mime or "application/octet-stream", "uso": uso,
                 "datos": base64.b64encode(contenido).decode("ascii")})
    return PREFIJO + r["id"]


def listar(uso: str, maximo: int = 60) -> list[dict]:
    """Lo último guardado en «Uso - <uso>» (id, nombre, dia, mime, bytes), del más nuevo al más viejo. [] si no se puede
    (hace falta el script v2)."""
    try:
        return list(_llamar({"accion": "listar", "uso": uso, "max": maximo}).get("archivos", []))
    except Exception:
        return []


def traer(ref: str) -> tuple[bytes, str, str] | None:
    """(contenido, nombre, mime) de un archivo guardado. None si no se pudo."""
    if not (es_de_drive(ref) and activo()):
        return None
    try:
        r = _llamar({"accion": "leer", "id": ref[len(PREFIJO):]})
        return base64.b64decode(r["datos"]), r.get("nombre", "archivo"), r.get("mime", "")
    except Exception:
        return None
