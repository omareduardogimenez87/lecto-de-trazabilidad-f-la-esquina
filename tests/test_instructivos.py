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
