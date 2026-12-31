import pathlib

from lector import necesidades as n

S = n.Sugerido
LISTA = (
    S("HEPATALGINA", "Digestivo y hepatoprotector", "x", False, False),
    S("PANTUS 40", "Inhibidor de la bomba de protones (antiácido, protector gástrico)", "x", False, True),
    S("TOSTOP", "Antitusivo y expectorante", "x", True, False, "web de La Esquina"),
    S("TUKOL", "Expectorante", "x", False, False),
    S("SIN DATO", "", "", False, False),
)


def test_detecta_la_necesidad_con_tildes_y_formas_parecidas():
    assert n.detectar("protector hepático") == "protector hepático"
    assert n.detectar("Protector Hepatico") == "protector hepático"
    assert n.detectar("para el higado") == "protector hepático"
    assert n.detectar("tos con flema") == "tos"
    assert n.detectar("dolor de garganta") == "dolor de garganta"
    assert n.detectar("dolor muscular") == "dolor muscular"
    assert n.detectar("dolor de cabeza") == "dolor"
    assert n.detectar("protector gastrico") == "acidez o protector gástrico"
    assert n.detectar("hepatico") == "protector hepático"


def test_un_nombre_de_producto_no_es_una_necesidad():
    for q in ["tafirol", "protector solar", "ibuprofeno 600", "25333620", "magnus", "altos"]:
        assert n.detectar(q) is None, q


def test_sugerencias_primero_confirmados_y_los_dudosos_con_aviso():
    mostrar, total, retenidos = n.sugerencias("tos", LISTA)
    assert [s.producto for s in mostrar] == ["TOSTOP", "TUKOL"] and total == 2 and retenidos == 0
    mostrar, total, retenidos = n.sugerencias("acidez o protector gástrico", LISTA)
    assert [s.producto for s in mostrar] == ["PANTUS 40"] and mostrar[0].dudoso and retenidos == 0  # se muestra con el aviso de receta
    sacado = (S("PANTUS 40", "Inhibidor de la bomba de protones (antiácido, protector gástrico)", "x", False, True, "", True),)
    assert n.sugerencias("acidez o protector gástrico", sacado)[0] == []  # una farmacéutica dijo que no: se saca
    assert n.sugerencias("diarrea", LISTA)[0] == []


def test_la_accion_sale_tal_cual_de_los_datos_cargados():
    mostrar, *_ = n.sugerencias("protector hepático", LISTA)
    assert mostrar[0].accion == "Digestivo y hepatoprotector"


def test_el_asistente_sugiere_por_necesidad_sin_romper_el_nombre_primero(monkeypatch):
    import streamlit as st
    from streamlit.testing.v1 import AppTest

    monkeypatch.setattr(n, "productos_con_accion", lambda: LISTA)  # las pruebas usan un Excel OTC de ejemplo
    st.cache_data.clear()

    app = str(pathlib.Path(__file__).resolve().parent.parent / "app.py")
    at = AppTest.from_file(app, default_timeout=90)
    at.run()
    at.text_input(key="consulta_txt").input("protector hepático")
    at.button(key="btn_buscar").click().run()
    assert not at.exception
    assert any("HEPATALGINA" in m.value for m in at.markdown)
    assert any("Confirmalo con la farmacéutica" in c.value for c in at.caption)
    at2 = AppTest.from_file(app, default_timeout=90)
    at2.run()
    at2.text_input(key="consulta_txt").input("magnus")
    at2.button(key="btn_buscar").click().run()
    assert not any("lista OTC de la farmacia" in m.value for m in at2.markdown)
    assert any("MAGNUS" in m.value for m in at2.markdown)
