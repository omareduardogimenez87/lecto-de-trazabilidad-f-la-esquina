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
