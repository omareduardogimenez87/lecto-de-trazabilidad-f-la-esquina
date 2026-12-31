"""Ofertas de enero 2027 (Edu, 31/12/2026): se cargan antes de tiempo y no se muestran hasta el 04/01."""
from datetime import date
from pathlib import Path

import pytest

from lector import ofertas, precios, proveedores

REAL = Path(__file__).resolve().parent.parent / "consultas"


@pytest.fixture
def archivos_reales(monkeypatch):
    monkeypatch.setattr(proveedores, "ARCHIVO", REAL / "Acciones_Proveedores_Mes.xlsx")
    monkeypatch.setattr(ofertas, "ARCHIVO_MES", REAL / "Ofertas_Mes_Sucursales.xlsx")
    monkeypatch.setattr(precios, "ARCHIVO", REAL / "Precios_Quincena.docx")


def test_anio_cercano():
    assert ofertas.anio_cercano(4, 1, date(2026, 12, 31)) == 2027
    assert ofertas.anio_cercano(28, 12, date(2027, 1, 2)) == 2026
    assert ofertas.anio_cercano(15, 6, date(2026, 6, 1)) == 2026


def test_sucursales_enero_no_vigente_antes_del_04(archivos_reales):
    for hoy in (date(2026, 12, 31), date(2027, 1, 3)):
        mes = ofertas.leer_mes(hoy=hoy)
        enero = [o for o in mes if o.desde == date(2027, 1, 4)]
        assert enero and all(o.hasta == date(2027, 1, 17) for o in enero)
        assert not any(o.vigencia(hoy) == "vigente" for o in enero)
    hoy = date(2027, 1, 4)
    mes = ofertas.leer_mes(hoy=hoy)
    assert {o.vigencia(hoy) for o in mes if o.desde == date(2027, 1, 4)} == {"vigente"}
    assert not any(o.vigencia(hoy) == "vigente" for o in mes if o.hasta == date(2027, 1, 3))


def test_word_de_enero_se_suma_al_de_diciembre(archivos_reales):
    assert len(precios.archivos()) >= 2
    todas = precios.leer()
    assert {(o.desde, o.hasta) for o in todas} >= {(date(2026, 12, 15), date(2027, 1, 3)), (date(2027, 1, 4), date(2027, 1, 17))}
    assert not any(o.vigencia(date(2027, 1, 3)) == "vigente" for o in todas if o.desde == date(2027, 1, 4))


def test_proveedores_enero_cada_solapa_con_su_vigencia(archivos_reales):
    lectura = proveedores.leer.__wrapped__(hoy=date(2027, 1, 5))
    por = {(o.laboratorio, o.desde, o.hasta) for o in lectura.ofertas}
    assert ("Isdin", date(2027, 1, 2), date(2027, 1, 17)) in {(l.title() if l.isupper() else l, d, h) for l, d, h in por} or \
        any(l.lower() == "isdin" and d == date(2027, 1, 2) and h == date(2027, 1, 17) for l, d, h in por)
    assert any(l.lower() == "loreal" and d == date(2027, 1, 4) and h == date(2027, 1, 31) for l, d, h in por)
    assert any(l.lower() == "caviahue" and d == date(2027, 1, 4) and h == date(2027, 1, 31) for l, d, h in por)
    assert all(o.hasta.year == 2027 for o in lectura.ofertas)
