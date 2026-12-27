import base64
import io

import pytest
from PIL import Image

from lector import fotos_drive as fd


def _foto():
    b = io.BytesIO()
    Image.effect_noise((3000, 2000), 40).convert("RGB").save(b, "JPEG", quality=90)
    return b.getvalue()


@pytest.fixture(autouse=True)
def _reset():
    fd.configurar("", "")
    yield
    fd.configurar("", "")


def test_sin_configurar_cae_a_la_planilla_y_se_lee_igual():
    ref = fd.guardar(_foto())
    assert ref and not fd.es_de_drive(ref)
    assert Image.open(io.BytesIO(fd.leer(ref))).size[0] <= 640
    assert fd.borrar(ref) is False


def test_con_drive_guarda_lee_y_borra(monkeypatch):
    nube = {}

    def falso(datos):
        assert datos["clave"] if "clave" in datos else True
        if datos["accion"] == "guardar":
            nube["x1"] = datos["datos"]
            return {"ok": True, "id": "x1"}
        if datos["accion"] == "leer":
            return {"ok": True, "datos": nube[datos["id"]]}
        nube.pop(datos["id"])
        return {"ok": True}

    fd.configurar("https://script.google.com/x", "clave")
    monkeypatch.setattr(fd, "_llamar", falso)
    ref = fd.guardar(_foto(), "pedido1")
    assert ref == "drive:x1"
    assert Image.open(io.BytesIO(fd.leer(ref))).size[0] == 1800  # buena calidad, no la chica
    assert fd.borrar(ref) and not nube


def test_si_drive_falla_no_se_pierde_la_foto(monkeypatch):
    fd.configurar("https://script.google.com/x", "clave")

    def roto(datos):
        raise RuntimeError("clave")

    monkeypatch.setattr(fd, "_llamar", roto)
    ref = fd.guardar(_foto())
    assert ref and not fd.es_de_drive(ref) and fd.ultimo_error == "clave"
    assert fd.leer("drive:zz") is None
def test_finalizada_sin_drive():
    from lector import fotos_drive as f
    assert f.finalizada('drive:x') is False
