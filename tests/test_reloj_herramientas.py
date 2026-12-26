"""Calculadora, calendario y notas rápidas del reloj; ícono de QR aparte (Edu, 24/12/2026)."""
import json
from pathlib import Path

import pandas as pd
import pytest

import notas_rapidas
import seccion_precios
from lector import registro


def _df(filas):
    return pd.DataFrame(filas, columns=registro.COLUMNAS_NOTAS_RELOJ)


def test_cada_uno_ve_sus_notas_personales_y_las_del_equipo():
    df = _df([["1", "24/12/2026 10:00:00", "Omar", "personal", "mía", "nueva"],
              ["2", "24/12/2026 10:01:00", "Fer", "personal", "de Fer", "nueva"],
              ["3", "24/12/2026 10:02:00", "Fer", "equipo", "para todos", "nueva"]])
    omar = notas_rapidas.vigentes(df, "Omar")
    assert [n["texto"] for n in omar] == ["para todos", "mía"]  # la más nueva primero; la personal de Fer no se ve
    assert [n["mia"] for n in omar] == [False, True]
    assert omar[0]["autor"] == "Fer" and omar[0]["alcance"] == "equipo"


def test_nota_borrada_no_aparece():
    df = _df([["1", "24/12/2026 10:00:00", "Omar", "equipo", "x", "nueva"],
              ["1", "24/12/2026 10:05:00", "Omar", "", "", "borrar"]])
    assert notas_rapidas.vigentes(df, "Omar") == []


@pytest.fixture
def en_csv(tmp_path, monkeypatch):
    monkeypatch.setattr(registro, "_planilla", None)
    monkeypatch.setattr(registro, "ARCHIVO_NOTAS_RELOJ", tmp_path / "notas.csv")
    notas_rapidas.olvidar()
    yield
    notas_rapidas.olvidar()


def test_guardar_leer_y_borrar_solo_las_propias(en_csv):
    id1 = registro.anotar_nota_reloj("Omar", "personal", "pedir turno\nsegunda línea")
    registro.anotar_nota_reloj("Fer", "equipo", "vales hasta el 28")
    df = registro.leer_notas_reloj()
    assert len(df) == 2 and "segunda línea" in df.iloc[0]["texto"]
    assert [n["texto"] for n in notas_rapidas.vigentes(df, "Omar")] == ["vales hasta el 28", "pedir turno\nsegunda línea"]
    registro.borrar_nota_reloj(id1, "Omar")
    assert [n["texto"] for n in notas_rapidas.vigentes(registro.leer_notas_reloj(), "Omar")] == ["vales hasta el 28"]


def test_las_caras_del_reloj():
    caras, ids = seccion_precios._vistas_reloj(None)
    assert json.loads(ids) == ["vista-reloj", "vista-calculadora", "vista-calendario"]  # clientes: sin notas
    assert "vista-notas" not in caras
    caras, ids = seccion_precios._vistas_reloj(notas_rapidas.para_reloj.__doc__ and "[]")
    assert json.loads(ids)[-1] == "vista-notas" and "nota_envio" in caras


def test_los_qr_salieron_del_reloj():
    caras, _ = seccion_precios._vistas_reloj("[]")
    assert "vista-wifi" not in caras and "vista-wa" not in caras
    qr, ids = seccion_precios._caras_qr(True, True)
    assert ids == ["vista-wifi", "vista-wa", "vista-recetas"] and "imprimir" in qr


def test_script_de_notas_no_trae_comillas_rotas():
    """El JS va dentro de un texto de Python: una comilla mal escapada rompe todo el reloj (probado en navegador)."""
    assert "notaBorrar(\\'' + n.id + '\\')" in seccion_precios._JS_NOTAS


def _reloj_srcdoc(at):
    return [e.proto.srcdoc for e in at.get("iframe") if "const TURNOS" in e.proto.srcdoc]


def test_sesion_de_omar_trae_calculadora_calendario_y_notas_y_el_icono_qr():
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file(str(Path(__file__).resolve().parent.parent / "app.py"), default_timeout=60)
    at.secrets.update(clave_omar="omar1", clave_german="german1")
    at.run()
    at.text_input(key="clave_ingresada").input("omar1").run()
    assert not at.exception
    (reloj,) = _reloj_srcdoc(at)
    assert "vista-calculadora" in reloj and "vista-calendario" in reloj and "vista-notas" in reloj
    assert "vista-wifi" not in reloj  # los QR van en su ícono
    assert any("vista-wifi" in e.proto.srcdoc for e in at.get("iframe"))
    assert at.text_input(key="nota_envio").value == ""  # la caja escondida de las notas


def test_calculadora_con_teclado_y_sin_robarle_teclas_al_lector():
    """Edu, 24/12/2026: la calculadora responde al teclado (probado en navegador con el escáner de por medio); el lector de
    códigos (teclas con menos de 40 ms) y las otras cajas siguen recibiendo sus teclas."""
    js = seccion_precios._CARAS_HERRAMIENTAS
    assert "function teclaCalc" in js and "ahora - ultimaTecla < 40" in js and "st-key-pistola" in js
    assert "Backspace" in js and "Escape" in js


def test_el_reloj_ya_no_se_esconde_al_usar_el_asistente():
    assert "asistente-en-uso" not in seccion_precios.ESTILO_RELOJ_Y_ASISTENTE


def test_cuenta_regresiva_anio_nuevo_en_vivo():
    """Edu, 26/12/2026: faltan días, horas, minutos y segundos para Año Nuevo, en hora de Argentina."""
    fuente = Path(__file__).resolve().parents[1].joinpath("app.py").read_text(encoding="utf-8")
    assert "cuentaAnioNuevo" in fuente and "Date.UTC(y + 1, 0, 1, 3, 0, 0)" in fuente
    assert "¡Feliz Año Nuevo!" in fuente and "id=\"aviso-fiesta\"" in fuente


def test_agenda_guardar_ver_editar_borrar(tmp_path, monkeypatch):
    """Agenda del calendario: cada uno ve lo suyo y lo del equipo; solo el autor edita o borra."""
    import datetime as dt
    from lector import registro
    monkeypatch.setattr(registro, "_planilla", None)
    monkeypatch.setattr(registro, "ARCHIVO_AGENDA_RELOJ", tmp_path / "agenda.csv")
    a = registro.anotar_agenda_reloj("Omar", "personal", "2026-12-30", "09:30", True, "Llamar al laboratorio")
    registro.anotar_agenda_reloj("Omar", "equipo", "2026-12-30", "", True, "Inventario")
    hoy = dt.date(2026, 12, 26)
    df = registro.leer_agenda_reloj()
    del_omar = notas_rapidas.agenda_vigentes(df, "Omar", hoy)
    assert len(del_omar) == 2 and del_omar[0]["aviso"] is True and del_omar[1]["aviso"] is False  # sin hora no hay aviso
    otra = notas_rapidas.agenda_vigentes(df, "Yesica", hoy)
    assert [x["texto"] for x in otra] == ["Inventario"] and not otra[0]["mia"]
    registro.borrar_agenda_reloj(a, "Omar")
    assert [x["texto"] for x in notas_rapidas.agenda_vigentes(registro.leer_agenda_reloj(), "Omar", hoy)] == ["Inventario"]
    assert notas_rapidas._dia_valido("2026-02-30") is None and notas_rapidas._hora_valida("25:00") == ""
