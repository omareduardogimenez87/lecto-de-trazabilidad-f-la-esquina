"""Turnos de una persona para el contador del reloj (Edu, 19/12/2026)."""

from datetime import datetime

from lector import consultas, turnos


def test_tramos_de_una_celda():
    assert turnos.tramos("9–13 / 18–22") == [(540, 780), (1080, 1320)]
    assert turnos.tramos("15:30–00") == [(930, 1440)]  # termina a medianoche, del día siguiente
    assert turnos.tramos("7:30–15:30") == [(450, 930)]
    assert turnos.tramos("VAC") == [] and turnos.tramos("—") == []


def test_cada_uno_encuentra_su_fila_por_nombre_o_sobrenombre():
    filas = consultas.leer().tabla_horario[1]
    for nombre, apellido in (("Sabri", "Sayago"), ("Yessi", "Guzmán"), ("Omar", "Giménez"), ("Majo", "Sardaña"),
                             ("Sol", "Orellana"), ("Flor", "Stancampiano"), ("Gastón", "Colucci"), ("Germán F.", "Francavilla"), ("Germán", "Ibarra")):
        fila = turnos.fila_de(nombre, filas)
        assert fila and apellido in fila[0], nombre
    assert turnos.fila_de("Nadie", filas) is None


def test_turnos_con_hora_de_argentina():
    base = consultas.leer()
    lista = turnos.turnos("Omar", base)
    assert lista and all(i < f for i, f in lista)
    inicio, fin = lista[0]
    assert inicio.tzinfo is not None and inicio.utcoffset().total_seconds() == -3 * 3600
    assert inicio.date() == base.periodo[0] or inicio.date() > base.periodo[0]
    assert (fin - inicio).total_seconds() > 0
    assert turnos.turnos("Nadie", base) == []


def test_turno_que_cruza_la_medianoche():
    base = consultas.leer()
    dias = {i.date(): (i, f) for p in ("Sabri", "Heber", "Daiana") for i, f in turnos.turnos(p, base) if f.hour == 0 and f.minute == 0}
    for (i, f) in dias.values():
        assert f.date() > i.date()


def test_para_reloj_es_json_o_vacio():
    import json
    assert turnos.para_reloj(None) == "[]" and turnos.para_reloj("Nadie") == "[]"
    datos = json.loads(turnos.para_reloj("Omar"))
    assert datos and all(isinstance(i, int) and f > i for i, f in datos)
    assert datetime.fromtimestamp(datos[0][0] / 1000, turnos.TZ).hour in range(0, 24)


def _reloj_en_sesion(perfil):
    from pathlib import Path

    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file(str(Path(__file__).resolve().parent.parent / "app.py"), default_timeout=60)
    at.secrets.update(clave_omar="omar1", clave_german="german1")
    at.run()
    at.text_input(key="clave_ingresada").input(perfil).run()
    assert not at.exception
    return [e for e in at.get("iframe") if "const TURNOS" in e.proto.srcdoc]


def test_sesion_de_omar_y_german_tiene_el_reloj_arriba_del_asistente():
    """Edu, 19/12/2026: en la sesión de Omar y en la de Germán ROC el reloj va junto al Asistente."""
    for clave in ("omar1", "german1"):
        assert len(_reloj_en_sesion(clave)) == 1, clave


def test_planilla_el_contador_aparece_apenas_se_toca_el_nombre(tmp_path, monkeypatch):
    """Link de las farmacéuticas: sin identificarse el reloj no lleva turnos; al tocar su nombre, ya los lleva."""
    from pathlib import Path

    from streamlit.testing.v1 import AppTest

    from lector import registro

    monkeypatch.setattr(registro, "ARCHIVO", tmp_path / "registros.csv")
    at = AppTest.from_file(str(Path(__file__).resolve().parent.parent / "app.py"), default_timeout=60)
    at.query_params["planilla-trazabilidad"] = ""
    at.run()

    def turnos_del_reloj():
        return [e.proto.srcdoc.split("const TURNOS = ")[1].split(";")[0] for e in at.get("iframe") if "const TURNOS" in e.proto.srcdoc]

    assert turnos_del_reloj() == []  # Edu, 24/12/2026: antes de tocar el avatar solo se ve el inicio de sesión
    at.pills(key="pl_quien_0").set_value("Fernanda")
    at.run()
    assert turnos_del_reloj() and turnos_del_reloj()[0] not in ("[]", "")


def test_un_solo_reloj_en_cada_pantalla():
    """Edu, 19/12/2026: el reloj va adentro del recuadro del Asistente; no se repite aparte (clientes no tiene Asistente)."""
    from pathlib import Path

    from streamlit.testing.v1 import AppTest

    app = str(Path(__file__).resolve().parent.parent / "app.py")
    for link in ("consulta-precios", "planilla-trazabilidad", "consulta-clientes"):
        at = AppTest.from_file(app, default_timeout=60)
        at.secrets.update(clave_app="mostra", clave_omar="omar1", entran_todos_los_perfiles=True)
        at.query_params[link] = ""
        at.run()
        if link == "planilla-trazabilidad":
            at.pills(key="pl_quien_0").set_value("Fernanda").run()
        if link == "consulta-precios":  # primero se inicia sesión (Edu, 24/12/2026)
            pill = next(p for p in at.pills if (p.key or "").startswith("pl_precios_entrar_") and any("Johana" in o for o in p.options))
            pill.set_value(next(o for o in pill.options if "Johana" in o)).run()
        assert not at.exception, link
        assert len([e for e in at.get("iframe") if "const TURNOS" in e.proto.srcdoc]) == 1, link
