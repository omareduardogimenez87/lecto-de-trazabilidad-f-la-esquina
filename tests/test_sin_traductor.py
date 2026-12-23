import sin_traductor

HTML = '<!doctype html><html lang="en"><head><title>x</title></head><body></body></html>'


def test_corrige_idioma_y_pide_no_traducir():
    nuevo = sin_traductor.corregir_html(HTML)
    assert '<html lang="es" translate="no" class="notranslate">' in nuevo
    assert sin_traductor.META in nuevo


def test_no_se_repite_si_ya_esta_corregido():
    una = sin_traductor.corregir_html(HTML)
    assert sin_traductor.corregir_html(una) == una
