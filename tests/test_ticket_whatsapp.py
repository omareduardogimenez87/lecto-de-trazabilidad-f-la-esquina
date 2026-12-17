"""Ticket de WhatsApp para el cliente (Edu, 17/12/2026)."""

from lector import ticket_whatsapp as t


def test_html_trae_numero_qr_y_una_hoja_por_ticket():
    h = t.html(10)
    assert h.count('<div class="t">') == 10
    assert "385 616-7711" in h and "SIN HACER FILA" in h and "<svg" in h


def test_qr_apunta_al_whatsapp():
    import segno
    assert t.URL == "https://wa.me/5493856167711"
    assert segno.make(t.URL).designator  # se puede armar


def test_pdf_una_pagina_por_ticket():
    pdf = t.pdf(4)
    assert pdf.startswith(b"%PDF") and pdf.count(b"/Type /Page\n") + pdf.count(b"/Type /Page ") >= 4
