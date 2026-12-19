"""El link ?mostrador (18/12/2026): Trazabilidad como pantalla principal, entran solo Ventas y farmacéuticas."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def _app():
    at = AppTest.from_file(APP, default_timeout=60)
    at.secrets.update(clave_app="mostra", clave_omar="omar1")
    at.query_params["mostrador"] = ""
    return at


def _entrar(at, texto):
    at.text_input(key="clave_ingresada").set_value(texto)
    at.button(key="btn_entrar").click().run()


def test_pide_nombre_y_deja_pasar_solo_a_las_cuatro_personas():
    at = _app().run()
    assert not at.exception
    for no in ("mostra", "omar", "roc", "joha"):  # ni la clave de perfil ni otras personas
        _entrar(at, no)
        assert not at.session_state["entro"] if "entro" in at.session_state else True
    for si in ("silvia", "yesi", "clau", "fer"):
        at = _app().run()
        _entrar(at, si)
        assert not at.exception
        assert at.session_state["entro"]


def test_abre_en_trazabilidad_y_menu_con_lo_pedido():
    at = _app().run()
    _entrar(at, "silvia")
    assert at.session_state["modo_trazabilidad"]
    menu = [b.label for b in at.sidebar.button]
    assert any(b.key == "menu_modo_german" for b in at.sidebar.button) and any(b.key == "menu_reporte_0" for b in at.sidebar.button)  # desplegable de Reportes (19/12)
    assert not any("Inicio" in m or "Gestión de Precios" in m for m in menu)
    assert not any(b.key == "volver_menu_arriba" for b in at.button)
    assert any("Escáner de precios" in str(e.proto) for e in at.sidebar)
