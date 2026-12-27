import random

import pytest

zxingcpp = pytest.importorskip("zxingcpp")
from PIL import Image

import gondola

CODIGOS = ["7795345012308", "7791909223647", "7795345123660", "7795373011489", "7798140258445",
           "7793640000839", "7796285273941", "7794207000149", "7798084680128", "7791984000799"]


def _foto(ancho: int, alto: int, ancho_barra: int, giro: int = 0) -> Image.Image:
    """Foto simulada de góndola: 10 códigos EAN-13 repartidos sobre un fondo gris."""
    lienzo = Image.new("RGB", (ancho, alto), (200, 190, 180))
    azar = random.Random(3)
    for i, c in enumerate(CODIGOS):
        barra = zxingcpp.write_barcode(zxingcpp.BarcodeFormat.EAN13, c, width=ancho_barra, height=int(ancho_barra * .5))
        img = Image.fromarray(barra).convert("RGB")
        if giro:
            img = img.rotate(azar.choice([-giro, giro]), expand=True, fillcolor=(200, 190, 180))
        x = 40 + (i % 5) * (ancho // 5)
        y = 60 + (i // 5) * (alto // 2)
        lienzo.paste(img, (x, y))
    return lienzo


def test_lee_los_diez_codigos_de_cerca():
    assert set(gondola.leer_codigos_foto(_foto(4000, 3000, 520))) == set(CODIGOS)


def test_lee_codigos_chicos_de_una_foto_grande():
    leidos = set(gondola.leer_codigos_foto(_foto(4000, 3000, 300)))
    assert len(leidos & set(CODIGOS)) >= 9


def test_sin_codigos_no_inventa():
    assert gondola.leer_codigos_foto(Image.new("RGB", (800, 600), (120, 120, 120))) == []
