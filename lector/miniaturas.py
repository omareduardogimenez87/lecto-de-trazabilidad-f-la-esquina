"""Foto en miniatura de un producto (para el Asistente).

De dónde sale, en este orden:
1. Una foto propia en  consultas/fotos/  con el código de barras o el SKU como nombre
   (ej. 7796285289362.jpg o 0000035384.png). Es lo más seguro.
2. La tienda web de la farmacia (farmacialaesquina.com.ar, plataforma Drubbit) y, si no
   la tiene, Farmacity (plataforma VTEX). Es la misma forma de pedir los productos que usa
   la app Farmacomparador (Ahorra+Sgo).
   Primero se busca por código de barras (es exacto). Por nombre solo se acepta la foto si
   el producto que devuelve la tienda empieza con la misma marca, para no mostrar otra cosa.
   Se pide una sola vez por producto (queda en memoria) y, si no contesta rápido, se sigue.
Si no hay foto, la app muestra un cuadrito con 💊 (la búsqueda sigue igual).
"""

from __future__ import annotations

import json
import re
import unicodedata
from concurrent.futures import ThreadPoolExecutor
import urllib.parse
import urllib.request
from pathlib import Path

CARPETA = Path(__file__).resolve().parent.parent / "consultas" / "fotos"
TIENDA = "https://farmacialaesquina.com.ar"
FARMACITY = "https://www.farmacity.com"
EXTENSIONES = (".jpg", ".jpeg", ".png", ".webp")
ESPERA = 3  # segundos


def foto_local(*codigos: str, carpeta: Path = CARPETA) -> Path | None:
    """La foto cargada a mano en consultas/fotos/, buscando por código de barras o SKU."""
    for c in codigos:
        c = (c or "").strip()
        if not c:
            continue
        for variante in dict.fromkeys((c, c.lstrip("0"))):
            for ext in EXTENSIONES:
                ruta = carpeta / f"{variante}{ext}"
                if ruta.exists():
                    return ruta
    return None


def _pedir(url: str, cuerpo: dict | None = None):
    """GET (o POST con JSON si hay cuerpo) y devuelve la respuesta ya leída como JSON."""
    encabezados = {"User-Agent": "Mozilla/5.0 (asistente-mostrador)", "Accept": "application/json"}
    datos = None
    if cuerpo is not None:
        datos = json.dumps(cuerpo).encode("utf-8")
        encabezados["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=datos, headers=encabezados)
    with urllib.request.urlopen(req, timeout=ESPERA) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def _normal(texto: str) -> str:
    t = unicodedata.normalize("NFKD", texto or "").encode("ascii", "ignore").decode().lower()
    return " ".join(re.findall(r"[a-z0-9]+", t))


def _misma_marca(buscado: str, encontrado: str) -> bool:
    """Por nombre: la primera palabra (la marca, ej. ADERMICINA) tiene que coincidir."""
    a, b = _normal(buscado).split(), _normal(encontrado).split()
    return bool(a and b) and (a[0] in b[:3])


def url_de_la_respuesta(datos, nombre: str = "") -> str | None:
    """Toma la primera imagen de la respuesta de búsqueda de la tienda (formato VTEX).

    Si se pasa nombre (búsqueda por texto), solo vale un producto de la misma marca.
    """
    if not isinstance(datos, list):
        return None
    for prod in datos:
        prod = prod or {}
        if nombre and not _misma_marca(nombre, prod.get("productName") or ""):
            continue
        for item in prod.get("items") or []:
            for img in item.get("images") or []:
                url = img.get("imageUrl")
                if isinstance(url, str) and url.startswith("http"):
                    return url
    return None


def foto_de_la_esquina(datos, ean: str = "", nombre: str = "") -> str | None:
    """Toma la foto de la respuesta de la tienda de La Esquina (plataforma Drubbit).

    Con ean: solo vale el producto con ese mismo código de barras.
    Con nombre: solo vale un producto de la misma marca.
    """
    productos = (((datos or {}).get("data") or {}).get("shop") or {}).get("products") if isinstance(datos, dict) else None
    for prod in productos or []:
        prod = prod or {}
        eans = {str(v.get("ean") or "").lstrip("0") for v in prod.get("variants") or [] if isinstance(v, dict)}
        if ean and ean.lstrip("0") not in eans:
            continue
        if not ean and nombre and not _misma_marca(nombre, prod.get("name") or ""):
            continue
        for img in prod.get("images") or []:
            img = img or {}
            for tam in ("square", "thumb"):
                url = (img.get(tam) or {}).get("fullUrl")
                if isinstance(url, str) and url.startswith("http"):
                    return url
    return None


def _en_la_esquina(ean: str = "", nombre: str = "") -> str | None:
    try:
        datos = _pedir(f"{TIENDA}/api/catalog/shop",
                       {"filters": ["shop"], "page": 1, "limit": 5, "search": ean or nombre})
    except Exception:
        return None  # la tienda no contesta: se prueba Farmacity
    return foto_de_la_esquina(datos, ean, nombre)


def _en_farmacity(consulta: str, nombre: str = "") -> str | None:
    try:
        datos = _pedir(f"{FARMACITY}/api/catalog_system/pub/products/search?{consulta}&_from=0&_to=2")
    except Exception:
        return None
    return url_de_la_respuesta(datos, nombre)


_memoria: dict[tuple[str, str], str | None] = {}


def foto_de_la_tienda(ean: str = "", nombre: str = "") -> str | None:
    """Pide la foto a las tiendas web: primero por código de barras y, si no, por nombre. None si no hay."""
    clave = ((ean or "").strip(), (nombre or "").strip())
    if clave in _memoria:
        return _memoria[clave]
    url = None
    ean, nombre = clave
    if ean:  # por código de barras: es exacto
        url = (_en_la_esquina(ean=ean)
               or _en_farmacity("fq=" + urllib.parse.quote(f"alternateIds_Ean:{ean}")))
    if not url and nombre:  # por nombre: solo si coincide la marca
        url = (_en_la_esquina(nombre=nombre)
               or _en_farmacity("ft=" + urllib.parse.quote(nombre), nombre))
    _memoria[clave] = url
    return url


def precargar(pedidos: list[tuple[str, str]]) -> None:
    """Busca varias fotos a la vez (en paralelo), así la búsqueda no tarda 5 veces más."""
    pedidos = [((e or "").strip(), (n or "").strip()) for e, n in pedidos]
    faltan = [p for p in dict.fromkeys(pedidos) if p not in _memoria and (p[0] or p[1])]
    if faltan:
        with ThreadPoolExecutor(max_workers=5) as ex:
            list(ex.map(lambda p: foto_de_la_tienda(*p), faltan))
