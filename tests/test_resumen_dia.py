import datetime as dt

import pandas as pd
import pytest

import marcaje
import resumen_dia as rd


@pytest.fixture(autouse=True)
def _archivos(tmp_path, monkeypatch):
    monkeypatch.setattr(marcaje, "ARCHIVO_LOCAL", tmp_path / "m.csv")
    monkeypatch.setattr(rd, "ARCHIVO_LOCAL", tmp_path / "s.csv")


def _m(f, h, t):
    return {"fecha": f, "hora": h, "usuario": "Omar", "tipo": t, "resultado": "ok", "motivo": "", "precision_m": "5",
            "distancia_m": "2", "manual": ""}


REGS = [_m("2026-12-27", "08:00:00", "entrada"), _m("2026-12-27", "13:00:00", "salida")]
AHORA = dt.datetime(2026, 12, 27, 13, 5)


def test_guardar_sectores_una_vez_y_ultimo_gana():
    assert rd.guardar("Omar", "2026-12-27", [], "", "", AHORA) is None
    rd.guardar("Omar", "2026-12-27", ["Caja", "Mostrador", "X"], "Caja", "4500", AHORA)
    rd.guardar("Omar", "2026-12-27", ["Caja"], "", "", AHORA)
    v = rd.vigentes(rd.leer(), "Omar")["2026-12-27"]
    assert v["sectores"] == "Caja" and v["principal"] == "Caja"
    assert rd.guardar("Silvia", "2026-12-27", ["Caja"], "", "", AHORA) is None


def test_pasos_invalidos_no_rompen():
    f = rd.guardar("Omar", "2026-12-27", ["Caja"], "", "abc", AHORA)
    assert f["pasos"] == ""


def test_dias_sin_cerrar():
    assert rd.dias_sin_cerrar(REGS, {}, "Omar", AHORA) == ["2026-12-27"]
    assert rd.dias_sin_cerrar(REGS, {"2026-12-27": {}}, "Omar", AHORA) == []


def test_resumen_solo_datos_reales():
    dia = dt.date(2026, 12, 27)
    imp = pd.DataFrame([{"fecha": "27/12/2026 09:00:00", "codigo": "1", "nombre": "a", "cantidad": "3", "usuario": "Omar"},
                        {"fecha": "26/12/2026 09:00:00", "codigo": "1", "nombre": "a", "cantidad": "9", "usuario": "Omar"},
                        {"fecha": "27/12/2026 09:00:00", "codigo": "1", "nombre": "a", "cantidad": "5", "usuario": "Silvia"}])
    uso = pd.DataFrame([{"fecha": "27/12/2026 10:00:00", "usuario": "Omar", "accion": "📟 Escaneó", "detalle": "", "cantidad": "2"},
                        {"fecha": "27/12/2026 10:01:00", "usuario": "Omar", "accion": "🔎 Buscó", "detalle": "", "cantidad": "1"}])
    r = dict(rd.resumen("Omar", dia, REGS, imp, uso, None, None))
    assert r == {"Horas trabajadas": "5 h 00 min", "Carteles impresos": "3", "Códigos escaneados": "2",
                 "Búsquedas en el Asistente": "1"}


def test_mes():
    rd.guardar("Omar", "2026-12-27", ["Caja", "Mostrador"], "Caja", "3000", AHORA)
    c = rd.vigentes(rd.leer(), "Omar")
    r = rd.mes(REGS + [_m("2026-12-28", "08:00:00", "entrada"), _m("2026-12-28", "12:00:00", "salida")], c, "Omar", 2026, 12)
    assert marcaje.texto_horas(r["horas"]) == "9 h 00 min" and r["dias_trabajados"] == 2
    assert r["por_sector"]["Caja"] == 1 and r["principal"]["Caja"] == 1 and r["pasos"] == 3000 and r["sin_cerrar"] == 1


def test_pantalla_cierre_en_la_app():
    from test_app import _con_perfiles, _entrar, abrir

    at = _entrar(_con_perfiles(), "omar1")
    abrir(at, "modo_marcaje").run()
    assert not at.exception
    assert any("Cerrar el día" in e.label for e in at.expander)
