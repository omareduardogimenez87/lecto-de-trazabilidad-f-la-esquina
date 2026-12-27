"""Regla de Edu (27/12/2026): elegir, abrir, tildar y buscar no muestran "cargando"; solo grabar (y leer fotos)."""

from pathlib import Path

APP = (Path(__file__).resolve().parent.parent / "app.py").read_text(encoding="utf-8")


def test_los_botones_comunes_no_muestran_el_cartel():
    assert "GENERICO" not in APP and "botonDeLaApp" not in APP
    for texto in ("Un momento", "Preparando todo", "Buscando…", "Abriendo", "Verificando la clave"):
        assert texto not in APP


def test_al_grabar_dice_que_se_esta_guardando():
    assert "Se está guardando, aguardá unos instantes" in APP
    assert "aviso-texto" in APP  # la línea de texto del cartel


def test_boton_lento_muestra_senal_chica_y_no_acepta_otro_toque():
    assert "toque-espera" in APP and "pointer-events: none" in APP and "1500" in APP
