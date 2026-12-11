import sys
import types

sys.modules.setdefault("streamlit", types.ModuleType("streamlit"))

import lista_confirmar as L  # noqa: E402


def test_precio_fijo_mantiene_el_precio_del_excel():
    babysec = next(r for r in L.filas() if "SUPERPREMIUM G X 60" in r["producto"])
    pct = L.porcentaje_inicial(babysec)
    assert abs(L.paga(float(babysec["zafiro"]), pct) - 22499.9) < 1


def test_guardar_trae_vigencia_y_marca():
    r = L.filas()[0]
    g = L.para_guardar(r, 1000.0, 30, "Omar")
    assert g["descuento"] == "0.3000" and g["precio"] == "1000.00" and g["hasta"] and L.MARCA in g["nota"]


def test_zafiro_por_codigo_exacto():
    z = L.zafiro()
    assert z and all(k.isdigit() for k in z)
