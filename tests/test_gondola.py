import gondola


def test_grupos_y_cantidades():
    g = gondola.leer("# A\n7793742004346\n7790000000000 x2\n7793742004346\n# B\n7791111111111 x3\n")
    assert [(i["codigo"], i["copias"]) for i in g["A"]] == [("7793742004346", 2), ("7790000000000", 2)]
    assert g["B"][0]["copias"] == 3


def test_precio_y_nombre_sin_codigo():
    g = gondola.leer("# A\n7793742004346 ; 1.500,50\nUvasal naranja sobre ; 1200\n")
    assert g["A"][0]["precio"] == 1500.5
    assert g["A"][1] == {"codigo": "", "nombre": "Uvasal naranja sobre", "copias": 1, "precio": 1200.0}


def test_sin_grupo_y_basura():
    assert gondola.leer("hola\n7793742004346")["Sin grupo"][0]["codigo"] == "7793742004346"
    assert gondola.leer("") == {}


def test_croquis_fuera_de_static():
    assert "static" not in gondola.CROQUIS.parts and gondola.CROQUIS.exists()
