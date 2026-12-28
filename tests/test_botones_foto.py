"""Botones de foto de trazabilidad (Edu, 28/12/2026): un solo estilo, texto legible y mismo texto en toda la app."""

import botones_foto


def test_css_de_los_dos_botones():
    css = botones_foto.css("camara", "galeria")
    for clave in ("camara", "galeria"):
        assert f".st-key-{clave} section button" in css
    assert "Sacar foto a trazabilidad" in css and "Subir foto de trazabilidad" in css
    assert "color: #fff !important" in css  # letra blanca sobre rojo, aunque otro estilo pise el fondo
    assert "background: #c62f3f !important" in css


def test_planilla_y_app_usan_el_mismo_modulo():
    from pathlib import Path
    raiz = Path(__file__).resolve().parent.parent
    assert "botones_foto.css(" in (raiz / "planilla_simple.py").read_text(encoding="utf-8")
    assert "botones_foto.css(" in (raiz / "app.py").read_text(encoding="utf-8")
