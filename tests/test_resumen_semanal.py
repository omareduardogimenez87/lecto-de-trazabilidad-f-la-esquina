"""Resumen semanal (27/12/2026): semana cerrada, tiempos, privacidad y comparación."""
from datetime import date

import pandas as pd

import resumen_semanal as rs
from lector import registro


def _pedidos(filas):
    return pd.DataFrame(filas, columns=["fecha", "tipo", "estado", "finalizado_el"]).reindex(columns=registro.COLUMNAS_PEDIDOS, fill_value="")


def test_semana_cerrada_lunes_a_domingo():
    assert rs.semana_cerrada(date(2026, 12, 27)) == (date(2026, 12, 14), date(2026, 12, 20))  # hoy domingo: no terminó
    assert rs.semana_cerrada(date(2026, 12, 28)) == (date(2026, 12, 21), date(2026, 12, 27))
    assert rs.semana_cerrada(date(2026, 12, 30)) == (date(2026, 12, 21), date(2026, 12, 27))


def test_reportes_tiempos_y_privados():
    p = _pedidos([
        ["22/12/2026 10:00:00", "🚫 Faltante", "finalizado", "22/12/2026 12:00:00"],
        ["22/12/2026 10:00:00", "🚫 Faltante", "finalizado", "23/12/2026 10:00:00"],
        ["23/12/2026 09:00:00", "💰 Reclamo diferencias en haberes/hs extras", "finalizado", "24/12/2026 09:00:00"],
        ["24/12/2026 09:00:00", "📝 Otro", "nuevo", ""],
    ])
    r = rs.reportes(p, date(2026, 12, 21), date(2026, 12, 27))
    assert (r["recibidos"], r["resueltos"], r["abiertos"], r["sin_respuesta"]) == (4, 3, 1, 1)
    assert r["tardanza_h"] == 13.0  # (2 h + 24 h) / 2: haberes no entra
    assert [t for t in r["por_tipo"] if t["privado"]][0]["tardanza_h"] is None


def test_vacio_no_inventa():
    r = rs.reportes(pd.DataFrame(columns=registro.COLUMNAS_PEDIDOS), date(2026, 12, 21), date(2026, 12, 27))
    assert r["recibidos"] == 0 and r["tardanza_h"] is None and rs.duracion(None) == "—"
    o = rs.opiniones(pd.DataFrame(columns=registro.COLUMNAS_EXPERIENCIA), date(2026, 12, 21), date(2026, 12, 27))
    assert o["respuestas"] == 0 and o["promedio"] is None


def test_duracion_y_diferencia():
    assert rs.duracion(0.5) == "30 min" and rs.duracion(5) == "5 h" and rs.duracion(30) == "1 día 6 h"
    assert rs.diferencia(5, 3) == "▲ +2" and rs.diferencia(1, 3) == "▼ -2" and rs.diferencia(2, 2) == "= igual"


def test_opiniones_sin_datos_personales_y_pdf():
    e = pd.DataFrame([
        ["22/12/2026 10:00:00", "5", "", "", "", "", "carita", "", "", ""],
        ["22/12/2026 11:00:00", "1", "", "", "", "", "carita", "", "", ""],
        ["22/12/2026 11:01:00", "1", "muy lento", "3855000000", "Ana", "si", "detalle", "", "Caja", "espera"],
    ], columns=registro.COLUMNAS_EXPERIENCIA)
    o = rs.opiniones(e, date(2026, 12, 21), date(2026, 12, 27))
    assert o["respuestas"] == 2 and o["pct_bajas"] == 50.0 and o["motivos"] == [("espera", 1)]
    r = rs.armar(_pedidos([]), pd.DataFrame(columns=registro.COLUMNAS_IMPRESOS), [], e, date(2026, 12, 21), date(2026, 12, 27))
    texto = "\n".join(rs.lineas(r))
    assert "3855000000" not in texto and "Ana" not in texto and "trazabilidad" in texto.lower()
    assert rs.pdf(r)[:4] == b"%PDF"


def test_varios_tipos_con_privado_no_rompe():
    p = _pedidos([["22/12/2026 08:00:00", "🚫 Faltante", "finalizado", "22/12/2026 11:00:00"],
                  ["22/12/2026 09:00:00", "💰 Reclamo diferencias en haberes/hs extras", "finalizado", "22/12/2026 12:00:00"]])
    r = rs.reportes(p, date(2026, 12, 21), date(2026, 12, 27))
    assert r["tardanza_h"] == 3.0
