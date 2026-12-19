"""19/12/2026: Control de trazabilidad pide la clave de farmacéuticas (nombre + 999), salvo Farmacéuticas y Omar."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def _abrir(perfil=None, sufijo="999"):
    at = AppTest.from_file(APP, default_timeout=60)
    if sufijo:
        at.secrets["clave_trazabilidad"] = sufijo
    at.session_state["modo_trazabilidad"] = True
    return at


def test_sin_clave_no_deja_pasar():
    at = _abrir()
    at.run()
    assert not at.exception
    assert any("clave de las farmacéuticas" in m.value for m in at.markdown)
    assert any(t.key == "clave_trazabilidad_ingresada" for t in at.text_input)


def test_clave_mala_y_buena():
    for mala in ("999", "yesi999", "fer"):
        at = _abrir()
        at.run()
        caja = next(t for t in at.text_input if t.key == "clave_trazabilidad_ingresada")
        caja.set_value(mala).run()
        assert not at.session_state["traza_ok"] if "traza_ok" in at.session_state else True
    for buena in ("fer999", "Fernanda999", "clau999", "CLAUDIA999"):
        at = _abrir()
        at.run()
        next(t for t in at.text_input if t.key == "clave_trazabilidad_ingresada").set_value(buena).run()
        assert at.session_state["traza_ok"] is True, buena
        assert not any(t.key == "clave_trazabilidad_ingresada" for t in at.text_input)


def test_sin_secreto_no_pide_nada():
    at = _abrir(sufijo="")
    at.run()
    assert not at.exception
    assert not any(t.key == "clave_trazabilidad_ingresada" for t in at.text_input)


def _con_perfil(perfil, persona):
    import perfiles
    at = _abrir()
    at.secrets["clave_app"] = "Mitre"
    at.secrets["clave_farmaceuticas"] = "x"
    at.secrets["clave_omar"] = "y"
    for k, v in perfiles.al_entrar(perfil, persona).items():
        at.session_state[k] = v
    at.run()
    assert not at.exception
    return any(t.key == "clave_trazabilidad_ingresada" for t in at.text_input)


def test_perfiles_que_piden_y_que_no():
    assert _con_perfil("Mostrador", "Silvia") is True
    assert _con_perfil("Farmacéuticas", "Fernanda") is False
    assert _con_perfil("Omar", "Omar") is False
