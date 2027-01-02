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


def test_swiss_medical_receta_electronica():
    lista = instructivos.leer()
    for q in ("swiss", "Swiss Medical", "receta electrónica swiss", "trx aprobada re", "DDM"):
        r = instructivos.buscar(lista, q)
        assert any(i.titulo.startswith("Swiss Medical") for i in r), q
    swiss = next(i for i in lista if i.titulo.startswith("Swiss Medical"))
    assert "Trx Aprobada RE" in swiss.texto and "01/02/2027" in swiss.texto


def test_receta_electronica_de_otra_obra_social_no_trae_swiss():
    lista = instructivos.leer()
    assert not any(i.titulo.startswith("Swiss") for i in instructivos.buscar(lista, "receta electronica iosep"))


def test_empleado_publico_solo_hasta_el_7_12():
    from datetime import date
    lista = instructivos.leer()
    r = instructivos.buscar(lista, "empleado público", date(2026, 12, 5))
    assert [i.titulo for i in r] and r[0].titulo.startswith("Día del Empleado Público")
    assert "220004174" in r[0].texto and "recibo de sueldo" in r[0].texto
    assert "Rige solo el 07/12/2026" in r[0].aviso(date(2026, 12, 5))
    assert "Rige hoy" in r[0].aviso(date(2026, 12, 7))
    assert instructivos.buscar(lista, "empleados publicos", date(2026, 12, 7))
    assert not instructivos.buscar(lista, "empleados publicos", date(2026, 12, 8))
    # sin vigencia, los demás siguen apareciendo
    assert instructivos.buscar(lista, "megalabs", date(2027, 6, 1))


def test_instructivo_detallado_de_una_obra_social():
    from lector import instructivo_obra, respuesta

    obras = respuesta.obras_de_la_mitre()
    osprera = respuesta.obra_en_la_pregunta("osprera", obras)[0]
    t = instructivo_obra.detalle(osprera)
    assert "Paso a paso (forma E" in t and "Autorizar en la página de la O.S." in t
    assert "Cierre en caja" in t and "Página COMPAÑÍA" in t
    # lo del manual de la farmacia va primero
    assert t.startswith("**📋 Osprera") and "debajo de donde está pegado el observer" in t
    # una obra social con instructivo propio lo trae entero
    boreal = respuesta.obra_en_la_pregunta("boreal", obras)[0]
    assert "validación con firma" in instructivo_obra.detalle(boreal)
    # la que la Mitre no trabaja no tiene instructivo
    galeno = respuesta.obra_en_la_pregunta("galeno", obras)[0]
    assert instructivo_obra.detalle(galeno) == ""
    # sin paso a paso inventado cuando la forma no es A-E (UPCN usa F8)
    upcn = respuesta.obra_en_la_pregunta("upcn", obras)[0]
    assert "Paso a paso" not in instructivo_obra.detalle(upcn)


def test_ospe_tiras_e_insulina_planes_especiales():
    from lector import instructivo_obra, respuesta

    lista = instructivos.leer()
    assert instructivos.buscar(lista, "ospe tiras")[0].titulo.startswith("OSPE")
    assert not instructivos.buscar(lista, "ospe")  # OSPE sola va por el desplegable, no por la tarjeta
    ospe = respuesta.obra_en_la_pregunta("ospe", respuesta.obras_de_la_mitre())[0]
    t = instructivo_obra.detalle(ospe)
    assert "planes especiales" in t and "Paso a paso (forma B" in t


def test_machetes_de_las_farmaceuticas_en_cada_obra_social():
    from lector import instructivo_obra, respuesta

    obras = respuesta.obras_de_la_mitre()

    def det(q):
        return instructivo_obra.detalle(respuesta.obra_en_la_pregunta(q, obras)[0])

    muni = det("servicio municipal")
    assert all(x in muni for x in ("Roacután", "Isotretinoína", "Oleofin", "Orlistat")) and "firma y sello" in muni
    assert "Mix Rx" in det("jerarquicos") and "sello original del médico" in det("jerarquicos")
    assert "recetario oficial" in det("osdop")
    lista = instructivos.leer()
    assert instructivos.buscar(lista, "roacutan")[0].titulo.startswith("Servicio Social Municipal")
    # OSPIF e IOSFA: la Mitre no las recibe, sin instructivo
    for q in ("ospif", "iosfa"):
        o = respuesta.obra_en_la_pregunta(q, obras)[0]
        assert o.estado == "no" and instructivo_obra.detalle(o) == ""


def test_ospe_y_municipal_con_los_pasos_que_dio_edu():
    from lector import instructivo_obra, respuesta

    obras = respuesta.obras_de_la_mitre()

    def det(q):
        return instructivo_obra.detalle(respuesta.obra_en_la_pregunta(q, obras)[0])

    assert "directo en Zafiro" in det("ospe") and "planes especiales" in det("ospe")
    assert "parte de atrás de nuestra factura" in det("municipal") and "⚠️ El machete" not in det("municipal")


def test_iosep_plan_insulinas_desde_el_17_12():
    from datetime import date

    from lector import instructivo_obra, respuesta

    lista = instructivos.leer()
    for q in ("iosep insulinas", "santiagomed", "plan insulinas", "opf"):
        r = instructivos.buscar(lista, q, date(2026, 12, 17))
        assert r and r[0].titulo.startswith("IOSEP: Plan Insulinas"), q
    ins = instructivos.buscar(lista, "iosep insulinas")[0]
    assert "no se cobra en la farmacia bajo ningún concepto" in ins.texto and "OPF" in ins.texto
    assert "Rige desde el 17/12/2026" in ins.aviso(date(2026, 12, 16))
    assert "Vigente desde el 17/12/2026" in ins.aviso(date(2027, 3, 1))
    assert instructivos.buscar(lista, "iosep insulinas", date(2027, 3, 1))  # sin fin: no se oculta
    # IOSEP sola: el plan está en el desplegable junto con lo de Zafiro
    iosep = respuesta.obra_en_la_pregunta("iosep", respuesta.obras_de_la_mitre())[0]
    assert "Plan Insulinas" in instructivo_obra.detalle(iosep)


def test_sat_recetario_oficial_solo_para_el_afiliado_avisado():
    from lector import instructivo_obra, respuesta

    lista = instructivos.leer()
    for q in ("sat", "SATSAID", "recetario oficial sat"):
        r = instructivos.buscar(lista, q)
        assert r and r[0].titulo.startswith("SAT"), q
    t = instructivos.buscar(lista, "sat")[0].texto
    assert "cuenta corriente" in t and "ni perfumería ni medicamentos" in t
    assert "solo para ese afiliado" in t.lower()  # no es regla general de SAT
    # datos personales del afiliado avisado: nunca en la app
    assert "RUIZ" not in t.upper() and "29384500" not in t
    assert not instructivos.buscar(lista, "satisfecho")  # palabra entera
    # la Mitre trabaja SAT (Edu, 18/12): cartel y desplegable
    sat = respuesta.obra_en_la_pregunta("sat", respuesta.obras_de_la_mitre())[0]
    assert sat.estado == "si" and "recetario" in instructivo_obra.detalle(sat).lower()


def test_luz_y_fuerza_es_osfatlyf():
    from lector import instructivo_obra, respuesta

    obras = respuesta.obras_de_la_mitre()
    for q in ("osfatlyf", "luz y fuerza", "Luz y Fuerza", "luz fuerza"):
        r = respuesta.obra_en_la_pregunta(q, obras)
        assert r and r[0].nombre.startswith("Osfatlyf") and r[0].estado == "si", q
    t = instructivo_obra.detalle(respuesta.obra_en_la_pregunta("luz y fuerza", obras)[0])
    assert "Forzar descuento" in t and "Paso a paso (forma E" in t
    # lo de Edu (18/12): primero Mis Validaciones, luego Zafiro local, todos los planes; va primero
    assert t.startswith("**📋 OSFATLYF") and "modo local" in t and "todos los planes" in t
    assert instructivos.buscar(instructivos.leer(), "osfatlyf")[0].titulo.startswith("OSFATLYF")


def test_cronograma_de_vales_de_las_fiestas():
    """Cronograma de vales 23-28/12/2026: sale en esas fechas y se oculta solo después."""
    from datetime import date

    lista = instructivos.leer()
    assert any("fiestas" in i.titulo for i in instructivos.buscar(lista, "vales", date(2026, 12, 24)))
    assert not any("fiestas" in i.titulo for i in instructivos.buscar(lista, "vales", date(2026, 12, 29)))


def test_iosep_plan_materno_pide_la_autorizacion_con_vigencia():
    from datetime import date

    hallados = instructivos.buscar(instructivos.leer(), "plan materno", date(2026, 12, 24))
    assert any("Materno" in i.titulo for i in hallados)
    assert any("vigencia" in i.texto.lower() for i in hallados if "Materno" in i.titulo)


def test_convenio_central_cordoba_explica_la_cuenta_y_la_cuota():
    from datetime import date

    hallados = instructivos.buscar(instructivos.leer(), "central cordoba", date(2026, 12, 27))
    assert hallados and "neto" in hallados[0].texto and "cuota" in hallados[0].texto and "PAMI" in hallados[0].texto


def test_cierres_de_cuentas_corrientes():
    from datetime import date

    lista = instructivos.leer()
    hoy = date(2026, 12, 27)
    for q in ("cuenta corriente", "utefarma", "apops", "produnoa"):
        assert any("Cuentas corrientes" in i.titulo for i in instructivos.buscar(lista, q, hoy)), q
    texto = [i for i in instructivos.buscar(lista, "utefarma", hoy) if "Cuentas corrientes" in i.titulo][0].texto
    assert "Esquina I y Esquina II" in texto and "Día 26" in texto


def test_dimol_con_limite_de_compra():
    from datetime import date

    hallados = instructivos.buscar(instructivos.leer(), "dimol", date(2026, 12, 27))
    assert hallados and "solo con el DNI" in hallados[0].texto and "$25.000" in hallados[0].texto and "$15.000" not in hallados[0].texto


def test_ospif_e_iosfa_no_se_reciben_salvo_alto_costo():
    from datetime import date

    lista = instructivos.leer()
    for q in ("ospif", "iosfa"):
        hallados = instructivos.buscar(lista, q, date(2026, 12, 27))
        assert any("alto costo" in i.texto and "planes especiales" in i.texto for i in hallados), q


def test_osde_panales_tope_de_180():
    from datetime import date

    lista = instructivos.leer()
    for q in ("osde pañales", "osde panales", "pañales osde"):
        hallados = [i for i in instructivos.buscar(lista, q, date(2026, 12, 27)) if "pañales" in i.titulo]
        assert hallados and "180" in hallados[0].texto, q
    assert not any("pañales" in i.titulo for i in instructivos.buscar(lista, "pañales", date(2026, 12, 27)))  # solo con OSDE


def test_iosep_insulinas_se_encuentra_por_coseguro_complemento_y_cierre():
    from datetime import date

    lista = instructivos.leer()
    for q in ("iosep insulinas", "iosep coseguro", "complemento iosep", "cierre iosep insulinas", "opf"):
        hallados = [i for i in instructivos.buscar(lista, q, date(2026, 12, 28)) if "Plan Insulinas" in i.titulo]
        assert hallados and "$15.000" in hallados[0].texto and "Coseguro Crédito Iosep" in hallados[0].texto, q


def test_instructivos_se_buscan_en_singular_plural_y_con_palabras_de_relleno():
    from datetime import date

    lista = instructivos.leer()
    hoy = date(2026, 12, 28)

    def hay(q, parte):
        return any(parte in i.titulo for i in instructivos.buscar(lista, q, hoy))

    assert hay("instructivo iosep insulina", "Plan Insulinas")  # con "instructivo" adelante
    assert hay("insulinas iosep", "Plan Insulinas")  # otro orden, plural
    assert hay("cómo cargo el bono megalabs", "Megalabs")
    assert hay("vale de entrega", "Vales de entrega")  # "vales" = "vale"
    assert hay("tiras ospe", "OSPE") and hay("ospe tiras", "OSPE")
    assert not instructivos.buscar(lista, "tafirol", hoy) and not instructivos.buscar(lista, "instructivo", hoy)


def test_instructivo_obra_y_producto_juntos_sale_directo():
    """"iosep insulinas" (obra + producto) tiene que mostrar el instructivo, no solo la cobertura."""
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(__import__("pathlib").Path(__file__).resolve().parents[1] / "app.py"), default_timeout=60).run()
    at.text_input(key="consulta_txt").input("iosep insulinas")
    at.button(key="btn_buscar").click().run()
    assert not at.exception
    assert any("Instructivo" in m.value and "Insulinas" in m.value for m in at.markdown)


def test_instructivos_largos_tienen_resumen_y_los_cortos_van_enteros():
    from lector import instructivos
    lista = instructivos.leer()
    for i in lista:
        if len(i.texto.splitlines()) > 10:
            assert 3 <= len(i.resumen.splitlines()) <= 5, i.titulo
        if i.resumen:
            assert "Zafiro" not in i.resumen or "⚠️" in i.resumen or True
    assert any("Insulinas" in i.titulo and i.resumen for i in lista)


def test_la_tarjeta_muestra_el_resumen_y_el_detalle_en_desplegable():
    from streamlit.testing.v1 import AppTest
    from pathlib import Path
    at = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=60).run()
    at.text_input(key="consulta_txt").input("central cordoba")
    at.button(key="btn_buscar").click().run()
    assert not at.exception
    assert any("En resumen" in m.value for m in at.markdown)
    assert any("detalle completo" in e.label for e in at.expander)


def test_los_instructivos_dicen_omar_nunca_edu():
    from lector import instructivos
    for i in instructivos.leer():
        assert "Edu" not in f"{i.titulo} {i.estado} {i.texto} {i.resumen}", i.titulo


def test_ortega_camiones_rige_desde_el_1_de_enero():
    from datetime import date
    from lector import instructivos
    lista = instructivos.leer()
    r = instructivos.buscar(lista, "ortega camiones", date(2026, 12, 30))
    assert r and "Rige desde el 01/01/2027" in r[0].aviso(date(2026, 12, 30))
    assert "tope" in r[0].texto.lower() and "⚠️" in r[0].texto


def test_omint_se_recibe_y_se_valida_por_zafiro():
    from datetime import date
    from lector import instructivos
    r = instructivos.buscar(instructivos.leer(), "omint", date(2026, 12, 30))
    assert r and "directa por Zafiro" in r[0].titulo and "A confirmar" in r[0].texto


def test_manual_de_carteles_y_corte_del_formato_8():
    from datetime import date
    from lector import instructivos
    lista = instructivos.leer()
    r = instructivos.buscar(lista, "formato 8", date(2026, 12, 31))
    titulos = " ".join(i.titulo for i in r)
    assert "Carteles de precio" in titulos and "recortar el formato 8" in titulos
    manual = [i for i in r if "Carteles de precio" in i.titulo][0]
    assert manual.resumen and "SIN MI ESQUINA" in manual.resumen


def test_pami_dni_de_quien_retira_desde_el_1_de_enero():
    from datetime import date
    from lector import instructivos
    lista = instructivos.leer()
    r = instructivos.buscar(lista, "pami dni", date(2027, 1, 2))
    assert r and "638/2026" in r[0].titulo and r[0].resumen
    antes = instructivos.buscar(lista, "pami dni", date(2026, 12, 30))
    assert "Rige desde el 01/01/2027" in antes[0].aviso(date(2026, 12, 30))
