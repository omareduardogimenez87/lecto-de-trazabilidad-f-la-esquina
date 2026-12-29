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
    assert planilla_simple.QUIENES_MOSTRADOR == ["Silvia", "Yessi", "Heber", "Fernanda", "Claudia", "Omar"]
    assert len(at.pills(key="pl_quien_0").options) == 4  # Ventas (con Omar); las farmacéuticas van en su propio grupo
    assert len(at.pills(key="pl_quien_1").options) == 2


def test_menu_con_lo_pedido(tmp_path, monkeypatch):
    at = _app(tmp_path, monkeypatch)
    at.pills(key="pl_quien_0").set_value("Silvia").run()  # primero iniciar sesión con el avatar (Edu, 24/12/2026)
    html = " ".join(str(e.proto) for e in at.sidebar)
    for esperado in ("Codigos Dto.% Laboratorio/Proveed.", "Equipo TI", "Escáner de precios"):
        assert esperado in html
    assert "Precios Equipo Mitre" not in html and "Consulta clientes" not in html and "Ingresar a App" not in html
    assert "Imprimí Cartel N°" not in html  # el cartel de ventas se imprime desde el reloj (Edu, 22/12/2026)
    assert html.index("Codigos Dto.% Laboratorio/Proveed.") < html.index("Equipo TI")  # Equipo TI debajo de los códigos (Edu, 27/12)


def test_precios_equipo_mitre_entra_con_el_nombre_y_abre_sus_secciones(tmp_path, monkeypatch):
    """Edu, 19/12/2026: en ?consulta-precios, Perfu/Caja/Repo entran con su nombre; Omar/Germán/Silvia no entran por acá."""
    at = AppTest.from_file(APP, default_timeout=60)
    at.secrets.update(clave_app="mostra", clave_omar="omar1", clave_precios="perfu")
    at.query_params["consulta-precios"] = ""
    at.run()
    assert not at.exception
    html = " ".join(str(e.proto) for e in at.sidebar)
    assert "Iniciar sesión" in html or any("Iniciar sesión" in m.value for m in at.markdown)  # primero pide iniciar sesión (Edu, 24/12/2026)
    personas = [o for p in at.pills if (p.key or "").startswith("pl_precios_entrar_") for o in p.options]
    assert personas and not any("Silvia" in o or "Yessi" in o or "Omar" in o or "Claudia" in o for o in personas)
    pill = next(p for p in at.pills if (p.key or "").startswith("pl_precios_entrar_") and any("Johana" in o or "Joha" in o for o in p.options))
    pill.set_value(next(o for o in pill.options if "Joha" in o)).run()
    assert not at.exception and at.session_state["persona_activa"] == "Johana"
    assert any("Bienvenido/a" in m.value and "Johana" in m.value for m in at.markdown)


def test_otro_pide_nombre_queda_una_semana_y_omar_decide(tmp_path, monkeypatch):
    """Edu, 26/12/2026: "Otro" (sin rostro, con ?) pide el nombre; queda como avatar 1 semana y Omar decide si sigue."""
    import otros_temporales
    from datetime import timedelta
    monkeypatch.setattr(registro, "ARCHIVO_OTROS", tmp_path / "otros.csv")
    at = _app(tmp_path, monkeypatch)
    opciones = [o for p in at.pills if (p.key or "").startswith("pl_quien_") for o in p.options]
    assert "Omar G." in opciones and "Otro" in opciones
    p = [p for p in at.pills if (p.key or "").startswith("pl_quien_") and "Otro" in p.options][0]
    p.set_value("Otro").run()
    assert any(t.key == "otro_nombre_texto" for t in at.text_input)  # pide el nombre
    [t for t in at.text_input if t.key == "otro_nombre_texto"][0].set_value("Marta").run()
    [b for b in at.button if b.key == "otro_guardar"][0].click().run()
    assert not at.exception
    assert at.session_state["pl_quien"] == "Marta"
    otros_temporales.olvidar()
    lista = otros_temporales.activos()
    assert [d["nombre"] for d in lista] == ["Marta"] and not lista[0]["vencido"]
    # pasada la semana, Omar ve la pregunta; "sigue" la renueva y "borrar" la saca
    viejo = (registro.ahora() - timedelta(days=8)).strftime(registro.FORMATO_FECHA)
    f = tmp_path / "otros.csv"
    f.write_text("id;fecha;nombre;accion\nx1;" + viejo + ";Luis;nuevo\n", encoding="utf-8")
    otros_temporales.olvidar()
    assert [d["nombre"] for d in otros_temporales.pendientes()] == ["Luis"]
    registro.anotar_otro("Luis", "sigue", "x1")
    otros_temporales.olvidar()
    assert otros_temporales.pendientes() == []
    registro.anotar_otro("Luis", "borrar", "x1")
    otros_temporales.olvidar()
    assert "Luis" not in otros_temporales.nombres()


def test_menu_de_omar_trae_iniciar_sesion_en_la_app_principal(tmp_path, monkeypatch):
    """Edu, 26/12/2026: solo Omar ve, en el ☰ de ?mostrador, el acceso a la app principal."""
    at = _app(tmp_path, monkeypatch)
    at.pills(key="pl_quien_0").set_value("Silvia B.").run()
    assert "app principal" not in " ".join(str(e.proto) for e in at.sidebar)
    at = _app(tmp_path, monkeypatch)  # otra sesión: ahora entra Omar
    at.pills(key="pl_quien_0").set_value("Omar G.").run()
    assert not at.exception
    assert "Iniciar sesión en la app principal" in " ".join(str(e.proto) for e in at.sidebar)


def test_menu_otros_links_en_mostrador_y_planilla_solo_para_omar(tmp_path, monkeypatch):
    """Edu, 26/12/2026: el ☰ trae un desplegable con los íconos de colores de los otros links; la Planilla, solo para Omar."""
    at = _app(tmp_path, monkeypatch)
    at.pills(key="pl_quien_0").set_value("Silvia B.").run()
    html = " ".join(str(e.proto) for e in at.sidebar)
    assert "Otros links" in html and "Mostrador Web" in html and "planilla-trazabilidad" not in html
    assert "otro-link" in html and "?mostrador\"" not in html.split("otros-links")[1]  # no se lista a sí mismo
    at = _app(tmp_path, monkeypatch)
    at.pills(key="pl_quien_0").set_value("Omar G.").run()
    assert "planilla-trazabilidad" in " ".join(str(e.proto) for e in at.sidebar)


def test_farmaceuticas_en_mostrador_ven_su_planilla_y_el_resto_no(tmp_path, monkeypatch):
    """Edu (26/12/2026): Fernanda y Claudia están en ?mostrador con su planilla completa y 📷/🖼️ arriba de la lista;
    Silvia y los demás no ven trazabilidad."""
    at = _app(tmp_path, monkeypatch)
    at.pills(key="pl_quien_1").set_value("Fernanda").run()
    assert not at.exception
    assert any("para revisar" in m.value for m in at.markdown)
    assert {"AAA111", "BBB222"} & {c.value for c in at.code}
    claves = [str(getattr(e, "key", "")) for e in at.main]
    assert [k for k in at.get("file_uploader")]  # 📷 y 🖼️ están
    orden = [str(e.proto) for e in at.main]
    assert min(i for i, t in enumerate(orden) if "Cámara" in t) < min(i for i, t in enumerate(orden) if "AAA111" in t or "BBB222" in t)
    at2 = _app(tmp_path, monkeypatch)
    at2.pills(key="pl_quien_0").set_value("Silvia B.").run()
    assert not any("para revisar" in m.value for m in at2.markdown)


def test_menu_de_mostrador_y_planilla_como_el_de_la_principal(tmp_path, monkeypatch):
    """Edu (27/12/2026): ☰ con "Entraste como", Menú, Control de trazabilidad marcado, Reportar a Germán, TI, Otros links
    y Salir, igual que la app principal."""
    for quien, grupo in (("Fernanda", "pl_quien_1"), ("Silvia B.", "pl_quien_0")):
        at = _app(tmp_path, monkeypatch)
        at.pills(key=grupo).set_value(quien).run()
        assert not at.exception
        textos = " ".join(str(e.proto) for e in at.sidebar)
        assert "☰ Menú" in textos and "Entraste como" in textos
        assert not any(b.key in ("menu_modo_trazabilidad", "menu_inicio_planilla") for b in at.sidebar.button)  # ya está en su planilla (Edu, 28/12/2026)
        assert not any("Reportar a Germán" in e.label for e in at.sidebar.get("expander"))  # lo reemplaza el chat flotante
        assert any("Otros links" in e.label for e in at.sidebar.get("expander"))
        assert any(b.key == "salir_planilla" for b in at.sidebar.button)


def test_cada_persona_tiene_el_mismo_avatar_en_todos_los_links():
    """Edu (27/12/2026): el mismo dibujo en todos los links donde aparece la persona (un solo usuarios.json)."""
    import links_propios as lp
    import planilla_simple as ps
    import quien_sos
    usuarios = quien_sos.cargar_usuarios()
    dibujos = quien_sos._dibujos(usuarios)
    por_link = (ps.QUIENES_MOSTRADOR, ps.QUIENES, lp.PERSONAS_WEB, lp.PERSONAS_CAJA, lp.PERSONAS_PRECIOS)
    for lista in por_link:
        for nombre in lista:
            assert nombre in usuarios and dibujos.get(nombre), nombre
    for nombre in set(ps.QUIENES_MOSTRADOR) & set(ps.QUIENES):  # Fernanda y Claudia: mostrador y planilla
        assert dibujos[nombre] == quien_sos._dibujos({nombre: usuarios[nombre]})[nombre]


def test_escaner_de_precios_se_abre_adentro_de_mostrador(tmp_path, monkeypatch):
    """Edu (27/12/2026): "Escáner de precios" del ☰ de Mostrador no manda al link de Precios ni pide el avatar otra vez."""
    at = _app(tmp_path, monkeypatch)
    at.pills(key="pl_quien_0").set_value("Silvia B.").run()
    assert not any("consulta-precios" in l.proto.url for l in at.sidebar.get("link_button"))
    at.sidebar.button(key="menu_escaner_precios").click().run()
    assert not at.exception
    assert at.session_state["pl_escaner"] and at.session_state["pl_quien"] == "Silvia"
    assert any("pistola" in str(getattr(e, "key", "")) for e in at.main) or at.get("text_input")  # el escáner está
    assert not any("Tocá tu nombre" in str(e.proto) for e in at.main)  # no vuelve a pedir quién sos
    at.sidebar.button(key="menu_inicio_planilla").click().run()  # 🏠 Inicio aparece solo mientras está en otra pantalla
    assert not at.exception and not at.session_state["pl_escaner"]
    assert not any(b.key == "menu_inicio_planilla" for b in at.sidebar.button)


def test_boton_flotante_del_chat_en_mostrador_y_planilla(tmp_path, monkeypatch):
    """Edu (27/12/2026): botón redondo flotante del chat con Germán en los links (no en el ☰); abre el chat con la persona que entró."""
    at = _app(tmp_path, monkeypatch)
    assert not any(b.key == "chat_flotante" for b in at.button)  # sin iniciar sesión no hay chat
    at.pills(key="pl_quien_0").set_value("Silvia B.").run()
    assert not any(b.key == "abrir_chat_german_menu" for b in at.sidebar.button)
    at.button(key="chat_flotante").click().run()
    assert not at.exception
    assert at.session_state["chat_g_abierto"] and at.session_state["pl_quien"] == "Silvia"
    assert any(t.key == "chat_g_txt" for t in at.text_input)  # el chat está abierto, sin pedir quién sos de nuevo
    assert not any("Tocá tu nombre" in str(e.proto) for e in at.main)
    at.button(key="chat_g_volver").click().run()
    assert not at.exception and not at.session_state["chat_g_abierto"]


def test_reportar_a_german_ya_no_esta_en_el_menu_de_los_links(tmp_path, monkeypatch):
    """Edu (27/12/2026): "Reportar a Germán" sale del ☰ de los links: lo reemplaza el chat flotante."""
    at = _app(tmp_path, monkeypatch)
    at.pills(key="pl_quien_0").set_value("Silvia B.").run()
    assert not [b for b in at.sidebar.button if (b.key or "").startswith("menu_reporte_pl")]
    assert not any("Reportar a Germán" in str(e.proto) for e in at.sidebar)
    assert any(b.key == "chat_flotante" for b in at.button)


def test_flechita_siempre_visible_en_los_desplegables(tmp_path, monkeypatch):
    """Edu (27/12/2026): todos los desplegables llevan una flechita a la derecha (abajo cerrado, arriba abierto)."""
    at = _app(tmp_path, monkeypatch)
    css = " ".join(m.value for m in at.markdown)
    assert '[data-testid="stExpander"] summary::after' in css and "details[open] > summary::after" in css


def test_finalizar_chat_pregunta_si_hay_reporte_sin_enviar(tmp_path, monkeypatch):
    """Edu (27/12/2026): "Finalizar chat" cierra el panel y el próximo chat arranca de cero; si hay un reporte a medio cargar,
    antes pregunta (Enviar a Germán / Descartar / Seguir). La flecha solo minimiza y guarda lo escrito."""
    at = _app(tmp_path, monkeypatch)
    at.pills(key="pl_quien_0").set_value("Silvia B.").run()
    at.button(key="chat_flotante").click().run()
    at.session_state["chat_g_txt"] = "borrador"
    at.button(key="chat_g_volver").click().run()  # minimizar
    at.button(key="chat_flotante").click().run()
    assert at.text_input(key="chat_g_txt").value == "borrador"
    at.button(key="chat_g_fin").click().run()  # sin reporte empezado: cierra directo
    assert not at.exception and not at.session_state["chat_g_abierto"] and "chat_g" not in at.session_state
    at.button(key="chat_flotante").click().run()
    at.button(key="chat_g_t6").click().run()  # "Otro": ya hay un reporte empezado
    at.button(key="chat_g_fin").click().run()
    assert at.session_state["chat_g_abierto"] and at.session_state["chat_g_fin_pregunta"]
    assert any(b.key == "chat_g_t_fin_descartar" for b in at.button) and any(b.key == "chat_g_t_fin_seguir" for b in at.button)
    at.button(key="chat_g_t_fin_seguir").click().run()
    assert at.session_state["chat_g_abierto"] and not at.session_state["chat_g_fin_pregunta"]
    at.button(key="chat_g_fin").click().run()
    at.button(key="chat_g_t_fin_descartar").click().run()
    assert not at.exception and not at.session_state["chat_g_abierto"] and "chat_g" not in at.session_state


def test_cambiar_quien_escribe_en_el_chat_sin_ver_lo_privado(tmp_path, monkeypatch):
    """Edu (27/12/2026): en el saludo, "¿No sos X? Cambiar" elige otra persona del link; el reporte va a su nombre y no se ve
    el historial ni las respuestas de Germán de quien tiene la sesión."""
    import chat_german
    monkeypatch.setattr(chat_german, "_historial_html", lambda *a, **k: "<details>REPORTE PRIVADO</details>")
    at = _app(tmp_path, monkeypatch)
    at.pills(key="pl_quien_0").set_value("Silvia B.").run()
    at.button(key="chat_flotante").click().run()
    assert any("REPORTE PRIVADO" in str(e.proto) for e in at.main)  # a Silvia sí se lo muestra
    at.button(key="chat_g_quien_cambiar").click().run()
    assert at.button(key="chat_g_quien_Yessi")
    at.button(key="chat_g_quien_Yessi").click().run()
    assert not at.exception
    assert at.session_state["chat_g_otra"] == "Yessi"
    texto = " ".join(str(e.proto) for e in at.main)
    assert "REPORTE PRIVADO" not in texto
    assert "Hola Yesica" in texto
    assert "Tus reportes anteriores no se muestran" in texto
    assert at.session_state["pl_quien"] == "Silvia"  # la sesión sigue siendo de Silvia
    at.button(key="chat_g_fin").click().run()  # finalizar: el cambio se olvida
    assert "chat_g_otra" not in at.session_state


def test_chat_dictado_de_corrido_con_tarjeta_para_verificar(tmp_path, monkeypatch):
    """Edu (27/12/2026): una frase en cualquier orden se separa en campos, queda una tarjeta para verificar y se corrige hablando."""
    at = _app(tmp_path, monkeypatch)
    at.pills(key="pl_quien_0").set_value("Silvia B.").run()
    at.button(key="chat_flotante").click().run()
    at.text_input(key="chat_g_txt").set_value("Faltante. El ID es 41495, en Zafiro figuran 7 y en físico tengo 3.").run()
    assert not at.exception and at.session_state["chat_g"]["paso"] == "verificar"
    texto = " ".join(str(e.proto) for e in at.main)
    assert "BAYASPIRINA" in texto and "Faltan <b>4</b>" in texto
    at.text_input(key="chat_g_txt").set_value("No, el físico es 5.").run()
    assert at.session_state["chat_g"]["dict"]["items"][0]["faltan"] == 2
    at.button(key="chat_g_d_ok").click().run()
    e = at.session_state["chat_g"]
    assert e["paso"] == "confirmar" and e["prod"]["id"] == "0000041495" and e["prod"]["no_encontrado"] == "2"
    assert e["prod"]["cantidad"] == "7" and "Stock físico 5" in e["prod"]["otros"]


def test_chat_reclamo_de_haberes_por_dictado_es_solo_horas(tmp_path, monkeypatch):
    at = _app(tmp_path, monkeypatch)
    at.pills(key="pl_quien_0").set_value("Silvia B.").run()
    at.button(key="chat_flotante").click().run()
    at.text_input(key="chat_g_txt").set_value("En el recibo de sueldo me figuran 12 horas extras y en realidad trabajé 2 domingos, 2 feriados, "
                                             "suman 32 horas, 16 de los domingos y 16 de los feriados.").run()
    assert not at.exception and at.session_state["chat_g"]["dict"]["dif"] == 20
    at.button(key="chat_g_d_ok").click().run()
    e = at.session_state["chat_g"]
    assert e["paso"] == "confirmar" and "haberes" in e["tipo"] and "Diferencia: 20 horas" in e["mensaje"]
    assert "$" not in e["mensaje"]  # solo horas: nada de plata


def test_chat_texto_libre_se_ofrece_como_otro_y_se_puede_editar(tmp_path, monkeypatch):
    """Edu (27/12/2026): "Pruebas" a mano ya no da "No te entendí": ofrece mandarlo como Otro; y en el resumen hay ✏️ Editar."""
    at = _app(tmp_path, monkeypatch)
    at.pills(key="pl_quien_0").set_value("Silvia B.").run()
    at.button(key="chat_flotante").click().run()
    at.text_input(key="chat_g_txt").set_value("Pruebas").run()
    assert at.button(key="chat_g_libre_si") and at.session_state["chat_g"]["libre"] == "Pruebas"
    at.button(key="chat_g_libre_si").click().run()
    e = at.session_state["chat_g"]
    assert e["paso"] == "confirmar" and "Otro" in e["tipo"] and e["mensaje"] == "Pruebas"
    at.button(key="chat_g_editar").click().run()  # el mensaje vuelve a la caja, sin repetir los pasos
    assert at.session_state["chat_g"]["paso"] == "mensaje" and at.session_state["chat_g_txt"] == "Pruebas"
    at.text_input(key="chat_g_txt").set_value("Pruebas de edición").run()
    assert at.session_state["chat_g"]["paso"] == "confirmar" and at.session_state["chat_g"]["mensaje"] == "Pruebas de edición"


def test_chat_editar_un_faltante_vuelve_a_la_tarjeta(tmp_path, monkeypatch):
    at = _app(tmp_path, monkeypatch)
    at.pills(key="pl_quien_0").set_value("Silvia B.").run()
    at.button(key="chat_flotante").click().run()
    at.text_input(key="chat_g_txt").set_value("Faltante. El ID es 41495, en Zafiro figuran 7 y en físico tengo 3.").run()
    at.button(key="chat_g_d_ok").click().run()
    assert at.session_state["chat_g"]["paso"] == "confirmar"
    at.button(key="chat_g_editar").click().run()
    e = at.session_state["chat_g"]
    assert e["paso"] == "verificar" and e["dict"]["items"][0]["nombre"].startswith("BAYASPIRINA") and e["dict"]["items"][0]["zafiro"] == "7"
    at.button(key="chat_g_d_ok").click().run()
    assert at.session_state["chat_g"]["paso"] == "confirmar" and at.session_state["chat_g"]["prod"]["id"] == "0000041495"


def test_chat_editar_tocando_una_burbuja(tmp_path, monkeypatch):
    at = _app(tmp_path, monkeypatch)
    at.pills(key="pl_quien_0").set_value("Silvia B.").run()
    at.button(key="chat_flotante").click().run()
    at.text_input(key="chat_g_txt").set_value("Sugerencia").run()
    e = at.session_state["chat_g"]
    if e["paso"] == "tipo":
        at.button(key="chat_g_libre_si").click().run() if "libre" in e else None
    e = at.session_state["chat_g"]
    i = sorted(s["hi"] for s in e["pila"])[0]
    assert e["hist"][i][0] == "yo" and at.button(key=f"chat_g_eb_{i}")
    at.button(key=f"chat_g_eb_{i}").click().run()
    e = at.session_state["chat_g"]
    if e.get("editar_i") is not None:
        at.button(key="chat_g_eb_si").click().run()
        e = at.session_state["chat_g"]
    assert len(e["hist"]) <= i + 1 and e["hist"][-1][0] == "bot" and "corregilo" in e["hist"][-1][1]


def _dictar(tmp_path, monkeypatch, frase):
    at = _app(tmp_path, monkeypatch)
    at.pills(key="pl_quien_0").set_value("Silvia B.").run()
    at.button(key="chat_flotante").click().run()
    at.text_input(key="chat_g_txt").set_value(frase).run()
    return at, at.session_state["chat_g"]


def test_dictado_natural_faltante_sobrante_reposicion(tmp_path, monkeypatch):
    at, e = _dictar(tmp_path, monkeypatch, "Cargá en faltantes Bayaspirina por 30, en Zafiro hay 7 y físico 3")
    it = e["dict"]["items"][0]
    assert e["paso"] == "verificar" and e["dict"]["tipo"] == "faltante" and it["nombre"].startswith("BAYASPIRINA") and it["faltan"] == 4
    at, e = _dictar(tmp_path, monkeypatch, "Anotame un sobrante de Bayaspirina por 30, en Zafiro 3 y físico 7")
    assert e["dict"]["tipo"] == "sobrante" and e["dict"]["items"][0]["sobran"] == 4
    at, e = _dictar(tmp_path, monkeypatch, "Pedí reposición de Bayaspirina por 30")
    assert e["dict"]["tipo"] == "reposicion" and e["dict"]["items"][0]["nombre"].startswith("BAYASPIRINA")


def test_dictado_natural_nombre_con_varias_presentaciones_y_dato_que_falta(tmp_path, monkeypatch):
    at, e = _dictar(tmp_path, monkeypatch, "Me falta Bayaspirina")
    assert e["paso"] == "verificar" and e["dict"]["tipo"] == "faltante" and e["dict"]["items"][0]["estado"] == "elegir"
    import dictado
    assert dictado.pendientes(e["dict"])  # pregunta lo que falta, sin perder lo dictado


def test_dictado_natural_haberes_sugerencia_e_insumos(tmp_path, monkeypatch):
    at, e = _dictar(tmp_path, monkeypatch, "Tengo un reclamo de haberes, me figuran 12 horas extras, trabajé 32, 16 de domingos y 16 de feriados")
    assert e["dict"]["clase"] == "haberes" and e["dict"]["dif"] == 20
    at, e = _dictar(tmp_path, monkeypatch, "Tengo una sugerencia: poner más sillas en la espera")
    assert e["paso"] == "confirmar" and "Sugerencia" in e["tipo"] and e["mensaje"] == "poner más sillas en la espera"
    at, e = _dictar(tmp_path, monkeypatch, "Pedido de insumos: bolsas chicas y cinta")
    assert e["paso"] == "confirmar" and "insumos" in e["tipo"].lower() and e["mensaje"].startswith("bolsas chicas")


def test_dictado_natural_sin_tipo_claro_pregunta_el_tipo_sin_perder_lo_dictado(tmp_path, monkeypatch):
    at, e = _dictar(tmp_path, monkeypatch, "Bayaspirina por 30, en Zafiro hay 7 y físico 3")
    assert e["paso"] == "verificar" and e["dict"]["tipo"] in (None, "faltante") and e["dict"]["items"][0]["nombre"].startswith("BAYASPIRINA")


def test_dictado_con_duda_de_tipo_pregunta_con_botones_sin_perder_lo_dictado(tmp_path, monkeypatch):
    at, e = _dictar(tmp_path, monkeypatch, "Falta Bayaspirina por 30, pedí más")
    assert e["paso"] == "verificar" and e["dict"]["tipo"] is None and set(e["dict"]["duda_tipos"]) == {"faltante", "reposicion"}
    assert at.button(key="chat_g_dt_faltante") and at.button(key="chat_g_dt_reposicion") and "chat_g_dt_sobrante" not in [b.key for b in at.button]
    at.button(key="chat_g_dt_reposicion").click().run()
    e = at.session_state["chat_g"]
    assert e["dict"]["tipo"] == "reposicion" and e["dict"]["items"][0]["nombre"].startswith("BAYASPIRINA")


def test_chat_pregunta_donde_cargar_con_botones_y_no_pierde_lo_dictado(tmp_path, monkeypatch):
    at, e = _dictar(tmp_path, monkeypatch, "Germán, ¿cuándo cobramos?")
    assert e["duda"]["opciones"] == ["haberes", "otro"] and at.button(key="chat_g_dd_haberes") and at.button(key="chat_g_dd_otro")
    at.button(key="chat_g_dd_otro").click().run()
    e = at.session_state["chat_g"]
    assert e["paso"] == "confirmar" and "Otro" in e["tipo"] and "cobramos" in e["mensaje"]


def test_chat_ausencia_no_se_carga_como_faltante(tmp_path, monkeypatch):
    at, e = _dictar(tmp_path, monkeypatch, "faltó Silvia hoy")
    assert e["paso"] == "confirmar" and "Otro" in e["tipo"]


def test_menu_de_mostrador_trae_gestion_de_precios_sin_lo_de_omar(tmp_path, monkeypatch):
    """29/12/2026: Silvia ve Gestión de Precios con sus herramientas; confirmar/dudosos/archivo quedan solo para Omar."""
    import datetime
    import seccion_precios
    monkeypatch.setattr(seccion_precios, "hoy", lambda: datetime.date(2026, 12, 29))
    at = _app(tmp_path, monkeypatch)
    at.pills(key="pl_quien_0").set_value("Silvia").run()
    html = " ".join(str(e.proto) for e in at.sidebar)
    assert "Gestión de Precios" in html and "Escanear y armar carteles" in html
    for solo_omar in ("Dudosos a confirmar", "Lista a confirmar", "Productos sin precio"):
        assert solo_omar not in html
    assert "Ofertas que subieron de precio · 29/12" in html  # con la fecha del cruce, primero (Edu, 29/12/2026)
    assert html.index("Ofertas que subieron de precio") < html.index("Escanear y armar carteles")


def test_flecha_de_otra_ventana_se_esconde_en_la_app_instalada():
    """La ↗ (target=_blank) abría Chrome desde la app instalada de Windows: ahí no se muestra."""
    fuente = (Path(APP)).read_text(encoding="utf-8")
    assert "(display-mode: standalone)" in fuente and ".abrir-vent { display: none !important; }" in fuente


def test_imprimir_los_44_anda_tambien_en_mostrador(tmp_path, monkeypatch):
    import datetime
    import seccion_precios
    monkeypatch.setattr(seccion_precios, "hoy", lambda: datetime.date(2026, 12, 29))
    at = _app(tmp_path, monkeypatch)
    at.pills(key="pl_quien_0").set_value("Silvia").run()
    at.button(key="menu_herr_pl_reimprimir").click().run()
    assert not at.exception
    claves = {b.key for b in at.button}
    assert {"reimprimir_imprimir_todos", "reimprimir_imprimir_todos_a4", "reimprimir_imprimir_todos_a4c"} <= claves
    assert not any("Dudosos a confirmar" in str(e.proto) for e in at.sidebar)
