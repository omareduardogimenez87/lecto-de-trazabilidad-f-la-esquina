"""Precio regular de Zafiro Mitre (lista del 9/12/2026) por código de barras exacto.

Zafiro muestra siempre el precio regular (sin descuento); el descuento se aplica aparte (Omar, 11/12/2026).
Edu eligió (11/12): si una oferta no tiene precio regular propio, se usa el de Zafiro, en el escáner, los
carteles y el Asistente. El precio cargado a mano o validado por Omar (✏️) manda sobre este.
La lista es toda la de Zafiro Mitre con precio (consultas/Zafiro_Precios.csv: código, precio, fecha, descripción, laboratorio).
"""
from __future__ import annotations

import csv
import re
from dataclasses import replace
from functools import lru_cache
from pathlib import Path

from . import coincidencia

ARCHIVO = Path(__file__).resolve().parent.parent / "consultas" / "Zafiro_Precios.csv"
NOTA = "Precio regular de Zafiro (9/12/2026)"


@lru_cache(maxsize=1)
def _filas(mtime: float = 0.0) -> dict[str, dict]:
    if not ARCHIVO.exists():
        return {}
    with open(ARCHIVO, encoding="utf-8") as f:
        return {r["ean"].strip().lstrip("0"): r for r in csv.DictReader(f)}  # sin ceros adelante: se busca igual con o sin ellos


@lru_cache(maxsize=1)
def precios(mtime: float = 0.0) -> dict[str, float]:
    return {e: float(r["precio"]) for e, r in _filas(mtime).items() if r.get("precio")}


def _mtime() -> float:
    return ARCHIVO.stat().st_mtime if ARCHIVO.exists() else 0.0


def _limpio(codigo: str) -> str:
    return "".join(ch for ch in str(codigo or "") if ch.isdigit()).lstrip("0")


def id_escrito(texto: str) -> str:
    """"id 46942", "ID 46942", "id46942" o "ID: 46942" -> "0000046942" (el ID interno de Zafiro, de 10 cifras).
    Edu, 23/12/2026: los IDs cortos (5 cifras o menos) se buscan con el prefijo "id". Otro texto vuelve igual."""
    import re
    m = re.fullmatch(r"\s*id\s*[:#.\-]?\s*(\d{1,10})\s*", texto or "", re.IGNORECASE)
    return m.group(1).zfill(10) if m else texto


def ficha(codigo: str) -> dict | None:
    """Nombre, presentación, laboratorio y precio regular de un código EXACTO de la lista de Zafiro."""
    r = _filas(_mtime()).get(_de_zafiro(codigo))
    return _armar(r) if r else None


def id_interno(codigo: str) -> str:
    """Código interno de Zafiro (10 dígitos, ej. 0000148336) de un código de barras o interno."""
    r = _filas(_mtime()).get(_de_zafiro(codigo))
    return (r.get("id") or "").zfill(10) if r and r.get("id") else ""


def _armar(r: dict) -> dict:
    nombre, _, resto = (r.get("descripcion") or "").partition("|")
    return {"ean": r["ean"], "producto": nombre.strip(), "presentacion": resto.replace("|", " ").strip(),
            "laboratorio": r.get("laboratorio") or "", "precio": float(r["precio"]) if r.get("precio") else None,
            "fecha": r.get("fecha") or ""}


def _sin_tildes(t: str) -> str:
    """Minúsculas y sin tildes; "genérico/generica/gen." valen todos "gen" (Edu, 12/12/2026)."""
    import re
    import unicodedata
    t = "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")
    return re.sub(r"\bgener\w*", "gen", t)


normalizar = _sin_tildes


@lru_cache(maxsize=1)
def _indice(mtime: float = 0.0) -> list[tuple[dict, str]]:
    """Cada fila con su nombre ya sin tildes: así buscar no limpia 39 mil nombres en cada búsqueda (15/12/2026)."""
    return [(r, _sin_tildes(r.get("descripcion") or "")) for r in _filas(mtime).values()]


def _texto_busqueda(r: dict, nombre: str) -> str:
    """Nombre + presentación sin tildes (la presentación trae el "x 200 ml" que distingue un Vital 3 de otro)."""
    return f"{nombre} {_sin_tildes(r.get('presentacion') or '')}"


def buscar(texto: str, maximo: int = 8) -> list[dict]:
    """Código exacto o todas las palabras en el nombre (sin tildes ni mayúsculas). Los que tienen precio, primero."""
    t = (texto or "").strip()
    if re.fullmatch(r"\d[\d ]{5,}", t):  # código con espacios de más ("7791 2742 00472")
        t = t.replace(" ", "")
    if t.isdigit() and len(t) >= 6:
        f = ficha(t)
        return [f] if f else []
    claves = coincidencia.claves(_sin_tildes(t), ignorar=())
    if not claves or sum(len(w) for w in claves) < 3:
        return []
    hallados = []
    for r, nombre in _indice(_mtime()):
        texto = _texto_busqueda(r, nombre)
        if coincidencia.coincide(texto, claves):
            en_nombre = all(coincidencia.coincide(nombre.split("|")[0], [w]) for w in claves if w.isdigit())
            hallados.append((not r.get("precio"), not en_nombre, coincidencia.orden(nombre.split("|")[0], claves), r))
    hallados.sort(key=lambda x: (x[1], x[0], x[2]))
    return [_armar(x[3]) for x in hallados[:maximo]]


ARCHIVO_EQUIV = Path(__file__).resolve().parent.parent / "consultas" / "Zafiro_Equivalentes.csv"


@lru_cache(maxsize=1)
def _equivalentes(mtime: float = 0.0) -> dict[str, str]:
    """Códigos de barras viejos o de las listas de comercial que en Zafiro son el MISMO artículo con otro código
    (Edu, 11/12/2026: un artículo puede tener 4 o 5 códigos). Código de la lista -> código de Zafiro."""
    if not ARCHIVO_EQUIV.exists():
        return {}
    with open(ARCHIVO_EQUIV, encoding="utf-8") as f:
        return {r["codigo"].lstrip("0"): r["codigo_zafiro"].lstrip("0") for r in csv.DictReader(f)}


@lru_cache(maxsize=1)
def _por_codigo_interno(mtime: float = 0.0) -> dict[str, str]:
    """Código interno de Zafiro (el de 10 dígitos, ej. 0000148336) -> código de barras de la fila."""
    return {r["id"]: e for e, r in _filas(mtime).items() if r.get("id")}


def _de_zafiro(codigo: str) -> str:
    c = _limpio(codigo)
    if c in _filas(_mtime()):
        return c
    if c in _por_codigo_interno(_mtime()):  # el código interno de Zafiro, con o sin ceros adelante
        return _por_codigo_interno(_mtime())[c]
    m = ARCHIVO_EQUIV.stat().st_mtime if ARCHIVO_EQUIV.exists() else 0.0
    return _equivalentes(m).get(c, c)


def precio(codigo: str) -> float | None:
    c = _de_zafiro(codigo)
    return precios(_mtime()).get(c) if c else None


def _derivado_del_porcentaje(o) -> bool:
    """El precio final del Excel sale de su regular por (1 - %): es una cuenta, no un precio fijo de comercial."""
    return bool(o.descuento and o.precio and o.precio_oferta is not None
                and abs(o.precio * (1 - o.descuento) - o.precio_oferta) <= 1)


def regular_de_zafiro(o):
    """Para una oferta con precio derivado del % (Edu, 11/12 y 29/12/2026: el regular real es el de Zafiro): devuelve
    (precio de Zafiro, "ok") si se puede usar, (precio, "dudoso") si Zafiro da más barato con una fecha anterior a la
    tanda (comercial pudo tener un dato más nuevo), o (None, "") si no aplica. Sin precios de relleno (menos de $3)."""
    from datetime import date

    if not o.codigo or not _derivado_del_porcentaje(o):
        return None, ""
    ficha_z = ficha(o.codigo)
    p = ficha_z["precio"] if ficha_z else None
    if not p or p < 3 or abs(p - o.precio) <= 0.5:
        return None, ""
    if p < o.precio and (not ficha_z["fecha"] or date.fromisoformat(ficha_z["fecha"]) < o.desde):
        return p, "dudoso"
    return p, "ok"


def completar(lista):
    """Las mismas ofertas, con el precio de Zafiro en las que no traen precio regular ni precio final. Y en las que
    traen un precio calculado desde el %, el regular de Zafiro y la oferta recalculada (Edu, 29/12/2026)."""
    salida = []
    for o in lista:
        if o.codigo and o.precio is None and o.precio_oferta is None and (p := precio(o.codigo)):
            o = replace(o, precio=p, nota=f"{o.nota} · {NOTA}".strip(" ·"))
        elif (r := regular_de_zafiro(o)) and r[1] == "ok":
            o = replace(o, precio=r[0], precio_oferta=round(r[0] * (1 - o.descuento), 2),
                        precio_excel=o.precio, oferta_excel=o.precio_oferta,
                        nota=f"{o.nota} · regular de Zafiro".strip(" ·"))
        salida.append(o)
    return salida


def con_zafiro(funcion):
    """Decorador de los lectores de ofertas (listas o Lectura con .ofertas)."""
    import functools

    @functools.wraps(funcion)
    def envuelta(*a, **k):
        r = funcion(*a, **k)
        if isinstance(r, list):
            return completar(r)
        if hasattr(r, "ofertas"):
            r.ofertas = completar(r.ofertas)
        return r
    return envuelta


# Cambios de precio de Zafiro (Edu, 26/12/2026): cada vez que se carga un reporte de cambios queda anotada la fecha de
# CARGA (cuándo entró a la app) y el período de los cambios (cuándo cambió el precio en Zafiro). No se confunden.
ARCHIVO_CARGAS = ARCHIVO.parent / "Zafiro_Cargas.json"
ARCHIVO_CAMBIOS = ARCHIVO.parent / "Zafiro_Cambios.csv"


def cargas() -> list[dict]:
    """Las cargas de cambios de precio, la más nueva primero: carga, desde, hasta (fechas ISO), cantidad, nota."""
    import json

    if not ARCHIVO_CARGAS.exists():
        return []
    datos = json.loads(ARCHIVO_CARGAS.read_text(encoding="utf-8")).get("cargas", [])
    return sorted(datos, key=lambda c: c["carga"], reverse=True)


def cambios(carga: str = "") -> list[dict]:
    """Artículos con precio nuevo de una carga (la última si no se dice): ean, id, descripcion, laboratorio,
    anterior, nuevo y fecha_cambio."""
    if not ARCHIVO_CAMBIOS.exists():
        return []
    if not carga:
        todas = cargas()
        carga = todas[0]["carga"] if todas else ""
    with open(ARCHIVO_CAMBIOS, encoding="utf-8") as f:
        return [r for r in csv.DictReader(f) if r["carga"] == carga]


def rotulo_carga(c: dict) -> str:
    """"Cargados el 26/12 · cambios del 21/12 al 24/12"."""
    from datetime import date

    f = lambda s: date.fromisoformat(s).strftime("%d/%m")
    desde, hasta = f(c["desde"]), f(c["hasta"])
    periodo = desde if desde == hasta else f"{desde} al {hasta}"
    return f"Cargados el {f(c['carga'])} · cambios del {periodo}" + (" · carga parcial" if c.get("parcial") else "")


# Cruces de la lista de Zafiro con las ofertas del mes (Edu, 29/12/2026): cada cruce tiene su botón con la fecha del
# cruce y se borra solo a la semana, como Carteles a retirar. Para sumar uno: agregar su fecha a Cruces_Precios.json.
ARCHIVO_CRUCES = ARCHIVO.parent / "Cruces_Precios.json"
DIAS_DEL_CRUCE = 7


def cruce_vigente(hoy):
    """La fecha del cruce más nuevo que todavía está dentro de su semana (None si ya pasó o no hay)."""
    import json
    from datetime import date

    if not ARCHIVO_CRUCES.exists():
        return None
    fechas = [date.fromisoformat(f) for f in json.loads(ARCHIVO_CRUCES.read_text(encoding="utf-8")).get("cruces", [])]
    vigentes = [f for f in fechas if 0 <= (hoy - f).days <= DIAS_DEL_CRUCE]
    return max(vigentes, default=None)


def fecha_de_carga():
    """El día en que entró a la app el último listado o reporte de Zafiro (None si no hay): sale del dato, no se escribe."""
    from datetime import date

    c = [x for x in cargas() if not x.get("parcial")]  # una carga parcial (archivo cortado) no cuenta como "actualizado"
    return date.fromisoformat(c[0]["carga"]) if c else None


def cartel_actualizado() -> str:
    """"Precios actualizados desde Zafiro: dd/mm/aaaa" (Edu, 29/12/2026); vacío si no hay ninguna carga."""
    f = fecha_de_carga()
    return f"Precios actualizados desde Zafiro: {f:%d/%m/%Y}" if f else ""


def dudosas_vigentes(lista, dia):
    """Ofertas vigentes hoy con precio de Excel y de Zafiro que no coinciden y Zafiro más barato con fecha anterior a la
    tanda (comercial pudo tener un dato más nuevo): [(oferta, precio_zafiro, fecha_zafiro)], sin repetir códigos."""
    vistos, salida = set(), []
    for o in lista:
        if not (o.desde and o.hasta and o.desde <= dia <= o.hasta) or not o.codigo:
            continue
        p, estado = regular_de_zafiro(o)
        clave = o.codigo.strip().lstrip("0")
        if estado == "dudoso" and clave not in vistos:
            vistos.add(clave)
            f = ficha(o.codigo)
            salida.append((o, p, f["fecha"] if f else ""))
    return salida


@lru_cache(maxsize=1)
def _vocabulario(mtime: float = 0.0) -> tuple[str, ...]:
    return tuple(sorted({w for _, n in _indice(mtime) for w in re.findall(r"[a-z]{4,}", n)}))


def corregir(texto: str) -> str:
    """"ibuprofreno 600" -> "ibuprofeno 600": corrige errores de tipeo con las palabras de la lista de Zafiro (Edu, 29/12/2026).
    Devuelve "" si no hay nada que corregir o si la frase corregida tampoco encuentra nada."""
    from bisect import bisect_left
    from difflib import get_close_matches

    vocab = _vocabulario(_mtime())
    if not vocab:
        return ""
    salida, cambio = [], False
    for w in _sin_tildes(texto or "").split():
        if len(w) < 4 or not w.isalpha():
            salida.append(w)
            continue
        i = bisect_left(vocab, w)
        if i < len(vocab) and vocab[i].startswith(w):  # existe (o es el comienzo de una palabra que existe)
            salida.append(w)
            continue
        cerca = get_close_matches(w, [v for v in vocab if v[0] == w[0] and abs(len(v) - len(w)) <= 2], n=1, cutoff=0.8)
        if cerca:
            salida.append(cerca[0])
            cambio = True
        else:
            salida.append(w)
    nuevo = " ".join(salida)
    return nuevo if cambio and buscar(nuevo, 1) else ""


# Flecha de cambio de precio (Edu, 30/12/2026): si el precio regular de un código cambió en los últimos 7 días, al escanear
# y en el Asistente se ve "Subió 5% · 28/12 · antes $X" o "Bajó ...". Sale del reporte de cambios de Zafiro; si no hay un
# precio anterior confiable, no se muestra nada.
DIAS_DE_FLECHA = 7


@lru_cache(maxsize=2)
def _cambios_por_codigo(mtime: float = 0.0) -> dict:
    """{ean: último cambio} del reporte de cambios (el de fecha_cambio más nueva)."""
    from datetime import date

    if not ARCHIVO_CAMBIOS.exists():
        return {}
    ultimo: dict = {}
    with open(ARCHIVO_CAMBIOS, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            try:
                fecha = date.fromisoformat(r["fecha_cambio"])
                ant, nue = float(r["anterior"]), float(r["nuevo"])
            except (ValueError, KeyError):
                continue
            if r["ean"] not in ultimo or fecha > ultimo[r["ean"]]["fecha"]:
                ultimo[r["ean"]] = {"fecha": fecha, "anterior": ant, "nuevo": nue}
    return ultimo


def cambio_reciente(codigo: str, hoy):
    """{"sentido": "sube"|"baja", "pct", "fecha", "anterior", "nuevo"} si el regular cambió en los últimos 7 días, o None.
    Sin precios de relleno (menos de $3), sin cambios disparatados (más de 3 veces) y solo si el precio nuevo es el
    que Zafiro tiene hoy (si no, el reporte quedó viejo)."""
    f = ficha(codigo) if codigo else None
    if not f or not f["precio"]:
        return None
    mt = ARCHIVO_CAMBIOS.stat().st_mtime if ARCHIVO_CAMBIOS.exists() else 0.0
    c = _cambios_por_codigo(mt).get(f["ean"])
    if not c or not (0 <= (hoy - c["fecha"]).days <= DIAS_DE_FLECHA):
        return None
    ant, nue = c["anterior"], c["nuevo"]
    if ant < 3 or nue < 3 or ant == nue or max(ant, nue) / min(ant, nue) > 3 or abs(nue - f["precio"]) > 1:
        return None
    return {"sentido": "sube" if nue > ant else "baja", "pct": round(abs(nue - ant) / ant * 100),
            "fecha": c["fecha"], "anterior": ant, "nuevo": nue}
