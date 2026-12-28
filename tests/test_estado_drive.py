import base64
import datetime as dt
import io

import pytest
from PIL import Image

import estado_drive as ed
import fotos_reportes as fr
from lector import fotos_drive as fd


@pytest.fixture(autouse=True)
def _local(monkeypatch):
    monkeypatch.setattr(fr.registro, "_planilla", None)
    monkeypatch.setattr(fr, "ARCHIVO", fr.registro.CARPETA / "t_estado.csv")
    fr.ARCHIVO.unlink(missing_ok=True)
    fd.configurar("", "")
    ed._cache.update(datos=None, hora=0.0, hilo=None)
    yield
    fr.ARCHIVO.unlink(missing_ok=True)
    fd.configurar("", "")


def _foto():
    b = io.BytesIO()
    Image.effect_noise((1200, 800), 40).convert("RGB").save(b, "JPEG")
    return base64.b64encode(b.getvalue()).decode()


def test_ultima_copia_y_aviso():
    txt = "2026-12-01 · libre 9.0 GB\ncopia 2026-12-27: 11 pestañas copiadas\ncopia 2026-12-28: 11 pestañas copiadas · AVISO pestañas NUEVAS sin copiar: X\n"
    assert ed.ultima_copia(txt) == ("2026-12-28", "pestañas NUEVAS sin copiar: X")
    assert ed.ultima_copia("nada") == ("", "")


def _d(**k):
    base = {"conectado": True, "copia": "2026-12-27", "aviso": "", "copia_error": False, "foto": "", "en_planilla": 0, "hoy": "2026-12-28"}
    base.update(k)
    return base


def test_semaforo_verde_rojo_y_que_hacer():
    s = ed.semaforo(_d(foto="2026-12-28 10:00:00"))
    assert s["copia"][0] == ed.VERDE and s["foto"][0] == ed.VERDE and not s["que_hacer"]
    s = ed.semaforo(_d(copia="2026-12-20"))
    assert s["copia"][0] == ed.ROJO and s["que_hacer"]
    s = ed.semaforo(_d(en_planilla=2, foto="2026-12-27 09:00:00"))
    assert s["foto"][0] == ed.ROJO and "2 foto" in s["foto"][1] and s["que_hacer"]
    assert ed.semaforo(_d(conectado=False))["copia"][0] == ed.GRIS
    assert ed.semaforo(_d(copia="", ))["copia"][0] == ed.ROJO
    assert ed.semaforo(_d(copia_error=True))["copia"][0] == ed.ROJO


def test_guardar_anota_ok_y_planilla_y_el_estado_los_cuenta(monkeypatch):
    fd.configurar("https://script.google.com/x", "k")
    monkeypatch.setattr(fd, "_llamar", lambda d: {"ok": True, "id": "z", "datos": base64.b64encode(
        "copia 2026-12-28: 11 pestañas copiadas\n".encode()).decode(), "nombre": "limpieza.txt", "mime": "text/plain"})
    fr.guardar("a", _foto())
    def roto(d):
        raise OSError("sin internet")
    monkeypatch.setattr(fd, "_llamar", roto)
    fr.guardar("b", _foto())
    fr.guardar("c", _foto())
    monkeypatch.setattr(fd, "_llamar", lambda d: {"ok": True, "datos": base64.b64encode(
        "copia 2026-12-28: 11 pestañas copiadas\n".encode()).decode(), "nombre": "limpieza.txt", "mime": "text/plain"})
    d = ed.calcular(dt.date(2026, 12, 28))
    assert d["copia"] == "2026-12-28" and d["foto"] and d["en_planilla"] == 2
    

def test_la_tarjeta_no_frena_y_se_completa(monkeypatch):
    from streamlit.testing.v1 import AppTest
    fd.configurar("https://script.google.com/x", "k")
    monkeypatch.setattr(fd, "_llamar", lambda d: {"ok": True, "datos": base64.b64encode(
        b"copia 2026-12-28: 11 pestanas copiadas\n").decode(), "nombre": "limpieza.txt", "mime": "text/plain"})

    def app():
        import estado_drive as e
        e.tarjeta()

    at = AppTest.from_function(app, default_timeout=30).run()
    assert not at.exception
    import time
    for _ in range(40):  # el dato llega en segundo plano
        if ed._cache["datos"] is not None:
            break
        time.sleep(0.1)
    assert ed._cache["datos"]["copia"] == "2026-12-28"
    at = AppTest.from_function(app, default_timeout=30).run()
    assert not at.exception and any("Estado de Drive" in m.value for m in at.markdown)


def test_las_fotos_que_ya_estaban_se_leen_igual_con_filas_de_estado(monkeypatch):
    grande, _ = fr.preparar(base64.b64decode(_foto()))
    fr._leer_trozos.clear()
    fr.guardar("viejo", grande)  # sin Drive: queda en la pestaña
    ed.anotar("ok")
    ed.anotar("planilla")
    fr._leer_trozos.clear()
    assert fr.leer("viejo", fr.MARCA) == base64.b64decode(grande)
    assert fr.recibos_sin_borrar(["viejo"]) == 0 and fr.borrar_recibos(["viejo"]) == 0
    assert len(ed._eventos()) == 2


def test_si_falla_anotar_el_reporte_se_envia_igual(monkeypatch):
    import time
    fd.configurar("https://script.google.com/x", "k")
    monkeypatch.setattr(fd, "_llamar", lambda d: {"ok": True, "id": "z"})
    monkeypatch.setattr(fr, "_agregar_filas_estado_roto", None, raising=False)
    original = fr._agregar_filas

    def roto(filas):
        if filas and filas[0][0] == ed.ID_ESTADO:
            raise OSError("la planilla no responde")
        return original(filas)

    monkeypatch.setattr(fr, "_agregar_filas", roto)
    grande, _ = fr.preparar(base64.b64decode(_foto()))
    assert fr.guardar("r1", grande) == fr.MARCA  # el guardado termina bien aunque anotar falle

    def lento(filas):
        time.sleep(3)
        return original(filas)

    monkeypatch.setattr(ed, "SINCRONO", False)
    monkeypatch.setattr(fr, "_agregar_filas", lento)
    t = time.time()
    ed.anotar("ok")
    assert time.time() - t < 0.5  # anotar no hace esperar
    time.sleep(3.3)  # que el hilo termine antes de que se borre el archivo de la prueba
