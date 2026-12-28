import datetime as dt

import perfil_personal as pp


def test_edad_y_cumple_sin_edad():
    assert pp.edad("1987-06-15", dt.date(2026, 6, 14)) == 38
    assert pp.edad("1987-06-15", dt.date(2026, 6, 15)) == 39
    assert pp.texto_cumple("1987-06-15") == "15 de junio"
    assert "39" not in pp.texto_cumple("1987-06-15")


def test_cumpleanios_solo_quien_acepta():
    ps = [{"usuario": "Omar", "nombre": "Omar", "nacimiento": "1987-01-02", "muestra_cumple": "si"},
          {"usuario": "Germán", "nombre": "G", "nacimiento": "1980-01-03", "muestra_cumple": "no"}]
    r = pp.cumpleanios(ps, dt.date(2026, 12, 28))
    assert r == [(5, "Omar", "2 de enero")]


def test_validar():
    assert pp.validar({"acepto": False})
    assert not pp.validar({"acepto": True, "telefono": "385 123-4567", "cuil": "20-12345678-9", "altura_cm": "175", "peso_kg": "80,5"})
    assert pp.validar({"acepto": True, "cuil": "123"})


def test_guardar_leer_borrar(tmp_path, monkeypatch):
    monkeypatch.setattr(pp, "ARCHIVO_LOCAL", tmp_path / "p.csv")
    monkeypatch.setattr(pp, "_hoja", None)
    pp.guardar("Omar", {"nombre": "Omar Ejemplo", "talle": "L"})
    pp.guardar("Germán", {"nombre": "G Ejemplo"})
    pp.guardar("Omar", {"nombre": "Omar Ejemplo", "talle": "XL"})
    assert pp.leer("Omar")["talle"] == "XL" and len(pp.leer_todas()) == 2
    pp.borrar("Omar")
    assert pp.leer("Omar") == {} and len(pp.leer_todas()) == 1


def test_boton_recibos_sin_link():
    assert pp.URL_RECIBOS == ""


def test_mi_perfil_solo_omar_y_german(tmp_path, monkeypatch):
    import perfil_personal
    from tests.test_app import _con_perfiles, _entrar, abrir

    monkeypatch.setattr(perfil_personal, "ARCHIVO_LOCAL", tmp_path / "p.csv")
    at = _entrar(_con_perfiles(), "omar1")
    abrir(at, "modo_perfil").run()
    assert not at.exception
    assert [b.label for b in at.button if b.key == "perfil_recibos"] == ["🧾 Mis recibos de sueldo · Próximamente"]
    assert any(c.label.startswith("Leí el aviso") for c in at.checkbox)
    for clave in ("mostra", "farma", "perfu"):
        otro = _entrar(_con_perfiles(), clave)
        assert "btn_modo_perfil" not in [b.key for b in otro.button]


def test_en_la_nube_sin_planilla_de_perfiles_no_guarda(monkeypatch):
    from lector import registro

    monkeypatch.setattr(pp, "_hoja", None)
    monkeypatch.setattr(registro, "en_la_nube", lambda: True)
    assert pp.sin_donde_guardar()
    monkeypatch.setattr(pp, "_hoja", object())
    assert not pp.sin_donde_guardar()
