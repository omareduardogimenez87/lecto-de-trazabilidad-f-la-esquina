"""Carteles de ofertas para la 3nStar y la sección 🏷️ Precios."""

import io
import zipfile
from datetime import date
from pathlib import Path

from streamlit.testing.v1 import AppTest

from lector import carteles, ofertas, precios
from lector.ofertas import Oferta

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def abrir(at, clave):
    """Abre la página de una sección (Edu, 7/12/2026): desde el menú o desde los cuadros de abajo de otra página.
    Si ya está abierta, no la cierra."""
    if at.session_state[clave] if clave in at.session_state else False:
        return at
    claves = [b.key for b in at.button]
    return at.button(key=f"btn_{clave}" if f"btn_{clave}" in claves else f"ir_{clave}").click()
HOY = date(2026, 11, 24)
EXCEL = ofertas.leer()
WORD = precios.leer(anio=2026)


def oferta(**kw):
    base = dict(id="", producto="PRODUCTO", presentacion="", codigo="7790000000001", laboratorio="", oferta="Descuento",
                descuento=0.3, precio=10000.0, desde=date(2026, 11, 10), hasta=date(2026, 12, 7), nota="")
    base.update(kw)
    return Oferta(**base)


def texto_del_docx(datos: bytes) -> str:
    with zipfile.ZipFile(io.BytesIO(datos)) as z:
        return z.read("word/document.xml").decode("utf-8")


def test_moneda_del_cartel_con_dos_decimales():
    assert carteles.plata(6850) == "$6.850,00"
    assert carteles.plata(3660.05) == "$3.660,05"
    assert carteles.plata(42546.4) == "$42.546,40"


def test_nombre_en_mayusculas_y_abreviado():
    # No entra en un renglón con Arial 11: se abrevia la descripción (Omar, 4/12/2026)
    assert carteles.nombre_del_cartel("Tafirol Duo", "comp.blister x 10") == "TAFIROL DUO COMP.BL. X 10"
    # El nombre del producto (la primera palabra) nunca se abrevia
    assert carteles.nombre_del_cartel("CREMA", "rapida accion hidratante protector x 200 ml").startswith("CREMA ")
    # pasa de 34: se abrevia en orden hasta que entre
    assert carteles.nombre_del_cartel("TAFIROL PLUS RAPIDA ACCION", "caps.bl. x 16") == "TAFIROL PLUS RAP ACC CAPS.BL. X 16"
    corto = "IBUPIRAC RAPIDA ACCION X 10"  # entra: no se toca
    assert carteles.nombre_del_cartel(corto) == corto


def test_el_50_no_se_cartelea_como_2x1_hasta_nuevo_aviso():
    """Omar (1/12): "las ofertas del 50% no pongas 2x1, hasta nuevo aviso". Los 2x1 de verdad siguen."""
    tafirol = carteles.buscar_oferta("7798140257998", [], EXCEL)  # 2x1, regular 6.850
    c = carteles.cartel_de(tafirol)
    assert c.formato == "A" and c.regular == 6850
    forte = carteles.buscar_oferta("7798140250395", [], EXCEL)  # "2x1 / 50%"
    c = carteles.cartel_de(forte)
    assert c.formato == "B" and c.oferta == c.regular * 0.5
    c = carteles.cartel_de(oferta(descuento=0.5, precio=10000))
    assert c.formato == "B" and c.oferta == 5000


def test_descuento_comun():
    c = carteles.cartel_de(oferta(descuento=0.3, precio=10000))
    assert c.formato == "B" and c.regular == 10000 and c.oferta == 7000
    # precio fijo sin regular (pañales): solo OFERTA
    c = carteles.cartel_de(oferta(precio=None, descuento=None, precio_oferta=18499.9, oferta="Precio de oferta"))
    assert c.formato == "B" and c.regular is None and c.oferta == 18499.9


def test_oferta_por_linea_sin_precio():
    o = oferta(producto="ALGABO", presentacion="Toda la linea", codigo="", precio=None, descuento=0.5)
    c = carteles.cartel_de(o)
    assert c.formato == "linea" and c.texto_oferta == "-50% OFF" and c.linea2 == "TODA LA LINEA"
    assert any(x.producto.startswith("ALGABO") for x in carteles.por_linea(WORD))


def test_estados_de_la_tanda():
    assert carteles.estado(None, HOY) == carteles.NO_ESTA
    sin_precio = oferta(precio=None)
    assert carteles.estado(sin_precio, HOY) == carteles.FALTA_PRECIO
    assert carteles.estado(sin_precio, HOY, precio=5000) == carteles.LISTO  # cargado a mano
    assert carteles.estado(oferta(), date(2026, 12, 8)) == carteles.VENCIDA
    assert carteles.estado(oferta(oferta="3x2", descuento=None), HOY) == carteles.SIN_MODELO


def test_manda_el_word_y_tolera_ceros():
    word = [oferta(codigo="7790000000001", precio=2000.0)]
    excel = [oferta(codigo="7790000000001", precio=1000.0)]
    assert carteles.buscar_oferta("07790000000001", word, excel).precio == 2000
    assert carteles.buscar_oferta("7790000000001", [], excel).precio == 1000
    assert carteles.buscar_oferta("123", word, excel) is None


def test_periodo_y_carteles_a_retirar():
    lista = [oferta(hasta=date(2026, 11, 30), desde=date(2026, 11, 16)), oferta(producto="OTRO", hasta=date(2026, 12, 20))]
    assert carteles.periodo(lista) in ((date(2026, 11, 16), date(2026, 11, 30)), (date(2026, 11, 10), date(2026, 12, 20)))
    assert [o.producto for o in carteles.a_retirar(lista, date(2026, 11, 28))] == ["PRODUCTO"]


def test_precio_fijo_muestra_el_porcentaje():
    o = oferta(oferta="Precio especial", descuento=None, precio=11025.15, precio_oferta=8499.9)
    c = carteles.cartel_de(o)
    assert c.formato == "B" and c.descuento == 0.23 and c.oferta == 8499.9


def test_el_renglon_grande_se_achica_si_no_entra():
    corto = carteles._grande("50%", "DTO", "$1.558,00")
    largo = carteles._grande("50%", "DTO", "$128.456,50")
    tam = lambda runs: int(runs[-1].find(carteles._q("rPr")).find(carteles._q("sz")).get(carteles._q("val")))
    assert tam(largo) < tam(corto) <= 60


def test_pagina_para_imprimir_directo():
    lista = [carteles.cartel_de(oferta())] * 7
    pagina = carteles.html(lista)
    assert pagina.count('class="hoja"') == 2 and pagina.count("SIN MI ESQUINA: $10.000,00") == 7  # 6 + 1, un corte cada 6
    assert "@page p0 { size: 78mm" in pagina and "PRECIO REGULAR" not in pagina and "line-through" not in pagina
    assert "window.print()" not in pagina and "window.print()" in carteles.html(lista, imprimir_al_abrir=True)
    # En la térmica: todo negro y el renglón del precio en uno solo, achicándose si no entra (Omar, 4/12/2026)
    # Con un solo cartel, la hoja no queda apaisada (salía girada a lo largo del rollo, Omar 4/12/2026)
    import re
    ancho, alto = map(float, re.search(r"size: ([\d.]+)mm ([\d.]+)mm", carteles.html(lista[:1])).groups())
    assert alto > ancho


def test_pdf_para_el_celular():
    pdf = carteles.pdf([carteles.cartel_de(oferta())] * 7)
    assert pdf.startswith(b"%PDF") and pdf.count(b"/Type /Page\n") + pdf.count(b"/Type /Page ") >= 2


def test_genera_el_docx_de_a_6_carteles_por_hoja():
    lista = [carteles.cartel_de(carteles.buscar_oferta("7798140257998", [], EXCEL)),
             carteles.cartel_de(oferta(), leyenda="+ de regalo factor ae x100 ml (hasta agotar stock)")]
    xml = texto_del_docx(carteles.generar(lista))
    assert xml.count("<w:tbl>") == 2 and xml.count("<w:sectPr") == 1  # los dos en la misma tira
    assert 'w:w="4422"' in xml and 'w:val="thinThickSmallGap"' in xml
    # Modelo de Omar (1/12/2026): "PRECIO REGULAR $X" y abajo "30%" "DTO" + el precio de oferta.
    assert ">2X1<" in xml and ">PAGÁS<" in xml and "$6.850,00" in xml
    assert ">PRECIO REGULAR <" in xml and "$10.000,00" in xml and ">30%<" in xml and ">DTO<" in xml and "$7.000,00" in xml
    assert "+ DE REGALO FACTOR AE X100 ML" in xml and "DESDE EL" not in xml
    # Sin las líneas de los costados (Omar, 4/12/2026): solo las de arriba y abajo.
    import re
    for bordes in re.findall(r"<w:(?:tbl|tc)Borders>.*?</w:(?:tbl|tc)Borders>", xml):
        for lado in ("left", "right", "insideV"):
            m = re.search(rf'<w:{lado} [^>]*w:val="(\w+)"', bordes)
            assert m is None or m.group(1) == "nil", bordes
    xml = texto_del_docx(carteles.generar(lista * 7))  # 14 carteles: 6 + 6 + 2
    assert xml.count("<w:tbl>") == 14 and xml.count("<w:sectPr") == 3
    assert [len(g) for g in carteles.grupos(lista * 7)] == [6, 6, 2]


def pistola(at):
    return next(t for t in at.text_input if t.key.startswith("pistola_"))


def hay_pistola(at):
    return any((t.key or "").startswith("pistola_") for t in at.text_input)


def escanear(at, codigo):
    """La pistola está en 📟 Escanear y armar carteles (menú tipo autogestión, pedido de Edu, 2/12/2026)."""
    if not hay_pistola(at):
        herramienta(at, "escanear")
    pistola(at).input(codigo).run()


def elegir_quien(at, nombre="Johana"):
    """En Gestión de Precios primero se toca el nombre; recién ahí aparecen las opciones (pedido de Edu, 2/12/2026)."""
    grupos = [p for p in at.pills if (p.key or "").startswith("quien_precios_")]
    pill = next((p for p in grupos if p.format_func(nombre).endswith(tuple(p.options))), None)
    if pill is not None:
        pill.set_value(nombre).run()
    elif at.session_state["quien_precios"] != nombre:  # ya hay alguien (de otra sección): 🔄 Cambiar de usuario
        at.button(key=f"cambio_quien_precios_precios_{nombre}").click().run()


def abrir_grupo(at, fuente, n=0):
    """Los grupos de ☑️ Elegir uno por uno dibujan sus artículos solo abiertos (5/12/2026)."""
    claves = [e.key for e in at.expander if (e.key or "").startswith(f"{fuente}_grupo_")]
    at.session_state[claves[n]] = True
    at.run()


def herramienta(at, clave):
    """Gestión de Precios: los desplegables pasaron a botones con ícono (pedido de Edu, 2/12/2026).
    El lector de códigos está directo en el menú (5/12/2026): "escanear" es volver al menú."""
    if any(b.key == "volver_precios" for b in at.button):
        at.button(key="volver_precios").click().run()
    if clave in ("reimprimir", "cambiosz", "suben", "vencen", "retirar", "dudosos", "confirmar", "sinprecio"):
        at.session_state["herramienta_precios"] = clave  # Edu, 30/12/2026: esos botones se juntaron (siguen andando por su clave)
        at.run()
    elif clave != "escanear":
        at.button(key=f"herr_{clave}").click().run()


def test_seccion_precios_con_la_pistola():
    at = AppTest.from_file(APP, default_timeout=90)
    at.secrets["fotos_tienda"] = False
    at.run()
    abrir(at, "modo_precios").run()
    assert not at.exception and "usuario" not in at.session_state  # sin elegir usuario de Trazabilidad
    assert not any(t.key.startswith("pistola_") for t in at.text_input)  # primero el nombre
    elegir_quien(at)
    escanear(at, "7798140257998")
    assert not at.exception and pistola(at).value == ""  # se limpia sola
    assert any("TAFIROL DUO" in m.value for m in at.markdown)
    assert any("1 cartel(es) listo(s)" in m.value for m in at.markdown)
    escanear(at, "7798140257998")  # repetido: se suma en la misma tarjeta, sin preguntar
    assert not any("ya está en la tanda" in w.value for w in at.warning)
    assert any("2 cartel(es) listo(s)" in m.value for m in at.markdown)
    escanear(at, "1234567890123")  # no está: el formulario ya abierto, solo falta el precio de Zafiro (5/12/2026)
    assert any("no está en las listas" in m.value for m in at.markdown)
    nuevo = at.session_state["tanda"][-1]["id"]
    assert any(t.key == f"n_{nuevo}" for t in at.text_input) and at.number_input(key=f"pr_{nuevo}")
    escanear(at, "7798032935096")  # varios seguidos: se van sumando
    escanear(at, "7798140257998")  # otra vez el primero (con otros en el medio): se junta con los suyos
    tanda = at.session_state["tanda"]
    assert pistola(at).value == "" and len(tanda) == 3
    assert tanda[-1]["codigo"] == "7798140257998" and tanda[-1]["copias"] == 3
    assert at.number_input(key=f"copias_{tanda[-1]['id']}").value == 3
    assert any(b.label == "PDF (celular)" for b in at.get("download_button"))
    at.button(key="imprimir_carteles").click().run()  # 🖨️ Imprimir directo (Omar, 4/12/2026)
    assert not at.exception and not at.session_state["_para_imprimir"]
    assert any("contentWindow.print()" in str(getattr(e.proto, "srcdoc", "")) for e in at.get("iframe"))
    at.run()  # una sola vez por toque
    assert not any("contentWindow.print()" in str(getattr(e.proto, "srcdoc", "")) for e in at.get("iframe"))
    at.button(key="imprimir_carteles").click().run()  # la segunda vez también imprime (Omar, 4/12/2026)
    assert any("impresión 2" in str(getattr(e.proto, "srcdoc", "")) for e in at.get("iframe"))
    at.button(key="imprimir_carteles_a4c").click().run()  # 🖨️ Imprimir en A4
    assert not at.exception and any("Carteles A4" in str(getattr(e.proto, "srcdoc", "")) for e in at.get("iframe"))
    at.button(key="vaciar_tanda").click().run()  # 🧹 Limpiar lista
    assert at.session_state["tanda"] == [] and not any("cartel(es) listo" in m.value for m in at.markdown)  # la lista del menú se va


def test_clave_de_precios_entra_solo_a_precios():
    at = AppTest.from_file(APP, default_timeout=90)
    at.secrets["clave_app"] = "general"
    at.secrets["clave_precios"] = "perfumeria"; at.secrets["entran_todos_los_perfiles"] = True
    at.secrets["fotos_tienda"] = False
    at.run()
    at.text_input(key="clave_ingresada").input("perfumeria")
    at.button[0].click().run()
    assert not at.exception and not any(p.key.startswith("usuario_") for p in at.pills)
    # Primero ¿Quién sos? con las personas del perfil (Edu, 7/12/2026)
    next(p for p in at.pills if (p.key or "").startswith("activa_entrada_") and "Johana" in p.format_func("Johana")
         and p.format_func("Johana").endswith(tuple(p.options))).set_value("Johana").run()
    elegir_quien(at)
    assert at.button(key="herr_mes")  # el menú ¿Qué querés hacer?
    assert not any(b.label == "⬅️ Volver a la app" for b in at.button)


def test_clave_de_precios_sin_clave_general():
    at = AppTest.from_file(APP, default_timeout=90)
    at.secrets["clave_precios"] = "perfumeria"; at.secrets["entran_todos_los_perfiles"] = True
    at.run()
    abrir(at, "modo_precios").run()
    assert not any(t.key.startswith("pistola_") for t in at.text_input)
    at.text_input(key="clave_precios_txt").input("perfumeria")
    next(b for b in at.button if b.label == "Entrar").click().run()
    elegir_quien(at)
    assert any(b.key == "herr_mes" for b in at.button)


def test_junta_tarjetas_repetidas_de_antes():
    o = carteles.buscar_oferta("7798140250395", [], EXCEL)
    at = AppTest.from_file(APP, default_timeout=90)
    at.secrets["fotos_tienda"] = False
    at.session_state["modo_precios"] = True
    at.session_state["quien_precios"] = "Johana"
    at.session_state["tanda"] = [dict(id=i, codigo="7798140250395", oferta=o, precio=None, leyenda="", copias=1)
                                 for i in ("a", "b")]
    at.run()
    assert len(at.session_state["tanda"]) == 1 and at.session_state["tanda"][0]["copias"] == 2


def test_agrupar_ofertas():
    hoy = date(2026, 11, 30)
    a = oferta(producto="TAFIROL", laboratorio="Genomma", descuento=0.5, hasta=date(2026, 12, 3))
    b = oferta(producto="BAYASPIRINA", laboratorio="Bayer", descuento=0.4, hasta=date(2026, 12, 20), codigo="7790000000002")
    c = oferta(producto="DOVE", codigo="", descuento=0.3, desde=hoy, hasta=date(2027, 1, 10), rubro="Capilares")
    lista = [a, b, c]
    assert carteles.agrupar(lista, "Tipo de oferta", hoy) == {"50% de descuento": [a], "30% de descuento": [c],
                                                              "40% de descuento": [b]}
    vig = carteles.agrupar(lista, "Vigencia", hoy)
    assert vig["⏳ Vencen esta semana (7 días)"] == [a] and vig["📅 Ofertas del mes (vencen en 8 a 31 días)"] == [b] and vig["🆕 Empiezan hoy"] == [c]
    assert set(carteles.agrupar(lista, "Laboratorio o marca", hoy)) == {"GENOMMA", "BAYER", "DOVE"}
    tipos = carteles.agrupar(lista, "Rubro", hoy, referencias={id(a): "Analgésico y antipirético"})
    assert tipos["Analgésicos y antiinflamatorios"] == [a] and tipos["Capilares"] == [c]
    assert tipos[carteles.OTROS_OTC] == [b]
    assert list(carteles.agrupar(lista, "Nombre (A-Z)", hoy)) == ["B", "D", "T"]
    assert carteles.agrupar(lista, "Lista de origen", hoy, origen={id(a): "Word"})["Word"] == [a]
    est = carteles.agrupar(lista, "Estado del cartel", hoy)
    assert est["🧹 A retirar (vencidas o vencen en 3 días)"] == [a] and est["✅ Listo para imprimir"] == [b, c]
    imp = carteles.agrupar(lista, "Impresos / falta imprimir", hoy, impresos={"7790000000002"})
    assert imp["🖨️ Ya impresos"] == [b] and len(imp["📝 Falta imprimir"]) == 2


def test_anota_los_carteles_impresos():
    from lector import registro

    registro.anotar_impresos([("7798140257998", "TAFIROL DUO COMP.BLISTER X 10", 3)])
    df = registro.leer_impresos()
    assert list(df["codigo"]) == ["7798140257998"] and list(df["cantidad"]) == ["3"]


def test_menu_de_precios_5_12():
    """Omar, 5/12/2026: sin Ofertas agrupadas, con Precios que faltan; Cómo imprimir y Notas chicos abajo."""
    at = AppTest.from_file(APP, default_timeout=90)
    at.secrets["fotos_tienda"] = False
    at.session_state["modo_precios"] = True
    at.session_state["quien_precios"] = "Johana"
    at.run()
    claves = [b.key for b in at.button]
    assert "herr_agrupadas" not in claves and "herr_imprimir" not in claves
    assert "herr_agregar" in claves and "herr_vistas" in claves  # Edu, 30/12/2026: dentro de "➕ Más opciones"
    assert at.button(key="herr_notas").label == "📝 Notas para Omar"
    at.session_state["herramienta_precios"] = "faltan"  # sin botón, pero el atajo del Asistente lo abre
    at.run()
    assert not at.exception
    assert any("Quién usó Gestión de Precios" in m.value for m in at.markdown)

def test_precios_a_revisar():
    hoy = date(2026, 11, 30)
    bien = oferta(precio=10000.0, precio_oferta=7000.0)
    raro = oferta(producto="RARO", codigo="7790000000009", precio=10000.0, precio_oferta=6270.0)
    caro = oferta(producto="CARO", codigo="7790000000008", precio=5000.0, precio_oferta=6000.0)
    bajo = oferta(producto="BAJO", codigo="7790000000007", precio=85.0)
    sin = oferta(producto="SIN", codigo="7790000000006", precio=None, desde=None)
    doble = oferta(producto="DOBLE", codigo="7790000000001", precio=12000.0)  # mismo código que "bien"
    lista = [bien, raro, caro, bajo, sin, doble]
    assert carteles.motivos_de_revision(raro, lista) == ["El descuento no da un % redondo (37,3%)"]
    assert "El precio de oferta no es menor que el regular" in carteles.motivos_de_revision(caro, lista)
    assert any("falta un cero" in m for m in carteles.motivos_de_revision(bajo, lista))
    assert carteles.motivos_de_revision(sin, lista) == ["Sin precio cargado", "Sin fechas de vigencia"]
    assert any("$10.000,00" in m for m in carteles.motivos_de_revision(doble, lista))
    g = carteles.agrupar(lista, carteles.A_REVISAR, hoy)
    assert g["Sin precio cargado"] == [sin] and set(map(id, g["El mismo código tiene otro precio regular en las listas"])) == {id(bien), id(doble)}


def test_borrador_aprobado_pasa_a_la_lista_final():
    from lector import registro

    b = registro.guardar_borrador({"propuso": "Yessi", "codigo": "7798140257998", "producto": "TAFIROL DUO",
                                   "presentacion": "x 10", "oferta": "2x1", "precio": "7000.00",
                                   "desde": "01/12/2026", "hasta": "15/12/2026"})
    filas = registro.leer_borradores().to_dict("records")
    assert filas[0]["estado"] == "borrador" and carteles.aprobados(filas) == []  # sin validar no cuenta
    registro.cambiar_borrador(b["id"], registro.APROBADO, {"precio": "7100.00"})
    filas = registro.leer_borradores().to_dict("records")
    assert filas[0]["estado"] == "aprobado" and filas[0]["validado_el"]
    lista = carteles.aprobados(filas)
    assert len(lista) == 1 and lista[0].precio == 7100 and lista[0].hasta == date(2026, 12, 15)
    word = [oferta(codigo="7798140257998", precio=6850)]
    assert carteles.buscar_oferta("07798140257998", word, [], lista).precio == 7100  # manda lo validado
    assert carteles.buscar_oferta("7798140257999", word, [], lista) is None  # solo con el código exacto


def test_proponer_validar_y_notas_en_la_app(tmp_path, monkeypatch):
    from lector import registro

    monkeypatch.setattr(registro, "ARCHIVO", tmp_path / "registros.csv")  # las notas van a una carpeta temporal
    at = AppTest.from_file(APP, default_timeout=90)
    at.secrets["fotos_tienda"] = False
    at.secrets["clave_validar"] = "clave-de-prueba"
    at.session_state["modo_precios"] = True
    at.session_state["quien_precios"] = "Johana"
    at.run()
    # Una perfumera propone un artículo nuevo
    assert at.button(key="av_quien_precios_precios_Johana")  # ya elegida: su dibujo y 🔄 Cambiar de usuario
    assert not any(b.key == "herr_proponer" for b in at.button)  # se sacó del menú (5/12/2026)
    # Escanea un código nuevo: vale para ese cartel y va a Omar como borrador
    escanear(at, "7790000000003")
    it = at.session_state["tanda"][-1]["id"]
    at.text_input(key=f"n_{it}").input("Crema prueba")
    at.number_input(key=f"pc_{it}").set_value(20)
    at.number_input(key=f"pr_{it}").set_value(5000.0)
    at.button[[b.label for b in at.button].index("💾 Usar en este cartel y mandar a Omar")].click().run()
    assert not at.exception, at.exception
    assert registro.leer_borradores()["estado"].tolist() == ["borrador"]
    # Todavía no cuenta para los carteles de los demás
    at.button(key="vaciar_tanda").click().run()
    escanear(at, "7790000000003")
    assert at.session_state["tanda"][-1]["oferta"] is None
    # Deja una nota
    herramienta(at, "notas")
    assert any("Lo manda **Johana Gallo · Perfumería**" in c.value for c in at.caption)  # ya queda elegida
    at.text_area(key="nota_precios_0").input("Agregar precio por unidad").run()
    at.button(key="enviar_nota_precios").click().run()
    assert registro.leer_notas()["usuario"].tolist() == ["Johana Gallo (Perfumería) (Precios)"]
    # Omar entra con su clave y aprueba, ahora desde su pestaña ✅ Validar de Trazabilidad (pedido de Edu, 2/12/2026)
    abrir(at, "modo_trazabilidad").run()
    next(p for p in at.pills if (p.key or "").startswith("usuario_") and any(o.endswith("Omar G.") for o in p.options)).set_value("Omar").run()
    at.text_input(key="clave_validar_txt").input("clave-de-prueba")
    at.button[[b.label for b in at.button].index("Entrar")].click().run()
    assert at.session_state["validar_ok"]
    id_ = registro.leer_borradores()["id"][0]
    at.button(key=f"aprobar_{id_}").click().run()
    assert not at.exception and registro.leer_borradores()["estado"].tolist() == ["aprobado"]
    # Ahora el código sale con el precio validado
    abrir(at, "modo_precios").run()
    elegir_quien(at)
    herramienta(at, "escanear")
    at.button(key="ir_lista_menu").click().run()  # el lector está en el menú; la lista, con su botón (5/12)
    at.button(key="vaciar_tanda").click().run()
    escanear(at, "7790000000003")
    o = at.session_state["tanda"][-1]["oferta"]
    assert o.producto == "CREMA PRUEBA" and o.precio == 5000 and o.descuento == 0.2
    # Marca la nota como resuelta
    id_nota = registro.leer_notas()["id"][0]
    at.button(key=f"resuelta_{id_nota}").click().run()
    assert registro.leer_notas().empty


def test_validar_sin_clave_configurada():
    at = AppTest.from_file(APP, default_timeout=90)
    at.secrets["fotos_tienda"] = False
    at.session_state["modo_trazabilidad"] = True
    at.session_state["usuario"] = "Omar"
    at.run()
    assert not at.exception and any("clave_app" in i.value for i in at.info)


def test_validar_con_la_clave_de_la_app():
    at = AppTest.from_file(APP, default_timeout=90)
    at.secrets["fotos_tienda"] = False
    at.secrets["clave_app"] = "clave-general"
    at.session_state["entro"] = True
    at.session_state["modo_trazabilidad"] = True
    at.session_state["usuario"] = "Omar"
    at.run()
    assert not any(b.key == "herr_validar" for b in at.button)  # ya no está en Gestión de Precios
    at.text_input(key="clave_validar_txt").input("clave-general")
    at.button[[b.label for b in at.button].index("Entrar")].click().run()
    assert not at.exception and at.session_state["validar_ok"]


def test_ofertas_del_mes_de_sucursales():
    """Excel de diciembre de comercial (Edu, 1/12): vigencia de la fila 1, rubros y códigos exactos."""
    from datetime import date
    from lector import ofertas

    # El Excel trae dos tandas, una debajo de otra, cada una con su vigencia (Edu, 14/12/2026).
    todas = ofertas.leer_mes(hoy=date(2026, 12, 16))
    assert {(o.desde, o.hasta) for o in todas} == {(date(2026, 12, 1), date(2026, 12, 14)),
                                                    (date(2026, 12, 15), date(2027, 1, 3))}
    assert all(o.vigencia(date(2026, 12, 14)) == "vigente" for o in todas if o.hasta == date(2026, 12, 14))
    assert not any(o.vigencia(date(2026, 12, 15)) == "vigente" for o in todas if o.hasta == date(2026, 12, 14))
    lista = [o for o in todas if o.hasta == date(2027, 1, 3)]  # la 2da tanda
    assert lista and all(o.vigencia(date(2027, 1, 4)) == "vencida" for o in lista)
    nutrilon = ofertas.por_codigo(lista, "7795323002444")[0]
    assert nutrilon.hasta == date(2027, 1, 3)
    assert nutrilon.descuento == 0.5 and nutrilon.rubro == "Alimentos -Nutricion" and nutrilon.precio == 59759  # regular de Zafiro (29/12/2026)
    assert carteles.cartel_de(nutrilon).formato == "B"  # los 50 % ya no van como 2x1 (Omar, 1/12)
    # Los códigos escritos entre paréntesis en el nombre salen como ofertas, cada una con su código.
    assert ofertas.por_codigo(lista, "7791293049519")[0].producto == "REXONA MUJER DEO AERX150ML"
    assert not any("confirmar" in o.nota for o in lista)  # Omar corroboró los 4 que no cerraban (1/12)
    assert "confirmar" not in ofertas.por_codigo(lista, "7791293049519")[0].nota  # Rexona mujer: corregido por Omar
    assert "confirmar" not in ofertas.por_codigo(lista, "7791293012063")[0].nota  # Dove mujer al 40 %, corregido
    # Huggies corregidos por Omar (1/12): van al 50 %, sin el aviso de confirmar.
    assert "confirmar" not in ofertas.por_codigo(lista, "7794626011023")[0].nota
    ena = [o for o in lista if o.producto == "ENA"][0]
    assert ena.codigo == "" and ena.descuento == 0.3 and "Todas las referencias" in ena.nota


def test_buscar_oferta_prefiere_la_vigente():
    from datetime import date
    vieja = Oferta("", "X", "", "7790000000001", "", "", 0.2, 1000, date(2026, 11, 1), date(2026, 11, 30), "")
    nueva = Oferta("", "X", "", "7790000000001", "", "", 0.4, 1000, date(2026, 12, 1), date(2026, 12, 13), "")
    assert carteles.buscar_oferta("7790000000001", [vieja], [nueva], hoy=date(2026, 12, 2)) is nueva
    assert carteles.buscar_oferta("7790000000001", [vieja], [], hoy=date(2026, 12, 2)) is vieja  # avisa vencida


def test_ofertas_del_mes_avisa_si_el_porcentaje_y_el_precio_no_cierran(tmp_path):
    from datetime import date
    from openpyxl import Workbook
    from lector import ofertas

    wb = Workbook()
    ws = wb.active
    ws.append(["OFERTAS (vigencia 01-12 al 13-12)"])
    ws.append(["Id", "Descripción", "Cod. Barra", "Proveedor", "PVP", "OFERTA", "PVP oferta"])
    ws.append([1, "PRUEBA X 1", "7790000000001", "LAB", 1000, 0.5, 600])
    wb.save(tmp_path / "mes.xlsx")
    o = ofertas.leer_mes(tmp_path / "mes.xlsx", hoy=date(2026, 12, 1))[0]
    assert "confirmar" in o.nota and o.hasta == date(2026, 12, 13)


def test_descuentos_comerciales_otc_dos_archivos():
    from lector import ofertas

    lista = ofertas.leer_mes(hoy=date(2026, 12, 16))
    con, sin = carteles.carteles_del_mes(lista, date(2026, 12, 16))
    pend: list = []
    con, sin = carteles.carteles_del_mes(lista, date(2026, 12, 16), pendientes=pend)
    # Manual de Comercial: las 21 de solo % (sin precio regular) no se imprimen: quedan en la lista de pendientes
    assert len(con) == 283 and len(sin) == 0 and len(pend) == 21
    assert all(c.oferta and c.descuento for c in con) and all(c.oferta is None for c in pend)
    assert carteles.carteles_del_mes(lista, date(2027, 1, 4)) == ([], [])  # vencidas: nada
    solo, _ = carteles.carteles_del_mes(lista, date(2026, 12, 16), ["Jabones"])
    assert solo and len(solo) < 10
    # Por grupo (Omar, 1/12): marca, proveedor, % y búsqueda por nombre.
    huggies, _ = carteles.carteles_del_mes(lista, date(2026, 12, 16), criterio="Marca", grupos=["HUGGIES"])
    assert len(huggies) > 30 and all("HUG" in c.nombre for c in huggies)
    assert carteles.marca_del_mes(ofertas.por_codigo(lista, "7790250040897")[0]) == "BABYSEC"  # "PL BABYSEC..."
    mitad, _ = carteles.carteles_del_mes(lista, date(2026, 12, 16), criterio="% de descuento", grupos=["50%"])
    assert mitad and all(c.descuento == 0.5 for c in mitad)
    nutrilon, _ = carteles.carteles_del_mes(lista, date(2026, 12, 16), buscar="nutrilon")
    assert nutrilon and all("NUTRILON" in c.nombre for c in nutrilon)


def test_descuentos_comerciales_otc_en_gestion_de_precios(monkeypatch):
    import seccion_precios
    monkeypatch.setattr(seccion_precios, "hoy", lambda: date(2026, 12, 16))
    at = AppTest.from_file(APP, default_timeout=90)
    at.secrets["fotos_tienda"] = False
    at.session_state["modo_precios"] = True
    at.session_state["quien_precios"] = "Johana"
    at.run()
    assert not at.exception
    assert any("Ofertas Perfu/Salón" in b.label for b in at.button)
    herramienta(at, "mes")
    assert any("Ofertas Perfu/Salón" in m.value for m in at.markdown)


def test_imprimir_por_marca_desde_gestion_de_precios(monkeypatch):
    import seccion_precios
    monkeypatch.setattr(seccion_precios, "hoy", lambda: __import__("datetime").date(2026, 12, 16))  # 2da tanda de diciembre (15-12 al 03-01)
    at = AppTest.from_file(APP, default_timeout=90)
    at.secrets["fotos_tienda"] = False
    at.session_state["modo_precios"] = True
    at.session_state["quien_precios"] = "Johana"
    at.run()
    herramienta(at, "mes")
    # "Ver por" rubro, marca, proveedor y descuento; la sección "Filtrar e imprimir todo junto" se sacó (5/12/2026)
    assert not any(" Por " in e.label for e in at.expander)
    at.session_state["mes_elegir_por"] = "Marca"
    at.run()
    assert any(e.label.startswith("NUTRILON (") for e in at.expander)
    from seccion_precios import hoy

    lista = [o for o in ofertas.leer_mes() if o.rubro]
    assert len(carteles.carteles_del_mes(lista, hoy(), filtros={"Marca": ["NUTRILON"]})[0]) == 6
    # Edu, 19/12/2026: se sacó "Buscar por nombre" de las ofertas
    assert not [t for t in at.text_input if t.key == "mes_buscar"]


def test_precios_tipo_autogestion_una_pantalla_por_vez():
    at = AppTest.from_file(APP, default_timeout=90)
    at.secrets["fotos_tienda"] = False
    at.run()
    abrir(at, "modo_precios").run()
    elegir_quien(at)
    assert any("¿Qué querés hacer?" in m.value for m in at.markdown) and hay_pistola(at)  # lector en el menú (5/12)
    escanear(at, "7798140257998")
    assert any(b.key == "herr_mes" for b in at.button)  # escanear desde el menú no cambia de pantalla (14/12)
    herramienta(at, "mes")
    assert not any(b.key == "herr_mes" for b in at.button)  # solo se ve la pantalla elegida
    at.button(key="volver_precios").click().run()
    assert "1 cartel(es)" in at.button(key="ir_lista_menu").label
    herramienta(at, "notas")
    assert at.button(key="ir_a_lista")  # desde otra pantalla se vuelve a la lista con un toque
    at.button(key="ir_a_lista").click().run()
    assert hay_pistola(at) and not at.exception


def test_nombre_en_un_solo_renglon():
    # Pedido de Omar (4/12/2026): la descripción entra en una línea; si es larga, la letra se achica.
    assert carteles.tamano_nombre("IBUPIRAC") == 11
    assert 7 <= carteles.tamano_nombre("GENIOL PLUS RAP ACC CAPS.BL. X 12") < 11
    c = carteles.Cartel("GENIOL PLUS RAP ACC CAPS.BL. X 12", "7796285289362", "A", None, None, regular=7320.10)
    xml = texto_del_docx(carteles.generar([c]))
    assert f'w:val="{int(carteles.tamano_nombre(c.nombre) * 2)}"' in xml and ">7796285289362<" in xml


def test_tabla_en_pdf_e_impresion():
    import pandas as pd

    import exportar
    df = pd.DataFrame({"Guardado el": ["04/12/2026 10:00"], "Producto": ["IBUPIRAC <400>"], "Lote": [None]})
    assert exportar.tabla_pdf(df, "Listado").startswith(b"%PDF")
    pagina = exportar.tabla_html(df, "Listado")
    assert "A4 landscape" in pagina and "IBUPIRAC &lt;400&gt;" in pagina and ">None<" not in pagina


def test_elegir_uno_por_uno_por_rubro_marca_y_descuento(monkeypatch):
    """Omar, 5/12/2026: cada grupo se despliega con sus artículos y se tildan los que se imprimen."""
    from datetime import date as _date
    from pathlib import Path

    from streamlit.testing.v1 import AppTest

    import seccion_precios
    monkeypatch.setattr(seccion_precios, "hoy", lambda: _date(2026, 12, 16))
    at = AppTest.from_file(str(Path(__file__).resolve().parent.parent / "app.py"), default_timeout=120)
    at.secrets["fotos_tienda"] = False
    at.session_state["modo_precios"] = True
    at.session_state["quien_precios"] = "Johana"
    at.run()
    assert not any(b.key == "herr_linea" for b in at.button)  # "Ofertas por línea" se sacó (5/12)
    at.button(key="herr_mes").click().run()
    assert not at.exception
    abrir_grupo(at, "mes")
    tildes = [c for c in at.checkbox if c.key.startswith("mes_el_") and not c.key.endswith("_todos")]
    assert len(tildes) > 10
    tildes[0].check().run()
    tildes = [c for c in at.checkbox if c.key.startswith("mes_el_") and not c.key.endswith("_todos")]
    tildes[1].check().run()
    assert at.button(key="mes_imprimir_elegidos").label == "Imprimir tildados (2): Térmica"
    at.button(key="mes_imprimir_elegidos").click().run()
    assert not at.exception
    at.button(key="mes_destildar").click().run()
    assert not any(b.key == "mes_imprimir_elegidos" for b in at.button)
    # Por marca y por descuento, igual.
    for criterio in ("Marca", "% de descuento"):
        at.session_state["mes_elegir_por"] = criterio
        at.run()
        assert not at.exception
        abrir_grupo(at, "mes")
        assert [c for c in at.checkbox if c.key.startswith("mes_el_") and criterio[:6] in c.key]


def test_lapiz_solo_en_los_que_no_tienen_precio(monkeypatch):
    """Omar, 5/12/2026: ✏️ Cargar o editar precio solo donde no hay precio cargado (en Perfu/Salón todos lo traen)."""
    from datetime import date as _date

    import seccion_precios
    monkeypatch.setattr(seccion_precios, "hoy", lambda: _date(2026, 12, 16))
    seccion_precios._aprobados_cache.clear()
    at = AppTest.from_file(APP, default_timeout=120)
    at.secrets["fotos_tienda"] = False
    at.session_state["modo_precios"] = True
    at.session_state["quien_precios"] = "Johana"
    at.run()
    at.button(key="herr_mes").click().run()
    claves = [e.key for e in at.expander if (e.key or "").startswith("mes_grupo_")]
    for k in claves[:4]:
        at.session_state[k] = True
    at.run()
    assert not at.exception
    con_precio = [c for c in at.checkbox if (c.key or "").startswith("mes_el_") and "PRECIO REGULAR" in c.label]
    assert con_precio and not any((b.key or "").startswith("mes_lapiz_") for b in at.button)


def test_codigo_nuevo_trae_datos_y_se_guarda(monkeypatch):
    """Omar, 5/12/2026: código que no está en las listas → datos de la app/web y solo se carga el precio."""
    from lector import ficha_codigo, registro
    import seccion_precios
    monkeypatch.setattr(ficha_codigo, "_vtex_por_codigo", lambda base, c: {
        "productName": "Crema Prueba Web 50 g", "brand": "Marca Web",
        "items": [{"ean": c, "images": [{"imageUrl": "https://x/y.jpg"}]}]} if "farmacity" in base else None)
    seccion_precios._ficha_cache.clear()
    at = AppTest.from_file(APP, default_timeout=90)
    at.secrets["fotos_tienda"] = True
    at.session_state["modo_precios"] = True
    at.session_state["quien_precios"] = "Johana"
    at.run()
    escanear(at, "7790000000997")
    it = at.session_state["tanda"][-1]["id"]
    assert any("Crema Prueba Web" in m.value and "Farmacity" in m.value for m in at.markdown)
    assert at.text_input(key=f"n_{it}").value == "CREMA PRUEBA WEB 50 G"
    assert at.text_input(key=f"l_{it}").value == "Marca Web"
    at.number_input(key=f"pr_{it}").set_value(4321.0)
    at.number_input(key=f"pc_{it}").set_value(20)
    at.button[[b.label for b in at.button].index("💾 Usar en este cartel y mandar a Omar")].click().run()
    assert not at.exception
    filas = registro.leer_borradores()  # un solo uso: va como borrador a Omar, no queda en uso para todos
    assert filas["estado"].tolist() == [registro.BORRADOR] and filas["precio"].tolist() == ["4321.00"]
    assert at.session_state["tanda"][-1]["oferta"].producto == "CREMA PRUEBA WEB 50 G"
    assert not seccion_precios.aprobados()


def test_precio_regular_sin_tachar_y_como_sin_mi_esquina():
    """Manual de Comercial (31/12/2026, gana sobre la regla del 5/12): el regular va como "SIN MI ESQUINA: $X", sin tachar."""
    from datetime import date
    from lector.carteles import Cartel, html, pdf
    c = Cartel("AXE DEO", "7791293000000", "B", date(2026, 12, 15), date(2027, 1, 3), regular=6850, oferta=5480, descuento=0.2)
    h = html([c])
    assert "SIN MI ESQUINA: $6.850,00" in h and "line-through" not in h and "strike" not in h
    assert "(DESDE EL 15-12 AL 03-01)" in h and "-20%" not in h and "DTO" not in h and c.saliente() == "-20%"  # el saliente ya está preimpreso and "PRECIO REGULAR" not in h
    assert pdf([c])[:4] == b"%PDF"


def test_porcentajes_de_mayor_a_menor():
    """Omar, 5/12/2026: en "Ver por descuento" los % van siempre de mayor a menor, "Sin %" al final."""
    import seccion_precios
    assert seccion_precios._ordenar_grupos("% de descuento", {"15%", "50%", "Sin %", "5%"}) == ["50%", "15%", "5%", "Sin %"]
    assert [f for f, _ in seccion_precios.FILTROS_MES] == ["Rubro (leches, pañales, capilares…)", "Marca", "% de descuento"]


def test_ver_por_2x1_en_lugar_de_toda_la_linea(monkeypatch):
    """Omar, 5/12/2026: en "Ver por" se sacó "📦 Toda la línea" y va "2️⃣ 2x1"; los 2x1 no están en los otros grupos."""
    import seccion_precios
    monkeypatch.setattr(seccion_precios, "hoy", lambda: __import__("datetime").date(2026, 12, 16))  # 2da tanda de diciembre (15-12 al 03-01)
    at = AppTest.from_file(APP, default_timeout=90)
    at.secrets["fotos_tienda"] = False
    at.session_state["modo_precios"] = True
    at.session_state["quien_precios"] = "Johana"
    at.run()
    herramienta(at, "mes")
    textos = " ".join(getattr(o, "content", str(o)) for b in at.get("button_group") for o in b.proto.options)
    assert "2x1" in textos and "Toda la l" not in textos
    at.session_state["mes_elegir_por"] = "Marca"
    at.run()
    for e in [e for e in at.expander if (e.key or "").startswith("mes_grupo_") and e.label.startswith(("COLGATE", "ELMEX"))]:
        at.session_state[e.key] = True
    at.run()
    assert not any("2X1" in c.label for c in at.checkbox)
    at.session_state["mes_elegir_por"] = "2x1"
    at.run()
    grupos = [e for e in at.expander if (e.key or "").startswith("mes_grupo_")]
    for e in grupos:
        at.session_state[e.key] = True
    at.run()
    assert not at.exception and any("2X1" in c.label for c in at.checkbox)


def test_boton_2x1_y_no_en_los_otros(monkeypatch):
    """Omar, 5/12/2026: botón 2x1 con todos los 2x1 juntos; esos no aparecen en Perfu/Salón ni en proveedores."""
    import seccion_precios
    monkeypatch.setattr(seccion_precios, "hoy", lambda: __import__("datetime").date(2026, 12, 16))  # 2da tanda de diciembre (15-12 al 03-01)
    at = AppTest.from_file(APP, default_timeout=90)
    at.secrets["fotos_tienda"] = False
    at.session_state["modo_precios"] = True
    at.session_state["quien_precios"] = "Johana"
    at.run()
    herramienta(at, "dosx1")
    assert not at.exception
    grupos = [e for e in at.expander if (e.key or "").startswith("dosx1_grupo_")]
    assert grupos
    for e in grupos:
        at.session_state[e.key] = True
    at.run()
    nombres = " ".join(c.label for c in at.checkbox)
    assert "2X1" in nombres
    herramienta(at, "mes")
    at.session_state["mes_elegir_por"] = "Marca"
    at.run()
    for e in [e for e in at.expander if (e.key or "").startswith("mes_grupo_") and e.label.startswith(("COLGATE", "ELMEX"))]:
        at.session_state[e.key] = True
    at.run()
    assert not any("2X1" in c.label for c in at.checkbox)


def test_2x1_lleva_2_x_precio_c_u_segun_el_manual():
    """Manual de Comercial (31/12/2026): "SIN MI ESQUINA: $ regular de una unidad" y "LLEVA 2 X $ mitad c/u", con centavos."""
    from datetime import date
    from lector.carteles import Cartel, html
    c = Cartel("GENIOL PLUS", "7796285289362", "A", date(2026, 12, 15), date(2027, 1, 3), regular=7320.10)
    h = html([c])
    assert "LLEVA 2 X " in h and ">3.660<" in h and ">05<" in h and " c/u" in h
    assert "SIN MI ESQUINA: $7.320,10" in h and "PAGÁS" not in h and ">2x1<" not in h and c.saliente() == "2x1"


def test_grupos_uno_abierto_por_vez(monkeypatch):
    """Omar, 5/12/2026: al abrir un grupo se cierra el anterior de la misma lista; lo tildado no se toca."""
    import seccion_precios
    estado = {"mes_grupo_0_Rubr_A": True, "mes_grupo_0_Rubr_B": True, "prov_grupo_0_X": True,
              "mes_tildados_0_Rubr": {"x"}}
    monkeypatch.setattr(seccion_precios.st, "session_state", estado)
    seccion_precios._uno_por_vez("mes_grupo_0_Rubr_B", "mes_grupo_0_Rubr_")
    assert estado["mes_grupo_0_Rubr_A"] is False and estado["mes_grupo_0_Rubr_B"] is True
    assert estado["prov_grupo_0_X"] is True and estado["mes_tildados_0_Rubr"] == {"x"}


def test_vigencia_al_pie_solo_en_salon_y_sin_el_13_12():
    from datetime import date

    from lector.carteles import Cartel

    base = dict(nombre="X", linea2="1", formato="B", regular=100.0, oferta=50.0, descuento=0.5)
    assert Cartel(desde=date(2026, 12, 9), hasta=date(2027, 1, 7), **base).vigencia() == "Oferta válida hasta el 07/01/2027"
    assert Cartel(desde=None, hasta=date(2026, 12, 13), **base).vigencia() == ""  # se puede extender
    assert Cartel(desde=None, hasta=date(2030, 12, 31), **base).vigencia() == ""
    assert Cartel(desde=None, hasta=date(2027, 1, 7), proveedor=True, **base).vigencia() == ""
    assert carteles.plata(2283.225) == "$2.283,23"


def test_enemol_sin_oferta_trae_el_precio_de_zafiro_en_el_escaner():
    """Edu, 11/12/2026: un código que no está en las ofertas pero sí en Zafiro viene con el precio regular cargado."""
    at = AppTest.from_file(APP, default_timeout=90)
    at.secrets["fotos_tienda"] = False
    at.run()
    abrir(at, "modo_precios").run()
    elegir_quien(at)
    escanear(at, "7792183201345")
    assert not at.exception
    # 14/12/2026: sin oferta pero en Zafiro, entra solo como cartel de precio regular, listo para imprimir.
    ultimo = at.session_state["tanda"][-1]
    # (Enemol está en el vademécum de Vale Salud: entra como oferta con su %; ver el test de Vale Salud)
    assert ultimo["oferta"].origen in ("precio", "vale_salud") and abs(ultimo["oferta"].precio - 18202.24) < 0.01
    assert any("1 cartel(es) listo(s)" in m.value for m in at.markdown)


def test_asistente_muestra_precio_zafiro_y_vale_salud():
    at = AppTest.from_file(APP, default_timeout=90)
    at.secrets["fotos_tienda"] = False
    at.run()
    at.text_input(key="consulta_txt").input("7792183201345")
    at.button(key="btn_buscar").click().run()
    assert not at.exception
    textos = " ".join(m.value for m in at.markdown)
    assert "Precio Zafiro: \\$ 18.202" in textos
    assert "Con Vale Salud 20 %: \\$ 14.562" in textos


def test_asistente_busca_por_nombre_en_la_lista_de_zafiro():
    at = AppTest.from_file(APP, default_timeout=90)
    at.secrets["fotos_tienda"] = False
    at.run()
    at.text_input(key="consulta_txt").input("clob-x")
    at.button(key="btn_buscar").click().run()
    assert not at.exception
    textos = " ".join(m.value for m in at.markdown)
    assert "Lista de Zafiro" in textos and "CLOB-X SHAMPOO" in textos and "38.514" in textos


def test_enemol_sin_carteles_amarillo_ni_celeste_y_con_el_precio_una_sola_vez():
    at = AppTest.from_file(APP, default_timeout=90)
    at.secrets["fotos_tienda"] = False
    at.run()
    at.text_input(key="consulta_txt").input("7792183201345")
    at.button(key="btn_buscar").click().run()
    assert not at.exception
    textos = " ".join(m.value for m in at.markdown) + " ".join(m.value for m in at.info)
    assert "no está en las ofertas" not in textos
    assert "Lo que hay cargado de este producto" not in textos
    assert textos.count("Precio Zafiro") == 1
    assert "Código 7792183201345" not in textos
    assert "7792183201345" in textos  # adentro de la Ficha del producto


def test_zafiro_ficha_trae_nombre_laboratorio_y_precio():
    from lector import zafiro
    z = zafiro.ficha("7792183201345")
    assert z["producto"] == "ENEMOL" and z["laboratorio"] == "Gador" and z["precio"] == 18202.24
    assert zafiro.ficha("0000000000000") is None


def test_producto_de_laboratorio_con_descuento_muestra_el_beneficio_y_sin_descuento_no():
    def buscar(q):
        at = AppTest.from_file(APP, default_timeout=90)
        at.secrets["fotos_tienda"] = False
        at.run()
        at.text_input(key="consulta_txt").input(q)
        at.button(key="btn_buscar").click().run()
        assert not at.exception
        return " ".join(x.value for x in at.success)
    assert "Descuento Andrómaco" in buscar("7793742007590")
    assert "Descuento" not in buscar("7792183201345")


def test_oferta_en_el_asistente_va_con_porcentaje_paga_antes_y_vigencia_al_ultimo():
    at = AppTest.from_file(APP, default_timeout=90)
    at.secrets["fotos_tienda"] = False
    at.run()
    at.text_input(key="consulta_txt").input("7795304866898")
    at.button(key="btn_buscar").click().run()
    assert not at.exception
    t = next(m.value for m in at.markdown if m.value.startswith("**BUSCAPINA FEM**") and "####" in m.value)
    assert t.index("de descuento") < t.index("Paga") < t.index("~~") < t.index("Oferta válida hasta")
    assert t.strip().splitlines()[-1].startswith("📅")
    assert "Precio Zafiro" not in t and "Código" not in t


def test_codigo_equivalente_en_zafiro_trae_el_mismo_precio():
    from lector import zafiro
    # Aveno limpieza gel 250 g: la lista de comercial usa un código y Zafiro otro (Edu, 11/12/2026).
    assert zafiro.precio("7793742005459") == zafiro.precio("7793742004346") == 42752.16


def test_agregar_articulo_a_mano_y_verlo_en_el_asistente(monkeypatch):
    import seccion_precios
    monkeypatch.setattr(seccion_precios, "_es_omar", lambda: False)
    at = AppTest.from_file(APP, default_timeout=90)
    at.secrets["fotos_tienda"] = False
    at.run()
    at.text_input(key="consulta_txt").input("7798032938158")
    at.button(key="btn_buscar").click().run()
    assert not at.exception
    at.text_input(key="ag_nom_asistente").input("Fabogesic Ibuprofeno 600 mg")
    at.text_input(key="ag_pre_asistente").input("blister x 10")
    at.number_input(key="ag_pr_asistente").set_value(1118.72)
    at.number_input(key="ag_pc_asistente").set_value(10)
    at.text_input(key="ag_uni_asistente").input("148336")
    next(b for b in at.button if "Guardar artículo" in b.label).click().run()
    assert not at.exception
    assert any("guardado" in x.value for x in at.success)
    at.text_input(key="consulta_txt").input("7798032938158")
    at.button(key="btn_buscar").click().run()
    textos = " ".join(m.value for m in at.markdown)
    assert "FABOGESIC IBUPROFENO 600 MG" in textos and "Cargado a mano" in textos and "1.118,72" in textos
    assert "de descuento" in textos and "1.006,85" in textos and "Sin vencimiento" in textos
    # Sin fecha de inicio no se imprime (manual de Comercial): se avisa, no se inventa
    assert not any("Imprimir con térmica" in str(getattr(b, "label", "")) for b in at.button)
    assert any("No se imprime" in c.value for c in at.caption)
    assert "IBUPROFENO 600MG X 10 GENERICO" not in textos  # la fila de Zafiro unida no se repite
    assert "0000148336" in textos  # el ID (código interno de Zafiro) va en la Ficha


def test_zafiro_acepta_el_codigo_interno_con_o_sin_ceros():
    from lector import zafiro
    assert zafiro.precio("148336") == zafiro.precio("0000148336") == 1118.72
    assert zafiro.ficha("148336")["producto"] == "IBUPROFENO 600MG X 10 GENERICO"


def test_cartel_sin_vencimiento_no_lleva_oferta_valida_hasta():
    o = carteles.oferta_de_borrador({"id": "x", "producto": "FABOGESIC IBUPROFENO 600 MG", "presentacion": "blister x 10",
                                     "codigo": "7798032938158", "oferta": "Descuento", "descuento": "0.10",
                                     "precio": "1118.72", "desde": "11/12/2026", "hasta": "", "estado": "temporal"})
    c = carteles.cartel_de(o)
    assert c.vigencia() == "" and "válida" not in carteles.html([c])


def test_producto_solo_de_zafiro_sale_con_ficha_codigo_e_id_adentro():
    at = AppTest.from_file(APP, default_timeout=90)
    at.secrets["fotos_tienda"] = False
    at.run()
    at.text_input(key="consulta_txt").input("quidex")
    at.button(key="btn_buscar").click().run()
    assert not at.exception
    textos = " ".join(m.value for m in at.markdown)
    assert "💊 **QUIDEX gts.oft.x 5 ml**" in textos and "Precio Zafiro" in textos
    assert "0000018553" in [c.value for c in at.code] and "ID (Zafiro):" in textos and "30/11/2026" in textos  # el ID va en un recuadro para copiar (31/12)


def test_editar_nombre_presentacion_e_id_de_un_articulo_a_mano(monkeypatch):
    import seccion_precios
    monkeypatch.setattr(seccion_precios, "_es_omar", lambda: False)
    at = AppTest.from_file(APP, default_timeout=90)
    at.secrets["fotos_tienda"] = False
    at.run()
    at.text_input(key="consulta_txt").input("7798032938158")
    at.button(key="btn_buscar").click().run()
    at.text_input(key="ag_nom_asistente").input("Fabogesic Ibuprofeno 600 mg")
    at.number_input(key="ag_pr_asistente").set_value(1118.72)
    at.number_input(key="ag_pc_asistente").set_value(10)
    next(b for b in at.button if "Guardar artículo" in b.label).click().run()
    at.text_input(key="consulta_txt").input("7798032938158")
    at.button(key="btn_buscar").click().run()
    assert "borrador-" not in " ".join(m.value for m in at.markdown)  # el ID interno del borrador no se muestra
    k = "imp_ofertas_7798032938158"
    at.session_state["persona_activa"] = "Silvia"  # ya eligió su avatar al entrar: no se pregunta
    at.run()
    at.text_input(key=f"lab_pop_nom_{k}").input("FABOGESIC IBUPROFENO 600 MG X10 GEN.")
    at.text_input(key=f"lab_pop_id_{k}").input("148336").run()
    next(b for b in at.button if "Guardar precio" in b.label).click().run()
    assert not at.exception
    at.text_input(key="consulta_txt").input("7798032938158")
    at.button(key="btn_buscar").click().run()
    textos = " ".join(m.value for m in at.markdown)
    assert "X10 GEN." in textos and "0000148336" in textos and "borrador-" not in textos


def test_producto_sin_oferta_del_asistente_se_puede_imprimir_con_el_precio_de_zafiro():
    at = AppTest.from_file(APP, default_timeout=90)
    at.secrets["fotos_tienda"] = False
    at.run()
    for q in ("quidex", "7792183201345"):  # solo Zafiro / vademécum con precio de Zafiro
        at.text_input(key="consulta_txt").input(q)
        at.button(key="btn_buscar").click().run()
        assert not at.exception
        # Manual de Comercial: el precio regular no se imprime desde la app (sale de Zafiro); solo la hoja de isla
        assert not any("Imprimir con térmica" in b.label for b in at.button), q
        # quidex: solo precio de Zafiro (hoja de isla); el vademécum trae descuento sin fechas: no se imprime, no se inventa
        assert any("Hoja de isla" in b.label for b in at.button) or any("No se imprime" in c.value for c in at.caption), q
    c = carteles.cartel_de(carteles.Oferta(id="", producto="QUIDEX", presentacion="gts.oft.x 5 ml", codigo="7795368054149",
                                           laboratorio="Poen", oferta="Precio", descuento=None, precio=17037.0, desde=None, hasta=None,
                                           nota="", origen="precio"))
    assert c.formato == "P" and "Ningún" not in carteles.html_isla([c]) and ">17.037<" in carteles.html_isla([c])
    assert "Zafiro" in carteles.html([c]) and "17.037" not in carteles.html([c])  # la térmica no lo imprime: sale de Zafiro


def test_ibuprofeno_600_gen_o_generico_sale_primero_el_generico(monkeypatch):
    import seccion_precios
    monkeypatch.setattr(seccion_precios, "_es_omar", lambda: False)
    for q in ("ibuprofeno 600 gen", "ibuprofeno 600 generico"):
        at = AppTest.from_file(APP, default_timeout=90)
        at.secrets["fotos_tienda"] = False
        at.run()
        at.text_input(key="consulta_txt").input(q)
        at.button(key="btn_buscar").click().run()
        assert not at.exception
        textos = [m.value for m in at.markdown]
        pos = next(i for i, t in enumerate(textos) if "IBUPROFENO 600MG X 10 GENERICO" in t)
        catalogo = [i for i, t in enumerate(textos) if "Catálogo de productos" in t]
        assert not catalogo or pos < catalogo[0], q


def test_resultado_de_zafiro_se_puede_editar_y_unir_con_otro_codigo(monkeypatch):
    import seccion_precios
    monkeypatch.setattr(seccion_precios, "_es_omar", lambda: False)
    at = AppTest.from_file(APP, default_timeout=90)
    at.secrets["fotos_tienda"] = False
    at.run()
    at.text_input(key="consulta_txt").input("ibuprofeno 600 generico")
    at.button(key="btn_buscar").click().run()
    k = "z_109"
    at.text_input(key=f"ag_cod_{k}").input("7798032938158")
    at.number_input(key=f"ag_pc_{k}").set_value(10)
    next(b for b in at.button if "Guardar artículo" in b.label).click().run()
    assert not at.exception
    at.text_input(key="consulta_txt").input("7798032938158")
    at.button(key="btn_buscar").click().run()
    textos = " ".join(m.value for m in at.markdown)
    assert "IBUPROFENO 600MG X 10 GENERICO" in textos and "de descuento" in textos and "0000148336" in textos


def test_quien_lo_carga_segun_perfil():
    from streamlit.testing.v1 import AppTest
    import seccion_precios

    def app():
        import streamlit as st
        import seccion_precios as sp
        st.session_state["perfil"] = "Farmacéuticas"
        st.session_state["persona_activa"] = "Claudia"
        o, i = sp._quienes_del_perfil()
        st.write(f"{o}|{i}")

    at = AppTest.from_function(app).run()
    txt = at.markdown[0].value
    assert "Claudia Spinatto" in txt and "Fernanda Caro" in txt and "Blanca" not in txt and txt.endswith("|0")


def test_boton_de_carteles_que_vencen_con_las_vistas_de_perfu_salon(monkeypatch):
    """Edu, 14/12/2026: botón "Vencen hoy 14/12" (la tanda anterior, guardada) con las mismas vistas que Perfu/Salón;
    se queda una semana desde que vence y sirve para tildar los retirados (sin imprimir)."""
    import datetime

    import seccion_precios
    monkeypatch.setattr(seccion_precios, "hoy", lambda: datetime.date(2026, 12, 14))
    at = AppTest.from_file(APP, default_timeout=90)
    at.secrets["fotos_tienda"] = False
    at.session_state["modo_precios"] = True
    at.session_state["quien_precios"] = "Johana"
    at.run()
    assert not at.exception
    assert "Vencen hoy 14/12" in at.button(key="herr_retiros").label
    herramienta(at, "vencen")
    assert not at.exception
    assert [o for o in at.segmented_control if o.key == "vencen_elegir_por"]
    opciones = at.segmented_control(key="vencen_elegir_por").options
    assert any("Vista general" in o for o in opciones)
    abrir_grupo(at, "vencen")
    assert not at.exception
    tildes = [c for c in at.checkbox if (c.key or "").startswith("vencen_el_") and not c.key.endswith("_todos")]
    assert tildes
    # Código fuera del nombre y vigencia debajo del precio (Edu, 14/12/2026).
    assert all("🗓️ Vigencia: del 01/12 al 14/12" in c.label for c in tildes)
    assert not at.exception
    # Pasada la semana, el botón desaparece.
    monkeypatch.setattr(seccion_precios, "hoy", lambda: datetime.date(2026, 12, 22))
    at2 = AppTest.from_file(APP, default_timeout=90)
    at2.secrets["fotos_tienda"] = False
    at2.session_state["modo_precios"] = True
    at2.session_state["quien_precios"] = "Johana"
    at2.run()
    assert not any(b.key == "herr_vencen" for b in at2.button)


def test_precios_que_suben_con_fecha_y_lista_simple(monkeypatch):
    """Edu, 14/12/2026: 📈 Precios que suben ("a partir del 15/12") con vista simple de segunda opción; y la lista
    simple también en Vencen hoy."""
    import datetime

    import seccion_precios
    from lector import carteles as car, ofertas as of
    pares = car.suben(car.tanda_anterior_ofertas(), of.leer_mes(of.ARCHIVO_MES, hoy=datetime.date(2026, 12, 15)),
                      datetime.date(2026, 12, 15))
    nombres = {n.producto for _, n in pares}
    assert len(pares) >= 14 and "DOVE MASC UV REPAIR X250G" in nombres and "SEDAL SERUM+OLEO TOQUE DE SEDA 60ML" in nombres
    assert all(n.precio_oferta > a.precio_oferta for a, n in pares)  # solo los que suben
    assert not any("TRESEMME" in x or "LYSOFORM" in x for x in nombres)  # esos bajan
    monkeypatch.setattr(seccion_precios, "hoy", lambda: datetime.date(2026, 12, 15))
    at = AppTest.from_file(APP, default_timeout=90)
    at.secrets["fotos_tienda"] = False
    at.session_state["modo_precios"] = True
    at.session_state["quien_precios"] = "Johana"
    at.run()
    assert any(b.key == "herr_cambios" for b in at.button)
    herramienta(at, "suben")
    assert not at.exception
    textos = " ".join(m.value for m in at.markdown)
    assert "A partir del 15/12" in textos and "Antes" in textos and "Ahora" in textos
    at.session_state["suben_vista"] = "simple"
    at.run()
    assert not at.exception and any("- DOVE MASC UV REPAIR" in m.value for m in at.markdown)
    # Vencen hoy: lista simple como segunda opción (la tanda que venció el 14/12).
    herramienta(at, "vencen")
    at.session_state["vencen_elegir_por"] = "lista_simple"
    at.run()
    assert not at.exception and any("- ALGABO" in m.value for m in at.markdown)


def test_boton_de_ofertas_que_rigen_desde_manana_con_imprimir(monkeypatch):
    """Edu, 14/12/2026: la tanda nueva tiene su botón (primero y con la fecha) para preparar e imprimir los carteles
    el día anterior; Vencen hoy también imprime."""
    import datetime

    import seccion_precios
    monkeypatch.setattr(seccion_precios, "hoy", lambda: datetime.date(2026, 12, 14))
    at = AppTest.from_file(APP, default_timeout=90)
    at.secrets["fotos_tienda"] = False
    at.session_state["modo_precios"] = True
    at.session_state["quien_precios"] = "Johana"
    at.run()
    assert not at.exception
    botones = [b.key for b in at.button if (b.key or "").startswith("herr_")]
    assert [b for b in botones if b in ("herr_otc", "herr_mes", "herr_prov", "herr_dosx1")] == ["herr_otc", "herr_mes", "herr_prov", "herr_dosx1"]  # orden de Edu, 18/12
    assert botones.index("herr_rigen") < botones.index("herr_agregar")
    assert "desde mañana 15/12" in at.button(key="herr_rigen").label
    herramienta(at, "rigen")
    assert not at.exception
    opciones = at.segmented_control(key="rigen_elegir_por").options
    assert any("Lista simple" in o for o in opciones) and any("Vista general" in o for o in opciones)
    abrir_grupo(at, "rigen")
    tildes = [c for c in at.checkbox if (c.key or "").startswith("rigen_el_") and not c.key.endswith("_todos")]
    assert tildes and all("Vigencia: del 15/12 al 03/01" in c.label for c in tildes)
    at.checkbox(key=tildes[0].key).check().run()
    assert not at.exception and any("rigen_imprimir_elegidos" == b.key for b in at.button)
    # Vencen hoy: también con Imprimir al tildar.
    herramienta(at, "vencen")
    abrir_grupo(at, "vencen")
    t = [c for c in at.checkbox if (c.key or "").startswith("vencen_el_") and not c.key.endswith("_todos")][0]
    at.checkbox(key=t.key).check().run()
    assert not at.exception and any("vencen_imprimir_elegidos" == b.key for b in at.button)
    # Ya empezó la tanda: el botón de "desde mañana" desaparece.
    monkeypatch.setattr(seccion_precios, "hoy", lambda: datetime.date(2026, 12, 15))
    at2 = AppTest.from_file(APP, default_timeout=90)
    at2.secrets["fotos_tienda"] = False
    at2.session_state["modo_precios"] = True
    at2.session_state["quien_precios"] = "Johana"
    at2.run()
    assert not any(b.key == "herr_rigen" for b in at2.button)


def test_menu_escaner_suma_a_la_lista_compacta():
    """Edu, 14/12/2026: escanear desde el menú no cambia de pantalla; la lista va abajo, con desplegable por artículo."""
    at = AppTest.from_file(APP, default_timeout=90)
    at.secrets["fotos_tienda"] = False
    at.run()
    abrir(at, "modo_precios").run()
    elegir_quien(at)
    pistola(at).input("7798140257998").run()
    assert not at.exception and not at.session_state["herramienta_precios"]
    assert any((e.key or "").startswith("detalle_") for e in at.expander)
    assert any("cartel(es) listo" in m.value or "sin " in m.value for m in at.markdown)
    assert "const ronda = 1;" in " ".join(str(getattr(e.proto, "srcdoc", "")) for e in at.get("iframe"))


def test_sin_oferta_con_vale_salud_va_como_oferta():
    """Edu, 15/12/2026: si Vale Salud le hace descuento (vademécum, código exacto), va como oferta con ese %."""
    import seccion_precios
    from lector import carteles as car

    seccion_precios._vale_salud.clear() if hasattr(seccion_precios._vale_salud, "clear") else None
    o = seccion_precios.oferta_sin_oferta("7791909103789", "FACTOR AE", "emuls.x 200 ml", "Casasco", 19950.17)
    assert o.descuento == 0.4 and "Vale Salud" in o.nota
    c = car.cartel_de(o)
    assert c.formato == "B" and abs(c.oferta - 19950.17 * 0.6) < 0.01
    sin = seccion_precios.oferta_sin_oferta("8720689012287", "MAMADERAS", "", "", 1000.0)
    assert sin.origen == "precio" and not sin.descuento


def test_un_solo_descuento_el_mayor():
    """Edu, 15/12/2026: con varios descuentos se muestra uno solo, el que más le conviene al cliente."""
    import seccion_precios
    from lector import carteles as car

    base = dict(id="", producto="FACTOR AE", presentacion="emuls.x 400 ml", codigo="7791909103826",
                laboratorio="Casasco", precio=32542.94, desde=None, hasta=None, nota="")
    o50 = Oferta(oferta="2x1 / 50%", descuento=0.5, **base)
    o20 = Oferta(oferta="Descuento", descuento=0.2, **base)
    assert car.buscar_oferta("7791909103826", [], [o20, o50]) is o50  # el de más %
    assert seccion_precios.con_vale_salud(o50) is o50  # 50% le conviene más que el 40% de Vale Salud
    mejor = seccion_precios.con_vale_salud(o20)  # Vale Salud 40% > 20%
    assert mejor.origen == "vale_salud" and mejor.descuento == 0.4


def test_imprimir_elegidos_va_arriba_de_los_grupos():
    """Edu, 15/12/2026: Imprimir/PDF/Destildar arriba, debajo de "Ver por", no al final de la lista."""
    import inspect

    import seccion_precios

    src = inspect.getsource(seccion_precios._elegir_uno_por_uno)
    assert src.index("zona_imprimir = st.container") < src.index("for g in grupos:") < src.index("with zona_imprimir:")


def test_oferta_por_toda_la_linea_aplica_a_los_productos_del_laboratorio(monkeypatch):
    """Edu, 15/12/2026: ENA 30% (toda la línea) también vale para ENA Lanzamiento Citrato de Magnesio (Zafiro)."""
    import seccion_precios

    monkeypatch.setattr(seccion_precios, "hoy", lambda: date(2026, 12, 16))
    o = seccion_precios.oferta_sin_oferta("7792981070389", "ENA LANZAMIENTO - CITRATO DE MAGNESIO", "caps.x 60",
                                          "LAB ENA", 17200.0)
    assert o.origen == "linea" and o.descuento == 0.3 and abs(o.paga_el_cliente() - 12040) < 0.01
    assert seccion_precios.oferta_sin_oferta("1", "X", "", "OTRO LAB", 100.0).origen in ("precio", "vale_salud")


def test_toda_la_linea_no_confunde_laboratorios_parecidos(monkeypatch):
    """Edu, 15/12/2026: ENA no se aplica a otros laboratorios con nombre parecido; gana el mayor %."""
    import seccion_precios

    monkeypatch.setattr(seccion_precios, "hoy", lambda: date(2026, 12, 16))
    assert seccion_precios.oferta_de_linea("ARENA SA") is None and seccion_precios.oferta_de_linea("") is None
    assert seccion_precios.oferta_de_linea("Lab ENA").descuento == 0.3
    # oferta propia del 20% + toda la línea ENA 30%: gana la línea; con 40% propio, gana la propia
    base = dict(id="", producto="ENA LANZAMIENTO - CITRATO DE MAGNESIO", presentacion="caps.x 60",
                codigo="7792981070389", laboratorio="LAB ENA", precio=17200.0, desde=None, hasta=None, nota="")
    assert seccion_precios.con_vale_salud(Oferta(oferta="Descuento", descuento=0.2, **base)).descuento == 0.3
    propia = Oferta(oferta="Descuento", descuento=0.4, **base)
    assert seccion_precios.con_vale_salud(propia) is propia


def test_dominguez_35_en_todos_sus_productos():
    """Edu, 15/12/2026: todo el laboratorio Domínguez tiene 35% (se valida con Zafiro)."""
    import seccion_precios

    o = seccion_precios.oferta_sin_oferta("7795327060808", "MIODOM", "comp.x 24", "Lab. Dominguez", 1000.0)
    assert o.origen == "linea" and o.descuento == 0.35 and abs(o.paga_el_cliente() - 650) < 0.01


def test_limpiar_busqueda_en_una_seccion_de_precios():
    """Edu, 15/12/2026: 🧹 Limpiar búsqueda borra lo escrito y esconde el último escaneado (sigue en la lista)."""
    at = AppTest.from_file(APP, default_timeout=90)
    at.secrets["fotos_tienda"] = False
    at.run()
    abrir(at, "modo_precios").run()
    elegir_quien(at)
    herramienta(at, "mes")
    pistola(at).input("7798140257998").run()
    assert any(b.key == "mes_limpiar_busqueda" for b in at.button)  # Limpiar justo debajo del escáner
    at.button(key="mes_limpiar_busqueda").click().run()
    assert not at.exception
    assert len(at.session_state["tanda"]) == 1  # lo escaneado sigue en la lista
    assert not any(b.key == "mes_limpiar_busqueda" for b in at.button)


def test_lista_escaner_solo_el_ultimo_abierto_y_anteriores_en_desplegable():
    """Edu, 15/12/2026: el último agregado a la vista; los anteriores minimizados en un desplegable abajo."""
    at = AppTest.from_file(APP, default_timeout=90)
    at.secrets["fotos_tienda"] = False
    at.run()
    abrir(at, "modo_precios").run()
    elegir_quien(at)
    escanear(at, "7798140257998")
    escanear(at, "7798032935096")
    at.button(key="ir_lista_menu").click().run()
    assert not at.exception
    assert [e.label for e in at.expander if (e.key or "") == "escanear_anteriores"] == ["📋 Anteriores (1)"]


def test_boton_ofertas_otc_en_gestion_de_precios(monkeypatch):
    """Edu, 17/12/2026: botón "Ofertas OTC" en el menú de Gestión de Precios, con las ofertas del Excel de comercial."""
    from datetime import date

    import seccion_precios

    at = AppTest.from_file(APP, default_timeout=90)
    at.secrets["fotos_tienda"] = False
    monkeypatch.setattr(seccion_precios, "hoy", lambda: date(2026, 12, 16))
    at.run()
    abrir(at, "modo_precios").run()
    elegir_quien(at)
    assert any(b.key == "herr_otc" for b in at.button)
    herramienta(at, "otc")
    assert not at.exception
    assert any("Ofertas OTC" in m.value for m in at.markdown)


def test_cartel_otc_lleva_otc_en_la_vigencia():
    """Edu, 17/12/2026: en los carteles de ofertas OTC, la vigencia dice "(OTC)"."""
    from lector import ofertas as of

    assert all(o.otc for o in of.leer())  # lo que sale del Excel de ofertas OTC
    otc = Oferta(id="", producto="X", presentacion="", codigo="1", laboratorio="", oferta="Descuento",
                 descuento=0.3, precio=100.0, desde=None, hasta=date(2027, 1, 7), nota="", otc=True)
    assert carteles.cartel_de(otc).vigencia() == "Oferta válida hasta el 07/01/2027 (OTC)"
    de_word = Oferta(id="", producto="X", presentacion="", codigo="1", laboratorio="", oferta="Descuento",
                     descuento=0.3, precio=100.0, desde=None, hasta=date(2027, 1, 3), nota="")
    assert "(OTC)" not in carteles.cartel_de(de_word).vigencia()


def test_orden_del_menu_de_precios(monkeypatch):
    """Edu, 18/12/2026: OTC | Perfu/Salón, Proveedores solo y centrado, 2x1 y después el resto."""
    from datetime import date

    import seccion_precios

    monkeypatch.setattr(seccion_precios, "hoy", lambda: date(2026, 12, 16))
    at = AppTest.from_file(APP, default_timeout=90)
    at.secrets["fotos_tienda"] = False
    at.run()
    abrir(at, "modo_precios").run()
    elegir_quien(at)
    claves = [b.key for b in at.button if (b.key or "").startswith("herr_")]
    assert [c for c in claves if c in ("herr_otc", "herr_mes", "herr_prov", "herr_dosx1")] == ["herr_otc", "herr_mes", "herr_prov", "herr_dosx1"]
    assert "herr_retiros" in claves and claves.index("herr_retiros") < claves.index("herr_agregar")


def test_cada_persona_ordena_sus_botones(monkeypatch, tmp_path):
    """Edu, 18/12/2026: ⚙️ Ordenar mis botones guarda el orden por persona y el menú lo respeta."""
    from datetime import date

    import seccion_precios
    from lector import registro

    monkeypatch.setattr(seccion_precios, "hoy", lambda: date(2026, 12, 16))
    guardado = {}
    monkeypatch.setattr(registro, "leer_orden", lambda u, t: guardado.get((u, t), []))
    monkeypatch.setattr(registro, "guardar_orden", lambda u, t, c: guardado.__setitem__((u, t), list(c)))
    at = AppTest.from_file(APP, default_timeout=90)
    at.secrets["fotos_tienda"] = False
    at.run()
    abrir(at, "modo_precios").run()
    elegir_quien(at)
    antes = [b.key for b in at.button if (b.key or "").startswith("herr_")]
    at.button(key="ord_baja_otc").click().run()
    assert not at.exception and guardado
    despues = [b.key for b in at.button if (b.key or "").startswith("herr_")]
    assert despues.index("herr_otc") == antes.index("herr_otc") + 1
    at.button(key="ord_siempre").click().run()
    assert [b.key for b in at.button if (b.key or "").startswith("herr_")] == antes


def test_lysoform_x360_solo_a_los_de_360(monkeypatch):
    """Edu, 18/12/2026: la oferta 'LYSOFORM X360' (30%) va solo a los Lysoform de 360 ml."""
    from datetime import date
    import seccion_precios
    monkeypatch.setattr(seccion_precios, "hoy", lambda: date(2026, 12, 17))
    o = seccion_precios.oferta_sin_oferta("7790520995285", "LYSOFORM AEROSOL ORIGINAL 360 ML", "", "SC JOHNSON", 6099.9)
    assert o.origen == "linea" and round(o.descuento, 2) == 0.30
    o = seccion_precios.oferta_sin_oferta("7790520990648", "LYSOFORM AEROSOL ORIGINAL 285 ML", "", "SC JOHNSON", 6156.81)
    assert o.origen == "precio"


def test_html_a4_varios_carteles_con_borde_de_recorte():
    """A4 (manual de Comercial): carteles de 6 x 3,2 cm de a 3 por renglón, cada uno con su borde, y el regular suelto no sale."""
    from datetime import date
    c = carteles.Cartel("IBUPROFENO 400", "7798140257998", "B", date(2026, 12, 15), date(2027, 1, 3), regular=2000.0, oferta=1200.0,
                        descuento=0.4)
    pagina = carteles.html_a4([c, c, c, c])
    assert "size: 210mm 297mm" in pagina and pagina.count("SIN MI ESQUINA: $2.000,00") == 4 and pagina.count(">-40%<") == 0 and c.saliente() == "-40%"
    regular = carteles.cartel_de_precio("Ibuprofeno 400 mg x 10", "7798140257998", 1234.5)
    assert "Zafiro" in carteles.html_a4([regular]) and "1.234" not in carteles.html_a4([regular])


def test_dermacler_50_sin_fecha_de_fin():
    """Edu, 22/12/2026: 7795334061010 (Dermacler emulsión 200 ml) tiene 50% sin fecha de fin."""
    import seccion_precios
    o = seccion_precios.oferta_sin_oferta("7795334061010", "DERMACLER EMULSION", "x 200 ml", "Monserrat", 20650.0)
    assert o.descuento == 0.5 and o.hasta is None and o.vigencia(seccion_precios.hoy()) == "vigente"


def test_buscar_por_id_con_prefijo():
    """Edu (23/12/2026): "id 46942" busca por el ID interno de Zafiro (5 cifras o menos), en el Asistente y el escáner."""
    from lector import zafiro
    for t in ("id 46942", "ID 46942", "id46942", "Id: 46942", " ID#0000046942 "):
        assert zafiro.id_escrito(t) == "0000046942"
    for t in ("46942", "ibuprofeno 600", "idebenona 30", "109"):
        assert zafiro.id_escrito(t) == t
    assert zafiro.ficha(zafiro.id_escrito("ID 46942")) is not None

    def pagina(entrada):
        at = AppTest.from_file(APP, default_timeout=90)
        at.secrets.update(clave_app="mostra", clave_omar="omar1", clave_lista_precios="precios",
                          entran_todos_los_perfiles=True)
        at.query_params["consulta-precios"] = ""
        at.run()
        pill = next(p for p in at.pills if (p.key or "").startswith("pl_precios_entrar_") and any("Johana" in o for o in p.options))
        pill.set_value(next(o for o in pill.options if "Johana" in o)).run()  # primero se inicia sesión (Edu, 24/12/2026)
        entrada(at)
        return " ".join(m.value for m in at.markdown)

    assert "ARTROSTOP" in pagina(lambda at: at.text_input(key="pistola_0").input("ID 46942").run())
    def asistente(at):
        at.text_input(key="consulta_txt").input("id 46942")
        at.button(key="btn_buscar").click().run()
    assert "ARTROSTOP" in pagina(asistente)


def test_suerox_sin_oferta_y_a_retirar(monkeypatch):
    """Edu, 24/12/2026: Suerox (todas las presentaciones) vuelve al precio regular; sus carteles van a retirar."""
    from datetime import date
    import seccion_precios
    from lector import carteles, ofertas
    monkeypatch.setattr(seccion_precios, "hoy", lambda: date(2026, 12, 24))
    word, excel = seccion_precios.listas()
    assert not [o for o in word + excel if "suerox" in o.producto.lower()]
    assert ofertas.suspendida("SUEROX | Manzana bot.x630 ml |")
    o = seccion_precios.oferta_sin_oferta("7798140257424", "SUEROX", "Manzana bot.x630 ml", "LAB GENOMMA", 3342.08)
    assert o.origen == "precio" and not o.descuento
    grupos = carteles.retirar_por_fecha(word + excel, carteles.tanda_anterior(), date(2026, 12, 24), 3)
    assert any(f == date(2026, 12, 24) and any("SUEROX" in n for n in n_) for f, n_ in grupos)


def test_cambios_de_precio_de_zafiro_con_fecha_de_carga():
    """Edu (26/12/2026): el botón de cambios de precio dice cuándo se cargaron y el período de los cambios."""
    from lector import zafiro
    c = zafiro.cargas()[0]
    assert c["carga"] == "2026-12-29" and zafiro.rotulo_carga(c) == "Cargados el 29/12 · cambios del 17/12 al 28/12"
    assert zafiro.cambios() and all(f["carga"] == "2026-12-29" for f in zafiro.cambios())
    assert [x["carga"] for x in zafiro.cargas()] == ["2026-12-29", "2026-12-26", "2026-12-17"]
    at = AppTest.from_file(APP, default_timeout=90)
    at.secrets["fotos_tienda"] = False
    at.run()
    abrir(at, "modo_precios").run()
    elegir_quien(at)
    assert any(b.key == "herr_cambios" for b in at.button)  # Edu, 30/12/2026: juntado con los que subieron y los que suben
    herramienta(at, "cambiosz")
    assert not at.exception
    assert any("Precios actualizados desde Zafiro: 29/12/2026" in m.value for m in at.markdown)
    assert any("cambió" in m.value and "antes" in m.value for m in at.markdown)  # lista de tarjetas, sin tabla ancha
    assert not at.dataframe


def test_algabo_50_solo_en_sus_rubros(monkeypatch):
    """Edu, 28/12/2026: el 50% de Algabo va por rubro (capilares, dentales, dermo masivo, jabones); el alcohol en gel
    (primeros auxilios), pañales o Vais no tienen oferta; lo dudoso queda sin oferta hasta confirmar."""
    from datetime import date
    import seccion_precios
    from lector import linea_por_rubro
    monkeypatch.setattr(seccion_precios, "hoy", lambda: date(2026, 12, 28))

    def oferta(desc, precio=3000.0):
        return seccion_precios.oferta_sin_oferta("7790000000001", desc, "", "ALGABO", precio)

    assert oferta("ALGABO SH COCO Y LECHE X400").descuento == 0.5          # capilares
    assert oferta("ALGABO enjuague bucal 500").descuento == 0.5            # dentales
    assert oferta("ALGABO enj bucal s/alcohol 250").descuento == 0.5       # no es alcohol en gel
    assert oferta("ALGABO CREMA AVENA-KARITE 200").descuento == 0.5        # dermo masivo
    assert oferta("ALGABO JAB DE TOCADOR CREAM 80").descuento == 0.5       # jabones
    for desc in ("ALGABO ULTRA SANITI GEL 75", "ALGABO SALLY ALCOHOL GEL PERF 75", "ALGABO HISOPOS TUBO 100",
                 "ALGABO BABY PANALES M X 16", "ALGABO Vais limpiavidrios gatillo 500", "ALGABO BABY COLONIA SUAVE BRISA 200"):
        o = oferta(desc)
        assert not o.descuento and o.origen == "precio", desc
    assert linea_por_rubro.clasificar("ALGABO ULTRA SANITI GEL 75")[1] == "sin"
    assert linea_por_rubro.clasificar("ALGABO BABY COLONIA SUAVE BRISA 200")[1] == "dudoso"


def test_algabo_sin_oferta_a_retirar():
    from datetime import date
    from lector import carteles
    grupos = dict(carteles.retirar_por_fecha([], carteles.tanda_anterior(), date(2026, 12, 28), 3))
    nombres = grupos[date(2026, 12, 28)]
    assert any("ULTRA SANITI GEL 75" in n for n in nombres)
    assert any(n.startswith("ALGABO SIN OFERTA: línea Vais") for n in nombres)
def test_todo_artículo_de_la_lista_sale_por_su_propio_codigo():
    """Edu (28/12/2026): por nombre salía y por código no. Cada código de la lista debe encontrarse, con o sin ceros
    adelante, y los artículos con stock de fecha vieja están (sin precio) para que el código los reconozca."""
    import csv
    from lector import zafiro
    with open(zafiro.ARCHIVO, encoding="utf-8") as f:
        filas = list(csv.DictReader(f))
    assert [r["ean"] for r in filas if not zafiro.ficha(r["ean"])] == []
    assert zafiro.ficha("0000077964359")["producto"] == zafiro.ficha("77964359")["producto"]
    assert zafiro.buscar("7791 2742 00472") == zafiro.buscar("7791274200472") != []
    sin_precio = zafiro.ficha("7791274197185")  # Algabo shampoo, en stock pero con precio de 2024: se reconoce, sin precio
    assert sin_precio and sin_precio["precio"] is None


def test_ena_30_no_lleva_a_los_shakers(monkeypatch):
    """Edu, 28/12/2026: el 30% de ENA es de Alimentos - Nutrición; los shakers (accesorios) no llevan oferta."""
    from datetime import date
    import seccion_precios
    monkeypatch.setattr(seccion_precios, "hoy", lambda: date(2026, 12, 28))
    o = seccion_precios.oferta_sin_oferta("7790000000009", "ENA WHEY X PRO VAINILLA", "2 LB", "LAB ENA", 110000.0)
    assert o.descuento == 0.3
    o = seccion_precios.oferta_sin_oferta("7792981072857", "SHAKER PREMIUM WHITE", "x 1 unidad", "LAB ENA", 34990.0)
    assert not o.descuento and o.origen == "precio"


def test_oferta_por_porcentaje_usa_el_regular_de_zafiro():
    """Edu (11/12 y 29/12/2026): si el precio del Excel sale del % (regular x (1 - %)), manda el regular de Zafiro."""
    L = [o for o in ofertas.leer_mes(ofertas.ARCHIVO_MES) if o.codigo == "7795323776123"]
    assert L and all(o.precio == 2307.0 and o.precio_oferta == 1153.5 and o.descuento == 0.5 for o in L)  # Vital 4 NF
    # Zafiro más barato y con fecha anterior a la tanda: queda el del Excel (va a la lista de dudosos)
    prime = [o for o in ofertas.leer_mes(ofertas.ARCHIVO_MES) if o.codigo == "7791519000676"]
    assert prime and all(o.precio == 8295.83 for o in prime)
    from lector import zafiro
    assert zafiro.regular_de_zafiro(prime[0])[1] == "dudoso"


def test_boton_carteles_para_reimprimir_con_la_fecha_del_cruce(monkeypatch):
    """Edu (29/12/2026): botón con la fecha del cruce con Zafiro; primero los carteles que dicen menos de lo que cobra."""
    import datetime
    import seccion_precios
    from lector import ofertas as of, zafiro
    assert zafiro.cruce_vigente(datetime.date(2026, 12, 29)) == datetime.date(2026, 12, 29)
    assert zafiro.cruce_vigente(datetime.date(2027, 1, 6)) is None  # a la semana se borra solo
    dia = datetime.date(2026, 12, 29)
    lista = seccion_precios._a_reimprimir(of.leer_mes(of.ARCHIVO_MES), [], dia)
    assert lista and all(o.desde <= dia <= o.hasta for o in lista)
    dicen_menos = [o.precio_oferta > o.oferta_excel for o in lista]
    assert dicen_menos == sorted(dicen_menos, reverse=True)  # primero los que dicen menos
    assert "7795323776123" in {o.codigo for o in lista}  # Vital 4 NF
    monkeypatch.setattr(seccion_precios, "hoy", lambda: dia)
    at = AppTest.from_file(APP, default_timeout=90)
    at.secrets["fotos_tienda"] = False
    at.run()
    abrir(at, "modo_precios").run()
    elegir_quien(at)
    assert any(b.key == "herr_cambios" and "29/12" in b.label for b in at.button)
    herramienta(at, "reimprimir")
    assert not at.exception
    assert any("Ofertas que subieron de precio" in m.value for m in at.markdown)


def test_cartel_de_precios_actualizados_y_boton_de_dudosos(monkeypatch):
    """Edu (29/12/2026): cartel con la fecha real de la última carga de Zafiro y botón de dudosos con fecha."""
    import datetime
    import seccion_precios
    from lector import zafiro
    assert zafiro.cartel_actualizado() == f"Precios actualizados desde Zafiro: {zafiro.fecha_de_carga():%d/%m/%Y}"
    dia = datetime.date(2026, 12, 29)
    todas = sum(seccion_precios.listas(), [])
    dud = zafiro.dudosas_vigentes(todas, dia)
    assert dud and all(o.desde <= dia <= o.hasta and p < o.precio for o, p, _ in dud)
    monkeypatch.setattr(seccion_precios, "hoy", lambda: dia)
    at = AppTest.from_file(APP, default_timeout=90)
    at.secrets["fotos_tienda"] = False
    at.run()
    abrir(at, "modo_precios").run()
    assert any(zafiro.cartel_actualizado() in m.value for m in at.markdown)  # debajo del botón
    elegir_quien(at)
    assert not any(b.key == "herr_paraconfirmar" for b in at.button)  # Edu, 30/12: los dudosos, solo la sesión de Omar
    elegir_quien(at, "Omar")
    assert any(b.key == "herr_paraconfirmar" for b in at.button)
    herramienta(at, "dudosos")
    assert not at.exception
    assert any("Dudosos a confirmar" in m.value for m in at.markdown)
    herramienta_r = [b for b in at.button if b.key and b.key.startswith("dudoso_z_")]
    assert herramienta_r


def test_boton_ofertas_que_subieron_sale_en_el_menu_lateral_arriba_de_todo(monkeypatch):
    """Edu (29/12/2026): los botones con fecha del cruce van también en el ☰ de Gestión de Precios, primero."""
    import datetime
    import seccion_precios
    monkeypatch.setattr(seccion_precios, "hoy", lambda: datetime.date(2026, 12, 29))
    monkeypatch.setattr(seccion_precios, "_sesion_de_omar", lambda persona=None: True)
    dia = seccion_precios.botones_del_dia()
    assert dia["reimprimir"][0] == "Ofertas que subieron de precio · 29/12" and "dudosos" in dia
    monkeypatch.undo()
    monkeypatch.setattr(seccion_precios, "hoy", lambda: datetime.date(2026, 12, 29))
    at = AppTest.from_file(APP, default_timeout=90)
    at.secrets["clave_app"] = "mitre123"; at.secrets["entran_todos_los_perfiles"] = True
    at.secrets["fotos_tienda"] = False
    at.run()
    at.text_input(key="clave_ingresada").input("omar").run()
    claves = [b.key for b in at.button if (b.key or "").startswith("menu_herr_")]
    if claves:
        assert claves[:2] == ["menu_herr_cambios", "menu_herr_retiros"]
        assert "Ofertas que subieron de precio · 29/12" in next(b for b in at.button if b.key == "menu_herr_cambios").label


def test_reimprimir_imprime_todos_con_el_precio_nuevo_y_nombres_sin_asteriscos(monkeypatch):
    """Edu (29/12/2026): "Imprimir los N" arriba de todo; el cartel lleva el precio de Zafiro; sin ** a la vista."""
    import datetime
    import seccion_precios
    from lector import carteles, ofertas as of
    dia = datetime.date(2026, 12, 29)
    assert seccion_precios._neg("DERMO EXPERT UV DEF FLU CL40G ") == "**DERMO EXPERT UV DEF FLU CL40G**"
    lista = seccion_precios._a_reimprimir(*seccion_precios.listas(), dia)
    pend: list = []
    con, sin = carteles.carteles_del_mes(lista, dia, buscar="", filtros={}, grupos_def=carteles.GRUPOS_MES, pendientes=pend)
    assert len(con) + len(sin) + len(pend) == len(lista)
    dermo = [c for c in con if "UV DEF FLU" in c.nombre.upper()]
    html = carteles.html(dermo)
    assert ">27.618<" in html and ">50<" in html and "SIN MI ESQUINA: $42.490,00" in html and "22.743" not in html
    monkeypatch.setattr(seccion_precios, "hoy", lambda: dia)
    at = AppTest.from_file(APP, default_timeout=90)
    at.secrets["fotos_tienda"] = False
    at.run()
    abrir(at, "modo_precios").run()
    elegir_quien(at)
    herramienta(at, "reimprimir")
    assert not at.exception
    claves = {b.key for b in at.button}
    assert {"reimprimir_imprimir_todos", "reimprimir_imprimir_todos_a4c"} <= claves
    assert not any("**" in m.value.replace("**", "", 2) and m.value.count("**") % 2 for m in at.markdown if "Tiene que decir" in m.value)


def test_no_queda_el_boton_a4_comun_en_ningun_lado(monkeypatch):
    """Edu (29/12/2026): se sacó el A4 común; el "A4 chico" pasó a llamarse "A4". Quedan térmica, A4 y PDF."""
    import re
    fuente = (Path(APP).parent / "seccion_precios.py").read_text(encoding="utf-8")
    assert not re.search(r"html_a4\([a-z_]+\)", fuente)  # siempre con 3 por renglón
    assert "A4 chico" not in fuente and "html_a4(todos, 3)" in fuente


def test_a4_precio_en_la_letra_de_comercial_con_centavos_chicos():
    """Manual (31/12/2026): precio de oferta grande en letra angosta de Comercial (Anton), $ y centavos chicos arriba."""
    from lector.ofertas import Oferta
    from datetime import date
    o = Oferta("x", "PERFUME LARGO", "", "7790000000028", "X", "Descuento", 0.3, 1234567.89, date(2026, 12, 15),
               date(2027, 1, 3), "", 864197.52)
    c = carteles.cartel_de(o)
    html = carteles.html_a4([c], 2)
    assert "@font-face" in html and "AntonM" in html and ">864.197<" in html and ">52<" in html
    assert "SIN MI ESQUINA: $1.234.567,89" in html and ">-30%<" not in html and c.saliente() == "-30%"
    assert carteles.pdf([c]).startswith(b"%PDF") and carteles.pdf_a4([c]).startswith(b"%PDF")


def test_carteles_se_imprimen_agrupados_por_rubro_y_nombre():
    """Edu (30/12/2026): al imprimir varios carteles salen siempre por rubro y, dentro del rubro, por nombre; sin rubro al final."""
    from datetime import date
    d, h = date(2026, 12, 15), date(2027, 1, 3)
    mk = lambda n, c, r: carteles.cartel_de(carteles.Oferta("x", n, "", c, "X", "Descuento", 0.5, 1000.0, d, h, "", 500.0, rubro=r))
    lista = [mk("ZETA", "7790000000011", "Pañales"), mk("ALFA", "7790000000028", "Capilares"), mk("BETA", "7790000000035", "Pañales")]
    sin = mk("SIN RUBRO", "7790000000042", "")
    orden = [c.nombre for c in carteles.por_rubro([sin] + lista)]
    assert orden == ["ALFA", "BETA", "ZETA", "SIN RUBRO"]
    html = carteles.html_a4([sin] + lista, 3)
    assert html.index("ALFA") < html.index("BETA") < html.index("ZETA") < html.index("SIN RUBRO")


def test_a4_franja_con_el_rubro_antes_de_cada_rubro_y_sin_franja_con_un_solo_cartel():
    """Edu (30/12/2026): en el A4, una franja angosta con el nombre del rubro antes de cada rubro; con un solo cartel, sin franja."""
    from datetime import date
    d, h = date(2026, 12, 15), date(2027, 1, 3)
    mk = lambda n, c, r: carteles.cartel_de(carteles.Oferta("x", n, "", c, "X", "Descuento", 0.5, 1000.0, d, h, "", 500.0, rubro=r))
    lista = [mk("ALFA", "7790000000011", "Capilares"), mk("BETA", "7790000000028", "Capilares"), mk("GAMMA", "7790000000035", "Labios")]
    html = carteles.html_a4(lista, 3)
    assert html.count(">CAPILARES<") == 1 and html.count(">LABIOS<") == 1
    assert html.index(">CAPILARES<") < html.index(">ALFA<") < html.index(">BETA<") < html.index(">LABIOS<") < html.index(">GAMMA<")
    assert ">CAPILARES<" not in carteles.html_a4(lista[:1], 3)


def test_a4_pagina_sin_partir_carteles_y_en_hojas_de_a4():
    """El A4 arma las hojas en Python: ningún cartel partido, hoja de 210 x 297 mm, y la franja del rubro se repite."""
    from datetime import date
    d, h = date(2026, 12, 15), date(2027, 1, 3)
    lista = [carteles.cartel_de(carteles.Oferta("x", f"PROD {i}", "", f"77900{i:08d}", "X", "Descuento", 0.5, 1000.0, d, h, "", 500.0,
                                                rubro="Capilares")) for i in range(40)]
    html = carteles.html_a4(lista, 3)
    assert html.count('class="hoja"') >= 2 and html.count("SIN MI ESQUINA") == 40


def test_otros_se_ubican_por_tipo_o_van_a_otras_marcas_solo_para_imprimir():
    """Edu (30/12/2026): lo que quedaba en "Otros" se ubica por tipo de producto; lo que no se reconoce va a "Otras marcas"."""
    from lector import rubros
    from lector.ofertas import Oferta
    mk = lambda n, lab="", origen="": Oferta("x", n, "", "7790000000011", lab, "Descuento", 0.3, 1000.0, None, None, "", 700.0, origen=origen)
    assert rubros.rubro_e_origen(mk("MYLANTA TABLETAS", "Elea")) == ("Digestivos e hidratación", "referencia") or \
        rubros.rubro_e_origen(mk("MYLANTA TABLETAS", "Elea"))[0] == "Digestivos e hidratación"
    assert rubros.rubro_para_imprimir(mk("EVATEST DIGITAL", "Elea")) == "Tests y salud femenina"
    assert rubros.rubro_para_imprimir(mk("COLGATE CEP TWIST MEDIO X3", "Colgate", "mes")) == "Higiene bucal"
    assert rubros.rubro_para_imprimir(mk("ZZZ QQQ", "Zeta")) == "Otras marcas"
    assert rubros.rubro(mk("ZZZ QQQ", "Zeta")) == "Otros"  # lo que ven los clientes no cambia


def test_lo_de_control_es_solo_de_la_sesion_de_omar(monkeypatch):
    """Edu (30/12/2026): Dudosos, Lista a confirmar, Productos sin precio y Archivo solo en la sesión de Omar con su contraseña;
    el resto no los ve en ningún lado (menú, ☰, atajos ni entrando por la dirección directa)."""
    import seccion_precios
    for clave in seccion_precios.SOLO_OMAR:
        assert not seccion_precios.herramienta_permitida(clave, "Johana")
        assert seccion_precios.herramienta_permitida(clave, "Omar")
    for clave in ("mes", "otc", "prov", "dosx1", "escanear", "reimprimir", "rigen"):
        assert seccion_precios.herramienta_permitida(clave, "Johana")
    assert "dudosos" not in seccion_precios.botones_del_dia()


def test_campanita_de_cruce_y_escaneado_sin_precio(tmp_path, monkeypatch):
    """Edu (30/12/2026): un aviso por carga de precios; lo escaneado sin precio se anota solo para Omar."""
    import datetime
    import novedades
    from lector import registro
    assert novedades.cruce_de_precios(datetime.date(2026, 12, 29)) == ("cruce:2026-12-29",)
    assert novedades.cruce_de_precios(datetime.date(2027, 3, 1)) == ()
    monkeypatch.setattr(registro, "ARCHIVO_SIN_PRECIO", tmp_path / "s.csv")
    monkeypatch.setattr(registro, "_planilla", None)
    registro._anotar_sin_precio("7790001", "PRODUCTO X", "Johana")
    df = registro.leer_sin_precio()
    assert list(df["codigo"]) == ["7790001"] and df["usuario"][0] == "Johana"


def test_aviso_de_precios_para_quien_no_tiene_precios():
    """Edu (30/12/2026): el equipo sin Gestión de Precios recibe el aviso como texto, una vez por carga."""
    import datetime
    import novedades
    hoy = datetime.date(2026, 12, 29)
    av = novedades.avisos(["modo_trazabilidad"], False, [], hoy)
    assert av["aviso_precios"] == ("cruce:2026-12-29",)
    assert "modo_precios" not in av
    assert "aviso_precios" not in novedades.avisos(["modo_precios"], False, [], hoy)


def test_flecha_de_cambio_de_precio_ultimos_7_dias(monkeypatch):
    """Edu (30/12/2026): flecha + palabra si el regular cambió en 7 días; clientes solo bajas; sin dato confiable, nada."""
    import datetime
    import seccion_precios
    from lector import zafiro
    zafiro._cambios_por_codigo.cache_clear()
    dia = datetime.date(2026, 12, 29)
    monkeypatch.setattr(seccion_precios, "hoy", lambda: dia)
    monkeypatch.setattr(seccion_precios, "_codigos_dudosos", lambda d: ())
    cambio = {"fecha": datetime.date(2026, 12, 28), "anterior": 100.0, "nuevo": 105.0}
    monkeypatch.setattr(zafiro, "ficha", lambda c: {"ean": "1", "precio": 105.0, "fecha": "2026-12-28"})
    monkeypatch.setattr(zafiro, "_cambios_por_codigo", lambda m=0.0: {"1": cambio})
    sube = seccion_precios.aviso_de_cambio("1", None)
    assert "Subió 5%" in sube and "28/12" in sube and "Revisá el cartel" in sube
    assert seccion_precios.aviso_de_cambio("1", None, publico=True) == ""  # clientes: nunca "subió"
    cambio.update(anterior=110.0)
    baja = seccion_precios.aviso_de_cambio("1", None, publico=True)
    assert "Bajó 5%" in baja and "Revisá" not in baja
    cambio.update(fecha=datetime.date(2026, 12, 10))
    assert seccion_precios.aviso_de_cambio("1", None) == ""  # más de 7 días
    cambio.update(fecha=datetime.date(2026, 12, 28), anterior=1.82)
    assert seccion_precios.aviso_de_cambio("1", None) == ""  # precio de relleno
    cambio.update(anterior=100.0)
    monkeypatch.setattr(seccion_precios, "_codigos_dudosos", lambda d: ("1",))
    assert seccion_precios.aviso_de_cambio("1", None) == ""  # dudoso sin confirmar


def test_tilde_en_el_renglon_de_cada_rubro_e_imprimir_tildados(monkeypatch):
    """Edu (30/12/2026): un tilde en el renglón de cada rubro que tilda todo el rubro sin abrirlo; arriba, Imprimir tildados."""
    from datetime import date as _date
    from pathlib import Path

    from streamlit.testing.v1 import AppTest

    import seccion_precios
    monkeypatch.setattr(seccion_precios, "hoy", lambda: _date(2026, 12, 16))
    at = AppTest.from_file(str(Path(__file__).resolve().parent.parent / "app.py"), default_timeout=120)
    at.secrets["fotos_tienda"] = False
    at.session_state["modo_precios"] = True
    at.session_state["quien_precios"] = "Johana"
    at.run()
    at.button(key="herr_mes").click().run()
    assert not at.exception
    rubros = [c for c in at.checkbox if c.key.startswith("mes_el_") and c.key.endswith("_todos")]
    assert rubros and not any(c.value for c in rubros)
    assert not any(b.key == "mes_imprimir_elegidos" for b in at.button)
    rubros[0].check().run()
    assert not at.exception
    b = at.button(key="mes_imprimir_elegidos")
    assert b.label.startswith("Imprimir tildados (") and "Térmica" in b.label
    at.button(key="mes_destildar").click().run()
    assert not any(c.value for c in at.checkbox if c.key.startswith("mes_el_") and c.key.endswith("_todos"))
