"""Ticket de WhatsApp para el cliente (Edu, 17/12/2026)."""

from lector import ticket_whatsapp as t


def test_html_trae_numero_qr_y_una_hoja_por_ticket():
    h = t.html(5)
    assert h.count('<div class="t">') == 5
    assert "385 616-7711" in h and "SIN HACER FILA" in h and "<svg" in h


def test_qr_apunta_al_whatsapp():
    import segno
    assert t.URL == "https://wa.me/5493856167711"
    assert segno.make(t.URL).designator  # se puede armar


def test_pdf_valido():
    pdf = t.pdf(4)
    assert pdf.startswith(b"%PDF")


def test_una_hoja_por_ticket_para_que_corte():
    pdf = t.pdf(5)
    assert pdf.count(b"/Type /Page\n") + pdf.count(b"/Type /Page ") == 5
    assert t.ALTO_MM >= t.ANCHO_MM  # nunca apaisada


def test_ticket_de_recetas_trae_su_numero_y_qr():
    assert t.URL_RECETAS == "https://wa.me/5493854750195?text=Hola%2C%20te%20adjunto%20recetas%20para%20imprimir"
    h = t.html(1, recetas=True)
    assert "385 475-0195" in h and "Mandá tu receta" in h and "385 616-7711" not in h
    assert "385 616-7711" in t.html(1)  # el de ventas web sigue igual
