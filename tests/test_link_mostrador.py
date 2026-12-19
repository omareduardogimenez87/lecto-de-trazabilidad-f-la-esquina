"""El link ?mostrador (19/12/2026): mismo formato y menú que la planilla de trazabilidad, sin contraseña, solo Silvia y Yessi."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

from lector import registro

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def _fila(serie, gtin="07790000000017"):
    return {"serie": serie, "gtin": gtin, "usuario": "Claudia", "fecha_registro": "17/12/2026 10:00:00",
            "fecha_foto": "16/12/2026 09:30:00"}


def _app(tmp_path, monkeypatch):
    monkeypatch.setattr(registro, "ARCHIVO", tmp_path / "registros.csv")
    registro.guardar([_fila("AAA111"), _fila("BBB222")])
    at = AppTest.from_file(APP, default_timeout=60)
    at.secrets.update(clave_app="mostra", clave_omar="omar1")  # con perfiles activos, igual no pide contraseña
    at.query_params["mostrador"] = ""
    return at.run()


def test_abre_sin_contrasena_y_solo_silvia_y_yessi(tmp_path, monkeypatch):
    at = _app(tmp_path, monkeypatch)
    assert not at.exception
    assert not [t for t in at.text_input if t.key == "clave_ingresada"]  # sin contraseña
    # Lo exclusivo de las farmacéuticas no se ve (Edu, 19/12/2026): ni título, ni lista, ni tildados, ni archivados.
    assert not any("para revisar" in m.value for m in at.markdown)
    assert not ({"AAA111", "BBB222"} & {c.value for c in at.code}) and not [c for c in at.checkbox if str(c.key).startswith("pl_t_")]
    assert not any(b.key in ("pl_guardar", "pl_act") for b in at.button)
    assert not any("archivados" in str(e.proto).lower() for e in at.main)
    import planilla_simple
    assert planilla_simple.QUIENES_MOSTRADOR == ["Silvia", "Yessi"]
    assert at.pills(key="pl_quien_0").options == ["Silvia", "Yessi"] or len(at.pills(key="pl_quien_0").options) == 2


def test_menu_con_lo_pedido(tmp_path, monkeypatch):
    at = _app(tmp_path, monkeypatch)
    html = " ".join(str(e.proto) for e in at.sidebar)
    for esperado in ("Reporte a Germán", "Codigos Dto.% Laboratorio/Proveed.", "Imprimí Cartel N°", "Equipo TI", "Escáner de precios"):
        assert esperado in html
    assert "Precios Equipo Mitre" not in html and "Consulta clientes" not in html and "Ingresar a App" not in html
    assert html.index("Reporte a Germán") < html.index("Codigos Dto.% Laboratorio/Proveed.") < html.index("Imprimí Cartel N°") \
        < html.index("Equipo TI")


def test_precios_equipo_mitre_entra_con_el_nombre_y_abre_sus_secciones(tmp_path, monkeypatch):
    """Edu, 19/12/2026: en ?consulta-precios, Perfu/Caja/Repo entran con su nombre; Omar/Germán/Silvia no entran por acá."""
    import seccion_precios
    llamadas = []
    original = seccion_precios._reloj
    monkeypatch.setattr(seccion_precios, "_reloj", lambda con_clima=False: llamadas.append(con_clima) or original(con_clima))
    at = AppTest.from_file(APP, default_timeout=60)
    at.secrets.update(clave_app="mostra", clave_omar="omar1", clave_precios="perfu")
    at.query_params["consulta-precios"] = ""
    at.run()
    llamadas.clear()
    assert not at.exception
    html = " ".join(str(e.proto) for e in at.sidebar)
    assert "Iniciá sesión" in html and "Codigos Dto.% Laboratorio/Proveed." in html
    personas = [o for p in at.pills if (p.key or "").startswith("pl_precios_entrar_") for o in p.options]
    assert personas and not any("Silvia" in o or "Yessi" in o or "Omar" in o or "Claudia" in o for o in personas)
    pill = next(p for p in at.pills if (p.key or "").startswith("pl_precios_entrar_") and any("Johana" in o or "Joha" in o for o in p.options))
    pill.set_value(next(o for o in pill.options if "Joha" in o)).run()
    assert not at.exception and at.session_state["persona_activa"] == "Johana"
    assert any("Bienvenido/a" in m.value and "Johana" in m.value for m in at.markdown)
    llamadas.clear()
    at.run()
    assert llamadas == [True]  # el reloj (con el contador de turno) sigue con la sesión iniciada
