from lector import personal


def test_lista_del_personal_y_busqueda_por_sobrenombre():
    lista = personal.cargar()
    assert len(lista) == 17
    assert personal.buscar("gasti", lista)["nombre"] == "Gastón Colucci"
    assert personal.buscar("Yessi", lista)["puesto"] == "Ventas"
    assert personal.buscar("omar", lista)["nombre"] == "Omar Giménez"
    assert personal.buscar("german francavilla", lista)["puesto"] == "Repo/Carga"  # Edu, 19/12: Francavilla carga; el ROC es Germán Ibarra
    assert personal.buscar("Claudia", lista)["puesto"] == "Farmacéutica"
    assert personal.buscar("nadie", lista) is None
    assert personal.etiqueta(personal.buscar("Flor", lista)) == "Florencia Stancampiano · Perfumería"


def test_semaforo_de_pedidos_por_horas():
    from datetime import datetime

    import seccion_german as sg

    ahora = datetime(2026, 12, 3, 12, 0)
    assert sg.horas_esperando("03/12/2026 10:00:00", ahora) == 2
    assert sg.horas_esperando("cualquier cosa", ahora) is None
    assert [sg.color_de_espera(h)[1] for h in (0, 23.9, 24, 47, 48, 71, 72, 500)] == [
        "verde", "verde", "naranja", "naranja", "rojo", "rojo", "oscuro", "oscuro"]
    assert sg._cuanto(50) == "hace 2 días y 2 h" and sg._cuanto(5) == "hace 5 h"


def test_lo_que_se_empezo_a_escribir_encuentra_a_una_sola_persona():
    lista = personal.cargar()
    assert personal.buscar("silvit", lista)["nombre"] == "Silvia Beltrán"
    assert personal.buscar("stanca", lista)["nombre"] == "Florencia Stancampiano"
    assert personal.buscar("s", lista) is None  # muchas personas: no adivina
    assert all("(" not in personal.etiqueta(p) for p in lista)
