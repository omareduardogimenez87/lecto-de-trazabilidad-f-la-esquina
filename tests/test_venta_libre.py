"""Productos que pasaron a venta libre (Edu, 26/12/2026): no se venden con descuento de obra social."""

from pathlib import Path

from lector import venta_libre

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def nombres(q):
    return {(h.producto, h.presentacion) for h in venta_libre.agrupar(venta_libre.buscar(q))}


def test_la_lista_tiene_todo_lo_transcripto():
    lista = venta_libre.cargados()
    assert len(lista) == 87 and len({h.id for h in lista}) > 50
    assert all(len(h.id) == 10 and h.codigo.isdigit() for h in lista)


def test_se_encuentra_por_nombre_codigo_o_id():
    assert ("AGIRAX", "comp.x 10") in nombres("agirax")
    assert nombres("7795378003618") == {("AGIRAX", "comp.x 10")}  # código de barras
    assert nombres("0000016012") == {("AGIRAX", "comp.x 10")}  # ID de Zafiro de 10 cifras
    assert nombres("7798129418150") == {("ALIDIAL L", "gtas.x 20 ml")}  # código alternativo del mismo ID
    assert {p for _n, p in nombres("allegra 60 mg")} == {"60 mg comp.x 20"}  # la dosis achica la lista


def test_una_palabra_suelta_o_otro_producto_no_alcanza():
    assert nombres("locion") == set() and nombres("pastillas") == set() and nombres("tafirol") == set()
    assert nombres("mira") == set()  # palabra corta: no confundir con MIRA KLONAL
    assert nombres("") == set()


def test_las_palabras_de_obra_social_no_cambian_el_resultado():
    assert nombres("supraler osdop") == nombres("supraler") != set()


def test_el_asistente_avisa_venta_libre_primero():
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file(APP, default_timeout=60).run()
    at.text_input(key="consulta_txt").input("alercas")
    at.button(key="btn_buscar").click().run()
    assert not at.exception
    textos = [m.value for m in at.markdown]
    primero = next(i for i, t in enumerate(textos) if "VENTA LIBRE" in t)
    assert "NO se vende con descuento de obra social" in textos[primero] and "ALERCAS" in textos[primero]
    assert "Resol. ANMAT 4714/2026" in textos[primero]


def test_instructivo_de_iosep_insulina_sale_directo_y_sin_no_encontrado():
    """Edu, 28/12/2026: "instructivo iosep insulina" tiene que mostrar la tarjeta del Plan Insulinas, no solo
    el desplegable de IOSEP, y no decir "Artículo no encontrado"."""
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file(APP, default_timeout=60).run()
    at.text_input(key="consulta_txt").input("instructivo iosep insulina")
    at.button(key="btn_buscar").click().run()
    assert not at.exception
    textos = " ".join(m.value for m in at.markdown)
    assert "Instructivo: IOSEP: Plan Insulinas por FarmaObserver" in textos and "Coseguro Crédito Iosep" in textos
    assert not any("Artículo no encontrado" in i.value for i in at.info)
    # La obra social sola sigue con su desplegable (con el Plan Insulinas adentro).
    at2 = AppTest.from_file(APP, default_timeout=60).run()
    at2.text_input(key="consulta_txt").input("iosep")
    at2.button(key="btn_buscar").click().run()
    assert not at2.exception
    assert any("Instructivo detallado de IOSEP" in e.label for e in at2.expander)
    assert not any("Artículo no encontrado" in i.value for i in at2.info)
