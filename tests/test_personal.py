from lector import personal


def test_lista_del_personal_y_busqueda_por_sobrenombre():
    lista = personal.cargar()
    assert len(lista) == 16
    assert personal.buscar("gasti", lista)["nombre"] == "Gastón Colucci"
    assert personal.buscar("Yessi", lista)["puesto"] == "Ventas"
    assert personal.buscar("omar", lista)["nombre"] == "Omar Giménez"
    assert personal.buscar("german francavilla", lista)["puesto"] == "Repo/Carga"
    assert personal.buscar("Claudia", lista)["puesto"] == "Farmacéutica"
    assert personal.buscar("nadie", lista) is None
    assert personal.etiqueta(personal.buscar("Flor", lista)) == "Florencia Stancampiano (Flor) · Perfumería"
