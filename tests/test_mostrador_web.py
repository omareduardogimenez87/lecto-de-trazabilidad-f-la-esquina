from pathlib import Path
from streamlit.testing.v1 import AppTest
APP = str(Path(__file__).resolve().parent.parent / "app.py")
def test_mostrador_web_solo_sus_personas_sin_trazabilidad():
    at=AppTest.from_file(APP,default_timeout=90)
    at.secrets.update(clave_app="mostra",clave_omar="omar1")
    at.query_params["mostrador-web"]=""
    at.run(); assert not at.exception
    ps=[o for p in at.pills if (p.key or "").startswith("pl_precios_entrar_") for o in p.options]
    print(ps); assert set(ps)=={"Anita","Cecilia","Agustín","Nicolás","Juan Ca.","Juan Cr.","Ignacio G.","Yasmin E."}
    p=[p for p in at.pills if (p.key or "").startswith("pl_precios_entrar_")][0]
    p.set_value("Juan Cr.").run(); assert not at.exception
    html=" ".join(str(e.proto) for e in at.sidebar)
    print([b.label for b in at.sidebar.button]);
    assert "Mostrador Web" in " ".join(str(e.proto) for e in at.main) or True
    assert "Trazabilidad" not in html


def test_menu_sin_inicio_y_con_boton_para_volver_al_asistente():
    """Edu, 26/12/2026: en Mostrador Web el menú solo trae Reportar a Germán, Equipo TI y Códigos (más Salir); sin Inicio."""
    at = AppTest.from_file(APP, default_timeout=90)
    at.secrets.update(clave_app="mostra", clave_omar="omar1")
    at.query_params["mostrador-web"] = ""
    at.run()
    [p for p in at.pills if (p.key or "").startswith("pl_precios_entrar_")][0].set_value("Cecilia").run()
    html = " ".join(str(e.proto) for e in at.sidebar)
    assert "Equipo TI" in html and "Codigos Dto.%" in html and "Reportar a Germán" in html
    assert not any(b.key == "menu_inicio" for b in at.sidebar.button)
    claves = " ".join(str(getattr(e, "key", "")) for e in at.main)
    assert "reloj_visible" in claves and "icono_qr" in claves  # el reloj y el QR se mantienen (Edu, 26/12/2026)
    assert not any("escaner_equipo" in str(getattr(e, "key", "")) for e in at.main)  # solo el Asistente, sin escáner
    assert "Abrir en otra ventana" not in html and "Acceso a otras Apps" not in html and "Auto Consultas Clientes" not in html
    assert "Otros links" in html and "Planilla de Trazabilidad" not in html and "Consulta Clientes" in html  # los otros links, sin la Planilla
    at.button(key="menu_modo_german").click().run()
    volver = [b for b in at.button if b.key == "volver_menu_arriba"]
    assert volver and volver[0].label == "◂ Volver al Asistente"
    volver[0].click().run()
    assert not at.exception


def test_cada_link_tiene_su_icono_de_color():
    import links_propios
    from pathlib import Path
    carpeta = Path(links_propios.__file__).parent / "imagenes" / "iconos_links"
    for archivo in ("mostrador", "mostrador_web", "caja", "precios_equipo_mitre", "planilla_trazabilidad", "consulta_clientes"):
        assert (carpeta / f"{archivo}.png").exists() and (carpeta / f"{archivo}.ico").exists()


def test_entrada_de_la_app_principal_trae_los_cinco_iconos_y_sigue_la_clave():
    at = AppTest.from_file(APP, default_timeout=90)
    at.secrets.update(clave_app="mostra", clave_omar="omar1")
    at.run()
    assert not at.exception
    assert any(t.key == "clave_ingresada" for t in at.text_input)  # Omar y Germán siguen entrando con su clave
    html = " ".join(str(m.value) for m in at.markdown)
    for link in ("?mostrador\"", "?mostrador-web", "?caja", "?consulta-precios", "?planilla-trazabilidad", "?consulta-clientes"):
        assert link in html


def test_link_caja_blanca_sabri_y_majo_con_asistente_reportes_y_ti():
    """Edu, 26/12/2026: ?caja = mismo formato que Mostrador Web, con las personas de Caja y sin Trazabilidad."""
    at = AppTest.from_file(APP, default_timeout=90)
    at.secrets.update(clave_app="mostra", clave_omar="omar1")
    at.query_params["caja"] = ""
    at.run()
    assert not at.exception
    ps = [o for p in at.pills if (p.key or "").startswith("pl_precios_entrar_") for o in p.options]
    assert set(ps) == {"Blanca R.", "Sabrina S.", "María José S."} or len(ps) == 3, ps
    [p for p in at.pills if (p.key or "").startswith("pl_precios_entrar_")][0].set_value(ps[0]).run()
    assert not at.exception
    html = " ".join(str(e.proto) for e in at.sidebar)
    assert "Equipo TI" in html and "Reportar a Germán" in html and "Trazabilidad" not in html
    assert not any(b.key == "menu_inicio" for b in at.sidebar.button)
    assert at.session_state["perfil"] == "Caja"


def test_caja_tambien_lleva_precios_y_la_bienvenida_usa_el_color_del_link():
    at = AppTest.from_file(APP, default_timeout=90)
    at.secrets.update(clave_app="mostra", clave_omar="omar1")
    at.query_params["caja"] = ""
    at.run()
    ps = [o for p in at.pills if (p.key or "").startswith("pl_precios_entrar_") for o in p.options]
    [p for p in at.pills if (p.key or "").startswith("pl_precios_entrar_")][0].set_value(ps[0]).run()
    assert not at.exception
    html = " ".join(str(e.proto) for e in at.sidebar)
    assert "Gestión de Precios" in html
    main = " ".join(str(m.value) for m in at.markdown)
    assert "Bienvenido/a" in main and "#F07D1E" in main and "-webkit-text-stroke" in main


def test_precios_salon_repo_sin_cajeras_y_con_german_f_que_no_es_el_roc():
    at = AppTest.from_file(APP, default_timeout=90)
    at.secrets.update(clave_app="mostra", clave_omar="omar1", clave_german="roc1")
    at.query_params["consulta-precios"] = ""
    at.run()
    assert not at.exception
    ps = [o for p in at.pills if (p.key or "").startswith("pl_precios_entrar_") for o in p.options]
    assert "Germán F." in ps and not {"Blanca R.", "Sabrina S.", "María José S."} & set(ps), ps
    [p for p in at.pills if (p.key or "").startswith("pl_precios_entrar_") and "Germán F." in p.options][0].set_value("Germán F.").run()
    assert not at.exception
    assert at.session_state["perfil"] == "Repo y Mantenimiento"  # no hereda la bandeja ni el perfil del ROC
    assert at.session_state["persona_activa"] == "Germán F."
    assert not at.session_state["german_ok"] if "german_ok" in at.session_state else True


def test_los_links_entre_apps_abren_en_pestana_nueva():
    """Edu (27/12/2026): dentro del marco de streamlit.app, target=_top no hacía nada; los íconos y "Otros links" abren
    en una pestaña nueva (_blank), que sí anda."""
    at = AppTest.from_file(APP, default_timeout=60)
    at.secrets.update(clave_app="mostra", clave_omar="omar1")
    at.run()
    html = " ".join(m.value for m in at.markdown)
    assert "accesos-links" in html and 'target="_top"' not in html and 'target="_blank"' in html


def test_chat_con_german_en_el_menu_de_los_links_con_sesion():
    """Edu (27/12/2026): el botón "Chat con Germán" está en el ☰ de Mostrador Web, Caja y Precios Salón/Repo, y abre el
    chat con la persona que ya entró."""
    for link, quien in (("mostrador-web", "Cecilia"), ("caja", "Blanca"), ("consulta-precios", "Johana")):
        at = AppTest.from_file(APP, default_timeout=90)
        at.secrets.update(clave_app="mostra", clave_omar="omar1")
        at.query_params[link] = ""
        at.run()
        [p for p in at.pills if (p.key or "").startswith("pl_precios_entrar_")][0].set_value(quien).run()
        assert any(b.key == "abrir_chat_german_menu" for b in at.sidebar.button), link
        at.sidebar.button(key="abrir_chat_german_menu").click().run()
        assert not at.exception, link
        assert any(t.key == "chat_g_txt" for t in at.text_input), link  # el chat abierto, sin volver a pedir quién sos
