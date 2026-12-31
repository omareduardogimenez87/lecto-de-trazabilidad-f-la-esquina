from lector import buscar_google as g


def test_texto_y_codigo_de_barras_si():
    assert g.url("protector hepático").startswith("https://www.google.com/search?q=protector+hep")
    assert g.url("tafirol duo").endswith("tafirol+duo")
    assert g.url("7798140257998").endswith("7798140257998")  # código de barras entero
    assert g.url("*ibuprofeno").endswith("ibuprofeno")


def test_nunca_dni_afiliado_ni_numeros_sueltos():
    for q in ["25333620", "dni 25333620", "12345678", "1234567", "afiliado 123456789", "ibuprofeno 25333620", "matricula 2911",
              "isspse perez", "351 5551234", "", "ab", "42"]:
        assert g.url(q) == "", q


def test_numeros_cortos_dentro_de_un_nombre_si():
    assert g.url("vital 3") and g.url("ibupirac 600")


def test_el_asistente_muestra_el_boton_solo_cuando_corresponde():
    import pathlib
    from streamlit.testing.v1 import AppTest

    app = str(pathlib.Path(__file__).resolve().parent.parent / "app.py")
    for q, hay in (("tafirol", True), ("25333620", False)):
        at = AppTest.from_file(app, default_timeout=90)
        at.run()
        at.text_input(key="consulta_txt").input(q)
        at.button(key="btn_buscar").click().run()
        assert not at.exception
        assert any("Buscar en Google" in str(b.proto) for b in at.get("link_button")) == hay, q
