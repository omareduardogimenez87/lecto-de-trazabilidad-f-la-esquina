"""El link ?planilla (18/12/2026): lista simple de A Registrar, sin clave; archivados con clave."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

from lector import registro

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def _fila(serie, gtin="07790000000017"):
    return {"serie": serie, "gtin": gtin, "usuario": "Yesi", "fecha_registro": "17/12/2026 10:00:00"}


def test_planilla_guarda_y_archiva(tmp_path, monkeypatch):
    monkeypatch.setattr(registro, "ARCHIVO", tmp_path / "registros.csv")
    registro.guardar([_fila("AAA111"), _fila("BBB222")])
    at = AppTest.from_file(APP, default_timeout=60)
    at.query_params["planilla-trazabilidad"] = ""
    at.run()
    assert not at.exception
    assert any("Trazabilidad para revisar" in m.value for m in at.markdown)
    assert sorted(c.value for c in at.code[::2]) == ["AAA111", "BBB222"]  # serie
    assert {c.value for c in at.code[1::2]} == {"07790000000017"}  # GTIN
    at.checkbox[0].check()
    at.radio(key="pl_quien").set_value("Fernanda")
    at.run()
    at.button(key="pl_guardar").click().run()
    assert not at.exception
    pendientes = registro.leer().query("revisado_por == ''")
    assert len(pendientes) == 1
    assert len(registro.meses_archivados()) == 1


def test_planilla_no_pregunta_si_ya_entro(tmp_path, monkeypatch):
    monkeypatch.setattr(registro, "ARCHIVO", tmp_path / "registros.csv")
    registro.guardar([_fila("AAA111")])
    at = AppTest.from_file(APP, default_timeout=60)
    at.session_state["persona_activa"] = "Fernanda"
    at.query_params["planilla"] = ""
    at.run()
    assert not at.exception
    assert not at.radio  # no pregunta "¿Quién sos?"
    assert any("N° de serie" in m.value for m in at.markdown)
    at.checkbox[0].check().run()
    at.button(key="pl_guardar").click().run()
    assert registro.leer_mes(registro.meses_archivados()[0]).iloc[0]["revisado_por"] == "Fernanda"
