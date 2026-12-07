"""Pedidos de informes al Asistente con frases (Edu, 7/12/2026)."""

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
        {"fecha_registro": "06/12/2026 10:00:00", "usuario": "Maxi", "revisado_por": ""},
        {"fecha_registro": "07/12/2026 10:00:00", "usuario": "Claudia", "revisado_por": ""},
    ])
    ped = pd.DataFrame([
        {"fecha": "06/12/2026 09:00:00", "usuario": "Maxi", "tipo": "🚫 Faltante", "estado": "nuevo",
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
    i = pa.informe(pa.entender("trazabilidad de ayer", HOY), d, ["Maxi", "Yessi"])
    assert i.titulo.endswith(": 1") and "Maxi" in i.lineas[0]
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
