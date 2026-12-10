from datetime import date

from lector import carteles
from lector.ofertas import Oferta


def _o(n, h):
    return Oferta("1", n, "x10", "779", "lab", "20%", 0.2, None, date(2026, 12, 1), h, "")


def test_retirar_por_fecha_y_vencidas_guardadas():
    hoy = date(2026, 12, 10)
    lista = [_o("A", date(2026, 12, 7)), _o("C", date(2026, 12, 12)), _o("D", date(2026, 10, 1))]
    guardadas = [("2026-12-05", "1", "Z", "x1", "", "")]
    grupos = carteles.retirar_por_fecha(lista, guardadas, hoy)
    assert [f for f, _ in grupos] == [date(2026, 12, 12), date(2026, 12, 7), date(2026, 12, 5)]
    assert len(carteles.vencidas_para_guardar(lista, hoy)) == 1  # la de octubre es más vieja de 30 días
