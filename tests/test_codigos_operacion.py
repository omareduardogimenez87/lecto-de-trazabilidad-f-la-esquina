from lector import codigos_operacion as c


def test_laboratorio_y_marcas():
    lista = c.leer()
    assert len(lista) == 11 and all(len(f.codigo) == 16 for f in lista)
    assert [f.operacion for f in c.buscar(lista, "crema isdin")] == ["OFERTA MES", "CAROLINA CODINA"]
    for q in ("vichy", "la roche posay", "cerave", "loreal"):
        assert {f.laboratorio for f in c.buscar(lista, q)} == {"L'Oréal"}, q
    assert c.buscar(lista, "hipoglós")[0].laboratorio == "Andrómaco"
    assert c.buscar(lista, "cetaphil")[0].laboratorio == "Galderma"


def test_por_laboratorio_encontrado_y_sin_falsos():
    lista = c.leer()
    assert c.buscar(lista, "protector", ["Bagó"])[0].codigo == "5140100100015219"
    assert not c.buscar(lista, "paracetamol 500")
