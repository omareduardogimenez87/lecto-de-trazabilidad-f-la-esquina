"""Carteles de ofertas para la impresora térmica 3nStar (rollo de 80 mm).

Arma un .docx a partir del modelo consultas/ofertas.docx (el marco doble grueso de 7,2 cm).
Los carteles van apilados en una columna, de a 6 por hoja (pedido de Edu, 30/11/2026). Cada hoja
mide 7,8 cm de ancho y tan alto como sus carteles, así la impresora corta cada 6. Se imprime desde Word.

Formato (modelo de Omar, 1/12/2026; antes era el del 29/11 con fechas):
  NOMBRE / EAN / PRECIO REGULAR $X / 50%DTO $Y   (sin fechas)
  Precio fijo sin %: ... / OFERTA $Y. 2x1 de verdad: ... / 2X1 PAGÁS $X. Por línea sin precio: 50%DTO.
  Los 50 % no se cartelean como 2x1 hasta nuevo aviso (ofertas.MITAD_COMO_2X1).
Los 3x2 y "2da unidad" todavía no tienen modelo: no se imprimen.
"""

from __future__ import annotations

import html as html_lib
import copy
import io
import zipfile
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from lxml import etree

from .ofertas import Oferta

MODELO = Path(__file__).resolve().parent.parent / "consultas" / "ofertas.docx"
W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
NS = {"w": W}
XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"

LARGO_MAXIMO = 34  # caracteres del nombre antes de abreviar
LARGO_LETRA_CHICA = 36  # desde acá el nombre va en 10,5 pt
ABREVIATURAS = [
    ("RAPIDA ACCION", "RAP ACC"), ("CAPS.GELATIN.BLANDA", "CAPS.GEL.BL."), ("CAPS.GELAT.BLANDA", "CAPS.GEL.BL."),
    ("CAPS.BLANDAS", "CAPS.BL."), ("JARABE PEDIATRICO", "JBE.PED."), ("C/DOSIFICADOR", "C/DOSIF."),
    ("DESINFLAMANTE", "DESINF."), ("BLISTER", "BL."), ("VITAMINA", "VIT."), ("SHAMP.", "SH."),
]

# Medidas en dxa (1 cm = 567 dxa). Las probó Edu con la 3nStar.
ANCHO_HOJA = 4422  # 7,8 cm
MARGEN_LATERAL = 170  # 3 mm
ANCHO_CARTEL = ANCHO_HOJA - 2 * MARGEN_LATERAL  # 4082 = 7,2 cm
# Modelo de cartel de Omar (1/12/2026, consultas/ofertas.docx): nombre y código en Arial 11,
# "PRECIO REGULAR $X" en Arial Narrow 14 y abajo "50%DTO" + el precio de oferta en Impact 30.
ALTO_MARCO = 260  # márgenes de la celda + bordes gruesos de arriba y abajo
ALTO_RENGLON_CHICO = 270  # Arial 11
ALTO_RENGLON_REGULAR = 340  # Arial Narrow 14
ALTO_RENGLON_PRECIO = 760  # Impact 30
LETRAS_POR_RENGLON = 30  # del nombre en Arial 11 negrita, en 7,2 cm

# Tamaños de letra (en medios puntos, como los guarda Word).
LETRA_NOMBRE, LETRA_NOMBRE_CHICA, LETRA_EAN, LETRA_TEXTO, LETRA_PRECIO, LETRA_LEYENDA = 23, 21, 22, 24, 56, 20


def plata(valor: float) -> str:
    """$6.850,00: siempre con 2 decimales (pesos() de ofertas.py saca los ",00")."""
    # Los centavos redondean hacia arriba en la mitad (Omar, 11/12/2026): $2.283,225 es $2.283,23.
    from decimal import ROUND_HALF_UP, Decimal
    exacto = Decimal(str(round(valor, 6))).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    texto = f"{exacto:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return "$" + texto


# Palabras de la descripción que se pueden abreviar si el nombre no entra en un renglón (pedido de Omar,
# 4/12/2026). La primera palabra (el nombre del producto, la marca) nunca se abrevia: es lo que lo identifica.
ABREVIAR_PALABRAS = {
    "ACCION": "ACC", "RAPIDA": "RAP", "RAPIDO": "RAP", "COMPRIMIDOS": "COMP.", "COMPRIMIDO": "COMP.",
    "CAPSULAS": "CAPS.", "CAPSULA": "CAPS.", "GRAGEAS": "GRAG.", "SOBRES": "SOB.", "SUSPENSION": "SUSP.",
    "SOLUCION": "SOL.", "JARABE": "JBE.", "PEDIATRICO": "PED.", "PEDIATRICA": "PED.", "GOTAS": "GTS.",
    "CREMA": "CR.", "LOCION": "LOC.", "SHAMPOO": "SH.", "ACONDICIONADOR": "ACOND.", "DESODORANTE": "DESOD.",
    "ANTITRANSPIRANTE": "ANTITRANSP.", "PROTECTOR": "PROT.", "HIDRATANTE": "HIDRAT.", "RECUBIERTOS": "REC.",
    "RECUBIERTO": "REC.", "EFERVESCENTES": "EFERV.", "EFERVESCENTE": "EFERV.", "MASTICABLES": "MAST.",
    "PROLONGADA": "PROL.", "LIBERACION": "LIB.", "INFANTIL": "INF.", "ADULTOS": "AD.", "FRASCO": "FCO.",
    "UNIDADES": "UN.", "BLISTER": "BL.", "BLANDAS": "BL.", "BLANDA": "BL.", "VITAMINA": "VIT.", "DESINFLAMANTE": "DESINF.",
}


def _entra_en_un_renglon(nombre: str, pt: float = 11) -> bool:
    return sum(_ANCHO_ARIAL_NEGRITA.get(c, 0.556) for c in nombre.upper()) * pt <= ANCHO_UTIL_PT * 0.97


def nombre_del_cartel(producto: str, presentacion: str = "") -> str:
    """NOMBRE + presentación en mayúsculas. Si no entra en un renglón (o pasa de 34 letras), se abrevia la
    descripción ("RAPIDA ACCION" → "RAP ACC"); la primera palabra, el nombre del producto, queda entera."""
    from .ofertas import normalizar

    nombre = " ".join(f"{producto} {presentacion}".upper().split())
    largo_ok = lambda n: len(n) <= LARGO_MAXIMO and _entra_en_un_renglon(n)
    for largo, corto in ABREVIATURAS:
        if largo_ok(nombre):
            break
        primera, _, resto = nombre.partition(" ")
        nombre = f"{primera} {resto.replace(largo, corto)}".strip()
    palabras = nombre.split()
    for i in range(1, len(palabras)):
        if _entra_en_un_renglon(" ".join(palabras)):
            break
        corto = ABREVIAR_PALABRAS.get(normalizar(palabras[i]).upper().rstrip(".,"))
        if corto:
            palabras[i] = corto
    return " ".join(palabras)


def dia_mes(d: date | None) -> str:
    return d.strftime("%d-%m") if d else "??-??"


# Omar, 11/12/2026: las ofertas que vencen el 13/12 (quincena de sucursales) no llevan la vigencia en el cartel porque
# comercial las puede extender; la app igual guarda la fecha para avisar (Carteles a retirar, Por vencer).
SIN_VIGENCIA_EN_CARTEL = {date(2026, 12, 13)}


@dataclass
class Cartel:
    nombre: str
    linea2: str  # el EAN (o "TODA LA LINEA" en las ofertas por marca)
    formato: str  # "A" (2x1/50 %), "B" (descuento) o "linea" (-50% OFF sin precio)
    desde: date | None
    hasta: date | None
    regular: float | None = None
    oferta: float | None = None  # B: precio de oferta
    texto_oferta: str = ""  # "linea": "-50% OFF"
    leyenda: str = ""
    descuento: float | None = None  # 0.5 = "50%DTO" en el cartel
    proveedor: bool = False  # acciones de proveedores: "Antes" tachado, "Ahora" y la leyenda de MI ESQUINA
    otc: bool = False  # oferta OTC de comercial: la vigencia lleva "(OTC)" (Edu, 17/12/2026)
    rubro: str = ""  # para imprimir agrupado por rubro (Edu, 30/12/2026)
    marca: str = ""  # laboratorio o marca: ordena dentro de "Otras marcas"

    def vigencia(self) -> str:
        """"Oferta válida hasta el 07/01/2027" al pie (Omar, 11/12/2026): solo en los carteles de salón (no en los
        de proveedores) y si la oferta trae fecha de fin real (sin fin = año 2030 o más, no se pone)."""
        if self.proveedor or not self.hasta or self.hasta.year >= 2030 or self.hasta in SIN_VIGENCIA_EN_CARTEL:
            return ""
        return f"Oferta válida hasta el {self.hasta:%d/%m/%Y}" + (" (OTC)" if self.otc else "")

    def alto(self) -> int:
        """Alto aproximado (en dxa) del cartel con el modelo de Omar (1/12/2026), un poco de más
        para que Word no pase el último cartel de la tira a otra hoja."""
        # El nombre va en un renglón (se achica la letra); solo si ni con 7 pt entra, ocupa más.
        renglones_nombre = 1 if tamano_nombre(self.nombre) > NOMBRE_PT_MINIMO else 1 + len(self.nombre) // LETRAS_POR_RENGLON
        alto = ALTO_MARCO + ALTO_RENGLON_CHICO * (renglones_nombre + 2)  # nombre + código + renglón vacío
        alto += (ALTO_RENGLON_REGULAR if self.regular is not None and self.formato != "linea"
                 and (self.formato != "P" or ESTILO_PRECIO == "B") else 0)
        alto += ALTO_RENGLON_PRECIO
        if self.leyenda:
            alto += ALTO_RENGLON_CHICO
        if self.vigencia():
            alto += ALTO_RENGLON_CHICO
        if self.proveedor:
            alto += 2 * ALTO_RENGLON_CHICO  # "Exclusivo Programa Adheridos a MI ESQUINA" (puede ir en 2 renglones)
        return alto


# Omar, 5/12/2026: los carteles de laboratorio salen con el mismo formato que Ofertas Perfu/Salón
# (PRECIO REGULAR $X / N%DTO $Y). El de "Antes / Ahora / MI ESQUINA" (1/12) queda guardado: True lo vuelve a usar.
CARTEL_MI_ESQUINA = False
# Cartel de precio regular simple (sin oferta): "A" = "PRECIO $X" grande; "B" = "PRECIO REGULAR" chico arriba y el
# importe grande (Edu, 11/12/2026: todos los artículos del Asistente se pueden imprimir).
ESTILO_PRECIO = "B"


def _pct(d: float) -> str:
    return f"{round(d * 100):g}%"


def por_que_no(o: Oferta, precio: float | None = None) -> str:
    """Por qué no se puede imprimir el cartel de esta oferta ("" si se puede)."""
    if o.origen == "precio":  # cartel de precio regular, sin oferta
        return "" if (precio if precio is not None else o.precio) else "Falta el precio regular."
    if o.tipo() in ("3x2", "2da unidad"):
        return f"Los {o.oferta} todavía no tienen modelo de cartel."
    regular = precio if precio is not None else o.precio
    if regular is None and o.precio_oferta is None:
        if (not o.codigo or o.origen == "proveedores") and o.descuento:
            return ""  # por línea, o acción de proveedor (el Excel no trae precios): solo el %
        return "Falta el precio regular."
    if not o.es_2x1() and regular is not None and o.precio_oferta is None and not o.descuento:
        return "Falta el % de descuento."
    return ""


def es_toda_la_linea(o: Oferta) -> bool:
    """Ofertas de "Toda la línea / Todas las referencias": sin código y sin $ (Omar, 5/12/2026: van en un botón aparte)."""
    return not o.codigo and o.precio is None and o.precio_oferta is None


def va_en_2x1(o: Oferta) -> bool:
    """Los 2x1 (y los packs que dicen "2X1" en el nombre) van solo en el botón 2x1 (Omar, 5/12/2026).
    Los "2x1 / 50%" no: siguen saliendo como -50% (regla del 1/12)."""
    import re
    return o.es_2x1() or bool(re.search(r"\b2\s*x\s*1\b", o.producto, re.I))


def cartel_de_precio(nombre: str, codigo: str, regular: float) -> Cartel:
    """Cartel de precio regular (sin oferta) de cualquier artículo, con el precio de Zafiro."""
    return Cartel(nombre=nombre_del_cartel(nombre), linea2=codigo, formato="P", desde=None, hasta=None, regular=regular)


def cartel_de(o: Oferta, precio: float | None = None, leyenda: str = "") -> Cartel:
    """El cartel de una oferta. `precio` es el regular cargado a mano (tiene prioridad)."""
    motivo = por_que_no(o, precio)
    if motivo:
        raise ValueError(motivo)
    if o.origen == "precio":
        return cartel_de_precio(f"{o.producto} {o.presentacion}".strip(), o.codigo, precio if precio is not None else o.precio)
    nombre = nombre_del_cartel(o.producto, o.presentacion)
    linea2 = o.codigo or (o.presentacion or "").upper()
    if not o.codigo and o.presentacion:  # por línea: la presentación va abajo, no en el nombre
        nombre = nombre_del_cartel(o.producto)
    regular = precio if precio is not None else o.precio
    base = dict(nombre=nombre, linea2=linea2, desde=o.desde, hasta=o.hasta, leyenda=leyenda.strip(),
                descuento=o.descuento if o.tipo() not in ("2x1", "3x2", "2da unidad") else None,
                proveedor=CARTEL_MI_ESQUINA and o.origen == "proveedores", otc=o.otc,
                rubro=_rubros.rubro_para_imprimir(o), marca=o.laboratorio or "")
    if regular is None and o.precio_oferta is None:
        return Cartel(formato="linea", texto_oferta=f"-{_pct(o.descuento)} OFF", **base)
    if o.es_2x1() and regular is not None:
        return Cartel(formato="A", regular=regular, **base)
    if regular is None:  # precio fijo sin regular (ej. pañales)
        return Cartel(formato="B", oferta=o.precio_oferta, **base)
    if precio is None and o.precio_oferta is not None:
        final = o.precio_oferta
    else:
        final = regular * (1 - (o.descuento or 0))
    if not base["descuento"] and regular and final and final < regular:
        # Precio fijo: el % sale de comparar el regular con el de oferta (Omar, 1/12: "a todos
        # los carteles poneles el % de descuento que corresponda"). Redondeado al entero.
        base["descuento"] = round((1 - final / regular) * 100) / 100
    return Cartel(formato="B", regular=regular, oferta=final, **base)


# ------------------------------------------------------------ armado del .docx
def _q(tag: str) -> str:
    return f"{{{W}}}{tag}"


def _run(texto: str, fuente: str, tamano: int | None, negrita: bool = True, subrayado: bool = False,
         color: str = "000000", tachado: bool = False, espaciado: int = 0):
    r = etree.Element(_q("r"))
    rpr = etree.SubElement(r, _q("rPr"))
    f = etree.SubElement(rpr, _q("rFonts"))
    for k in ("ascii", "eastAsia", "hAnsi", "cs"):
        f.set(_q(k), fuente)
    if negrita:
        etree.SubElement(rpr, _q("b"))
        etree.SubElement(rpr, _q("bCs"))
    etree.SubElement(rpr, _q("color")).set(_q("val"), color)
    if espaciado:  # aire entre letras, en veinteavos de punto (como Word)
        etree.SubElement(rpr, _q("spacing")).set(_q("val"), str(espaciado))
    if tamano:
        etree.SubElement(rpr, _q("sz")).set(_q("val"), str(tamano))
        etree.SubElement(rpr, _q("szCs")).set(_q("val"), str(tamano))
    if tachado:
        etree.SubElement(rpr, _q("strike"))
    if subrayado:
        etree.SubElement(rpr, _q("u")).set(_q("val"), "single")
    t = etree.SubElement(r, _q("t"))
    t.text = texto
    t.set(XML_SPACE, "preserve")
    return r


def _parrafo(*runs):
    p = etree.Element(_q("p"))
    ppr = etree.SubElement(p, _q("pPr"))
    sp = etree.SubElement(ppr, _q("spacing"))
    for k, v in (("before", "0"), ("after", "0"), ("line", "240"), ("lineRule", "auto")):
        sp.set(_q(k), v)
    etree.SubElement(ppr, _q("jc")).set(_q("val"), "center")
    for r in runs:
        p.append(r)
    return p


# Ancho aproximado de cada letra (en "em") para que el renglón grande entre en uno solo.
_ANCHO_IMPACT = {**{d: 0.56 for d in "0123456789$"}, ".": 0.27, ",": 0.27}
_ANCHO_NARROW = {**{d: 0.46 for d in "0123456789"}, "%": 0.73, "D": 0.59, "T": 0.5, "O": 0.64,
                 "X": 0.55, "F": 0.5, "E": 0.55, "R": 0.59, "A": 0.59, "P": 0.55, "G": 0.64, "S": 0.55,
                 "Á": 0.59, " ": 0.23, "L": 0.5}
ANCHO_UTIL_PT = (4082 - 160) / 20 - 6  # celda de 7,2 cm menos márgenes, con un poco de aire


# Omar, 5/12/2026: en la térmica la letra angosta (Impact) empastaba el 5, el 6 y el 9. El precio grande va
# en Arial negrita de ancho normal y con un poco de aire entre números (eligió la muestra "C").
PRECIO_PT, ARRIBA_PT, CHICO_PT = 24, 18, 13
AIRE_PRECIO = 24  # 1,2 pt entre números (veinteavos de punto)


def _ancho_arial(texto: str) -> float:
    return sum(_ANCHO_ARIAL_NEGRITA.get(c, 0.556) for c in texto.upper())


# Estilo Comercial (Edu, 29/12/2026): el precio en una letra alta, angosta y muy gruesa, parecida al Impact de los carteles de
# Comercial La Esquina. Va incluida en la app (Anton, licencia libre OFL), así se ve igual en cualquier PC y en el PDF.
FUENTE_COMERCIAL = "Impact Comercial"
ARCHIVO_FUENTE = Path(__file__).resolve().parent.parent / "imagenes" / "fuentes" / "Anton-Regular.ttf"
PRECIO_PT_COMERCIAL = 28  # tamaño del precio en el Word de Comercial (Impact 28); lo demás queda como el A4 de hoy


def _ancho_comercial(texto: str, pt: float) -> float:
    """Ancho en puntos de un texto con la letra del estilo Comercial."""
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    if "AntonC" not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont("AntonC", str(ARCHIVO_FUENTE)))
    return pdfmetrics.stringWidth(texto, "AntonC", pt)


def _grande(arriba: str, chico: str, precio: str, antes: str = "", estilo: str = "") -> list:
    """El renglón grande: "50%" + "DTO" subrayados y el precio en Arial negrita con aire entre números.
    Si no entra en 7,2 cm, se achica todo junto (precios largos)."""
    comercial = estilo == "comercial"
    ancho_precio = (_ancho_comercial(precio, PRECIO_PT_COMERCIAL) if comercial
                    else _ancho_arial(precio) * PRECIO_PT + len(precio) * AIRE_PRECIO / 20)
    arriba_pt, chico_pt = ARRIBA_PT, CHICO_PT
    ancho = (_ancho_arial(arriba) * arriba_pt + _ancho_arial(chico) * chico_pt + _ancho_arial(antes) * 14
             + ancho_precio + (4 if precio and (arriba or chico) else 0))
    k = min(1.0, ANCHO_UTIL_PT / ancho) if ancho else 1.0
    kp = k  # factor del precio
    if comercial and ancho and k < 1.0:  # Edu 29/12: si no entra, se achica solo el precio; el resto queda como hoy
        fijo = ancho - ancho_precio
        kp, k = min(1.0, max(ANCHO_UTIL_PT - fijo, 1) / ancho_precio), 1.0
    t = lambda pt: int(round(pt * 2 * k))  # tamaño en medios puntos
    runs = []
    if antes:  # "Ahora " (acciones de proveedores)
        runs.append(_run(antes, "Arial", t(14)))
    if arriba:
        runs.append(_run(arriba, "Arial", t(arriba_pt), subrayado=True))
    if chico:
        runs.append(_run(chico, "Arial", t(chico_pt), subrayado=True))
    if precio and comercial:
        runs.append(_run((" " if arriba or chico else "") + precio, FUENTE_COMERCIAL, int(round(PRECIO_PT_COMERCIAL * 2 * kp)), negrita=False))
    elif precio:
        runs.append(_run((" " if arriba or chico else "") + precio, "Arial", t(PRECIO_PT),
                         espaciado=int(round(AIRE_PRECIO * k))))
    return runs


# Ancho de cada letra de Arial negrita (en "em"), para que el nombre entre en un solo renglón.
_ANCHO_ARIAL_NEGRITA = {**{c: 0.722 for c in "ABCDHKNRUVXÁÚÑ"}, **{c: 0.778 for c in "GOQÓ"},
                        **{c: 0.667 for c in "EPSYZÉ"}, "F": 0.611, "L": 0.611, "T": 0.611, "I": 0.278, "Í": 0.278,
                        "J": 0.556, "M": 0.833, "W": 0.944, " ": 0.278, ".": 0.278, ",": 0.278, "-": 0.333,
                        "/": 0.278, "%": 0.889, "+": 0.584, "(": 0.333, ")": 0.333}
NOMBRE_PT, NOMBRE_PT_MINIMO = 11, 7


def tamano_nombre(nombre: str) -> float:
    """El nombre del artículo va en un solo renglón (pedido de Omar, 4/12/2026): Arial 11 negrita y, si
    no entra en 7,2 cm, más chico (de a medio punto, hasta 7)."""
    ancho = sum(_ANCHO_ARIAL_NEGRITA.get(c, 0.556) for c in nombre.upper())
    if not ancho:
        return NOMBRE_PT
    pt = min(NOMBRE_PT, int(ANCHO_UTIL_PT * 0.97 / ancho * 2) / 2)
    return max(NOMBRE_PT_MINIMO, pt)


def _parrafos(c: Cartel, estilo: str = "") -> list:
    gris = "2F2D2B"
    _grande_e = lambda *a: _grande(*a, estilo=estilo)
    ps = [_parrafo(_run(c.nombre, "Arial", int(tamano_nombre(c.nombre) * 2), color=gris))]
    ps.append(_parrafo(_run(c.linea2, "Arial", 22, negrita=False, color=gris)))
    narrow = "Arial Narrow"
    # Omar, 5/12/2026: el importe del precio regular sale TACHADO en todos los carteles (antes, subrayado).
    # Acciones de proveedores (Omar, 1/12/2026): "Antes PRECIO REGULAR $X" con el precio tachado,
    # "Ahora 30%DTO $Y" y abajo "Exclusivo Programa Adheridos a MI ESQUINA".
    ahora = "Ahora " if c.proveedor else ""
    if c.formato == "P":  # precio regular simple, sin oferta (Edu, 11/12/2026)
        if ESTILO_PRECIO == "B":
            ps.append(_parrafo(_run("PRECIO REGULAR", narrow, 28)))
        ps.append(_parrafo(*_grande_e("" if ESTILO_PRECIO == "B" else "PRECIO", "", plata(c.regular), "")))
        ps.append(_parrafo())
        return ps
    if c.formato == "A" and c.regular is not None:
        # 2x1 (Omar, 5/12/2026): arriba "OFERTA PAGÁS C/U" con la mitad, sin tachar (se destaca la oferta).
        ps.append(_parrafo(_run("OFERTA PAGÁS C/U ", narrow, 28), _run(plata(round(c.regular / 2, 2)), narrow, 28)))
    elif c.regular is not None and c.formato != "linea":
        runs = [_run("Antes ", narrow, 28)] if c.proveedor else []
        runs += [_run("PRECIO REGULAR ", narrow, 28),
                 _run(plata(c.regular), narrow, 28, tachado=True)]
        ps.append(_parrafo(*runs))
    if c.formato == "A":  # 2x1 de verdad: pagás el regular y te llevás 2
        ps.append(_parrafo(*_grande_e("2X1", "PAGÁS", plata(c.regular), ahora)))
    elif c.formato == "B":
        if c.descuento:
            ps.append(_parrafo(*_grande_e(_pct(c.descuento), "DTO", plata(c.oferta), ahora)))
        else:
            ps.append(_parrafo(*_grande_e("OFERTA", "", plata(c.oferta), ahora)))
    else:
        ps.append(_parrafo(*_grande_e(_pct(c.descuento) if c.descuento else c.texto_oferta, "DTO", "", ahora)))
    if c.leyenda:
        ps.append(_parrafo(_run(c.leyenda.upper(), "Arial", 22, color=gris)))
    if c.proveedor:
        ps.append(_parrafo(_run(LEYENDA_MI_ESQUINA, "Arial", 22)))
    if c.vigencia():
        ps.append(_parrafo(_run(c.vigencia(), "Arial", 18, color=gris)))
    ps.append(_parrafo())
    return ps


def _tabla(modelo_tbl, c: Cartel):
    """Copia la tabla del modelo, deja solo la celda del medio (la del marco) y le pone el cartel."""
    t = copy.deepcopy(modelo_tbl)
    tp = t.find("w:tblPr", NS)
    tp.find("w:tblW", NS).set(_q("w"), str(ANCHO_CARTEL))
    ind = tp.find("w:tblInd", NS)
    if ind is not None:
        ind.set(_q("w"), "0")
    jc = etree.Element(_q("jc"))
    jc.set(_q("val"), "center")
    tp.find("w:tblW", NS).addnext(jc)
    grid = t.find("w:tblGrid", NS)
    for g in list(grid):
        grid.remove(g)
    etree.SubElement(grid, _q("gridCol")).set(_q("w"), str(ANCHO_CARTEL))
    filas = t.findall("w:tr", NS)
    for sobra in filas[1:]:
        t.remove(sobra)
    tr = filas[0]
    celdas = tr.findall("w:tc", NS)
    celda = celdas[1]
    for otra in (celdas[0], celdas[2]):
        tr.remove(otra)
    celda.find("w:tcPr/w:tcW", NS).set(_q("w"), str(ANCHO_CARTEL))
    # Sin las líneas de los costados: quedan solo las de arriba y abajo (Omar, 4/12/2026).
    for bordes, lados in ((tp.find("w:tblBorders", NS), ("left", "right", "insideV")),
                          (celda.find("w:tcPr/w:tcBorders", NS), ("left", "right"))):
        if bordes is None:
            continue
        for lado in lados:
            b = bordes.find(f"w:{lado}", NS)
            if b is None:
                b = etree.SubElement(bordes, _q(lado))
            for k in list(b.attrib):
                del b.attrib[k]
            b.set(_q("val"), "nil")
    for p in celda.findall("w:p", NS):
        celda.remove(p)
    for p in _parrafos(c):
        celda.append(p)
    return t


def _seccion(alto: int, ultima: bool):
    s = etree.Element(_q("sectPr"))
    if not ultima:
        etree.SubElement(s, _q("type")).set(_q("val"), "nextPage")
    pg = etree.SubElement(s, _q("pgSz"))
    pg.set(_q("w"), str(ANCHO_HOJA))
    pg.set(_q("h"), str(alto))
    m = etree.SubElement(s, _q("pgMar"))
    for k, v in (("top", 0), ("right", MARGEN_LATERAL), ("bottom", 0), ("left", MARGEN_LATERAL),
                 ("header", 0), ("footer", 0), ("gutter", 0)):
        m.set(_q(k), str(v))
    return s


def _separador():
    """Párrafo mínimo después de cada tabla (Word lo exige); lleva el corte de sección."""
    p = etree.Element(_q("p"))
    ppr = etree.SubElement(p, _q("pPr"))
    sp = etree.SubElement(ppr, _q("spacing"))
    for k, v in (("before", "0"), ("after", "0"), ("line", "20"), ("lineRule", "exact")):
        sp.set(_q(k), v)
    rpr = etree.SubElement(ppr, _q("rPr"))
    etree.SubElement(rpr, _q("sz")).set(_q("val"), "2")
    return p


POR_GRUPO = 6  # pedido de Edu (30/11/2026): hasta 6 carteles seguidos, uno abajo del otro, por corte
HOLGURA_GRUPO = 120  # un poquito de alto de más, para que Word no pase el último cartel a otra hoja


def grupos(carteles: list[Cartel], por_grupo: int = POR_GRUPO) -> list[list[Cartel]]:
    return [carteles[i:i + por_grupo] for i in range(0, len(carteles), por_grupo)]


def por_rubro(carteles: list[Cartel]) -> list[Cartel]:
    """Edu, 30/12/2026: al imprimir, siempre agrupado por rubro y, dentro del rubro, por nombre. Sin rubro ("Otros") al
    final. Es un orden estable: las copias de un mismo cartel quedan juntas."""
    return sorted(carteles, key=lambda c: (c.rubro in ("", "Otros", "Otras marcas"), c.rubro.lower(),
                                           c.marca.lower() if c.rubro == "Otras marcas" else "", c.nombre.lower()))


def generar(carteles: list[Cartel], modelo: Path = MODELO, por_grupo: int = POR_GRUPO) -> bytes:
    """El .docx listo para imprimir: los carteles apilados en una columna, de a 6 por hoja
    (cada hoja sale de la 3nStar como una tira con un solo corte)."""
    carteles = por_rubro(carteles)
    if not carteles:
        raise ValueError("No hay carteles para imprimir.")
    with zipfile.ZipFile(modelo) as z:
        raiz = etree.fromstring(z.read("word/document.xml"))
        archivos = [(i, z.read(i.filename)) for i in z.infolist() if not i.filename.endswith("/")]
    cuerpo = raiz.find("w:body", NS)
    modelo_tbl = cuerpo.findall("w:tbl", NS)[0]  # el modelo de Omar (1/12/2026): un cartel por fila
    for el in list(cuerpo):
        cuerpo.remove(el)
    tandas = grupos(carteles, por_grupo)
    for i, grupo in enumerate(tandas):
        for c in grupo:  # tablas pegadas: Word las muestra como una sola columna de carteles
            cuerpo.append(_tabla(modelo_tbl, c))
        alto = max(sum(c.alto() for c in grupo) + HOLGURA_GRUPO, ANCHO_HOJA + 10)  # nunca apaisada (sale girada)
        sep = _separador()
        if i == len(tandas) - 1:
            cuerpo.append(sep)
            cuerpo.append(_seccion(alto, ultima=True))
        else:
            sep.find("w:pPr", NS).append(_seccion(alto, ultima=False))
            cuerpo.append(sep)
    salida = io.BytesIO()
    with zipfile.ZipFile(salida, "w", zipfile.ZIP_DEFLATED) as zo:
        for info, datos in archivos:
            if info.filename == "word/document.xml":
                datos = etree.tostring(raiz, xml_declaration=True, encoding="UTF-8", standalone=True)
            zo.writestr(info, datos)
    return salida.getvalue()


# ------------------------------------------------------------ para imprimir directo (sin Word)
_MM_POR_DXA = 25.4 / 1440


def _html_parrafo(p) -> str:
    """Un párrafo del cartel (el mismo que va al Word) pasado a HTML, con sus letras y tamaños."""
    from html import escape

    partes = []
    for r in p.findall("w:r", NS):
        rpr = r.find("w:rPr", NS)
        texto = "".join(t.text or "" for t in r.findall("w:t", NS))
        fuente = rpr.find("w:rFonts", NS).get(_q("ascii")) if rpr is not None and rpr.find("w:rFonts", NS) is not None else "Arial"
        sz = rpr.find("w:sz", NS) if rpr is not None else None
        estilo = [f"font-family:'{fuente}',{'Impact,' if fuente == 'Impact' else ''}Arial,sans-serif"
                  if fuente != FUENTE_COMERCIAL else f"font-family:Impact,'{FUENTE_COMERCIAL}',sans-serif;font-synthesis:none",
                  f"font-size:{int(sz.get(_q('val'))) / 2 if sz is not None else 11}pt"]
        if fuente == "Arial Narrow":
            estilo.append("font-stretch:condensed")
        aire = rpr.find("w:spacing", NS) if rpr is not None else None
        if aire is not None:
            estilo.append(f"letter-spacing:{int(aire.get(_q('val'))) / 20}pt;white-space:pre")
        if rpr is not None and rpr.find("w:b", NS) is not None:
            estilo.append("font-weight:bold")
        color = rpr.find("w:color", NS) if rpr is not None else None
        # En la térmica, el gris sale punteado y clarito: todo en negro (Omar, 4/12/2026).
        estilo.append("color:#000")
        deco = [n for n, tag in (("underline", "u"), ("line-through", "strike"))
                if rpr is not None and rpr.find(f"w:{tag}", NS) is not None]
        if deco:
            estilo.append("text-decoration:" + " ".join(deco))
        partes.append(f'<span style="{";".join(estilo)}">{escape(texto)}</span>')
    # Los renglones de precios ("PRECIO REGULAR $X" y "50%DTO $Y"): en uno solo y sin encimarse.
    grande = any("Impact" in x or "Arial Narrow" in x or "letter-spacing" in x for x in partes)
    return f"<p{' class=\"grande\"' if grande else ''}>{''.join(partes) or '&nbsp;'}</p>"


def html(carteles: list[Cartel], por_grupo: int = POR_GRUPO, imprimir_al_abrir: bool = False) -> str:
    """Los mismos carteles del Word, en una página lista para imprimir desde el navegador en la 3nStar
    (pedido de Omar, 4/12/2026): hoja de 7,8 cm de ancho y, cada 6, una hoja nueva (un corte)."""
    carteles = por_rubro(carteles)
    if not carteles:
        raise ValueError("No hay carteles para imprimir.")
    margen = MARGEN_LATERAL * _MM_POR_DXA
    paginas, hojas = [], []
    for i, grupo in enumerate(grupos(carteles, por_grupo)):
        # La hoja nunca más baja que ancha: si no, el navegador la toma como apaisada y el cartel sale girado
        # a lo largo del rollo (le pasó a Omar con 1 cartel, 4/12/2026).
        alto = max(sum(c.alto() for c in grupo) + HOLGURA_GRUPO, ANCHO_HOJA + 10) * _MM_POR_DXA
        paginas.append(f"@page g{i} {{ size: {ANCHO_HOJA * _MM_POR_DXA:.1f}mm {alto:.1f}mm; margin: 0 {margen:.1f}mm; }}")
        cuerpo = "".join(f'<div class="cartel">{"".join(_html_parrafo(p) for p in _parrafos(c))}</div>' for c in grupo)
        hojas.append(f'<section class="hoja" style="page: g{i}">{cuerpo}</section>')
    # Si el renglón del precio no entra en el ancho (letras distintas en cada PC), se achica hasta que entre
    # (el "50%DTO" quedaba encimado con el precio, Omar 4/12/2026).
    script = """<script>
function ajustar() {
  document.querySelectorAll('.cartel p.grande').forEach(p => {
    for (let i = 0; i < 40 && p.scrollWidth > p.clientWidth + 1; i++)
      p.querySelectorAll('span').forEach(s => s.style.fontSize = (parseFloat(getComputedStyle(s).fontSize) * 0.96) + 'px');
  });
}
document.addEventListener('DOMContentLoaded', ajustar);
</script>""" + ("<script>window.addEventListener('load', () => setTimeout(() => window.print(), 300));</script>"
               if imprimir_al_abrir else "")
    return f"""<!doctype html><html lang="es"><head><meta charset="utf-8"><title>Carteles</title><style>
{chr(10).join(paginas)}
* {{ box-sizing: border-box; -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
html, body {{ margin: 0; padding: 0; background: #fff; }}
.hoja {{ width: {ANCHO_CARTEL * _MM_POR_DXA:.1f}mm; margin: 0 auto; break-after: page; }}
.hoja:last-child {{ break-after: auto; }}
.cartel {{ border-top: 4.5pt double #000; border-bottom: 4.5pt double #000; padding: 0.7mm 1.4mm; text-align: center;
          break-inside: avoid; }}
.cartel + .cartel {{ border-top: none; }}
.cartel p {{ margin: 0; line-height: 1.15; }}
.cartel p.grande {{ white-space: nowrap; overflow: hidden; line-height: 1.25; }}
@media screen {{ body {{ background: #eee; padding: 8px 0; }} .hoja {{ background: #fff; margin-bottom: 8px; }} }}
</style></head><body>{"".join(hojas)}{script}</body></html>"""


def html_a4(carteles: list[Cartel], por_renglon: int = 2, estilo: str = "comercial") -> str:
    """Los mismos carteles, pero en hojas A4 (pedido de Edu, 21/12/2026): todos los que entren, de a dos por renglón
    y pegados uno con otro (sin márgenes): el corte se hace por las líneas dobles y los costados de puntos. Mismo tamaño de cartel que en la térmica."""
    carteles = por_rubro(carteles)
    if not carteles:
        raise ValueError("No hay carteles para imprimir.")
    # estilo "comercial" (Edu, 29/12/2026): solo el precio principal toma la forma y el tamaño del de Comercial La Esquina
    # (Impact 28; Anton si la PC no lo tiene). El resto del cartel queda igual.
    extra = ""
    if estilo == "comercial":
        import base64
        fuente64 = base64.b64encode(ARCHIVO_FUENTE.read_bytes()).decode()
        extra = (f"@font-face {{ font-family: '{FUENTE_COMERCIAL}'; src: url(data:font/ttf;base64,{fuente64}) format('truetype'); }}"
                 f".cartel p span[style*='{FUENTE_COMERCIAL}'] {{ font-weight: 400 !important; font-synthesis: none; }}")
    ancho = ANCHO_CARTEL * _MM_POR_DXA
    zoom = min(1.0, 190 / (por_renglon * ancho))  # con 3 por renglón el cartel se achica para entrar en los 19 cm útiles
    # Edu 30/12: antes de cada rubro, una franja angosta de lado a lado con su nombre (con un solo cartel, sin franja).
    # Cada línea se dibuja una sola vez: arriba y a la izquierda de cada cartel; abajo y a la derecha solo en el borde.
    con_franja = len(carteles) > 1
    grupos_r = []
    for c in carteles:
        nombre = c.rubro if c.rubro else "Otros"
        if grupos_r and grupos_r[-1][0] == nombre:
            grupos_r[-1][1].append(c)
        else:
            grupos_r.append((nombre, [c]))
    celdas = ""
    for g, (nombre, lista) in enumerate(grupos_r):
        if con_franja:
            celdas += f'<div class="franja">{html_lib.escape(nombre)}</div>'
        m = len(lista)
        ultimo = g == len(grupos_r) - 1
        for j, c in enumerate(lista):
            en_ultima_fila = j >= ((m - 1) // por_renglon) * por_renglon
            # abajo solo donde no hay otro cartel; si sigue otra franja, su línea de arriba es la de abajo
            abajo = j + por_renglon >= m and (not en_ultima_fila or ultimo or not con_franja)
            sin_arriba = con_franja and j < por_renglon  # la línea de arriba es la de abajo de la franja
            derecha = (j + 1) % por_renglon == 0 or j == m - 1
            celdas += (f'<div class="celda"><div class="cartel{" abajo" if abajo else ""}{" derecha" if derecha else ""}{" sintop" if sin_arriba else ""}">'
                       f'{"".join(_html_parrafo(p) for p in _parrafos(c, estilo))}</div></div>')
    script = """<script>
function ajustar() {
  document.querySelectorAll('.cartel p.grande').forEach(p => {
    for (let i = 0; i < 40 && p.scrollWidth > p.clientWidth + 1; i++)
      p.querySelectorAll('span').forEach(s => s.style.fontSize = (parseFloat(getComputedStyle(s).fontSize) * 0.96) + 'px');
  });
}
function igualar() {  // Edu 30/12: todos los carteles del mismo alto (el del más alto)
  const cs = [...document.querySelectorAll('.cartel')];
  cs.forEach(c => c.style.height = '');
  const alto = Math.max(0, ...cs.map(c => c.offsetHeight));
  cs.forEach(c => c.style.height = alto + 'px');
}
function paginar() {  // Edu 30/12: ningún cartel partido entre hojas; la franja del rubro se repite arriba si el rubro sigue
  const hoja = document.querySelector('.hoja');
  hoja.querySelectorAll('.franja.cont').forEach(f => f.remove());
  hoja.querySelectorAll('[data-corte]').forEach(e => { e.style.breakBefore = ''; e.removeAttribute('data-corte'); });
  hoja.querySelectorAll('.cartel').forEach(c => c.classList.remove('abajo-corte', 'sintop-corte'));
  const POR = __POR__, PAGINA = 277 / 25.4 * 96;  // A4 con márgenes de 10 mm
  const hijos = [...hoja.children];
  let y = 0, franja = null, i = 0;
  const alto = e => e.getBoundingClientRect().height;
  while (i < hijos.length) {
    const e = hijos[i];
    if (e.classList.contains('franja')) {
      franja = e;
      const fila = [];
      for (let k = i + 1; k < hijos.length && fila.length < POR && hijos[k].classList.contains('celda'); k++) fila.push(hijos[k]);
      const necesita = alto(e) + (fila.length ? alto(fila[0]) : 0);
      if (y > 0 && y + necesita > PAGINA) {
        e.style.breakBefore = 'page'; e.setAttribute('data-corte', 1); y = 0;
        // la última fila de la hoja de antes necesita su línea de abajo (la de arriba de la franja queda en la otra hoja)
        const cs = hijos.slice(0, i).filter(x => x.classList.contains('celda'));
        const tope = cs.length ? cs[cs.length - 1].getBoundingClientRect().top : 0;
        cs.filter(x => Math.abs(x.getBoundingClientRect().top - tope) < 2).forEach(x => x.firstElementChild.classList.add('abajo-corte'));
      }
      y += alto(e); i++; continue;
    }
    const fila = [];  // una fila: hasta POR carteles seguidos, sin pasar por la franja del rubro que sigue
    for (let k = i; k < hijos.length && fila.length < POR && hijos[k].classList.contains('celda'); k++) fila.push(hijos[k]);
    const h = fila.length ? alto(fila[0]) : 0;
    if (y + h > PAGINA && y > 0) {
      const previa = hijos.slice(Math.max(0, i - POR), i).filter(x => x.classList.contains('celda'));
      previa.forEach(c => c.firstElementChild.classList.add('abajo-corte'));
      let copia = null;
      if (franja) {
        copia = franja.cloneNode(true);
        copia.classList.add('cont'); copia.removeAttribute('data-corte'); copia.style.breakBefore = 'page';
        copia.setAttribute('data-corte', 1);
        hoja.insertBefore(copia, fila[0]);
        fila.forEach(c => c.firstElementChild.classList.add('sintop-corte'));
      } else { fila[0].style.breakBefore = 'page'; fila[0].setAttribute('data-corte', 1); }
      y = copia ? alto(copia) : 0;
    }
    y += h; i += Math.max(fila.length, 1);
  }
}
function todo() { ajustar(); igualar(); paginar(); }
document.addEventListener('DOMContentLoaded', todo);
window.addEventListener('beforeprint', todo);
</script>"""
    return f"""<!doctype html><html lang="es"><head><meta charset="utf-8"><title>Carteles A4</title><style>
@page {{ size: A4 portrait; margin: 10mm; }}
* {{ box-sizing: border-box; -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
html, body {{ margin: 0; padding: 0; background: #fff; }}
.hoja {{ display: grid; grid-template-columns: repeat({por_renglon}, {ancho * zoom:.2f}mm); justify-content: center; }}
.celda {{ break-inside: avoid; page-break-inside: avoid; }}
/* Edu 30/12: los 4 lados de todos los carteles con la misma línea de puntos para cortar; entre vecinos, una sola línea compartida */
.franja {{ grid-column: 1 / -1; break-after: avoid; break-inside: avoid; text-align: center; font: bold 11pt Arial, sans-serif;
          text-transform: uppercase; padding: 0.6mm 2mm; border: 0.3mm dashed #000; background: #fff; }}
.cartel.sintop {{ border-top: 0; }}
.cartel.sintop-corte {{ border-top: 0; }}
.cartel.abajo-corte {{ border-bottom: 0.3mm dashed #000; }}
@media print {{ .franja {{ break-after: avoid; }} }}
.cartel.abajo {{ border-bottom: 0.3mm dashed #000; }}
.cartel.derecha {{ border-right: 0.3mm dashed #000; }}
.cartel {{ zoom: {zoom:.3f}; }}
.cartel {{ width: {ANCHO_CARTEL * _MM_POR_DXA:.1f}mm; border-top: 0.3mm dashed #000; border-left: 0.3mm dashed #000; padding: 0.7mm 1.4mm; text-align: center; }}
.cartel p {{ margin: 0; line-height: 1.15; }}
.cartel p.grande {{ white-space: nowrap; overflow: hidden; line-height: 1.25; }}
{extra}
@media screen {{ body {{ background: #eee; padding: 8px 0; }} .hoja {{ background: #fff; }} }}
</style></head><body><div class="hoja">{celdas}</div>{script.replace("__POR__", str(por_renglon))}</body></html>"""


# ------------------------------------------------------------ PDF (para el celular)
# Letras que trae el PDF sin instalar nada: Helvetica negrita (igual a Arial) y, para Arial Narrow e Impact,
# la misma más angosta (en el PDF no hay Impact ni Arial Narrow).
_ANGOSTA = {"Arial Narrow": 82, "Impact": 74}


def _runs(p) -> list[dict]:
    salida = []
    for r in p.findall("w:r", NS):
        rpr = r.find("w:rPr", NS)
        f = rpr.find("w:rFonts", NS) if rpr is not None else None
        sz = rpr.find("w:sz", NS) if rpr is not None else None
        salida.append({"texto": "".join(t.text or "" for t in r.findall("w:t", NS)),
                       "fuente": f.get(_q("ascii")) if f is not None else "Arial",
                       "pt": int(sz.get(_q("val"))) / 2 if sz is not None else 11,
                       "negrita": rpr is not None and rpr.find("w:b", NS) is not None,
                       "sub": rpr is not None and rpr.find("w:u", NS) is not None,
                       "tachado": rpr is not None and rpr.find("w:strike", NS) is not None,
                       "aire": (int(rpr.find("w:spacing", NS).get(_q("val"))) / 20
                                if rpr is not None and rpr.find("w:spacing", NS) is not None else 0)})
    return salida


def pdf(carteles: list[Cartel], por_grupo: int = POR_GRUPO, estilo: str = "") -> bytes:
    """Los mismos carteles en PDF (pedido de Omar, 4/12/2026), para el celular: hoja de 7,8 cm de ancho y
    una hoja cada 6 carteles, igual que el Word. Se abre en el celular y se imprime o se comparte."""
    carteles = por_rubro(carteles)
    from reportlab.lib.units import mm
    from reportlab.pdfbase.pdfmetrics import stringWidth
    from reportlab.pdfgen import canvas

    if not carteles:
        raise ValueError("No hay carteles para imprimir.")
    ancho_hoja = ANCHO_HOJA / 1440 * 72
    ancho = ANCHO_CARTEL / 1440 * 72
    util = ancho - 2 * 1.4 * mm
    x0 = (ancho_hoja - ancho) / 2
    borde, aire = 4.5, 1.2 * mm

    def medir(run, pt):
        if run["fuente"] == FUENTE_COMERCIAL:
            return _ancho_comercial(run["texto"], pt)
        letra = "Helvetica-Bold" if run["negrita"] else "Helvetica"
        aire = run.get("aire", 0) * pt / run["pt"] if run.get("pt") else 0
        return stringWidth(run["texto"], letra, pt) * _ANGOSTA.get(run["fuente"], 100) / 100 + aire * len(run["texto"])

    def renglones(p):
        """Cada párrafo en renglones [(runs, escala)]: los chicos se cortan por palabras; los grandes se achican."""
        runs = [r for r in _runs(p) if r["texto"]]
        if not runs:
            return [([], 1.0, 11)]
        total = sum(medir(r, r["pt"]) for r in runs)
        alto_pt = max(r["pt"] for r in runs)
        if total <= util:
            return [(runs, 1.0, alto_pt)]
        if len(runs) == 1 and alto_pt <= 12:
            r, salida, actual = runs[0], [], ""
            for w in r["texto"].split():
                prueba = f"{actual} {w}".strip()
                if actual and medir({**r, "texto": prueba}, r["pt"]) > util:
                    salida.append(([{**r, "texto": actual}], 1.0, alto_pt))
                    actual = w
                else:
                    actual = prueba
            salida.append(([{**r, "texto": actual}], 1.0, alto_pt))
            return salida
        return [(runs, util / total, alto_pt * util / total)]

    salida = io.BytesIO()
    hoja = canvas.Canvas(salida)
    hoja.setTitle("Carteles")
    for grupo in grupos(carteles, por_grupo):
        armados = []
        for c in grupo:
            lineas = [l for p in _parrafos(c, estilo)[:-1] for l in renglones(p)]  # sin el renglón vacío del final
            alto = sum(a * 1.18 for _, _, a in lineas) + 2 * aire + borde
            armados.append((lineas, alto))
        alto_hoja = max(sum(a for _, a in armados) + borde + 2 * mm, ancho_hoja + 2 * mm)  # nunca apaisada
        hoja.setPageSize((ancho_hoja, alto_hoja))
        y = alto_hoja - 1 * mm
        for lineas, alto in armados:
            hoja.setLineWidth(borde)
            hoja.line(x0, y - borde / 2, x0 + ancho, y - borde / 2)
            y -= borde + aire
            for runs, escala, a in lineas:
                y -= a * 1.18
                base = y + a * 0.25
                largo = sum(medir(r, r["pt"] * escala) for r in runs)
                x = x0 + (ancho - largo) / 2
                for r in runs:
                    pt = r["pt"] * escala
                    comercial = r["fuente"] == FUENTE_COMERCIAL
                    letra = "AntonC" if comercial else ("Helvetica-Bold" if r["negrita"] else "Helvetica")
                    w = medir(r, pt)
                    t = hoja.beginText(x, base)
                    t.setFont(letra, pt)
                    t.setHorizScale(100 if comercial else _ANGOSTA.get(r["fuente"], 100))
                    t.setCharSpace(r.get("aire", 0) * escala)  # siempre: si no, el aire sigue en los otros renglones
                    t.textOut(r["texto"])
                    hoja.drawText(t)
                    hoja.setLineWidth(max(0.6, pt / 18))
                    if r["sub"]:
                        hoja.line(x, base - pt * 0.12, x + w, base - pt * 0.12)
                    if r["tachado"]:
                        hoja.line(x, base + pt * 0.3, x + w, base + pt * 0.3)
                    x += w
            y -= aire
        hoja.setLineWidth(borde)
        hoja.line(x0, y - borde / 2, x0 + ancho, y - borde / 2)
        hoja.showPage()
    hoja.save()
    return salida.getvalue()


# ------------------------------------------------------------ la tanda (lo que se escanea)
LISTO, FALTA_PRECIO, NO_ESTA, VENCIDA, SIN_MODELO = "listo", "falta_precio", "no_esta", "vencida", "sin_modelo"
ICONOS = {LISTO: "✅", FALTA_PRECIO: "⚠️", NO_ESTA: "❓", VENCIDA: "⛔", SIN_MODELO: "🚧"}


def beneficio(o: Oferta) -> float:
    """Cuánto se ahorra el cliente, de 0 a 1 (Edu, 15/12/2026: si hay varios descuentos se muestra uno solo, el que
    más le conviene). 2x1 = 50%; precio fijo con regular = 1 - oferta/regular."""
    if o.es_2x1():
        return 0.5
    if o.precio_oferta is not None and o.precio:
        return max(0.0, 1 - o.precio_oferta / o.precio)
    return o.descuento or 0.0


def buscar_oferta(codigo: str, del_word: list[Oferta], del_excel: list[Oferta],
                  aprobados: list[Oferta] | None = None, hoy: date | None = None) -> Oferta | None:
    """La oferta de ese código. Mandan los precios que Edu aprobó (borradores validados); después
    el Word de Germán y, si no está ahí, el Excel OTC. Siempre con el código exacto."""
    from .ofertas import mismo_codigo

    if hoy is None:
        from datetime import datetime
        from zoneinfo import ZoneInfo
        hoy = datetime.now(ZoneInfo("America/Argentina/Buenos_Aires")).date()
    # Primero las que no vencieron (pedido de Edu, 1/12: al cargar las del mes no mostrar las
    # vencidas). Si ese código solo tiene ofertas vencidas, se devuelve igual para avisar "vencida".
    for solo_vigentes in (True, False):
        for lista in (aprobados or [], del_word, del_excel):
            encontradas = [o for o in lista if o.codigo and mismo_codigo(o.codigo, codigo)
                           and not (solo_vigentes and o.vigencia(hoy) == "vencida")]
            if encontradas:
                con_precio = [o for o in encontradas if o.precio is not None or o.precio_oferta is not None]
                # Un solo descuento: el de mayor beneficio para el cliente (a igual beneficio, el primero).
                return max(con_precio or encontradas, key=beneficio)
    return None


def estado(o: Oferta | None, hoy: date, precio: float | None = None) -> str:
    if o is None:
        return NO_ESTA
    if o.vigencia(hoy) != "vigente":
        return VENCIDA
    if o.tipo() in ("3x2", "2da unidad"):
        return SIN_MODELO
    return FALTA_PRECIO if por_que_no(o, precio) else LISTO


def periodo(lista: list[Oferta]) -> tuple[date, date] | None:
    """El período que más se repite (ej. 16-11 al 30-11)."""
    from collections import Counter

    fechas = Counter((o.desde, o.hasta) for o in lista if o.desde and o.hasta)
    return fechas.most_common(1)[0][0] if fechas else None


def a_retirar(lista: list[Oferta], hoy: date, dias: int = 3) -> list[Oferta]:
    """Ofertas ya vencidas o que vencen en los próximos días (para sacar los carteles a tiempo)."""
    vistos, salida = set(), []
    for o in sorted((o for o in lista if o.hasta and (o.hasta - hoy).days <= dias), key=lambda o: (o.hasta, o.producto)):
        clave = (o.producto, o.presentacion)
        if clave not in vistos:
            vistos.add(clave)
            salida.append(o)
    return salida


def vencidas_para_guardar(lista: list[Oferta], hoy: date, dias: int = 7) -> list[tuple[str, str, str, str, str, str]]:
    """Las ofertas que ya vencieron (última semana), listas para guardar como referencia."""
    return [(o.hasta.isoformat(), o.codigo or "", o.producto, o.presentacion, o.laboratorio or "", o.oferta or "")
            for o in lista if o.hasta and 0 < (hoy - o.hasta).days <= dias]


def retirar_por_fecha(lista: list[Oferta], guardadas: list, hoy: date, dias: int = 3,
                      dias_atras: int = 7) -> list[tuple[date, list[str]]]:
    """Carteles a retirar agrupados por fecha de vencimiento: [(fecha, [nombres])].
    Primero los que vencen pronto (el más cercano antes) y después los vencidos, el más reciente antes.
    Cada fecha tiene su botón hasta una semana después de vencer (Edu, 13/12/2026). Suma las vencidas guardadas en
    la planilla y las de la tanda anterior (tanda_anterior), sin repetir."""
    grupos: dict[date, dict[str, None]] = {}

    def sumar(fecha: date, producto: str, presentacion: str) -> None:
        grupos.setdefault(fecha, {})[f"{producto} {presentacion}".strip()] = None

    for o in lista:
        if o.hasta and -dias <= (o.hasta - hoy).days <= dias and (hoy - o.hasta).days <= dias_atras:
            sumar(o.hasta, o.producto, o.presentacion)
    for f in guardadas:
        try:
            fecha = date.fromisoformat(f[0])
        except ValueError:
            continue
        if 0 <= (hoy - fecha).days <= dias_atras:  # también el día que vencen (ya no están en el Excel)
            sumar(fecha, f[2], f[3])
    proximos = sorted(f for f in grupos if f >= hoy)
    vencidos = sorted((f for f in grupos if f < hoy), reverse=True)
    return [(f, sorted(grupos[f])) for f in proximos + vencidos]


ARCHIVO_TANDA_ANTERIOR = Path(__file__).resolve().parent.parent / "consultas" / "Carteles_Tanda_Anterior.csv"


def tanda_anterior(archivo: Path | None = None) -> list[list[str]]:
    """Las ofertas de la tanda que ya se reemplazó, con su vencimiento, para que sigan en Carteles a retirar
    (hasta una semana después). Se arma con herramientas/guardar_tanda_anterior.py antes de cambiar el Excel.
    Filas: [hasta ISO, código, producto, presentación, laboratorio, oferta]."""
    import csv

    archivo = archivo or ARCHIVO_TANDA_ANTERIOR
    if not archivo.exists():
        return []
    with open(archivo, encoding="utf-8-sig", newline="") as f:
        return [[(r.get(c) or "") for c in ("hasta", "codigo", "producto", "presentacion", "laboratorio", "oferta")]
                for r in csv.DictReader(f, delimiter=";")]


def tanda_anterior_ofertas(archivo: Path | None = None) -> list[Oferta]:
    """Lo mismo que tanda_anterior, pero como ofertas completas (rubro, %, precios) para armar las vistas de
    "⚠️ Vencen hoy" (Edu, 14/12/2026). Las filas viejas, sin esos datos, quedan solo con nombre y código."""
    import csv

    archivo = archivo or ARCHIVO_TANDA_ANTERIOR
    if not archivo.exists():
        return []

    def fecha(texto: str) -> date | None:
        try:
            return date.fromisoformat(texto)
        except ValueError:
            return None

    def numero(texto: str) -> float | None:
        try:
            return float(texto) if texto not in ("", None) else None
        except ValueError:
            return None

    salida = []
    with open(archivo, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f, delimiter=";"):
            hasta = fecha(r.get("hasta") or "")
            if hasta is None:
                continue
            descuento = numero(r.get("descuento") or "")
            salida.append(Oferta(
                id="", producto=r.get("producto") or "", presentacion=r.get("presentacion") or "",
                codigo=r.get("codigo") or "", laboratorio=r.get("laboratorio") or "",
                oferta="" if descuento is not None else "Precio especial", descuento=descuento,
                precio=numero(r.get("precio") or ""), precio_oferta=numero(r.get("precio_oferta") or ""),
                desde=fecha(r.get("desde") or ""), hasta=hasta, nota="", rubro=r.get("rubro") or "", origen="mes"))
    return salida


def _clave_oferta(o: Oferta) -> str:
    return ofertas_solo_digitos(o.codigo).lstrip("0") or f"{o.producto} {o.presentacion}".strip().upper()


def ofertas_solo_digitos(codigo: str) -> str:
    from .ofertas import solo_digitos

    return solo_digitos(codigo)


def suben(anteriores: list[Oferta], actuales: list[Oferta], hoy: date,
          dias: int = 7) -> list[tuple[Oferta, Oferta]]:
    """Productos que siguen en oferta pero a MÁS precio que en la tanda anterior (Edu, 14/12/2026): hay que sacar el
    cartel viejo y poner el nuevo, porque el cliente puede exigir el precio barato que ve exhibido.
    Devuelve [(antes, ahora)] de las tandas que empiezan hasta `dias` días antes o después de hoy."""
    viejas = {_clave_oferta(o): o for o in anteriores if o.precio_oferta is not None}
    salida = []
    for o in sorted(actuales, key=lambda o: (o.producto, o.presentacion)):
        if o.precio_oferta is None or not o.desde or abs((o.desde - hoy).days) > dias:
            continue
        antes = viejas.get(_clave_oferta(o))
        if antes and antes.hasta and antes.hasta < o.desde and o.precio_oferta > antes.precio_oferta + 0.01:
            salida.append((antes, o))
    return salida


def por_linea(lista: list[Oferta]) -> list[Oferta]:
    """Ofertas por línea o marca, sin código de barras (no se escanean: se eligen de una lista)."""
    return [o for o in lista if not o.codigo]


# ------------------------------------------------------------ ver las ofertas agrupadas (opción extra)
A_REVISAR = "🔎 Precios a revisar"
AGRUPAR = ["Tipo de oferta", "Vigencia", "Laboratorio o marca", "Rubro", "Nombre (A-Z)",
           "Lista de origen", "Estado del cartel", "Impresos / falta imprimir", A_REVISAR]

# Tipo de producto para el Excel OTC (que no trae rubro): sale de la referencia del producto
# (consultas/Referencia_Productos.csv) con estas palabras. El Word de Germán trae su rubro.
TIPOS_PRODUCTO = [
    ("Analgésicos y antiinflamatorios", ("analges", "antiinflam", "antipiret", "aine", "arnica", "dolor")),
    ("Gripe y tos", ("gripal", "tos", "descongest", "garganta")),
    ("Antialérgicos", ("antialerg", "antihistam")),
    ("Vitaminas y suplementos", ("vitamin", "suplement", "multivit", "mineral")),
    ("Digestivos e hidratación", ("protones", "digest", "antiacid", "antiespasm", "laxant", "rehidrat", "electrolit")),
    ("Piel, hongos y antisépticos", ("antimicot", "antisept", "piel", "dermat", "cicatriz")),
    ("Ojos", ("colirio", "ojos", "lagrima")),
    ("Antiparasitarios", ("antiparasit",)),
    ("Capilares", ("capilar", "shampoo")),
]
OTROS_OTC = "Otros de venta libre"


def _sin_tildes(t: str) -> str:
    import unicodedata

    return unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode().lower()


def tipo_de_producto(o: Oferta, referencia: str = "") -> str:
    if o.rubro:
        return o.rubro
    ref = _sin_tildes(referencia)
    for tipo, palabras in TIPOS_PRODUCTO:
        if any(p in ref for p in palabras):
            return tipo
    return OTROS_OTC


def tipo_de_oferta(o: Oferta) -> str:
    if o.es_2x1():
        from . import ofertas
        return "2x1 / 50%" if ofertas.MITAD_COMO_2X1 else "2x1"
    if o.tipo() in ("3x2", "2da unidad"):
        return o.oferta
    if o.descuento:
        return f"{round(o.descuento * 100)}% de descuento"
    return "Precio de oferta"


def _vigencia(o: Oferta, hoy: date) -> str:
    if o.hasta and o.hasta < hoy:
        return "⛔ Vencidas"
    if o.desde and o.desde > hoy:
        return "🔜 Todavía no empiezan"
    if o.desde == hoy:
        return "🆕 Empiezan hoy"
    if o.hasta and (o.hasta - hoy).days <= 7:
        return "⏳ Vencen esta semana (7 días)"
    if o.hasta and (o.hasta - hoy).days <= 31:
        return "📅 Ofertas del mes (vencen en 8 a 31 días)"
    return "🗓️ Siguen más de un mes"


def _marca(o: Oferta) -> str:
    if o.laboratorio:
        return o.laboratorio.upper()
    return (o.producto.split() or ["—"])[0].upper()  # Word de Germán: la primera palabra suele ser la marca


def _estado_cartel(o: Oferta, hoy: date) -> str:
    if o.hasta and (o.hasta - hoy).days <= 3:
        return "🧹 A retirar (vencidas o vencen en 3 días)"
    e = estado(o, hoy)
    return {LISTO: "✅ Listo para imprimir", FALTA_PRECIO: "⚠️ Sin precio", SIN_MODELO: "🚧 Sin modelo de cartel"}.get(e, "⛔ No vigente")


def motivos_de_revision(o: Oferta, todas: list[Oferta]) -> list[str]:
    """Por qué un precio no es del todo claro (lista vacía si está todo bien). No cambia nada: solo avisa."""
    from .ofertas import mismo_codigo

    motivos = []
    if o.codigo and o.precio is None and o.precio_oferta is None:
        motivos.append("Sin precio cargado")
    for nombre, valor in (("regular", o.precio), ("de oferta", o.precio_oferta)):
        if valor is not None and valor <= 0:
            motivos.append(f"Precio {nombre} en 0 o negativo")
        elif valor is not None and valor < 300:
            motivos.append(f"Precio {nombre} muy bajo ({plata(valor)}): ¿falta un cero?")
    if o.precio and o.precio_oferta is not None and o.precio_oferta >= o.precio:
        motivos.append("El precio de oferta no es menor que el regular")
    elif o.precio and o.precio_oferta:
        pct = (1 - o.precio_oferta / o.precio) * 100
        if abs(pct - round(pct / 5) * 5) > 1.5:
            motivos.append(f"El descuento no da un % redondo ({pct:.1f}%)".replace(".", ","))
    if o.descuento is not None and not 0 < o.descuento < 1:
        motivos.append("El % de descuento no tiene sentido")
    if not o.desde or not o.hasta:
        motivos.append("Sin fechas de vigencia")
    elif o.hasta < o.desde:
        motivos.append("La fecha 'hasta' es anterior a 'desde'")
    if o.codigo and o.precio:
        otros = {x.precio for x in todas if x is not o and x.precio and x.codigo and mismo_codigo(x.codigo, o.codigo)}
        distintos = sorted(p for p in otros if abs(p - o.precio) / o.precio > 0.05)
        if distintos:
            motivos.append("El mismo código tiene otro precio regular en las listas: "
                           + ", ".join(plata(p) for p in distintos) + f" (acá {plata(o.precio)})")
    return motivos


def agrupar(lista: list[Oferta], criterio: str, hoy: date, origen: dict[int, str] | None = None,
            referencias: dict[int, str] | None = None, impresos: set[str] | None = None) -> dict[str, list[Oferta]]:
    """Las ofertas agrupadas según el criterio (uno de AGRUPAR). Los grupos van ordenados por nombre."""
    from .ofertas import solo_digitos

    origen, referencias, impresos = origen or {}, referencias or {}, impresos or set()

    def clave(o: Oferta) -> str:
        if criterio == "Tipo de oferta":
            return tipo_de_oferta(o)
        if criterio == "Vigencia":
            return _vigencia(o, hoy)
        if criterio == "Laboratorio o marca":
            return _marca(o)
        if criterio == "Rubro":
            return tipo_de_producto(o, referencias.get(id(o), ""))
        if criterio == "Nombre (A-Z)":
            letra = _sin_tildes(o.producto[:1]).upper()
            return letra if letra.isalpha() else "#"
        if criterio == "Lista de origen":
            return origen.get(id(o), "—")
        if criterio == "Estado del cartel":
            return _estado_cartel(o, hoy)
        if criterio == "Impresos / falta imprimir":
            impreso = o.codigo and solo_digitos(o.codigo).lstrip("0") in impresos
            return "🖨️ Ya impresos" if impreso else "📝 Falta imprimir"
        raise ValueError(criterio)

    grupos: dict[str, list[Oferta]] = {}
    if criterio == A_REVISAR:  # un producto puede estar en varios motivos
        for o in sorted(lista, key=lambda o: (o.producto, o.presentacion)):
            for m in motivos_de_revision(o, lista):
                grupos.setdefault(m.split(":")[0].split(" (")[0], []).append(o)
        return dict(sorted(grupos.items(), key=lambda g: -len(g[1])))
    for o in sorted(lista, key=lambda o: (o.producto, o.presentacion)):
        grupos.setdefault(clave(o), []).append(o)
    return dict(sorted(grupos.items()))


# ------------------------------------------------------------ borradores aprobados por Edu (lista final)
def _numero(texto) -> float | None:
    try:
        return float(str(texto).replace(",", ".")) if str(texto).strip() else None
    except ValueError:
        return None


def _fecha(texto) -> date | None:
    from datetime import datetime

    try:
        return datetime.strptime(str(texto).strip(), "%d/%m/%Y").date()
    except ValueError:
        return None


def oferta_de_borrador(fila: dict) -> Oferta:
    """Una fila de la pestaña "Precios borradores" convertida en oferta (para el cartel)."""
    return Oferta(id=f"borrador-{fila.get('id', '')}", producto=str(fila.get("producto", "")).strip().upper(),
                  presentacion=str(fila.get("presentacion", "")).strip(), codigo=str(fila.get("codigo", "")).strip(),
                  laboratorio=str(fila.get("laboratorio", "")).strip(), oferta=str(fila.get("oferta", "")).strip(),
                  descuento=_numero(fila.get("descuento")), precio=_numero(fila.get("precio")),
                  desde=_fecha(fila.get("desde")), hasta=_fecha(fila.get("hasta")),
                  nota=(f"Precio temporal de {fila.get('propuso', '')} ({fila.get('fecha', '')}), falta que Omar lo confirme"
                        if fila.get("estado") == "temporal" else
                        f"Aprobado por Omar el {fila.get('validado_el', '')} (propuso {fila.get('propuso', '')})").strip())


def aprobados(filas: list[dict]) -> list[Oferta]:
    """Los borradores que Edu aprobó y los precios temporales de laboratorio (Omar, 5/12/2026: se usan
    mientras él no los confirma). Si hay dos del mismo código, vale el último (aprobado o cargado)."""
    from .ofertas import solo_digitos

    from datetime import datetime

    def cuando(f):
        try:
            return datetime.strptime(str(f.get("validado_el") or f.get("fecha") or ""), "%d/%m/%Y %H:%M:%S")
        except ValueError:
            return datetime.min

    ultimos: dict[str, dict] = {}
    for f in sorted(filas, key=cuando):
        if f.get("estado") in ("aprobado", "temporal") and solo_digitos(str(f.get("codigo", ""))):
            ultimos[solo_digitos(str(f["codigo"])).lstrip("0")] = f
    return [oferta_de_borrador(f) for f in ultimos.values()]


def con_precios_cargados(lista: list[Oferta], precios: dict[str, float]) -> list[Oferta]:
    """Las ofertas con el precio regular cargado por el equipo (temporal) o validado por Omar
    (código exacto, sin los ceros de adelante). El Excel de proveedores no trae precios."""
    from dataclasses import replace
    from .ofertas import solo_digitos

    salida = []
    for o in lista:
        precio = precios.get(solo_digitos(o.codigo).lstrip("0")) if o.codigo else None
        if precio and precio != o.precio:
            # El precio cargado o validado manda sobre el del Excel (Omar, 5/12/2026). Con % se recalcula la oferta.
            o = replace(o, precio=precio, precio_oferta=None if o.descuento else o.precio_oferta)
        salida.append(o)
    return salida


LEYENDA_MI_ESQUINA = "Exclusivo Programa Adheridos a MI ESQUINA"  # Omar, 1/12/2026 (carteles de proveedores)


# ------------------------------------------------------------ Descuentos comerciales OTC (mes)
NOMBRE_MES = "Ofertas Perfu/Salón"  # Omar, 5/12/2026 (antes "Descuentos comerciales OTC", 1/12): el Excel mensual de sucursales


_NO_ES_MARCA = {"PL", "PANAL", "PAÑAL", "PAÑALES", "LINEA", "LA", "CREMA", "CEPILLO", "CEPILLOS", "TP", "ACF", "BW",
                "DENTAL", "ALCOHOL", "ETILICO"}
_DOS_PALABRAS = {"ST", "ORAL", "TIA", "HARRY"}
_ALIAS = {"HUG": "HUGGIES", "GO": "GO TO BE"}


def marca_del_mes(o: Oferta) -> str:
    """La marca: la primera palabra del nombre que no sea "PL", "PAÑAL", etc. (HUGGIES, DOVE, REXONA)."""
    import re as _re

    palabras = [w for w in _re.split(r"[^A-ZÁÉÍÓÚÑ0-9]+", o.producto.upper()) if w and not any(c.isdigit() for c in w)]
    for i, w in enumerate(palabras):
        if w in _NO_ES_MARCA:
            continue
        if w in _DOS_PALABRAS and i + 1 < len(palabras):
            return f"{w} {palabras[i + 1]}"  # ST TROPEZ, ORAL B, TIA NACHO
        return _ALIAS.get(w, w)
    return "—"


def pct_del_mes(o: Oferta) -> str:
    c = cartel_de(o) if not por_que_no(o) else None
    return f"{round(c.descuento * 100)}%" if c and c.descuento else "Sin %"


from . import rubros as _rubros  # noqa: E402

# Cómo se pueden elegir los carteles para imprimir (Omar, 1/12: "por grupo, ej. todas leches, perfumes, por marca").
GRUPOS_MES = {
    "Rubro (leches, pañales, capilares…)": lambda o: o.rubro or "—",
    "Marca": marca_del_mes,
    "Proveedor o laboratorio": lambda o: o.laboratorio or "—",
    "% de descuento": pct_del_mes,
}


# 2x1 (Omar, 5/12/2026): todos juntos, de la lista de la quincena, del mes y de proveedores.
GRUPOS_2X1 = {
    "Proveedor o laboratorio": lambda o: (o.laboratorio or marca_del_mes(o) or "—").strip().title(),
}


def clave_cartel(c: Cartel) -> tuple[str, str]:
    """(código, nombre) con que se anota un cartel impreso. Los de toda una línea no tienen código:
    llevan la variedad en el nombre ("NUTRILON · TODAS LAS VARIEDADES")."""
    if c.linea2 and c.linea2.isdigit():
        return c.linea2, c.nombre
    return "", f"{c.nombre} · {c.linea2}" if c.linea2 else c.nombre


def _como_se_aplica(o: Oferta) -> str:
    return "🔑 Valida" if "Valida" in o.nota else "💻 Sistema" if "sistema solo" in o.nota else "—"


# Acciones de proveedores (Omar, 1/12/2026): misma idea, con sus propios grupos.
GRUPOS_PROVEEDORES = {
    "Rubro": lambda o: _rubros.rubro_para_imprimir(o),  # deducido del nombre (Omar, 5/12/2026)
    "Proveedor o laboratorio": lambda o: o.laboratorio or "—",
    "Marca o línea": lambda o: o.rubro or "—",
    "% de descuento": pct_del_mes,
    "Cómo se aplica (Sistema o Valida)": _como_se_aplica,
}


# 💊 Ofertas OTC (Edu, 17/12/2026): el Excel de comercial de ofertas OTC, aparte de los demás botones.
GRUPOS_OTC = {
    "Rubro": lambda o: _rubros.rubro_para_imprimir(o),
    "Proveedor o laboratorio": lambda o: o.laboratorio or "—",
    "% de descuento": pct_del_mes,
}


def carteles_del_mes(lista: list[Oferta], hoy: date, rubros: list[str] | None = None,
                     criterio: str = "", grupos: list[str] | None = None,
                     buscar: str = "", filtros: dict[str, list[str]] | None = None,
                     grupos_def: dict | None = None) -> tuple[list[Cartel], list[Cartel]]:
    """Los carteles de los Descuentos comerciales OTC vigentes, por rubro y nombre.
    Devuelve (con importe en $, solo %), como los pidió Omar (1/12): dos archivos aparte.
    Si una fila del Excel trae varios códigos, sale un solo cartel ("TODAS LAS VARIEDADES")."""
    from dataclasses import replace

    filas: dict = {}
    for o in lista:
        if o.vigencia(hoy) != "vigente" or (rubros is not None and o.rubro not in rubros) or por_que_no(o):
            continue
        if criterio and grupos and (grupos_def or GRUPOS_MES)[criterio](o) not in grupos:
            continue
        # Varios filtros juntos (rubro, marca, proveedor y %): tiene que cumplir todos los que se eligieron.
        if filtros and any(elegidos and (grupos_def or GRUPOS_MES)[c](o) not in elegidos for c, elegidos in filtros.items()):
            continue
        if buscar.strip():
            from .ofertas import normalizar
            texto = normalizar(f"{o.producto} {o.laboratorio} {o.rubro}")
            if not all(w in texto for w in normalizar(buscar).split()):
                continue
        k = (o.rubro, o.producto, o.precio, o.precio_oferta, o.descuento)
        filas[k] = replace(filas[k], codigo="") if k in filas else o
    con, sin = [], []
    # Primero lo de mayor descuento en importe ($ que se ahorra), lo más urgente de imprimir (pedido de Edu, 2/12/2026).
    def ahorro(o):
        if o.precio and o.precio_oferta:
            return o.precio - o.precio_oferta
        return (o.precio or 0) * (o.descuento or 0)

    for o in sorted(filas.values(), key=lambda o: (o.laboratorio if o.origen == "proveedores" else "", -ahorro(o), -(o.descuento or 0), o.rubro, o.producto)):
        leyenda = ""
        if not o.codigo:
            primera = o.nota.split(" · ")[0] if o.nota and o.origen == "mes" else ""
            leyenda = (primera if primera and "⚠️" not in primera else "Todas las variedades").upper()
        c = cartel_de(o, leyenda=leyenda)
        (sin if c.formato == "linea" or c.oferta is None else con).append(c)
    return con, sin


def sugerencias_del_mes(lista: list[Oferta], buscar: str, cuantas: int = 5) -> list[str]:
    """Si lo buscado no aparece (mal escrito), palabras parecidas de los nombres, marcas y rubros (pedido de Edu, 2/12)."""
    import difflib

    from .ofertas import normalizar

    palabras = set()
    for o in lista:
        for w in normalizar(f"{o.producto} {o.laboratorio} {o.rubro} {marca_del_mes(o)}").split():
            w = w.strip("-.,;:()/+*%")
            if len(w) >= 3 and w.isalpha():
                palabras.add(w)
    salida = []
    for w in normalizar(buscar).split():
        for p in difflib.get_close_matches(w, sorted(palabras), n=cuantas, cutoff=0.6):
            if p not in salida:
                salida.append(p)
    return salida[:cuantas]
