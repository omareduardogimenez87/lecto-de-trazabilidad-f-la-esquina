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
