"""Ticket "Pedí por WhatsApp" para entregar al cliente (pedido de Edu, 17/12/2026).

Se imprime en la 3nStar (hoja de 7,8 cm, igual que los carteles de precios): nombre de la farmacia, el texto de
"sin hacer fila", el número de WhatsApp de ventas online y un QR que abre el chat. Versión corta, sin los 4 pasos.
"""

import io

import segno

NUMERO = "3856167711"                 # el del volante de ventas online
NUMERO_VISTO = "385 616-7711"
URL = f"https://wa.me/549{NUMERO}"    # 54 9 = Argentina, celular
WEB = "www.farmacialaesquina.com.ar"
ANCHO_MM, ALTO_MM = 78.0, 109.0
ESPACIO_MM = 5.0  # aire entre un ticket y el siguiente (con línea de puntos para cortar)


def alto_hoja(copias: int) -> float:
    """Todos los tickets van en UNA sola hoja (Edu, 18/12/2026): alto = tickets + espacios."""
    return copias * ALTO_MM + (copias - 1) * ESPACIO_MM + 1


def _matriz() -> list[list[bool]]:
    q = segno.make(URL, error="m", boost_error=False)
    return [[bool(c) for c in fila] for fila in q.matrix]


def _qr_svg() -> str:
    m = _matriz()
    n = len(m)
    celdas = "".join(f'<rect x="{x}" y="{y}" width="1" height="1"/>' for y, f in enumerate(m)
                     for x, v in enumerate(f) if v)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-1 -1 {n + 2} {n + 2}" shape-rendering="crispEdges" '
            f'fill="#000">{celdas}</svg>')


def html(copias: int = 1, imprimir_al_abrir: bool = False) -> str:
    """Los tickets en UNA sola hoja lista para imprimir desde el navegador (mismo método que los carteles), con un
    espacio y una línea de puntos entre uno y otro (Edu, 18/12/2026)."""
    copias = max(1, int(copias))
    script = ("<script>window.addEventListener('load', () => setTimeout(() => window.print(), 300));</script>"
              if imprimir_al_abrir else "")
    uno = f"""<div class="t">
<p class="marca">FARMACIA LA ESQUINA</p>
<p class="g">Retirá tus medicamentos</p>
<p class="gg">SIN HACER FILA</p>
<p class="c">Pedí por WhatsApp y retiralo<br>al instante</p>
<p class="num">{NUMERO_VISTO}</p>
<div class="qr">{_qr_svg()}</div>
<p class="g" style="font-size:3.9mm">Escaneá el QR y escribinos</p>
<div class="pie"><p class="g" style="font-size:3.7mm">Más rápido, más cómodo.</p><p class="web">{WEB}</p></div>
</div>"""
    cuerpo = uno * copias
    return f"""<!doctype html><html lang="es"><head><meta charset="utf-8"><title>Ticket WhatsApp</title><style>
@page {{ size: {ANCHO_MM}mm {alto_hoja(copias)}mm; margin: 0; }}
* {{ box-sizing: border-box; -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
html, body {{ margin: 0; padding: 0; background: #fff; color: #000; font-family: Arial, Helvetica, sans-serif; }}
.t {{ width: {ANCHO_MM}mm; height: {ALTO_MM}mm; padding: 4mm 4mm 0; text-align: center; overflow: hidden; break-inside: avoid; }}
.t + .t {{ margin-top: {ESPACIO_MM}mm; border-top: .3mm dotted #000; height: {ALTO_MM + 0}mm; }}
.t p {{ margin: 0; }}
.marca {{ font-weight: 700; font-size: 5.4mm; padding-bottom: 2mm; border-bottom: .5mm solid #000; margin-bottom: 2.5mm !important; }}
.g {{ font-weight: 700; font-size: 4.6mm; line-height: 1.15; }}
.gg {{ font-weight: 700; font-size: 5.6mm; line-height: 1.15; margin-bottom: 2mm !important; }}
.c {{ font-size: 3.9mm; line-height: 1.15; }}
.num {{ font-weight: 700; font-size: 8.2mm; letter-spacing: .2mm; margin: 1.2mm 0 1.5mm !important; }}
.qr {{ width: 40mm; height: 40mm; margin: 0 auto 1.5mm; }}
.qr svg {{ width: 100%; height: 100%; display: block; }}
.pie {{ border-top: .5mm solid #000; margin-top: 2mm; padding-top: 1.5mm; }}
.web {{ font-size: 3.3mm; }}
@media screen {{ body {{ background: #eee; padding: 8px 0; }} .t {{ background: #fff; margin: 0 auto; }} }}
</style></head><body>{cuerpo}{script}</body></html>"""


def pdf(copias: int = 1) -> bytes:
    """El mismo ticket en PDF (para el celular): todos en una sola hoja."""
    from reportlab.lib.units import mm
    from reportlab.pdfgen import canvas

    salida = io.BytesIO()
    copias = max(1, int(copias))
    alto = alto_hoja(copias) * mm
    h = canvas.Canvas(salida, pagesize=(ANCHO_MM * mm, alto))
    h.setTitle("Ticket WhatsApp")
    for i in range(copias):
        arriba = alto - i * (ALTO_MM + ESPACIO_MM) * mm
        if i:
            h.setDash(1, 2)
            h.setLineWidth(.3)
            h.line(0, arriba + ESPACIO_MM * mm / 2, ANCHO_MM * mm, arriba + ESPACIO_MM * mm / 2)
            h.setDash()
        cx, y = ANCHO_MM * mm / 2, arriba - 4 * mm

        def linea(texto, tam_mm, negrita=True, sepa=1.2):
            nonlocal y
            y -= tam_mm * mm
            h.setFont("Helvetica-Bold" if negrita else "Helvetica", tam_mm * mm * 0.95)
            h.drawCentredString(cx, y + tam_mm * mm * 0.2, texto)
            y -= sepa * mm

        linea("FARMACIA LA ESQUINA", 5.0, sepa=1.2)
        h.setLineWidth(.5 * mm)
        h.line(4 * mm, y, (ANCHO_MM - 4) * mm, y)
        y -= 1.5 * mm
        linea("Retirá tus medicamentos", 4.4, sepa=.6)
        linea("SIN HACER FILA", 5.4, sepa=1.5)
        linea("Pedí por WhatsApp y retiralo", 3.8, False, .3)
        linea("al instante", 3.8, False, 1.2)
        linea(NUMERO_VISTO, 8.0, sepa=1.5)
        m = _matriz()
        n = len(m)
        lado, x0 = 40 * mm, cx - 20 * mm
        paso = lado / (n + 2)
        y -= lado
        for fila, f in enumerate(m):
            for col, v in enumerate(f):
                if v:
                    h.rect(x0 + (col + 1) * paso, y + lado - (fila + 2) * paso, paso + .2, paso + .2, stroke=0, fill=1)
        y -= 1.2 * mm
        linea("Escaneá el QR y escribinos", 3.8, sepa=1.5)
        h.line(4 * mm, y, (ANCHO_MM - 4) * mm, y)
        y -= 1.2 * mm
        linea("Más rápido, más cómodo.", 3.6, sepa=.4)
        linea(WEB, 3.2, False)
    h.showPage()
    h.save()
    return salida.getvalue()
