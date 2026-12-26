import gondola


def test_grupos_y_cantidades():
    g = gondola.leer("# A\n7793742004346\n7790000000000 x2\n7793742004346\nB;7791111111111;3\n")
    assert g == {"A": [("7793742004346", 2), ("7790000000000", 2)], "B": [("7791111111111", 3)]}


def test_sin_grupo_y_basura():
    assert gondola.leer("hola\n7793742004346") == {"Sin grupo": [("7793742004346", 1)]}
    assert gondola.leer("") == {}
