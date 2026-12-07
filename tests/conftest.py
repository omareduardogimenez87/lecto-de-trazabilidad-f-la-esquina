"""Las búsquedas que hacen las pruebas se anotan en una carpeta temporal, no en registros/."""

import pytest


@pytest.fixture(autouse=True)
def busquedas_en_carpeta_temporal(tmp_path, monkeypatch):
    from lector import registro

    monkeypatch.setattr(registro, "ARCHIVO_BUSQUEDAS", tmp_path / "busquedas.csv")
    monkeypatch.setattr(registro, "ARCHIVO_IMPRESOS", tmp_path / "carteles_impresos.csv")
    monkeypatch.setattr(registro, "ARCHIVO_USO", tmp_path / "uso_precios.csv")
    monkeypatch.setattr(registro, "ARCHIVO_BORRADORES", tmp_path / "precios_borradores.csv")
    monkeypatch.setattr(registro, "ARCHIVO_PEDIDOS", tmp_path / "pedidos_german.csv")
    monkeypatch.setattr(registro, "ARCHIVO_ORDEN", tmp_path / "orden_columnas.csv")
