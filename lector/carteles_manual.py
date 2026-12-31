"""Carteles de precio según el "Manual de carteles de precio" de Comercial (31/12/2026, oficial para todas las sucursales).

Pedido de Edu: seguir el manual al pie de la letra; donde choca con una regla anterior (precio tachado, "N%DTO", letra
Arial con aire, texto del 2x1, vigencia "hasta el"), gana el manual.

Cada pieza se dibuja con medidas reales en milímetros (una lista de rectángulos, líneas y textos) y se pasa a:
- HTML con SVG en mm (se imprime al 100 %, sin "ajustar a la página"), para la térmica y el A4;
- PDF con reportlab, con las mismas medidas.

Piezas (todas del manual):
- Cartel de estante, cajón y gancho: 6 x 3,2 cm, blanco y negro, borde fino.
- Saliente rojo con el % ("-40% DESCUENTO"): va pegado arriba del cartel de las ofertas con %.
- Cartel amarillo "2x1 OFERTA": arriba del cartel de los 2x1.
- Isla (bochas): hoja de 17,5 x 10 cm con toda la información (% / 2x1 / precio fijo / regular).
- Puntera con precio fijo: hoja A4 horizontal con el precio, recortada a 28,5 x 17,5 cm.
No se arman: marco verde "mi esquina", flechas verdes de oferta, cartel "siempre de tu lado" (los manda Comercial).
"""
from __future__ import annotations

import base64
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

ARCHIVO_ANTON = Path(__file__).resolve().parent.parent / "imagenes" / "fuentes" / "Anton-Regular.ttf"

ROJO, AMARILLO, VERDE, VIOLETA = "#D3212D", "#FFE600", "#B6C920", "#5B2A6E"
MM_POR_PT = 25.4 / 72

# Medidas del manual (mm)
CARTEL = (60.0, 32.0)
CABECERA = (60.0, 24.0)  # saliente rojo / cartel amarillo pegado arriba del cartel
ISLA = (175.0, 100.0)
PUNTERA = (285.0, 175.0)
A4 = (210.0, 297.0)
A4_APAISADO = (297.0, 210.0)
ANCHO_TERMICA = 78.0  # hoja de la 3nStar (como hasta ahora)


# ------------------------------------------------------------------ medidas de texto
_FUENTES_PDF = {"b": "Helvetica-Bold", "n": "Helvetica", "a": "AntonM"}
_registrada = [False]


def _registrar() -> None:
    if not _registrada[0]:
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont

        pdfmetrics.registerFont(TTFont("AntonM", str(ARCHIVO_ANTON)))
        _registrada[0] = True


def ancho(texto: str, fuente: str, pt: float) -> float:
    """Ancho en mm de un texto."""
    from reportlab.pdfbase.pdfmetrics import stringWidth

    _registrar()
    return stringWidth(texto, _FUENTES_PDF[fuente], pt) * MM_POR_PT


def _ajustar(texto: str, fuente: str, pt: float, maximo: float, minimo: float = 4.5) -> float:
    """El tamaño más grande (hasta `pt`) con el que el texto entra en `maximo` mm."""
    while pt > minimo and ancho(texto, fuente, pt) > maximo:
        pt -= 0.25
    return pt


# ------------------------------------------------------------------ plata
def partir(valor: float) -> tuple[str, str]:
    """(entero con puntos, centavos) de un precio: 7199.94 -> ("7.199", "94"). Siempre con centavos."""
    d = Decimal(repr(round(float(valor), 6))).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    entero, cent = f"{d:.2f}".split(".")
    return f"{int(entero):,}".replace(",", "."), cent


def plata(valor: float) -> str:
    entero, cent = partir(valor)
    return f"${entero},{cent}"


def mitad(valor: float) -> float:
    """Precio de cada unidad en un 2x1 (la mitad, al centavo)."""
    return float((Decimal(repr(round(float(valor), 6))) / 2).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


# ------------------------------------------------------------------ piezas
class Pieza:
    """Algo para imprimir, con medidas reales en mm. `items`: ("r", x, y, w, h, relleno, borde, grosor, punteado, radio_arriba),
    ("l", x1, y1, x2, y2, grosor, punteado) y ("t", x, y, texto, fuente, pt, color, alineación) (y = línea base)."""

    def __init__(self, ancho_mm: float, alto_mm: float):
        self.w, self.h, self.items = ancho_mm, alto_mm, []

    def rect(self, x, y, w, h, relleno="#fff", borde=None, grosor=0.3, punteado=False, radio=0.0):
        self.items.append(("r", x, y, w, h, relleno, borde, grosor, punteado, radio))

    def linea(self, x1, y1, x2, y2, grosor=0.3, punteado=False):
        self.items.append(("l", x1, y1, x2, y2, grosor, punteado))

    def texto(self, x, y, texto, fuente="b", pt=10.0, color="#000", alin="c"):
        if texto:
            self.items.append(("t", x, y, texto, fuente, pt, color, alin))

    def corridas(self, cx: float, y: float, partes: list, maximo: float) -> None:
        """Varios textos seguidos y centrados en cx. partes: (texto, fuente, pt, subida_mm). Si no entran, se achican juntos."""
        total = sum(ancho(t, f, p) for t, f, p, _ in partes)
        k = min(1.0, maximo / total) if total else 1.0
        x = cx - total * k / 2
        for t, f, p, sube in partes:
            self.texto(x, y - sube * k, t, f, p * k, "#000", "i")
            x += ancho(t, f, p) * k

    def pegar(self, otra: "Pieza", dx: float, dy: float) -> None:
        for it in otra.items:
            if it[0] == "r":
                self.items.append(("r", it[1] + dx, it[2] + dy, *it[3:]))
            elif it[0] == "l":
                self.items.append(("l", it[1] + dx, it[2] + dy, it[3] + dx, it[4] + dy, *it[5:]))
            else:
                self.items.append(("t", it[1] + dx, it[2] + dy, *it[3:]))


def _fechas(c) -> str:
    d = lambda f: f.strftime("%d-%m")
    return f"(DESDE EL {d(c.desde)} AL {d(c.hasta)})"


def _tinta(color: bool, c_color: str, c_bn: str) -> str:
    return c_color if color else c_bn


# ------------------------------------------------------------------ cartel de estante (6 x 3,2 cm)
ALTO_NUMERO = 0.73  # alto de los números de la letra Anton, en veces el tamaño


def _precio_grande(p: Pieza, cx, y_base, entero, cent, pt, maximo, antes=None, despues=None) -> None:
    """"$ 7.199 94": el $ y los centavos van chicos, arriba y alineados con el borde de arriba de los números."""
    chico = pt * 0.48
    sube = ALTO_NUMERO * (pt - chico) * MM_POR_PT
    partes = []
    if antes:
        partes.append((antes, "b", pt * 0.34, 0))
    partes += [("$", "a", chico, sube), (entero, "a", pt, 0), (cent, "a", chico, sube)]
    if despues:
        partes.append((despues, "b", pt * 0.34, 0))
    p.corridas(cx, y_base, partes, maximo)


def pieza_cartel(c, color: bool = True) -> Pieza:
    """Cartel blanco de 6 x 3,2 cm: nombre, código, "SIN MI ESQUINA: $…", precio de oferta con centavos y fechas."""
    w, h = CARTEL
    p = Pieza(w, h)
    p.rect(0, 0, w, h, "#fff", "#000", 0.3)
    nombre = c.nombre.upper()
    p.texto(w / 2, 5.4, nombre, "b", _ajustar(nombre, "b", 9.5, 56))
    linea2 = (c.linea2 or "").upper()
    p.texto(w / 2, 9.0, linea2, "n", _ajustar(linea2, "n", 5.5, 56, 4))
    sin = f"SIN MI ESQUINA: {plata(c.regular)}"
    p.texto(w / 2, 13.4, sin, "n", _ajustar(sin, "n", 7.5, 56, 5))
    if c.formato == "A":  # 2x1: el precio grande es el de cada unidad llevando dos
        entero, cent = partir(mitad(c.regular))
        _precio_grande(p, w / 2, 24.0, entero, cent, 25, 56, antes="LLEVA 2 X ", despues=" c/u")
    else:
        entero, cent = partir(c.oferta)
        _precio_grande(p, w / 2, 24.0, entero, cent, 25, 56)
    fechas = _fechas(c)
    p.texto(w / 2, 29.6, fechas, "b", _ajustar(fechas, "b", 6, 56, 4.5))
    return p


def pieza_cabecera(c, color: bool = True) -> Pieza | None:
    """Saliente rojo con el % (ofertas con %) o cartel amarillo "2x1 OFERTA" (2x1), pegado arriba del cartel."""
    w, h = CABECERA
    tipo = c.tipo_manual()
    if tipo not in ("pct", "2x1"):
        return None
    p = Pieza(w, h)
    if tipo == "pct":
        p.rect(0, 0, w, h, _tinta(color, ROJO, "#000"), "#000", 0.3, radio=3.5)
        p.texto(w / 2, 13.5, f"-{round(c.descuento * 100):g}%", "b", 36, "#fff")
        p.texto(w / 2, 19.5, "DESCUENTO", "b", 8, "#fff")
    else:
        p.rect(0, 0, w, h, _tinta(color, AMARILLO, "#fff"), "#000", 0.3, radio=3.5)
        p.texto(w / 2, 14.5, "2x1", "a", 40, _tinta(color, ROJO, "#000"))
        p.texto(w / 2, 20.5, "OFERTA", "b", 8, _tinta(color, ROJO, "#000"))
    return p


def pieza_estante(c, color: bool = True) -> Pieza:
    """El cartel con su saliente (% o 2x1) pegado arriba, como en el manual."""
    cab = pieza_cabecera(c, color)
    cartel = pieza_cartel(c, color)
    if cab is None:
        return cartel
    p = Pieza(CARTEL[0], cab.h + CARTEL[1])
    p.pegar(cab, 0, 0)
    p.pegar(cartel, 0, cab.h)
    return p


# ------------------------------------------------------------------ hojas grandes: isla y puntera
def _franja_beneficio(p: Pieza, W, y, alto, color, pt) -> None:
    p.rect(0, y, W, alto, _tinta(color, VERDE, "#fff"), "#000", 0.3)
    p.texto(W / 2, y + alto * 0.72, "BENEFICIO EXCLUSIVO MI ESQUINA", "b", pt, _tinta(color, VIOLETA, "#000"))


def pieza_hoja(c, ancho_mm: float, alto_mm: float, color: bool = True) -> Pieza:
    """Hoja con toda la información (isla de 17,5 x 10 cm; la puntera con precio fijo es la misma hoja más grande)."""
    W, H = ancho_mm, alto_mm
    Y = lambda v: v * H / 100
    P = lambda pt: pt * W / 175
    p = Pieza(W, H)
    p.rect(0, 0, W, H, "#fff", "#000", 0.3)
    nombre = c.nombre.upper()
    tipo = c.tipo_manual()
    if tipo == "regular":
        p.texto(W / 2, Y(22), nombre, "b", _ajustar(nombre, "b", P(30), W * 0.92, 8))
        entero, cent = partir(c.regular)
        _precio_grande(p, W / 2, Y(78), entero, cent, P(130), W * 0.9)
        return p
    fechas = _fechas(c)
    sin = f"SIN MI ESQUINA: {plata(c.regular)}"
    if tipo in ("pct", "2x1"):
        p.texto(W / 2, Y(12), nombre, "b", _ajustar(nombre, "b", P(30), W * 0.92, 8))
        if tipo == "pct":
            p.rect(0, Y(17), W, Y(38), _tinta(color, ROJO, "#000"))
            p.texto(W / 2, Y(49), f"-{round(c.descuento * 100):g}%", "a", P(88), "#fff")
        else:
            p.rect(0, Y(17), W, Y(38), _tinta(color, AMARILLO, "#fff"), "#000", 0.3)
            p.texto(W / 2, Y(49), "2x1", "a", P(88), _tinta(color, ROJO, "#000"))
        p.texto(W * 0.3, Y(65), "SIN MI ESQUINA", "n", P(12), "#000", "c")
        p.texto(W * 0.3, Y(72), plata(c.regular), "b", P(14), "#000", "c")
        if tipo == "pct":
            entero, cent = partir(c.oferta)
            _precio_grande(p, W * 0.66, Y(77), entero, cent, P(58), W * 0.58)
        else:
            entero, cent = partir(mitad(c.regular))
            _precio_grande(p, W * 0.66, Y(77), entero, cent, P(52), W * 0.58, antes="LLEVA 2 X ", despues=" c/u")
        p.texto(W / 2, Y(87), fechas, "b", P(8.5))
    else:  # precio fijo
        p.texto(W / 2, Y(11), nombre, "b", _ajustar(nombre, "b", P(30), W * 0.92, 8))
        p.rect(0, Y(15), W, Y(13), _tinta(color, ROJO, "#000"))
        p.texto(W / 2, Y(25), "OFERTA", "b", P(18), "#fff")
        entero, cent = partir(c.oferta)
        _precio_grande(p, W / 2, Y(66), entero, cent, P(95), W * 0.9)
        p.texto(W / 2, Y(80), sin, "b", _ajustar(sin, "b", P(16), W * 0.8, 6))
        p.texto(W / 2, Y(87.5), fechas, "b", P(8.5))
    _franja_beneficio(p, W, Y(92), Y(8), color, P(11))
    return p


def pieza_isla(c, color: bool = True) -> Pieza:
    return pieza_hoja(c, *ISLA, color)


def pieza_puntera(c, color: bool = True) -> Pieza:
    return pieza_hoja(c, *PUNTERA, color)


# ------------------------------------------------------------------ páginas
Pagina = tuple  # (ancho_mm, alto_mm, [(x, y, Pieza)])


def _ordenar(carteles: list) -> list:
    """Agrupado por rubro y nombre, como hasta ahora (Edu, 30/12/2026)."""
    return sorted(carteles, key=lambda c: (c.rubro in ("", "Otros", "Otras marcas"), c.rubro.lower(),
                                           c.marca.lower() if c.rubro == "Otras marcas" else "", c.nombre.lower()))


def paginas_termica(carteles: list, por_hoja: int = 6) -> list[Pagina]:
    """La 3nStar: hoja de 7,8 cm de ancho y, cada 6 carteles, una hoja nueva (un corte). Todo en blanco y negro."""
    paginas = []
    for i in range(0, len(carteles), por_hoja):
        piezas, y = [], 1.0
        for c in carteles[i:i + por_hoja]:
            p = pieza_estante(c, color=False)
            piezas.append(((ANCHO_TERMICA - p.w) / 2, y, p))
            y += p.h + 3.0  # 3 mm entre un cartel y el siguiente, para cortar
        paginas.append((ANCHO_TERMICA, max(y, ANCHO_TERMICA + 2), piezas))  # nunca apaisada: sale girada
    return paginas


def paginas_a4(carteles: list, columnas: int = 3, color: bool = True) -> list[Pagina]:
    """A4 vertical: carteles de 6 cm de a 3 por renglón, con línea de puntos para cortar y una franja con el rubro."""
    columnas = max(1, min(3, columnas))
    margen, sep, franja_h = 10.0, 3.0, 6.0
    paginas, piezas, y = [], [], margen
    fila, x, rubro = [], 0, None
    alto_util = A4[1] - margen

    def cerrar_fila():
        nonlocal y, fila
        if fila:
            y += max(p.h for _, p in fila) + sep
        fila = []

    def nueva():
        nonlocal piezas, y, rubro
        if piezas:
            paginas.append((A4[0], A4[1], piezas))
        piezas, y = [], margen

    ancho_fila = columnas * CARTEL[0] + (columnas - 1) * sep
    x0 = (A4[0] - ancho_fila) / 2
    for c in carteles:
        nombre_rubro = c.rubro or "Otros"
        if nombre_rubro != rubro and len(carteles) > 1:
            cerrar_fila()
            if y + franja_h + 32 > alto_util:
                nueva()
            f = Pieza(ancho_fila, franja_h)
            f.rect(0, 0, ancho_fila, franja_h, "#fff", "#000", 0.3, punteado=True)
            f.texto(ancho_fila / 2, franja_h * 0.7, nombre_rubro.upper(), "b", 9)
            piezas.append((x0, y, f))
            y += franja_h + sep
            rubro = nombre_rubro
        p = pieza_estante(c, color)
        if len(fila) == columnas:
            cerrar_fila()
        alto_fila = max([q.h for _, q in fila] + [p.h])
        if not fila and y + p.h > alto_util:
            nueva()
        elif fila and y + alto_fila > alto_util:
            # no entra la fila entera con este: se pasa a otra hoja desde acá
            cerrar_fila()
            nueva()
        px = x0 + len(fila) * (CARTEL[0] + sep)
        fila.append((px, p))
        piezas.append((px, y, p))
    cerrar_fila()
    if piezas:
        paginas.append((A4[0], A4[1], piezas))
    return paginas


def paginas_isla(carteles: list, color: bool = True) -> list[Pagina]:
    """A4 vertical con 2 hojas de isla (17,5 x 10 cm) cada una."""
    paginas = []
    for i in range(0, len(carteles), 2):
        piezas, y = [], 15.0
        for c in carteles[i:i + 2]:
            piezas.append(((A4[0] - ISLA[0]) / 2, y, pieza_isla(c, color)))
            y += ISLA[1] + 12.0
        paginas.append((A4[0], A4[1], piezas))
    return paginas


def paginas_puntera(carteles: list, color: bool = True) -> list[Pagina]:
    """A4 horizontal, una hoja por oferta de precio fijo, recortada a 28,5 x 17,5 cm."""
    return [(A4_APAISADO[0], A4_APAISADO[1],
             [((A4_APAISADO[0] - PUNTERA[0]) / 2, (A4_APAISADO[1] - PUNTERA[1]) / 2, pieza_puntera(c, color))])
            for c in carteles]


# ------------------------------------------------------------------ salida: HTML (SVG en mm)
def _esc(t: str) -> str:
    from html import escape
    return escape(t, quote=True)


_FAMILIA_SVG = {"b": ("Arial, 'Liberation Sans', Helvetica, sans-serif", "700"),
                "n": ("Arial, 'Liberation Sans', Helvetica, sans-serif", "400"),
                "a": ("'AntonM', Anton, Impact, sans-serif", "400")}


def _svg(pagina: Pagina) -> str:
    W, H, piezas = pagina
    partes = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:g}mm" height="{H:g}mm" viewBox="0 0 {W:g} {H:g}">']
    for x0, y0, pieza in piezas:
        for it in pieza.items:
            if it[0] == "r":
                _, x, y, w, h, relleno, borde, grosor, punteado, radio = it
                attrs = f'fill="{relleno}"' + (f' stroke="{borde}" stroke-width="{grosor}"' if borde else "")
                if punteado:
                    attrs += ' stroke-dasharray="1.2 0.8"'
                x, y = x + x0, y + y0
                if radio:  # solo los de arriba redondeados
                    r = radio
                    d = (f"M{x:.2f},{y + h:.2f} L{x:.2f},{y + r:.2f} Q{x:.2f},{y:.2f} {x + r:.2f},{y:.2f} "
                         f"L{x + w - r:.2f},{y:.2f} Q{x + w:.2f},{y:.2f} {x + w:.2f},{y + r:.2f} L{x + w:.2f},{y + h:.2f} Z")
                    partes.append(f'<path d="{d}" {attrs}/>')
                else:
                    partes.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" {attrs}/>')
            elif it[0] == "l":
                _, x1, y1, x2, y2, grosor, punteado = it
                partes.append(f'<line x1="{x1 + x0:.2f}" y1="{y1 + y0:.2f}" x2="{x2 + x0:.2f}" y2="{y2 + y0:.2f}" '
                              f'stroke="#000" stroke-width="{grosor}"' + (' stroke-dasharray="1.2 0.8"' if punteado else "") + "/>")
            else:
                _, x, y, texto, fuente, pt, color, alin = it
                familia, peso = _FAMILIA_SVG[fuente]
                ancla = {"c": "middle", "i": "start", "d": "end"}[alin]
                partes.append(f'<text x="{x + x0:.2f}" y="{y + y0:.2f}" text-anchor="{ancla}" fill="{color}" '
                              f'font-family="{familia}" font-weight="{peso}" font-size="{pt * MM_POR_PT:.3f}" '
                              f'xml:space="preserve">{_esc(texto)}</text>')
    partes.append("</svg>")
    return "".join(partes)


def html(paginas: list[Pagina], titulo: str = "Carteles", imprimir_al_abrir: bool = False) -> str:
    """Página lista para imprimir al 100 % (cada hoja es un SVG con medidas reales en mm)."""
    fuente64 = base64.b64encode(ARCHIVO_ANTON.read_bytes()).decode()
    reglas, hojas = [], []
    for i, pagina in enumerate(paginas):
        reglas.append(f"@page p{i} {{ size: {pagina[0]:g}mm {pagina[1]:g}mm; margin: 0; }}")
        hojas.append(f'<section class="hoja" style="page: p{i}; width: {pagina[0]:g}mm; height: {pagina[1]:g}mm">{_svg(pagina)}</section>')
    imprimir = ("<script>window.addEventListener('load', () => setTimeout(() => window.print(), 300));</script>"
                if imprimir_al_abrir else "")
    return (f'<!doctype html><html lang="es"><head><meta charset="utf-8"><title>{_esc(titulo)}</title><style>'
            f"@font-face {{ font-family: 'AntonM'; src: url(data:font/ttf;base64,{fuente64}) format('truetype'); }}\n"
            + "\n".join(reglas) +
            "\n* { box-sizing: border-box; -webkit-print-color-adjust: exact; print-color-adjust: exact; }"
            "\nhtml, body { margin: 0; padding: 0; background: #fff; }"
            "\n.hoja { margin: 0 auto; break-after: page; overflow: hidden; }"
            "\n.hoja:last-child { break-after: auto; }"
            "\n.hoja svg { display: block; }"
            "\n@media screen { body { background: #eee; padding: 8px 0; } .hoja { background: #fff; margin-bottom: 8px; } }"
            f"</style></head><body>{''.join(hojas)}{imprimir}</body></html>")


# ------------------------------------------------------------------ salida: PDF
def _color_pdf(c: str):
    from reportlab.lib.colors import HexColor
    return HexColor(c)


def pdf(paginas: list[Pagina], titulo: str = "Carteles") -> bytes:
    import io

    from reportlab.lib.units import mm
    from reportlab.pdfgen import canvas

    _registrar()
    salida = io.BytesIO()
    hoja = canvas.Canvas(salida)
    hoja.setTitle(titulo)
    for W, H, piezas in paginas:
        hoja.setPageSize((W * mm, H * mm))
        for x0, y0, pieza in piezas:
            for it in pieza.items:
                if it[0] == "r":
                    _, x, y, w, h, relleno, borde, grosor, punteado, radio = it
                    x, y = x + x0, y + y0
                    hoja.setFillColor(_color_pdf(relleno))
                    hoja.setLineWidth(grosor * mm)
                    hoja.setDash(*( (1.2 * mm, 0.8 * mm) if punteado else () ))
                    if borde:
                        hoja.setStrokeColor(_color_pdf(borde))
                    if radio:
                        p = hoja.beginPath()
                        r = radio * mm
                        X, Yb, Yt = x * mm, (H - y - h) * mm, (H - y) * mm
                        p.moveTo(X, Yb)
                        p.lineTo(X, Yt - r)
                        p.curveTo(X, Yt - r / 2, X + r / 2, Yt, X + r, Yt)
                        p.lineTo(X + w * mm - r, Yt)
                        p.curveTo(X + w * mm - r / 2, Yt, X + w * mm, Yt - r / 2, X + w * mm, Yt - r)
                        p.lineTo(X + w * mm, Yb)
                        p.close()
                        hoja.drawPath(p, stroke=1 if borde else 0, fill=1)
                    else:
                        hoja.rect(x * mm, (H - y - h) * mm, w * mm, h * mm, stroke=1 if borde else 0, fill=1)
                    hoja.setDash(*())
                elif it[0] == "l":
                    _, x1, y1, x2, y2, grosor, punteado = it
                    hoja.setStrokeColor(_color_pdf("#000"))
                    hoja.setLineWidth(grosor * mm)
                    hoja.setDash(*((1.2 * mm, 0.8 * mm) if punteado else ()))
                    hoja.line((x1 + x0) * mm, (H - y1 - y0) * mm, (x2 + x0) * mm, (H - y2 - y0) * mm)
                    hoja.setDash(*())
                else:
                    _, x, y, texto, fuente, pt, color, alin = it
                    hoja.setFillColor(_color_pdf(color))
                    hoja.setFont(_FUENTES_PDF[fuente], pt)
                    px, py = (x + x0) * mm, (H - y - y0) * mm
                    if alin == "c":
                        hoja.drawCentredString(px, py, texto)
                    elif alin == "d":
                        hoja.drawRightString(px, py, texto)
                    else:
                        hoja.drawString(px, py, texto)
        hoja.showPage()
    hoja.save()
    return salida.getvalue()


def aviso_html(titulo: str, motivos: list[str]) -> str:
    """Página que se muestra cuando ningún cartel se puede imprimir con el manual."""
    lista = "".join(f"<li>{_esc(m)}</li>" for m in motivos)
    return (f'<!doctype html><html lang="es"><head><meta charset="utf-8"><title>{_esc(titulo)}</title></head>'
            f'<body style="font-family:Arial;padding:12px"><h3>{_esc(titulo)}</h3><ul>{lista}</ul></body></html>')
