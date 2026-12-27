from datetime import date

import pytest

from lector import ofertas_clientes as oc
from lector import stock_mitre
from lector.ofertas import Oferta

HOY = date(2026, 12, 27)


def oferta(codigo="7790000000011", producto="CREMA FACIAL X 50", desc=0.3, hasta=date(2027, 1, 3), **k):
    base = dict(id="", producto=producto, presentacion="", codigo=codigo, laboratorio="X", oferta="Descuento", descuento=desc,
                precio=10000.0, desde=date(2026, 12, 15), hasta=hasta, nota="", rubro="", origen="proveedores")
    base.update(k)
    return Oferta(**base)


@pytest.fixture(autouse=True)
def sin_aprobados(monkeypatch, tmp_path):
    monkeypatch.setattr(oc, "aprobados", lambda: set())
    monkeypatch.setattr(oc, "_venta_libre", lambda: set())
    monkeypatch.setattr(oc.zafiro, "precio", lambda c: None)
    monkeypatch.setattr(stock_mitre, "ARCHIVO", tmp_path / "no_hay_stock.csv")  # filtro apagado salvo en su prueba


def test_perfumeria_vigente_se_muestra_con_descuento_real():
    t = oc.todas([[oferta()]], HOY)
    assert len(t) == 1 and t[0].pct == 30 and t[0].final == 7000 and t[0].dias == 7


def test_sin_dato_de_venta_libre_no_se_muestra_y_va_a_dudosos():
    o = oferta(producto="ZZZ MEDICAMENTO 500", otc=True)
    assert oc.todas([[o]], HOY) == []
    assert oc.dudosos([[o]], HOY) == [o]


def test_aprobado_por_edu_o_lista_anmat_se_muestra(monkeypatch):
    o = oferta(producto="ZZZ MEDICAMENTO 500", otc=True)
    assert len(oc.todas([[o]], HOY, aprobadas={"7790000000011"})) == 1
    monkeypatch.setattr(oc, "_venta_libre", lambda: {"7790000000011"})
    assert oc.todas([[o]], HOY)[0].venta_libre


def test_vencida_sin_codigo_2x1_y_poco_descuento_no_van():
    assert oc.todas([[oferta(hasta=date(2026, 12, 20))]], HOY) == []
    assert oc.todas([[oferta(codigo="")]], HOY) == []
    assert oc.todas([[oferta(desc=0.02)]], HOY) == []
    assert oc.todas([[oferta(oferta="2x1", descuento=None)]], HOY) == []


def test_ultimos_dias_y_una_por_producto():
    lista = [oferta(codigo=f"779000000001{i}", producto="PAÑAL BABYSEC X8", desc=0.5) for i in range(5)]
    lista.append(oferta(codigo="7790000000099", producto="CREMA MANOS X 50", desc=0.2, hasta=HOY))
    sel = oc.seleccion(oc.todas([lista], HOY), HOY)
    assert sel[0]["tipo"] == "ultimos" and sel[0]["titulo"] == "¡Último día!"
    assert len([s for s in sel if s["nombre"].startswith("PAÑAL")]) == 1


def test_relacionada_mismo_rubro_otro_codigo():
    t = oc.todas([[oferta(), oferta(codigo="7790000000022", producto="CREMA HIDRATANTE X 30", desc=0.4)]], HOY)
    r = oc.relacionada(t, "7790000000011")
    assert r and r["codigo"] == "7790000000022"


def test_stock_apagado_sin_archivo_y_prendido_con_archivo(tmp_path, monkeypatch):
    monkeypatch.setattr(stock_mitre, "ARCHIVO", tmp_path / "Stock_Mitre.csv")
    assert len(oc.todas([[oferta()]], HOY)) == 1  # sin archivo: filtro apagado
    (tmp_path / "Stock_Mitre.csv").write_text("id;codigo;cantidad\n;7790000000011;5\n;7790000000022;0\n", encoding="utf-8")
    stock_mitre._con_stock.cache_clear()
    assert len(oc.todas([[oferta()]], HOY)) == 1
    assert oc.todas([[oferta(codigo="7790000000022")]], HOY) == []  # stock 0
    assert oc.todas([[oferta(codigo="7790000000033")]], HOY) == []  # no figura
    stock_mitre._con_stock.cache_clear()


def test_fechas_especiales():
    assert oc.fecha_especial(date(2027, 1, 3))[0].startswith("Para Reyes")
    assert oc.fecha_especial(date(2026, 5, 5)) is None


def test_alternan_los_rubros():
    lista = [oferta(codigo=f"77900000{i:04d}", producto=f"PROTECTOR SOLAR FPS {i}", desc=0.5) for i in range(4)]
    lista += [oferta(codigo=f"77900001{i:04d}", producto=f"PERFUME EDT {i}", desc=0.4) for i in range(4)]
    seleccion = oc.seleccion(oc.todas([lista], HOY), HOY, maximo=8)
    grupos = [oc.grupo(oc.Tarjeta(s["codigo"], s["nombre"], "", s["rubro"], 1, 1, 1, None, None, False)) for s in seleccion]
    assert all(a != b for a, b in zip(grupos, grupos[1:]))
    assert oc.conteo(oc.todas([lista], HOY))["Solares"] == 4
