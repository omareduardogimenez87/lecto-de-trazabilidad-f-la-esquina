"""Cartel con QR para pegar en el salón (pedido de Edu, 24/12/2026): abre la encuesta de estrellas en el celular del cliente.
Un QR por punto del salón (?opinion&punto=Mostrador) para saber dónde opinó la gente."""
import io
from urllib.parse import quote

import segno

import links_propios


def url(punto: str = "") -> str:
    punto = " ".join(str(punto or "").split())[:40]
    return links_propios.LINK_OPINION + (f"&punto={quote(punto)}" if punto else "")


def pdf(puntos: list[str]) -> bytes:
    """Una hoja A4 por punto, con el QR grande."""
    from reportlab.lib.units import mm
    from reportlab.pdfgen import canvas

    salida = io.BytesIO()
    w, h = 210 * mm, 297 * mm
    c = canvas.Canvas(salida, pagesize=(w, h))
    c.setTitle("QR experiencia de clientes")
    for punto in puntos or [""]:
        m = [[bool(v) for v in f] for f in segno.make(url(punto), error="m", boost_error=False).matrix]
        n = len(m)
        c.setFillColorRGB(0.18, 0.42, 0.31)
        c.setFont("Helvetica-Bold", 30)
        c.drawCentredString(w / 2, h - 35 * mm, "FARMACIA LA ESQUINA")
        c.setFont("Helvetica", 16)
        c.drawCentredString(w / 2, h - 44 * mm, "Sucursal MITRE")
        c.setFillColorRGB(0, 0, 0)
        c.setFont("Helvetica-Bold", 36)
        c.drawCentredString(w / 2, h - 75 * mm, "¿Cómo fue tu experiencia?")
        c.setFont("Helvetica", 20)
        c.drawCentredString(w / 2, h - 88 * mm, "Escaneá el código con tu celular y contanos")
        lado = 120 * mm
        cel = lado / (n + 2)
        x0, y0 = (w - lado) / 2, h - 100 * mm - lado
        for y, fila in enumerate(m):
            for x, v in enumerate(fila):
                if v:
                    c.rect(x0 + (x + 1) * cel, y0 + lado - (y + 2) * cel, cel + .2, cel + .2, stroke=0, fill=1)
        c.setFont("Helvetica-Bold", 22)
        c.drawCentredString(w / 2, y0 - 18 * mm, "Tocá de 1 a 5 estrellas")
        c.setFont("Helvetica", 18)
        c.drawCentredString(w / 2, y0 - 30 * mm, "¡Gracias por ayudarnos a mejorar!")
        if punto:
            c.setFont("Helvetica", 11)
            c.setFillColorRGB(.5, .5, .5)
            c.drawCentredString(w / 2, 15 * mm, f"Punto: {punto}")
        c.showPage()
    c.save()
    return salida.getvalue()
