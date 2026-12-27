"""Foto en miniatura de un producto (para el Asistente).

De dónde sale, en este orden:
1. Una foto propia en  consultas/fotos/  con el código de barras o el SKU como nombre
   (ej. 7796285289362.jpg o 0000035384.png). Es lo más seguro.
2. La tienda web de la farmacia (farmacialaesquina.com.ar, plataforma Drubbit) y, si no
   la tiene, Farmacity, Farmalife y Farmaonline (plataforma VTEX). Es la misma forma de pedir los productos que usa
   la app Farmacomparador (Ahorra+Sgo).
   Primero se busca por código de barras (es exacto). Si no, por nombre: primero el nombre
   completo y después una búsqueda corta (marca + 2 palabras, ej. "dermaglos crema gel").
   De lo que devuelve la tienda se elige el más parecido, y solo si tiene la marca, coincide
   algún número (30 ml, fps 50) y al menos la mitad de las palabras. Así no sale otra cosa.
   Se pide una sola vez por producto (queda en memoria) y, si no contesta rápido, se sigue.
Si no hay foto, la app muestra un cuadrito con 💊 (la búsqueda sigue igual).
"""

from __future__ import annotations

import json
import re
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor
import urllib.parse
import urllib.error
import urllib.request
from pathlib import Path

CARPETA = Path(__file__).resolve().parent.parent / "consultas" / "fotos"
TIENDA = "https://farmacialaesquina.com.ar"
VTEX_TIENDAS = ("https://www.farmacity.com", "https://www.farmalife.com.ar", "https://www.farmaonline.com")
EXTENSIONES = (".jpg", ".jpeg", ".png", ".webp")
ESPERA = 3  # segundos
PRESUPUESTO = 6  # segundos como máximo buscando la foto de un mismo producto
ESPERA_PRECARGA = 4  # segundos que la pantalla espera las fotos; las que faltan llegan en la próxima recarga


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


_caidos: dict[str, float] = {}  # página -> cuándo dejó de contestar
SEGUNDOS_CAIDA = 30  # una página que no contesta no se vuelve a pedir durante este tiempo (27/12/2026)


def _pedir(url: str, cuerpo: dict | None = None):
    """GET (o POST con JSON si hay cuerpo) y devuelve la respuesta ya leída como JSON.

    Si la página no contestó (sin conexión o más de ESPERA segundos), durante SEGUNDOS_CAIDA se falla al toque en vez
    de volver a esperar en cada pedido: antes una búsqueda con la tienda lenta quedaba esperando minutos (27/12/2026).
    """
    import time
    pagina = urllib.parse.urlparse(url).netloc
    if time.monotonic() - _caidos.get(pagina, -1e9) < SEGUNDOS_CAIDA:
        raise OSError(f"{pagina} no contestó hace poco")
    encabezados = {"User-Agent": "Mozilla/5.0 (asistente-mostrador)", "Accept": "application/json"}
    datos = None
    if cuerpo is not None:
        datos = json.dumps(cuerpo).encode("utf-8")
        encabezados["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=datos, headers=encabezados)
    try:
        with urllib.request.urlopen(req, timeout=ESPERA) as r:
            return json.loads(r.read().decode("utf-8", "replace"))
    except (TimeoutError, ConnectionError, urllib.error.URLError) as e:
        if not isinstance(e, urllib.error.HTTPError):  # un error de la página (404, 500) no es "caída"
            _caidos[pagina] = time.monotonic()
        raise


def _normal(texto: str) -> str:
    t = unicodedata.normalize("NFKD", texto or "").encode("ascii", "ignore").decode().lower()
    return " ".join(re.findall(r"[a-z]+|[0-9]+", t))


# Palabras que no sirven para distinguir un producto de otro.
COMUNES = {"de", "del", "la", "el", "los", "las", "x", "y", "con", "para", "en", "por",
           "ml", "g", "gr", "grs", "mg", "cc", "l", "kg", "un", "u", "unid", "unidades"}


def _palabras(texto: str) -> list[str]:
    return [w for w in _normal(texto).split() if w not in COMUNES]


def parecido(buscado: str, encontrado: str, marca: str = "") -> float:
    """Qué tanto se parece el nombre que devuelve la tienda al buscado (0 a 1).

    Reglas para no mostrar la foto de otro producto:
    - tiene que estar la marca (o la primera palabra si no hay marca);
    - si el buscado tiene números (30 ml, 250, fps 50), al menos uno tiene que coincidir;
    - después cuenta cuántas palabras del buscado aparecen en el encontrado.
    """
    a, b = _palabras(buscado), set(_palabras(encontrado))
    if not a or not b:
        return 0.0
    marca_ok = _palabras(marca)
    if not marca_ok:
        marca_ok = a[:1]
    if not all(w in b for w in marca_ok):
        return 0.0
    numeros = [w for w in a if w.isdigit()]
    if numeros and not any(w in b for w in numeros):
        return 0.0
    return sum(w in b for w in a) / len(a)


MINIMO = 0.5  # al menos la mitad de las palabras tienen que coincidir


def _mejor(candidatos, nombre: str, marca: str = "") -> str | None:
    """De [(nombre en la tienda, url de la foto)], la foto del que más se parece."""
    puntaje, url = max(((parecido(nombre, n, marca), u) for n, u in candidatos if u), default=(0, None))
    return url if puntaje >= MINIMO else None


def _primera_imagen_vtex(prod) -> str | None:
    for item in (prod or {}).get("items") or []:
        for img in item.get("images") or []:
            url = img.get("imageUrl")
            if isinstance(url, str) and url.startswith("http"):
                return url
    return None


def _productos_vtex(datos) -> list:
    if isinstance(datos, dict):  # búsqueda inteligente: {"products": [...]}
        datos = datos.get("products")
    return [p for p in datos or [] if isinstance(p, dict)] if isinstance(datos, list) else []


def url_de_la_respuesta(datos, nombre: str = "", marca: str = "") -> str | None:
    """La foto de la respuesta de una tienda VTEX (Farmacity).

    Sin nombre (búsqueda por código de barras): la primera. Con nombre: la del más parecido.
    """
    productos = _productos_vtex(datos)
    if not nombre:
        return next((u for u in map(_primera_imagen_vtex, productos) if u), None)
    return _mejor([(p.get("productName") or "", _primera_imagen_vtex(p)) for p in productos], nombre, marca)


def _foto_drubbit(prod) -> str | None:
    for img in prod.get("images") or []:
        img = img or {}
        for tam in ("square", "thumb"):
            url = (img.get(tam) or {}).get("fullUrl")
            if isinstance(url, str) and url.startswith("http"):
                return url
    return None


def _elegido_de_la_esquina(datos, ean: str = "", nombre: str = "", marca: str = ""):
    """El producto de la respuesta de La Esquina (plataforma Drubbit) que corresponde.

    Con ean: solo vale el producto con ese mismo código de barras.
    Con nombre: el que más se parece (ver parecido()).
    """
    productos = (((datos or {}).get("data") or {}).get("shop") or {}).get("products") if isinstance(datos, dict) else None
    productos = [p for p in productos or [] if isinstance(p, dict)]
    if ean:
        for prod in productos:
            eans = _eans(prod)
            if ean.lstrip("0") in eans:
                return prod
        if not nombre:
            return None
    puntaje, prod = max(((parecido(nombre, p.get("name") or "", marca), p) for p in productos),
                        default=(0, None), key=lambda x: x[0])
    return prod if puntaje >= MINIMO else None


def _numero(x) -> float | None:
    try:
        n = float(x)
    except (TypeError, ValueError):
        return None
    return n if n > 0 else None


def _descripcion(prod) -> str:
    """Descripción de la página, sin etiquetas HTML y cortada a un largo razonable."""
    texto = next((prod.get(k) for k in ("shortDescription", "description", "descripcion")
                  if isinstance(prod.get(k), str) and prod.get(k).strip()), "")
    texto = re.sub(r"<[^>]+>", " ", texto)
    texto = re.sub(r"\s+", " ", texto.replace("&nbsp;", " ")).strip()
    return texto if len(texto) <= 600 else texto[:600].rsplit(" ", 1)[0] + "…"


_ACCION = re.compile(r"acci[oó]n\s+terap[eé]utica\s*[:\-]?\s*([^.\n<|;]{3,90})", re.IGNORECASE)


def _textos(x):
    if isinstance(x, str):
        yield x
    elif isinstance(x, dict):
        for v in x.values():
            yield from _textos(v)
    elif isinstance(x, list):
        for v in x:
            yield from _textos(v)


def accion_de_la_ficha(prod) -> str:
    """La "Acción terapéutica" tal cual la escribe la página de La Esquina en la ficha, si la tiene.

    Se copia el texto (no se inventa nada); si la ficha no lo dice, queda vacío.
    """
    for t in _textos(prod or {}):
        m = _ACCION.search(re.sub(r"<[^>]+>", " ", t).replace("&nbsp;", " "))
        if m:
            return re.sub(r"\s+", " ", m.group(1)).strip(" ,:-")
    return ""


def link_drubbit(prod) -> dict | None:
    """Ficha del producto en la página de La Esquina: {"link", "precio", "antes", "sku"}.

    precio = precio web de hoy; antes = precio tachado (solo si es mayor). None si no hay link.
    """
    if not (prod and prod.get("urlName") and prod.get("id")):
        return None
    variante = next((v for v in prod.get("variants") or [] if isinstance(v, dict)), {})
    pv = variante.get("pvPrice") or {}
    precio = _numero(pv.get("price"))
    antes = _numero(pv.get("prevPrice"))
    sku = str(variante.get("sku") or prod.get("sku") or "").strip()
    return {"link": f"{TIENDA}/p/{prod['urlName']}/{prod['id']}", "precio": precio,
            "antes": antes if precio and antes and antes > precio else None, "sku": sku,
            "ean": str(variante.get("ean") or "").strip(), "descripcion": _descripcion(prod),
            "accion": accion_de_la_ficha(prod)}


def foto_de_la_esquina(datos, ean: str = "", nombre: str = "", marca: str = "") -> str | None:
    prod = _elegido_de_la_esquina(datos, ean, nombre, marca)
    return _foto_drubbit(prod) if prod else None


def _eans(prod) -> set[str]:
    """Códigos de barras de un producto de la web. Un artículo puede traer varios, separados por coma
    (Edu, 11/12/2026: "7793742004346,7793742005459,7795354820123")."""
    return {e.strip().lstrip("0") for v in prod.get("variants") or [] if isinstance(v, dict)
            for e in str(v.get("ean") or "").split(",")} - {""}


def mismos_numeros(buscado: str, encontrado: str) -> bool:
    """Todos los números del buscado están en el encontrado (600 y 20 en "Actron 600 x 20")."""
    b = set(_palabras(encontrado))
    return all(w in b for w in _palabras(buscado) if w.isdigit())


def es_el_mismo(prod, ean: str = "", nombre: str = "") -> bool:
    """Para el precio web, el ID y el link hay que estar seguros de que es ESA presentación.

    Si la página tiene código de barras: tiene que ser el mismo. Si no lo tiene: tienen que
    coincidir todos los números del nombre (concentración y cantidad). Una foto parecida
    sirve, pero un precio de otra presentación no (Actron 600 x 20 no es el x 10).
    """
    eans = _eans(prod)
    if ean and eans:
        return ean.lstrip("0") in eans
    return bool(nombre) and mismos_numeros(nombre, prod.get("name") or "")


def _en_la_esquina(ean: str = "", nombre: str = "", marca: str = "", busqueda: str = ""):
    """(foto, ficha con link y precio web) en la página de La Esquina; (None, None) si no está.

    La foto puede ser de un producto parecido; la ficha (precio, ID, link) solo si es el mismo.
    """
    try:
        datos = _pedir(f"{TIENDA}/api/catalog/shop",
                       {"filters": ["shop"], "page": 1, "limit": 24, "search": busqueda or ean or nombre})
    except Exception:
        return None, None  # la tienda no contesta: se prueban las otras
    prod = _elegido_de_la_esquina(datos, ean, nombre, marca)
    if not prod:
        return None, None
    return _foto_drubbit(prod), (link_drubbit(prod) if es_el_mismo(prod, ean, nombre) else None)


def _en_vtex(base: str, ean: str = "", nombre: str = "", marca: str = "", busqueda: str = "") -> str | None:
    if ean:
        urls = [f"{base}/api/catalog_system/pub/products/search?fq="
                + urllib.parse.quote(f"alternateIds_Ean:{ean}") + "&_from=0&_to=2"]
    else:
        q = urllib.parse.quote(busqueda or nombre)
        # La búsqueda inteligente (la del buscador de la página) encuentra más; si falla, la del catálogo.
        urls = [f"{base}/api/io/_v/api/intelligent-search/product_search/?query={q}&count=24&page=1&locale=es-AR",
                f"{base}/api/catalog_system/pub/products/search?ft={q}&_from=0&_to=23"]
    for url in urls:
        try:
            datos = _pedir(url)
        except Exception:
            continue  # solo si falla se prueba la otra búsqueda (si contesta vacío, no está)
        return url_de_la_respuesta(datos, "" if ean else nombre, marca)
    return None


def _en_las_otras(ean: str = "", nombre: str = "", marca: str = "", busqueda: str = "") -> str | None:
    """Farmacity, Farmalife y Farmaonline (todas VTEX), en ese orden."""
    return next((u for base in VTEX_TIENDAS if (u := _en_vtex(base, ean, nombre, marca, busqueda))), None)


def busqueda_corta(nombre: str, marca: str = "") -> str:
    """Nombre largo → búsqueda corta, como la escribiría una persona.

    "Crema Gel Dermaglós Repuesto Facial Ultra Hidratacion 50g" (marca Dermaglos)
    → "dermaglos crema gel". Las tiendas encuentran más con pocas palabras.
    """
    marca_n = _palabras(marca) or _palabras(nombre)[:1]
    resto = [w for w in _palabras(nombre) if w not in marca_n and not w.isdigit() and len(w) > 2]
    return " ".join(marca_n + resto[:2])


def busquedas(nombre: str, marca: str = "") -> list[str]:
    """De más precisa a más amplia: nombre completo, búsqueda corta y solo la marca.

    Con solo la marca ("bengue") la tienda devuelve todos los de esa marca y se elige el
    que más se parece (o el del mismo código de barras).
    """
    solo_marca = " ".join(_palabras(marca) or _palabras(nombre)[:1])
    return list(dict.fromkeys(x for x in (nombre, busqueda_corta(nombre, marca), solo_marca) if x))


_memoria: dict[tuple[str, str, str], str | None] = {}
_links: dict[tuple[str, str, str], dict | None] = {}


def _clave(ean: str = "", nombre: str = "", marca: str = "") -> tuple[str, str, str]:
    return ((ean or "").strip(), (nombre or "").strip(), (marca or "").strip())


def foto_de_la_tienda(ean: str = "", nombre: str = "", marca: str = "") -> str | None:
    """Pide la foto a las tiendas web: primero por código de barras y, si no, por nombre. None si no hay.

    De paso guarda el link y el precio web del producto en La Esquina (ver web_de_la_esquina).
    """
    clave = _clave(ean, nombre, marca)
    if clave in _memoria:
        return _memoria[clave]
    ean, nombre, marca = clave
    foto = link = None
    import time
    limite = time.monotonic() + PRESUPUESTO  # no seguir probando tiendas y búsquedas sin fin (27/12/2026)
    if ean:  # por código de barras: es exacto
        foto, link = _en_la_esquina(ean=ean)
        foto = foto or _en_las_otras(ean=ean)
    if nombre and not (foto and link):  # por nombre: el nombre completo y, si no, una búsqueda corta
        for i, busqueda in enumerate(busquedas(nombre, marca)):
            if time.monotonic() > limite:
                break
            if not link:  # con el código de barras también: si aparece ese mismo producto, es ese
                f, link = _en_la_esquina(ean=ean, nombre=nombre, marca=marca, busqueda=busqueda)
                foto = foto or f
            if i < 2:  # en las otras farmacias, solo marca sola sería demasiado amplio y lento
                foto = foto or _en_las_otras(nombre=nombre, marca=marca, busqueda=busqueda)
            if foto and link:
                break
    _links[clave] = link
    _memoria[clave] = foto
    return foto


def web_de_la_esquina(ean: str = "", nombre: str = "", marca: str = "") -> dict | None:
    """{"link", "precio", "antes"} del producto en farmacialaesquina.com.ar (si ya se buscó y está)."""
    return _links.get(_clave(ean, nombre, marca))


_ventana = [0.0, -1e9]  # inicio y último fin de la espera de fotos de la pantalla actual


def precargar(pedidos: list[tuple]) -> None:
    """Busca varias fotos a la vez (en paralelo), así la búsqueda no tarda mucho más."""
    pedidos = [tuple((x or "").strip() for x in (tuple(p) + ("", "", ""))[:3]) for p in pedidos]
    faltan = [p for p in dict.fromkeys(pedidos) if p not in _memoria and (p[0] or p[1])]
    ahora = time.monotonic()
    if ahora - _ventana[1] > 3:  # pantalla nueva: vuelve a empezar el tiempo de espera
        _ventana[0] = ahora
    resto = max(0.0, ESPERA_PRECARGA - (ahora - _ventana[0]))  # la pantalla pide fotos varias veces: espera 4 s en total
    if faltan:
        # Se espera como mucho ESPERA_PRECARGA segundos: el resultado sale primero y las fotos que falten se siguen
        # buscando aparte y aparecen en la próxima recarga (Edu, 27/12/2026: la búsqueda quedaba "buscando").
        from concurrent.futures import wait
        _pedidas.update(_clave(*p) for p in faltan)  # así foto_sin_esperar no las vuelve a pedir
        ex = ThreadPoolExecutor(max_workers=10)
        try:
            wait([ex.submit(foto_de_la_tienda, *p) for p in faltan], timeout=resto)
        finally:
            ex.shutdown(wait=False)
            _ventana[1] = time.monotonic()


def foto_sin_esperar(ean: str = "", nombre: str = "", marca: str = "") -> tuple[str | None, bool]:
    """(foto, ya_se_busco) sin trabar la pantalla: si todavía no se buscó, la pide aparte.

    Sirve para la tanda de carteles: la foto aparece en la próxima recarga (el próximo escaneo).
    """
    local = foto_local(ean)
    if local:
        return str(local), True
    clave = _clave(ean, nombre, marca)
    if clave in _memoria:
        return _memoria[clave], True
    if clave not in _pedidas:
        import threading

        _pedidas.add(clave)
        threading.Thread(target=foto_de_la_tienda, args=clave, daemon=True).start()
    return None, False


_pedidas: set[tuple[str, str, str]] = set()


def esperar_fotos(eans: list[str], segundos: float = 4.0) -> None:
    """Pide las fotos que falten (en paralelo) y espera un poco a que lleguen, así al abrir un grupo
    se ven la primera vez (Omar, 5/12/2026: antes salían recién al cerrarlo y abrirlo de nuevo)."""
    import time

    claves = []
    for ean in dict.fromkeys(e for e in eans if e):
        foto, listo = foto_sin_esperar(ean)
        if not listo:
            claves.append(_clave(ean, "", ""))
    limite = time.monotonic() + segundos
    while claves and time.monotonic() < limite:
        time.sleep(0.15)
        claves = [c for c in claves if c not in _memoria]


def link_de_busqueda(texto: str) -> str:
    """El buscador de la página de La Esquina con lo escrito (ej. .../shop?search=Bengue)."""
    return f"{TIENDA}/shop?search=" + urllib.parse.quote(texto.strip())


_busquedas_web: dict[str, list[dict]] = {}


def productos_de_la_esquina(texto: str, limite: int = 10) -> list[dict]:
    """Lo que muestra la página de La Esquina al buscar ese texto (igual que su buscador).

    Cada uno: nombre, marca, foto, link, precio, antes, sku, ean, descripcion, accion.
    Lista vacía si no hay nada o la página no contesta.
    """
    clave = _normal(texto)
    if not clave:
        return []
    if clave in _busquedas_web:
        return _busquedas_web[clave]
    try:
        datos = _pedir(f"{TIENDA}/api/catalog/shop",
                       {"filters": ["shop"], "page": 1, "limit": limite, "search": texto.strip()})
    except Exception:
        return []  # no se guarda: la próxima vez se vuelve a probar
    productos = (((datos or {}).get("data") or {}).get("shop") or {}).get("products") if isinstance(datos, dict) else None
    salida = []
    for prod in productos or []:
        if not isinstance(prod, dict):
            continue
        ficha = link_drubbit(prod)
        if not ficha:
            continue
        marca = (prod.get("brand") or {}).get("name", "") if isinstance(prod.get("brand"), dict) else ""
        salida.append({"nombre": prod.get("name") or "", "marca": marca, "foto": _foto_drubbit(prod), **ficha})
    _busquedas_web[clave] = salida
    return salida
