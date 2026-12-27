"""Germán ROC (Germán Ibarra) no es Germán F. (Francavilla, de carga): Edu, 19/12/2026."""
import quien_sos
from lector import personal


def test_el_perfil_roc_se_ve_y_se_firma_como_roc_no_como_german_f():
    usuarios = quien_sos.cargar_usuarios()
    assert quien_sos.sos("Germán", usuarios) == "Germán ROC"
    assert quien_sos.sos("Germán F.", usuarios) == "Germán F."
    gente = personal.cargar()
    assert personal.buscar("Germán", gente)["nombre"] == "Germán Ibarra"
    assert personal.buscar("Germán ROC", gente)["nombre"] == "Germán Ibarra"
    assert personal.buscar("Germán F.", gente)["nombre"] == "Germán Francavilla"
    assert personal.buscar("Ger", gente)["puesto"] == "Repo/Carga"
