"""😊 Experiencia de clientes (Edu, 23/12/2026): 5 caritas en ?consulta-clientes y resumen para Omar."""
from datetime import datetime
from pathlib import Path

import pandas as pd
from streamlit.testing.v1 import AppTest

import experiencia
from lector import registro

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def _app():
    at = AppTest.from_file(APP, default_timeout=60)
    at.secrets.update(clave_app="mostra", clave_omar="omar1", clave_lista_precios="precios", entran_todos_los_perfiles=True)
    at.query_params["consulta-clientes"] = ""
    return at


def test_carita_feliz_se_anota_sin_preguntar(tmp_path, monkeypatch):
    monkeypatch.setattr(registro, "ARCHIVO_EXPERIENCIA", tmp_path / "exp.csv")
    at = _app()
    at.run()
    assert not at.exception and [b for b in at.button if b.key == "exp_4"]
    at.button(key="exp_4").click().run()
    assert not at.exception and any("Gracias" in m.value for m in at.markdown)
    df = registro.leer_experiencia()
    assert list(df["puntaje"]) == ["4"] and list(df["comentario"]) == [""]


def test_carita_enojada_pide_comentario_opcional(tmp_path, monkeypatch):
    monkeypatch.setattr(registro, "ARCHIVO_EXPERIENCIA", tmp_path / "exp.csv")
    at = _app()
    at.run()
    at.button(key="exp_1").click().run()
    assert not at.exception and not (tmp_path / "exp.csv").exists()  # todavía no se anotó
    at.text_input(key="_exp_comentario").input("Tardaron mucho").run()
    at.button(key="exp_enviar").click().run()
    df = registro.leer_experiencia()
    assert list(df["puntaje"]) == ["1"] and list(df["comentario"]) == ["Tardaron mucho"]


def test_resumen_promedio_y_periodos():
    df = pd.DataFrame({"fecha": ["20/12/2026 10:00:00", "23/12/2026 09:00:00", "23/12/2026 11:00:00"],
                       "puntaje": ["5", "2", "4"], "comentario": ["", "Mucha espera", ""]})
    hoy = datetime(2026, 12, 23, 12, 0)
    r = experiencia.resumen(df, "hoy", hoy)
    assert r["cantidad"] == 2 and r["promedio"] == 3.0 and r["comentarios"][0][2] == "Mucha espera"
    assert experiencia.resumen(df, "todo", hoy)["cantidad"] == 3
    assert experiencia.resumen(df.iloc[0:0], "hoy", hoy)["promedio"] is None
