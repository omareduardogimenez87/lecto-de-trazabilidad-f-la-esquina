"""Las búsquedas que hacen las pruebas se anotan en una carpeta temporal, no en registros/."""

import os
from pathlib import Path

import pytest

# Las pruebas usan un Excel de ofertas OTC de ejemplo, armado al vuelo (datos de noviembre, con precios y vigencia larga), para
# no romperse cada mes cuando comercial manda el nuevo. El Excel real se prueba en test_ofertas.
import tempfile  # noqa: E402

from ofertas_ejemplo import armar  # noqa: E402

_carpeta_ejemplo = tempfile.mkdtemp(prefix="ofertas_otc_")
armar(Path(_carpeta_ejemplo) / "Ofertas_OTC_ejemplo.xlsx")
os.environ["OFERTAS_OTC_PRUEBA"] = str(Path(_carpeta_ejemplo) / "Ofertas_OTC_ejemplo.xlsx")


@pytest.fixture(autouse=True)
def busquedas_en_carpeta_temporal(tmp_path, monkeypatch):
    from lector import registro

    monkeypatch.setattr(registro, "ARCHIVO_BUSQUEDAS", tmp_path / "busquedas.csv")
    monkeypatch.setattr(registro, "ARCHIVO_IMPRESOS", tmp_path / "carteles_impresos.csv")
    monkeypatch.setattr(registro, "ARCHIVO_USO", tmp_path / "uso_precios.csv")
    monkeypatch.setattr(registro, "ARCHIVO_BORRADORES", tmp_path / "precios_borradores.csv")
    monkeypatch.setattr(registro, "ARCHIVO_PEDIDOS", tmp_path / "pedidos_german.csv")
    monkeypatch.setattr(registro, "ARCHIVO_ORDEN", tmp_path / "orden_columnas.csv")


@pytest.fixture(autouse=True)
def estado_drive_sincrono(monkeypatch):
    """El estado de Drive se anota en segundo plano en la app; en las pruebas, al instante (sin hilos sueltos)."""
    import estado_drive

    monkeypatch.setattr(estado_drive, "SINCRONO", True)


@pytest.fixture(autouse=True)
def ofertas_de_diciembre(monkeypatch):
    """Las pruebas de ofertas usan una copia de lo cargado en diciembre (tests/datos_diciembre), así no se rompen cada vez que
    comercial manda el mes nuevo. Lo de enero se prueba en test_ofertas_enero con los archivos reales."""
    if os.environ.get("OFERTAS_REALES"):
        return
    import seccion_precios
    from lector import carteles, ofertas, precios, proveedores

    # app.py recarga estos módulos la primera vez que corre en el proceso: eso borraría lo que se cambia acá. Se marcan como ya cargados.
    for m in (proveedores, ofertas, precios, carteles, seccion_precios):
        m._version_cargada = Path(m.__file__).stat().st_mtime
    d = Path(__file__).parent / "datos_diciembre"
    monkeypatch.setattr(proveedores, "ARCHIVO", d / "Acciones_Proveedores_Mes.xlsx")
    monkeypatch.setattr(ofertas, "ARCHIVO_MES", d / "Ofertas_Mes_Sucursales.xlsx")
    monkeypatch.setattr(precios, "ARCHIVO", d / "Precios_Quincena.docx")
    monkeypatch.setattr(carteles, "ARCHIVO_TANDA_ANTERIOR", d / "Carteles_Tanda_Anterior.csv")
    monkeypatch.setattr(seccion_precios, "ARCHIVO_CARGAS", d / "Cargas_Ofertas.json")
