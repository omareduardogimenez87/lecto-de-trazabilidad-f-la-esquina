"""Ticket "Pedí por WhatsApp" para entregar al cliente (pedido de Edu, 17/12/2026).

Se imprime en la 3nStar (hoja de 7,8 cm, igual que los carteles de precios): nombre de la farmacia, el texto de
"sin hacer fila", el número de WhatsApp de ventas online y un QR que abre el chat. Versión corta, sin los 4 pasos.
"""

import io
from urllib.parse import quote

import segno

NUMERO = "3856167711"                 # el del volante de ventas online
NUMERO_VISTO = "385 616-7711"
URL = f"https://wa.me/549{NUMERO}"    # 54 9 = Argentina, celular
# WhatsApp donde se mandan las recetas a la sucursal MITRE para que las impriman (Edu, 21/12/2026)
NUMERO_RECETAS = "3854750195"
NUMERO_RECETAS_VISTO = "385 475-0195"
MENSAJE_RECETAS = "Hola, te adjunto recetas para imprimir"  # sale escrito solo al escanear el QR (Edu, 21/12/2026)
URL_RECETAS = f"https://wa.me/549{NUMERO_RECETAS}?text={quote(MENSAJE_RECETAS)}"
WEB = "www.farmacialaesquina.com.ar"
ANCHO_MM, ALTO_MM = 78.0, 90.0   # cada ticket es una hoja: la 3nStar corta al final de cada una, como el turnero
QR_MM = 34.0


def alto_hoja(copias: int = 1) -> float:
    """Alto de cada hoja (Edu, 18/12/2026: que corte cada ticket por separado, como los del turno). Nunca más baja que
    ancha: si no, el navegador la toma apaisada y sale girada."""
    return ALTO_MM


def _matriz(url: str = URL) -> list[list[bool]]:
    q = segno.make(url, error="m", boost_error=False)
    return [[bool(c) for c in fila] for fila in q.matrix]


def _qr_svg(url: str = URL) -> str:
    m = _matriz(url)
    n = len(m)
    celdas = "".join(f'<rect x="{x}" y="{y}" width="1" height="1"/>' for y, f in enumerate(m)
                     for x, v in enumerate(f) if v)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-1 -1 {n + 2} {n + 2}" shape-rendering="crispEdges" '
            f'fill="#000">{celdas}</svg>')


def html(copias: int = 1, imprimir_al_abrir: bool = False, recetas: bool = False) -> str:
    """Los tickets para imprimir desde el navegador en la 3nStar (mismo método que los carteles): UNA HOJA POR TICKET,
    así la impresora corta cada uno por separado como el turnero. Arial negrita a todo el ancho (Edu, 18/12/2026: la
    primera versión salió angosta y borrosa)."""
    copias = max(1, int(copias))
    script = ("<script>window.addEventListener('load', () => setTimeout(() => window.print(), 300));</script>"
              if imprimir_al_abrir else "")
    if recetas:  # el ticket del WhatsApp de recetas de la sucursal MITRE
        l1, l2, a = "Mandá tu receta", "POR WHATSAPP", "A la sucursal MITRE: la preparamos<br>para que la retires"
        numero, url = NUMERO_RECETAS_VISTO, URL_RECETAS
    else:
        l1, l2, a = "Retirá tus medicamentos", "SIN HACER FILA", "Pedí por WhatsApp y retiralo<br>al instante"
        numero, url = NUMERO_VISTO, URL
    uno = f"""<div class="t">
<p class="marca">FARMACIA LA ESQUINA</p>
<p class="l1">{l1}</p>
<p class="l2">{l2}</p>
<p class="a">{a}</p>
<p class="num">{numero}</p>
<div class="qr">{_qr_svg(url)}</div>
<p class="b">Escaneá el QR y escribinos</p>
<p class="web">{WEB}</p>
</div>"""
    return f"""<!doctype html><html lang="es"><head><meta charset="utf-8"><title>Ticket WhatsApp</title><style>
@page {{ size: {ANCHO_MM}mm {ALTO_MM}mm; margin: 0; }}
* {{ box-sizing: border-box; -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
html, body {{ margin: 0; padding: 0; background: #fff; color: #000; font-family: Arial, Helvetica, sans-serif; font-weight: 700; }}
.t {{ width: {ANCHO_MM}mm; height: {ALTO_MM}mm; padding: 2mm 2mm 0; text-align: center; overflow: hidden; break-after: page; }}
.t:last-child {{ break-after: auto; }}
.t p {{ margin: 0; }}
.marca {{ font-size: 6mm; line-height: 1.1; padding-bottom: 1mm; border-bottom: .5mm solid #000; margin-bottom: 1.2mm !important; }}
.l1 {{ font-size: 5.1mm; line-height: 1.12; }}
.l2 {{ font-size: 6.4mm; line-height: 1.12; margin-bottom: 1mm !important; }}
.a {{ font-size: 4.3mm; line-height: 1.12; }}
.num {{ font-size: 7.4mm; line-height: 1.15; margin: .5mm 0 1mm !important; white-space: nowrap; }}
.qr {{ width: {QR_MM}mm; height: {QR_MM}mm; margin: 0 auto 1mm; }}
.qr svg {{ width: 100%; height: 100%; display: block; }}
.b {{ font-size: 4.3mm; line-height: 1.12; }}
.web {{ font-size: 3.9mm; line-height: 1.2; margin-top: .6mm !important; }}
@media screen {{ body {{ background: #eee; padding: 8px 0; }} .t {{ background: #fff; margin: 0 auto 8px; }} }}
</style></head><body><!--UNO-->{uno}<!--/UNO-->{uno * (copias - 1)}{script}</body></html>"""


def pdf(copias: int = 1) -> bytes:
    """El mismo ticket en PDF (para el celular): una hoja por ticket."""
    from reportlab.lib.units import mm
    from reportlab.pdfgen import canvas

    salida = io.BytesIO()
    alto = ALTO_MM * mm
    h = canvas.Canvas(salida, pagesize=(ANCHO_MM * mm, alto))
    h.setTitle("Ticket WhatsApp")
    m = _matriz()
    n = len(m)
    cx = ANCHO_MM * mm / 2
    for _ in range(max(1, int(copias))):
        y = alto - 2 * mm

        def linea(t, tam_mm, sepa=0.0):
            nonlocal y
            y -= tam_mm * 1.1 * mm
            h.setFont("Helvetica-Bold", tam_mm * mm * 0.97)
            h.drawCentredString(cx, y + tam_mm * 0.22 * mm, t)
            y -= sepa * mm

        linea("FARMACIA LA ESQUINA", 6.0, .5)
        h.setLineWidth(.5 * mm)
        h.line(2 * mm, y, (ANCHO_MM - 2) * mm, y)
        y -= 1.2 * mm
        linea("Retirá tus medicamentos", 5.1)
        linea("SIN HACER FILA", 6.4, 1.0)
        linea("Pedí por WhatsApp y retiralo", 4.3)
        linea("al instante", 4.3, 1.0)
        linea(NUMERO_VISTO, 7.4, 1.0)
        lado = QR_MM * mm
        paso = lado / (n + 2)
        x0 = cx - lado / 2
        y -= lado
        for fila, f in enumerate(m):
            for col, v in enumerate(f):
                if v:
                    h.rect(x0 + (col + 1) * paso, y + lado - (fila + 2) * paso, paso + .15, paso + .15,
                           stroke=0, fill=1)
        y -= 1 * mm
        linea("Escaneá el QR y escribinos", 4.3, .6)
        linea(WEB, 3.9)
        h.showPage()
    h.save()
    return salida.getvalue()
