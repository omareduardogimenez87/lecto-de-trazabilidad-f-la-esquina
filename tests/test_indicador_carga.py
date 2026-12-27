"""Aviso suave de "cargando" (27/12/2026)."""
import indicador_carga as ic


def test_script_sin_marcadores_sin_formatear():
    js = ic.script_js()
    assert "%(" not in js and "indicador-carga-barra" in js and "reintentar" in js


def test_corregir_html_una_sola_vez_y_reemplaza_versiones_viejas():
    base = '<html><head></head><body><div id="root"></div></body></html>'
    uno = ic.corregir_html(base)
    assert uno.count(ic.ID) >= 1 and ic.corregir_html(uno) == uno
    viejo = base.replace("</body>", '<script id="indicador-carga-v1-tag">x</script></body>')
    nuevo = ic.corregir_html(viejo)
    assert "indicador-carga-v1-tag" not in nuevo and ic.ID in nuevo


def test_espera_de_medio_segundo_y_diez_segundos():
    assert ic.MEDIO_SEGUNDO == 500 and ic.DIEZ_SEGUNDOS == 10000
