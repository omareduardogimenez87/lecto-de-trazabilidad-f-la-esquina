"""QR del salón (Edu, 24/12/2026): ?opinion[&punto=X] abre solo las estrellas, sin ingreso, y anota el punto."""
import time
from pathlib import Path

from streamlit.testing.v1 import AppTest

import cartel_opinion
import experiencia
from lector import registro

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def _app(punto="Mostrador"):
    at = AppTest.from_file(APP, default_timeout=60)
    at.secrets.update(clave_app="mostra", clave_omar="omar1", entran_todos_los_perfiles=True)
    at.query_params["opinion"] = ""
    if punto:
        at.query_params["punto"] = punto
    return at


def test_pagina_publica_anota_el_punto(tmp_path, monkeypatch):
    monkeypatch.setattr(registro, "ARCHIVO_EXPERIENCIA", tmp_path / "exp.csv")
    experiencia.olvidar()
    at = _app()
    at.run()
    assert not at.exception
    assert [b.key for b in at.button if b.key and b.key.startswith("exp_")] == [f"exp_{i}" for i in range(1, 6)]
    assert not at.text_input  # sin pedir contraseña ni datos
    at.button(key="exp_5").click().run()
    assert not at.exception
    time.sleep(1)
    assert list(registro.leer_experiencia()["punto"]) == ["Mostrador"]
    at.button(key="exp_listo").click().run()
    assert any("Gracias por responder" in m.value for m in at.markdown)


def test_resumen_por_punto():
    import pandas as pd
    from datetime import datetime
    ahora = registro.ahora().strftime(registro.FORMATO_FECHA)
    df = pd.DataFrame([[ahora, "5", "", "", "", "", "carita", "Entrada"], [ahora, "3", "", "", "", "", "carita", "Entrada"],
                       [ahora, "4", "", "", "", "", "carita", ""]], columns=registro.COLUMNAS_EXPERIENCIA[:8])  # archivo viejo: sin area ni motivos
    r = experiencia.resumen(df, "todo", registro.ahora())
    assert r["por_punto"] == {"Entrada": (2, 4.0)} and r["cantidad"] == 3


def test_cartel_pdf_y_link():
    assert cartel_opinion.url("Mostrador 2").endswith("?opinion&punto=Mostrador%202")
    assert cartel_opinion.url("").endswith("?opinion")
    assert cartel_opinion.pdf(["A", "B"]).startswith(b"%PDF")
