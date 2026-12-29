"""Afinar la búsqueda del Asistente (29/12/2026): "vital 3", filtros para tildar, instructivos y frases."""
from lector import afinar, coincidencia, frases, instructivos, ofertas, zafiro


def _of(producto, presentacion="", lab=""):
    return ofertas.Oferta(id="", producto=producto, presentacion=presentacion, codigo="7790000000001", laboratorio=lab,
                          oferta="", descuento=0.5, precio=None, desde=None, hasta=None, nota="")


def test_el_numero_buscado_tiene_que_ser_ese_numero():
    lista = [_of("PHARMATON VITALITY", "comp.rec.x 30"), _of("VITAL 3 NF", "brik x 200 ml"), _of("VITAL 4 NF", "brik x 200 ml")]
    assert [o.producto for o in ofertas.buscar(lista, "vital 3")] == ["VITAL 3 NF"]
    assert [o.producto for o in ofertas.parecidas(lista, "vital 3")] == ["VITAL 4 NF"]


def test_zafiro_vital_3_primero_y_sin_30_ni_375():
    hallados = zafiro.buscar("vital 3", 12)
    assert hallados and all(z["producto"].lower().startswith(("vital", "estrella")) or "3" in z["producto"] for z in hallados)
    assert hallados[0]["producto"].startswith("VITAL 3")
    assert not any("PHARMATON" in z["producto"] for z in hallados)


def test_numeros_de_mas_de_una_cifra_y_pegados():
    assert coincidencia.coincide("ibuprofeno 600mg x 10", ["ibuprofeno", "600"])
    assert not coincidencia.coincide("ibuprofeno 6000", ["ibuprofeno", "600"])
    assert coincidencia.coincide("sertal perlas x30", ["sertal", "30"])


def test_opciones_salen_de_los_resultados_y_sin_ruido():
    items = [afinar.Item(t, m) for t, m in [
        ("VITAL 3 NF brik x 200 ml", "Nutricia Bago"), ("VITAL 3 NF lata x 800 g", "Nutricia Bago"),
        ("VITAL 3 NF pouch x 1000 g", "Nutricia Bago"), ("VITAL 3 est.x 225 g", "Sin Lab/Marca")]]
    p = {q.clave: q.opciones for q in afinar.preguntas(items, "vital 3")}
    assert "200 ml" in p["presentacion"] and "Brik" in p["tipo"]
    assert "marca" not in p  # una sola marca con 2+ productos: no distingue nada
    assert afinar.preguntas(items[:3], "vital 3") == []  # pocos resultados: sin preguntas


def test_tildar_filtra():
    items = [afinar.Item("VITAL 3 brik x 200 ml"), afinar.Item("VITAL 3 lata x 800 g"), afinar.Item("VITAL 3 pouch x 375 g")]
    assert len(afinar.aplicar(items, lambda x: x, {"presentacion": ["200 ml", "800 g"]})) == 2
    assert len(afinar.aplicar(items, lambda x: x, {})) == 3


def test_errores_de_tipeo():
    assert zafiro.corregir("nutrilom 3") == "nutrilon 3"
    assert zafiro.corregir("vital 3") == ""


def test_instructivos_con_errata_y_frase_comun():
    lista = instructivos.leer()
    assert any("Insulinas" in i.titulo for i in instructivos.buscar(lista, "iosep insulna"))
    assert any("Insulinas" in i.titulo for i in instructivos.buscar(lista, "insulinas iosep"))


def test_preguntas_de_instructivos_salen_de_los_titulos():
    t = ["IOSEP: Plan Insulinas por FarmaObserver (desde el 17/12/2026)", "IOSEP: Plan Materno (mostrar la autorización)",
         "OSPE: tiras reactivas e insulina (planes especiales)"]
    p = {q.clave: q.opciones for q in afinar.preguntas_instructivos(t)}
    assert p["obra"] == ["IOSEP", "OSPE"]
    assert "Plan Insulinas" in p["tema"]
    assert afinar.instructivo_coincide(t[0], {"obra": ["IOSEP"], "tema": ["Plan Insulinas"]})
    assert not afinar.instructivo_coincide(t[1], {"tema": ["Plan Insulinas"]})


def test_frases_de_mostrador_sintomas_apagadas():
    f = frases.interpretar("leche para bebé de 1 año")
    assert f and f.activa and f.busca == "infantil 1"
    s = frases.interpretar("algo para la acidez")
    assert s and s.tipo == "sintoma" and not s.activa and not s.busca  # apagada hasta que la revise una farmacéutica
    assert frases.interpretar("ibuprofeno 600") is None
