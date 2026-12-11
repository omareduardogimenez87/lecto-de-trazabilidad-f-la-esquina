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
