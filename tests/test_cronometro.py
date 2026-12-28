"""⏱ Cronómetro solo para Omar (19/12/2026): el resto de los perfiles no lo ve."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def _entrar(clave):
    at = AppTest.from_file(APP, default_timeout=60)
    at.secrets.update(clave_app="mostra", clave_omar="omar1", clave_farmaceuticas="farma", clave_german="roc",
                      clave_precios="perfu")
    at.run()
    at.text_input(key="clave_ingresada").input(clave).run()
    return at


def test_omar_ve_el_cronometro():
    at = _entrar("omar1")
    assert not at.exception
    # 28/12: ya no va en Inicio; queda en Tablero → Más herramientas
    assert not any(c.value.startswith("⏱ Servidor:") for c in at.caption)
    at.session_state["modo_tablero"] = True
    at.run()
    assert not at.exception


def test_el_mostrador_no_lo_ve():
    at = _entrar("mostra")
    assert not at.exception
    assert not any("⏱ Servidor" in c.value for c in at.caption)
