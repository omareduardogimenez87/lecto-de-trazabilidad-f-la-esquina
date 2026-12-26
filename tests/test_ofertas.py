"""Ofertas OTC del Excel y lector de código de barras de Consultas."""

import io
from datetime import date
from pathlib import Path

import numpy as np
import zxingcpp
from PIL import Image
from streamlit.testing.v1 import AppTest

from lector import ofertas
from lector.imagen import leer_codigos_de_producto

APP = str(Path(__file__).resolve().parent.parent / "app.py")
LISTA = ofertas.leer()
HOY = date(2026, 11, 24)


def foto_ean(codigo: str) -> Image.Image:
    img = zxingcpp.write_barcode_to_image(zxingcpp.create_barcode(codigo, zxingcpp.BarcodeFormat.EAN13), scale=3)
    gris = np.asarray(img)
    lienzo = np.full((gris.shape[0] + 80, gris.shape[1] + 80), 255, dtype=np.uint8)
    lienzo[40:-40, 40:-40] = gris
    return Image.fromarray(lienzo)


def test_lee_el_excel():
    assert len(LISTA) > 80
    tafirol = ofertas.por_codigo(LISTA, "7798140257998")[0]
    assert tafirol.producto == "TAFIROL DUO" and tafirol.oferta == "2x1" and tafirol.precio == 6850
    assert tafirol.hasta == date(2030, 12, 31)  # Excel de ejemplo de las pruebas


def test_calcula_lo_que_paga_el_cliente():
    tafirol = ofertas.por_codigo(LISTA, "7798140257998")[0]
    assert tafirol.paga_el_cliente() == 6850 and tafirol.es_2x1()
    assert "paga **$ 6.850**" in ofertas.ficha(tafirol, HOY) and "$ 3.425 c/u" in ofertas.ficha(tafirol, HOY)
    forte = ofertas.por_codigo(LISTA, "7798140250395")[0]  # "2x1 / 50%": hasta nuevo aviso va como 50 % (Omar, 1/12)
    assert forte.oferta == "2x1 / 50%" and forte.unidades() == 1 and forte.paga_el_cliente() == 13650 / 2
    assert forte.texto_oferta() == "50 % de descuento" and not forte.es_2x1()
    dos_por_uno = ofertas.por_codigo(LISTA, "7798140258445")[0]
    assert dos_por_uno.oferta == "2x1" and dos_por_uno.paga_el_cliente() == 6100
    assert "llevando 2" in ofertas.ficha(dos_por_uno, HOY)


def test_sin_precio_no_inventa():
    # El lector tal cual (sin el precio de Zafiro, que completa a los que no traen precio propio).
    aspirina = ofertas.por_codigo(ofertas.leer.__wrapped__(), "7793640002673")[0]
    assert aspirina.precio is None and ofertas.SIN_PRECIO in ofertas.ficha(aspirina, HOY)


def test_vencida():
    o = LISTA[0]
    assert o.vigencia(HOY) == "vigente" and o.vigencia(date(2031, 1, 1)) == "vencida"
    assert "vencida" in ofertas.ficha(o, date(2031, 1, 1))


def test_busca_por_nombre_y_codigo():
    assert any("TAFIROL" in o.producto for o in ofertas.buscar(LISTA, "tafirol"))
    assert ofertas.buscar(LISTA, "07798140257998")  # GTIN-14 del DataMatrix
    assert not ofertas.buscar(LISTA, "1234567890128")


def test_lee_el_codigo_de_barras_de_la_foto():
    assert leer_codigos_de_producto(foto_ean("7798140257998")) == ["7798140257998"]


def test_la_app_responde_con_la_foto():
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert not at.exception
    caja = next(t for t in at.text_input if t.key == "consulta_txt")
    at.text_input(key="consulta_txt").input("tafirol duo"); at.button(key="btn_buscar").click().run()
    assert any("TAFIROL DUO" in m.value for m in at.markdown)
    at.text_input(key="consulta_txt").input("1234567890128"); at.button(key="btn_buscar").click().run()
    assert any(ofertas.NO_CARGADO in i.value for i in at.info)


def test_excel_real_de_diciembre():
    """Ofertas OTC de diciembre (mail de comercial del 9/12: del 09-12 al 07-01)."""
    real = ofertas.leer(ofertas.ARCHIVO_REAL)
    assert len(real) > 245  # 254 menos los 5 Suerox que Edu sacó el 24/12
    assert all(o.desde == date(2026, 12, 9) and o.hasta == date(2027, 1, 7) for o in real)
    duo = ofertas.por_codigo(real, "7798140257998")[0]
    assert duo.producto == "TAFIROL DUO" and duo.presentacion == "comp.blister x 10"
    assert not duo.es_2x1() and duo.texto_oferta() == "50 % de descuento"  # -50 %, no 2x1 (Omar, 1/12)
    actron = ofertas.por_codigo(real, "7793640992752")[0]
    assert actron.es_2x1() and actron.descuento is None
    assert duo.vigencia(date(2026, 12, 10)) == "vigente" and duo.vigencia(date(2027, 1, 8)) == "vencida"
    assert not any(o.laboratorio.endswith("0") for o in real)
