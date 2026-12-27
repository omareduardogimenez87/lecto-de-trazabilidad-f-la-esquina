import datetime as dt

import marcaje

P = (-27.7834, -64.2642)  # punto de prueba (no es la farmacia real)


def test_dentro_y_fuera():
    assert marcaje.evaluar(P[0], P[1], 10, P) == (True, "")
    ok, motivo = marcaje.evaluar(P[0] + 0.002, P[1], 10, P)  # ~220 m
    assert not ok and "Fuera del área" in motivo


def test_gps_malo_y_sin_punto():
    assert not marcaje.evaluar(P[0], P[1], 300, P)[0]
    assert marcaje.evaluar(P[0], P[1], 10, None)[1].startswith("Falta cargar") or marcaje.cargar_punto()


def test_no_guarda_coordenadas():
    f = marcaje.nueva_marca("Omar", P[0], P[1], 12, [], dt.datetime(2026, 12, 27, 8, 0, 5), P)
    assert set(f) == set(marcaje.COLUMNAS) and str(P[0]) not in " ".join(f.values())


def test_entrada_salida_y_horas():
    regs = []
    for h, esperado in (("08:00:00", "entrada"), ("12:30:00", "salida")):
        f = marcaje.nueva_marca("Omar", P[0], P[1], 10, regs, dt.datetime(2026, 12, 27, *map(int, h.split(":"))), P)
        assert f["tipo"] == esperado and f["resultado"] == "ok"
        regs.append(f)
    assert marcaje.texto_horas(marcaje.horas_del_dia(regs, "Omar", "2026-12-27")) == "4 h 30 min"


def test_solo_omar():
    f = marcaje.nueva_marca("Silvia", P[0], P[1], 10, [], dt.datetime(2026, 12, 27, 8), P)
    assert f["resultado"] == "rechazado"
