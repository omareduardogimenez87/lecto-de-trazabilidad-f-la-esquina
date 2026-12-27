"""Búsqueda del Asistente que no se cuelga (27/12/2026): tiendas web lentas y vademécum por renglón."""

import time
import urllib.error

from lector import miniaturas, vademecum
from lector.vademecum import Cobertura


def test_una_tienda_que_no_contesta_no_se_vuelve_a_pedir(monkeypatch):
    llamadas = []

    def lento(req, timeout=None):
        llamadas.append(1)
        raise urllib.error.URLError("timed out")

    monkeypatch.setattr(miniaturas.urllib.request, "urlopen", lento)
    miniaturas._caidos.clear()
    for _ in range(5):
        try:
            miniaturas._pedir("https://tienda-que-no-anda.example/api")
        except OSError:
            pass
    assert len(llamadas) == 1  # las otras 4 fallaron al toque
    miniaturas._caidos.clear()


def test_un_error_de_la_pagina_no_la_da_por_caida(monkeypatch):
    def error(req, timeout=None):
        raise urllib.error.HTTPError("https://x.example/", 500, "boom", {}, None)

    monkeypatch.setattr(miniaturas.urllib.request, "urlopen", error)
    miniaturas._caidos.clear()
    try:
        miniaturas._pedir("https://x.example/api")
    except urllib.error.HTTPError:
        pass
    assert "x.example" not in miniaturas._caidos


def test_precargar_no_espera_mas_que_el_tope(monkeypatch):
    monkeypatch.setattr(miniaturas, "ESPERA_PRECARGA", 0.5)
    monkeypatch.setattr(miniaturas, "foto_de_la_tienda", lambda *a: time.sleep(3))
    miniaturas._ventana[:] = [0.0, -1e9]
    t = time.monotonic()
    miniaturas.precargar([("111111111", "", ""), ("222222222", "", "")])
    assert time.monotonic() - t < 1.5


def test_vademecum_guarda_lo_calculado_y_da_lo_mismo():
    lista = [Cobertura("NUTRILON 1 X 800 G", "Danone", "leche", 40, "7790001", "NUTRILON 1"),
             Cobertura("IBUPROFENO 400 X 20", "Lab", "ibuprofeno", 40, "7790002", "IBUPROFENO")]
    assert [c.codigo for c in vademecum.buscar(lista, "nutrilon 1 x 800")] == ["7790001"]
    assert [c.codigo for c in vademecum.buscar(lista, "ibuprofeno")] == ["7790002"]
    assert vademecum.buscar([lista[0]], "nutrilon") == [lista[0]]
    assert vademecum.buscar([lista[1]], "nutrilon") == []
    assert vademecum.buscar(lista, "") == []
