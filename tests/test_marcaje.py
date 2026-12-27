import datetime as dt

import marcaje
import pytest


@pytest.fixture(autouse=True)
def _sin_archivos(tmp_path, monkeypatch):
    monkeypatch.setattr(marcaje, "ARCHIVO_LOCAL", tmp_path / "m.csv")
    monkeypatch.setattr(marcaje, "ARCHIVO_LOCAL_PUNTO", tmp_path / "p.csv")
    monkeypatch.setattr(marcaje, "ARCHIVO_PUNTO", tmp_path / "no.json")

P = (-27.7834, -64.2642)  # punto de prueba (no es la farmacia real)


def test_dentro_lejos_impreciso_y_casi():
    assert marcaje.evaluar(P[0], P[1], 10, P)[:2] == (True, "")
    ok, motivo, d = marcaje.evaluar(P[0] + 0.002, P[1], 10, P)  # ~220 m
    assert not ok and motivo.startswith("Estás lejos") and d > 200
    ok, motivo, _ = marcaje.evaluar(P[0] + 0.0001, P[1], 45, P)  # ~11 m con GPS de ±45
    assert not ok and "no es preciso" in motivo
    ok, motivo, _ = marcaje.evaluar(P[0] + 0.00025, P[1], 20, P)  # ~28 m con ±20: ni sí ni no
    assert not ok and motivo.startswith("Casi")


def test_sin_punto_y_fijar_punto():
    assert marcaje.evaluar(P[0], P[1], 10, None)[1].startswith("Falta fijar")
    ahora = dt.datetime(2026, 12, 27, 9)
    assert not marcaje.fijar_punto(P[0], P[1], 40, "Omar", ahora)[0]
    assert marcaje.fijar_punto(P[0], P[1], 8, "Omar", ahora)[0]
    assert marcaje.cargar_punto() == pytest.approx(P, abs=1e-6)
    f = marcaje.nueva_marca("Omar", P[0], P[1], 8, [], ahora)
    assert f["resultado"] == "ok" and f["distancia_m"] == "0"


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


def test_dia_argentino_y_domingo():
    assert marcaje.ahora_ar().tzinfo is None
    assert dt.date(2026, 12, 27).strftime("%A") == "Sunday"


def test_horario_cortado_y_noche():
    regs = []
    for fecha, h, tipo in (("2026-12-26", "08:00:00", "entrada"), ("2026-12-26", "12:00:00", "salida"),
                           ("2026-12-26", "16:00:00", "entrada"), ("2026-12-26", "20:00:00", "salida"),
                           ("2026-12-26", "22:00:00", "entrada"), ("2026-12-27", "06:00:00", "salida")):
        regs.append({"fecha": fecha, "hora": h, "usuario": "Omar", "tipo": tipo, "resultado": "ok", "motivo": "", "precision_m": "5", "distancia_m": "", "manual": ""})
    assert marcaje.texto_horas(marcaje.horas_del_dia(regs, "Omar", "2026-12-26")) == "16 h 00 min"
    assert marcaje.horas_del_dia(regs, "Omar", "2026-12-27") == dt.timedelta()


def test_salida_pasada_la_medianoche_y_olvido():
    regs = [{"fecha": "2026-12-26", "hora": "22:00:00", "usuario": "Omar", "tipo": "entrada", "resultado": "ok", "motivo": "", "precision_m": "", "distancia_m": "", "manual": ""}]
    assert marcaje.proximo_tipo(regs, "Omar", dt.datetime(2026, 12, 27, 6)) == "salida"
    assert marcaje.proximo_tipo(regs, "Omar", dt.datetime(2026, 12, 27, 20)) == "entrada"


def _r(fecha, hora, tipo, ok="ok"):
    return {"fecha": fecha, "hora": hora, "usuario": "Omar", "tipo": tipo, "resultado": ok, "motivo": "", "precision_m": "9",
            "distancia_m": "3", "manual": ""}


def test_guardar_y_leer_marcas():
    marcaje.guardar_marca(_r("2026-12-27", "08:00:00", "entrada"))
    assert marcaje.leer_marcas()[0]["hora"] == "08:00:00"


def test_marca_manual_pide_motivo_y_no_futura():
    ahora = dt.datetime(2026, 12, 27, 18)
    m = dt.datetime(2026, 12, 27, 13)
    assert marcaje.marca_manual("Omar", m, "salida", "", ahora) is None
    assert marcaje.marca_manual("Omar", ahora + dt.timedelta(hours=1), "salida", "me olvidé", ahora) is None
    f = marcaje.marca_manual("Omar", m, "salida", "me olvidé de marcar", ahora)
    assert f["manual"] == "1" and "A mano" in f["motivo"]


def test_hoja_semana_dias_y_noche():
    regs = [_r("2026-12-26", "22:00:00", "entrada"), _r("2026-12-27", "06:00:00", "salida"),
            _r("2026-12-22", "08:00:00", "entrada"), _r("2026-12-22", "12:00:00", "salida"),
            _r("2026-12-22", "16:00:00", "entrada"), _r("2026-12-22", "20:00:00", "salida"),
            _r("2026-12-23", "08:00:00", "entrada")]
    filas = marcaje.hoja_semana(regs, "Omar", dt.date(2026, 12, 21), dt.datetime(2026, 12, 27, 12))
    assert [f["dia"] for f in filas] == ["Lun 21", "Mar 22", "Mié 23", "Jue 24", "Vie 25", "Sáb 26", "Dom 27"]
    assert filas[1]["horas"] == "8 h 00 min" and filas[1]["entradas"] == "08:00 · 16:00"
    assert filas[2]["aviso"] == "⚠️ falta la salida"
    assert filas[5]["horas"] == "8 h 00 min" and "dom 27" in filas[5]["salidas"]
    assert filas[6]["entradas"] == "—"


def test_aviso_de_salida():
    regs = [_r("2026-12-27", "08:00:00", "entrada")]
    assert marcaje.aviso_salida(regs, "Omar", dt.datetime(2026, 12, 27, 10)) == ""
    assert "hora de salida" in marcaje.aviso_salida(regs, "Omar", dt.datetime(2026, 12, 27, 17, 30))
    h = [(dt.datetime(2026, 12, 27, 8), dt.datetime(2026, 12, 27, 13))]
    assert "13:00" in marcaje.aviso_salida(regs, "Omar", dt.datetime(2026, 12, 27, 13, 5), h)
    assert marcaje.aviso_salida([_r("2026-12-27", "08:00:00", "salida")], "Omar", dt.datetime(2026, 12, 27, 17)) == ""


def test_omar_abre_el_marcaje_y_los_demas_no_lo_ven(tmp_path, monkeypatch):
    from test_app import _con_perfiles, _entrar, abrir

    marcaje.fijar_punto(P[0], P[1], 5, "Omar", dt.datetime(2026, 12, 27, 9))
    at = _entrar(_con_perfiles(), "omar1")
    assert "menu_modo_marcaje" in [b.key for b in at.sidebar.button]
    abrir(at, "modo_marcaje").run()
    assert not at.exception
    assert any("Hoja de horas" in s.value for s in at.subheader)
    for clave in ("mostra", "farma", "perfu"):
        otro = _entrar(_con_perfiles(), clave)
        assert "menu_modo_marcaje" not in [b.key for b in otro.button]
        assert "btn_modo_marcaje" not in [b.key for b in otro.button]


def test_recibir_marca_desde_el_celular(monkeypatch):
    import json
    import marcaje_ui

    st_ = type("S", (dict,), {"get": dict.get})()
    monkeypatch.setattr(marcaje_ui.st, "session_state", st_)
    marcaje.fijar_punto(P[0], P[1], 5, "Omar", dt.datetime(2026, 12, 27, 9))
    st_["marcaje_envio"] = json.dumps({"op": "marcar", "lat": P[0], "lng": P[1], "acc": 6}) + "#1"
    marcaje_ui._recibir("Omar")
    assert st_["_marcaje_msg"][0] and marcaje.leer_marcas()[0]["resultado"] == "ok"
    st_["marcaje_envio"] = json.dumps({"op": "marcar", "lat": P[0] + 0.01, "lng": P[1], "acc": 6}) + "#2"
    marcaje_ui._recibir("Omar")
    assert not st_["_marcaje_msg"][0] and "lejos" in marcaje.leer_marcas()[1]["motivo"]
    assert not any(str(P[0])[:7] in " ".join(r.values()) for r in marcaje.leer_marcas())
