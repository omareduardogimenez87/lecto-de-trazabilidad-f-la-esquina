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


def test_uso_viaja_al_script_y_sin_uso_va_vacio(monkeypatch):
    vistos = []
    fd.configurar("https://script.google.com/x", "k")
    monkeypatch.setattr(fd, "_llamar", lambda d: vistos.append(d) or {"ok": True, "id": "z"})
    assert fd.guardar(_foto(), "g1", uso="Góndolas") == "drive:z"
    fd.guardar(_foto(), "r1")
    assert vistos[0]["uso"] == "Góndolas" and vistos[1]["uso"] == ""


def test_boton_guardar_se_ve_solo_en_perfil_omar_y_con_drive():
    from streamlit.testing.v1 import AppTest

    def app():
        import streamlit as st
        import guardar_en_drive as g
        from lector import fotos_drive as fd
        fd.configurar("https://script.google.com/x" if st.session_state.get("con_drive") else "", "k")
        st.write("ok" if g.disponible() else "no")

    def corrida(perfil, con_drive):
        at = AppTest.from_function(app)
        at.session_state["perfil"], at.session_state["con_drive"] = perfil, con_drive
        return at.run().markdown[0].value

    assert corrida("Omar", True) == "ok"
    assert corrida("Silvia", True) == "no" and corrida("Omar", False) == "no"


def test_formulario_de_reportes_guarda_la_foto_por_el_mismo_camino_que_el_chat():
    import fotos_reportes as fr
    import seccion_german as sg
    from streamlit.testing.v1 import AppTest

    def app():
        import io
        import streamlit as st
        import seccion_german as sg
        from PIL import Image
        b = io.BytesIO()
        Image.new("RGB", (2000, 1500), "white").save(b, "JPEG")

        class F:
            def getvalue(self):
                return b.getvalue()
        sg._guardar_foto(F())
        st.write(len(st.session_state.get("pedido_foto", "")))

    at = AppTest.from_function(app).run()
    assert not at.exception and int(at.markdown[0].value.strip("`")) > 0
    assert fr.MARCA == "@fotos" and sg


def test_con_drive_caido_la_foto_del_reporte_queda_en_la_planilla(monkeypatch):
    import fotos_reportes as fr
    monkeypatch.setattr(fr.registro, "_planilla", None)
    monkeypatch.setattr(fr, "ARCHIVO", fr.registro.CARPETA / "t_caido.csv")
    fr.ARCHIVO.unlink(missing_ok=True)
    fd.configurar("https://script.google.com/x", "k")

    def roto(d):
        raise OSError("sin internet")

    monkeypatch.setattr(fd, "_llamar", roto)
    grande, _ = fr.preparar(_foto())
    fr._leer_trozos.clear()
    assert fr.guardar("c1", grande) == fr.MARCA
    assert fr.leer("c1", fr.MARCA) == base64.b64decode(grande)  # quedó en la planilla, no se perdió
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


def test_recibos_se_guardan_aparte_y_se_borran_al_finalizar(monkeypatch):
    import fotos_reportes as fr
    monkeypatch.setattr(fr.registro, "_planilla", None)
    monkeypatch.setattr(fr, "ARCHIVO", fr.registro.CARPETA / "t_recibos.csv")
    fr.ARCHIVO.unlink(missing_ok=True)
    nube, vistos, falla = {}, [], [False]

    def falso(d):
        vistos.append(d)
        if d["accion"] == "guardar":
            nube["r"] = d["datos"]
            return {"ok": True, "id": "r"}
        if d["accion"] == "leer":
            return {"ok": True, "datos": nube["r"]}
        if falla[0]:
            raise OSError("sin internet")
        nube.pop("r")
        return {"ok": True, "definitivo": True}

    fd.configurar("https://script.google.com/x", "k")
    monkeypatch.setattr(fd, "_llamar", falso)
    grande, _ = fr.preparar(_foto())
    fr._leer_trozos.clear()
    fr.guardar_recibo("p9", grande)
    g = [v for v in vistos if v["accion"] == "guardar"][0]
    assert g["uso"] == "Recibos" and "p9" in g["nombre"]  # carpeta aparte, sin nombre de persona
    assert fr.leer_recibo("p9") == base64.b64decode(grande)
    assert fr.recibos_sin_borrar(["p9"]) == 1
    falla[0] = True  # Drive caído: no se pierde el rastro, queda para reintentar
    assert fr.borrar_recibos(["p9"]) == 1 and fr.recibos_sin_borrar(["p9"]) == 1
    falla[0] = False
    assert fr.reintentar_borrados(["p9"]) == 0 and fr.recibos_sin_borrar(["p9"]) == 0 and not nube
    assert vistos[-1]["accion"] == "borrar" and vistos[-1]["definitivo"] is True
    fr.guardar_recibo("p9", grande)  # reclamo reabierto: se puede adjuntar de nuevo
    assert fr.leer_recibo("p9")
    fr.ARCHIVO.unlink(missing_ok=True)


def test_recibo_sin_resolver_avisa_y_se_borra_a_los_2_meses(monkeypatch):
    import datetime as dt
    import fotos_reportes as fr
    monkeypatch.setattr(fr.registro, "_planilla", None)
    monkeypatch.setattr(fr, "ARCHIVO", fr.registro.CARPETA / "t_tope.csv")
    fr.ARCHIVO.unlink(missing_ok=True)
    fd.configurar("", "")  # sin Drive: queda en la planilla
    grande, _ = fr.preparar(_foto())
    fr.guardar_recibo("a", grande)
    assert fr.dias_de_recibos() == {"a": 0} and fr.recibos_por_vencer() == []
    hoy = fr.registro.ahora().date()
    for dias in (55, 61):  # a 5 días del tope se avisa; pasado el tope se borra
        txt = fr.ARCHIVO.read_text(encoding="utf-8-sig")
        viejo = (hoy - dt.timedelta(days=dias)).isoformat()
        fr.ARCHIVO.write_text(txt.replace(hoy.isoformat(), viejo) if dias == 55 else txt.replace(
            (hoy - dt.timedelta(days=55)).isoformat(), viejo), encoding="utf-8-sig")
        fr._leer_trozos.clear()
        if dias == 55:
            assert fr.recibos_por_vencer() == ["a"]
    assert fr.borrar_recibos_vencidos() == 0 and fr.recibos_sin_borrar(["a"]) == 0
    fr.ARCHIVO.unlink(missing_ok=True)
