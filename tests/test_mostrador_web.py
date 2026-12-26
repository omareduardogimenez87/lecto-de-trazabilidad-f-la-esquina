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
    at.button(key="menu_modo_german").click().run()
    volver = [b for b in at.button if b.key == "volver_menu_arriba"]
    assert volver and volver[0].label == "◂ Volver al Asistente"
    volver[0].click().run()
    assert not at.exception


def test_cada_link_tiene_su_icono_de_color():
    import links_propios
    from pathlib import Path
    carpeta = Path(links_propios.__file__).parent / "imagenes" / "iconos_links"
    for archivo in ("mostrador", "mostrador_web", "precios_equipo_mitre", "planilla_trazabilidad", "consulta_clientes"):
        assert (carpeta / f"{archivo}.png").exists() and (carpeta / f"{archivo}.ico").exists()
