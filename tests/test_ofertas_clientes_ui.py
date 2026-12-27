import io
from datetime import date

import ofertas_clientes as ui


def test_qr_de_web_y_whatsapp_se_leen():
    import segno
    import zxingcpp
    from PIL import Image

    leidos = []
    for c in ui.carteles_qr():
        assert "viewBox" in c["svg"]  # sin viewBox el QR se corta en el cuadro
    for url in (ui.URL_WEB, "https://wa.me/5493856167711"):
        buf = io.BytesIO()
        segno.make(url, error="m").save(buf, kind="png", scale=6, border=4)
        leidos += [r.text for r in zxingcpp.read_barcodes(Image.open(buf))]
    assert leidos == [ui.URL_WEB, "https://wa.me/5493856167711"]


def test_qr_usa_el_link_y_numero_de_ventas_de_la_app():
    from lector import ticket_whatsapp
    wa = ui.carteles_qr()[1]
    assert wa["linea"] == ticket_whatsapp.NUMERO_VISTO and "wa.me/549" + ticket_whatsapp.NUMERO in ticket_whatsapp.URL


def test_html_trae_modo_y_tiempos():
    h = ui.html_panel({"cola": [], "clima": {}, "qr": []}, "equipo")
    assert "const MODO = 'equipo'" in h and "__" not in h.replace("__proto__", "")
    assert ui.QR_SEGUNDOS >= 12 and ui.QR_CADA >= 3  # el QR sale cada varias ofertas y queda al menos 12 s


def test_sin_cartel_primero():
    import pandas as pd
    d = {"cola": [{"codigo": "111", "desde": "2026-12-15"}, {"codigo": "222", "desde": "2026-12-15"}], "clima": {}}
    imp = pd.DataFrame({"fecha": ["20/12/2026 10:00:00"], "codigo": ["111"], "nombre": ["x"], "cantidad": [1], "usuario": ["Ana"]})
    r = ui._sin_cartel(d, imp)
    assert [o["codigo"] for o in r["cola"]] == ["222", "111"] and r["cola"][0]["sin_cartel"] and not r["cola"][1]["sin_cartel"]
