from lector import vademecum


def test_lee_csv_y_busca_por_nombre(tmp_path):
    ruta = tmp_path / "Vademecum_Vale_Salud.csv"
    ruta.write_text("Producto;Laboratorio;Droga;% Desc\nCLINAL, pda.x 25 g;Andrómaco;vit.a+bencetonio;20\n"
                    "TAFIROL 1 G comp.x 8;Genomma;paracetamol;0,4\n", encoding="utf-8")
    lista = vademecum.leer(ruta)
    assert len(lista) == 2
    (c,) = vademecum.buscar(lista, "Clinal")
    assert c.laboratorio == "Andrómaco" and c.porcentaje == "20 %"
    assert vademecum.buscar(lista, "tafirol")[0].porcentaje == "40 %"
    assert vademecum.buscar(lista, "rexona") == []


def test_accion_terapeutica_solo_del_archivo(tmp_path):
    from lector import accion

    archivo = tmp_path / "Accion_Terapeutica.csv"
    archivo.write_text("droga;accion;fuente\npropinox;Antiespasmódico;Alfabeta\n", encoding="utf-8")
    tabla = accion.leer(archivo)
    assert accion.de_la_droga(tabla, "Propinox")["accion"] == "Antiespasmódico"
    assert accion.de_la_droga(tabla, "ibuprofeno") is None  # sin dato: no se inventa
    assert accion.leer(tmp_path / "no_existe.csv") == {}


def test_accion_por_sku_del_catalogo(tmp_path):
    from lector import accion

    archivo = tmp_path / "Accion_Terapeutica.csv"
    archivo.write_text('sku;droga;accion;indicacion;fuente\n0000044525;;Analgésico;"dolores; musculares";web\n', encoding="utf-8")
    tabla = accion.leer(archivo)
    assert accion.del_sku(tabla, "44525")["indicacion"] == "dolores; musculares"
    assert accion.del_sku(tabla, "999") is None


def test_vademecum_osdop_dos_porcentajes_y_autorizacion():
    from lector import respuesta

    nombre, ruta = vademecum.fuentes()["osdop"]
    lista = vademecum.leer(ruta)
    v = respuesta.cobertura(lista, "sintrom 4 mg")
    assert v.estado == "si" and "Cobertura General del 40 % · Cobertura Crónicos del 70 %" in v.porcentajes
    assert "Crónicos del 70 %" in respuesta.texto_porcentaje(v.porcentajes)
    v = respuesta.cobertura(lista, "nutribaby")
    assert "Requiere autorización" in v.porcentajes
    assert respuesta.cobertura(lista, "producto inexistente xyz").estado == "no"
    # los códigos de barras solo vienen de cruzar el troquel con Vale Salud: nunca inventados
    assert sum(1 for c in lista if c.codigo) < len(lista) / 5


def test_texto_porcentaje_varios():
    from lector import respuesta

    assert respuesta.texto_porcentaje(["40 %", "70 %"]) == "de 40 % a 70 % según la presentación"
    assert "Requiere autorización" in respuesta.texto_porcentaje(["Cobertura General del 40 %", "Requiere autorización"])


def test_dni_con_medicamento():
    from lector import padron

    assert padron.dni_con_medicamento("25333620 sintrom 4 mg") == ("25333620", "sintrom 4 mg")
    assert padron.dni_con_medicamento("dni 25.333.620 sintrom") == ("25333620", "sintrom")
    assert padron.dni_con_medicamento("osdop 25333620 cronico sintrom")[1] == "sintrom"
    assert padron.dni_con_medicamento("25333620") is None
    assert padron.dni_con_medicamento("dni 25333620") is None
    assert padron.dni_con_medicamento("troquel 4155803 sintrom") is None
    assert padron.dni_con_medicamento("7795328053595 sintrom") is None
