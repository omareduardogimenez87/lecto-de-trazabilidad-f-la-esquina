"""Carteles de ofertas para la impresora térmica 3nStar (rollo de 80 mm).

Arma un .docx a partir del modelo consultas/ofertas.docx (el marco doble grueso de 7,2 cm).
Los carteles van apilados en una columna, de a 6 por hoja (pedido de Edu, 30/11/2026). Cada hoja
mide 7,8 cm de ancho y tan alto como sus carteles, así la impresora corta cada 6. Se imprime desde Word.

Formatos (pedido de Edu, 29/11/2026):
  A) 2x1 y 50 %:  NOMBRE / EAN / Oferta Pagás C/U: $3.425,00 / 2X1 Pagás: $6.850,00 / (DESDE EL .. AL ..)
  B) descuento:   NOMBRE / EAN / PRECIO REGULAR: $X / OFERTA: $Y / (DESDE EL .. AL ..)
  Por línea o marca sin código ni precio: OFERTA: -50% OFF.
Los 3x2 y "2da unidad" todavía no tienen modelo: no se imprimen.
"""

from __future__ import annotations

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
ALTO_A = 2653
ALTO_A_LETRA_CHICA = 2625
ALTO_B = 2835
ALTO_RENGLON_EXTRA = 300  # leyenda extra o nombre en dos renglones

# Tamaños de letra (en medios puntos, como los guarda Word).
LETRA_NOMBRE, LETRA_NOMBRE_CHICA, LETRA_EAN, LETRA_TEXTO, LETRA_PRECIO, LETRA_LEYENDA = 23, 21, 22, 24, 56, 20


def plata(valor: float) -> str:
    """$6.850,00: siempre con 2 decimales (pesos() de ofertas.py saca los ",00")."""
    texto = f"{round(valor, 2):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return "$" + texto


def nombre_del_cartel(producto: str, presentacion: str = "") -> str:
    """NOMBRE + presentación en mayúsculas, abreviado si pasa de 34 caracteres."""
    nombre = " ".join(f"{producto} {presentacion}".upper().split())
    for largo, corto in ABREVIATURAS:
        if len(nombre) <= LARGO_MAXIMO:
            break
        nombre = nombre.replace(largo, corto)
    return nombre


def dia_mes(d: date | None) -> str:
    return d.strftime("%d-%m") if d else "??-??"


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

    def alto(self) -> int:
        if self.formato == "A":
            alto = ALTO_A_LETRA_CHICA if len(self.nombre) >= LARGO_LETRA_CHICA else ALTO_A
        else:
            alto = ALTO_B
        if self.leyenda:
            alto += ALTO_RENGLON_EXTRA
        if LARGO_MAXIMO < len(self.nombre) < LARGO_LETRA_CHICA:  # no entra en un renglón y no se achica
            alto += ALTO_RENGLON_EXTRA
        return alto


def _pct(d: float) -> str:
    return f"{round(d * 100):g}%"


def por_que_no(o: Oferta, precio: float | None = None) -> str:
    """Por qué no se puede imprimir el cartel de esta oferta ("" si se puede)."""
    if o.tipo() in ("3x2", "2da unidad"):
        return f"Los {o.oferta} todavía no tienen modelo de cartel."
    regular = precio if precio is not None else o.precio
    if regular is None and o.precio_oferta is None:
        if not o.codigo and o.descuento:
            return ""  # oferta por línea: "OFERTA: -50% OFF"
        return "Falta el precio regular."
    if not o.es_2x1() and regular is not None and o.precio_oferta is None and not o.descuento:
        return "Falta el % de descuento."
    return ""


def cartel_de(o: Oferta, precio: float | None = None, leyenda: str = "") -> Cartel:
    """El cartel de una oferta. `precio` es el regular cargado a mano (tiene prioridad)."""
    motivo = por_que_no(o, precio)
    if motivo:
        raise ValueError(motivo)
    nombre = nombre_del_cartel(o.producto, o.presentacion)
    linea2 = o.codigo or (o.presentacion or "").upper()
    if not o.codigo and o.presentacion:  # por línea: la presentación va abajo, no en el nombre
        nombre = nombre_del_cartel(o.producto)
    regular = precio if precio is not None else o.precio
    base = dict(nombre=nombre, linea2=linea2, desde=o.desde, hasta=o.hasta, leyenda=leyenda.strip())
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
    return Cartel(formato="B", regular=regular, oferta=final, **base)


# ------------------------------------------------------------ armado del .docx
def _q(tag: str) -> str:
    return f"{{{W}}}{tag}"


def _run(texto: str, fuente: str, tamano: int | None, negrita: bool = True, subrayado: bool = False):
    r = etree.Element(_q("r"))
    rpr = etree.SubElement(r, _q("rPr"))
    f = etree.SubElement(rpr, _q("rFonts"))
    for k in ("ascii", "eastAsia", "hAnsi", "cs"):
        f.set(_q(k), fuente)
    if negrita:
        etree.SubElement(rpr, _q("b"))
        etree.SubElement(rpr, _q("bCs"))
    etree.SubElement(rpr, _q("color")).set(_q("val"), "000000")
    if tamano:
        etree.SubElement(rpr, _q("sz")).set(_q("val"), str(tamano))
        etree.SubElement(rpr, _q("szCs")).set(_q("val"), str(tamano))
    if subrayado:
        etree.SubElement(rpr, _q("u")).set(_q("val"), "single")
    t = etree.SubElement(r, _q("t"))
    t.text = texto
    t.set(XML_SPACE, "preserve")
    return r


def _parrafo(*runs):
    p = etree.Element(_q("p"))
    ppr = etree.SubElement(p, _q("pPr"))
    etree.SubElement(ppr, _q("jc")).set(_q("val"), "center")
    for r in runs:
        p.append(r)
    return p


def _parrafos(c: Cartel) -> list:
    letra = LETRA_NOMBRE_CHICA if len(c.nombre) >= LARGO_LETRA_CHICA else LETRA_NOMBRE
    ps = [_parrafo(_run(c.nombre, "Calibri", letra)), _parrafo(_run(c.linea2, "Calibri", LETRA_EAN))]
    narrow = "Arial Narrow"
    if c.formato == "A":
        ps.append(_parrafo(_run(f"Oferta Pagás C/U: {plata(c.regular / 2)}", narrow, LETRA_TEXTO)))
        ps.append(_parrafo(_run("2X1 Pagás: ", narrow, LETRA_TEXTO, subrayado=True),
                           _run(plata(c.regular), "Impact", LETRA_PRECIO)))
    elif c.formato == "B":
        if c.regular is not None:
            ps.append(_parrafo(_run(f"PRECIO REGULAR: {plata(c.regular)}", narrow, LETRA_TEXTO)))
        ps.append(_parrafo(_run("OFERTA: ", narrow, LETRA_TEXTO), _run(plata(c.oferta), "Impact", LETRA_PRECIO)))
    else:
        ps.append(_parrafo(_run("OFERTA: ", narrow, LETRA_TEXTO), _run(c.texto_oferta, "Impact", LETRA_PRECIO)))
    if c.leyenda:
        ps.append(_parrafo(_run(c.leyenda.upper(), narrow, LETRA_LEYENDA)))
    ps.append(_parrafo(_run(f"(DESDE EL {dia_mes(c.desde)} AL {dia_mes(c.hasta)})", "Impact", None, negrita=False)))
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
    tr = t.find("w:tr", NS)
    celdas = tr.findall("w:tc", NS)
    celda = celdas[1]
    for otra in (celdas[0], celdas[2]):
        tr.remove(otra)
    celda.find("w:tcPr/w:tcW", NS).set(_q("w"), str(ANCHO_CARTEL))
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


def generar(carteles: list[Cartel], modelo: Path = MODELO, por_grupo: int = POR_GRUPO) -> bytes:
    """El .docx listo para imprimir: los carteles apilados en una columna, de a 6 por hoja
    (cada hoja sale de la 3nStar como una tira con un solo corte)."""
    if not carteles:
        raise ValueError("No hay carteles para imprimir.")
    with zipfile.ZipFile(modelo) as z:
        raiz = etree.fromstring(z.read("word/document.xml"))
        archivos = [(i, z.read(i.filename)) for i in z.infolist() if not i.filename.endswith("/")]
    cuerpo = raiz.find("w:body", NS)
    modelo_tbl = cuerpo.findall("w:tbl", NS)[1]  # la del Tafirol Duo
    for el in list(cuerpo):
        cuerpo.remove(el)
    tandas = grupos(carteles, por_grupo)
    for i, grupo in enumerate(tandas):
        for c in grupo:  # tablas pegadas: Word las muestra como una sola columna de carteles
            cuerpo.append(_tabla(modelo_tbl, c))
        alto = sum(c.alto() for c in grupo) + HOLGURA_GRUPO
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


# ------------------------------------------------------------ la tanda (lo que se escanea)
LISTO, FALTA_PRECIO, NO_ESTA, VENCIDA, SIN_MODELO = "listo", "falta_precio", "no_esta", "vencida", "sin_modelo"
ICONOS = {LISTO: "✅", FALTA_PRECIO: "⚠️", NO_ESTA: "❓", VENCIDA: "⛔", SIN_MODELO: "🚧"}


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
                return (con_precio or encontradas)[0]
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


def por_linea(lista: list[Oferta]) -> list[Oferta]:
    """Ofertas por línea o marca, sin código de barras (no se escanean: se eligen de una lista)."""
    return [o for o in lista if not o.codigo]


# ------------------------------------------------------------ ver las ofertas agrupadas (opción extra)
A_REVISAR = "🔎 Precios a revisar"
AGRUPAR = ["Tipo de oferta", "Vigencia", "Laboratorio o marca", "Tipo de producto", "Nombre (A-Z)",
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
        if criterio == "Tipo de producto":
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
                  nota=f"Aprobado por Omar el {fila.get('validado_el', '')} (propuso {fila.get('propuso', '')})".strip())


def aprobados(filas: list[dict]) -> list[Oferta]:
    """Los borradores que Edu aprobó. Si hay dos del mismo código, vale el último aprobado."""
    from .ofertas import solo_digitos

    from datetime import datetime

    def cuando(f):
        try:
            return datetime.strptime(str(f.get("validado_el", "")), "%d/%m/%Y %H:%M:%S")
        except ValueError:
            return datetime.min

    ultimos: dict[str, dict] = {}
    for f in sorted(filas, key=cuando):
        if f.get("estado") == "aprobado" and solo_digitos(str(f.get("codigo", ""))):
            ultimos[solo_digitos(str(f["codigo"])).lstrip("0")] = f
    return [oferta_de_borrador(f) for f in ultimos.values()]
