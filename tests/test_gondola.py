import gondola


def test_grupos_y_cantidades():
    g = gondola.leer("# A\n7793742004346\n7790000000000 x2\n7793742004346\n# B\n7791111111111 x3\n")
    assert [(i["codigo"], i["copias"]) for i in g["A"]] == [("7793742004346", 2), ("7790000000000", 2)]
    assert g["B"][0]["copias"] == 3


def test_precio_y_nombre_sin_codigo():
    g = gondola.leer("# A\n7793742004346 ; 1.500,50\nUvasal naranja sobre ; 1200\n")
    assert g["A"][0]["precio"] == 1500.5
    assert g["A"][1] == {"codigo": "", "nombre": "Uvasal naranja sobre", "copias": 1, "precio": 1200.0}


def test_sin_grupo_y_basura():
    assert gondola.leer("hola\n7793742004346")["Sin grupo"][0]["codigo"] == "7793742004346"
    assert gondola.leer("") == {}


def test_croquis_fuera_de_static():
    assert "static" not in gondola.CROQUIS.parts and gondola.CROQUIS.exists()


def _abrir_gondolas(perfil, drive):
    """Abre de verdad la pantalla 📸 Góndolas (las 3 pestañas), como Omar o como otro perfil."""
    from streamlit.testing.v1 import AppTest

    def app():
        import streamlit as st
        import seccion_precios as sp
        from lector import fotos_drive
        fotos_drive.configurar("https://script.google.com/x" if st.session_state.get("con_drive") else "", "k")
        sp._gondola()

    at = AppTest.from_function(app, default_timeout=30)
    at.session_state["perfil"], at.session_state["con_drive"] = perfil, drive
    return at.run()


def test_gondolas_abre_sin_errores_con_sus_tres_pestanas(monkeypatch):
    from lector import fotos_drive
    monkeypatch.setattr(fotos_drive, "listar", lambda uso, maximo=60: [])  # sin red en las pruebas
    for perfil, drive in (("Omar", True), ("Omar", False), ("Mostrador", False)):
        at = _abrir_gondolas(perfil, drive)
        assert not at.exception, (perfil, drive, [e.value for e in at.exception])
        assert [t.label for t in at.tabs][:3] == ["📷 Desde foto", "🧭 Armado", "↔️ Antes y después"]


def test_antes_y_despues_pide_dos_fotos_o_las_muestra(monkeypatch):
    import gondola
    from lector import fotos_drive
    fotos = [{"id": "a", "nombre": "g1.jpg", "dia": "2026-12-27", "mime": "image/jpeg"},
             {"id": "b", "nombre": "g2.jpg", "dia": "2026-12-26", "mime": "image/jpeg"}]
    monkeypatch.setattr(fotos_drive, "listar", lambda uso, maximo=60: fotos)
    from streamlit.testing.v1 import AppTest

    def app():
        import gondola
        gondola.antes_y_despues()

    at = AppTest.from_function(app, default_timeout=30)
    at.session_state["perfil"] = "Omar"
    at.run()
    assert not at.exception


def test_archivo_en_drive_abre_sin_errores_con_y_sin_drive(monkeypatch):
    from streamlit.testing.v1 import AppTest
    from lector import fotos_drive
    monkeypatch.setattr(fotos_drive, "listar", lambda uso, maximo=60: [])

    def app():
        import streamlit as st
        import seccion_precios as sp
        from lector import fotos_drive as fd
        fd.configurar("https://script.google.com/x" if st.session_state.get("con_drive") else "", "k")
        sp._archivo_drive()

    for perfil, drive in (("Omar", True), ("Omar", False), ("Mostrador", True)):
        at = AppTest.from_function(app, default_timeout=30)
        at.session_state["perfil"], at.session_state["con_drive"] = perfil, drive
        at.run()
        assert not at.exception, (perfil, drive)
    assert [t.label for t in at.tabs] == []  # Mostrador: solo el aviso, sin solapas
