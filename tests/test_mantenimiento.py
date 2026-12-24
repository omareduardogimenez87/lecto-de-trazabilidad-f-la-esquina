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


def test_si_la_app_falla_se_ve_el_cartel(monkeypatch):
    """Fuera de pytest el error no se esconde: acá se simula la nube sacando la variable de pruebas."""
    import mantenimiento
    llamados = []
    monkeypatch.setattr(mantenimiento, "mostrar_cartel", lambda: llamados.append(1))
    monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
    archivo = Path(__file__).parent / "_falla.py"
    archivo.write_text("raise AttributeError('módulo viejo')\n")
    try:
        mantenimiento.correr_con_resguardo(str(archivo), {})
    finally:
        archivo.unlink()
    assert llamados == [1]
