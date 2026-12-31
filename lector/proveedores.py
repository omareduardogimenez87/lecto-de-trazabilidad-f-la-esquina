"""Acciones de proveedores y laboratorios del mes (Excel de comercial con una solapa por proveedor).

Pedido de Omar (1/12/2026): cargar "el listado con los que son por proveedores o laboratorio",
aparte de los Descuentos comerciales OTC. Cada solapa viene con otro formato, así que se lee
fila por fila:
- el código de barras es la celda con 8 a 14 números;
- el descuento es la celda con un % (0,3 = 30 %) o "2x1";
- la vigencia sale del encabezado de esa columna ("Semana 1 al 13", "01/12 al 27/12",
  "TODO EL MES"), del título del bloque ("2 SEMANAS (1 al 13)") o del título de la solapa
  ("Vigencia: 01/12 al 31/12"). Si no dice nada, vale todo el mes.
- Las columnas "SOLO ECOMMERCE" no se cargan (no son para el mostrador).
- El nombre de la solapa dice cómo se aplica: "(Sistema)" lo descuenta Zafiro solo y
  "(Valida)" se valida aparte (Cetaphil dice "validadas por Avanter").
El Excel no trae precios: los carteles salen solo con el % (nombre, código y "30%DTO").
"""

from __future__ import annotations

import calendar
import re
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path

from .consultas import normalizar
from .ofertas import Oferta

ARCHIVO = Path(__file__).resolve().parent.parent / "consultas" / "Acciones_Proveedores_Mes.xlsx"
NOMBRE = "Ofertas Proveedores/Laboratorio"  # Omar, 5/12/2026 (antes "Acciones de proveedores")

_PERIODO = re.compile(r"(\d{1,2})(?:\s*[/\-]\s*(\d{1,2}))?\s*al\s*(\d{1,2})(?:\s*[/\-]\s*(\d{1,2}))?", re.I)  # "01/12 al 27/12" o "04-01 al 31-01"
_CODIGO = re.compile(r"^\d{8,14}$")
_NO_ES_TITULO_DE_MARCA = ("dinamica", "campana", "diciembre", "punto de venta", "ecommerce", "cremas caviahue", "donde lo mejor")
CON_MARCA_EN_EL_NOMBRE = {"Caviahue", "Accurato"}  # sus solapas no repiten la marca en cada producto


@dataclass
class Aviso:
    solapa: str
    texto: str


@dataclass
class Lectura:
    ofertas: list[Oferta] = field(default_factory=list)
    avisos: list[Aviso] = field(default_factory=list)


def _texto(c) -> str:
    return " ".join(str(c).split()) if c is not None else ""


def _codigo(c) -> str:
    if isinstance(c, bool) or c is None:
        return ""
    if isinstance(c, float) and c.is_integer():
        c = int(c)
    t = re.sub(r"\s+", "", str(c))
    return t if _CODIGO.match(t) else ""


def _descuento(c) -> tuple[float | None, str]:
    """(0.3, "") para 30 %, (None, "2x1") para un 2x1, (None, "") si no es un descuento."""
    if isinstance(c, (int, float)) and not isinstance(c, bool) and 0 < c < 1:
        return round(float(c), 4), ""
    t = _texto(c).lower().replace(" ", "")
    if t in ("2x1", "3x2"):
        return None, t
    if t.startswith(("2x1", "3x2")) and len(t) < 20:  # "2X1 combinable" (Accurato, enero 2027)
        return None, t[:3]
    m = re.fullmatch(r"(\d{1,2})%", t)
    if m:
        return int(m.group(1)) / 100, ""
    return None, ""


def _periodo(texto: str, anio: int, mes: int) -> tuple[date, date] | None:
    t = normalizar(texto)
    if "todo el mes" in t:
        return date(anio, mes, 1), date(anio, mes, calendar.monthrange(anio, mes)[1])
    m = _PERIODO.search(texto)
    if not m:
        return None
    d1, m1, d2, m2 = m.groups()
    m1, m2 = int(m1 or mes), int(m2 or m1 or mes)
    try:
        return date(anio, m1, int(d1)), date(anio, m2, int(d2))
    except ValueError:
        return None




def _mes_del_archivo(archivo: Path) -> date | None:
    """El .json al lado del Excel ({"mes": "2027-01"}) dice a qué mes corresponde."""
    import json
    try:
        a, m = json.loads(archivo.with_suffix(".json").read_text(encoding="utf-8"))["mes"].split("-")
        return date(int(a), int(m), 1)
    except (OSError, ValueError, KeyError):
        return None


def _como_se_aplica(solapa: str) -> str:
    s = normalizar(solapa)
    if "valida" in s:
        return "Valida"
    if "sistema" in s:
        return "Sistema"
    return ""


def _proveedor(solapa: str) -> str:
    return re.sub(r"\s*\(\s*(?:sistema|valida)\s*\)\s*", "", solapa, flags=re.I).strip()

from .zafiro import con_zafiro  # noqa: E402


@con_zafiro
def leer(archivo: Path | None = None, hoy: date | None = None) -> Lectura:
    from openpyxl import load_workbook

    archivo = archivo or ARCHIVO
    hoy = hoy or date.today()
    base = _mes_del_archivo(archivo) or hoy  # las fechas sin mes ("2 al 17") son del mes del archivo, no del día en que se mira
    anio, mes = base.year, base.month
    todo_el_mes = (date(anio, mes, 1), date(anio, mes, calendar.monthrange(anio, mes)[1]))
    wb = load_workbook(archivo, read_only=True, data_only=True)
    lectura = Lectura()
    for hoja in wb.worksheets:
        solapa = hoja.title.strip()
        proveedor, aplica = _proveedor(solapa), _como_se_aplica(solapa)
        filas = [tuple(f[:12]) for f in hoja.iter_rows(values_only=True)]
        del_titulo = None  # "Vigencia: 01/12 al 31/12" arriba de todo
        por_columna: dict[int, tuple[date, date] | None] = {}  # None = solo ecommerce (no va)
        del_bloque = None  # "2 SEMANAS (1 al 13)"
        nombre_col: list[int] = []
        marca_col: int | None = None
        ean_col: int | None = None  # columna "EAN" del encabezado (ISDIN trae antes una "Ref Globalfarm" que no es el código de barras)
        marca_bloque = ""
        n_antes = len(lectura.ofertas)
        # "desde el 04-01 al 31-01" en cualquier lugar de la solapa (arriba, al pie o en una columna sin %): vale para toda la solapa
        de_la_solapa = next((p for f in filas for c in f if isinstance(c, str) and "desde el" in normalizar(c)
                             and (p := _periodo(c, anio, mes))), None)
        for fila in filas:
            celdas = [(j, c) for j, c in enumerate(fila) if c is not None and _texto(c)]
            if not celdas:
                continue
            codigos = [(j, _codigo(c)) for j, c in celdas if _codigo(c)]
            descuentos = [(j, *_descuento(c)) for j, c in celdas if any(_descuento(c))]
            textos = [(j, _texto(c)) for j, c in celdas if isinstance(c, str) and not _codigo(c)]
            if not codigos:
                # Encabezados, títulos de bloque o de marca.
                nombres = [normalizar(t) for _, t in textos]
                es_encabezado = any(("ean" in n.split() or "codigo" in n or "cod." in n or "barra" in n) for n in nombres)
                for j, t in textos:
                    p = _periodo(t, anio, mes)
                    n = normalizar(t)
                    if es_encabezado or len(textos) > 1:
                        if "ecommerce" in n and "tienda" not in n:
                            por_columna[j] = None
                        elif p:
                            por_columna[j] = p
                    elif p:
                        if "vigencia" in n and del_titulo is None:
                            del_titulo = p
                        else:
                            del_bloque = p
                    elif (len(textos) == 1 and not descuentos and len(t) <= 45 and not es_encabezado
                          and not any(w in n for w in _NO_ES_TITULO_DE_MARCA)):
                        marca_bloque = t.strip().title()  # LRP, VICHY, AVENO, "LÍNEA TERMAL"
                if es_encabezado:
                    ean_col = next((j for j, t in textos if normalizar(t) == "ean"), ean_col)
                    nombre_col = [j for j, t in textos if any(k in normalizar(t) for k in
                                                               ("descrip", "producto", "sku", "presentacion"))]
                    marca_col = next((j for j, t in textos if normalizar(t) in ("firma", "linea", "familia")), None)
                    for j, c in celdas:
                        if isinstance(c, datetime) and j not in por_columna:
                            lectura.avisos.append(Aviso(solapa, f"el encabezado del % dice {c:%d/%m/%Y} "
                                                                "(no dice diciembre): lo cargué para todo el mes, confirmar"))
                continue
            if not descuentos:
                continue
            codigo = next((c for j, c in codigos if j == ean_col), codigos[0][1])
            cols_nombre = [j for j in nombre_col if j < len(fila) and isinstance(fila[j], str) and not _codigo(fila[j])]
            if cols_nombre:
                producto = " ".join(_texto(fila[j]) for j in cols_nombre)
            else:
                largos = sorted((t for j, t in textos if j != marca_col), key=len, reverse=True)
                producto = largos[0] if largos else ""
            producto = " ".join(producto.split())
            marca = _texto(fila[marca_col]).title() if marca_col is not None and marca_col < len(fila) and fila[marca_col] else ""
            marca = marca or marca_bloque
            if not marca and not nombre_col and len(textos) >= 2 and textos[0][0] < codigos[0][0] and len(textos[0][1]) <= 25:
                marca = textos[0][1].title()  # Bhul: la marca va en la primera columna
            marca = marca or proveedor
            if proveedor in CON_MARCA_EN_EL_NOMBRE and normalizar(proveedor) not in normalizar(producto):
                producto = f"{proveedor.upper()} {producto}"  # "Agua Micelar 180" → "CAVIAHUE Agua Micelar 180"
            notas = []
            if aplica == "Sistema":
                notas.append("💻 Lo descuenta el sistema solo")
            elif aplica == "Valida":
                notas.append("🔑 Solapa «Valida»: no lo descuenta el sistema solo, se valida")
            if "discontinuado" in normalizar(producto):
                notas.append("⚠️ Discontinuado según el proveedor")
            for j, pct, tipo in descuentos:
                if j in por_columna and por_columna[j] is None:
                    continue  # solo ecommerce
                desde, hasta = por_columna.get(j) or del_bloque or del_titulo or de_la_solapa or todo_el_mes
                lectura.ofertas.append(Oferta(
                    id="", producto=producto, presentacion="", codigo=codigo, laboratorio=proveedor,
                    oferta=tipo or "Descuento", descuento=pct, precio=None, desde=desde, hasta=hasta,
                    nota=" · ".join(notas), rubro=marca, origen="proveedores",
                ))
        if len(lectura.ofertas) == n_antes:
            lectura.avisos.append(Aviso(solapa, "no encontré ofertas en esta solapa"))
    _revisar(lectura)
    return lectura


def _revisar(lectura: Lectura) -> None:
    """Avisos de cosas raras: el mismo código con dos % distintos en días que se pisan."""
    por_codigo: dict[str, list[Oferta]] = {}
    for o in lectura.ofertas:
        por_codigo.setdefault(o.codigo, []).append(o)
    for codigo, lista in por_codigo.items():
        for i, a in enumerate(lista):
            for b in lista[i + 1:]:
                se_pisan = a.desde <= b.hasta and b.desde <= a.hasta
                if se_pisan and (a.descuento, a.oferta) != (b.descuento, b.oferta):
                    lectura.avisos.append(Aviso(a.laboratorio, f"{a.producto} ({codigo}): "
                                                f"{_pct(a)} del {a.desde:%d/%m} al {a.hasta:%d/%m} y "
                                                f"{_pct(b)} del {b.desde:%d/%m} al {b.hasta:%d/%m}"))


def _pct(o: Oferta) -> str:
    return o.oferta if o.descuento is None else f"{round(o.descuento * 100)}%"


def vigentes(lista: list[Oferta], hoy: date) -> list[Oferta]:
    """Las que valen hoy. Si un código tiene dos que valen hoy, queda la de período más corto
    (la especial de esos días, ej. "Especial Navidad 14 al 20" sobre "todo el mes")."""
    elegidas: dict[str, Oferta] = {}
    for o in lista:
        if o.vigencia(hoy) != "vigente":
            continue
        ya = elegidas.get(o.codigo)
        if ya is None or (o.hasta - o.desde) < (ya.hasta - ya.desde):
            elegidas[o.codigo] = o
    return list(elegidas.values())
