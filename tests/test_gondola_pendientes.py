import io

import pytest
from PIL import Image

from lector import gondola_pendientes as gp


@pytest.fixture(autouse=True)
def _local(tmp_path, monkeypatch):
    monkeypatch.setattr(gp, "ARCHIVO", tmp_path / "pendientes.csv")


def _foto(lado=3000):
    img = Image.effect_noise((lado, lado * 3 // 4), 40).convert("RGB")
    b = io.BytesIO()
    img.save(b, "JPEG", quality=90)
    return b.getvalue()


def test_la_foto_entra_en_las_celdas_y_vuelve_igual_de_legible():
    id_ = gp.mandar(_foto(), "Omar")
    fila = gp.leer(con_foto=True)[0]
    assert fila["id"] == id_ and fila["estado"] == gp.PENDIENTE
    assert all(len(fila[f"p{i}"]) <= gp.TROZO for i in range(1, gp.PARTES + 1))
    assert Image.open(io.BytesIO(gp.juntar(fila))).size[0] >= 1000


def test_claude_responde_y_la_foto_se_borra():
    id_ = gp.mandar(_foto(1200), "Omar")
    assert gp.responder(id_, "# Foto 1\n7795345012308")
    fila = gp.leer()[0]
    assert fila["estado"] == gp.LEIDA and not fila["tiene_foto"] and "7795345012308" in fila["respuesta"]
    assert gp.leer(con_foto=True)[0]["p1"] == ""


def test_borrar_y_lista_vacia():
    assert gp.leer() == []
    id_ = gp.mandar(_foto(800), "Omar")
    assert gp.borrar(id_) and gp.leer() == []
    assert not gp.borrar("noexiste")
