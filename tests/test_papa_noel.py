from pathlib import Path

import papa_noel

RAIZ = Path(__file__).resolve().parent.parent


def test_la_pagina_apunta_a_archivos_que_existen():
    html = (RAIZ / "papa_noel" / "papa_noel.html").read_text(encoding="utf-8")
    assert "base64,/9j" not in html and len(html) < 100_000  # liviana: los videos van aparte
    import re
    for nombre in set(re.findall(r"__PN__/([\w.]+)", html)):
        assert (RAIZ / "static" / "papa_noel" / nombre).exists(), nombre


def test_nombre_del_link():
    assert papa_noel.NOMBRES == ("papa-noel",)
