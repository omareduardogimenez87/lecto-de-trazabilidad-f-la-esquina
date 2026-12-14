"""Pruebas de la detección de fotos dudosas, con imágenes generadas (sin fotos reales)."""

import numpy as np
from PIL import Image, ImageFilter

from lector.calidad import ESTADO_OK, ESTADO_OTRA_FOTO, ESTADO_REVISAR, estado, medir
from lector.gs1 import Lectura


def _tablero():
    """Un dibujo con bordes bien marcados, parecido a un DataMatrix."""
    rng = np.random.default_rng(0)
    celdas = rng.integers(0, 2, (40, 30)) * 255
    return Image.fromarray(np.kron(celdas, np.ones((40, 40))).astype("uint8"))


def test_foto_nitida_y_desenfocada():
    nitida = medir(_tablero())
    borrosa = medir(_tablero().filter(ImageFilter.GaussianBlur(12)))
    assert not nitida.desenfocada
    assert borrosa.desenfocada


def test_estados():
    calidad = medir(_tablero())
    dm = Lectura(gtin="07795312020770", serie="11185T9C59E11T", fuente="DataMatrix")
    assert estado(dm, calidad)[0] == ESTADO_OK
    ocr = Lectura(gtin="07796285298739", serie="6717047054", fuente="Texto (OCR)")
    assert estado(ocr, calidad)[0] == ESTADO_REVISAR
    sin_gtin = Lectura(serie="2848974076", fuente="Texto (OCR)")
    assert estado(sin_gtin, calidad)[0] == ESTADO_OTRA_FOTO
    gtin_mal = Lectura(gtin="07796295300531", serie="2848974076", fuente="Texto (OCR)")
    assert estado(gtin_mal, calidad)[0] == ESTADO_OTRA_FOTO


def test_ficha_de_perfil_recordado():
    import perfiles

    s = {"clave_app": "abc"}
    f = perfiles.hacer_ficha("Mostrador", s, ahora=1000)
    assert perfiles.leer_ficha(f, s, ahora=2000) == "Mostrador"
    assert perfiles.leer_ficha(f, {"clave_app": "otra"}, ahora=2000) is None  # cambió la contraseña
    assert perfiles.leer_ficha(f, s, ahora=1000 + 13 * 3600) is None  # pasaron más de 12 h
    assert perfiles.leer_ficha("1.2.Omar", s) is None


def test_ficha_enlace_celu_dura_30_dias():
    import perfiles

    s = {"clave_app": "abc"}
    f = perfiles.hacer_ficha("Mostrador", s, ahora=1000, horas=perfiles.DIAS_ENLACE * 24)
    assert perfiles.leer_ficha(f, s, ahora=1000 + 29 * 86400) == "Mostrador"
    assert perfiles.leer_ficha(f, s, ahora=1000 + 31 * 86400) is None
