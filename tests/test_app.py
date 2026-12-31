"""Prueba de humo: la app arranca sin errores y muestra los nombres en orden."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def abrir(at, clave):
    """Abre la página de una sección (Edu, 7/12/2026): desde el menú o desde los cuadros de abajo de otra página.
    Si ya está abierta, no la cierra."""
    if at.session_state[clave] if clave in at.session_state else False:
        return at
    claves = [b.key for b in at.button]
    # En el inicio limpio los botones grandes ya no se dibujan (27/12/2026): se abre desde el ☰ Menú.
    for k in (f"btn_{clave}", f"ir_{clave}", f"menu_{clave}"):
        if k in claves:
            return at.button(key=k).click()
    return at.button(key=f"ir_{clave}").click()




def _elegir_acceso(at, etiqueta):
    """Toca un botón de Accesos rápidos (van por grupo desde el 7/12/2026)."""
    at.session_state["consulta_cat"] = etiqueta
    return at.run()


def tocar(at, prefijo, nombre):
    """Toca un nombre en una lista de botones de personas (prefijo: "pedido_de", "quien_precios"...)."""
    grupos = [p for p in at.pills if p.key and p.key.startswith(prefijo + "_")]
    pill = next((p for p in grupos if p.format_func(nombre).endswith(tuple(p.options))), None)
    if pill is not None:
        return pill.set_value(nombre)
    # Ya hay alguien elegido (viene de otra sección, Edu 4/12/2026): se cambia con 🔄 Cambiar de usuario.
    return next(b for b in at.button if (b.key or "").startswith(f"cambio_{prefijo}") and b.key.endswith(f"_{nombre}")).click()

def elegir(at, nombre):
    """Toca un nombre en "¿Quién sos?" (los botones van agrupados por sector)."""
    def es_de(p):
        try:
            return any(p.format_func(nombre).endswith(o) for o in p.options)  # el emoji va aparte
        except KeyError:
            return False

    return next(p for p in at.pills if p.key and p.key.startswith("usuario_") and es_de(p)).set_value(nombre)

def test_la_app_arranca():
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert not at.exception
    assert any("App Compa IA" in m.value for m in at.markdown)


def test_pide_la_clave_si_esta_configurada():
    at = AppTest.from_file(APP, default_timeout=60)
    at.secrets["clave_acceso"] = "farmacia"
    at.run()
    assert not at.exception and not at.pills  # todavía no se ven los nombres
    at.text_input[0].input("farmacia").run()
    assert not at.exception and at.pills


def test_avisa_si_la_cuenta_de_google_esta_mal():
    at = AppTest.from_file(APP, default_timeout=60)
    at.secrets["planilla_url"] = "https://docs.google.com/spreadsheets/d/x"
    at.secrets["cuenta_google"] = "esto no es json"
    at.run()
    assert not at.exception and at.error and "planilla" in at.error[0].value


def test_registros_sin_columna_estado(tmp_path, monkeypatch):
    from lector import registro

    monkeypatch.setattr(registro, "ARCHIVO", tmp_path / "registros.csv")
    registro.guardar([dict(gtin="07795312020770", serie="A1", lote="L", usuario="Omar", estado="Leído del DataMatrix")])
    at = AppTest.from_file(APP, default_timeout=60).run()
    elegir(at, "Claudia").run()
    assert not at.exception
    # Arriba: N° de serie (con copiar), GTIN, quién lo subió y la fecha. El resto en "Más detalles".
    assert [c.value for c in at.tabs[0].code] == ["A1", "07795312020770"]  # serie y GTIN, con copiar
    textos = " ".join(m.value for m in at.tabs[0].markdown)
    assert "Leído del DataMatrix" not in textos
    assert any("Subió: **Omar**" in c.value for c in at.tabs[0].caption)
    assert [e.label for e in at.tabs[0].expander if e.label.startswith("📅")] == ["📅 Hoy (1)"]  # agrupado por día
    assert len(at.tabs[0].get("popover")) == 2  # "Más detalles" y el ❓ de ayuda (5/12/2026)


def _item(n, estado, gtin="07795312020770", serie=None):
    import io

    from PIL import Image

    foto = io.BytesIO()
    Image.new("RGB", (10, 10), "white").save(foto, "PNG")
    return dict(
        id=f"id{n}", foto=foto.getvalue(), archivo_foto=f"foto{n}.jpg", fecha_foto="22/11/2026 10:00:00",
        origen_fecha_foto="prueba", estado=estado, motivos=[], nitidez=100.0,
        lectura=dict(gtin=gtin, serie=serie or f"S{n}", lote="L", vencimiento="", elaboracion="", fuente="DataMatrix"),
    )


def test_guardar_varias_fotos_menos_las_malas(tmp_path, monkeypatch):
    from lector import registro
    from lector.calidad import ESTADO_OK, ESTADO_OTRA_FOTO

    monkeypatch.setattr(registro, "ARCHIVO", tmp_path / "registros.csv")
    at = AppTest.from_file(APP, default_timeout=60)
    at.session_state["items"] = [_item(1, ESTADO_OK), _item(2, ESTADO_OK), _item(3, ESTADO_OTRA_FOTO, gtin="123")]
    at.run()
    elegir(at, "Omar").run()
    boton = next(b for b in at.button if b.key == "guardar_todas")
    assert boton.label == "💾 Guardar 2 foto(s)"
    aviso = next(w.value for w in at.warning if "excepto" in w.value)
    assert "excepto 1" in aviso and "foto3.jpg" in aviso
    boton.click().run()
    assert not at.exception
    assert sorted(registro.leer()["serie"]) == ["S1", "S2"]
    assert [it["archivo_foto"] for it in at.session_state["items"]] == ["foto3.jpg"]


def test_avatares_en_los_botones_y_nombre_solo_en_el_registro(tmp_path, monkeypatch):
    from lector import registro
    from lector.calidad import ESTADO_OK

    monkeypatch.setattr(registro, "ARCHIVO", tmp_path / "registros.csv")
    at = AppTest.from_file(APP, default_timeout=60)
    at.session_state["items"] = [_item(1, ESTADO_OK)]
    at.run()
    # Cada uno tiene su dibujo (por CSS): en el botón se ve el nombre solo, agrupado por sector.
    assert at.pills(key="usuario_0").format_func("Claudia") == "Claudia S."
    # En trazabilidad, solo los 6 (con Heber); el resto del personal va en Gestión de Precios.
    grupos = [p for p in at.pills if p.key and p.key.startswith("usuario_")]
    assert [p.label for p in grupos] == ["⚕️ Farmacéuticas", "💊 Ventas"]
    assert sum(len(p.options) for p in grupos) == 6
    assert any("avatar" not in m.value and "data:image/svg+xml;base64," in m.value for m in at.markdown)
    elegir(at, "Omar").run()
    next(b for b in at.button if b.key == "guardar_id1").click().run()
    assert list(registro.leer()["usuario"]) == ["Omar"]


def test_revisados_sin_columna_estado(tmp_path, monkeypatch):
    from lector import registro

    monkeypatch.setattr(registro, "ARCHIVO", tmp_path / "registros.csv")
    registro.guardar([dict(gtin="07795312020770", serie="A1", usuario="Omar", estado="Leído del DataMatrix")])
    registro.marcar_revisados([("07795312020770", "A1")], "Claudia")
    at = AppTest.from_file(APP, default_timeout=60).run()
    elegir(at, "Claudia").run()
    assert [c.value for c in at.tabs[2].code] == ["A1", "07795312020770"]
    textos = " ".join(m.value for m in at.tabs[2].markdown)
    assert "**Revisado por:** Claudia" in textos and "Leído del DataMatrix" not in textos
    at.segmented_control(key="ver_mes").set_value("📋 Vista general").run()  # 📋 Archivados en lista (7/12)
    lista = next(m.value for m in at.markdown if '<div class="vista-registros">' in m.value)
    assert not at.exception and "A1" in lista and "✔ Claudia" in lista


def test_seleccionar_todo_y_pasar_a_revisados(tmp_path, monkeypatch):
    from lector import registro

    monkeypatch.setattr(registro, "ARCHIVO", tmp_path / "registros.csv")
    registro.guardar([dict(gtin="07795312020770", serie=s, usuario="Omar") for s in ("A1", "A2", "A3")])
    at = AppTest.from_file(APP, default_timeout=60).run()
    elegir(at, "Fernanda").run()
    at.checkbox(key="todos_pend").check().run()
    boton = at.button(key="pasar_revisados")
    assert boton.label == "💾 Guardar todos los tildados (3)"
    assert at.button(key="pasar_revisados_arriba").label == boton.label  # también arriba
    boton.click().run()
    assert not at.exception
    # Pedido de Edu (2/12/2026): pasan directo a Archivados (ya no hay solapa Revisados).
    assert registro.leer().empty
    archivados = registro.leer_mes(registro.meses_archivados()[0])
    assert sorted(archivados["serie"]) == ["A1", "A2", "A3"] and (archivados["revisado_por"] == "Fernanda").all()
    assert at.tabs[2].label == "📦 Archivados"


def test_a_registrar_vista_general(tmp_path, monkeypatch):
    """Pedido de Edu (7/12/2026): un vistazo general de A Registrar, un renglón por registro."""
    from lector import registro

    monkeypatch.setattr(registro, "ARCHIVO", tmp_path / "registros.csv")
    registro.guardar([dict(gtin="07795312020770", serie=s, usuario="Yesi") for s in ("A1", "A2")])
    at = AppTest.from_file(APP, default_timeout=60).run()
    elegir(at, "Claudia").run()
    at.segmented_control(key="ver_pend").set_value("📋 Vista general").run()
    assert not at.exception
    lista = next(m.value for m in at.markdown if '<div class="vista-registros">' in m.value)
    assert "A1" in lista and "A2" in lista and "GTIN 07795312020770" in lista and "👤 Yesi" in lista
    assert "📅 Hoy (2)" in lista
    assert not [c for c in at.checkbox if c.key == "todos_pend"]  # tildar sigue en 🗂️ Por día
    at.text_input(key="buscar_vg_pend").input("a2").run()
    lista = next(m.value for m in at.markdown if '<div class="vista-registros">' in m.value)
    assert "A2" in lista and "A1" not in lista


def test_tildar_uno_solo_y_ver_mas(tmp_path, monkeypatch):
    from lector import registro

    monkeypatch.setattr(registro, "ARCHIVO", tmp_path / "registros.csv")
    registro.guardar([dict(gtin="07795312020770", serie=f"S{i:02}", usuario="Omar") for i in range(25)])
    at = AppTest.from_file(APP, default_timeout=60).run()
    elegir(at, "Fernanda").run()
    assert len(at.tabs[0].code) == 40  # se ven de a 20 (serie y GTIN de cada uno)
    at.button(key="ver_mas_pend_0").click().run()
    assert len(at.tabs[0].code) == 50
    at.checkbox(key="tilde_07795312020770_S24").check().run()
    at.button(key="guardar1_07795312020770_S24").click().run()  # 💾 al lado del tilde (pedido de Edu, 2/12)
    assert not at.exception
    assert len(registro.leer()) == 24 and "S24" not in list(registro.leer()["serie"])
    assert list(registro.leer_mes(registro.meses_archivados()[0])["serie"]) == ["S24"]


def test_los_revisados_de_antes_pasan_solos_a_archivados(tmp_path, monkeypatch):
    """Los que quedaron en la vieja solapa Revisados se archivan solos en su mes (pedido de Edu, 2/12/2026)."""
    from lector import registro

    monkeypatch.setattr(registro, "ARCHIVO", tmp_path / "registros.csv")
    registro.guardar([dict(gtin="07795312020770", serie=s, usuario="Omar") for s in ("A1", "A2")])
    registro.marcar_revisados([("07795312020770", "A1")], "Claudia")
    at = AppTest.from_file(APP, default_timeout=60).run()
    elegir(at, "Claudia").run()
    assert not at.exception
    assert list(registro.leer()["serie"]) == ["A2"]
    assert at.selectbox(key="mes_archivo").value == registro.meses_archivados()[0]
    assert "A1" in [c.value for c in at.tabs[2].code]


def test_eliminar_mes_terminado_desde_la_pantalla(tmp_path, monkeypatch):
    from lector import registro

    monkeypatch.setattr(registro, "ARCHIVO", tmp_path / "registros.csv")
    registro.guardar([dict(gtin="07795312020770", serie="V", usuario="Omar", fecha_registro="15/10/2020 10:00:00")])
    registro.marcar_revisados([("07795312020770", "V")], "Claudia")
    registro.archivar_revisados()
    at = AppTest.from_file(APP, default_timeout=60).run()
    elegir(at, "Claudia").run()
    assert any("octubre 2020" in i.value for i in at.info)
    at.button(key="eliminar_mes_2020-10_0").click().run()
    at.button(key="eliminar_mes_2020-10_1_si").click().run()
    at.button(key="eliminar_mes_2020-10_2_si").click().run()
    assert not at.exception and registro.meses_archivados() == []


def test_primero_la_persona_y_despues_los_botones_de_foto():
    # Pedido de Edu (2/12/2026): sin nombre elegido solo se ve la lista; al elegir aparecen Galería y Sacar foto.
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert not at.exception
    assert not any(p.value for p in at.pills if p.key and p.key.startswith("usuario_"))  # nadie elegido todavía
    assert not [u for u in at.get("file_uploader") if (u.key or "").startswith(("camara", "galeria"))]
    assert any("Omar Eduardo Giménez" in m.value for m in at.markdown)  # pie de página
    elegir(at, "Omar").run()
    claves = [u.key for u in at.get("file_uploader") if (u.key or "").startswith(("camara", "galeria"))]
    assert claves == ["galeria_0", "camara_0"]  # primero Galería, después Sacar foto
    assert at.button(key="av_usuario_Omar").label.endswith("Omar G.")  # su dibujo y nombre (Edu, 4/12/2026)


def test_mostrador_ve_lo_que_grabo(tmp_path, monkeypatch):
    from lector import registro

    monkeypatch.setattr(registro, "ARCHIVO", tmp_path / "registros.csv")
    registro.guardar([dict(gtin="07795312020770", serie="MIO1", usuario="Omar"),
                      dict(gtin="07795312020770", serie="DE_YESSI", usuario="Yessi")])
    at = AppTest.from_file(APP, default_timeout=60).run()
    elegir(at, "Omar").run()
    assert not at.exception
    assert [t.label for t in at.tabs] == ["📷 Leer fotos", "📄 Lo grabado", "✅ Validar"]  # Omar además valida
    assert [c.value for c in at.tabs[1].code] == ["MIO1", "07795312020770"]  # de entrada, lo suyo
    assert not at.tabs[1].checkbox  # solo para mirar
    at.segmented_control(key="ver_grabado").set_value("👥 Todo el equipo").run()
    assert [c.value for c in at.tabs[1].code][::2] == ["DE_YESSI", "MIO1"]  # también lo de los demás
    # 📋 Vista general: lo de la semana en lista compacta, con buscador (pedido de Edu, 7/12/2026).
    at.segmented_control(key="ver_mios").set_value("📋 Vista general").run()
    lista = next(m.value for m in at.markdown if '<div class="vista-registros">' in m.value)
    assert not at.exception and "DE_YESSI" in lista and "MIO1" in lista and "⏰" not in lista
    at.text_input(key="buscar_vg_mios").input("yessi").run()
    lista = next(m.value for m in at.markdown if '<div class="vista-registros">' in m.value)
    assert "DE_YESSI" in lista and "MIO1" not in lista


def test_cartel_se_grabaron_x_archivos(tmp_path, monkeypatch):
    from lector import registro
    from lector.calidad import ESTADO_OK

    monkeypatch.setattr(registro, "ARCHIVO", tmp_path / "registros.csv")
    at = AppTest.from_file(APP, default_timeout=60)
    at.session_state["items"] = [_item(1, ESTADO_OK), _item(2, ESTADO_OK)]
    at.run()
    elegir(at, "Omar").run()
    at.button(key="guardar_todas").click().run()
    cartel = [h for h in at.get("iframe") if "listo-caja" in str(h.proto) and "AVISO = null" not in str(h.proto)]
    assert len(cartel) == 1 and "Se grabaron 2 archivos" in str(cartel[0].proto) and "Omar G.!" in str(cartel[0].proto)


def test_la_ayuda_se_responde_desde_el_buscador():
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert not at.exception
    assert not any("preguntas frecuentes" in e.label for e in at.expander)  # ya no hay desplegable aparte
    next(t for t in at.text_input if t.key == "consulta_txt").input("la foto no se lee"); at.button(key="btn_buscar").click().run()
    assert any("La foto no se lee" in m.value for m in at.markdown)


def test_notas_solo_omar_las_ve_y_borra(tmp_path, monkeypatch):
    from lector import registro

    monkeypatch.setattr(registro, "ARCHIVO", tmp_path / "registros.csv")
    at = AppTest.from_file(APP, default_timeout=60).run()
    elegir(at, "Yessi").run()
    at.text_area(key="texto_nota").input("Que el botón sea violeta").run()
    at.button(key="btn_nota").click().run()
    assert not at.exception
    assert any("Que el botón sea violeta" in m.value for m in at.markdown)  # Yessi ve la suya
    assert not any(b.key and b.key.startswith("borrar_nota_") for b in at.button)  # pero no puede borrar

    at2 = AppTest.from_file(APP, default_timeout=60).run()
    elegir(at2, "Omar").run()
    botones = [b for b in at2.button if b.key and b.key.startswith("borrar_nota_")]
    assert len(botones) == 1
    botones[0].click().run()
    assert registro.leer_notas().empty


def test_boton_soporte_area_ti():
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert not at.exception
    enlaces = [m.value for m in at.markdown if "Reportar incidencia a" in m.value]
    assert enlaces and 'href="https://area-t-i-tickets.vercel.app/"' in enlaces[0] and 'target="_blank"' in enlaces[0]


def test_boton_pagina_oficial():
    at = AppTest.from_file(APP, default_timeout=60).run()
    enlaces = [m.value for m in at.markdown if "Página oficial" in m.value]
    assert enlaces and 'href="https://farmacialaesquina.com.ar/"' in enlaces[0] and 'target="_blank"' in enlaces[0]


def test_boton_whatsapp_sucursal():
    at = AppTest.from_file(APP, default_timeout=60).run()
    enlaces = [m.value for m in at.markdown if "Sucursal Mitre" in m.value and "wa.me" in m.value]
    assert enlaces
    assert 'href="https://wa.me/5493854750195?text=Te%20comparto%20un%20archivo%20para%20imprimir"' in enlaces[0]


def test_boton_correo_sucursal():
    at = AppTest.from_file(APP, default_timeout=60).run()
    enlaces = [m.value for m in at.markdown if "mailto:esquinamitre@fesquina.com.ar" in m.value]
    assert enlaces and "body=Te%20adjunto%20archivos%20para%20imprimir" in enlaces[0]


def test_whatsapp_configurable_por_secrets_agrega_549():
    at = AppTest.from_file(APP, default_timeout=60)
    at.secrets["whatsapp_destino"] = "385 621-0820"
    at.secrets["correo_destino"] = "prueba@ejemplo.com"
    at.run()
    textos = " ".join(m.value for m in at.markdown)
    assert "https://wa.me/5493856210820?text=" in textos
    assert "mailto:prueba@ejemplo.com?" in textos


def test_escaneo_apagado_por_defecto_y_se_prende_por_secrets():
    apagado = AppTest.from_file(APP, default_timeout=60).run()
    prendido = AppTest.from_file(APP, default_timeout=60)
    prendido.secrets["escaneo_activo"] = True
    prendido.run()
    def hay(at):
        return any("foto_codigo" in str(getattr(u, "proto", u)) for u in at.get("file_uploader"))
    assert not hay(apagado)
    assert hay(prendido)


def test_cobertura_muestra_tabla_y_link_de_pami():
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.text_input(key="consulta_txt").input("clinal cobertura")
    at.button(key="btn_buscar").click().run()
    tabla = at.dataframe[0].value
    vale = tabla[tabla["Obra social"] == "Vale Salud"]  # desde 22/12 también figura en el vademécum de OSDOP
    assert list(vale["Cobertura"]) == ["20 %"]
    urls = [b.proto.url for b in at.get("link_button")]
    assert "https://www.alfabeta.net/precio/clinal.html" in urls


def test_ofertas_muestra_promos_de_la_semana_y_sin_carteles_por_defecto():
    at = AppTest.from_file(APP, default_timeout=60).run()
    textos = " ".join(m.value for m in at.markdown) + " ".join(c.value for c in at.caption)
    assert "No tengo ese dato cargado" not in " ".join(i.value for i in at.info)
    assert "Lo marcado con" not in textos
    _elegir_acceso(at, "🏷️ Ofertas")
    # Una promo que todavía vale se ve; las vencidas no (Naranja X terminó el 29/11/2026: regla de Edu del 1/12).
    from datetime import date

    from lector import consultas
    hoy = consultas.hoy_argentina()
    textos = " ".join(m.value for m in at.markdown)
    if hoy <= date(2027, 1, 31):
        assert "Sertal Compuesto" in textos
    if hoy > date(2026, 11, 29):
        assert "Naranja X" not in textos


def test_cobertura_vale_muestra_solo_vale_salud_con_porcentaje():
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.text_input(key="consulta_txt").input("clinal cobertura vale")
    at.button(key="btn_buscar").click().run()
    tabla = at.dataframe[0].value
    assert "CLINAL pda.x 25 g" in list(tabla["Producto"]) and list(tabla["Laboratorio"]) == ["Andrómaco"]
    assert not any("alfabeta" in b.proto.url for b in at.get("link_button"))


def test_sugerencias_y_ficha_del_vademecum():
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.text_input(key="consulta_txt").input("klinal cobertura")
    at.button(key="btn_buscar").click().run()
    assert not at.exception
    sug = [b for b in at.button if b.key and b.key.startswith("sugerencia") and b.label == "CLINAL"]
    sug[0].click().run()
    # Encontró: la caja queda vacía y se ve la cobertura de CLINAL.
    assert at.text_input(key="consulta_txt").value == ""
    assert "Vale Salud" in list(at.dataframe[0].value["Obra social"])
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.text_input(key="consulta_txt").input("clinal")
    at.button(key="btn_buscar").click().run()
    ficha = [m.value for m in at.markdown if "💊 **CLINAL" in m.value and "Vale Salud" in m.value][0]
    assert "Droga" in ficha and "Vale Salud 20 %" in ficha and "Ver foto" in ficha
    # El laboratorio pasó a la Ficha del producto (pedido de Edu, 30/11).
    assert any("**Laboratorio:** Andrómaco" in m.value for m in at.markdown)


def test_vocabulario_y_sugerencias():
    from lector import vademecum
    vocab = ["CLINAL", "OXAGESIC", "paracetamol"]
    assert vademecum.sugerencias(vocab, "klinal") == ["CLINAL"]
    assert vademecum.sugerencias(vocab, "paracetamol") == []


def test_dni_sin_padron_cargado_no_rompe():
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.text_input(key="consulta_txt").input("dni 25333620")
    at.button(key="btn_buscar").click().run()
    assert not at.exception


def test_dni_solo_el_numero_va_al_padron():
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.text_input(key="consulta_txt").input("25333620")
    at.button(key="btn_buscar").click().run()
    assert not at.exception
    assert any("Falta la clave del padrón" in e.value for e in at.error)


def test_medicamento_con_resumen_de_todo_lo_cargado():
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.text_input(key="consulta_txt").input("tafirol")
    at.button(key="btn_buscar").click().run()
    resumen = next(i.value for i in at.info if "Lo que hay cargado" in i.value)
    assert "Ofertas" in resumen and "Vale Salud" in resumen and "PAMI" in resumen


def test_regla_de_lotoquis_sin_stock_a_otra_sucursal():
    for busqueda in ("Lotoquis", "lotoquis cobertura"):
        at = AppTest.from_file(APP, default_timeout=60).run()
        at.text_input(key="consulta_txt").input(busqueda)
        at.button(key="btn_buscar").click().run()
        avisos = " ".join(e.value for e in at.error)
        assert "droguería" in avisos and "sucursal más cercana" in avisos and "No se trae de otra sucursal" in avisos
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.text_input(key="consulta_txt").input("tafirol")
    at.button(key="btn_buscar").click().run()
    assert not any("sucursal" in e.value for e in at.error)


def test_medicamentos_que_no_se_traen_de_otra_sucursal():
    for busqueda in ("rubifen", "Concerta", "ritalina", "luminal", "consiv", "dolofrix", "codelasa"):
        at = AppTest.from_file(APP, default_timeout=60).run()
        at.text_input(key="consulta_txt").input(busqueda)
        at.button(key="btn_buscar").click().run()
        avisos = [e.value for e in at.error]
        assert any("No se trae de otra sucursal" in a for a in avisos), busqueda
        assert not any("droguería" in a for a in avisos), busqueda  # eso es solo de Lotoquis


def test_regla_de_laboratorio_dominguez():
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.text_input(key="consulta_txt").input("dominguez")
    at.button(key="btn_buscar").click().run()
    assert any("Domínguez" in e.value and "descuento" in e.value for e in at.error)


def test_boton_psicotropicos_y_estupefacientes():
    at = AppTest.from_file(APP, default_timeout=60).run()
    _elegir_acceso(at, "💊 Psicotrópicos y estupefacientes (ANMAT)")
    assert any("No se traen de otra sucursal" in e.value for e in at.error)
    assert any("droguería" in w.value for w in at.warning)
    tabla = " ".join(at.dataframe[-1].value["Medicamento"])  # en tabla con buscador desde el 7/12/2026
    assert all(m in tabla for m in ("Lotoquis", "Consiv", "Dolofrix", "Codelasa"))


def test_pastilla_del_dia_despues_es_segurite():
    for busqueda in ("pastilla del día después", "Pildora del dia despues", "anticonceptivo de emergencia",
                     "segurite", "7798084688063"):
        at = AppTest.from_file(APP, default_timeout=60).run()
        at.text_input(key="consulta_txt").input(busqueda)
        at.button(key="btn_buscar").click().run()
        assert any("Segurite" in i.value and "7798084688063" in i.value for i in at.info), busqueda
        assert not any("Artículo no encontrado" in i.value for i in at.info), busqueda


def test_dni_con_clave_equivocada_avisa():
    at = AppTest.from_file(APP, default_timeout=60)
    at.secrets["padron_clave"] = "no-es-la-clave"
    at.run()
    at.text_input(key="consulta_txt").input("issp 36878990")
    at.button(key="btn_buscar").click().run()
    assert any("no coincide" in e.value for e in at.error)


def test_descuento_u24():
    for busqueda in ("U24", "descuento u 24"):
        at = AppTest.from_file(APP, default_timeout=60).run()
        at.text_input(key="consulta_txt").input(busqueda)
        at.button(key="btn_buscar").click().run()
        assert any("recibimos descuento con **U24**" in i.value for i in at.info), busqueda


def test_contrasena_de_la_app():
    at = AppTest.from_file(APP, default_timeout=60)
    at.secrets["clave_app"] = "mitre123"
    at.secrets["entran_todos_los_perfiles"] = True
    at.run()
    assert not [t for t in at.text_input if t.key == "consulta_txt"]
    at.text_input(key="clave_ingresada").input("mal").run()
    at.button[0].click().run()
    assert at.error and not [t for t in at.text_input if t.key == "consulta_txt"]
    at.text_input(key="clave_ingresada").input("mitre123")
    at.button[0].click().run()
    assert _personas(at, "activa_entrada")  # primero ¿Quién sos? (Edu, 7/12/2026)
    tocar(at, "activa_entrada", "Yessi").run()
    assert [t for t in at.text_input if t.key == "consulta_txt"]


def test_aviso_isspse_al_buscar_medico_con_convenio():
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.text_input(key="consulta_txt").input("medico abalos")
    at.button(key="btn_buscar").click().run()
    assert any("imprimí la **validación**" in w.value for w in at.warning)


def test_producto_con_obra_social_sin_la_palabra_cobertura():
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.text_input(key="consulta_txt").input("Factor ae vale salud")
    at.button(key="btn_buscar").click().run()
    assert not at.exception
    tabla = at.dataframe[0].value
    assert set(tabla["Obra social"]) == {"Vale Salud"} and "40 %" in list(tabla["Cobertura"])


def test_buscador_tiene_icono_de_foto_y_catalogo_destaca_oferta():
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert any("foto_consulta" in str(getattr(u, "proto", u)) for u in at.get("file_uploader"))
    at.text_input(key="consulta_txt").input("geniol rapida accion")
    at.button(key="btn_buscar").click().run()
    assert not at.exception
    # Cada producto sale una sola vez (29/12/2026): si el catálogo y la oferta son el mismo, queda la tarjeta de la oferta
    assert any("EN OFERTA" in m.value or "de descuento" in m.value or "2x1" in m.value.lower() for m in at.markdown)


def test_caja_se_vacia_si_encuentra_y_queda_si_no():
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.text_input(key="consulta_txt").input("tafirol")
    at.button(key="btn_buscar").click().run()
    assert not at.exception
    assert at.text_input(key="consulta_txt").value == ""  # encontró: caja vacía
    assert any("Lo que hay cargado" in i.value for i in at.info)  # y los resultados siguen
    assert any("tafirol" in c.value for c in at.caption)  # "Resultados de: tafirol"
    at.text_input(key="consulta_txt").input("zzzqqq")
    at.button(key="btn_buscar").click().run()
    assert at.text_input(key="consulta_txt").value == "zzzqqq"  # no encontró: queda para corregirlo
    assert any("Artículo no encontrado" in i.value for i in at.info)
    _elegir_acceso(at, "💊 Psicotrópicos y estupefacientes (ANMAT)")  # tocar una categoría no rompe
    assert not at.exception


def test_ya_no_hay_mas_buscados_en_accesos():
    """Edu (7/12/2026): se borraron Más buscados y Buscados que no se encontraron de Accesos rápidos."""
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.text_input(key="consulta_txt").input("tafirol")
    at.button(key="btn_buscar").click().run()
    assert not at.exception
    assert not any("más buscados" in e.label.lower() for e in at.expander)
    assert not any("Buscados que no se encontraron" in m.value for m in at.markdown)


def test_megalabs_muestra_instructivo():
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.text_input(key="consulta_txt").input("megalabs")
    at.button(key="btn_buscar").click().run()
    assert not at.exception
    assert any("Instructivo: Bono Megalabs" in m.value for m in at.markdown)


def test_precio_alfabeta_muestra_resumen_con_pami(monkeypatch):
    from lector import alfabeta
    from tests.test_alfabeta import SINGULAIR
    monkeypatch.setattr(alfabeta, "pedir", lambda marca: alfabeta.leer_pagina(SINGULAIR, marca) if marca.lower() == "singulair" else None)
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.text_input(key="consulta_txt").input("montelukast pami")
    at.button(key="btn_buscar").click().run()
    assert not at.exception
    textos = " ".join(m.value for m in at.markdown)
    assert "**Montelukast** en AlfaBeta, marca **Singulair**" in textos and "PAMI AF **$ 36.828,50**" in textos


def _boton(at, texto):
    return next(b for b in at.button if texto in b.label)


def test_pedidos_para_german_mandar_y_bandeja_con_clave():
    from lector import registro

    at = AppTest.from_file(APP, default_timeout=60)
    at.secrets["clave_german"] = "clave-de-prueba"
    at.run()
    elegir(at, "Yessi").run()
    _boton(at, "Reportes a Germán ROC").click().run()
    assert not at.exception
    # Eligió "Yessi" arriba: ya queda elegida también acá (pedido de Edu, 4/12/2026).
    assert at.session_state["pedido_de"] == "Yessi"
    # El mensaje se activa recién al elegir qué es (pedido de Edu, 4/12/2026).
    assert at.text_area(key="pedido_texto").disabled
    at.pills(key="pedido_tipo").set_value("🚫 Faltante").run()
    assert not at.text_area(key="pedido_texto").disabled
    at.text_area(key="pedido_texto").input("No hay Ibupirac 600").run()
    _boton(at, "Enviar el reporte a Germán").click().run()
    assert not at.exception and any("Reporte enviado" in s.value for s in at.success)
    pedido = registro.leer_pedidos().iloc[0]
    assert (pedido["mensaje"], pedido["usuario"], pedido["puesto"]) == ("No hay Ibupirac 600", "Yesica Guzmán", "Ventas")

    # Bandeja: sin la clave no se ve nada; con mayúsculas (como a veces escribe el celular) entra.
    assert not any("Yesica Guzmán (Ventas)" in m.value for m in at.markdown)
    at.text_input(key="clave_german_txt").input("nada")
    at.button(key="entrar_clave_german_txt").click().run()
    assert at.error
    at.text_input(key="clave_german_txt").input("Clave-De-Prueba").run()  # entra sola, sin Entrar
    assert not at.exception and any("👤 Yesica Guzmán (Ventas)" in m.value for m in at.markdown)
    assert any(c.value == "No hay Ibupirac 600" for c in at.code)  # el mensaje, con botón copiar

    id_ = registro.leer_pedidos().loc[0, "id"]
    assert any("⚪ Enviado" in m.value for m in at.markdown)  # recién mandado: gris "Enviado" (colores en estados_reporte.py)
    assert at.segmented_control(key="sector_bandeja").options[1].startswith("Ventas")
    # Formulario único (Edu, 27/12/2026): se tilda y se escribe todo, y recién con 📨 Guardar y enviar se guarda junto.
    at.selectbox(key=f"area_{id_}").set_value("Compras Medicamentos")
    at.text_input(key=f"procesa_{id_}").input("María")
    at.radio(key=f"queda_{id_}").set_value("🔧 En proceso")
    at.button(key=f"guardar_{id_}").click().run()  # nada se guarda hasta este botón
    fila = registro.leer_pedidos().loc[0]
    assert not at.exception and (fila["area"], fila["procesa"]) == ("Compras Medicamentos", "María")
    assert fila["estado"] == registro.EN_PROCESO
    # Pasó a 🔧 En proceso: sale de Recibidos (queda en su carpeta) y el aviso dice dónde quedó.
    assert any("Pasó a 🔧 En proceso" in m.value or "Pasó a 🔧 En proceso" in (getattr(m, "body", "") or "") for m in list(at.markdown) + list(at.success) + list(at.info))
    # Estilo correo (27/12/2026): menú Redactar / Recibidos / Atrasados / En proceso / Enviados / Finalizados y lo poco usado en 📊 Excel y más.
    assert {"nav_redactar", "nav_recibidos", "nav_atrasados", "nav_proceso", "nav_enviados", "nav_finalizados"} <= {b.key for b in at.button}
    # 📋 Vista general: todo en lista compacta, con quién, estado y el detalle (pedido de Edu, 7/12/2026).
    at.button(key="ir_general").click().run()
    general = [m.value for m in at.markdown if '<div class="vista-general">' in m.value]
    assert not at.exception and general and "No hay Ibupirac 600" in general[0] and "🏢 Compras Medicamentos" in general[0]
    at.text_input(key="buscar_vg_german").input("compras maria").run()  # 🔎 sin acentos ni mayúsculas
    assert any('<div class="vista-general">' in m.value for m in at.markdown)
    at.text_input(key="buscar_vg_german").input("zzz").run()
    assert not any('<div class="vista-general">' in m.value for m in at.markdown)
    assert any("No hay nada con «zzz»" in w.value for w in at.warning)
    at.text_input(key="buscar_vg_german").input("").run()
    at.button(key="volver_bandeja").click().run()
    at.button(key="nav_proceso").click().run()
    assert any("🏢 **Compras Medicamentos** · 👤 María" in m.value for m in at.markdown)
    at.selectbox(key=f"area_{id_}").set_value("Otra")
    at.text_input(key=f"otra_{id_}").input("Droguería")
    at.radio(key=f"queda_{id_}").set_value("🔧 En proceso")
    at.button(key=f"guardar_{id_}").click().run()  # el área se guarda solo si queda En proceso
    at.radio(key=f"queda_{id_}").set_value("✅ Resuelto")
    at.button(key=f"guardar_{id_}").click().run()  # 📨 Guardar y enviar: deja Resuelto
    # En la bandeja el cartel es con Germán, no con quien mandó el reporte antes (pedido de Edu, 2/12/2026).
    cartel = [str(h.proto) for h in at.get("iframe") if "listo-caja" in str(h.proto) and "AVISO = null" not in str(h.proto)]
    assert cartel and ("Germ\\u00e1n ROC!" in cartel[-1] or "Germán ROC!" in cartel[-1]) and "Yesica G.!" not in cartel[-1]
    fila = registro.leer_pedidos().loc[0]
    assert (fila["area"], fila["estado"]) == ("Otra: Droguería", registro.FINALIZADO)
    assert not any("🟢 **" in m.value for m in at.markdown)  # finalizado: sin alerta
    # Sin pestaña Archivados (pedido de Edu, 2/12/2026): arriba cuántos hay de cada uno y para bajarlos en Excel.
    assert not any("Archivados" in t.label for t in at.tabs)
    assert any("No hay reportes en proceso" in i.value for i in at.info)
    at.button(key="nav_finalizados").click().run()
    assert [b for b in at.get("download_button") if "Todos los reportes (" in str(b.proto)]  # planilla de Excel
    assert any(b.key == "pdf_german_todos" for b in at.get("download_button"))  # y en PDF (Omar, 4/12/2026)
    _boton(at, "🗑️ Eliminar").click().run()
    _boton(at, "Sí, eliminar").click().run()
    assert len(registro.leer_pedidos()) == 1  # primero pregunta dos veces
    _boton(at, "Sí, eliminar para siempre").click().run()
    assert not at.exception and registro.leer_pedidos().empty
    # 👥 Por persona y 🔁 Faltantes repetidos (pedido de Edu, 7/12/2026).
    registro.guardar_pedido("Yesica Guzmán", "💡 Sugerencia", "Más bolsas")
    registro.guardar_pedido("Omar", "🚫 Faltante", "📦 TAFIROL DUO CPR X 10 · ID 44505")
    registro.guardar_pedido("Silvia", "🚫 Faltante", "📦 Tafirol Duo cpr x 10 · Stock actual 0")
    at.run()
    at.button(key="nav_recibidos").click().run()
    at.button(key="ir_general").click().run()
    at.segmented_control(key="general_filtro").set_value("persona").run()
    general = next(m.value for m in at.markdown if '<div class="vista-general">' in m.value)
    assert not at.exception and "👤 Yesica Guzmán · 1 reporte(s)" in general and "👤 Omar" in general
    at.segmented_control(key="general_filtro").set_value("repetidos").run()
    general = next(m.value for m in at.markdown if '<div class="vista-general">' in m.value)
    assert not at.exception and "TAFIROL DUO CPR X 10 · 2 veces" in general and "Omar, Silvia" in general
    at.segmented_control(key="general_filtro").set_value("sin_finalizar").run()


def test_bandeja_lista_con_urgente_primero_y_tocar_uno_cambia_el_detalle(tmp_path, monkeypatch):
    """Opción A (Edu, 27/12/2026): a un lado la lista (lo urgente primero), al otro el reporte elegido."""
    from lector import registro

    monkeypatch.setattr(registro, "ARCHIVO_PEDIDOS", tmp_path / "pedidos.csv")
    a = registro.guardar_pedido("Yessi", "🚫 Faltante", "No hay Tafirol", "Ventas")
    b = registro.guardar_pedido("Silvia", "⚠️ Incidencia", "La heladera marca 9 grados", "Ventas")
    c = registro.guardar_pedido("Claudia", "💡 Sugerencia", "Cartel de turnos", "Farmacéutica")
    registro.marcar_urgente(b["id"], True)
    at = AppTest.from_file(APP, default_timeout=60)
    at.secrets["clave_german"] = "roc"
    at.session_state["german_ok"] = True
    at.session_state["modo_german"] = True
    at.run()
    assert not at.exception
    filas = [x.key for x in at.button if (x.key or "").startswith("fila_")]
    assert filas[0] == f"fila_sel_{c['id']}" and len(filas) == 3  # como Gmail: la más nueva primera y queda elegida
    assert f"guardar_{c['id']}" in [x.key for x in at.button] and f"guardar_{a['id']}" not in [x.key for x in at.button]
    at.button(key=f"fila_{a['id']}").click().run()  # tocar otro: el detalle cambia
    assert not at.exception and f"guardar_{a['id']}" in [x.key for x in at.button]
    assert any(code.value == "No hay Tafirol" for code in at.code)
    assert [x.key for x in at.button if (x.key or "").startswith("fila_sel_")] == [f"fila_sel_{a['id']}"]


def test_bandeja_de_german_sin_clave_cargada_no_abre():
    at = AppTest.from_file(APP, default_timeout=60)
    at.query_params["seccion"] = "german"
    at.run()
    assert not at.exception and any("clave_german" in w.value for w in at.warning)


def test_swiss_muestra_instructivo_receta_electronica():
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.text_input(key="consulta_txt").input("swiss medical")
    at.button(key="btn_buscar").click().run()
    assert not at.exception
    # con la obra social nombrada entera, el instructivo está en el desplegable (no repetido como tarjeta)
    desplegable = next(e for e in at.expander if "Instructivo detallado de Swiss Medical" in e.label)
    assert "Trx Aprobada RE" in " ".join(m.value for m in desplegable.markdown)
    at.text_input(key="consulta_txt").input("swiss")
    at.button(key="btn_buscar").click().run()
    assert any("Instructivo: Swiss Medical" in m.value for m in at.markdown)


def test_pedido_para_german_con_codigo_escaneado_y_foto(monkeypatch):
    import seccion_german
    from lector import registro

    at = AppTest.from_file(APP, default_timeout=60)
    at.session_state["modo_german"] = True
    at.session_state["pedido_producto"] = "IBUPIRAC 600 x 10 (código 7790000000003)"  # como si se hubiera escaneado
    at.session_state["pedido_foto"] = registro.foto_chica(_png())
    at.run()
    tocar(at, "pedido_de", "Gastón").run()
    at.pills(key="pedido_tipo").set_value("🚫 Faltante").run()
    assert any("IBUPIRAC" in i.value for i in at.info)
    _boton(at, "Enviar el reporte a Germán").click().run()  # sin mensaje: alcanza con el producto
    assert not at.exception
    pedido = registro.leer_pedidos().iloc[0]
    assert pedido["mensaje"] == "📦 Producto: IBUPIRAC 600 x 10 (código 7790000000003)" and pedido["foto"]


def _png():
    import io

    from PIL import Image

    f = io.BytesIO()
    Image.new("RGB", (800, 600), "white").save(f, "PNG")
    return f.getvalue()


def test_contactos_en_un_desplegable_con_ventas_online():
    at = AppTest.from_file(APP, default_timeout=60).run()
    contactos = [e for e in at.get("popover") if any("Página oficial" in m.value for m in e.markdown)]  # Edu, 19/12/2026: en Accesos rápidos
    assert contactos and not at.exception
    textos = [m.value for m in contactos[0].markdown]
    assert any("Página oficial" in t for t in textos) and any("Sucursal Mitre" in t for t in textos)
    assert any('href="https://wa.me/5493856167711"' in t and "Ventas Online" in t for t in textos)
    assert any("mailto:canalesdigitales@fesquina.com.ar" in t for t in textos)


def test_quien_sos_de_gestion_de_precios_con_todo_el_personal():
    at = AppTest.from_file(APP, default_timeout=60)
    at.secrets["fotos_tienda"] = False
    at.session_state["modo_precios"] = True
    at.run()
    grupos = [p for p in at.pills if p.key and p.key.startswith("quien_precios_")]
    # Pedido de Edu (2/12): perfumería, caja, mostrador y al final Germán ROC con las farmacéuticas.
    assert [len(p.options) for p in grupos] == [4, 3, 4, 3]
    assert "Johana G." in grupos[0].options and "Blanca R." in grupos[1].options
    assert grupos[3].options == ["Germán ROC", "Claudia S.", "Fernanda C."]
    assert not [t for t in at.text_input if (t.key or "").startswith("pistola")]  # sin nombre, sin opciones
    next(p for p in grupos if "Johana G." in p.options).set_value("Johana").run()
    assert not at.exception
    assert at.session_state["quien_precios"] == "Johana"
    at.button(key="herr_notas").click().run()  # 📝 Notas para mejorar la app
    assert any("Lo manda **Johana Gallo · Perfumería**" in c.value for c in at.caption)


def test_andromaco_muestra_primero_el_codigo_del_bono():
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.text_input(key="consulta_txt").input("andromaco")
    at.button(key="btn_buscar").click().run()
    assert not at.exception
    assert any("Código de descuento Andrómaco" in m.value for m in at.markdown)
    assert "5050100100420246" in [c.value for c in at.code]


def test_pedido_de_reposicion_con_productos():
    from lector import registro

    at = AppTest.from_file(APP, default_timeout=60)
    at.session_state["modo_german"] = True
    at.run()
    tocar(at, "pedido_de", "Omar").run()
    at.pills(key="pedido_tipo").set_value("📦 Pedido de reposición").run()
    at.text_input(key="repo_nombre_0").input("Ácido bórico")
    at.text_input(key="repo_id_0").input("152691")
    at.text_input(key="repo_codigo_0").input("1000000047233")
    at.number_input(key="repo_cantidad_0").set_value(0)
    at.number_input(key="repo_no_encontrado_0").set_value(2)
    at.button(key="repo_agregar").click().run()
    assert any("Ácido bórico · ID 152691 · Cód. 1000000047233 · Stock actual 0 · Stock no encontrado 2" in m.value for m in at.markdown)
    at.text_input(key="repo_nombre_1").input("Tafirol Duo x 10")  # el segundo, sin tocar Agregar
    _boton(at, "Enviar el reporte a Germán").click().run()
    assert not at.exception
    assert registro.leer_pedidos().iloc[0]["mensaje"] == (
        "📦 Ácido bórico · ID 152691 · Cód. 1000000047233 · Stock actual 0 · Stock no encontrado 2\n📦 Tafirol Duo x 10")


def test_si_la_planilla_no_responde_el_reporte_no_se_pierde(monkeypatch):
    """Planilla de Google ocupada al mandar (Edu, 7/12/2026): aviso amable, no se borra nada y al reintentar sale."""
    from lector import registro

    at = AppTest.from_file(APP, default_timeout=60)
    at.session_state["modo_german"] = True
    at.run()
    tocar(at, "pedido_de", "Omar").run()
    at.pills(key="pedido_tipo").set_value("📦 Pedido de reposición").run()
    at.text_input(key="repo_nombre_0").input("Ácido bórico")
    at.button(key="repo_agregar").click().run()
    at.text_input(key="repo_nombre_1").input("Tafirol Duo x 10")
    verdadero = registro.guardar_pedido

    def ocupada(*a, **k):
        raise registro.PlanillaOcupada("cuota")

    monkeypatch.setattr(registro, "guardar_pedido", ocupada)
    _boton(at, "Enviar el reporte a Germán").click().run()
    assert not at.exception and any("planilla de Google está ocupada" in e.value for e in at.error)
    assert at.session_state["pedido_tipo"] == "📦 Pedido de reposición"
    assert len(at.session_state["repo_lista"]) == 1 and at.text_input(key="repo_nombre_1").value == "Tafirol Duo x 10"
    monkeypatch.setattr(registro, "guardar_pedido", verdadero)
    _boton(at, "Enviar el reporte a Germán").click().run()
    assert not at.exception and any("Reporte enviado" in s.value for s in at.success)
    assert registro.leer_pedidos().iloc[-1]["mensaje"].count("📦") == 2


def test_codigo_escaneado_llena_los_campos_de_reposicion():
    at = AppTest.from_file(APP, default_timeout=60)
    at.session_state["modo_german"] = True
    at.run()
    tocar(at, "pedido_de", "Omar").run()
    at.pills(key="pedido_tipo").set_value("📦 Pedido de reposición").run()
    at.session_state["escaneado"] = {"codigo": "4008976681861", "nombre": "FORTISIP MAX 350G", "id": "123"}
    at.run()
    assert not at.exception
    assert (at.text_input(key="repo_codigo_0").value, at.text_input(key="repo_nombre_0").value,
            at.text_input(key="repo_id_0").value) == ("4008976681861", "FORTISIP MAX 350G", "123")


def test_mandar_a_german_reclamo_de_haberes_y_menu_como_el_asistente():
    from lector import registro

    at = AppTest.from_file(APP, default_timeout=60)
    at.session_state["modo_german"] = True
    at.run()
    # Primero se elige quién hace el reporte; recién ahí aparecen las opciones (pedido de Edu, 2/12).
    assert not [p for p in at.pills if p.key == "pedido_tipo"]
    tocar(at, "pedido_de", "Omar").run()
    claves = [u.key for u in at.get("file_uploader") if "german" in u.key]
    assert claves == ["foto_german_0"]  # una sola 📷 al lado del mensaje, como en el Asistente
    assert at.button(key="av_pedido_de_reportes_Omar").label.endswith("Omar G.")
    at.pills(key="pedido_tipo").set_value("💰 Reclamo diferencias en haberes/hs extras").run()
    at.text_area(key="pedido_texto").input("Faltan 4 hs extras de noviembre").run()
    _boton(at, "Enviar el reporte a Germán").click().run()
    assert not at.exception
    pedido = registro.leer_pedidos().iloc[0]
    assert pedido["tipo"] == "💰 Reclamo diferencias en haberes/hs extras"
    assert pedido["mensaje"] == "Faltan 4 hs extras de noviembre"


def test_mandar_a_german_con_la_flecha_al_lado_del_mensaje():
    from lector import registro

    at = AppTest.from_file(APP, default_timeout=60)
    at.session_state["modo_german"] = True
    at.run()
    tocar(at, "pedido_de", "Omar").run()
    at.button(key="btn_pedido").click().run()  # nunca está apagado: si falta algo, avisa qué
    assert any("Todavía no se mandó" in w.value for w in at.warning)
    at.pills(key="pedido_tipo").set_value("💡 Sugerencia").run()
    # Ya elegido, el tipo queda en un desplegable y no hay ➤ en la caja (pedido de Edu, 4/12/2026).
    assert any("Sugerencia" in e.label and "cambiar" in e.label for e in at.expander)
    assert not [b for b in at.button if b.key == "btn_enviar_fila"]
    at.text_area(key="pedido_texto").input("Poner otro cesto en la vereda").run()
    at.button(key="btn_pedido").click().run()
    assert not at.exception
    assert registro.leer_pedidos().iloc[0]["mensaje"] == "Poner otro cesto en la vereda"


def test_asistente_arriba_y_secciones_desplegables():
    """Pedido de Edu (1/12/2026): el Asistente arriba de todo y debajo, como desplegables, Trazabilidad,
    Gestión de Precios y Pedidos para Germán. Cerrados no muestran su contenido."""
    at = AppTest.from_file(APP, default_timeout=60)
    at.run()
    assert not at.exception
    claves = [b.key for b in at.button]
    desplegables = [k for k in claves if k in ("btn_modo_trazabilidad", "btn_modo_precios", "btn_modo_german")]
    assert desplegables == ["btn_modo_trazabilidad", "btn_modo_precios", "btn_modo_german"]
    assert not [t for t in at.text_input if (t.key or "").startswith("pistola")]  # Precios cerrado
    abrir(at, "modo_precios").run()
    tocar(at, "quien_precios", "Johana").run()
    assert [b for b in at.button if b.key == "herr_mes"]  # el menú ¿Qué querés hacer?
    abrir(at, "modo_german").run()
    assert not at.session_state["modo_precios"]  # al abrir uno se cierra el otro (pedido de Edu, 2/12/2026)
    assert not [t for t in at.text_input if (t.key or "").startswith("pistola")]
    assert at.button(key="btn_modo_german").label == "📢📬 Reportes a Germán ROC"
    assert at.session_state["pedido_de"] == "Johana"  # la que se eligió en Precios sigue elegida (Edu, 4/12/2026)
    abrir(at, "modo_precios").run()
    assert [b for b in at.button if b.key == "herr_mes"]  # el menú de Precios (con el lector arriba, 5/12)
    assert at.text_input(key="consulta_txt")  # el buscador del Asistente sigue arriba


def test_bandeja_de_german_separa_cada_dato_para_copiar():
    import seccion_german

    productos, resto = seccion_german.partir_mensaje(
        "📦 TAFIROL DUO CPR X 10 · ID 0000044505 · Cód. 7790375270331 · Stock actual 0 · urgente\n"
        "📦 (sin nombre) · Cód. 7790000000003\nLo piden a la tarde"
    )
    assert productos[0] == dict(nombre="TAFIROL DUO CPR X 10", id="0000044505", codigo="7790375270331",
                                otros="Stock actual 0 · urgente")
    assert productos[1] == dict(nombre="", id="", codigo="7790000000003", otros="")
    assert resto == "Lo piden a la tarde"
    productos, resto = seccion_german.partir_mensaje("Falta en góndola\n📦 Producto: IBUPIRAC 600 x 10 (código 7790000000003)")
    assert productos == [dict(nombre="IBUPIRAC 600 x 10", id="", codigo="7790000000003", otros="")]
    assert resto == "Falta en góndola"
    assert seccion_german.partir_mensaje("Faltan 4 hs extras") == ([], "Faltan 4 hs extras")


def test_reporte_enviado_con_cartel_animado():
    from lector import registro

    at = AppTest.from_file(APP, default_timeout=60)
    at.session_state["modo_german"] = True
    at.run()
    tocar(at, "pedido_de", "Omar").run()
    at.pills(key="pedido_tipo").set_value("💡 Sugerencia").run()
    at.text_area(key="pedido_texto").input("Otro cesto").run()
    _boton(at, "Enviar el reporte a Germán").click().run()
    assert not at.exception and len(registro.leer_pedidos()) == 1
    # El cartel se dibuja una sola vez, con la frase, y dura menos de 3 segundos.
    cartel = [h for h in at.get("iframe") if "listo-caja" in str(h.proto) and "AVISO = null" not in str(h.proto)]
    # Con el nombre de quien lo mandó (pedido de Edu, 2/12): "Omar! Quedó grabado con éxito el reporte a Germán".
    assert len(cartel) == 1 and "Omar G.!" in str(cartel[0].proto) and "el reporte a Germ" in str(cartel[0].proto)
    assert "2600" in str(cartel[0].proto)
    at.run()
    assert not [h for h in at.get("iframe") if "listo-caja" in str(h.proto) and "AVISO = null" not in str(h.proto)]


def test_reportes_a_german_al_final_de_precios_para_quien_entra_solo_a_precios():
    at = AppTest.from_file(APP, default_timeout=60)
    at.secrets["fotos_tienda"] = False
    at.session_state["solo_precios"] = True
    at.run()
    assert not at.exception
    assert at.button(key="btn_modo_german").label == "📢📬 Reportes a Germán ROC"


def test_registros_agrupados_por_dia(tmp_path, monkeypatch):
    from datetime import timedelta

    from lector import registro

    monkeypatch.setattr(registro, "ARCHIVO", tmp_path / "registros.csv")
    hoy = registro.ahora()
    f = lambda d: (hoy - timedelta(days=d)).strftime(registro.FORMATO_FECHA)
    registro.guardar([dict(gtin="07795312020770", serie=s, usuario="Omar", fecha_registro=fecha)
                      for s, fecha in (("V1", "15/10/2020 10:00:00"), ("A1", f(1)), ("A2", f(1)), ("H1", f(0)))])
    at = AppTest.from_file(APP, default_timeout=60).run()
    elegir(at, "Omar").run()
    at.segmented_control(key="ver_grabado").set_value("👥 Todo el equipo").run()
    etiquetas = [e.label for e in at.tabs[1].expander]
    assert etiquetas == ["📅 Hoy (1)", "📅 Ayer (2)", "📅 Jueves 15/10/2020 (1)"]


def test_carteles_con_nombre_y_error_en_rojo():
    import animacion

    persona = {"nombre": "Yessi", "img": "", "emoji": ""}
    assert animacion.titulo_y_texto({"tipo": "ok", "texto": "Se grabaron 3 archivos"}, persona) == ("Yessi!", "Se grabaron 3 archivos")
    assert animacion.titulo_y_texto({"tipo": "error", "texto": "Hubo un error en la foto"}, persona) == (
        "Yessi,", "hubo un error en la foto")
    assert animacion.titulo_y_texto({"tipo": "ok", "texto": "listo"}, None) == ("", "Listo")



def test_clave_apenas_tocan_el_dibujo(tmp_path, monkeypatch):
    """Claudia, Fernanda y Germán: al tocar su dibujo se abre la ventanita de la clave (pedido de Edu, 2/12/2026)."""
    from lector import registro

    monkeypatch.setattr(registro, "ARCHIVO", tmp_path / "registros.csv")
    at = AppTest.from_file(APP, default_timeout=60)
    at.secrets["clave_farmaceuticas"] = "farma"
    at.secrets["clave_german"] = "roc"
    at.run()
    elegir(at, "Claudia").run()
    assert "clave_dialogo_farmaceutica_ok" in [t.key for t in at.text_input]  # se abrió la ventanita
    # AppTest no corre la ventanita sola (en el navegador sí, probado): se usa la caja de abajo, que es igual.
    at.text_input(key="clave_farmaceutica_ingresada").input("farma").run()  # entra sola, sin Entrar
    assert not at.exception and at.session_state["farmaceutica_ok"]
    assert at.tabs[0].label == "📝 A Registrar" and at.tabs[2].label == "📦 Archivados"

    abrir(at, "modo_precios").run()
    tocar(at, "quien_precios", "Germán").run()
    assert not [t for t in at.text_input if (t.key or "").startswith("pistola")]  # sin clave, no entra
    assert "clave_dialogo_german_ok" in [t.key for t in at.text_input]
    at.text_input(key="clave_precios_german_ok").input("mal").run()
    assert not at.error  # mientras escribe no avisa nada
    at.button(key="entrar_clave_precios_german_ok").click().run()
    assert any("Clave incorrecta" in e.value for e in at.error)
    at.text_input(key="clave_precios_german_ok").input("roc").run()  # entra sola
    assert not at.exception and at.session_state["german_ok"]
    assert [b for b in at.button if b.key == "herr_mes"]


def test_volver_a_registrar_desde_archivados(tmp_path, monkeypatch):
    from lector import registro

    monkeypatch.setattr(registro, "ARCHIVO", tmp_path / "registros.csv")
    registro.guardar([dict(gtin="07795312020770", serie=s, usuario="Omar") for s in ("A1", "A2")])
    registro.marcar_revisados([("07795312020770", "A1"), ("07795312020770", "A2")], "Claudia")
    registro.archivar_revisados()
    at = AppTest.from_file(APP, default_timeout=60).run()
    elegir(at, "Claudia").run()
    at.selectbox(key="volver_pend").select_index(0).run()  # el más nuevo primero: A2
    at.button(key="btn_volver").click().run()
    assert not at.exception
    assert list(registro.leer()["serie"]) == ["A2"] and (registro.leer()["revisado_por"] == "").all()
    assert list(registro.leer_mes(registro.meses_archivados()[0])["serie"]) == ["A1"]


def test_fotos_de_iphone_heic_se_pueden_leer():
    """Las fotos HEIC del iPhone se abren como cualquier JPG (pedido de Edu, 2/12/2026)."""
    import io

    import pytest
    from PIL import Image

    pillow_heif = pytest.importorskip("pillow_heif")
    import lector  # noqa: F401  (registra el lector de HEIC)
    from lector.imagen import abrir

    buf = io.BytesIO()
    pillow_heif.from_pillow(Image.new("RGB", (40, 30), "white")).save(buf, format="HEIF")
    img = abrir(io.BytesIO(buf.getvalue()))
    assert img.size == (40, 30)


def test_contrasena_entra_sola_sin_apretar_entrar():
    """Apenas la contraseña está bien, entra sola; si está mal y no tocó Entrar, no muestra error (Edu, 2/12/2026)."""
    at = AppTest.from_file(APP, default_timeout=60)
    at.secrets["clave_app"] = "mitre123"
    at.secrets["entran_todos_los_perfiles"] = True
    at.run()
    at.text_input(key="clave_ingresada").input("mitre").run()  # todavía escribiendo
    assert not at.error and not [t for t in at.text_input if t.key == "consulta_txt"]
    at.text_input(key="clave_ingresada").input("mitre123").run()  # sin tocar Entrar
    assert not at.exception and _personas(at, "activa_entrada")  # entró: ¿Quién sos? (Edu, 7/12/2026)


def _padron_de_prueba(monkeypatch, clave="prueba", mes=None, cargas=None):
    from lector import padron

    mes = mes or padron.mes_en_curso()

    listas = {"OSDOP": [padron.codigo("20111222", clave)], "OSDOP Monotributo": [padron.codigo("30111222", clave)],
              "Cobertura especial": [padron.codigo("20111222", clave)], "ISSPSE": [padron.codigo("27111222", clave)]}
    datos = {"listas": listas, "meses": {n: mes for n in listas}, "mes": mes,
             "controles": {n: padron.control(clave) for n in listas}}
    if cargas is not None:
        datos["cargas"] = cargas
    monkeypatch.setattr(padron, "leer", lambda *a, **k: datos)
    # La app recarga los módulos la primera vez que corre en el proceso (app.py, "recargar módulos") y eso borraría el
    # reemplazo de padron.leer; marcándolos como ya cargados, la prueba anda aunque sea la primera en abrir la app.
    _marcar_modulos_cargados(monkeypatch)


def _marcar_modulos_cargados(monkeypatch):
    import importlib

    for nombre in ("personal", "consultas", "ofertas", "proveedores", "precios", "cajones", "catalogo", "ayuda",
                   "vademecum", "padron", "matriculas", "carteles"):
        modulo = importlib.import_module(f"lector.{nombre}")
        monkeypatch.setattr(modulo, "_version_cargada", Path(modulo.__file__).stat().st_mtime, raising=False)


def _buscar_dni(texto):
    at = AppTest.from_file(APP, default_timeout=60)
    at.secrets["padron_clave"] = "prueba"
    at.run()
    at.text_input(key="consulta_txt").input(texto)
    at.button(key="btn_buscar").click().run()
    assert not at.exception
    return " ".join(m.value for m in at.markdown)


def test_dni_cartel_afiliado_osdop_activo(monkeypatch):
    _padron_de_prueba(monkeypatch)
    texto = _buscar_dni("dni 20111222")
    assert "OSDOP Cobertura Especial · OSDOP Afiliados Generales" in texto


def test_dni_cartel_monotributista(monkeypatch):
    _padron_de_prueba(monkeypatch)
    assert "DNI 30111222: OSDOP Monotributista" in _buscar_dni("30111222")


def test_dni_cartel_isspse_es_medico(monkeypatch):
    _padron_de_prueba(monkeypatch)
    assert "afiliado ISSPSE con convenio" in _buscar_dni("issp 27111222")


def test_dni_cartel_no_esta_en_la_base(monkeypatch):
    _padron_de_prueba(monkeypatch)
    texto = _buscar_dni("dni 12345678")
    assert "no está en la base de datos" in texto and "OSDOP" in texto and "ISSPSE" in texto


def test_dni_y_medicamento_cruza_cobertura_especial_con_osdop(monkeypatch):
    """22/12/2026: DNI + medicamento. Padrón de mentira con clave de prueba (20111222: afiliado + especial)."""
    _padron_de_prueba(monkeypatch)
    texto = _buscar_dni("20111222 sintrom 4 mg comp x 20")
    assert "se puede cubrir como CRÓNICO" in texto and "Crónicos del 70 %" in texto
    assert "confirmá la autorización en Zafiro" in texto
    texto = _buscar_dni("dni 30111222 sintrom 4 mg comp x 20")  # monotributista, sin cobertura especial
    assert "Cobertura General del 40 %" in texto and "no figura en Cobertura especial" in texto
    assert "CRÓNICO" not in texto
    texto = _buscar_dni("dni 12345678 sintrom 4 mg comp x 20")  # no es afiliado
    assert "no figura como afiliado" in texto
    texto = _buscar_dni("20111222 medicamentoinventadoxyz")
    assert "OSDOP NO cubre" in texto


def test_dni_no_figura_dice_el_mes_del_padron(monkeypatch):
    from lector import padron

    _padron_de_prueba(monkeypatch)
    texto = _buscar_dni("dni 12345678")
    assert f"no figura en el padrón de {padron.mes_en_curso()}" in texto


def test_dni_muestra_mes_y_fecha_de_carga_tambien_si_no_figura(monkeypatch):
    _padron_de_prueba(monkeypatch, mes="enero 2027", cargas={"OSDOP": "31/12/2026", "ISSPSE": ""})
    for texto in ("dni 12345678", "dni 20111222"):
        t = _buscar_dni(texto)
        assert "Padrón OSDOP</b> enero 2027 · cargado el 31/12/2026" in t
        assert "Padrón ISSPSE</b> enero 2027 · fecha de carga no anotada" in t


def test_isspse_viejo_avisa_suave_hasta_el_dia_10_y_con_alerta_despues(monkeypatch):
    from datetime import date
    from lector import padron
    _padron_de_prueba(monkeypatch, mes="diciembre 2026", cargas={})
    monkeypatch.setattr(padron, "mes_en_curso", lambda hoy=None: "enero 2027")
    monkeypatch.setattr(padron, "hoy_argentina_fecha", lambda: date(2027, 1, 5))
    t = _buscar_dni("dni 12345678")
    assert "llega en estos días" in t and "⚠️ <b>Padrón ISSPSE" not in t
    monkeypatch.setattr(padron, "hoy_argentina_fecha", lambda: date(2027, 1, 11))
    assert "⚠️ <b>Padrón ISSPSE" in _buscar_dni("dni 12345678")


def _avisos_dni(texto):
    at = AppTest.from_file(APP, default_timeout=60)
    at.secrets["padron_clave"] = "prueba"
    at.run()
    at.text_input(key="consulta_txt").input(texto)
    at.button(key="btn_buscar").click().run()
    return " ".join(w.value for w in at.warning)


def test_dni_avisa_si_el_padron_no_es_del_mes_en_curso(monkeypatch):
    _padron_de_prueba(monkeypatch, mes="enero 2000")
    assert "Falta cargar el padrón de OSDOP" in _avisos_dni("dni 20111222")


def test_dni_sin_aviso_con_padron_del_mes(monkeypatch):
    _padron_de_prueba(monkeypatch)
    assert "Falta cargar" not in _avisos_dni("dni 20111222")


def test_cobertura_si_y_no_en_cartel():
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.text_input(key="consulta_txt").input("sertal perlas vale salud")
    at.button(key="btn_buscar").click().run()
    assert any("SÍ · Vale Salud cubre SERTAL PERLAS: 20 %" in m.value for m in at.markdown)
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.text_input(key="consulta_txt").input("buscapina vale salud")
    at.button(key="btn_buscar").click().run()
    assert any("Vale Salud NO cubre BUSCAPINA" in m.value for m in at.markdown)


def test_obra_social_por_sucursal_con_aviso():
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.text_input(key="consulta_txt").input("scis bolivia")
    at.button(key="btn_buscar").click().run()
    texto = " ".join(m.value for m in at.markdown)
    assert "SCIS NO se trabaja en Bolivia" in texto and "Germán (ROC)" in texto


def _pami_de_prueba(monkeypatch):
    from lector import alfabeta
    from tests.test_alfabeta import SINGULAIR, CLINAL

    import streamlit as st

    st.cache_data.clear()  # otra prueba pudo dejar guardada una respuesta vacía de AlfaBeta
    st.cache_resource.clear()  # alfabeta_de ahora se guarda sin pickle (cache_objetos, 4/12/2026)
    paginas = {"singulair": SINGULAIR, "clinal": CLINAL}
    monkeypatch.setattr(alfabeta, "pedir", lambda marca: alfabeta.leer_pagina(paginas[alfabeta.slug(marca)], marca)
                        if alfabeta.slug(marca) in paginas else None)


def _buscar(texto):
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.text_input(key="consulta_txt").input(texto)
    at.button(key="btn_buscar").click().run()
    assert not at.exception
    return " ".join(m.value for m in at.markdown)


def test_pami_cartel_si_no_y_sin_dato(monkeypatch):
    _pami_de_prueba(monkeypatch)
    assert "SÍ · PAMI cubre SINGULAIR 10 mg comp.x 30: el afiliado paga $ 36.828,50" in _buscar("singulair 10 pami")
    assert "SÍ · PAMI cubre SINGULAIR" in _buscar("singulair pami")
    assert "PAMI NO cubre SINGULAIR 5" in _buscar("singulair 5 pami")
    assert "PAMI NO cubre CLINAL" in _buscar("clinal pami")
    assert "No pude consultar PAMI" in _buscar("inventadol pami")

def test_cada_uno_cambia_su_dibujo_y_apodo_hasta_2_veces_por_dia(tmp_path, monkeypatch):
    """✏️ Mi dibujo y apodo (pedido de Edu, 2/12/2026): galería o armar el suyo, apodo, máximo 2 cambios por día."""
    import avatar_propio
    import quien_sos
    from lector import registro

    monkeypatch.setattr(registro, "ARCHIVO", tmp_path / "registros.csv")
    monkeypatch.setattr(registro, "ARCHIVO_AVATARES", tmp_path / "avatares.csv")
    avatar_propio._elegidos_cache.clear()
    usuarios = quien_sos.cargar_usuarios()
    opciones = avatar_propio.galeria("Yessi", usuarios["Yessi"])
    assert 5 <= len(opciones) <= 9 and all(avatar_propio.svg(r).startswith("<svg") for r in opciones)
    assert avatar_propio.galeria("Omar", usuarios["Omar"])  # también quien tiene emoji

    at = AppTest.from_file(APP, default_timeout=60).run()
    elegir(at, "Yessi").run()
    at.button(key="lapiz_pop_Yessi").click().run()  # el ✏️ abre una ventana (Edu, 4/12/2026)
    claves = [b.key for b in at.button]
    assert any(k and k.startswith("av_g_Yessi_") for k in claves)
    next(b for b in at.button if b.key and b.key.startswith("av_g_Yessi_")).click().run()
    assert not at.exception and registro.cambios_de_hoy("Yessi") == 1
    assert "svg_propio" in avatar_propio.con_propios(usuarios)["Yessi"]
    at.button(key="lapiz_pop_Yessi").click().run()
    at.text_input(key="av_apodo_Yessi").input("Yesita")
    at.button(key="av_guardar_apodo_Yessi").click().run()
    assert registro.cambios_de_hoy("Yessi") == 2
    assert at.button(key="av_usuario_Yessi").label == "Yesica G."
    assert avatar_propio.con_propios(usuarios)["Yessi"]["boton"] == "Yesica G."  # el nombre no cambia
    at.button(key="lapiz_pop_Yessi").click().run()
    assert not any(b.key and b.key.startswith("av_g_Yessi_") for b in at.button)  # ya hizo los 2 del día
    assert any("2 veces hoy" in i.value for i in at.info)
    assert not registro.guardar_avatar("Yessi", {"emoji": "😎"})
    avatar_propio._elegidos_cache.clear()


def test_filtro_que_es_agrupa_en_4():
    """Filtro de la bandeja (pedido de Edu, 2/12/2026): 4 grupos; los tipos viejos van a Otros tipos de reclamos."""
    import seccion_german as g

    assert list(g.GRUPOS) == ["🚫 Faltantes / diferencia de stock", "📦 Pedido de reposición", "🧴 Pedido reposición insumos",
                              "💰 Diferencias en haberes / hs extras", "🧾 Datos clientes Zafiro",
                              "📝 Otros tipos de reclamos"]
    assert g.grupo_de("🧾 Datos clientes Zafiro") == "🧾 Datos clientes Zafiro"  # Edu, 4/12/2026
    assert g.grupo_de("🚫 Faltante") == "🚫 Faltantes / diferencia de stock"
    assert g.grupo_de("🧴 Pedido reposición insumos") == "🧴 Pedido reposición insumos"
    assert g.grupo_de("⚠️ Incidencia") == g.grupo_de("💡 Sugerencia") == "📝 Otros tipos de reclamos"


def _con_perfiles():
    at = AppTest.from_file(APP, default_timeout=60)
    at.secrets.update(clave_app="mostra", clave_farmaceuticas="farma", clave_german="roc", clave_omar="omar1",
                      clave_precios="perfu", clave_lista_precios="precios", entran_todos_los_perfiles=True)
    return at.run()


PRIMERO = {"mostra": "Yessi", "farma": "Claudia", "perfu": "Johana"}


def _entrar(at, clave, quien=None):
    """Pone la contraseña y, si el perfil pregunta "¿Quién sos?" (Edu, 7/12/2026), elige a `quien`."""
    at.text_input(key="clave_ingresada").input(clave).run()
    assert not at.exception
    if [p for p in at.pills if (p.key or "").startswith("activa_entrada_")]:
        tocar(at, "activa_entrada", quien or PRIMERO[clave]).run()
        assert not at.exception
    return at


def _personas_traz(at):
    return [o for p in at.pills if (p.key or "").startswith("usuario_") for o in p.options]


def test_perfil_mostrador_no_ve_farmaceuticas_ni_bandeja():
    """Pedido de Edu (4/12/2026): cada contraseña abre la app con lo de su perfil."""
    at = _entrar(_con_perfiles(), "mostra")
    assert any("Entraste como" in t and "Mostrador" in t for t in [getattr(m, "value", None) or m.label for m in list(at.markdown) + list(at.expander)])  # con su ícono (4/12)
    assert [t for t in at.text_input if t.key == "consulta_txt"]  # Asistente
    assert not any("Claudia" in o or "Fernanda" in o for o in _personas_traz(at))
    abrir(at, "modo_german").run()
    assert not at.exception and not [t for t in at.tabs if "Bandeja" in t.label]


def test_perfil_farmaceuticas_abre_trazabilidad_sin_otra_clave():
    at = _entrar(_con_perfiles(), "farma", "Claudia")
    assert at.session_state["modo_trazabilidad"] and at.session_state["farmaceutica_ok"]
    assert not at.exception and "📝 A Registrar" in [t.label for t in at.tabs]


def test_perfil_german_abre_su_bandeja():
    at = _entrar(_con_perfiles(), "roc")
    assert any(", Germán!" in m.value for m in at.markdown)  # 30/12: el saludo de la hora arriba de todo (antes "Hola, Germán" en la bandeja)


def test_perfil_omar_ve_validar_sin_otra_clave():
    at = _entrar(_con_perfiles(), "omar1")
    abrir(at, "modo_entrada").run()  # 📥 Bandeja de entrada (Edu, 11/12/2026): Validar ya no está en Trazabilidad
    assert not at.exception
    assert any("Validar borradores" in str(e.label) for e in at.expander) or any("Validar" in m.value for m in at.markdown)
    assert "clave_validar_txt" not in [t.key for t in at.text_input]
    abrir(at, "modo_trazabilidad").run()
    assert at.session_state["usuario"] == "Omar"  # ya queda elegido él (Edu, 4/12/2026)
    assert "✅ Validar" not in [t.label for t in at.tabs]


def test_perfil_omar_menu_en_el_orden_pedido():
    from perfiles import orden

    assert orden("Omar") == ["asistente", "precios", "entrada", "tablero", "organigrama", "marcaje", "perfil", "reportes", "trazabilidad"]
    assert "entrada" not in orden("Mostrador")  # los demás perfiles no la ven


def test_perfil_mostrador_no_ve_validar_y_salir_pide_la_clave():
    at = _entrar(_con_perfiles(), "mostra", "Yessi")  # Omar ya no está en el perfil Mostrador (Edu, 4/12/2026)
    abrir(at, "modo_trazabilidad").run()
    assert "✅ Validar" not in [t.label for t in at.tabs]
    at.button(key="salir_perfil").click().run()
    assert "clave_ingresada" not in [t.key for t in at.text_input]  # primero pregunta si está seguro
    at.button(key="salir_no").click().run()
    assert at.session_state["entro"]
    at.button(key="salir_perfil").click().run()
    at.button(key="salir_si").click().run()
    assert "clave_ingresada" in [t.key for t in at.text_input]
    at.text_input(key="clave_ingresada").input("mostra").run()  # al volver a entrar, pregunta de nuevo quién es
    assert _personas(at, "activa_entrada") and "consulta_txt" not in [t.key for t in at.text_input]


def test_perfil_farmaceuticas_quien_sos_al_entrar_solo_ellas():
    """Pedido de Edu (7/12/2026): al poner la contraseña, primero ¿Quién sos? con las personas del perfil."""
    at = _con_perfiles()
    at.text_input(key="clave_ingresada").input("farma").run()
    entrada = _personas(at, "activa_entrada")
    assert any("Claudia" in o for o in entrada) and not any("Omar" in o for o in entrada)
    assert "consulta_txt" not in [t.key for t in at.text_input]  # hasta elegir, nada más
    tocar(at, "activa_entrada", "Fernanda").run()
    at.button(key="chat_flotante").click().run()  # Edu, 27/12/2026: se reporta por el chat flotante
    assert not at.exception and at.session_state["chat_g_abierto"] and at.session_state["chat_g_persona"].startswith("Fernanda")


def test_perfil_mostrador_solo_ve_a_los_de_mostrador():
    at = _con_perfiles()
    at.text_input(key="clave_ingresada").input("mostra").run()
    entrada = _personas(at, "activa_entrada")
    assert entrada and not any(n in o for o in entrada for n in ("Claudia", "Fernanda", "Johana", "Blanca", "Germán"))


def test_perfil_mostrador_ve_solo_lo_suyo_en_lo_grabado(tmp_path, monkeypatch):
    """Regla de Edu (7/12/2026): trazabilidad la ven solo las farmacéuticas; el mostrador, solo lo que subió."""
    from lector import registro

    monkeypatch.setattr(registro, "ARCHIVO", tmp_path / "registros.csv")
    registro.guardar([dict(gtin="07795312020770", serie="DE_OMAR", usuario="Omar"),
                      dict(gtin="07795312020770", serie="DE_SILVIA", usuario="Silvia")])
    at = _entrar(_con_perfiles(), "mostra", "Silvia")
    assert not at.exception and not [s for s in at.segmented_control if s.key == "ver_grabado"]
    codigos = [c.value for t in at.tabs for c in t.code]
    assert "DE_SILVIA" in codigos and "DE_OMAR" not in codigos


def _personas(at, prefijo):
    return [o for p in at.pills if (p.key or "").startswith(prefijo) for o in p.options]


def test_perfil_omar_ve_todo_sin_otras_claves():
    """Pedido de Edu (4/12/2026): Omar entra con su contraseña y ve todo, sin que se le pida otra."""
    at = _entrar(_con_perfiles(), "omar1")
    assert not at.exception  # Omar ya no cambia de usuario (Edu, 19/12): A Registrar es de las farmacéuticas, en su link
    abrir(at, "modo_trazabilidad").run()
    assert not at.exception  # Omar ya no cambia de usuario (Edu, 19/12): A Registrar es de las farmacéuticas, en su link
    abrir(at, "modo_german").run()
    etiquetas = [t.label for t in at.tabs]
    assert "📢 Hacer un reporte" in etiquetas and "clave_german_txt" not in [t.key for t in at.text_input]


def test_perfil_german_precios_ya_elegido_y_sin_trazabilidad():
    at = _entrar(_con_perfiles(), "roc")
    abrir(at, "modo_precios").run()
    assert not at.exception and not _personas(at, "quien_precios")  # no elige dibujo
    assert at.button(key="lapiz_pop_Germán_arriba")  # su lápiz arriba (18/12: sin botón de nombre), sin Cambiar de usuario (7/12/2026)
    assert "btn_modo_trazabilidad" not in [b.key for b in at.button] and "ir_modo_trazabilidad" not in [b.key for b in at.button]


def test_perfil_perfumeria_precios_y_reportes_con_sus_dibujos():
    at = _con_perfiles()
    at.text_input(key="clave_ingresada").input("perfu").run()
    entrada = _personas(at, "activa_entrada")
    assert any("Johana" in o for o in entrada) and any("Blanca" in o for o in entrada) and any("Gastón" in o for o in entrada)
    assert not any(n in o for o in entrada for n in ("Claudia", "Germán", "Omar", "Silvia"))
    tocar(at, "activa_entrada", "Johana").run()
    assert at.session_state["modo_precios"] and at.session_state["quien_precios"] == "Johana"
    assert any("Perfu, Caja, Repo y Mantenimiento" in (getattr(m, "value", None) or m.label) for m in list(at.markdown) + list(at.expander))
    assert [t for t in at.text_input if t.key == "consulta_txt"]  # también el Asistente
    at.button(key="chat_flotante").click().run()  # Edu, 27/12/2026: se reporta por el chat flotante
    assert not at.exception and at.session_state["chat_g_abierto"] and at.session_state["chat_g_persona"].startswith("Johana")


def test_perfu_gaston_no_ve_precios():
    """Edu (4/12/2026): Precios solo para Perfumería y Caja; Gastón y Analía van a Reportes y al Asistente."""
    at = _entrar(_con_perfiles(), "perfu", "Gastón")
    assert not at.exception
    claves = [b.key for b in at.button]
    assert "btn_modo_precios" not in claves and "ir_modo_precios" not in claves and "btn_modo_german" not in claves  # el chat flotante reemplaza Reportar a Germán


def test_perfil_mostrador_abre_trazabilidad_primero():
    """Pedido de Edu (4/12/2026), y desde el 7/12/2026 el Asistente va primero en todos los perfiles."""
    import perfiles

    at = _entrar(_con_perfiles(), "mostra")
    assert at.session_state["modo_trazabilidad"]
    # 17/12/2026 (Edu): con su nombre, lo primero es Trazabilidad; después Asistente, Reportes y Equipo TI.
    assert perfiles.orden("Mostrador") == ["trazabilidad", "asistente", "reportes", "ti"]
    assert perfiles.orden("Farmacéuticas") == ["trazabilidad", "asistente", "reportes", "ti"]
    assert perfiles.orden("Repo y Mantenimiento") == ["asistente", "reportes", "ti"]
    assert perfiles.orden("Germán") == ["reportes", "tablero", "organigrama", "asistente", "precios", "perfil"]  # Edu, 27/12/2026: Germán ROC ve las opiniones de clientes
    perfu = "Perfu, Caja, Repo y Mantenimiento"  # Edu, 14/12/2026: Precios (escáner) primero, después el Asistente
    assert perfiles.orden(perfu)[:3] == ["precios", "asistente", "reportes"]
    assert all(perfiles.orden(n)[0] == "asistente" for n in [*perfiles.PERFILES, None] if n not in (perfu, "Escáner de Precios", "Mostrador", "Farmacéuticas", "Germán"))


def test_a_registrar_dias_atrasados_en_rojo_y_filtros_al_final(tmp_path, monkeypatch):
    """Días con más de 2 días sin revisar, en rojo; Quién lo subió y Buscar en 🧰 al final (Edu, 4/12/2026)."""
    from datetime import timedelta

    from lector import registro

    monkeypatch.setattr(registro, "ARCHIVO", tmp_path / "registros.csv")
    h = registro.ahora()
    registro.guardar([dict(fecha_registro=(h - timedelta(days=d)).strftime(registro.FORMATO_FECHA), gtin="0779",
                           serie=f"S{d}", usuario="Yessi") for d in (5, 0)])
    at = AppTest.from_file(APP, default_timeout=60).run()
    elegir(at, "Claudia").run()
    assert not at.exception
    dias = [e.label for e in at.expander if e.label.startswith("📅")]
    assert dias[0] == "📅 Hoy (1)" and dias[1].endswith("· ⏰ 5 días")
    assert any(e.label.startswith("🧰 Más herramientas de trazabilidad") for e in at.expander)
    assert any(b.label == "Descargar trazabilidad a Excel" for b in at.get("download_button"))
    # Imprimir y PDF de la misma tabla (Omar, 4/12/2026)
    assert any(b.key == "pdf_traza_pend" for b in at.get("download_button"))
    at.button(key="imprimir_traza_pend").click().run()
    assert not at.exception and any("contentWindow.print()" in str(getattr(e.proto, "srcdoc", "")) for e in at.get("iframe"))
    at.text_input(key="buscar_pend").input("S5").run()
    assert any("1 registro(s) para revisar" in m.value for m in at.markdown)


def test_perfil_omar_entra_como_omar_en_todo_y_ti_grande_en_farmaceuticas():
    """Pedido de Edu (4/12/2026): con su contraseña, Omar ya queda elegido en todas las secciones."""
    at = _entrar(_con_perfiles(), "omar1")
    abrir(at, "modo_trazabilidad").run()
    assert not at.exception and at.session_state["usuario"] == "Omar"
    assert at.session_state["usuario"] == "Omar"  # Edu, 19/12: el avatar abre ✏️ y 🔄 también en Omar
    at = _entrar(_con_perfiles(), "farma", "Claudia")
    abrir(at, "modo_trazabilidad").run()
    at.button(key="btn_ir_menu").click().run()  # en el menú principal está Equipo TI grande
    assert any("Equipo" in m.value and "TI" in m.value for m in at.markdown)
    assert at.button(key="cambio_activa_arriba_Fernanda").label == "Fernanda C."  # la otra, en 🔄 Cambiar de usuario
    at.button(key="cambio_activa_arriba_Fernanda").click().run()
    abrir(at, "modo_trazabilidad").run()
    assert at.session_state["usuario"] == "Fernanda" and at.button(key="lapiz_pop_Fernanda_arriba")


def test_persona_elegida_queda_en_todas_las_secciones_hasta_salir():
    """Pedido de Edu (7/12/2026): la persona se elige al entrar y queda en todas las secciones hasta Salir."""
    at = _entrar(_con_perfiles(), "mostra", "Yessi")
    at.button(key="chat_flotante").click().run()  # Edu, 27/12/2026: se reporta por el chat flotante
    assert not at.exception and at.session_state["chat_g_abierto"] and at.session_state["chat_g_persona"].startswith("Yesi")
    abrir(at, "modo_trazabilidad").run()
    assert at.session_state["usuario"] == "Yessi"
    at.button(key="cambio_activa_arriba_Silvia").click().run()  # cambia de usuario arriba: cambia en todas
    assert at.session_state["persona_activa"] == "Silvia"
    assert any("Entraste como" in t and "Mostrador" in t for t in [getattr(m, "value", None) or m.label for m in list(at.markdown) + list(at.expander)])  # tarjeta con su dibujo (18/12)


def test_cada_seccion_es_su_pagina_con_accesos_abajo():
    """Pedido de Edu (7/12/2026): al abrir una sección se ve sola, con el Asistente arriba y abajo dos cuadros
    con las otras secciones del perfil y 🏠 Menú principal."""
    at = _entrar(_con_perfiles(), "mostra", "Yessi")
    claves = [b.key for b in at.button]
    assert at.session_state["modo_trazabilidad"] and "consulta_txt" in [t.key for t in at.text_input]
    assert "btn_modo_precios" not in claves and "btn_modo_german" not in claves  # las otras no se ven arriba
    assert [k for k in claves if (k or "").startswith("ir_modo_")] == ["ir_modo_german"]  # sin Precios (17/12)
    abrir(at, "modo_german").run()
    claves = [b.key for b in at.button]
    assert [k for k in claves if (k or "").startswith("ir_modo_")] == ["ir_modo_trazabilidad"]
    at.button(key="btn_ir_menu").click().run()
    claves = [b.key for b in at.button]
    assert all(f"menu_modo_{c}" in claves for c in ("trazabilidad",))  # inicio limpio: los grandes no se dibujan, están en el ☰
    assert not [k for k in claves if (k or "").startswith("ir_modo_")] and "btn_ir_menu" not in claves


def test_german_tilda_urgente_y_lo_ve_en_urgentes_sin_finalizar(tmp_path, monkeypatch):
    """Pedido de Edu (4/12/2026): en cada reporte Germán puede tildar 🚨 Urgente, y hay un botón para verlos."""
    from lector import registro

    monkeypatch.setattr(registro, "ARCHIVO_PEDIDOS", tmp_path / "pedidos.csv")
    p = registro.guardar_pedido("Yessi", "🚫 Faltante", "No hay Tafirol", "Ventas")
    at = AppTest.from_file(APP, default_timeout=60)
    at.secrets["clave_german"] = "roc"
    at.session_state["german_ok"] = True
    at.session_state["modo_german"] = True
    at.run()
    assert "Recibidos  1" in at.button(key="nav_recibidos").label
    # En un formulario, lo tildado viaja junto con el botón (por eso se hace en una sola corrida).
    at.checkbox(key=f"urgente_{p['id']}").check()
    at.button(key=f"guardar_{p['id']}").click().run()
    assert registro.leer_pedidos().loc[0, "urgente"] == "si"
    at.button(key="nav_recibidos").click().run()
    assert not at.exception and any("🚨 URGENTE" in m.value for m in at.markdown)
    at.button(key="ir_seguimientos").click().run()  # en ⋯ Más
    assert not at.exception and any("Seguimientos de Precios" in e.label for e in at.expander)


def test_precios_no_se_cae_si_quedan_dos_versiones_de_oferta():
    """4/12/2026: después de un merge, Gestión de Precios se caía con UnserializableReturnValueError
    (PicklingError en ofertas_otc). Se simula: se recarga lector.ofertas y lector.precios queda con la clase vieja."""
    import importlib

    import streamlit as st
    from lector import carteles, ofertas as mod_ofertas, precios as mod_precios

    at = _entrar(_con_perfiles(), "perfu")
    try:
        importlib.reload(mod_ofertas)
        st.cache_data.clear()
        abrir(at, "modo_precios").run()
        assert not at.exception
    finally:
        importlib.reload(mod_precios)
        importlib.reload(carteles)


def test_accesos_rapidos_explica_medicos_y_padrones():
    """Desde el 7/12/2026 (Edu): la explicación va detrás del ❓ de 👨‍⚕️ Médicos e ISSPSE."""
    at = AppTest.from_file(APP, default_timeout=60).run()
    _elegir_acceso(at, "👨‍⚕️ Médicos e ISSPSE")
    textos = " ".join(m.value for m in at.markdown)
    assert "matricula 2911" in textos and "OSDOP" in textos


def test_clave_del_padron_dentro_de_una_seccion():
    at = AppTest.from_file(APP, default_timeout=60)
    at.secrets["algo"] = {"padron_clave": "no-es-la-clave"}
    at.run()
    at.text_input(key="consulta_txt").input("24198413")
    at.button(key="btn_buscar").click().run()
    assert any("no coincide" in e.value for e in at.error)


def test_las_ya_cargadas_se_descartan_sin_preguntar(tmp_path, monkeypatch):
    """Pedido de Edu (5/12/2026): lo que ya está en el sistema no se graba ni se pregunta, solo se avisa."""
    from lector import registro
    from lector.calidad import ESTADO_OK

    monkeypatch.setattr(registro, "ARCHIVO", tmp_path / "registros.csv")
    registro.guardar([dict(gtin="07795312020770", serie="S1", usuario="Claudia", lote="VIEJO")])
    at = AppTest.from_file(APP, default_timeout=60)
    at.session_state["items"] = [_item(1, ESTADO_OK), _item(2, ESTADO_OK), _item(3, ESTADO_OK)]
    at.run()
    elegir(at, "Omar").run()
    at.button(key="guardar_todas").click().run()
    assert not at.exception
    df = registro.leer()
    assert sorted(df["serie"]) == ["S1", "S2", "S3"]
    assert df[df["serie"] == "S1"].iloc[0]["lote"] == "VIEJO"  # el anterior quedó como estaba
    assert at.session_state["items"] == []  # nada queda esperando una respuesta
    assert any("Se descartó 1 foto porque ya estaba cargada en el sistema." in i.value for i in at.info)
    assert not [b for b in at.button if (b.key or "").startswith(("reemplazar_", "descartar_"))]
    # Una sola: también se descarta al tocar Guardar, sin preguntar.
    at.session_state["items"] = [_item(4, ESTADO_OK, serie="S2"), _item(5, ESTADO_OK, serie="S3")]
    at.run()
    at.button(key="guardar_id4").click().run()
    assert any("Se descartó 1 foto" in i.value for i in at.info)


def test_empleado_publico_muestra_instructivo_con_fecha():
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.text_input(key="consulta_txt").input("empleados publicos")
    at.button(key="btn_buscar").click().run()
    assert not at.exception
    from lector import consultas
    hay = any("Instructivo: Día del Empleado Público" in m.value for m in at.markdown)
    assert hay == (consultas.hoy_argentina().isoformat() <= "2026-12-07")


def test_imprimir_cartel_desde_el_asistente_de_a_uno_o_varios():
    """🖨️ En el Asistente, cada artículo con oferta se imprime ahí mismo, o se van sumando con ➕ y se
    imprime la lista junta (pedido de Omar, 7/12/2026)."""
    at = AppTest.from_file(APP, default_timeout=90).run()
    next(t for t in at.text_input if t.key == "consulta_txt").input("7798140257998")
    at.button(key="btn_buscar").click().run()
    assert not at.exception
    imp = [b for b in at.button if b.key and b.key.startswith("imp_")]
    assert [b.label for b in imp][:2] == ["Imprimir con térmica", "Imprimir en A4"]
    assert any(b.label.startswith("Hoja de isla") for b in imp)  # manual de Comercial: isla de 17,5 x 10 cm
    imp[0].click().run()
    assert any("print()" in str(h.proto) for h in at.get("iframe"))
    at.button(key="tanda_ofertas_7798140257998_0000044505").click().run()
    lista = at.button(key="lista_suelta_imp_ofertas")
    assert lista.label == "Imprimir con térmica (1)" and not lista.disabled
    lista.click().run()
    assert not at.exception and any("print()" in str(h.proto) for h in at.get("iframe"))


def test_imprimir_cartel_desde_reportes_a_german():
    at = AppTest.from_file(APP, default_timeout=60)
    at.session_state["modo_german"] = True
    at.run()
    tocar(at, "pedido_de", "Omar").run()
    at.pills(key="pedido_tipo").set_value("🚫 Faltante").run()
    at.text_input(key="repo_codigo_0").input("7798140257998").run()
    assert not at.exception
    assert any(b.key == "imp_german_7798140257998_imp" for b in at.button)
    assert any(b.key and b.key.startswith("tanda_german_") for b in at.button)


def test_vista_general_en_gestion_de_precios(monkeypatch):
    """📋 Vista general al lado de las opciones de Ver por: todo de un vistazo, un renglón por artículo (Omar, 7/12/2026)."""
    import seccion_precios
    monkeypatch.setattr(seccion_precios, "hoy", lambda: __import__("datetime").date(2026, 12, 16))  # 2da tanda de diciembre (15-12 al 03-01)
    at = AppTest.from_file(APP, default_timeout=90)
    at.session_state["modo_precios"] = True
    at.secrets["fotos_tienda"] = False
    at.run()
    next(p for p in at.pills if p.key and p.key.startswith("quien_precios_") and "Johana G." in p.options).set_value("Johana").run()
    # Perfu/Salón (con precios en el Excel): Proveedores arranca sin precios regulares y esos artículos están
    # en 💲 Productos sin precio (Omar, 11/12/2026).
    at.session_state["herramienta_precios"] = "mes"
    at.run()
    assert not at.exception
    ver = at.segmented_control(key="mes_elegir_por")
    assert ver.options[-1].endswith("Vista general")  # con o sin el 📋, según cómo lo devuelva Streamlit
    ver.set_value("vista_general").run()
    assert not at.exception
    assert any('class="vista-precios"' in m.value and "vp-art" in m.value for m in at.markdown)
    at.text_input(key="buscar_vg_precios_Rubro (leche").input("zzzz nada").run()
    assert not at.exception and any("No hay nada" in w.value for w in at.warning)


def test_vistas_generales_de_precios(tmp_path, monkeypatch):
    """🗒️ Vistas generales de Precios (Omar, 7/12/2026): cada una con su buscador; Borradores y Notas solo Omar."""
    from lector import registro

    monkeypatch.setattr(registro, "ARCHIVO", tmp_path / "registros.csv")
    at = AppTest.from_file(APP, default_timeout=90)
    at.session_state["modo_precios"] = True
    at.secrets["fotos_tienda"] = False
    at.run()
    next(p for p in at.pills if p.key and p.key.startswith("quien_precios_") and "Johana G." in p.options).set_value("Johana").run()
    at.session_state["herramienta_precios"] = "vistas"
    at.run()
    assert not at.exception
    ver = at.segmented_control(key="vista_precios")
    assert "borradores" not in ver.options and "notas" not in ver.options
    for v in ver.options:
        ver.set_value(v).run()
        assert not at.exception
    ver.set_value("descuentos").run()
    assert any("vp-art" in m.value for m in at.markdown)
    at.text_input(key="buscar_vg_precios_descuentos").input("zzzz").run()
    assert any("No hay nada" in w.value for w in at.warning)


def test_atajos_al_final_de_cada_pantalla_de_precios():
    """🔀 Al final de cada pantalla de Precios se pasa directo a otra opción (Omar, 7/12/2026)."""
    at = AppTest.from_file(APP, default_timeout=90)
    at.session_state["modo_precios"] = True
    at.secrets["fotos_tienda"] = False
    at.run()
    next(p for p in at.pills if p.key and p.key.startswith("quien_precios_") and "Johana G." in p.options).set_value("Johana").run()
    at.session_state["herramienta_precios"] = "mes"
    at.run()
    assert not at.exception
    assert not any(b.key == "atajo_mes" for b in at.button)
    at.button(key="atajo_dosx1").click().run()
    assert not at.exception and at.session_state["herramienta_precios"] == "dosx1"
    at.button(key="atajo_escanear").click().run()
    assert not at.exception and any(b.key == "atajo_mes" for b in at.button)


def test_link_de_acceso_ya_no_entra_sin_apodo():
    """17/12/2026 (Edu): se sacó "Entrar sin clave en este celu"; un link viejo con ?f= pide el apodo."""
    import perfiles

    at = AppTest.from_file(APP, default_timeout=60)
    secretos = dict(clave_app="mostra", clave_omar="omar1")
    at.secrets.update(**secretos)
    at.query_params["f"] = perfiles.hacer_ficha("Mostrador", secretos)
    at.run()
    assert not at.exception and "clave_ingresada" in [t.key for t in at.text_input]
    assert not [p for p in at.get("popover") if "sin clave" in str(p.proto.label)]


def test_perfil_precios_sin_barra_arriba_del_escaner():
    """Edu, 14/12/2026: en el perfil de Precios el escáner va primero, sin la barra "Gestión de Precios"."""
    at = _entrar(_con_perfiles(), "perfu")
    assert at.session_state["modo_precios"]
    assert any(".st-key-desplegable_modo_precios { display: none" in m.value for m in at.markdown)


def test_obra_social_tiene_desplegable_con_el_instructivo():
    at = AppTest.from_file(APP, default_timeout=60).run()
    at.text_input(key="consulta_txt").input("osprera")
    at.button(key="btn_buscar").click().run()
    assert not at.exception
    desplegable = next(e for e in at.expander if "Instructivo detallado de Osprera" in e.label)
    assert "Autorizar en la página de la O.S." in " ".join(m.value for m in desplegable.markdown)
    assert "debajo de donde está pegado el observer" in " ".join(m.value for m in desplegable.markdown)
    # el instructivo de Osprera no se repite como tarjeta aparte
    assert not any("Instructivo: Osprera" in m.value for m in at.markdown)
    # la que la Mitre no trabaja no lo tiene
    at.text_input(key="consulta_txt").input("galeno")
    at.button(key="btn_buscar").click().run()
    assert not any("Instructivo detallado" in e.label for e in at.expander)


def test_entrar_con_el_nombre_como_contrasena():
    """17/12/2026 (Edu): cada persona entra con su apodo en minúscula y ya queda elegida; sin clave_app."""
    at = AppTest.from_file(APP, default_timeout=60)
    at.secrets["clave_omar"] = "otra"  # basta una clave de perfil para que se pida la entrada
    at.secrets["entran_todos_los_perfiles"] = True
    at.run()
    at.text_input(key="clave_ingresada").input("mitre")
    at.button[0].click().run()
    assert at.error  # "Mitre" ya no abre
    at.text_input(key="clave_ingresada").input(" Yesi ")
    at.button[0].click().run()
    assert at.session_state["perfil"] == "Mostrador" and at.session_state["persona_activa"] == "Yessi"
    assert not at.exception


def test_nombres_como_contrasena():
    from perfiles import buscar_nombre, hacer_ficha, leer_ficha, persona_de_ficha
    assert buscar_nombre("clau") == ("Farmacéuticas", "Claudia")
    assert buscar_nombre("Gasti ") == ("Repo y Mantenimiento", "Gastón")
    assert buscar_nombre("mitre") is None
    sec = {"clave_omar": "x"}
    ficha = hacer_ficha("Mostrador~Silvia", sec)
    assert leer_ficha(ficha, sec) == "Mostrador" and persona_de_ficha(ficha) == "Silvia"
    assert leer_ficha(ficha[:-1] + "0", sec) is None


def test_perfil_escaner_de_precios_solo_lector_y_lista():
    """Pedido de Edu (17/12/2026): perfil aparte, clave "precios": solo el lector, la lista, Imprimir todos y Limpiar."""
    at = _entrar(_con_perfiles(), "precios")
    assert not at.exception
    assert any("Entraste como" in m.value and "Escáner de Precios" in m.value for m in at.markdown)
    assert [t for t in at.text_input if (t.key or "").startswith("pistola_")]  # el lector
    assert [t for t in at.text_input if t.key == "consulta_txt"]  # el Asistente, debajo del escáner (Edu, 18/12/2026)
    assert not [b for b in at.button if (b.key or "").startswith("herr_")]  # sin los botones de Precios
    at.text_input(key="pistola_0").input("7798112345678").run()  # un código cualquiera entra a la lista
    assert not at.exception
    assert [b for b in at.button if b.key in ("vaciar_tanda",)]
    assert [e for e in at.expander if "Código" in e.label or "%" in e.label or "regular" in e.label.lower()]  # un desplegable por artículo
    assert any("verif-espera" in m.value or "verif-nombre" in m.value for m in at.markdown)  # el cuadro del verificador
    at.button(key="vaciar_tanda").click().run()
    assert not at.exception and not [b for b in at.button if b.key == "vaciar_tanda"]


def test_entrar_con_el_nombre_de_pila():
    from perfiles import buscar_nombre
    assert buscar_nombre("Fernanda") == ("Farmacéuticas", "Fernanda") == buscar_nombre("fer")
    assert buscar_nombre("gaston")[1] == "Gastón" and buscar_nombre("Analía")[1] == "Analía"
    assert buscar_nombre("María José")[1] == "Majo"
    assert buscar_nombre("Fernanda Caro") is None and buscar_nombre("german") is None
    assert buscar_nombre("roc")[0] == "Germán"


def test_escaner_de_precios_busca_por_nombre_y_corrige():
    """Edu (18/12/2026): en el verificador también se escribe el nombre: sugerencias y corrección."""
    at = _entrar(_con_perfiles(), "precios")
    at.text_input(key="pistola_0").input("invictus").run()
    assert not at.exception
    assert any(b.key and b.key.startswith("sug_") for b in at.button)  # productos sugeridos
    sug = [b for b in at.button if b.key.startswith("sug_")][0]
    sug.click().run()
    assert not at.exception and not any(b.key.startswith("sug_") for b in at.button)  # se sumó y se cerró la lista
    assert [b for b in at.button if b.key == "vaciar_tanda"]  # ya hay un artículo en la lista
    at.text_input(key="pistola_1").input("invictuz").run()  # mal escrito: ¿Quisiste decir?
    assert not at.exception
    assert any((b.key or "").startswith("corr_") for b in at.button)


def entrar_por_avatar(at, nombre="Johana"):
    """Precios Equipo Mitre (Edu, 24/12/2026): lo primero es iniciar sesión; se elige el avatar y recién ahí arranca todo."""
    pill = next(p for p in at.pills if (p.key or "").startswith("pl_precios_entrar_") and any(nombre in o for o in p.options))
    pill.set_value(next(o for o in pill.options if nombre in o)).run()
    return at


def test_verificador_publico_con_enlace_propio_sin_clave():
    """Edu (18/12/2026): ?consulta-precios abre el verificador sin contraseña; solo consulta, sin lista ni imprimir."""
    at = AppTest.from_file(APP, default_timeout=60)
    at.secrets.update(clave_app="mostra", clave_omar="omar1", clave_lista_precios="precios", entran_todos_los_perfiles=True)
    at.query_params["consulta-precios"] = ""
    at.run()
    assert not at.exception
    # Lo primero que pide es iniciar sesión: pantalla difusa con 🔑 y los avatares, sin escáner ni menú a la vista
    assert any("Iniciar sesión" in m.value and "sesion-titulo" in m.value for m in at.markdown)
    assert not at.get("file_uploader")
    entrar_por_avatar(at)
    assert not at.exception
    assert not [t for t in at.text_input if t.key == "clave_ingresada" and t.label != "Tu nombre"]  # sin contraseña (solo "Entrar con tu nombre" en el ☰)
    assert not [b for b in at.button if b.key == "ingresar_app"]  # sin botones grandes en la página
    assert not at.main.get("link_button")
    assert any("Precios Salón/Repo" in m.value for m in at.markdown)  # título arriba (en la barra, con CSS)
    assert at.get("file_uploader")  # el 📷 de la caja usa este botón escondido (Edu, 18/12/2026)
    urls = [l.proto.url for l in at.sidebar.get("link_button")]  # menú escondido (Edu, 18/12/2026)
    assert not any("seccion=precios" in u or "seccion=reportes" in u for u in urls)  # Edu, 19/12: se abren adentro, con el nombre
    assert any("Entraste como" in e.label for e in at.sidebar.get("expander"))
    menu = " ".join(m.value for m in at.sidebar.markdown)
    assert "consulta-clientes" in menu  # Edu, 26/12/2026: el ☰ trae "Otros links" con el acceso a Auto Consultas Clientes
    assert "planilla-trazabilidad" not in menu
    assert not any("Contactos" in e.label for e in at.sidebar.get("expander"))  # Edu, 19/12/2026: Contactos pasó a Accesos rápidos del Asistente
    # Al final de la página va el Asistente completo (Edu, 18/12/2026), sin secciones de otros perfiles
    assert any("Asistente La Esquina" in m.value for m in at.markdown)
    at.text_input(key="pistola_0").input("7795345125862").run()
    assert not at.exception
    assert any("INVICTUS" in m.value for m in at.markdown)  # nombre y precio
    assert [b for b in at.button if b.key == "imprimir_carteles"]  # Precios Equipo Mitre: la lista para imprimir se va armando
    # Mientras se usa el Asistente, el escáner de arriba se pliega y queda el botón para abrirlo
    at.session_state["_eq_asist_hasta"] = 9e12
    at.run()
    assert not at.exception


def test_consulta_de_precios_solo_precio_sin_ingresar():
    """Edu (18/12/2026): ?consulta-clientes = "Consulta de precios": solo escanear o buscar y ver el precio."""
    at = AppTest.from_file(APP, default_timeout=60)
    at.secrets.update(clave_app="mostra", clave_omar="omar1", clave_lista_precios="precios", entran_todos_los_perfiles=True)
    at.query_params["consulta-clientes"] = ""
    at.run()
    assert not at.exception and any("Clientes Mi Esquina" in m.value for m in at.markdown)
    assert any("Felices Fiestas" in m.value for m in at.markdown)  # cinta navideña (Edu, 18/12/2026)
    assert not at.sidebar.get("link_button")  # clientes: sin menú escondido
    assert at.get("file_uploader")  # clientes: 📷 para escanear con la cámara del celu (Edu, 19/12/2026)
    assert not at.main.get("link_button")
    assert not [b for b in at.button if b.key in ("ingresar_app", "vaciar_tanda", "imprimir_carteles")]
    at.text_input(key="pistola_0").input("7795345125862").run()
    assert not at.exception and any("INVICTUS" in m.value for m in at.markdown)


def test_nombres_viejos_de_los_links_siguen_andando():
    """Edu (18/12/2026): ?consulta y ?verificador (nombres viejos) siguen funcionando igual que los nuevos."""
    for viejo, esperado in (("consulta", "Clientes Mi Esquina"), ("verificador", "Precios Salón/Repo")):
        at = AppTest.from_file(APP, default_timeout=60)
        at.secrets.update(clave_app="mostra", clave_omar="omar1", clave_lista_precios="precios", entran_todos_los_perfiles=True)
        at.query_params[viejo] = ""
        at.run()
        if viejo == "verificador":  # primero pide iniciar sesión (Edu, 24/12/2026)
            entrar_por_avatar(at)
        assert not at.exception
        assert not [t for t in at.text_input if t.key == "clave_ingresada" and t.label != "Tu nombre"]
        assert any(esperado in m.value for m in at.markdown)


def test_omar_tiene_menu_lateral_con_secciones_y_ir_a_precios():
    at = _entrar(_con_perfiles(), "omar1")
    claves = [b.key for b in at.sidebar.button]
    # Edu, 27/12/2026: "Reportar a Germán" ya no va en el ☰ de Omar (queda el chat flotante)
    assert "menu_modo_precios" in claves and "menu_modo_german" not in claves and "menu_inicio" in claves
    at.sidebar.button(key="menu_modo_precios").click().run()
    assert not at.exception
    assert at.session_state["modo_precios"]


def test_elegir_una_opcion_del_menu_cierra_el_resultado_del_asistente():
    """Edu (22/12/2026): al entrar a una opción desde el ☰, el resultado de la búsqueda del Asistente se cierra solo."""
    at = _entrar(_con_perfiles(), "omar1")
    at.session_state["consulta_activa"] = at.session_state["consulta_txt"] = "tafirol"
    at.sidebar.button(key="menu_modo_precios").click().run()
    assert not at.exception
    assert at.session_state["consulta_activa"] == "" and at.session_state["consulta_txt"] == ""
    # buscando ya dentro de la opción, el resultado se ve como siempre
    at.session_state["consulta_activa"] = "tafirol"
    at.run()
    assert at.session_state["consulta_activa"] == "tafirol"


def test_todos_los_perfiles_tienen_menu_lateral_con_sus_opciones():
    """Edu (18/12/2026): el menú ☰ va en todos los perfiles, cada uno con sus opciones (el formato es el mismo)."""
    at = _entrar(_con_perfiles(), "silvia")
    claves = [b.key for b in at.sidebar.button]
    assert "menu_inicio" in claves and "salir_perfil" in claves
    # Mostrador abre en Trazabilidad: sigue en el menú (marcada como activa, Edu 19/12); Reportes sí; Precios no es de su perfil
    assert "menu_modo_german" not in claves and "menu_modo_trazabilidad" in claves and "menu_modo_precios" not in claves


def test_oferta_de_precio_fijo_usa_el_regular_de_zafiro_y_calcula_el_porcentaje():
    """Edu (18/12/2026): Babysec Premium Tanga G 60/3 (oferta $20.499,90, regular de Zafiro $30.499,90)."""
    import seccion_precios as sp
    from lector import carteles

    o = sp._oferta_de_codigo("7790250042914")
    assert o.precio and o.precio > o.precio_oferta
    c = carteles.cartel_de(o)
    assert c.regular == o.precio and c.oferta == o.precio_oferta and c.descuento  # sale con PRECIO REGULAR y % DTO


def test_ventana_nueva_abre_la_seccion_y_no_rompe():
    at = _entrar(_con_perfiles(), "omar1")
    at.query_params["seccion"] = "precios"
    at.run()
    assert not at.exception
    assert at.session_state["modo_precios"] and at.session_state["ventana_nueva"]


def test_omar_y_german_tienen_los_links_propios_en_el_menu():
    """Edu (19/12/2026): en el ☰ Menú de Omar y Germán, accesos a los links propios (los otros perfiles no)."""
    import links_propios as lp
    for clave in ("omar1", "roc"):
        at = _entrar(_con_perfiles(), clave)
        menu = " ".join(m.value for m in at.sidebar.markdown)  # Edu, 26/12/2026: desplegable "Otros links" (HTML)
        for u in (lp.LINK_CLIENTES, lp.LINK_PRECIOS, lp.LINK_PLANILLA, lp.LINK_MOSTRADOR):
            assert u in menu, (clave, u)
    at = _entrar(_con_perfiles(), "silvia")
    assert lp.LINK_PLANILLA not in " ".join(m.value for m in at.sidebar.markdown)


def test_menu_desplegables_abren_directo_el_reporte_y_la_herramienta():
    """Edu (19/12/2026): en el ☰ Menú, Reportar a Germán y Gestión de Precios son desplegables; al elegir una opción
    se abre directo esa."""
    at = _entrar(_con_perfiles(), "omar1")
    assert "menu_reporte_1" not in [b.key for b in at.sidebar.button]  # ya no está en el ☰ de Omar (Edu, 27/12/2026)
    at.sidebar.button(key="menu_herr_otc").click().run()
    assert not at.exception
    assert at.session_state["modo_precios"] and at.session_state["herramienta_precios"] == "otc"


def test_perfil_omar_abre_el_tablero_y_los_demas_no_lo_ven():
    import tablero
    at = _entrar(_con_perfiles(), "omar1")
    abrir(at, "modo_tablero").run()
    assert not at.exception
    claves = {b.key for b in at.button}
    assert {f"tab_tema_{t[0]}" for t in tablero.TEMAS} <= claves  # portada: un botón por tema, con Drive
    for tema in [t[0] for t in tablero.TEMAS] + list(tablero.HERRAMIENTAS):
        at.session_state["tab_tema"] = tema
        at.run()
        assert not at.exception, tema
    for tema in tablero.CARGAS:  # cada tema con carga tiene su botón y, al tocarlo, abre el cargador sin romper
        at.session_state["tab_tema"] = tema
        at.run()
        assert f"tab_cargar_{tema}" in [b.key for b in at.button], tema
        at.button(key=f"tab_cargar_{tema}").click().run()
        assert not at.exception, tema
        at.session_state[f"tab_cargando_{tema}"] = False
    for clave in ("mostra", "farma", "perfu"):
        otro = _entrar(_con_perfiles(), clave)
        assert "btn_modo_tablero" not in [b.key for b in otro.button]
        assert "menu_modo_tablero" not in [b.key for b in otro.button]


def test_german_ve_los_temas_del_tablero_para_mirar_sin_cargar_ni_drive():
    import tablero
    at = _entrar(_con_perfiles(), "roc")
    abrir(at, "modo_tablero").run()
    claves = {b.key for b in at.button}
    assert "tab_tema_drive" not in claves and "tab_tema_h_archivos" not in claves and "tab_tema_ventas" in claves
    for tema in ("ventas", "stock", "horarios", "drive"):  # "drive" no le corresponde: vuelve a la portada
        at.session_state["tab_tema"] = tema
        at.run()
        assert not at.exception, tema
        assert not any("Cargar" in str(e.label) for e in at.expander), tema
        assert not any((b.key or "").startswith("tab_cargar_") for b in at.button), tema


def test_pantalla_equipo_no_se_actualiza_sola_sin_precio_a_la_vista():
    """Edu (22/12/2026): con varias PC abiertas el servidor se saturaba por las pantallas que se actualizaban solas cada medio
    segundo y el 2º escaneo no entraba. Sin precio a la vista no hay actualización automática, y se escanean varios seguidos."""
    at = AppTest.from_file(APP, default_timeout=60)
    at.secrets.update(clave_app="mostra", clave_omar="omar1", clave_lista_precios="precios", entran_todos_los_perfiles=True)
    at.query_params["consulta-precios"] = ""
    at.run()
    entrar_por_avatar(at)
    assert not at.exception
    for cod in ("7795345125862", "7790375268725"):
        at.text_input(key=f"pistola_{at.session_state['pistola_n'] if 'pistola_n' in at.session_state else 0}").input(cod).run()
        assert not at.exception
    assert len(at.session_state["tanda"]) == 2
    at.session_state["_verif_hasta"] = 0  # se terminó el tiempo del precio: la pantalla queda quieta
    at.run()
    assert not at.exception


def test_la_pagina_le_pide_al_navegador_que_no_traduzca():
    """Edu (22/12/2026): el traductor de Chrome rompía la pantalla (NotFoundError removeChild) y el 2º escaneo no entraba."""
    at = AppTest.from_file(APP, default_timeout=60)
    at.secrets.update(clave_app="mostra", clave_omar="omar1", clave_lista_precios="precios", entran_todos_los_perfiles=True)
    at.query_params["consulta-precios"] = ""
    at.run()
    assert not at.exception
    assert "translate', 'no'" in Path(APP).read_text(encoding="utf-8") and "notranslate" in Path(APP).read_text(encoding="utf-8")


def test_pistola_no_pierde_lecturas_si_el_aviso_llega_con_la_caja_ya_renovada():
    """Edu (22/12/2026): con la nube lenta el aviso de una lectura llegaba cuando ya se había pasado a la caja siguiente, se
    leía la caja vacía y el producto se perdía. Ahora se leen todas las cajas con texto que no se procesaron."""
    def app():
        import streamlit as st
        import seccion_precios as sp
        st.session_state.setdefault("pistola_n", 3)
        st.session_state["pistola_2"] = "7795345125862"   # la caja de la lectura anterior, todavía sin procesar
        st.session_state["pistola_3"] = ""                 # la caja nueva, vacía
        st.session_state["salida"] = [sp._textos_de_la_pistola(), sp._textos_de_la_pistola(), st.session_state["pistola_n"]]

    at = AppTest.from_function(app, default_timeout=30).run()
    assert not at.exception
    primera, segunda, n = at.session_state["salida"]
    assert primera == ["7795345125862"]  # se recupera la lectura
    assert segunda == []                 # y no se procesa dos veces
    assert n == 4                        # la caja siguiente queda libre


def test_ficha_del_celu_entra_por_el_campo_escondido_y_si_no_vale_no_entra():
    """27/12/2026: el marco no deja recargar la página; la ficha guardada en el celu entra por un campo escondido."""
    import perfiles

    secretos = dict(clave_app="mostra", clave_omar="omar1")
    at = AppTest.from_file(APP, default_timeout=60)
    at.secrets.update(**secretos)
    at.run()
    at.text_input(key="ficha_celu").input(perfiles.hacer_ficha("Omar", secretos, horas=24)).run()
    assert not at.exception and at.session_state["perfil"] == "Omar" and at.session_state["recordar"]
    mala = AppTest.from_file(APP, default_timeout=60)
    mala.secrets.update(**secretos)
    mala.run()
    mala.text_input(key="ficha_celu").input("1.2.Omar").run()
    assert not mala.exception
    assert "entro" not in mala.session_state or not mala.session_state["entro"]


def test_persona_de_otro_link_entra_directo_si_esta_habilitada():
    """27/12/2026 (Edu): pasar de un link a otro sin elegir el avatar; solo si la persona está habilitada en ese link."""
    at = AppTest.from_file(APP, default_timeout=60)
    at.query_params["mostrador"] = ""
    at.run()
    at.text_input(key="persona_celu").input("Sol").run()  # Sol no está en ?mostrador
    assert not at.exception and "pl_quien" not in at.session_state
    otro = AppTest.from_file(APP, default_timeout=60)
    otro.query_params["mostrador"] = ""
    otro.run()
    otro.text_input(key="persona_celu").input("Silvia").run()
    assert not otro.exception and otro.session_state["pl_quien"] == "Silvia"


def test_organigrama_lo_ven_omar_y_german_y_los_demas_no():
    at = _entrar(_con_perfiles(), "omar1")
    assert "menu_modo_organigrama" in [b.key for b in at.sidebar.button]
    abrir(at, "modo_organigrama").run()
    assert not at.exception
    for clave in ("mostra", "farma", "perfu"):
        otro = _entrar(_con_perfiles(), clave)
        assert "menu_modo_organigrama" not in [b.key for b in otro.sidebar.button]
        assert "btn_modo_organigrama" not in [b.key for b in otro.button]


def test_organigrama_omar_edita_y_german_solo_mira(tmp_path, monkeypatch):
    import json as _json

    import organigrama

    monkeypatch.setattr(organigrama, "ARCHIVO_LOCAL", tmp_path / "org.csv")
    organigrama._cache.update(t=0, filas=None)
    at = _entrar(_con_perfiles(), "omar1")
    abrir(at, "modo_organigrama").run()
    assert not at.exception
    at.text_input(key="org_envio").set_value(_json.dumps({"orig": "Antonio ❓", "nombre": "Antonio Prueba", "ingreso": "2019-05-01"}) + "#1").run()
    assert not at.exception
    guardado = (tmp_path / "org.csv").read_text(encoding="utf-8-sig")
    assert "Antonio Prueba" in guardado and "2019-05-01" in guardado and "Débora" in guardado
    organigrama._cache.update(t=0, filas=None)
