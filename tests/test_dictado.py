"""Dictado de corrido (Edu, 27/12/2026): frases reales de mostrador -> campos del reporte, por reglas. IDs y códigos de consultas/Zafiro_Precios.csv."""

import dictado


def _una(frase):
    r = dictado.entender(frase)
    return r, r["items"][0], dictado.a_producto(r["items"][0], r["tipo"])


def test_faltante_con_el_id_en_cualquier_orden():
    r, it, p = _una("Faltante. El ID es 41495, en Zafiro figuran 7 y en físico tengo 3.")
    assert r["tipo"] == "faltante" and it["nombre"].startswith("BAYASPIRINA") and it["codigo"] == "7793640000747"
    assert (it["zafiro"], it["fisico"], it["faltan"]) == ("7", "3", 4) and p["no_encontrado"] == "4" and p["id"] == "0000041495"


def test_sobrante_por_el_nombre_y_la_presentacion():
    r, it, p = _una("En físico tengo 9, en Zafiro dice 6, es Bayaspirina Forte por 20 comprimidos.")
    assert r["tipo"] == "sobrante" and it["id"] == "0000041503" and it["codigo"] == "7793640000754" and it["sobran"] == 3
    assert "Sobrante 3" in p["otros"] and "no_encontrado" not in p


def test_reposicion_de_dos_articulos():
    r = dictado.entender("Para reponer: dos Actron Mujer por 10 y tres Bayaspirina por 30.")
    assert r["tipo"] == "reposicion" and [(i["id"], i["pedir"]) for i in r["items"]] == [("0000041461", "2"), ("0000041495", "3")]


def test_correccion_hablada_cambia_solo_ese_dato():
    r = dictado.entender("Faltante. El ID es 41495, en Zafiro figuran 7 y en físico tengo 3.")
    dictado.corregir(r, "No, el físico es 5.")
    it = r["items"][0]
    assert it["fisico"] == "5" and it["faltan"] == 2 and it["zafiro"] == "7" and it["id"] == "0000041495"


def test_frase_larga_de_edu_con_dondeo_y_fecha():
    r, it, p = _una("Escucha, Germán, tenemos un faltante. En Zafiro me figuran 3. En físico tengo 1. El ID es 3325. Ya lo he buscado "
                    "en todos los sectores, en la parte del salón, del depósito, el mostrador. Y la última fecha de ingreso ha sido el 3 de noviembre de este año.")
    assert r["tipo"] == "faltante" and it["nombre"].startswith("DOMINIUM 100") and it["faltan"] == 2
    assert it["donde"] == "salón, depósito y mostrador" and it["ingreso"] == "3/11/2026"
    assert "Dónde busqué: salón, depósito y mostrador" in p["otros"] and "Último ingreso: 3/11/2026" in p["otros"]


def test_frase_corta_sin_verbos_y_nombre_que_no_esta():
    r, it, p = _una("Faltante G6 por 24. Físico 0 en zafiro 1.")
    assert it["estado"] == "no_encontrado" and it["nombre"] == "G6 X24" and (it["zafiro"], it["fisico"], it["faltan"]) == ("1", "0", 1)
    assert it["dudas"]  # avisa que no está en la lista, sin adivinar


def test_se_corrige_en_el_medio_y_el_fisico_no_dicho_se_propone():
    r, it, p = _una("Faltante de 102 años, mujer, 100 años plus mujer, el común, no el más 50. Ah, no, para, es el más 50. "
                    "Me figuran 4, no lo venimos encontrando, ya todo el equipo lo ha buscado.")
    assert it["id"] == "0000163699" and it["codigo"] == "7791984001987" and it["zafiro"] == "4"
    assert it["fisico"] == "0" and it["propuestos"] == ["fisico"] and it["equipo"]  # propone 0 y pide confirmar


def test_lo_dicho_no_coincide_con_la_cuenta_se_muestra():
    r, it, p = _una("me faltan 7, en Zafiro me figuran 7, en stock físico tengo 3, el ID es 3728")
    assert it["conflicto"] == {"dicho": 7, "cuenta": 4} and it["estado"] == "id_no_esta" and it["id"] == "3728"


def test_numeros_dictados_con_palabras():
    assert dictado.palabras_a_cifras("treinta y cinco y dos Actron") == "35 y 2 Actron"
    assert dictado.parece("faltante el id es 41495") and not dictado.parece("aspirina") and not dictado.parece("3")
    assert not dictado.parece("bayaspirina forte", "producto")
