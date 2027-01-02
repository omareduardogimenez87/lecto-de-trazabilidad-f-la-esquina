"""Dictado de corrido (Edu, 27/12/2026): frases reales de mostrador -> campos del reporte, por reglas. IDs y códigos de consultas/Zafiro_Precios.csv."""

import datetime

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


def test_frase_larga_de_edu_con_dondeo_y_fecha(monkeypatch):
    # "de este año" es el año de hoy: se fija el día para que la prueba no dependa del calendario (pasó de 2026 a 2027)
    from lector import registro
    monkeypatch.setattr(registro, "ahora", lambda: datetime.datetime(2026, 12, 27, 12, 0))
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


# ----------------------------------------------------------------------------- reclamo de haberes (frases inventadas)
def test_haberes_frase_de_edu_con_la_cuenta_de_horas():
    import datetime
    f = ("Hola Germán, tengo en el recibo de sueldo me figuran 12 horas extras trabajadas y en realidad he trabajado 2 domingos, "
         "2 feriados y eso suman 32 horas extras, 16 de los domingos y 16 de los feriados.")
    assert dictado.parece(f)
    r = dictado.entender_haberes(f, datetime.datetime(2026, 12, 27))
    assert (r["recibo"], r["real"], r["dif"], r["dom_h"], r["fer_h"], r["avisos"]) == (12, 32, 20, 16, 16, [])
    assert r["periodo"] == (2026, 11)  # 27/12 no es el último día: es el recibo de noviembre
    assert "Diferencia: 20 horas" in dictado.texto_haberes(r)
    r2 = dictado.entender(f)  # por el camino común también se reconoce
    assert r2["clase"] == "haberes"


def test_haberes_mes_por_regla_y_fechas_dictadas():
    import datetime
    assert dictado.periodo_por_defecto(datetime.datetime(2026, 12, 31)) == (2026, 12)  # último día: ese mes
    assert dictado.periodo_por_defecto(datetime.datetime(2027, 1, 1)) == (2026, 12)  # el 1/1: diciembre del año anterior
    assert dictado.periodo_por_defecto(datetime.datetime(2026, 12, 15)) == (2026, 11)
    r = dictado.entender_haberes("en el recibo de sueldo figuran 12 horas, trabajé 32 horas", datetime.datetime(2026, 12, 27))
    dictado.corregir_haberes(r, "los domingos fueron el 6 y el 13, los feriados el 8 y el 25")
    assert r["dom_dias"] == [6, 13] and r["fer_dias"] == [8, 25]
    assert any("El 6, 13 de noviembre no cae domingo" in a for a in r["avisos"])  # el 6 y el 13 de nov. 2026 no son domingo: avisa
    dictado.corregir_haberes(r, "es del mes de octubre")
    assert r["periodo"][1] == 10 and r["periodo_dicho"]


def test_haberes_avisa_si_no_cierra():
    import datetime
    r = dictado.entender_haberes("recibo de sueldo me figuran 12 horas extras, suman 30 horas, 16 de los domingos y 16 de los feriados",
                                 datetime.datetime(2026, 12, 27))
    assert any("suman 32" in a for a in r["avisos"])


def test_periodo_del_recibo_busca_el_liquidado_y_no_la_fecha_de_pago():
    import recibo_periodo as rp
    assert rp.periodos_en_texto("RECIBO DE HABERES\nPeríodo: 11/2026\nFecha de pago: 01/12/2026") == [(2026, 11)]
    assert rp.periodos_en_texto("Liquidación correspondiente a Noviembre de 2026\nFecha de ingreso 03/03/2019") == [(2026, 11)]
    assert rp.periodos_en_texto("Período liquidado 01/12/2026 al 31/12/2026") == [(2026, 12)]
    assert rp.periodos_en_texto("Fecha de pago 05/01/2027\nCUIL 20-12345678-9") == []  # sin período: vale la regla
    assert len(rp.periodos_en_texto("Período 10/2026\nLiquidación setiembre 2026")) == 2  # varias: se muestra y se confirma


def _pdf_con_texto(texto: str) -> bytes:
    """Un PDF mínimo con texto, inventado para la prueba (no es un recibo real)."""
    flujo = f"BT /F1 12 Tf 50 750 Td ({texto}) Tj ET".encode()
    objs = [b"<< /Type /Catalog /Pages 2 0 R >>", b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
            b"<< /Length %d >>\nstream\n" % len(flujo) + flujo + b"\nendstream", b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    salida, pos = b"%PDF-1.4\n", []
    for i, o in enumerate(objs, 1):
        pos.append(len(salida))
        salida += f"{i} 0 obj\n".encode() + o + b"\nendobj\n"
    xref = len(salida)
    salida += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1) + b"".join(b"%010d 00000 n \n" % p for p in pos)
    return salida + b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF" % (len(objs) + 1, xref)


def test_recibo_pdf_inventado_se_lee_el_mes_y_no_la_fecha_de_pago():
    import recibo_periodo as rp
    pdf = _pdf_con_texto("Periodo: 11/2026   Fecha de pago: 01/12/2026   CUIL: XX-XXXXXXXX-X")
    assert rp.texto_de(pdf, "recibo.pdf").strip() != ""
    assert rp.periodo_del_recibo(pdf, "recibo.pdf") == [(2026, 11)]
    assert rp.periodo_del_recibo(_pdf_con_texto("Cuenta bancaria tapada"), "otro.pdf") == []  # sin período: vale la regla del mes


def test_un_id_dictado_con_palabras_da_el_producto_correcto():
    """El ID 41495 dicho en palabras tiene que ser Bayaspirina x 30 (y no otro producto por un número parecido)."""
    r = dictado.entender("Faltante. El ID es cuarenta y uno mil cuatrocientos noventa y cinco, en Zafiro figuran 7 y en físico tengo 3.")
    it = r["items"][0]
    assert it["nombre"] == "BAYASPIRINA comp.x 30" and it["codigo"] == "7793640000747" and it["id"] == "0000041495"
    r = dictado.entender("faltante el id es 41, zafiro 5, físico 2")  # el ID 41 no existe: NO se agarra un artículo con código "41"
    assert r["items"][0]["estado"] == "id_no_esta" and not r["items"][0].get("nombre")


def test_haberes_con_un_solo_dato_no_calcula_diferencia():
    import dictado as d
    r = d.entender_haberes("Me figuran 12 horas extras, domingos 6 y 13 de noviembre, 16 y 16 de feriados")
    assert r["real"] is None and r["dif"] is None and d.pendientes_haberes(r)
    r = d.entender_haberes("En el recibo me figuran 12 horas extras, trabajé 32 horas, 16 de domingos y 16 de feriados")
    assert r["real"] == 32 and r["dif"] == 20
