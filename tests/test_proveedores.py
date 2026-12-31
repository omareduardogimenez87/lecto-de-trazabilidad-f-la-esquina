"""Acciones de proveedores de diciembre (Omar, 1/12/2026)."""
from datetime import date

from lector import carteles, proveedores

from pathlib import Path

LECTURA = proveedores.leer.__wrapped__(Path(__file__).parent / "datos_diciembre" / "Acciones_Proveedores_Mes.xlsx", hoy=date(2026, 12, 1))  # el lector tal cual, sin el precio de Zafiro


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
    pend: list = []
    con, sin = carteles.carteles_del_mes(hoy, date(2026, 12, 15), grupos_def=carteles.GRUPOS_PROVEEDORES,
                                         criterio="Proveedor o laboratorio", grupos=["Caviahue"], pendientes=pend)
    # Manual de Comercial: solo % (sin precio regular) no se imprime; queda en pendientes
    assert not con and not sin and pend and all(c.nombre.startswith("CAVIAHUE") and c.descuento for c in pend)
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


def _ponerles_precio_a_los_de_proveedores(dia):
    """Desde 11/12/2026 los artículos sin precio no van en Proveedores/Laboratorio (están en 💲 Productos sin
    precio): se les carga el precio de Zafiro/100 como si Omar ya los hubiera confirmado."""
    import lista_confirmar
    import seccion_precios
    from lector import proveedores, registro

    lista = proveedores.leer(proveedores.ARCHIVO, dia)
    lista = getattr(lista, "ofertas", lista)
    filas = lista_confirmar.filas_sin_precio(list(lista), dia, {})
    registro.guardar_aprobados([lista_confirmar.para_guardar(r, 1000.0, 30, "Omar", lista_confirmar.MARCA_SIN)
                                for r in filas], "Omar")
    seccion_precios._aprobados_cache.clear()


def test_acciones_de_proveedores_en_gestion_de_precios(monkeypatch):
    from datetime import date as _date
    from pathlib import Path

    from streamlit.testing.v1 import AppTest

    import seccion_precios
    monkeypatch.setattr(seccion_precios, "hoy", lambda: _date(2026, 12, 2))
    _ponerles_precio_a_los_de_proveedores(_date(2026, 12, 2))
    at = AppTest.from_file(str(Path(__file__).resolve().parent.parent / "app.py"), default_timeout=120)
    at.secrets["fotos_tienda"] = False
    at.session_state["modo_precios"] = True
    at.session_state["quien_precios"] = "Johana"
    at.run()
    at.button(key="herr_prov").click().run()
    assert not at.exception
    assert any("Ofertas Proveedores/Laboratorio" in m.value for m in at.markdown)
    from test_carteles import abrir_grupo
    abrir_grupo(at, "prov")
    at.checkbox(key=next(c.key for c in at.checkbox if c.key.endswith("_todos"))).check().run()
    at.button(key="prov_imprimir_elegidos").click().run()  # se imprime desde ☑️ Elegir uno por uno (5/12/2026)
    assert not at.exception


def test_precio_temporal_de_laboratorio(monkeypatch):
    """Omar, 5/12/2026: se carga el precio regular, sale enseguida en el cartel y Omar lo confirma o corrige."""
    from datetime import date as _date
    from pathlib import Path

    from streamlit.testing.v1 import AppTest

    import seccion_precios
    from lector import registro
    monkeypatch.setattr(seccion_precios, "hoy", lambda: _date(2026, 12, 15))
    seccion_precios._aprobados_cache.clear()
    at = AppTest.from_file(str(Path(__file__).resolve().parent.parent / "app.py"), default_timeout=120)
    at.secrets["fotos_tienda"] = False
    at.session_state["modo_precios"] = True
    at.session_state["quien_precios"] = "Johana"
    at.run()
    at.button(key="herr_prov").click().run()
    assert not at.exception
    sel = at.selectbox(key="lab_articulo_0")
    effaclar = next(o for o in sel.options if "3337872411083" in o)
    at.selectbox(key="lab_articulo_0").select(effaclar).run()
    at.number_input(key="lab_precio_0").set_value(30124.0).run()
    at.button(key="lab_guardar_0").click().run()
    assert not at.exception
    filas = registro.leer_borradores()
    assert filas["estado"].tolist() == [registro.TEMPORAL] and filas["precio"].tolist() == ["30124.00"]
    # Ya se usa en los carteles con precio.
    con = [o for o in carteles.con_precios_cargados(seccion_precios._de_proveedores(seccion_precios._mtime(
        proveedores.ARCHIVO), _date(2026, 12, 15)), dict(seccion_precios._precios_cargados()))
           if o.precio == 30124.0]  # el cargado manda sobre el de Zafiro
    assert [o.codigo for o in con] == ["3337872411083"] and con[0].precio == 30124.0
    assert carteles.cartel_de(con[0]).oferta < 30124.0
    # Omar lo corrige y lo aprueba.
    b = filas.to_dict("records")[0]
    seccion_precios._decidir(b, registro.APROBADO, 32000.0, None)
    filas = registro.leer_borradores()
    assert filas["estado"].tolist() == [registro.APROBADO] and filas["precio"].tolist() == ["32000.00"]
    assert dict(seccion_precios._precios_cargados())["3337872411083"] == 32000.0


def test_temporal_en_la_bandeja_de_omar_sin_rechazar():
    from pathlib import Path

    from streamlit.testing.v1 import AppTest

    from lector import registro
    b = registro.guardar_borrador({"propuso": "Johana Gallo (Perfumería)", "codigo": "3337872411083",
                                   "producto": "EFFACLAR", "laboratorio": "La Roche Posay", "oferta": "Descuento",
                                   "descuento": "0.30", "precio": "30000.00"}, estado=registro.TEMPORAL)
    at = AppTest.from_file(str(Path(__file__).resolve().parent.parent / "app.py"), default_timeout=120)
    at.secrets["fotos_tienda"] = False
    at.secrets["clave_app"] = "clave-general"
    at.session_state["entro"] = True
    at.session_state["modo_trazabilidad"] = True
    at.session_state["usuario"] = "Omar"
    at.session_state["validar_ok"] = True
    at.run()
    assert not at.exception
    assert any("Precio temporal de laboratorio" in m.value for m in at.markdown)
    assert at.button(key=f"aprobar_{b['id']}")
    assert not any(x.key == f"rechazar_{b['id']}" for x in at.button)


def test_escanear_de_laboratorio_con_lapiz_para_el_precio(monkeypatch):
    """Omar, 5/12/2026: al escanear un artículo de laboratorio queda marcado y con ✏️ para cargar el precio."""
    from datetime import date as _date
    from pathlib import Path

    from streamlit.testing.v1 import AppTest

    import seccion_precios
    from lector import registro
    from test_carteles import escanear
    seccion_precios._aprobados_cache.clear()
    import pytest
    hoy = [o for o in proveedores.vigentes(LECTURA.ofertas, _date.today()) if len(o.codigo) == 13 and o.descuento]
    if not hoy:
        pytest.skip("No hay acciones de proveedores vigentes hoy")
    o = hoy[0]
    at = AppTest.from_file(str(Path(__file__).resolve().parent.parent / "app.py"), default_timeout=120)
    at.secrets["fotos_tienda"] = False
    at.session_state["modo_precios"] = True
    at.session_state["quien_precios"] = "Johana"
    at.run()
    escanear(at, o.codigo)
    assert not at.exception
    assert any("Oferta de laboratorio" in m.value for m in at.markdown)
    it = at.session_state["tanda"][-1]["id"]
    at.button(key=f"btn_lapiz_lab_{it}").click().run()
    at.number_input(key=f"precio_lab_{it}").set_value(20000.0).run()
    at.button(key=f"guardar_lapiz_lab_{it}").click().run()
    assert not at.exception
    assert registro.leer_borradores()["estado"].tolist() == [registro.TEMPORAL]
    assert any("Precio temporal, falta que Omar lo confirme" in m.value for m in at.markdown)
    assert at.session_state["tanda"][-1]["oferta"].precio == 20000.0


def test_lapiz_cargar_o_editar_precio_en_elegir_uno_por_uno(monkeypatch):
    from datetime import date as _date
    from pathlib import Path

    from streamlit.testing.v1 import AppTest

    import seccion_precios
    from lector import registro
    monkeypatch.setattr(seccion_precios, "hoy", lambda: _date(2026, 12, 15))
    _ponerles_precio_a_los_de_proveedores(_date(2026, 12, 15))
    at = AppTest.from_file(str(Path(__file__).resolve().parent.parent / "app.py"), default_timeout=120)
    at.secrets["fotos_tienda"] = False
    at.session_state["modo_precios"] = True
    at.session_state["quien_precios"] = "Johana"
    at.run()
    at.button(key="herr_prov").click().run()
    from test_carteles import abrir_grupo
    abrir_grupo(at, "prov")
    # Los artículos sin precio ya no están acá (💲 Productos sin precio); los que tienen precio llevan
    # "✏️ Editar precio" escondido en un desplegable (Omar, 11/12/2026).
    assert not [b for b in at.button if (b.key or "").startswith("prov_lapiz_")]
    editar = [b for b in at.button if (b.key or "").startswith("prov_editar_")]
    assert editar and all(b.label == "✏️ Editar precio" for b in editar)
    editar[0].click().run()
    k = next(n.key for n in at.number_input if (n.key or "").startswith("lab_pop_precio_"))
    at.number_input(key=k).set_value(12345.0).run()
    at.button(key=k.replace("precio", "guardar")).click().run()
    assert not at.exception
    assert registro.leer_borradores()["precio"].tolist()[-1] == "12345.00"


def test_lapiz_en_articulo_sin_precio_del_excel_otc():
    """Omar, 5/12/2026: todo artículo con código y solo % lleva ✏️ Cargar o editar precio, y el precio queda."""
    from datetime import date as _date
    from pathlib import Path

    import pytest
    from streamlit.testing.v1 import AppTest

    import seccion_precios
    from lector import ofertas, registro
    from test_carteles import escanear
    sin = [o for o in ofertas.leer() if o.codigo and o.precio is None and o.precio_oferta is None
           and o.vigencia(_date.today()) == "vigente" and o.descuento]
    if not sin:
        pytest.skip("No hay ofertas OTC vigentes sin precio")
    seccion_precios._aprobados_cache.clear()
    at = AppTest.from_file(str(Path(__file__).resolve().parent.parent / "app.py"), default_timeout=120)
    at.secrets["fotos_tienda"] = False
    at.session_state["modo_precios"] = True
    at.session_state["quien_precios"] = "Johana"
    at.run()
    escanear(at, sin[0].codigo)
    it = at.session_state["tanda"][-1]["id"]
    assert at.button(key=f"btn_lapiz_lab_{it}").label == "✏️ Cargar o editar precio"
    at.button(key=f"btn_lapiz_lab_{it}").click().run()
    at.number_input(key=f"precio_lab_{it}").set_value(9999.0).run()
    at.button(key=f"guardar_lapiz_lab_{it}").click().run()
    assert not at.exception and registro.leer_borradores()["estado"].tolist() == [registro.TEMPORAL]
    assert any("1 cartel(es) listo(s)" in m.value for m in at.markdown)


def test_sistema_o_valida_solo_lo_ve_omar():
    """Omar, 5/12/2026: el "🔑 Sistema o Valida" de Ver por lo ve solo él."""
    from streamlit.testing.v1 import AppTest
    from tests.test_carteles import APP, herramienta
    for quien, lo_ve in (("Johana", False), ("Omar", True)):
        at = AppTest.from_file(APP, default_timeout=90)
        at.secrets["fotos_tienda"] = False
        at.session_state["modo_precios"] = True
        at.session_state["quien_precios"] = quien
        at.run()
        herramienta(at, "prov")
        assert not at.exception
        opciones = [o for b in at.get("button_group") for o in b.proto.options]
        textos = " ".join(getattr(o, "content", str(o)) for o in opciones)
        assert ("Sistema o Valida" in textos) == lo_ve, (quien, textos[:200])


def test_rubro_deducido_y_otros_al_final():
    """Omar, 5/12/2026: Por rubro en Proveedores/Laboratorio, deducido del nombre; lo dudoso va a "Otros"."""
    from lector import rubros
    from lector.ofertas import Oferta
    o = lambda nombre, linea="": Oferta("x", nombre, "", "1", "Lab", "", 0.3, None, None, None, "", rubro=linea)
    assert rubros.rubro(o("V LAB COLORISS 4G LYCHEE")) == "Labios"
    assert rubros.rubro(o("RIMMEL-DELINEADOR LIQ GLAM EYE")) == "Ojos"
    assert rubros.rubro(o("V ESM EFECTO GEL TRIUNFO 14ML")) == "Uñas"
    assert rubros.rubro(o("Anti-Arrugas c/Vit CyRetinol", "Siscom")) in ("Cuidado facial", "Otros")
    assert rubros.rubro(o("XYZ 123", "Isdinceutics")) == "Otros"
    import seccion_precios
    assert seccion_precios._ordenar_grupos("Rubro", {"Otros", "Uñas", "Labios"}) == ["Labios", "Uñas", "Otros"]
