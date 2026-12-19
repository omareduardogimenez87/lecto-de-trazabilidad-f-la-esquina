"""Lo que se arma de una tabla (Excel, PDF, HTML) se guarda mientras la tabla no cambie (17/12/2026)."""

import pandas as pd

import exportar
from lector import registro
from lector.cache_tabla import por_tabla


def test_se_arma_una_sola_vez_si_la_tabla_no_cambia():
    llamadas = []

    @por_tabla()
    def armar(df, titulo=""):
        llamadas.append(1)
        return f"{titulo}:{len(df)}"

    t = pd.DataFrame({"a": ["1", "2"], "b": ["x", "y"]})
    assert armar(t, "T") == armar(t.copy(), "T") == "T:2"
    assert len(llamadas) == 1
    assert armar(t, "otro título") == "otro título:2"  # otro título: se arma de nuevo
    t2 = t.copy()
    t2.loc[0, "b"] = "z"
    armar(t2, "T")  # otro contenido: se arma de nuevo
    assert len(llamadas) == 3


def test_guarda_solo_las_ultimas():
    llamadas = []

    @por_tabla(maximo=2)
    def armar(df, titulo=""):
        llamadas.append(1)
        return 1

    for i in range(3):
        armar(pd.DataFrame({"a": [str(i)]}))
    armar(pd.DataFrame({"a": ["0"]}))  # la primera ya se olvidó
    assert len(llamadas) == 4


def test_excel_pdf_y_html_siguen_dando_lo_mismo():
    t = pd.DataFrame({"gtin": ["07795312345678"], "serie": ["A1"]})
    xlsx = registro.a_excel(t, "Titulo")
    assert xlsx[:2] == b"PK" and registro.a_excel(t, "Titulo") is xlsx
    assert exportar.tabla_pdf(t, "Titulo")[:4] == b"%PDF"
    assert "07795312345678" in exportar.tabla_html(t, "Titulo")


def test_diferido_arma_el_archivo_al_pedirlo():
    d = exportar.diferido(lambda a, b: a + b, 1, 2)
    assert (d() if callable(d) else d) == 3
