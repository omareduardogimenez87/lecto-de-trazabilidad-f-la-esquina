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
    assert len(carteles.vencidas_para_guardar(lista, hoy)) == 1  # la de octubre es más vieja de una semana


def test_cada_vencimiento_dura_una_semana_y_la_tanda_anterior_suma(tmp_path):
    """Edu, 13/12/2026: la tanda que vence el 14/12 tiene su botón hasta el 21/12; lo mismo con cada vencimiento."""
    archivo = tmp_path / "tanda.csv"
    archivo.write_text("hasta;codigo;producto;presentacion;laboratorio;oferta\n"
                       "2026-12-14;779;LECHE;x1;Nestle;20%\n2026-12-14;780;PAN;x2;;\n2026-12-01;781;VIEJO;x1;;\n",
                       encoding="utf-8-sig")
    tanda = carteles.tanda_anterior(archivo)
    assert len(tanda) == 3 and tanda[0][:3] == ["2026-12-14", "779", "LECHE"]
    nueva = [_o("NUEVO", date(2027, 1, 3))]
    assert carteles.retirar_por_fecha(nueva, tanda, date(2026, 12, 15)) == [(date(2026, 12, 14), ["LECHE x1", "PAN x2"])]
    assert carteles.retirar_por_fecha(nueva, tanda, date(2026, 12, 14))[0][0] == date(2026, 12, 14)  # vencen hoy
    assert carteles.retirar_por_fecha(nueva, tanda, date(2026, 12, 21))[0][0] == date(2026, 12, 14)
    assert carteles.retirar_por_fecha(nueva, tanda, date(2026, 12, 22)) == []  # pasó la semana
    assert carteles.tanda_anterior(tmp_path / "no_existe.csv") == []
