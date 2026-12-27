import pytest

from lector import gondola_nombres as g


def test_marca_leida_con_sus_presentaciones_de_zafiro():
    c = g.candidatos("FRENALER Desloratadina jarabe 60 ml")
    frenaler = next(x for x in c if x["marca"] == "frenaler")
    assert any("jbe.x 60 ml" in o["descripcion"] for o in frenaler["opciones"][:3])
    assert frenaler["total"] >= 5


def test_una_letra_mal_leida_se_corrige_con_marca_parecida():
    assert any(x["marca"] == "mucolitic" for x in g.candidatos("MUCOLITIC INFANTIL jarabe 100 ml"))
    assert any(x["marca"] == "buscapina" for x in g.candidatos("BUSCAPlNA Perlas x 10"))


def test_palabras_comunes_no_son_marca_ni_se_inventa_nada():
    assert g.candidatos("comprimidos caps jarabe crema gel") == []
    assert g.candidatos("") == []


def test_presentacion_dudosa_no_se_marca_segura():
    c = next(x for x in g.candidatos("TAFIROL plus caps x 8") if x["marca"] == "tafirol")
    assert not c["seguro"] or c["total"] == 1


def test_leer_foto_sin_ocr_no_falla(monkeypatch):
    from lector import imagen
    from PIL import Image
    monkeypatch.setattr(imagen, "ocr_disponible", lambda: False)
    assert g.leer_foto(Image.new("RGB", (100, 100))) == ("", [])
