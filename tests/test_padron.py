from lector import padron


def test_consulta_por_codigo_sin_datos_personales():
    clave = "clave-de-prueba"
    datos = {"listas": {"OSDOP": [padron.codigo("25333620", clave)], "Cobertura especial": [padron.codigo("25333620", clave)]}}
    assert padron.consultar(datos, "25.333.620", clave) == ["OSDOP", "Cobertura especial"]
    assert padron.consultar(datos, "11111111", clave) == []
    assert padron.consultar(datos, "25333620", "otra-clave") == []


def test_dni_de_la_pregunta():
    assert padron.dni_de_la_pregunta("dni 25.333.620") == "25333620"
    assert padron.dni_de_la_pregunta("osdop 25333620") == "25333620"
    assert padron.dni_de_la_pregunta("7793742001673") is None


def test_dni_solo_el_numero():
    assert padron.dni_de_la_pregunta("25333620") == "25333620"
    assert padron.dni_de_la_pregunta(" 25.333.620 ") == "25333620"
    assert padron.dni_de_la_pregunta("5333620") == "5333620"
    assert padron.dni_de_la_pregunta("1234567890") is None  # SKU
    assert padron.dni_de_la_pregunta("2911") is None


def test_isspse_por_dni():
    assert padron.dni_de_la_pregunta("isspse 20868328") == "20868328"
    assert padron.dni_de_la_pregunta("issp 20868328") == "20868328"
    assert padron.dni_de_la_pregunta("ISSP 20.868.328") == "20868328"
    assert "ISSPSE" in padron.leer().get("listas", {})


def test_avisa_si_la_clave_de_secrets_es_otra():
    clave = "clave-de-prueba"
    datos = {"listas": {"ISSPSE": [padron.codigo("36878990", clave)]}, "controles": {"ISSPSE": padron.control(clave)}}
    assert padron.listas_con_otra_clave(datos, clave) == []
    assert padron.listas_con_otra_clave(datos, "otra") == ["ISSPSE"]
    assert padron.consultar(datos, "36878990", clave) == ["ISSPSE"]


def test_padrones_cargados_traen_control():
    assert set(padron.leer().get("controles", {})) == {"OSDOP", "OSDOP Monotributo", "Cobertura especial", "ISSPSE"}


def test_mes_en_curso_y_al_dia():
    from datetime import date

    assert padron.mes_en_curso(date(2026, 12, 4)) == "diciembre 2026"
    assert padron.esta_al_dia("Diciembre 2026", date(2026, 12, 31))
    assert not padron.esta_al_dia("noviembre 2026", date(2026, 12, 1))
    assert not padron.esta_al_dia("", date(2026, 12, 1))


def test_isspse_subido_desde_la_app_reemplaza_la_lista_y_las_bajas_no_figuran(tmp_path, monkeypatch):
    import io
    from openpyxl import Workbook
    from lector import padron, registro
    monkeypatch.setattr(registro, "CARPETA", tmp_path)
    monkeypatch.setattr(registro, "_planilla", None)
    padron.olvidar_guardado()
    libro = Workbook()
    hoja = libro.active
    hoja.append(["Aporte", "Concepto", "Apellido y Nombre", "Documento Nro."])
    for dni in (20111222, 20111222, 27333444):  # la misma persona sale dos veces
        hoja.append(["APORTE PREVISIONAL", "X", "NOMBRE", dni])
    pie = io.BytesIO()
    libro.save(pie)
    dnis = padron.dnis_de_excel(pie.getvalue())
    assert dnis == ["20111222", "27333444"]
    assert padron.guardar_isspse(dnis, "clave", "2026-12") == 2
    datos = padron.leer()
    assert padron.consultar(datos, "20111222", "clave") == ["ISSPSE"]
    assert padron.consultar(datos, "99999999", "clave") == []
    assert datos["meses"]["ISSPSE"] == "2026-12"
    assert "ISSPSE" not in padron.listas_con_otra_clave(datos, "clave")
    padron.olvidar_guardado()
