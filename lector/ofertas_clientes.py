"""Ofertas animadas para la pantalla de clientes (Edu, 27/12/2026).

Elige, de las ofertas reales y vigentes, las que se muestran a los clientes alternadas con el reloj: lo que más
descuento real tiene contra el precio regular de Zafiro, "¡Últimos días!", lo que conviene según el clima y según
la fecha (Reyes, vuelta al cole, Día de la Madre...), y una "también en oferta" del mismo rubro al escanear.

Reglas (Edu / coordinador):
- Solo venta libre y perfumería. Venta libre = lista ANMAT de la farmacia (consultas/Venta_Libre_ANMAT.csv) o un
  código que Edu aprobó (consultas/Ofertas_Clientes_Aprobados.csv). Perfumería = rubro conocido (no "Otros").
  Si no hay un dato que lo confirme, NO se muestra; esos casos van a la lista de dudosos para que Edu los tilde.
- Solo ofertas vigentes con código exacto; el regular es el de Zafiro (o el cargado de Zafiro en la oferta).
  El % es el real (precio de oferta contra regular). Los 50 % no se muestran como 2x1; 2x1/3x2/2da unidad no van.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

from . import carteles, rubros, stock_mitre, venta_libre, zafiro
from .ofertas import Oferta, mismo_codigo, solo_digitos, suspendida

APROBADOS = Path(__file__).resolve().parent.parent / "consultas" / "Ofertas_Clientes_Aprobados.csv"
DESCUENTO_MINIMO = 0.05  # menos de 5 % real no se muestra
ULTIMOS_DIAS = 3
RUBROS_PERFUMERIA = {"Fragancias", "Uñas", "Capilares", "Labios", "Ojos", "Rostro (maquillaje)", "Solares",
                     "Limpieza facial", "Corporal", "Cuidado facial", "Higiene y bebé", "Repelentes", "Accesorios"}

# Rubros que conviene mostrar según el clima / la fecha.
CALOR = ("Solares", "Repelentes", "Corporal", "Limpieza facial", "Cuidado facial")
FRIO_LLUVIA = ("Corporal", "Cuidado facial", "Capilares", "Higiene y bebé")
ORDEN_GRUPOS = ("OTC", "Pañales", "Perfumes", "Cremas", "Solares", "Otros")
REGALOS = ("Fragancias", "Rostro (maquillaje)", "Labios", "Ojos", "Uñas")


@dataclass
class Tarjeta:
    codigo: str
    nombre: str
    presentacion: str
    rubro: str
    regular: float
    final: float
    pct: int  # descuento real, entero
    hasta: date | None
    dias: int | None  # días que faltan para que venza (0 = hoy)
    venta_libre: bool
    desde: date | None = None
    lab: str = ""

    @property
    def ahorro(self) -> float:
        return self.regular - self.final

    def a_dict(self) -> dict:
        return {"codigo": self.codigo, "nombre": self.nombre, "pres": self.presentacion, "rubro": self.rubro,
                "regular": round(self.regular, 2), "final": round(self.final, 2), "pct": self.pct,
                "ahorro": round(self.ahorro, 2), "dias": self.dias,
                "hasta": f"{self.hasta:%d/%m}" if self.hasta else "",
                "desde": self.desde.isoformat() if self.desde else "", "lab": self.lab, "venta_libre": bool(self.venta_libre),
                "vigencia": (f"{self.desde:%d/%m} al {self.hasta:%d/%m/%Y}" if self.desde and self.hasta else
                             (f"hasta el {self.hasta:%d/%m/%Y}" if self.hasta else ""))}


def aprobados() -> set[str]:
    """Códigos (sin ceros a la izquierda) que Edu confirmó como de venta libre o perfumería."""
    try:
        with APROBADOS.open(encoding="utf-8", newline="") as f:
            return {solo_digitos(r["codigo"]).lstrip("0") for r in csv.DictReader(f, delimiter=";")
                    if r.get("codigo") and (r.get("correcto") or "").strip().lower() in ("1", "si", "sí", "x", "✔", "true")}
    except OSError:
        return set()


def _venta_libre() -> set[str]:
    return {solo_digitos(v.codigo).lstrip("0") for v in venta_libre.cargados() if v.codigo}


def _regular(o: Oferta) -> float | None:
    """El regular de Zafiro (código exacto); si no está, el que trae la oferta ("Precio regular de Zafiro")."""
    return zafiro.precio(o.codigo) or o.precio


def _final(o: Oferta, regular: float) -> float | None:
    if o.es_2x1() or o.tipo() in ("3x2", "2da unidad"):
        return None
    if o.precio_oferta is not None:
        return o.precio_oferta
    if o.descuento:
        return regular * (1 - o.descuento)
    return None


def categoria(o: Oferta, libres: set[str], ok: set[str]) -> str:
    """"venta_libre", "perfumeria" o "" (no se muestra). La venta libre solo con dato que la confirme."""
    codigo = solo_digitos(o.codigo).lstrip("0")
    if codigo in libres or codigo in ok:
        return "venta_libre"
    if rubros.rubro(o) in RUBROS_PERFUMERIA and not o.otc:
        return "perfumeria"
    return ""


def _tarjeta(o: Oferta, hoy: date, libres: set[str], ok: set[str]) -> Tarjeta | None:
    if not o.codigo or o.vigencia(hoy) != "vigente" or not o.hasta or o.hasta < hoy:
        return None
    if suspendida(o.producto):
        return None
    cat = categoria(o, libres, ok)
    if not cat or not stock_mitre.hay(o.codigo):  # sin stock en la Mitre (o sin dato) no se muestra
        return None
    regular = _regular(o)
    if not regular:
        return None
    final = _final(o, regular)
    if not final or final >= regular:
        return None
    pct = round((1 - final / regular) * 100)
    if pct < DESCUENTO_MINIMO * 100:
        return None
    fin = o.hasta if o.hasta.year < 2030 else None
    return Tarjeta(solo_digitos(o.codigo), carteles.nombre_del_cartel(o.producto, ""), o.presentacion or "",
                   rubros.rubro(o), regular, final, pct, fin, (fin - hoy).days if fin else None, cat == "venta_libre", o.desde, o.laboratorio or "")


def todas(listas: list[list[Oferta]], hoy: date, aprobadas: set[str] | None = None) -> list[Tarjeta]:
    """Una tarjeta por código (la de mayor descuento real), de más a menos descuento."""
    libres, ok = _venta_libre(), aprobados() if aprobadas is None else aprobadas
    mejor: dict[str, Tarjeta] = {}
    for lista in listas:
        for o in lista:
            t = _tarjeta(o, hoy, libres, ok)
            if t is None:
                continue
            clave = t.codigo.lstrip("0")
            if clave not in mejor or t.pct > mejor[clave].pct:
                mejor[clave] = t
    return sorted(mejor.values(), key=lambda t: (-t.pct, -t.ahorro, t.nombre))


def dudosos(listas: list[list[Oferta]], hoy: date, aprobadas: set[str] | None = None) -> list[Oferta]:
    """Ofertas vigentes con descuento real que NO se muestran porque falta un dato que confirme que son de venta libre
    o perfumería (típico: del Excel OTC de comercial, sin estar en la lista ANMAT). Para que Edu las tilde."""
    libres, ok = _venta_libre(), aprobados() if aprobadas is None else aprobadas
    vistos, salida = set(), []
    for lista in listas:
        for o in lista:
            if (not o.codigo or o.vigencia(hoy) != "vigente" or categoria(o, libres, ok)
                    or not stock_mitre.hay(o.codigo)):
                continue
            regular = _regular(o)
            final = _final(o, regular) if regular else None
            if not (regular and final and final < regular):
                continue
            clave = solo_digitos(o.codigo).lstrip("0")
            if clave not in vistos:
                vistos.add(clave)
                salida.append(o)
    return salida


def _variadas(tarjetas: list[Tarjeta], cuantas: int) -> list[Tarjeta]:
    """Las primeras `cuantas`, una sola presentación por producto."""
    familias, salida = set(), []
    for t in tarjetas:
        f = " ".join(t.nombre.split()[:2]).lower()
        if f not in familias:
            familias.add(f)
            salida.append(t)
    return salida[:cuantas]


def _por_rubro(tarjetas: list[Tarjeta], rubros_: tuple[str, ...], solo_libres: bool = False) -> list[Tarjeta]:
    return [t for t in tarjetas if t.rubro in rubros_ or (solo_libres and t.venta_libre)]


def fecha_especial(hoy: date) -> tuple[str, tuple[str, ...]] | None:
    """(título, rubros) si hay una fecha para destacar. Reyes, vuelta al cole, Madre, Padre, Niño, San Valentín, Navidad."""
    def tercer_domingo(anio: int, mes: int) -> date:
        d = date(anio, mes, 1)
        d += timedelta(days=(6 - d.weekday()) % 7)
        return d + timedelta(days=14)

    a = hoy.year
    if date(a, 12, 1) <= hoy <= date(a, 12, 24):
        return "Para regalar en Navidad 🎁", REGALOS
    if hoy.month == 12 and hoy.day >= 26:
        return "Para estrenar en Año Nuevo ✨", REGALOS
    if hoy.month == 1 and hoy.day <= 6:
        return "Para Reyes 👑", REGALOS
    if date(a, 2, 5) <= hoy <= date(a, 3, 15):
        return "Vuelta al cole 🎒", ("Higiene y bebé", "Capilares", "Repelentes")
    if date(a, 2, 7) <= hoy <= date(a, 2, 14):
        return "San Valentín 💝", REGALOS
    for mes, titulo, rs in ((6, "Para el Día del Padre 👔", ("Fragancias", "Corporal")),
                            (8, "Para el Día de las Infancias 🧸", ("Higiene y bebé",)),
                            (10, "Para el Día de la Madre 💐", REGALOS + ("Cuidado facial", "Corporal"))):
        fin = tercer_domingo(a, mes)
        if fin - timedelta(days=14) <= hoy <= fin:
            return titulo, rs
    return None


def clima_rubros(temperatura: float | None, lluvia: bool) -> tuple[str, tuple[str, ...]] | None:
    """(título, rubros) según el clima de Santiago. Sin dato, None."""
    if lluvia:
        return "Días de lluvia ☔", FRIO_LLUVIA
    if temperatura is None:
        return None
    if temperatura >= 30:
        return f"Con {round(temperatura)}° hace falta cuidarse ☀️", CALOR
    if temperatura < 10:
        return "Con este frío ❄️", FRIO_LLUVIA
    return None


def grupo(t: Tarjeta) -> str:
    """El rubro "de vidriera" para alternar (Edu, 27/12): OTC, pañales, perfumes, cremas, solares, el resto."""
    n = t.nombre.upper()
    if t.venta_libre:
        return "OTC"
    if t.rubro == "Solares":
        return "Solares"
    if t.rubro == "Fragancias":
        return "Perfumes"
    if "PAÑAL" in n or "PANAL" in n or n.startswith("PAÑ ") or "BABYSEC" in n or "HUGGIES" in n or "PAMPERS" in n:
        return "Pañales"
    if t.rubro in ("Cuidado facial", "Corporal"):
        return "Cremas"
    return "Otros"


def alternados(tarjetas: list[Tarjeta]) -> list[Tarjeta]:
    """Una de cada grupo por vuelta (OTC, pañales, perfumes, cremas, solares, el resto), cada grupo de mayor a menor descuento:
    nunca salen varias seguidas del mismo rubro."""
    grupos: dict[str, list[Tarjeta]] = {g: [] for g in ORDEN_GRUPOS}
    for t in tarjetas:
        grupos[grupo(t)].append(t)
    salida = []
    while any(grupos.values()):
        for g in ORDEN_GRUPOS:
            if grupos[g]:
                salida.append(grupos[g].pop(0))
    return salida


def conteo(tarjetas: list[Tarjeta]) -> dict[str, int]:
    """Cuántas ofertas vigentes (con stock, si el filtro está prendido) hay en cada grupo."""
    cuenta = {g: 0 for g in ORDEN_GRUPOS}
    for t in tarjetas:
        cuenta[grupo(t)] += 1
    return cuenta


def seleccion(tarjetas: list[Tarjeta], hoy: date, maximo: int = 12) -> list[dict]:
    """Lo que viaja a la pantalla: [{"tipo", "titulo", ...tarjeta}] ya ordenado. El clima se resuelve en el navegador
    (con la temperatura que baja de Open-Meteo): acá se manda el listado por rubro para cada caso."""
    salida: list[dict] = []
    usados: set[str] = set()
    familias: set[str] = set()  # una sola presentación por producto (no cinco Babysec seguidas)

    def sumar(t: Tarjeta, tipo: str, titulo: str) -> None:
        familia = " ".join(t.nombre.split()[:2]).lower()
        if t.codigo not in usados and familia not in familias and len(salida) < maximo:
            usados.add(t.codigo)
            familias.add(familia)
            salida.append({"tipo": tipo, "titulo": titulo, **t.a_dict()})

    for t in _variadas(sorted((t for t in tarjetas if t.dias is not None and t.dias <= ULTIMOS_DIAS),
                              key=lambda t: (t.dias, -t.pct)), 3):
        sumar(t, "ultimos", "¡Último día!" if t.dias == 0 else ("¡Queda 1 día!" if t.dias == 1 else f"¡Quedan {t.dias} días!"))
    especial = fecha_especial(hoy)
    if especial:
        for t in _variadas(_por_rubro(tarjetas, especial[1]), 3):
            sumar(t, "fecha", especial[0])
    for t in alternados(tarjetas):  # el resto alternando rubros (cada uno de mayor a menor descuento real)
        sumar(t, "mejor", "¡Ofertón!" if t.pct >= 30 else "En oferta")
    return salida


PALABRAS_GRIPE = ("GRIP", "TOS ", "TOS-", "RESFR", "GARGANT", "DESCONG", "NARIZ", "NASAL", "EXPECT", "VITAMINA C", "VIT.C", "VIT C",
                  "ASPIRINA", "PARACETAMOL", "IBUPROF", "PROPOLEO", "MENTOL", "PASTILLA")
PALABRAS_FRIO = ("PAÑUELO", "PANUELO", "MANOS", "LABIAL", "BALSAMO", "BÁLSAMO", "CACAO", "HUMECT")


def _frio(tarjetas: list[Tarjeta]) -> list[Tarjeta]:
    """Con menos de 10° (Edu, 27/12): primero los antigripales de venta libre confirmada, después pañuelos, cremas de manos y
    labiales humectantes, y al final el resto de los rubros del frío. Una sola presentación por producto."""
    def tiene(t: Tarjeta, palabras: tuple[str, ...]) -> bool:
        n = t.nombre.upper() + " "
        return any(w in n for w in palabras)

    gripe = [t for t in tarjetas if t.venta_libre and tiene(t, PALABRAS_GRIPE)]
    suaves = [t for t in tarjetas if tiene(t, PALABRAS_FRIO) and t not in gripe]
    resto = _por_rubro(tarjetas, FRIO_LLUVIA)
    orden: list[Tarjeta] = []
    for t in gripe[:4] + suaves[:4] + resto:
        if t not in orden:
            orden.append(t)
    return _variadas(orden, 6)


def por_clima(tarjetas: list[Tarjeta]) -> dict[str, list[dict]]:
    """Para el navegador: las ofertas de cada situación del clima ("calor", "frio", "lluvia"), 4 como mucho."""
    def lista(rs: tuple[str, ...], libres: bool = False, cuantas: int = 4) -> list[dict]:
        return [t.a_dict() for t in _variadas(_por_rubro(tarjetas, rs, libres), cuantas)]

    # Con calor, más protectores solares (Edu, 27/12): los solares primero y hasta 8 ofertas.
    calor = sorted(lista(CALOR, False, 12), key=lambda d: d["rubro"] != "Solares")[:8]
    return {"calor": calor, "frio": [t.a_dict() for t in _frio(tarjetas)], "lluvia": lista(FRIO_LLUVIA, True)}


def relacionada(tarjetas: list[Tarjeta], codigo: str, rubro: str | None = None) -> dict | None:
    """"También en oferta": la de más descuento del mismo rubro que lo escaneado (otro código). None si no hay."""
    if rubro is None:
        for t in tarjetas:
            if mismo_codigo(t.codigo, codigo):
                rubro = t.rubro
                break
    if not rubro:
        return None
    for t in tarjetas:  # ya vienen de más a menos descuento
        if t.rubro == rubro and not mismo_codigo(t.codigo, codigo):
            return t.a_dict()
    return None


__all__ = ["Tarjeta", "todas", "dudosos", "seleccion", "por_clima", "relacionada", "fecha_especial", "clima_rubros",
           "aprobados"]
