"""Códigos de descuento (bonos) por laboratorio, sacados de la base de consultas.

Lee la tabla "7.1 Códigos de escaneo por laboratorio" y las promos de la sección 7 que
tienen código. Al buscar "andromaco" (o una marca: "hipoglos") el Asistente muestra el
código primero, antes que el resto de los resultados (pedido de Edu, 30/11/2026).
Solo muestra lo que está escrito en la base: si un laboratorio no tiene código, lo dice.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from .consultas import ARCHIVO, _fecha, normalizar


GENERICAS = {"solares", "todos", "productos"}
# Cómo se suele escribir en el mostrador lo que en el cartel figura abreviado.
ALIAS = {"lrp": ("la roche posay", "la roche", "laroche"), "loreal": ("l oreal",), "a derma": ("aderma",)}


@dataclass
class Promo:
    nombre: str
    descuento: str
    codigo: str
    hasta: date | None


# Omar, 5/12/2026: estos laboratorios también aplican descuento, aunque el % no esté cargado en la app.
SIN_PORCENTAJE = ("dominguez", "panalab", "casasco", "eucerin", "carolina codina", "eximia", "pierre fabre")


# Descuentos fijos de todo un laboratorio, sin vencimiento hasta nuevo aviso (laboratorio de Zafiro sin "Lab." -> %).
# Edu, 15/12/2026: "todo laboratorio Domínguez tiene 35% de descuento, se valida con Zafiro".
DESCUENTO_LABORATORIO = {"dominguez": 0.35}
# Descuento fijo por código de barras, sin fecha de fin (Edu, 22/12/2026): Dermacler emulsión x 200 ml 50%
DESCUENTO_CODIGO = {"7795334061010": 0.5}


@dataclass
class Bono:
    laboratorio: str  # "Andrómaco"
    marcas: str  # "Dermaglós, Aveno, Hipoglós, Bushi, Macril"
    codigo: str  # "5050100100420246" o el texto que haya ("Todos sus productos (sin código)")
    claves: list[str] = field(default_factory=list)
    promos: list[Promo] = field(default_factory=list)

    @property
    def sin_porcentaje_cargado(self) -> bool:
        """Laboratorios que aplican descuento pero sin el % cargado este mes (Omar, 5/12/2026): se confirma en Zafiro."""
        return any(_plano(self.laboratorio).startswith(x) for x in SIN_PORCENTAJE)

    @property
    def tiene_codigo(self) -> bool:
        return bool(re.fullmatch(r"\+?\d{4,}", self.codigo.replace(" ", "")))


def _plano(texto: str) -> str:
    """'L'Oréal' -> 'loreal', 'A-Derma' -> 'a derma' (para comparar)."""
    t = normalizar(texto).replace("'", "").replace("’", "")
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def _filas(lineas: list[str]) -> list[list[str]]:
    filas = []
    for ln in lineas:
        if not ln.strip().startswith("|") or re.fullmatch(r"\|?[\s:\-|]+\|?", ln.strip()):
            continue
        filas.append([c.strip().replace("**", "") for c in ln.strip().strip("|").split("|")])
    return filas[1:]  # sin el encabezado


def _seccion(texto: str, inicio: str) -> list[str]:
    """Las líneas de la sección cuyo título empieza con `inicio`, hasta el próximo título."""
    salida, adentro = [], False
    for ln in texto.splitlines():
        if ln.startswith("#"):
            if adentro:
                break
            adentro = inicio in re.sub(r"^#+\s*", "", ln)
            continue
        if adentro:
            salida.append(ln)
    return salida


def leer(archivo: Path = ARCHIVO) -> list[Bono]:
    if not archivo.exists():
        return []
    texto = archivo.read_text(encoding="utf-8")
    bonos = []
    for fila in _filas(_seccion(texto, "7.1 Códigos")):
        if len(fila) < 2:
            continue
        m = re.match(r"([^(]+)(?:\((.*)\))?", fila[0])
        nombre, marcas = m.group(1).strip(), (m.group(2) or "").strip()
        claves = {_plano(nombre)}
        claves |= {w for w in _plano(nombre).split() if len(w) >= 4 and w not in GENERICAS}
        claves |= {_plano(x) for x in marcas.split(",") if _plano(x)}
        claves |= {a for c in list(claves) for a in ALIAS.get(c, ())}
        bonos.append(Bono(nombre, marcas, fila[1], sorted(claves, key=len, reverse=True)))
    # Promos de la sección 7 con código numérico, asignadas al laboratorio que nombran.
    for fila in _filas(_seccion(texto, "Promociones vigentes")):
        if len(fila) < 5 or not re.fullmatch(r"\d{6,}", fila[2].replace(" ", "")):
            continue
        promo = Promo(fila[0], fila[1], fila[2], _fecha(fila[4]))
        for b in bonos:
            if _hay(b.claves, promo.nombre):
                b.promos.append(promo)
    return bonos


def _hay(claves: list[str], texto: str) -> bool:
    q = " " + _plano(texto) + " "
    return any(f" {c} " in q for c in claves)


def buscar(bonos: list[Bono], pregunta: str) -> list[Bono]:
    """Los laboratorios (o marcas) que aparecen en la búsqueda, como palabra entera."""
    if len(_plano(pregunta)) < 3:
        return []
    return [b for b in bonos if _hay(b.claves, pregunta)]


def promos_vigentes(bono: Bono, hoy: date) -> list[Promo]:
    return [p for p in bono.promos if p.hasta is None or p.hasta >= hoy]


SOLAR = ("solar", "solares", "sun", "anthelios", "capital soleil", "fotoprotector", "fps", "spf", "uvmune")
MARCAS_LOREAL = ("la roche posay", "la roche", "laroche", "lrp", "vichy", "cerave")


def de_oferta(bonos: list[Bono], laboratorio: str, producto: str) -> Bono | None:
    """El bono con código numérico que corresponde a una oferta (para validar en Zafiro), o None.

    L'Oréal se separa por producto: solo los solares usan el código "L'Oréal Solares"; el otro
    código es solo para LRP, Vichy y CeraVe (no para maquillaje o tinturas).
    """
    texto = f"{laboratorio} {producto}"
    es_solar = _hay(list(SOLAR), texto)
    for b in bonos:
        if not b.tiene_codigo or not _hay(b.claves, texto):
            continue
        lab = _plano(b.laboratorio)
        if lab.startswith("loreal"):
            solares = lab.endswith("solares")
            if solares != es_solar or (not solares and not _hay(list(MARCAS_LOREAL), texto)):
                continue
        return b
    return None


def linea_zafiro(bono: Bono | None) -> str:
    """Texto para las tarjetas: el código a escanear en Zafiro (vacío si no corresponde)."""
    return f"🎟️ Código para validar en Zafiro: `{bono.codigo}` ({bono.laboratorio})" if bono else ""
