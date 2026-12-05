from lector import instructivos


def test_megalabs_trae_su_instructivo():
    lista = instructivos.leer()
    r = instructivos.buscar(lista, "Megalabs")
    assert [i.titulo for i in r] == ["Bono Megalabs (cupón de descuento)"]
    assert "✅" in r[0].estado and "se valida directo desde Zafiro" in r[0].texto


def test_claves_enteras_y_sin_tildes():
    lista = instructivos.leer()
    assert instructivos.buscar(lista, "cupón megalabs")
    assert not instructivos.buscar(lista, "osde")  # OSDE va por la base, no es clave de instructivo
    assert instructivos.buscar(lista, "como valido sancor")[0].titulo.startswith("Sancor")


def test_swiss_medical_receta_electronica():
    lista = instructivos.leer()
    for q in ("swiss", "Swiss Medical", "receta electrónica swiss", "trx aprobada re", "DDM"):
        r = instructivos.buscar(lista, q)
        assert any(i.titulo.startswith("Swiss Medical") for i in r), q
    swiss = next(i for i in lista if i.titulo.startswith("Swiss Medical"))
    assert "Trx Aprobada RE" in swiss.texto and "01/02/2027" in swiss.texto


def test_receta_electronica_de_otra_obra_social_no_trae_swiss():
    lista = instructivos.leer()
    assert not any(i.titulo.startswith("Swiss") for i in instructivos.buscar(lista, "receta electronica iosep"))


def test_empleado_publico_solo_hasta_el_7_12():
    from datetime import date
    lista = instructivos.leer()
    r = instructivos.buscar(lista, "empleado público", date(2026, 12, 5))
    assert [i.titulo for i in r] and r[0].titulo.startswith("Día del Empleado Público")
    assert "220004174" in r[0].texto and "recibo de sueldo" in r[0].texto
    assert "Rige solo el 07/12/2026" in r[0].aviso(date(2026, 12, 5))
    assert "Rige hoy" in r[0].aviso(date(2026, 12, 7))
    assert instructivos.buscar(lista, "empleados publicos", date(2026, 12, 7))
    assert not instructivos.buscar(lista, "empleados publicos", date(2026, 12, 8))
    # sin vigencia, los demás siguen apareciendo
    assert instructivos.buscar(lista, "megalabs", date(2027, 6, 1))
