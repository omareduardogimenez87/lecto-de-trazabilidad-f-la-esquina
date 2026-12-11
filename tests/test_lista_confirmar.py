import lista_confirmar as L


def test_precio_fijo_mantiene_el_precio_del_excel():
    babysec = next(r for r in L.filas() if "SUPERPREMIUM G X 60" in r["producto"])
    pct = L.porcentaje_inicial(babysec)
    assert abs(L.paga(float(babysec["zafiro"]), pct) - 22499.9) < 1


def test_guardar_trae_vigencia_y_marca():
    r = L.filas()[0]
    g = L.para_guardar(r, 1000.0, 30, "Omar")
    assert g["descuento"] == "0.3000" and g["precio"] == "1000.00" and g["hasta"] and L.MARCA in g["nota"]


def test_zafiro_por_codigo_exacto():
    z = L.zafiro()
    assert z and all(k.isdigit() for k in z)


def _app_omar(herramienta):
    from pathlib import Path

    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file(str(Path(__file__).resolve().parent.parent / "app.py"), default_timeout=120)
    at.secrets["fotos_tienda"] = False
    at.session_state["modo_precios"] = True
    at.session_state["quien_precios"] = "Omar"
    at.session_state["herramienta_precios"] = herramienta
    at.run()
    return at


def test_pantalla_lista_a_confirmar_y_guardar():
    from lector import registro

    at = _app_omar("confirmar")
    assert not at.exception
    assert any("Raros" in r.options[0] for r in at.radio)
    at.button(key="confirmar_guardar").click().run()
    assert not at.exception
    guardados = registro.leer_borradores()
    assert len(guardados) == 33 and set(guardados["estado"]) == {"aprobado"}


def test_pantalla_productos_sin_precio():
    at = _app_omar("sinprecio")
    assert not at.exception
    assert any("Faltan" in m.value for m in at.markdown)
    assert at.selectbox(key="sinprecio_lab").options[0] == "Todos"


def test_precio_de_zafiro_sale_solo_si_no_hay_precio_propio():
    from datetime import date

    from lector import zafiro
    from lector.ofertas import Oferta

    base = dict(id="x", producto="FABOGESIC 400 RA", presentacion="x 10", laboratorio="", oferta="Descuento",
                descuento=0.5, desde=None, hasta=None, nota="")
    sin = Oferta(codigo="7798032935096", precio=None, **base)
    con = Oferta(codigo="7798032935096", precio=9999.0, **base)
    otro = Oferta(codigo="1234", precio=None, **base)
    a, b, c = zafiro.completar([sin, con, otro])
    assert abs(a.precio - 4566.45) < 0.01 and abs(a.paga_el_cliente() - 2283.23) < 0.01 and zafiro.NOTA in a.nota
    assert b.precio == 9999.0 and c.precio is None
    assert zafiro.precio("0007798032935096") == a.precio


def test_asistente_muestra_el_precio_de_zafiro_de_un_producto_sin_oferta():
    from lector import zafiro

    assert zafiro.precio("7792183201345") == 17959.78  # Enemol sol. x 135 ml, no está en ninguna lista de ofertas

