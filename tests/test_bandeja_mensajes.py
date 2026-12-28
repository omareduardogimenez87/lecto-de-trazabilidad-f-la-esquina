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
    at.checkbox(key=f"rapida_{id_}_1").check()
    at.button(key=f"guardar_{id_}").click().run()  # lo tildado se manda recién con el botón final
    at.button(key="nav_enviados").click().run()
    assert any("Para: Yesica G." in m.value and "Ya lo pedí" in m.value for m in at.markdown)


def test_entendido_charla_y_recordatorio(tmp_path, monkeypatch):
    registro = _preparar(tmp_path, monkeypatch)
    aviso = registro.mandar_mensaje("sector", "Ventas", "Anoten los faltantes", "Aviso")
    faltan = registro.faltan_entender(registro.leer_mensajes().iloc[0])
    assert "Silvia Beltrán" in faltan and "Yesica Guzmán" in faltan
    registro.marcar_entendido(aviso["id"], "Silvia Beltrán")
    assert "Silvia Beltrán" not in registro.faltan_entender(registro.leer_mensajes().iloc[0])
    # el recordatorio vuelve a prender la campanita solo a los que faltan, y una sola vez por día
    registro.marcar_leidos_mensajes([aviso["id"]], "Yesica Guzmán")
    assert registro.recordar_mensaje(aviso["id"]) == len(faltan) - 1  # Silvia ya había tocado Entendido
    assert registro.recordar_mensaje(aviso["id"]) == 0
    fila = registro.leer_mensajes().iloc[0]
    assert "Yesica Guzmán" not in fila["leido_por"] and "Silvia Beltrán" in fila["leido_por"]
    # charla de ida y vuelta con una sola persona
    m = registro.mandar_mensaje("persona", "Silvia Beltrán", "¿Podés el sábado?")
    assert registro.contestar_mensaje(m["id"], "Silvia Beltrán", "Sí, puedo")
    assert registro.lineas_de_charla(registro.leer_mensajes().iloc[1]["charla"])[0][1:] == ("Silvia Beltrán", "Sí, puedo")
    registro.marcar_leidos_mensajes([m["id"]], "Silvia Beltrán")
    registro.contestar_mensaje(m["id"], "Germán", "Dale, gracias", de_german=True, persona="Silvia Beltrán")
    cg._mis_mensajes.clear()
    assert m["id"] in [x["id"] for x in cg.mensajes_sin_leer("Silvia Beltrán", "Ventas")]  # le vuelve a sonar la campanita
    assert "Sí, puedo" in cg._mensajes_html("Silvia Beltrán", "Ventas", set()) and "Dale, gracias" in cg._mensajes_html("Silvia Beltrán", "Ventas", set())


def test_estrella_buscador_y_resolver_varios(tmp_path, monkeypatch):
    registro = _preparar(tmp_path, monkeypatch)
    a = registro.guardar_pedido("Yesica Guzmán", "🚫 Faltante", "No hay Tafirol", "Ventas")
    b = registro.guardar_pedido("Silvia Beltrán", "💡 Sugerencia", "Cartel de turnos", "Ventas")
    c = registro.guardar_pedido("Claudia Spinatto", "⚠️ Incidencia", "Heladera 9 grados", "Farmacéutica")
    at = AppTest.from_file(APP, default_timeout=60)
    at.secrets["clave_german"] = "roc"
    at.session_state["german_ok"] = True
    at.session_state["modo_german"] = True
    at.run()
    assert not at.exception
    # ⭐ para ver después: aparece en su carpeta
    estrella = next(x for x in at.checkbox if (x.key or "").startswith("estrella_"))
    estrella.check()
    at.button(key="guardar_" + estrella.key.split("_", 1)[1]).click().run()
    assert "Para ver después  1" in at.button(key="nav_estrella").label
    # 🔎 buscador
    at.button(key="nav_recibidos").click().run()
    at.text_input(key="buscar_vg_bandeja").input("silvia").run()
    assert [x.key for x in at.button if (x.key or "").startswith("fila_")] == [f"fila_sel_{b['id']}"]
    at.text_input(key="buscar_vg_bandeja").input("").run()
    # ☑️ elegir varios y pasarlos juntos a Resueltos
    # tocando el redondel de un reporte empieza a elegir varios (como en Gmail); arriba dice «2 elegidos»
    at.button(key=f"av_{a['id']}").click().run()
    assert any("1 elegido" in m.value for m in at.markdown)
    at.button(key=f"fila_{c['id']}").click().run()  # ya eligiendo, tocar otro fila lo suma
    assert any("2 elegidos" in m.value for m in at.markdown)
    at.button(key="multi_resolver").click().run()
    estados = dict(zip(registro.leer_pedidos()["id"], registro.leer_pedidos()["estado"]))
    assert estados[a["id"]] == registro.FINALIZADO and estados[c["id"]] == registro.FINALIZADO and estados[b["id"]] != registro.FINALIZADO
    assert "Resueltos  2" in at.button(key="nav_finalizados").label


def test_guardar_todo_junto_falla_sin_perder_lo_tildado_y_vuelve_a_la_lista(tmp_path, monkeypatch):
    """Edu, 27/12/2026: un solo botón guarda respuesta + estado + proceso; si falla, se queda con lo tildado y avisa."""
    registro = _preparar(tmp_path, monkeypatch)
    p = registro.guardar_pedido("Yesica Guzmán", "🚫 Faltante", "No hay Tafirol", "Ventas")
    at = AppTest.from_file(APP, default_timeout=60)
    at.secrets["clave_german"] = "roc"
    at.session_state["german_ok"] = True
    at.session_state["modo_german"] = True
    at.session_state["bandeja_abierto"] = True
    at.run()
    id_ = p["id"]
    original = registro.resolver_reporte
    monkeypatch.setattr(registro, "resolver_reporte", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("Google ocupado")))
    at.checkbox(key=f"rapida_{id_}_1").check()
    at.radio(key=f"queda_{id_}").set_value("🔧 En proceso")
    at.button(key=f"guardar_{id_}").click().run()
    assert any("No se pudo guardar" in e.value for e in at.error)
    assert registro.leer_pedidos().loc[0, "estado"] == registro.NUEVO  # no se guardó nada
    assert at.checkbox(key=f"rapida_{id_}_1").value is True  # y lo tildado sigue ahí
    monkeypatch.setattr(registro, "resolver_reporte", original)
    at.button(key=f"guardar_{id_}").click().run()  # reintenta
    fila = registro.leer_pedidos().loc[0]
    assert (fila["respuesta"], fila["estado"]) == ("Ya lo pedí", registro.EN_PROCESO)
    assert at.session_state["bandeja_abierto"] is False  # volvió solo a la lista


def test_formulario_en_tres_pasos_que_se_pliegan(tmp_path, monkeypatch):
    """Edu, 27/12/2026: Respuesta, Marcas y ¿Cómo queda?; el plegado lo hace el navegador (SCRIPT_PASOS) y todos son opcionales."""
    registro = _preparar(tmp_path, monkeypatch)
    p = registro.guardar_pedido("Yesica Guzmán", "🚫 Faltante", "No hay Tafirol", "Ventas")
    at = AppTest.from_file(APP, default_timeout=60)
    at.secrets["clave_german"] = "roc"
    at.session_state["german_ok"] = True
    at.session_state["modo_german"] = True
    at.run()
    assert not at.exception
    assert len([m for m in at.markdown if m.value.startswith('<div class="paso-cab"')]) == 3
    # sin tocar ningún paso se puede guardar (un «gracias» sale en dos toques: tildar y guardar)
    at.checkbox(key=f"rapida_{p['id']}_4").check()
    at.button(key=f"guardar_{p['id']}").click().run()
    assert registro.leer_pedidos().loc[0, "respuesta"] == "Gracias, listo"
    import seccion_german
    assert "__pasosGerman" in seccion_german.SCRIPT_PASOS


def test_orden_por_fecha_como_gmail_y_atrasados_el_que_mas_espera():
    import pandas as pd
    import seccion_german
    from lector import registro
    ahora = registro.ahora()
    fecha = lambda h: (ahora - __import__("datetime").timedelta(hours=h)).strftime(registro.FORMATO_FECHA)
    df = pd.DataFrame({"id": ["viejo", "nuevo", "medio"], "fecha": [fecha(60), fecha(1), fecha(10)]})
    assert list(seccion_german._orden_de_la_lista(df, "recibidos")["id"]) == ["nuevo", "medio", "viejo"]
    assert list(seccion_german._orden_de_la_lista(df, "atrasados")["id"]) == ["viejo", "medio", "nuevo"]


def test_toda_la_tarjeta_es_tocable():
    """Bug del 28/12: el botón invisible de la tarjeta medía solo 16 px de ancho y solo respondía el redondel."""
    import seccion_german
    regla = [r for r in seccion_german.ESTILO_LISTA.split("}") if 'st-key-fila_' in r][0]
    assert "width: 100% !important" in regla and "height: 100% !important" in regla
