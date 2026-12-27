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


def test_reportes_usan_drive_si_esta_y_planilla_si_no(monkeypatch):
    import fotos_reportes as fr
    monkeypatch.setattr(fr.registro, "_planilla", None)
    monkeypatch.setattr(fr, "ARCHIVO", fr.registro.CARPETA / "t_fotos_reportes.csv")
    fr.ARCHIVO.unlink(missing_ok=True)
    grande, _ = fr.preparar(_foto())
    nube = {}
    fd.configurar("https://script.google.com/x", "k")

    def falso(d):
        if d["accion"] == "guardar":
            nube["a"] = d["datos"]
            return {"ok": True, "id": "a"}
        if d["accion"] == "leer":
            return {"ok": True, "datos": nube["a"]}
        nube["final"] = d["accion"]
        return {"ok": True}

    monkeypatch.setattr(fd, "_llamar", falso)
    fr._leer_trozos.clear()
    assert fr.guardar("p1", grande) == fr.MARCA
    assert fr.leer("p1", fr.MARCA) == base64.b64decode(grande)  # vuelve desde Drive
    assert "drive:a" in fr.ARCHIVO.read_text(encoding="utf-8-sig")  # en la pestaña solo queda la referencia
    fr.finalizada("p1")
    assert nube["final"] == "finalizada"
    fr.ARCHIVO.unlink(missing_ok=True)


def test_archivos_listar_traer_y_respaldo(monkeypatch):
    import archivo_drive as ad
    visto = []

    def falso(d):
        visto.append(d)
        if d["accion"] == "listar":
            return {"ok": True, "archivos": [{"id": "a", "nombre": "x.pdf", "dia": "2026-12-27", "mime": "application/pdf", "bytes": 3}]}
        if d["accion"] == "leer":
            return {"ok": True, "nombre": "x.pdf", "mime": "application/pdf", "datos": base64.b64encode(b"hola").decode()}
        return {"ok": True, "id": "n"}

    fd.configurar("https://script.google.com/x", "k")
    monkeypatch.setattr(fd, "_llamar", falso)
    assert fd.listar("Manuales")[0]["id"] == "a"
    assert fd.traer("drive:a") == (b"hola", "x.pdf", "application/pdf")
    bien, mal = ad.respaldar_zafiro()
    guardados = [v for v in visto if v["accion"] == "guardar"]
    assert bien == len(guardados) >= 1 and all(v["uso"] == "Respaldo Zafiro" for v in guardados)
    assert all(v["nombre"][:4] == "2026" or v["nombre"][:2] == "20" for v in guardados)


def test_sin_script_v2_listar_devuelve_vacio(monkeypatch):
    fd.configurar("https://script.google.com/x", "k")
    monkeypatch.setattr(fd, "_llamar", lambda d: (_ for _ in ()).throw(RuntimeError("accion")))
    assert fd.listar("Manuales") == [] and fd.traer("drive:a") is None
