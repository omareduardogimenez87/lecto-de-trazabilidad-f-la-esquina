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
    assert "const MODO = 'equipo'" in h and "__" not in h.replace("__ofertasTeclas", "").replace("__ofertasPuntero", "")
    assert ui.QR_SEGUNDOS >= 12 and ui.QR_CADA >= 3  # el QR sale cada varias ofertas y queda al menos 12 s


def test_sin_cartel_primero():
    import pandas as pd
    d = {"cola": [{"codigo": "111", "desde": "2026-12-15"}, {"codigo": "222", "desde": "2026-12-15"}], "clima": {}}
    imp = pd.DataFrame({"fecha": ["20/12/2026 10:00:00"], "codigo": ["111"], "nombre": ["x"], "cantidad": [1], "usuario": ["Ana"]})
    r = ui._sin_cartel(d, imp)
    assert [o["codigo"] for o in r["cola"]] == ["222", "111"] and r["cola"][0]["sin_cartel"] and not r["cola"][1]["sin_cartel"]


def test_faltante_desde_la_ficha_abre_el_chat_con_el_producto(monkeypatch):
    import chat_german
    llamadas = []
    monkeypatch.setattr(chat_german, "_avisar", lambda nombre, codigo, id_: llamadas.append((nombre, codigo, id_)))
    monkeypatch.setattr(ui.st, "session_state", {"ofertas_faltante": "7791234|CREMA X 50|1700000", "chat_g_persona": "Johana Gallo"})
    ui._al_avisar_faltante()
    assert llamadas == [("CREMA X 50", "7791234", "")] and ui.st.session_state["ofertas_faltante"] == ""
    ui._al_avisar_faltante()  # vacío: no hace nada
    assert len(llamadas) == 1


def test_la_ficha_de_clientes_no_trae_botones_ni_codigos():
    h = ui.html_panel({"cola": [], "clima": {}, "qr": [], "faltante": False}, "clientes")
    # los botones y el código solo se arman cuando MODO === 'equipo'
    assert "if (MODO === 'equipo') {" in h and "o.codigo" in h.split("if (MODO === 'equipo') {")[1]


def test_frases_aprobadas_y_oferta_grande_en_un_solo_lugar():
    assert ui.FRASE_VENTA_LIBRE == "Ante cualquier duda, consultá a la farmacéutica"
    assert ui.FRASE_ESCANEAR == "Escaneá tu producto y mirá el precio"
    h = ui.html_panel({"cola": [], "clima": {}, "qr": [], "frases": {"vl": "a", "esc": "b"}}, "clientes")
    assert "const GRANDE_ESPERA_MS = 180 * 1000" in h  # 3 minutos sin uso


def test_otc_aprobado_sin_los_cinco_en_espera():
    from lector import ofertas_clientes as oc
    ap = oc.aprobados.__wrapped__() if hasattr(oc.aprobados, "__wrapped__") else oc.aprobados()
    assert len(ap) >= 290
    for c in ("7795338002422", "7795338002767", "7795338013428", "7798084683136", "7798084683204"):  # Pantus y Regulip: en espera
        assert c not in ap


def test_imprimir_desde_la_ficha_solo_si_el_link_imprime():
    h = ui.html_panel({"cola": [], "clima": {}, "qr": [], "frases": {"vl": "a", "esc": "b"}, "imprime": False}, "equipo")
    assert "if (D.imprime)" in h and '"imprime": false' in h
