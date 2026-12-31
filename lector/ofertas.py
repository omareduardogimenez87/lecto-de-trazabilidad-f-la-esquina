"""Ofertas OTC: lee consultas/Ofertas_OTC_completo.xlsx y busca productos.

El Excel se reemplaza subiéndolo con el mismo nombre (ver README). La app no
inventa precios: si la celda "Precio regular" está vacía dice "sin precio cargado".
Lo que paga el cliente se calcula igual que las fórmulas del Excel.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

from .consultas import normalizar, palabras

ARCHIVO_REAL = Path(__file__).resolve().parent.parent / "consultas" / "Ofertas_OTC_completo.xlsx"
# Las pruebas usan un Excel de ejemplo fijo (variable OFERTAS_OTC_PRUEBA), para no romperse cada mes.
ARCHIVO = Path(os.environ.get("OFERTAS_OTC_PRUEBA") or ARCHIVO_REAL)
SIN_PRECIO = "sin precio cargado"
NO_CARGADO = "Producto no cargado."


# Omar (1/12/2026): "las ofertas del 50% no pongas 2x1, hasta nuevo aviso". Se muestran como
# "-50%" con su precio. Cuando avise que vuelven los 2x1, poner True.
MITAD_COMO_2X1 = False


@dataclass
class Oferta:
    id: str
    producto: str
    presentacion: str
    codigo: str
    laboratorio: str
    oferta: str
    descuento: float | None  # 0.4 = 40 %
    precio: float | None
    desde: date | None
    hasta: date | None
    nota: str
    precio_oferta: float | None = None  # precio final ya calculado (lista de precios de la quincena)
    rubro: str = ""  # título de la tabla del Word (Capilares, Pañales...)
    origen: str = ""  # "mes" (Descuentos comerciales OTC) o "proveedores" (acciones de proveedores)
    otc: bool = False  # viene del Excel de ofertas OTC de comercial: el cartel dice "(OTC)" en la vigencia
    precio_excel: float | None = None  # el regular que traía el Excel antes de pasar al de Zafiro (Edu, 29/12/2026)
    oferta_excel: float | None = None  # y el precio final que traía: lo que dice el cartel ya impreso

    def tipo(self) -> str:
        """La oferta normalizada. "2x1 / 50%" cuenta como "2x1" solo si MITAD_COMO_2X1."""
        o = " ".join(self.oferta.lower().split())
        if o.replace(" ", "") == "2x1/50%":
            return "2x1" if MITAD_COMO_2X1 or self.descuento is None else "descuento"
        return "2x1" if o.replace(" ", "") == "2x1" else o

    def es_2x1(self) -> bool:
        """Se cartelea como 2x1: los 2x1 (y los 50 %, solo si MITAD_COMO_2X1)."""
        if self.tipo() == "2x1":
            return True
        return (MITAD_COMO_2X1 and self.tipo() not in ("3x2", "2da unidad") and self.descuento is not None
                and abs(self.descuento - 0.5) < 0.005)

    def unidades(self) -> int:
        return {"2x1": 2, "3x2": 3}.get(self.tipo(), 1)

    def paga_el_cliente(self) -> float | None:
        """Mismo cálculo que la columna "Paga el cliente" del Excel."""
        if self.precio_oferta is not None:
            return self.precio_oferta
        if self.precio is None:
            return None
        o, d = self.tipo(), self.descuento or 0
        if o == "2x1":
            return self.precio
        if o == "3x2":
            return self.precio * 2
        if o == "2da unidad":
            return self.precio + self.precio * (1 - d)
        return self.precio * (1 - d)

    def texto_oferta(self) -> str:
        if self.tipo() in ("2x1", "3x2"):
            return self.oferta
        if self.tipo() == "2da unidad" and self.descuento:
            return f"{_pct(self.descuento)} en la 2da unidad"
        return f"{_pct(self.descuento)} de descuento" if self.descuento else (self.oferta or "—")

    def vigencia(self, hoy: date) -> str:
        if self.hasta and hoy > self.hasta:
            return "vencida"
        if self.desde and hoy < self.desde:
            return "todavía no empieza"
        return "vigente"


def _pct(valor: float | None) -> str:
    return f"{round(valor * 100):g} %" if valor is not None else ""


def pesos(valor: float) -> str:
    """$ 6.905,75 (formato argentino; sin centavos si es entero)."""
    entero = round(valor, 2)
    texto = f"{entero:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return "$ " + texto.removesuffix(",00")


def _a_fecha(valor) -> date | None:
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, date):
        return valor
    m = re.search(r"(\d{1,2})[/-](\d{1,2})[/-](\d{4})", str(valor or ""))
    return date(int(m.group(3)), int(m.group(2)), int(m.group(1))) if m else None


def _a_numero(valor) -> float | None:
    if valor is None or valor == "" or (isinstance(valor, str) and valor.startswith("=")):
        return None
    if isinstance(valor, (int, float)):
        return float(valor)
    texto = str(valor).replace("$", "").replace("%", "").strip()
    if "," in texto:
        texto = texto.replace(".", "").replace(",", ".")
    try:
        return float(texto)
    except ValueError:
        return None


# Productos cuya oferta se sacó a pedido de Edu (24/12/2026: Suerox, todas las presentaciones, vuelven al precio
# regular de Zafiro). Se descartan al leer cualquier Excel, así una carga nueva no los revive por error.
NOMBRES_SIN_OFERTA = ("suerox",)


def suspendida(producto: str) -> bool:
    nombre = normalizar(producto or "")
    return any(n in nombre for n in NOMBRES_SIN_OFERTA)


def solo_digitos(codigo) -> str:
    return re.sub(r"\D", "", str(codigo or ""))


def mismo_codigo(a: str, b: str) -> bool:
    """EAN-13 y GTIN-14 del mismo producto difieren solo en ceros a la izquierda."""
    a, b = solo_digitos(a).lstrip("0"), solo_digitos(b).lstrip("0")
    return bool(a) and a == b

from . import coincidencia  # noqa: E402
from .zafiro import con_zafiro  # noqa: E402


@con_zafiro
def leer(archivo: Path | None = None) -> list[Oferta]:
    from openpyxl import load_workbook

    archivo = archivo or ARCHIVO

    hoja = load_workbook(archivo, read_only=True, data_only=False).worksheets[0]
    filas = list(hoja.iter_rows(values_only=True))
    encabezado, inicio = None, 0
    for i, fila in enumerate(filas):
        nombres = [normalizar(str(c or "")).strip() for c in fila]
        if any("cod" in n and "barra" in n for n in nombres):
            encabezado, inicio = nombres, i + 1
            break
    if encabezado is None:
        return []

    def col(*claves):
        for j, n in enumerate(encabezado):
            if any(c in n for c in claves):
                return j
        return None

    c = {
        "id": col("id"), "producto": col("producto"), "presentacion": col("presentacion"),
        "codigo": col("barra"), "laboratorio": col("laboratorio"), "oferta": col("oferta"),
        "descuento": col("% desc", "desc"), "precio": col("precio regular"), "desde": col("desde"),
        "hasta": col("hasta"), "nota": col("nota"),
    }

    def dato(fila, clave):
        j = c[clave]
        return fila[j] if j is not None and j < len(fila) else None

    ofertas = []
    for fila in filas[inicio:]:
        codigo = solo_digitos(dato(fila, "codigo"))
        producto = str(dato(fila, "producto") or "").strip()
        if not codigo or not producto or suspendida(producto):
            continue
        descuento = _a_numero(dato(fila, "descuento"))
        if descuento is not None and descuento > 1:  # escrito como 40 en vez de 40 %
            descuento /= 100
        ofertas.append(Oferta(
            id=str(dato(fila, "id") or "").strip(),
            producto=producto,
            presentacion=str(dato(fila, "presentacion") or "").strip(),
            codigo=codigo,
            laboratorio=str(dato(fila, "laboratorio") or "").strip(),
            oferta=str(dato(fila, "oferta") or "").strip(),
            descuento=descuento,
            precio=_a_numero(dato(fila, "precio")),
            desde=_a_fecha(dato(fila, "desde")),
            hasta=_a_fecha(dato(fila, "hasta")),
            nota=str(dato(fila, "nota") or "").strip(),
            otc=True,
        ))
    return ofertas


def por_codigo(ofertas: list[Oferta], codigo: str) -> list[Oferta]:
    return [o for o in ofertas if mismo_codigo(o.codigo, codigo)]


def buscar(ofertas: list[Oferta], pregunta: str, limite: int = 10) -> list[Oferta]:
    """Por código (si escribe números de 8 o más) o por palabras del producto/laboratorio."""
    numeros = [n for n in re.findall(r"\d{8,14}", pregunta)]
    if numeros:
        return [o for n in numeros for o in por_codigo(ofertas, n)][:limite]
    claves = coincidencia.claves(pregunta)
    if not claves:
        return []
    hallados = [(coincidencia.orden(t, claves), o) for o in ofertas
                if coincidencia.coincide(t := _texto_de(o), claves)]
    hallados.sort(key=lambda x: x[0])
    return [o for _, o in hallados][:limite]


def _texto_de(o: Oferta) -> str:
    return normalizar(f"{o.producto} {o.presentacion} {o.laboratorio} {o.id} {o.nota}")


def parecidas(ofertas: list[Oferta], pregunta: str, limite: int = 10) -> list[Oferta]:
    """Mismo nombre pero OTRO número ("vital 3" -> "vital 4"): van aparte, abajo (Edu, 29/12/2026)."""
    claves = coincidencia.claves(pregunta)
    if not any(w.isdigit() for w in claves) or re.search(r"\d{8,14}", pregunta):
        return []
    ya = {id(o) for o in buscar(ofertas, pregunta, limite=10**6)}
    hallados = [(coincidencia.orden(t, claves), o) for o in ofertas
                if id(o) not in ya and coincidencia.coincide_palabras(t := _texto_de(o), claves)]
    hallados.sort(key=lambda x: x[0])
    return [o for _, o in hallados][:limite]


def ficha(o: Oferta, hoy: date, con_laboratorio: bool = True) -> str:
    """Texto en Markdown para mostrar una oferta (el Asistente pasa el laboratorio a la Ficha del producto)."""
    lineas = [f"**{o.producto}** · {o.presentacion}".rstrip(" ·"),
              " · ".join(x for x in (o.laboratorio if con_laboratorio else "", f"Código {o.codigo}" if o.codigo else "") if x)]
    estado = o.vigencia(hoy)
    hasta = o.hasta.strftime("%d/%m/%Y") if o.hasta else "sin fecha"
    marca = {"vigente": "🏷️", "vencida": "❌", "todavía no empieza": "⏳"}[estado]
    lineas.append(f"{marca} **{o.texto_oferta()}** · hasta {hasta}" + ("" if estado == "vigente" else f" · **{estado}**"))
    if o.precio is None and o.precio_oferta is not None:
        lineas.append(f"💲 Precio oferta **{pesos(o.precio_oferta)}**")
    elif o.precio is None:
        lineas.append(f"💲 Precio: _{SIN_PRECIO}_")
    else:
        paga = o.paga_el_cliente()
        detalle = f"💲 Precio regular {pesos(o.precio)} → paga **{pesos(paga)}**"
        if o.unidades() > 1:
            detalle += f" llevando {o.unidades()} ({pesos(paga / o.unidades())} c/u)"
        lineas.append(detalle)
    if o.nota:
        lineas.append(f"📝 {o.nota}")
    return "  \n".join(l for l in lineas if l)


def ficha_destacada(o: Oferta, hoy: date, antes_de_vigencia: str = "") -> str:
    """La oferta en el Asistente, como en los carteles (Edu, 11/12/2026): primero el % de descuento, luego lo que
    paga con el descuento y el precio regular tachado, y al último la vigencia."""
    lineas = [f"**{o.producto}** · {o.presentacion}".rstrip(" ·"), f"#### 🏷️ {o.texto_oferta()}"]
    paga = o.paga_el_cliente()
    if paga is not None and o.precio is not None:
        detalle = f"💲 **Paga {pesos(paga)}**"
        if o.unidades() > 1:
            detalle += f" llevando {o.unidades()} ({pesos(paga / o.unidades())} c/u)"
        lineas.append(detalle + f" · antes ~~{pesos(o.precio)}~~")
    elif paga is not None:
        lineas.append(f"💲 **Precio oferta {pesos(paga)}**")
    else:
        lineas.append(f"💲 Precio: _{SIN_PRECIO}_")
    if antes_de_vigencia:
        lineas.append(antes_de_vigencia)
    estado = o.vigencia(hoy)
    hasta = o.hasta.strftime("%d/%m/%Y") if o.hasta else "sin fecha"
    lineas.append("📅 Sin vencimiento" if estado == "vigente" and not o.hasta else
                  f"📅 Oferta válida hasta el {hasta}" if estado == "vigente"
                  else f"{'❌' if estado == 'vencida' else '⏳'} Hasta {hasta} · **{estado}**")
    return "  \n".join(lineas)


# ---------------------------------------------------------------------------
# Ofertas del mes para sucursales (Excel de comercial con rubros: Capilares, Pañales...).
# Pedido de Edu (1/12): "cargo ofertas del mes, tené en cuenta de no mostrar las que vencieron".
# El Excel no trae fechas: la vigencia va en la primera fila ("vigencia 01-12 al 13-12"),
# copiada del mail de comercial. Los precios (PVP y PVP oferta) se usan para los carteles.
# El Excel puede traer varias tandas, una debajo de otra, cada una con su fila "vigencia dd-mm al dd-mm".
ARCHIVO_MES = ARCHIVO_REAL.parent / "Ofertas_Mes_Sucursales.xlsx"
_VIGENCIA = re.compile(r"vigencia\D*(\d{1,2})[-/](\d{1,2})\D+(\d{1,2})[-/](\d{1,2})", re.I)
_CODIGOS_EN_NOMBRE = re.compile(r"\(([\d\s\-–/]{8,})\)")


def anio_cercano(dia: int, mes: int, hoy: date) -> int:
    """El año que deja la fecha dd-mm más cerca de hoy: un Excel de enero visto el 31/12 es de enero del año que viene."""
    return min((hoy.year - 1, hoy.year, hoy.year + 1), key=lambda a: abs((date(a, mes, min(dia, 28 if mes == 2 else dia)) - hoy).days))


def _vigencia_del_titulo(filas, hoy: date | None = None) -> tuple[date | None, date | None]:
    hoy = hoy or date.today()
    for fila in filas[:5]:
        for celda in fila:
            m = _VIGENCIA.search(str(celda or ""))
            if m:
                d1, m1, d2, m2 = (int(x) for x in m.groups())
                anio = anio_cercano(d1, m1, hoy)
                desde, hasta = date(anio, m1, d1), date(anio, m2, d2)
                if hasta < desde:  # cruza el año (ej. 20-12 al 05-01)
                    hasta = date(anio + 1, m2, d2)
                return desde, hasta
    return None, None


@con_zafiro
def leer_mes(archivo: Path | None = None, hoy: date | None = None) -> list[Oferta]:
    from openpyxl import load_workbook

    archivo = archivo or ARCHIVO_MES
    hoja = load_workbook(archivo, read_only=True, data_only=True).worksheets[0]
    filas = [tuple(f) for f in hoja.iter_rows(values_only=True)]
    desde, hasta = _vigencia_del_titulo(filas, hoy)
    lista, rubro, en_tabla = [], "", False
    for fila in filas:
        if fila and _VIGENCIA.search(str(fila[0] or "")):
            # Una tanda nueva más abajo en el mismo Excel (Edu, 14/12/2026): trae su propia fila con la vigencia
            # y su encabezado; cada tanda se muestra solo dentro de sus fechas.
            desde, hasta = _vigencia_del_titulo([fila], hoy)
            en_tabla = False
            continue
        fila = tuple(fila) + (None,) * (7 - len(fila))
        _, nombre, cod, proveedor, pvp, oferta, pvp_oferta = fila[:7]
        nombre = " ".join(str(nombre or "").split())
        textos = [normalizar(str(c or "")) for c in fila]
        if any("cod" in t and "barra" in t for t in textos):
            en_tabla = True
            if fila[0] is None and nombre and "descrip" not in normalizar(nombre):
                rubro = nombre.title()  # fila de rubro con el encabezado repetido
            continue
        if not en_tabla or not nombre or suspendida(nombre):
            continue
        if oferta is None and pvp_oferta is None:
            if fila[0] is None:
                rubro = nombre.title()  # título de rubro solo (ej. ALIMENTOS - NUTRICION)
            continue
        descuento, precio_fijo = None, None
        texto_oferta = str(oferta or "").strip()
        valor = _a_numero(texto_oferta.replace("%", "")) if texto_oferta else None
        if valor is not None and "%" in texto_oferta:
            descuento = valor / 100
        elif valor is not None and valor <= 1:
            descuento = valor
        elif valor is not None:
            precio_fijo = valor  # la columna OFERTA trae directamente el precio
        else:
            precio_fijo = _a_numero(pvp_oferta)
        codigos = [solo_digitos(c) for c in re.split(r"[\s\-–/]+", " ".join(_CODIGOS_EN_NOMBRE.findall(nombre)))]
        producto = _CODIGOS_EN_NOMBRE.sub("", nombre).strip()
        cod_txt = " ".join(str(cod or "").split())
        if solo_digitos(cod_txt) and len(solo_digitos(cod_txt)) >= 8:
            codigos = [solo_digitos(cod_txt)]
        codigos = [c for c in codigos if len(c) >= 8]
        notas = []
        if not codigos and cod_txt:
            notas.append(cod_txt.capitalize())  # "Todas las referencias", "Toda la línea", "Colágeno"
        # Omar (1/12) decidió imprimir ya con los precios del Excel (6 corregidos y confirmados por él).
        regular = round(_a_numero(pvp), 2) if _a_numero(pvp) else None
        final = _a_numero(pvp_oferta) if descuento is not None else precio_fijo
        final = round(final, 2) if final else None
        if descuento is not None and regular and final:
            real = 1 - final / regular
            if abs(real - descuento) > 0.01:  # el Excel trae el % y el precio que no cierran
                notas.append(f"⚠️ En el Excel de comercial dice {_pct(descuento)} pero el precio da "
                             f"{_pct(real)}: confirmar antes de cobrar")
        for codigo in codigos or [""]:
            lista.append(Oferta(
                id="", producto=producto, presentacion="", codigo=codigo,
                laboratorio=" ".join(str(proveedor or "").split()).title(),
                oferta="" if descuento is not None else "Precio especial",
                descuento=descuento, precio=regular, precio_oferta=final, desde=desde, hasta=hasta,
                nota=" · ".join(notas), rubro=rubro, origen="mes",
            ))
    return lista
