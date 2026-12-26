"""Tablero de Omar (20/12/2026): lectura de informes, alertas, indicadores y uso por persona."""
from datetime import date, datetime

import pandas as pd

import tablero
from lector import ofertas, registro


def test_numeros_y_fechas_argentinos():
    assert tablero.numero("1.234,56") == 1234.56 and tablero.numero("$ 1.200") == 1200 and tablero.numero("x") is None
    assert tablero.fecha("05/12/2026") == date(2026, 12, 5) and tablero.fecha("02/2027") == date(2027, 2, 28)


def test_columnas_se_adivinan_y_se_normaliza():
    df = pd.DataFrame({"Fecha Venta": ["01/12/2026"], "Descripción": ["X"], "Cant.": ["2"], "Total": ["100"]})
    sug = tablero.adivinar_columnas(df, "ventas")
    assert sug["fecha"] == "Fecha Venta" and sug["producto"] == "Descripción" and sug["importe"] == "Total"
    assert list(tablero.normalizar_informe(df, "ventas", sug).columns) == tablero.CAMPOS["ventas"]


def test_ventas_por_dia_suma_el_mismo_dia():
    v = pd.DataFrame({"fecha": ["01/12/2026", "01/12/2026", "02/12/2026"], "cantidad": ["1", "2", "1"], "importe": ["100", "50,5", "10"]})
    r = tablero.ventas_por_dia(v)
    assert list(r["importe"]) == [150.5, 10]


def test_alertas_de_vencimiento_y_stock():
    s = pd.DataFrame({"producto": ["A", "B", "C"], "stock": ["1", "10", "2"], "minimo": ["", "", "5"],
                      "vencimiento": ["10/01/2027", "10/06/2027", ""]})
    v = tablero.vencimientos_proximos(s, date(2026, 12, 20), 90)
    assert list(v["producto"]) == ["A"]
    assert set(tablero.stock_bajo(s)["producto"]) == {"A", "C"}


def test_uso_por_persona_junta_todo():
    f = "%d/%m/%Y %H:%M:%S"
    uso = pd.DataFrame({"fecha": [datetime(2026, 12, 20, 9).strftime(f)], "usuario": ["Ana"], "accion": [registro.ESCANEO],
                        "detalle": ["779 Algo"], "cantidad": ["1"]})
    bus = pd.DataFrame({"fecha": [datetime(2026, 12, 20, 10).strftime(f)], "usuario": ["Sol"], "busqueda": ["ibu"], "encontro": ["No"]})
    t = tablero.uso_por_persona(uso, bus, pd.DataFrame(), None)
    assert list(t["quién"]) == ["Sol", "Ana"] and "sin resultado" in t["detalle"].iloc[0]


def test_informe_se_guarda_y_se_lee(tmp_path, monkeypatch):
    monkeypatch.setattr(registro, "CARPETA", tmp_path)
    df = pd.DataFrame({"producto": ["A"], "stock": ["2"]})
    registro.guardar_informe("stock", df)
    assert registro.leer_informe("stock")["producto"][0] == "A"


def test_consulta_rapida_une_precio_y_oferta():
    r = tablero.consulta_rapida("ibuprofeno", [], date(2026, 12, 20))
    assert isinstance(r, list)


def _xls_sin_encabezado(tmp_path, filas):
    p = tmp_path / "Rep stock mitre 26-12.xlsx"
    pd.DataFrame(filas).to_excel(p, header=False, index=False)
    return p.read_bytes(), p.name


def _fila(codigo, nombre, stock, precio=100.0):
    return ["", codigo, "779" + codigo, nombre, "LAB", 0.0, 0.0, 0.0, "", precio, "", "", "", "", stock, 46000.5]


def test_stock_mitre_toma_solo_los_que_tienen_stock(tmp_path):
    datos, nombre = _xls_sin_encabezado(tmp_path, [_fila("0000000001", "A", 12.0), _fila("0000000002", "B", 0.0),
                                                   _fila("0000000003", "C", -2.0), _fila("0000000004", "D", -1.6e-16)])
    df, r = tablero.leer_stock_mitre(datos, nombre)
    assert list(df["producto"]) == ["A"] and df["stock"][0] == "12" and df["precio"][0] == "100.00"
    assert r["con_stock"] == 1 and r["negativos"] == 1 and r["unidades"] == 12 and r["filas"] == 4


def test_stock_mitre_no_confunde_otros_excel(tmp_path):
    p = tmp_path / "otro.xlsx"
    pd.DataFrame({"fecha": ["01/12/2026"], "importe": ["10"]}).to_excel(p, index=False)
    assert tablero.leer_stock_mitre(p.read_bytes(), p.name) is None


def test_fecha_en_el_nombre():
    assert tablero.fecha_en_nombre("Rep_Lista_Precios stock sucursal mitre 26-12.xls", date(2026, 12, 27)) == date(2026, 12, 26)
    assert tablero.fecha_en_nombre("sin fecha.xls", date(2026, 12, 27)) == date(2026, 12, 27)
