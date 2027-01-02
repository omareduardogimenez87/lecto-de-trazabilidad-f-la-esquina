"""Animación de "buscando" que borra el resultado anterior (Edu, 30/12/2026)."""
import busqueda_animada
from streamlit.testing.v1 import AppTest

APP = str(__import__("pathlib").Path(__file__).resolve().parent.parent / "app.py")


def test_nombre_del_producto_para_codigos_y_vacio_para_texto():
    assert 'data-nombre="TAFIROL' in busqueda_animada.marca_nombre("7798140257998")
    assert 'data-nombre=""' in busqueda_animada.marca_nombre("tafirol")
    assert 'data-nombre=""' in busqueda_animada.marca_nombre("1234567890123")  # código que no está: sin nombre, sin error


def test_css_y_script_listos_y_faciles_de_sacar(monkeypatch):
    assert "Buscando" in busqueda_animada._css() and "attr(data-nombre)" in busqueda_animada._css()
    monkeypatch.setattr(busqueda_animada, "MOSTRAR_LO_BUSCADO", False)
    assert "attr(data-nombre)" not in busqueda_animada._css()
    js = busqueda_animada.script_html()
    assert "__busqueda_animada" in js
    for lugar in ("st-key-pistola", "st-key-foto_consulta", "st-key-escanear", "st-key-sugerencia_", "st-key-corregida_", "st-key-sug_"):
        assert lugar in js  # pistola, foto, cámara de código y botones de sugerencia


def test_el_asistente_instala_la_animacion_y_no_deja_datos_ocultos():
    at = AppTest.from_file(APP, default_timeout=90)
    at.secrets["fotos_tienda"] = False
    at.run()
    at.text_input(key="consulta_txt").input("7798140257998")
    at.button(key="btn_buscar").click().run()
    assert not at.exception
    assert not any("busq-nombre" in m.value for m in at.markdown)  # el dato oculto se saca al terminar


def test_codigo_para_validar_en_zafiro_tiene_boton_de_copiar():
    """Edu, 31/12/2026: el código del bono va en un recuadro de código (se copia con un toque), solo el número."""
    at = AppTest.from_file(APP, default_timeout=90)
    at.run()
    # DERMAGLOS (Andrómaco) está en el Excel de ejemplo de las pruebas, con vigencia larga. Antes se usaba "aveno jabon", una oferta
    # real de diciembre que venció el 31/12/2026 (la app ya no la muestra, y el bono de Andrómaco sigue vigente).
    at.text_input(key="consulta_txt").input("dermaglos cr 200")
    at.button(key="btn_buscar").click().run()
    assert not at.exception
    assert "5050100100420246" in [c.value for c in at.code]
    assert any("Código para validar en Zafiro (Andrómaco)" in m.value for m in at.markdown)


def test_codigo_de_barras_de_la_ficha_se_copia():
    """Edu, 31/12/2026: el código de barras de la Ficha del producto va en un recuadro de código (copiar)."""
    at = AppTest.from_file(APP, default_timeout=90)
    at.run()
    at.text_input(key="consulta_txt").input("tafirol duo")
    at.button(key="btn_buscar").click().run()
    assert not at.exception
    assert "7798140257998" in [c.value for c in at.code]
