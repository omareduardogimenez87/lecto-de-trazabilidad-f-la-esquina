import datetime as dt

import marcaje_cronograma as mc

D = dt.date(2026, 12, 31)


def _r(h, t, f="2026-12-31"):
    return {"fecha": f, "hora": h, "usuario": "Omar", "tipo": t, "resultado": "ok", "motivo": "", "precision_m": "9",
            "distancia_m": "3", "manual": ""}


def _h(*tramos, dia=D):
    return [(dt.datetime(dia.year, dia.month, dia.day, a, am), dt.datetime(dia.year, dia.month, dia.day, b, bm))
            for a, am, b, bm in tramos]


AHORA = dt.datetime(2026, 12, 31, 17, 30)


def test_entrada_tarde_como_la_captura():
    c = mc.comparar_dia([_r("17:21:00", "entrada")], "Omar", D, _h((12, 30, 20, 30)), AHORA)
    assert mc.texto_entrada(c["entrada_min"][0]) == "4 h 51 min tarde"
    assert c["pendiente"] and c["de_mas_min"] is None
    assert mc.linea_de_marca(c, "entrada") == "4 h 51 min tarde (tu turno: 12:30 a 20:30)"


def test_horas_de_mas_y_salida():
    regs = [_r("12:20:00", "entrada"), _r("21:30:00", "salida")]
    c = mc.comparar_dia(regs, "Omar", D, _h((12, 30, 20, 30)), AHORA)
    assert c["entrada_min"] == [-10] and c["salida_min"] == [60]
    assert c["trabajado_min"] == 550 and c["de_mas_min"] == 70 and c["de_menos_min"] == 0
    assert "10 min antes" in mc.texto_resumen(c) and "1 h 10 min" in mc.texto_resumen(c)


def test_horas_de_menos():
    c = mc.comparar_dia([_r("12:30:00", "entrada"), _r("19:30:00", "salida")], "Omar", D, _h((12, 30, 20, 30)), AHORA)
    assert c["de_menos_min"] == 60 and c["de_mas_min"] == 0 and c["salida_min"] == [-60]


def test_cortado_con_dos_tramos_marcados():
    regs = [_r("08:55:00", "entrada"), _r("13:05:00", "salida"), _r("18:00:00", "entrada"), _r("22:30:00", "salida")]
    c = mc.comparar_dia(regs, "Omar", D, _h((9, 0, 13, 0), (18, 0, 22, 0)), AHORA)
    assert c["entrada_min"] == [-5, 0] and c["salida_min"] == [5, 30]
    assert c["esperado_min"] == 480 and c["trabajado_min"] == 520 and c["de_mas_min"] == 40


def test_cortado_con_una_sola_marca_descuenta_el_corte():
    regs = [_r("09:00:00", "entrada"), _r("22:00:00", "salida")]
    c = mc.comparar_dia(regs, "Omar", D, _h((9, 0, 13, 0), (18, 0, 22, 0)), AHORA)
    assert c["trabajado_min"] == 480 and c["de_mas_min"] == 0 and c["notas"]


def test_franco_o_sin_horario_y_sin_marcas():
    c = mc.comparar_dia([_r("09:00:00", "entrada"), _r("13:00:00", "salida")], "Omar", D, [], AHORA)
    assert c["sin_turno"] and c["trabajado_min"] == 240 and "no hay con qué comparar" in c["notas"][0]
    assert mc.texto_resumen(mc.comparar_dia([], "Omar", D, _h((9, 0, 13, 0)), AHORA)) == ""


def test_turno_de_noche_cuenta_el_dia_que_entro():
    h = [(dt.datetime(2026, 12, 30, 22), dt.datetime(2026, 12, 31, 6))]
    regs = [_r("22:10:00", "entrada", "2026-12-30"), _r("06:00:00", "salida", "2026-12-31")]
    c = mc.comparar_dia(regs, "Omar", dt.date(2026, 12, 30), h, AHORA)
    assert c["entrada_min"] == [10] and c["salida_min"] == [0] and c["de_mas_min"] == 0
