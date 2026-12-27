import io
import zipfile

import instaladores_ui as iu


def test_hay_instaladores_en_el_repo():
    assert iu.disponible()


def test_zips_de_cada_navegador():
    for nav in iu.NAVEGADORES:
        z = iu.zips_de.__wrapped__(nav) if hasattr(iu.zips_de, "__wrapped__") else iu.zips_de(nav)
        assert set(z) == {"todos", *iu.LINKS.values()}
        nombres = zipfile.ZipFile(io.BytesIO(z["Caja"])).namelist()
        assert nombres == [f"Desinstalar-Caja-{nav}.bat", f"Instalar-Caja-{nav}.bat"]
        todos = zipfile.ZipFile(io.BytesIO(z["todos"])).namelist()
        assert f"{nav}/Instalar-Clientes-{nav}.bat" in todos and "LEEME.md" in todos


def test_los_bat_usan_split_de_texto_no_de_caracteres():
    """Bug del 26/12: .Split('#PS#') en PowerShell 5.1 corta por cada letra '#', 'P' y 'S' (falla en Windows 10)."""
    import re
    for bat in iu.CARPETA.glob("*/*.bat"):
        cabecera = bat.read_text(encoding="ascii").split("#PS#")[0]
        assert ".Split(" not in cabecera, bat.name
        if bat.name.startswith("Instalar-"):
            assert "-split" in cabecera, bat.name
            assert b"\r\n" in bat.read_bytes() and b"\n" not in bat.read_bytes().replace(b"\r\n", b"")


def test_celular_un_icono_y_un_link_por_cada_uno():
    filas = iu.links_celular()
    assert [f[0] for f in filas][0] == "principal" and len(filas) == 7
    for clave, nombre, url in filas:
        assert (iu.STATIC / f"cel_{clave}_192.png").exists() and (iu.STATIC / f"cel_{clave}_512.png").exists()
        assert url.startswith("https://trazabilidad-mitre.streamlit.app/~/+/")
    assert len({f[2] for f in filas}) == 7


def test_datos_celular_por_link(monkeypatch):
    import links_propios as lp
    casos = {"caja": "caja", "mostrador-web": "mostrador_web", "consulta-precios": "precios_equipo_mitre",
             "consulta-clientes": "consulta_clientes", "planilla-trazabilidad": "planilla_trazabilidad", "mostrador": "mostrador"}
    for param, clave in casos.items():
        monkeypatch.setattr(lp.st, "query_params", {param: ""})
        assert lp.datos_celular()["clave"] == clave, param
    monkeypatch.setattr(lp.st, "query_params", {})
    assert lp.datos_celular()["clave"] == "principal"


def test_version_y_clientes_con_la_pantalla_nueva():
    import base64, re
    assert iu.version()
    for bat in iu.CARPETA.glob("*/Instalar-*Clientes-*.bat"):
        m = re.search(r'W "pantalla-inicio.html" "([^"]+)"', bat.read_text(encoding="ascii"))
        assert "gstatic" in base64.b64decode(m.group(1)).decode(), bat.name  # versión que entra igual si falla la comprobación
