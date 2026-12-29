from datetime import date

from lector import ofertas, precios

HOY = date(2026, 11, 24)


def test_lee_la_lista_de_precios_de_la_quincena():
    lista = precios.leer(anio=2026)
    assert len(lista) > 200
    nutrilon = ofertas.buscar(lista, "7795323775348")[0]  # Nutrilon 3 Profutura brik x 200 ml
    assert nutrilon.precio == 3272 and round(nutrilon.paga_el_cliente(), 2) == 1636  # regular de Zafiro (29/12/2026)
    assert nutrilon.desde == date(2026, 12, 15) and nutrilon.hasta == date(2027, 1, 3)
    assert nutrilon.vigencia(date(2026, 12, 16)) == "vigente" and nutrilon.vigencia(date(2027, 1, 4)) == "vencida"


def test_panales_con_precio_de_oferta_solo():
    o = ofertas.buscar(precios.leer(anio=2026), "7794626013362")[0]
    texto = ofertas.ficha(o, HOY)
    assert "Precio de oferta" in texto and "$ 18.499,90" in texto


def test_porcentaje_sin_precio_y_busqueda_por_rubro():
    lista = precios.leer(anio=2026)
    ena = [o for o in lista if o.producto == "ENA"][0]  # "toda la línea": solo el %
    assert ena.descuento == 0.3 and ena.precio is None
    assert ofertas.buscar(lista, "desodorantes rexona")


def test_codigo_zafiro_segun_laboratorio():
    from lector import bonos

    bs = bonos.leer()
    assert bonos.de_oferta(bs, "Andromaco", "Dermaglos crema").codigo == "5050100100420246"
    assert bonos.de_oferta(bs, "Loreal", "Anthelios 50").laboratorio == "L'Oréal Solares"
    assert bonos.de_oferta(bs, "Loreal", "Vichy Mineral 89").laboratorio == "L'Oréal"
    assert bonos.de_oferta(bs, "Loreal", "Maybelline base") is None
    assert bonos.de_oferta(bs, "Dominguez", "Algo") is None  # sin código numérico
    assert "5050100100420246" in bonos.linea_zafiro(bonos.de_oferta(bs, "Andromaco", "Hipoglos"))
