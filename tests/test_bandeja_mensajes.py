"""Redactar y Enviados de la bandeja de Germán (Edu, 27/12/2026)."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

import chat_german as cg

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def _preparar(tmp_path, monkeypatch):
    from lector import registro

    monkeypatch.setattr(registro, "_planilla", None)
    monkeypatch.setattr(registro, "ARCHIVO_PEDIDOS", tmp_path / "pedidos.csv")
    monkeypatch.setattr(registro, "ARCHIVO_MENSAJES", tmp_path / "mensajes.csv")
    cg._mis_pedidos.clear()
    cg._mis_mensajes.clear()
    return registro


def test_mensaje_a_una_persona_a_un_sector_y_a_todos(tmp_path, monkeypatch):
    registro = _preparar(tmp_path, monkeypatch)
    assert registro.mandar_mensaje("persona", "Silvia Beltrán", "  ") is None  # sin texto no se manda
    registro.mandar_mensaje("persona", "Silvia Beltrán", "Entrás a las 9", "Horario")
    registro.mandar_mensaje("sector", "Ventas", "Anoten los faltantes")
    registro.mandar_mensaje("todos", "", "Feliz año")
    para = lambda nombre, puesto: [m["mensaje"] for m in registro.mensajes_de(nombre, puesto).to_dict("records")]
    assert para("Silvia Beltrán", "Ventas") == ["Feliz año", "Anoten los faltantes", "Entrás a las 9"]
    assert para("Yesica Guzmán", "Ventas") == ["Feliz año", "Anoten los faltantes"]
    assert para("Claudia Spinatto", "Farmacéutica") == ["Feliz año"]


def test_campanita_de_mensajes_se_apaga_al_leerlos_y_se_ve_en_el_chat(tmp_path, monkeypatch):
    registro = _preparar(tmp_path, monkeypatch)
    m = registro.mandar_mensaje("persona", "Silvia Beltrán", "Entrás a las 9", "Horario")
    assert [x["id"] for x in cg.mensajes_sin_leer("Silvia Beltrán", "Ventas")] == [m["id"]]
    assert cg.mensajes_sin_leer("Yesica Guzmán", "Ventas") == []
    html = cg._mensajes_html("Silvia Beltrán", "Ventas", {m["id"]})
    assert "Entrás a las 9" in html and "Horario" in html and "NUEVO" in html
    registro.marcar_leidos_mensajes([m["id"]], "Silvia Beltrán")
    cg._mis_mensajes.clear()
    assert cg.mensajes_sin_leer("Silvia Beltrán", "Ventas") == []


def test_german_redacta_desde_la_bandeja_y_lo_ve_en_enviados(tmp_path, monkeypatch):
    registro = _preparar(tmp_path, monkeypatch)
    registro.guardar_pedido("Yesica Guzmán", "🚫 Faltante", "No hay Tafirol", "Ventas")
    at = AppTest.from_file(APP, default_timeout=60)
    at.secrets["clave_german"] = "roc"
    at.session_state["german_ok"] = True
    at.session_state["modo_german"] = True
    at.run()
    assert not at.exception
    at.button(key="nav_redactar").click().run()
    assert at.button(key="redactar_enviar").disabled  # falta elegir a quién
    at.selectbox(key="redactar_persona").select("Silvia Beltrán")
    at.text_area(key="redactar_texto").input("Entrás a las 9")
    at.run()
    at.button(key="redactar_enviar").click().run()
    assert not at.exception
    mensajes = registro.leer_mensajes()
    assert list(mensajes["para"]) == ["Silvia Beltrán"] and list(mensajes["mensaje"]) == ["Entrás a las 9"]
    assert any("Mensaje enviado a Silvia Beltrán" in i.value for i in at.info)
    assert any("env-fila" in m.value and "Entrás a las 9" in m.value for m in at.markdown)  # ya está en Enviados
    # contestar un reporte también aparece en Enviados
    at.button(key="nav_recibidos").click().run()
    id_ = registro.leer_pedidos().loc[0, "id"]
    at.button(key=f"resp_rapida_{id_}_1").click().run()
    at.button(key="nav_enviados").click().run()
    assert any("Para: Yesica G." in m.value and "Ya lo pedí" in m.value for m in at.markdown)
