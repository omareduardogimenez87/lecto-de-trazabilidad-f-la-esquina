"""El link ?planilla (18/12/2026): lista simple de A Registrar, sin clave; archivados con clave."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

from lector import registro

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def _fila(serie, gtin="07790000000017"):
    return {"serie": serie, "gtin": gtin, "usuario": "Yesi", "fecha_registro": "17/12/2026 10:00:00", "fecha_foto": "16/12/2026 09:30:00"}


def test_planilla_guarda_y_archiva(tmp_path, monkeypatch):
    monkeypatch.setattr(registro, "ARCHIVO", tmp_path / "registros.csv")
    registro.guardar([_fila("AAA111"), _fila("BBB222")])
    at = AppTest.from_file(APP, default_timeout=60)
    at.query_params["planilla-trazabilidad"] = ""
    at.run()
    assert not at.exception
    # Edu, 24/12/2026: primero iniciar sesión con el avatar; antes no se ve nada de la trazabilidad
    assert any("sesion-titulo" in m.value for m in at.markdown)
    assert not any("Trazabilidad para revisar" in m.value for m in at.markdown) and not at.checkbox
    assert not ({"AAA111", "BBB222"} & {c.value for c in at.code})
    at.pills(key="pl_quien_0").set_value("Fernanda")
    at.run()
    assert any("Trazabilidad para revisar" in m.value for m in at.markdown)
    valores = [c.value for c in at.code]
    assert {"AAA111", "BBB222"} <= set(valores)  # serie
    assert "07790000000017" in valores  # GTIN
    at.checkbox[0].check().run()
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
    assert at.session_state["pl_quien"] == "Fernanda"  # ya elegida (tarjeta con desplegable)
    assert any("¡Buen" in e.label for e in at.expander)
    assert any("N° de serie" in m.value for m in at.markdown)
    at.checkbox[0].check().run()
    at.button(key="pl_guardar").click().run()
    assert registro.leer_mes(registro.meses_archivados()[0]).iloc[0]["revisado_por"] == "Fernanda"


def test_planilla_abre_sin_contrasena_aunque_haya_perfiles(tmp_path, monkeypatch):
    """Edu (18/12/2026): el link de la planilla no pide contraseña (solo Archivados), con los perfiles activos."""
    monkeypatch.setattr(registro, "ARCHIVO", tmp_path / "registros.csv")
    registro.guardar([_fila("AAA111")])
    at = AppTest.from_file(APP, default_timeout=60)
    at.secrets.update(clave_app="mostra", clave_omar="omar1", clave_lista_precios="precios")
    at.query_params["planilla-trazabilidad"] = ""
    at.run()
    assert not at.exception
    assert not [t for t in at.text_input if t.key == "clave_ingresada"]
    at.pills(key="pl_quien_0").set_value("Fernanda")
    at.run()
    assert any("Trazabilidad para revisar" in m.value for m in at.markdown)
    html = " ".join(str(e.proto) for e in at.sidebar)
    assert "Reportar a Germán" not in html and "Equipo TI" in html and "Escáner de precios" not in html  # Edu, 19/12/2026


def test_grupos_de_5_y_guardado_solo_al_abrir_otro(tmp_path, monkeypatch):
    """Edu (19/12/2026): los pendientes se abren de a 5; al abrir otro grupo, lo tildado se guarda solo en Archivados."""
    monkeypatch.setattr(registro, "ARCHIVO", tmp_path / "registros.csv")
    registro.guardar([_fila(f"S{i:03d}", f"0779000000{i:04d}") for i in range(12)])
    at = AppTest.from_file(APP, default_timeout=60)
    at.session_state["persona_activa"] = "Claudia"
    at.query_params["planilla-trazabilidad"] = ""
    at.run()
    assert not at.exception
    assert len(at.checkbox) == 5
    at.checkbox[0].check().run()
    at.checkbox[1].check().run()
    at.button(key="grp_btn_1").click().run()  # abre "6 a 10": lo tildado se guarda solo
    assert not at.exception
    assert len(registro.leer().query("revisado_por == ''")) == 10
    assert len(registro.meses_archivados()) == 1
    assert len(at.checkbox) == 5


def test_fecha_corta():
    import planilla_simple
    assert planilla_simple._fecha("16/12/2026 09:30:00") == "16/12"
    assert planilla_simple._fecha("") == "—"


def test_quien_subio():
    import planilla_simple
    assert planilla_simple._quien_subio("Yesi Guzmán") == "Yesi"
    assert planilla_simple._quien_subio("") == "—"


def test_bienvenida_por_hora_y_genero():
    """Edu, 27/12/2026: "¡Buenas tardes, Silvia B.!" en rosa (mujeres) o azul (varones), dato fijo en usuarios.json."""
    import quien_sos

    u = quien_sos.cargar_usuarios()
    assert [quien_sos.saludo_hora(h) for h in (6, 12, 19, 20, 23)] == ["¡Buenos días", "¡Buenas tardes", "¡Buenas tardes", "¡Buenas noches", "¡Buenas noches"]
    assert quien_sos.genero("Silvia", u) == "f" and quien_sos.genero("Omar", u) == "m" and quien_sos.genero("Nadie", u) is None
    assert all(quien_sos.genero(n, u) for n in u)
