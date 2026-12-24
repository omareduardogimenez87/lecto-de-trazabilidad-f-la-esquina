from streamlit.testing.v1 import AppTest

from pathlib import Path

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def test_cartel_de_mantenimiento_prendido():
    at = AppTest.from_file(APP, default_timeout=60)
    at.secrets["mantenimiento"] = "si"
    at.run()
    assert not at.exception
    assert any("Aplicación en mantenimiento" in m.value for m in at.markdown)
    assert not at.pills


def test_sin_mantenimiento_la_app_sigue_normal():
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert not at.exception
    assert not any("Aplicación en mantenimiento" in m.value for m in at.markdown)
