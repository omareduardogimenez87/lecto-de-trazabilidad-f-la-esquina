"""Buscar por necesidad ("protector hepático", "tos", "alergia"): sugiere productos de la lista OTC de la farmacia (Edu, 31/12/2026).

Reglas (notas datos-sensibles y miniaturas-fotos):
- La acción sale SOLO de datos cargados (Accion_Terapeutica.csv por SKU o por droga, Referencia_Productos.csv por marca), copiada
  tal cual. Nunca se inventa ni se completa de memoria. Las palabras de cada necesidad son solo para buscar en esos textos.
- "Venta libre" solo si está confirmado: categoría "Medicamentos Venta Libre" de la web de La Esquina, la lista ANMAT 4714/2026 o
  una farmacéutica (consultas/Necesidades_Confirmadas.csv: producto;venta_libre = si/no). El resto se rotula "lista OTC de la
  farmacia (no confirma venta libre)".
- Los que dan duda de ser con receta (bomba de protones, corticoides, AINE fuertes...) se muestran con "⚠ puede necesitar receta"
  (Edu, 31/12/2026: "ponelos a todos, yo te voy marcando"). Para sacar un producto: "no" en consultas/Necesidades_Confirmadas.csv.
- Si no hay nada cargado para esa necesidad, se dice.
"""
from __future__ import annotations

import csv
import re
from dataclasses import dataclass
from difflib import SequenceMatcher
from functools import lru_cache
from pathlib import Path

from . import accion, catalogo, ofertas, referencias, vademecum, venta_libre
from .consultas import normalizar

CONFIRMADAS = Path(__file__).resolve().parent.parent / "consultas" / "Necesidades_Confirmadas.csv"
MAXIMO = 8

# necesidad -> (frases con las que la piden, palabras que se buscan en la acción cargada)
NECESIDADES: dict[str, tuple[tuple[str, ...], tuple[str, ...]]] = {
    "protector hepático": (("protector hepatico", "hepatico", "hepatoprotector", "higado", "higado graso"), ("hepat", "colerit")),
    "acidez o protector gástrico": (("protector gastrico", "gastrico", "acidez", "antiacido", "acidez estomacal", "ardor estomacal"),
                                    ("gastric", "acidez", "antiacid")),
    "tos": (("tos", "tos seca", "tos con flema", "antitusivo", "expectorante", "flema"), ("tos ", "antitusiv", "expectorant", "mucolit")),
    "alergia": (("alergia", "alergias", "alergico", "antialergico", "antihistaminico"), ("alerg", "antihistam")),
    "dolor": (("dolor", "dolor de cabeza", "dolor de muelas", "analgesico", "calmante"), ("analges", "dolor")),
    "fiebre": (("fiebre", "febril", "antipiretico", "bajar la fiebre"), ("antipiret", "fiebre")),
    "dolor de garganta": (("garganta", "dolor de garganta", "faringitis", "anginas", "afonia"), ("garganta", "faring")),
    "dolor muscular": (("dolor muscular", "muscular", "contractura", "contracturas", "torcedura"), ("relajante muscular", "contractura", "muscul")),
    "gripe o resfrío": (("gripe", "resfrio", "resfriado", "antigripal", "congestion"), ("antigripal", "gripe", "resfr")),
    "vitaminas": (("vitamina", "vitaminas", "multivitaminico", "defensas", "suplemento vitaminico"), ("vitamin",)),
    "cicatrización de la piel": (("cicatrizante", "cicatrizar", "cicatrizacion", "heridas"), ("cicatriz", "piel", "dermat")),
    # Sin datos hoy: se avisa "no tengo nada cargado" (el 31/12/2026 ningún producto OTC tiene acción cargada para esto).
    "diarrea": (("diarrea", "antidiarreico"), ("diarrea",)),
    "constipación": (("constipacion", "estrenimiento", "laxante", "no puedo ir de cuerpo"), ("laxant", "constip")),
    "náuseas o mareo": (("nauseas", "vomitos", "mareo", "mareos", "antiemetico"), ("nausea", "vomit", "antiemet", "mareo")),
    "gases": (("gases", "flatulencia", "hinchazon", "meteorismo", "antiflatulento"), ("flatul",)),
    "insomnio": (("insomnio", "sueno", "para dormir"), ("insomn", "sueno")),
}
RELLENO = {"para", "el", "la", "los", "las", "de", "del", "un", "una", "algo", "que", "sirva", "quiero", "necesito", "busco",
           "contra", "con", "mi", "me", "dame", "hay", "tenes", "tenemos", "remedio", "remedios", "pastilla", "pastillas", "producto", "productos"}
# Acciones que dan duda de ser con receta: no se sugieren hasta que una farmacéutica confirme que son de venta libre.
DUDOSAS = ("bomba de protones", "corticoide", "cox-2", "etoricoxib", "ketorolac", "meloxicam", "piroxicam", "indometacina",
           "dexketoprofeno", "flurbiprofeno", "naproxeno", "tramadol", "ulipristal", "anticonceptivo", "antibiotico")


@dataclass(frozen=True)
class Sugerido:
    producto: str
    accion: str
    fuente: str
    confirmado: bool  # venta libre confirmado en los datos
    dudoso: bool      # duda de receta: se muestra con el aviso
    origen: str = ""
    excluido: bool = False  # una farmacéutica dijo que NO es de venta libre: no se sugiere


def _limpia(texto: str) -> str:
    return " ".join(w for w in re.findall(r"[a-z0-9]+", normalizar(texto)) if w not in RELLENO)


def _parecida(a: str, b: str) -> bool:
    return a == b or (len(a) >= 5 and len(b) >= 5 and SequenceMatcher(None, a, b).ratio() >= 0.85)


def detectar(pregunta: str) -> str | None:
    """La necesidad que se pide ("protector hepático", "higado", "tos con flema") o None. Gana la frase más larga."""
    q = _limpia(pregunta)
    if not q or re.search(r"\d{4,}", q):
        return None
    palabras = q.split()
    mejor, largo = None, 0
    for nombre, (frases, _) in NECESIDADES.items():
        for f in frases:
            fp = _limpia(f).split()
            n = len(fp)
            for i in range(0, len(palabras) - n + 1):
                if all(_parecida(a, b) for a, b in zip(palabras[i:i + n], fp)) and n > largo:
                    mejor, largo = nombre, n
    # Solo si la pregunta es esa necesidad (no un nombre de producto que la contiene: "tos" dentro de otra cosa)
    if mejor is None or len(palabras) > largo + 2:
        return None
    return mejor


@lru_cache(maxsize=2)
def _confirmadas(mtime: float) -> dict[str, bool]:
    if not CONFIRMADAS.exists():
        return {}
    with CONFIRMADAS.open(encoding="utf-8-sig", newline="") as f:
        return {normalizar(r["producto"]).strip(): normalizar(r.get("venta_libre", "")).strip().startswith("s")
                for r in csv.DictReader(f, delimiter=";") if r.get("producto") and (r.get("venta_libre") or "").strip()}


@lru_cache(maxsize=2)
def _catalogo_vl(mtime: float) -> frozenset[str]:
    if not catalogo.ARCHIVO.exists():
        return frozenset()
    return frozenset(p.sku.lstrip("0") for p in catalogo.leer() if "venta libre" in normalizar(p.categoria))


@lru_cache(maxsize=2)
def _vademecum_por_codigo(mtime: float) -> dict:
    out = {}
    for _, (_, ruta) in vademecum.fuentes().items():
        for c in vademecum.leer(ruta):
            if c.codigo:
                out.setdefault(c.codigo.lstrip("0"), c)
    return out


def _mt(p: Path) -> float:
    return p.stat().st_mtime if p.exists() else 0.0


def productos_con_accion() -> tuple[Sugerido, ...]:
    """Cada marca de la lista OTC de ofertas con la acción cargada (si la hay)."""
    tabla = accion.leer()
    refs = referencias.leer()
    por_codigo = _vademecum_por_codigo(sum(_mt(r) for _, (_, r) in vademecum.fuentes().items()))
    vl_web = _catalogo_vl(_mt(catalogo.ARCHIVO))
    vl_anmat = {x.codigo.lstrip("0") for x in venta_libre.cargados()} | {x.id.lstrip("0") for x in venta_libre.cargados()}
    conf = _confirmadas(_mt(CONFIRMADAS))
    vistos: dict[str, Sugerido] = {}
    for o in ofertas.leer():
        nombre = o.producto.strip()
        if not nombre or nombre in vistos:
            continue
        dato, fuente = accion.del_sku(tabla, o.id or ""), "archivo de acciones (SKU)"
        if not dato and o.codigo and (c := por_codigo.get(o.codigo.lstrip("0"))):
            dato, fuente = accion.de_la_droga(tabla, c.droga), "acción de la droga (vademécum)"
        if not dato:
            dato, fuente = referencias.buscar(refs, nombre), "referencia de la marca"
        texto = (dato or {}).get("accion", "")
        sku, cod = (o.id or "").lstrip("0"), (o.codigo or "").lstrip("0")
        confirmado = sku in vl_web or sku in vl_anmat or cod in vl_anmat
        clave = normalizar(nombre).strip()
        if clave in conf:
            confirmado = conf[clave]
        dudoso = (not confirmado) and any(d in normalizar(texto) for d in DUDOSAS)
        vistos[nombre] = Sugerido(nombre, texto, fuente if texto else "", confirmado, dudoso,
                                  "web de La Esquina" if sku in vl_web else ("lista ANMAT" if confirmado else ""),
                                  excluido=conf.get(clave) is False)
    return tuple(vistos.values())


def sugerencias(necesidad: str, lista: tuple[Sugerido, ...] | None = None, maximo: int = MAXIMO) -> tuple[list[Sugerido], int, int]:
    """(los que se muestran, cuántos hay en total, cuántos se sacaron porque una farmacéutica dijo que NO son de venta libre). Primero venta libre confirmada."""
    lista = productos_con_accion() if lista is None else lista
    palabras = NECESIDADES[necesidad][1]
    coinciden = [s for s in lista if s.accion and any(w in normalizar(s.accion) + " " for w in palabras)]
    hallados = [s for s in coinciden if not s.excluido]
    hallados.sort(key=lambda s: (not s.confirmado, s.dudoso, s.producto))
    return hallados[:maximo], len(hallados), len(coinciden) - len(hallados)
