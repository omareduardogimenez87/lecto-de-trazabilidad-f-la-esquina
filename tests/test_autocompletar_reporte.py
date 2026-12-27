"""Reportes de faltante / reposición: ID y código solo con números, sugerencias del nombre y autocompletado (Edu, 27/12/2026)."""

from pathlib import Path

from streamlit.testing.v1 import AppTest


APP = str(Path(__file__).resolve().parent.parent / "app.py")
BAYA = {"ean": "7790375001111", "producto": "BAYASPIRINA", "presentacion": "FORTE CPR X 10", "laboratorio": "BAYER", "precio": 1.0, "fecha": ""}
BAYA2 = {"ean": "7790375002222", "producto": "BAYASPIRINA", "presentacion": "CPR X 20", "laboratorio": "BAYER", "precio": 1.0, "fecha": ""}


def _zafiro_falso(monkeypatch):
    from lector import zafiro

    por_codigo = {BAYA["ean"]: ("0000011111", BAYA), BAYA2["ean"]: ("0000022222", BAYA2)}
    por_id = {v[0].lstrip("0"): v[1] for v in por_codigo.values()}
    monkeypatch.setattr(zafiro, "buscar", lambda t, maximo=8: [z for _, z in por_codigo.values()
                                                              if all(p in (z["producto"] + " " + z["presentacion"]).lower() for p in t.lower().split())][:maximo])
    monkeypatch.setattr(zafiro, "ficha", lambda c: por_codigo.get(c, (None, None))[1] or por_id.get(str(c).lstrip("0")))
    monkeypatch.setattr(zafiro, "id_interno", lambda c: por_codigo.get(c, ("", None))[0])


def _abrir():
    at = AppTest.from_file(APP, default_timeout=60)
    at.session_state["modo_german"] = True
    at.run()
    from tests.test_app import tocar  # noqa: PLC0415
    tocar(at, "pedido_de", "Omar").run()
    at.pills(key="pedido_tipo").set_value("🚫 Faltante").run()
    return at


def test_id_y_codigo_solo_numeros(monkeypatch):
    _zafiro_falso(monkeypatch)
    at = _abrir()
    at.text_input(key="repo_id_0").input("00A44-505x").run()
    at.text_input(key="repo_codigo_0").input("77ab90").run()
    assert not at.exception
    assert at.text_input(key="repo_id_0").value == "0044505" and at.text_input(key="repo_codigo_0").value == "7790"


def test_codigo_exacto_completa_nombre_e_id(monkeypatch):
    _zafiro_falso(monkeypatch)
    at = _abrir()
    at.text_input(key="repo_codigo_0").input(BAYA["ean"]).run()
    assert at.text_input(key="repo_nombre_0").value == "BAYASPIRINA FORTE CPR X 10"
    assert at.text_input(key="repo_id_0").value == "0000011111"
    # un código que no existe no inventa nada y avisa
    at2 = _abrir()
    at2.text_input(key="repo_codigo_0").input("1234567890123").run()
    assert at2.text_input(key="repo_nombre_0").value == "" and any("No encontré ese código" in c.value for c in at2.caption)


def test_id_exacto_completa_nombre_y_codigo_sin_pisar_lo_escrito(monkeypatch):
    _zafiro_falso(monkeypatch)
    at = _abrir()
    at.text_input(key="repo_nombre_0").input("Aspirina de la heladera").run()
    at.text_input(key="repo_id_0").input("22222").run()
    assert at.text_input(key="repo_nombre_0").value == "Aspirina de la heladera"  # el nombre escrito a mano no se pisa
    assert at.text_input(key="repo_codigo_0").value == BAYA2["ean"]


def test_sugerencia_completa_y_cambiar_el_nombre_borra_lo_completado(monkeypatch):
    _zafiro_falso(monkeypatch)
    at = _abrir()
    at.text_input(key="repo_nombre_0").input("bayaspirina").run()
    sugeridas = [b.key for b in at.button if (b.key or "").startswith("repo_sug_0_")]
    assert len(sugeridas) == 2  # todas las Bayaspirina
    at.button(key=f"repo_sug_0_{BAYA['ean']}").click().run()
    assert (at.text_input(key="repo_id_0").value, at.text_input(key="repo_codigo_0").value) == ("0000011111", BAYA["ean"])
    at.text_input(key="repo_nombre_0").input("Otra cosa").run()  # cambió el nombre: lo completado ya no corresponde
    assert at.text_input(key="repo_id_0").value == "" and at.text_input(key="repo_codigo_0").value == ""
    assert any("Cambiaste el nombre" in c.value for c in at.caption)


def test_nombre_a_mano_sin_elegir_sugerencia_no_completa_nada(monkeypatch):
    _zafiro_falso(monkeypatch)
    at = _abrir()
    at.text_input(key="repo_nombre_0").input("bayaspirina").run()
    assert at.text_input(key="repo_id_0").value == "" and at.text_input(key="repo_codigo_0").value == ""
    assert at.text_input(key="repo_nombre_0").value == "bayaspirina"
