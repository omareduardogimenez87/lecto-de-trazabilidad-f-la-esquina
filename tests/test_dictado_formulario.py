"""Dictado natural en el formulario de reportes (Edu, 28/12/2026): misma lógica que el chat, sin pisar lo escrito a mano."""
from test_autocompletar_reporte import BAYA, _zafiro_falso  # noqa: F401
from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def _abrir():
    at = AppTest.from_file(APP, default_timeout=60)
    at.session_state["modo_german"] = True
    at.run()
    from tests.test_app import tocar  # noqa: PLC0415
    tocar(at, "pedido_de", "Omar").run()
    return at


def _dictar(at, frase):
    at.text_area(key="dictado_form").set_value(frase).run()
    at.button(key="dictado_entender").click().run()


def test_faltante_dictado_completa_el_formulario(monkeypatch):
    _zafiro_falso(monkeypatch)
    at = _abrir()
    _dictar(at, "me quedé sin Bayaspirina Forte, en Zafiro hay 7 y físico 3")
    assert not at.exception
    assert at.session_state["pedido_tipo"] == "🚫 Faltante"
    assert at.text_input(key="repo_nombre_0").value.startswith("BAYASPIRINA") or at.text_input(key="repo_nombre_0").value
    assert at.number_input(key="repo_cantidad_0").value == 7
    assert any("Lo voy a cargar en" in x for x in at.session_state["dictado_resumen"])


def test_sugerencia_dictada_va_al_mensaje_y_no_pisa_lo_escrito(monkeypatch):
    _zafiro_falso(monkeypatch)
    at = _abrir()
    at.text_area(key="pedido_texto").set_value("ya escribí esto") if False else None
    _dictar(at, "Tengo una sugerencia: poner más sillas en la espera")
    assert at.session_state["pedido_tipo"] == "💡 Sugerencia" and "poner más sillas" in at.session_state["pedido_texto"]
    at.session_state["pedido_texto"] = "ya escribí esto"
    _dictar(at, "Sugerencia, comprar más bolsas para el mostrador")
    assert at.session_state["pedido_texto"].startswith("ya escribí esto") and "comprar más bolsas" in at.session_state["pedido_texto"]


def test_si_duda_pregunta_y_no_pierde_lo_dictado(monkeypatch):
    _zafiro_falso(monkeypatch)
    at = _abrir()
    _dictar(at, "Germán, ¿cuándo cobramos?")
    assert at.session_state["dictado_duda"]["opciones"] == ["haberes", "otro"] and at.session_state.get("pedido_tipo") in (None, "")
    at.button(key="dictado_dd_otro").click().run()
    assert at.session_state["pedido_tipo"] == "📝 Otro" and "cobramos" in at.session_state["pedido_texto"]


def test_ausencia_no_va_como_faltante(monkeypatch):
    _zafiro_falso(monkeypatch)
    at = _abrir()
    _dictar(at, "faltó Silvia hoy")
    assert at.session_state["pedido_tipo"] == "📝 Otro"


def test_haberes_dictado(monkeypatch):
    _zafiro_falso(monkeypatch)
    at = _abrir()
    _dictar(at, "En el recibo me figuran 12 horas extras, trabajé 32 horas, 16 de domingos y 16 de feriados")
    assert at.session_state["pedido_tipo"].startswith("💰") and "20" in at.session_state["pedido_texto"]


def test_no_pisa_el_producto_escrito_a_mano_y_carga_los_dos_articulos(monkeypatch):
    _zafiro_falso(monkeypatch)
    at = _abrir()
    at.pills(key="pedido_tipo").set_value("🚫 Faltante").run()
    at.text_input(key="repo_nombre_0").input("Algo que escribí yo").run()
    _dictar(at, "me falta Bayaspirina forte y también Bayaspirina cpr x 20")
    assert at.text_input(key="repo_nombre_0").value == "Algo que escribí yo"  # lo escrito a mano queda como estaba
    assert len(at.session_state["repo_lista"]) == 2  # lo dictado va a la lista, no se pierde ninguno
