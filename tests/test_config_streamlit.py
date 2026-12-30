"""Que no vuelva a desaparecer .streamlit/config.toml (se borró por error el 28/12/2026): sin él los botones principales salen
rojos y Streamlit no sirve static/ (íconos del acceso directo del celular)."""
import tomllib
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


def test_config_toml_existe_con_violeta_y_static():
    ruta = RAIZ / ".streamlit" / "config.toml"
    assert ruta.exists(), "falta .streamlit/config.toml"
    cfg = tomllib.loads(ruta.read_text(encoding="utf-8"))
    assert cfg["theme"]["primaryColor"].lower() == "#8b5a9e"
    assert cfg["server"]["enableStaticServing"] is True


def test_iconos_del_celular_estan():
    assert len(list((RAIZ / "static").glob("cel_*_192.png"))) >= 7
