"""Acciones de proveedores de diciembre (Omar, 1/12/2026)."""
from datetime import date

from lector import carteles, proveedores

LECTURA = proveedores.leer(hoy=date(2026, 12, 1))


def test_lee_todas_las_solapas():
    assert {o.laboratorio for o in LECTURA.ofertas} == {
        "Loreal", "LRP - Vichy - Cerave", "Isdin", "Bhul", "Accurato", "Revlon", "Cetaphil", "Siscom",
        "Caviahue", "Andromaco", "Fisioderm", "Bago"}
    assert all(o.origen == "proveedores" and o.precio is None for o in LECTURA.ofertas)


def test_vigencias_por_bloque_y_por_columna():
    effaclar = [o for o in LECTURA.ofertas if o.codigo == "3337872411083"]  # LRP: 1-13, 14-20...
    assert {(o.desde.day, o.hasta.day) for o in effaclar} >= {(1, 13), (14, 20)}
    cetaphil = [o for o in LECTURA.ofertas if o.codigo == "3499320007986"][0]
    assert (cetaphil.desde, cetaphil.hasta) == (date(2026, 12, 1), date(2026, 12, 27))
    # Isdin "SOLO ECOMMERCE" no se carga.
    assert not any("ecommerce" in o.nota.lower() for o in LECTURA.ofertas)


def test_sistema_o_valida_y_avisos():
    loreal = next(o for o in LECTURA.ofertas if o.laboratorio == "Loreal")
    cerave = next(o for o in LECTURA.ofertas if o.rubro == "Cerave")
    assert carteles._como_se_aplica(loreal) == "💻 Sistema" and carteles._como_se_aplica(cerave) == "🔑 Valida"
    assert any(a.solapa.startswith("Fisioderm") and "11/2026" in a.texto for a in LECTURA.avisos)


def test_vigentes_y_carteles_solo_porcentaje():
    hoy = proveedores.vigentes(LECTURA.ofertas, date(2026, 12, 15))
    effaclar = [o for o in hoy if o.codigo == "3337872411083"]
    assert len(effaclar) == 1 and (effaclar[0].desde.day, effaclar[0].hasta.day) == (14, 20)
    con, sin = carteles.carteles_del_mes(hoy, date(2026, 12, 15), grupos_def=carteles.GRUPOS_PROVEEDORES,
                                         criterio="Proveedor o laboratorio", grupos=["Caviahue"])
    assert not con and sin and all(c.nombre.startswith("CAVIAHUE") and c.descuento for c in sin)
    assert proveedores.vigentes(LECTURA.ofertas, date(2027, 1, 2)) == []


def test_cartel_de_proveedor_con_formato_perfu_salon(monkeypatch):
    """Omar, 5/12/2026: mismo formato que Ofertas Perfu/Salón. El de MI ESQUINA queda con CARTEL_MI_ESQUINA."""
    import io, zipfile
    from dataclasses import replace
    o = next(o for o in LECTURA.ofertas if o.codigo == "3499320007986")  # Cetaphil 25 %
    leer = lambda cs: zipfile.ZipFile(io.BytesIO(carteles.generar(cs))).read("word/document.xml").decode()
    con_precio = carteles.cartel_de(replace(o, precio=20000.0))
    assert not con_precio.proveedor and con_precio.formato == "B" and con_precio.oferta == 15000
    xml = leer([con_precio, carteles.cartel_de(o)])
    assert "PRECIO REGULAR" in xml and ">25%<" in xml
    assert ">Antes <" not in xml and ">Ahora <" not in xml and carteles.LEYENDA_MI_ESQUINA not in xml
    monkeypatch.setattr(carteles, "CARTEL_MI_ESQUINA", True)
    xml = leer([carteles.cartel_de(replace(o, precio=20000.0)), carteles.cartel_de(o)])
    assert ">Antes <" in xml and "<w:strike/>" in xml and ">Ahora <" in xml
    assert xml.count(carteles.LEYENDA_MI_ESQUINA) == 2


def test_acciones_de_proveedores_en_gestion_de_precios(monkeypatch):
    from datetime import date as _date
    from pathlib import Path

    from streamlit.testing.v1 import AppTest

    import seccion_precios
    monkeypatch.setattr(seccion_precios, "hoy", lambda: _date(2026, 12, 2))
    at = AppTest.from_file(str(Path(__file__).resolve().parent.parent / "app.py"), default_timeout=120)
    at.secrets["fotos_tienda"] = False
    at.session_state["modo_precios"] = True
    at.session_state["quien_precios"] = "Johana"
    at.run()
    at.button(key="herr_prov").click().run()
    assert not at.exception
    assert any("Acciones de proveedores" in m.value for m in at.markdown)
    assert at.button_group(key="prov_pills_Proveedor o laboratorio")
    assert at.button(key="prov_imprimir_sin")  # 🖨️ Imprimir solo % (el Excel no trae precios)
    at.button(key="prov_imprimir_sin").click().run()
    assert not at.exception
