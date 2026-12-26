"""Pedidos de informes al Asistente con frases (Edu, 7/12/2026)."""

import re
from datetime import date

import pandas as pd

from lector import pedidos_asistente as pa

HOY = date(2026, 12, 7)  # lunes


def test_entiende_titulos_y_dias():
    p = pa.entender("trazabilidad de ayer", HOY)
    assert p.opcion.clave == "lo_grabado" and p.desde == date(2026, 12, 6) and p.periodo == "ayer"
    assert pa.entender("reporte stock faltantes de ayer", HOY).opcion.clave == "faltantes"
    assert pa.entender("A Registrar", HOY).opcion.clave == "a_registrar"
    assert pa.entender("Pedido de reposición del viernes", HOY).desde == date(2026, 12, 4)
    p = pa.entender("faltantes del 1/12 al 5/12", HOY)
    assert (p.desde, p.hasta) == (date(2026, 12, 1), date(2026, 12, 5))
    assert pa.entender("carteles impresos esta semana", HOY).desde == date(2026, 12, 7)
    assert pa.entender("novedades", HOY).opcion.clave == "novedades"


def test_una_busqueda_comun_no_es_pedido():
    for texto in ("ibuprofeno", "faltante ibuprofeno 600", "clinal cobertura", "25333620"):
        assert pa.entender(texto, HOY) is None


def test_cada_perfil_ve_lo_suyo():
    mostrador = {"asistente", "trazabilidad", "precios", "reportes"}
    assert not pa.puede(pa.POR_CLAVE["bandeja"], mostrador)
    assert not pa.puede(pa.POR_CLAVE["a_registrar"], mostrador)
    assert pa.puede(pa.POR_CLAVE["mis_reportes"], mostrador)
    assert pa.puede(pa.POR_CLAVE["novedades"], set())


def _datos():
    reg = pd.DataFrame([
        {"fecha_registro": "06/12/2026 10:00:00", "usuario": "Omar", "revisado_por": ""},
        {"fecha_registro": "07/12/2026 10:00:00", "usuario": "Claudia", "revisado_por": ""},
    ])
    ped = pd.DataFrame([
        {"fecha": "06/12/2026 09:00:00", "usuario": "Omar", "tipo": "🚫 Faltante", "estado": "nuevo",
         "mensaje": "ibu 600", "archivado_el": "", "urgente": "si"},
        {"fecha": "07/12/2026 09:00:00", "usuario": "Johana", "tipo": "📦 Pedido de reposición",
         "estado": "visto", "mensaje": "algodón", "archivado_el": "", "urgente": ""},
    ])
    imp = pd.DataFrame([{"fecha": "06/12/2026 11:00:00", "codigo": "1", "nombre": "x", "cantidad": "3",
                         "usuario": "Flor"}])
    return {"registros": reg, "archivados": None, "pedidos": ped, "impresos": imp,
            "borradores": pd.DataFrame(), "notas": pd.DataFrame()}


def test_informes():
    d = _datos()
    i = pa.informe(pa.entender("faltantes de ayer", HOY), d)
    assert i.titulo.endswith(": 1") and "ibu 600" in i.lineas[0] and i.lineas[0].startswith("🚨")
    i = pa.informe(pa.entender("trazabilidad de ayer", HOY), d, ["Omar", "Yessi"])
    assert i.titulo.endswith(": 1") and "Omar" in i.lineas[0]
    assert pa.informe(pa.entender("a registrar", HOY), d).titulo == "📝 Faltan registrar: 2"
    assert pa.informe(pa.entender("carteles impresos de ayer", HOY), d).titulo.endswith(": 3")
    i = pa.informe(pa.entender("reportes", HOY), d, ["Johana", "Flor"])
    assert i.titulo.endswith(": 1") and "algodón" in i.lineas[0]
    nov = pa.informe(pa.entender("novedades de ayer", HOY), d, None, {"bandeja", "precios"})
    assert any(l.startswith("🚫 Faltantes de ayer: 1") for l in nov.lineas)
    assert not any("A Registrar" in l for l in nov.lineas)


def test_el_asistente_responde_el_pedido():
    from pathlib import Path

    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file(str(Path(__file__).resolve().parent.parent / "app.py"), default_timeout=60).run()
    at.text_input(key="consulta_txt").input("faltantes de ayer")
    at.button(key="btn_buscar").click().run()
    assert not at.exception
    textos = " ".join(m.value for m in at.markdown)
    assert "Faltantes de ayer" in textos


def test_atajos_a_cada_boton():
    assert pa.atajo("mandar faltante").clave == "rep_faltante"
    assert pa.atajo("faltantes de ayer") is None  # eso es un informe
    assert pa.atajo("2x1").clave == "pre_2x1"
    assert pa.atajo("carteles a retirar").clave == "pre_retirar"
    assert pa.atajo("abrir archivados").clave == "tra_archivados"
    assert pa.atajo("a registrar") is None  # sin verbo es el informe
    assert pa.atajo("carteles de ibuprofeno") is None
    assert pa.atajo("ibuprofeno 2x1") is None
    assert pa.atajo("equipo ti").link
    mostrador = {"asistente", "trazabilidad", "precios", "reportes"}
    assert not pa.puede(pa.atajo("abrir bandeja"), mostrador)
    assert pa.puede(pa.atajo("ir a lo grabado"), mostrador)


def _app():
    from pathlib import Path

    from streamlit.testing.v1 import AppTest

    return AppTest.from_file(str(Path(__file__).resolve().parent.parent / "app.py"), default_timeout=60).run()


def _buscar(at, texto):
    at.text_input(key="consulta_txt").input(texto)
    at.button(key="btn_buscar").click().run()
    assert not at.exception
    return " ".join(m.value for m in at.markdown)


def test_atajo_abre_precios_en_2x1():
    at = _app()
    textos = _buscar(at, "2x1")
    assert at.session_state["modo_precios"] and at.session_state["herramienta_precios"] == "dosx1"
    assert not at.session_state["modo_german"]
    assert "Te abrí" in textos


def test_atajo_abre_reporte_con_tipo():
    at = _app()
    _buscar(at, "mandar faltante")
    assert at.session_state["modo_german"] and at.session_state["pedido_tipo"] == "🚫 Faltante"


def test_trazabilidad_solo_farmaceuticas():
    mostrador = {"asistente", "trazabilidad", "precios", "reportes", "registros", "validar", "bandeja"}  # como Omar
    for clave in ("a_registrar", "archivados", "lo_grabado"):
        assert not pa.puede(pa.POR_CLAVE[clave], mostrador)
        assert pa.puede(pa.POR_CLAVE[clave], mostrador | {"farmaceuticas"})


def _como_german():
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from test_app import _con_perfiles, _entrar

    return _entrar(_con_perfiles(), "roc")


def _acceso(at, etiqueta):
    at.session_state["consulta_cat"] = etiqueta
    at.run()
    assert not at.exception, etiqueta
    return at


def test_accesos_rapidos_por_grupo_y_se_pliegan():
    at = _app()
    # Edu, 19/12/2026: cada grupo es un desplegable
    assert [e.label for e in at.expander if (e.key or "").startswith("acc_desplegable_")] == [
        "🏷️ Precios y ofertas", "💊 Medicamentos", "🏥 Obras sociales y médicos", "📘 Personal e instructivos"]
    for cual in ["🎟️ Códigos de descuentos por laboratorio/proveedores", "🗄️ Cajones", "💊 Psicotrópicos y estupefacientes (ANMAT)",
                 "🕒 Horarios de la semana", "👨‍⚕️ Médicos e ISSPSE", "💊 Vademécums", "🏥 Obras sociales en la Mitre",
                 "🗺️ Obras sociales por sucursal", "📘 Instructivos"]:
        _acceso(at, cual)
        assert any(m.value == f"#### {cual}" for m in at.markdown), cual
        assert any(e.label == "🔄 Ver otro" for e in at.expander)
        if cual != "🎟️ Códigos de descuentos por laboratorio/proveedores":
            assert len(at.dataframe[-1].value) > 0, cual


def test_cajones_con_buscador():
    at = _acceso(_app(), "🗄️ Cajones")
    at.text_input(key="buscar_vg_cajones").input("zzzz").run()
    assert not at.exception and any("No hay nada" in w.value for w in at.warning)


def test_german_ve_solo_lo_suyo_en_accesos():
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from test_app import _con_perfiles, _entrar

    at = _entrar(_con_perfiles(), "roc")
    opciones = [o for p in at.pills if (p.key or "").startswith("acc_grupo_") for o in p.options]
    sin_emoji = {re.sub(r"^[^\w]+", "", o) for o in opciones}  # con o sin emoji según la versión de Streamlit
    assert "Obras sociales por sucursal" in sin_emoji and "Vademécums" not in sin_emoji
    textos = _buscar(at, "a registrar")
    assert "no está en tu perfil" in textos  # trazabilidad: solo farmacéuticas y Omar

