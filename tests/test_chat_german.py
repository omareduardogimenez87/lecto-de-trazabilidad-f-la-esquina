"""Chat estilo WhatsApp para reportar a Germán (Edu, 26/12/2026)."""

import chat_german as cg

Z = {"ean": "7790001112223", "producto": "TAFIROL DUO", "presentacion": "CPR X 10", "laboratorio": "X"}


def _chat(monkeypatch, hallados):
    monkeypatch.setattr(cg, "_buscar", lambda t: hallados)
    monkeypatch.setattr("lector.zafiro.id_interno", lambda c: "0000044505")
    return cg.estado_nuevo("Yesica Guzmán")


def test_faltante_completo_con_articulo_de_zafiro(monkeypatch):
    e = _chat(monkeypatch, [Z])
    guardados = []
    g = lambda t, m: guardados.append((t, m))
    cg.avanzar(e, "1", g)
    assert e["paso"] == "producto"
    cg.buscar_en_vivo(e, "ta")  # menos de 3 letras: no busca
    assert e["sugeridos"] == []
    cg.buscar_en_vivo(e, "tafirol")
    assert e["sugeridos"] == [Z]
    cg.elegir_sugerido(e, 0)
    assert e["paso"] == "cantidad"  # el ID y el código ya se completaron solos
    cg.avanzar(e, "0", g)
    cg.avanzar(e, "-", g)
    cg.avanzar(e, "urgente", g)
    assert e["paso"] == "confirmar"
    assert "ID 0000044505" in e["hist"][-1][1] and "Stock actual 0" in e["hist"][-1][1]
    cg.avanzar(e, "sí", g)
    assert len(guardados) == 1 and e["paso"] == "tipo"  # listo para uno nuevo


def test_articulo_no_encontrado_pide_id_y_codigo(monkeypatch):
    e = _chat(monkeypatch, [])
    cg.avanzar(e, "1")
    cg.avanzar(e, "cosa rara")
    assert e["paso"] == "id"
    cg.avanzar(e, "-")
    assert e["paso"] == "codigo"


def test_sugerencia_por_numero_y_mensaje_libre(monkeypatch):
    e = _chat(monkeypatch, [Z])
    cg.avanzar(e, "3")  # Sugerencia: solo mensaje
    assert e["paso"] == "mensaje"
    cg.avanzar(e, "Más bolsas")
    cg.avanzar(e, "no")
    assert e["paso"] == "tipo" and e["enviado"] is None


def _chat_listo_para_enviar(monkeypatch):
    e = _chat(monkeypatch, [Z])
    cg.avanzar(e, "3")  # Sugerencia: solo mensaje
    cg.avanzar(e, "Más bolsas")
    assert e["paso"] == "confirmar"
    return e


def test_el_chat_guarda_de_verdad_en_la_bandeja(tmp_path, monkeypatch):
    """Edu (27/12/2026): activado. Cada chat terminado entra en la bandeja con quién reporta, tipo y mensaje."""
    from streamlit.testing.v1 import AppTest  # noqa: F401  (el chat no necesita la app: se usa el guardado de siempre)
    from lector import registro
    assert cg.GUARDAR_REAL is True
    monkeypatch.setattr(registro, "ARCHIVO_PEDIDOS", tmp_path / "pedidos_german.csv")  # planilla simulada
    e = _chat_listo_para_enviar(monkeypatch)
    tipo_esperado = e["tipo"]
    cg.avanzar(e, "sí", lambda t, m: registro.guardar_pedido("Yesica Guzmán", t, m, "Ventas", ""))
    filas = registro.leer_pedidos()
    assert len(filas) == 1
    f = filas.iloc[0]
    assert f["usuario"] == "Yesica Guzmán" and f["tipo"] == tipo_esperado and "Más bolsas" in f["mensaje"]
    assert e["enviado"] and "Enviado" in e["hist"][-2][1]
    assert not any("prueba" in t.lower() for _q, t in e["hist"])


def test_si_falla_el_guardado_se_avisa_y_no_se_da_por_enviado(monkeypatch):
    e = _chat_listo_para_enviar(monkeypatch)

    def roto(t, m):
        raise RuntimeError("Google ocupado")
    cg.avanzar(e, "sí", roto)
    assert e["paso"] == "confirmar" and e["enviado"] is None  # sigue esperando el sí
    assert "No se pudo enviar" in e["hist"][-1][1]
    cg.avanzar(e, "sí", lambda t, m: None)  # reintento: ahora sí
    assert e["enviado"] and e["paso"] == "tipo"


def test_persona_de_usa_el_nombre_y_puesto_del_link_si_no_esta_en_personal():
    p = cg.persona_de("Cecilia", "Mostrador Web")
    assert p["nombre"] and p["puesto"]


def _hasta_el_id(monkeypatch):
    e = _chat(monkeypatch, [])  # sin sugerencias: el artículo se anota como se escribió
    cg.avanzar(e, "1")
    cg.avanzar(e, "tafirol")
    assert e["paso"] == "id"
    return e


def test_no_hay_mas_escribi_guion_y_hay_botones_para_saltear(monkeypatch):
    """Edu (27/12/2026): no entendía "escribí -": ahora hay un botón (No lo sé / Ninguno / Nada más)."""
    assert not any("escribí -" in t for t in cg.PREGUNTAS.values())
    assert cg.SALTEOS == {"id": "No lo sé", "codigo": "No lo sé", "no_encontrado": "Ninguno", "otros": "Nada más"}
    e = _hasta_el_id(monkeypatch)
    cg.avanzar(e, "No lo sé")
    assert e["prod"]["id"] == "-" and e["paso"] == "codigo"
    cg.avanzar(e, "No lo sé")
    cg.avanzar(e, "12")
    assert e["paso"] == "no_encontrado"
    cg.avanzar(e, "Ninguno")
    cg.avanzar(e, "Nada más")
    assert e["paso"] == "confirmar"
    assert "Stock no encontrado" not in cg.resumen_texto(e)  # lo salteado no figura


def test_no_acepta_texto_en_id_ni_codigo_ni_cantidades(monkeypatch):
    """Edu (27/12/2026): "prueba" como ID y "1231413+" como código: avisa y vuelve a preguntar."""
    e = _hasta_el_id(monkeypatch)
    cg.avanzar(e, "prueba")
    assert e["paso"] == "id" and "solo números" in e["hist"][-1][1] and "No lo sé" in e["hist"][-1][1]
    cg.avanzar(e, "0000044505")
    assert e["paso"] == "codigo"
    cg.avanzar(e, "1231413+")
    assert e["paso"] == "codigo"
    cg.avanzar(e, "123")  # muy corto para ser un código de barras
    assert e["paso"] == "codigo"
    cg.avanzar(e, "7790001112223")
    assert e["paso"] == "cantidad"
    cg.avanzar(e, "mucho")
    assert e["paso"] == "cantidad"
    cg.avanzar(e, "19")
    assert e["paso"] == "no_encontrado"
    cg.avanzar(e, "algunos")
    assert e["paso"] == "no_encontrado" and "Ninguno" in e["hist"][-1][1]
    cg.avanzar(e, "2")
    assert e["prod"]["no_encontrado"] == "2" and e["paso"] == "otros"


def test_estilo_whatsapp_horas_y_tildes(monkeypatch):
    """Edu (27/12/2026): globos con hora; una tilde al guardarse en la bandeja; dos solo si Germán lo vio de verdad."""
    e = _chat_listo_para_enviar(monkeypatch)
    cg.avanzar(e, "sí", lambda t, m: {"id": "abc123"})
    assert list(e["enviados"].values()) == ["abc123"]
    i = next(iter(e["enviados"]))
    monkeypatch.setattr(cg, "_estado_del_pedido", lambda pid: "nuevo")
    assert cg._tildes(e, i).count("✓") == 2 and "visto" not in cg._tildes(e, i)  # dos grises: llegó a la bandeja
    monkeypatch.setattr(cg, "_estado_del_pedido", lambda pid: "visto")
    assert cg._tildes(e, i).count("✓") == 2 and 'class="wa-t visto"' in cg._tildes(e, i)
    assert cg._tildes(e, 0) == ""  # los globos que no se guardaron no llevan tilde
    texto = cg._html(e) + cg._cabecera()
    assert "Germán I." in texto and "wa-h" in texto and "Hoy" in texto
    assert 'url("")' not in cg._estilo() and "base64," in cg._estilo()  # el dibujo del botón no queda en blanco
    assert len(e["horas"]) == len(e["hist"])


def _pedido(tmp_path, monkeypatch, usuario="Silvia", tipo="🚫 Faltante", mensaje="Falta Tafirol"):
    from lector import registro
    monkeypatch.setattr(registro, "_planilla", None)
    monkeypatch.setattr(registro, "ARCHIVO_PEDIDOS", tmp_path / "pedidos.csv")
    cg._mis_pedidos.clear()
    return registro, registro.guardar_pedido(usuario, tipo, mensaje, "Mostrador")


def test_germán_responde_y_la_persona_lo_ve_con_color_y_campanita(tmp_path, monkeypatch):
    """Edu (27/12/2026): historial con rojo sin respuesta, amarillo visto, verde resuelto; la respuesta de Germán, la campanita
    con la cantidad sin leer y la campanita que se apaga al abrir el chat."""
    registro, p = _pedido(tmp_path, monkeypatch)
    assert cg._clave_de(cg._mis_pedidos("Silvia")[0]) == "enviado" and cg.sin_leer("Silvia") == []
    registro.responder_pedido(p["id"], "Ya lo pedí")
    cg._mis_pedidos.clear()
    r = cg._mis_pedidos("Silvia")[0]
    assert r["estado"] == "visto" and r["respuesta"] == "Ya lo pedí" and cg._clave_de(r) == "visto"
    assert [x["id"] for x in cg.sin_leer("Silvia")] == [p["id"]] and cg.sin_leer("Otra") == []
    texto = cg._historial_html("Silvia", {p["id"]}, 8)
    assert "Visto" in texto and "Ya lo pedí" in texto and "NUEVO" in texto and "Falta Tafirol" in texto
    registro.marcar_leidos_pedidos([p["id"]])
    cg._mis_pedidos.clear()
    assert cg.sin_leer("Silvia") == []
    registro.cambiar_estado_pedidos([p["id"]], registro.FINALIZADO)
    cg._mis_pedidos.clear()
    assert cg._clave_de(cg._mis_pedidos("Silvia")[0]) == "resuelto" and "Resuelto" in cg._historial_html("Silvia", set(), 8)


def test_historial_no_muestra_el_contenido_de_haberes_ni_datos_de_clientes(tmp_path, monkeypatch):
    registro, p = _pedido(tmp_path, monkeypatch, tipo="💰 Reclamo diferencias en haberes/hs extras", mensaje="me falta cobrar 5 hs")
    registro.responder_pedido(p["id"], "Hablemos mañana, te debo 5 hs")
    cg._mis_pedidos.clear()
    texto = cg._historial_html("Silvia", set(), 8)
    assert "5 hs" not in texto and "Germán respondió" in texto and "haberes" in texto


def test_se_resolvio_recordatorio_y_agregar_dato(tmp_path, monkeypatch):
    """Edu (27/12/2026): "Sigue igual" reabre el MISMO reporte; el recordatorio es una vez por día; lo agregado queda con fecha."""
    registro, p = _pedido(tmp_path, monkeypatch)
    registro.cambiar_estado_pedidos([p["id"]], registro.FINALIZADO)
    cg._mis_pedidos.clear()
    assert [q for q, _ in cg._acciones_pendientes("Silvia")] == ["resuelto"]
    assert registro.reabrir_por_persona(p["id"])
    df = registro.leer_pedidos()
    assert len(df) == 1 and df.iloc[0]["estado"] == "nuevo" and "Sigue igual" in df.iloc[0]["agregado"] and df.iloc[0]["archivado_el"] == ""
    assert registro.agregar_a_pedido(p["id"], "Ahora faltan 5") and "Ahora faltan 5" in registro.leer_pedidos().iloc[0]["agregado"]
    assert registro.recordar_pedido(p["id"]) and not registro.recordar_pedido(p["id"])  # una vez por día
    registro.confirmar_resuelto(p["id"])
    assert registro.leer_pedidos().iloc[0]["confirmado_el"]


def test_varios_productos_en_un_mismo_reporte(monkeypatch):
    """Para poder sacar "Reportar a Germán" del ☰, el chat tiene que poder lo mismo: varios productos en un reporte."""
    monkeypatch.setattr(cg, "_buscar", lambda t: [])
    e = cg.estado_nuevo("Silvia")
    cg.avanzar(e, "1")
    cg.avanzar(e, "Tafirol 1 g")
    for r in ("No lo sé", "No lo sé", "3", "Ninguno", "Nada más"):
        cg.avanzar(e, r)
    assert e["paso"] == "confirmar"
    cg._abrir  # noqa: B018
    import streamlit as st
    st.session_state.clear()
    st.session_state[cg.CLAVE] = e
    cg._otro_producto()
    assert e["paso"] == "producto" and len(e["items"]) == 1 and e["prod"] == {}
    cg.avanzar(e, "Ibupirac 600")
    for r in ("No lo sé", "No lo sé", "1", "Ninguno", "Nada más"):
        cg.avanzar(e, r)
    texto = cg.resumen_texto(e)
    assert texto.count("📦") == 2 and "Tafirol 1 g" in texto and "Ibupirac 600" in texto


def test_foto_nitida_derecha_y_sin_deformar(tmp_path, monkeypatch):
    """Edu (27/12/2026): la foto del chat se guarda grande (1200 px), derecha según EXIF y sin deformar; en el reporte queda solo
    la marca y la bandeja la trae al abrir ese reporte."""
    import io

    from PIL import Image

    import fotos_reportes as fr
    img = Image.new("RGB", (3000, 2000), (200, 30, 30))
    exif = Image.Exif()
    exif[0x0112] = 6  # sacada "de costado": hay que enderezarla
    buf = io.BytesIO()
    img.save(buf, "JPEG", exif=exif)
    grande, previa = fr.preparar(buf.getvalue())
    import base64
    g = Image.open(io.BytesIO(base64.b64decode(grande)))
    assert max(g.size) == 1200 and g.size[0] < g.size[1]  # enderezada: ahora es vertical, sin deformarse
    assert abs(g.size[0] / g.size[1] - 2000 / 3000) < 0.01
    assert max(Image.open(io.BytesIO(base64.b64decode(previa))).size) == 480 and len(grande) <= fr.MAXIMO
    monkeypatch.setattr(fr, "ARCHIVO", tmp_path / "fotos.csv")
    monkeypatch.setattr(fr.registro, "_planilla", None)
    fr._leer_trozos.clear()
    assert fr.guardar("abc", grande) == fr.MARCA
    assert fr.leer("abc", fr.MARCA) == base64.b64decode(grande)
    assert fr.leer("zzz", fr.MARCA) is None and fr.leer("x", grande) == base64.b64decode(grande)  # reportes viejos: foto chica directa


def test_la_hora_de_los_globos_es_la_de_argentina(monkeypatch):
    """Edu (27/12/2026): el celular marcaba 2:53 y el chat 17:53 (hora del servidor). Tiene que salir la hora de Argentina."""
    from datetime import datetime

    from lector import registro
    monkeypatch.setattr(registro, "ahora", lambda: datetime(2026, 12, 27, 14, 53))
    e = cg.estado_nuevo("Silvia")
    assert 'wa-h">14:53' in cg._html(e)


def test_corregir_la_respuesta_anterior_sin_empezar_de_nuevo():
    """Edu (27/12/2026): se puede volver atrás una respuesta (producto, cantidad...) sin perder lo ya contestado."""
    e = cg.estado_nuevo("Silvia")
    assert not cg.hay_que_corregir(e)
    cg.avanzar(e, "1")  # Faltante / Sobrante
    assert e["paso"] == "producto" and cg.hay_que_corregir(e)
    cg.usar_lo_escrito({**e, "ultimo_texto": ""})  # sin texto no cambia nada
    e["ultimo_texto"] = "Aspirina"
    cg.usar_lo_escrito(e)
    assert e["prod"]["nombre"] == "Aspirina" and e["paso"] == "id"
    cg.avanzar(e, "123")
    assert e["prod"]["id"] == "123" and e["paso"] == "codigo"
    cg.avanzar(e, "abc")  # inválida: no cambia nada, pero no rompe el "corregir"
    cg.corregir(e)
    assert e["paso"] == "id" and "id" not in e["prod"] and e["prod"]["nombre"] == "Aspirina"
    assert e["hist"][-1][1].startswith("↩️") and "ID" in e["hist"][-1][1]
    cg.corregir(e)
    assert e["paso"] == "producto" and e["prod"] == {}
    cg.corregir(e)
    assert e["paso"] == "tipo" and not cg.hay_que_corregir(e)


def test_el_recibo_de_haberes_va_a_su_lugar_y_la_bandeja_lo_abre(tmp_path, monkeypatch):
    """Edu (27/12/2026): la foto del recibo se guarda aparte (borrado al resolver y tope de 2 meses) y la lee la bandeja de Germán."""
    import base64
    import io

    from PIL import Image

    import fotos_reportes as fr
    from lector import registro
    monkeypatch.setattr(registro, "_planilla", None)
    monkeypatch.setattr(registro, "ARCHIVO_PEDIDOS", tmp_path / "pedidos.csv")
    monkeypatch.setattr(fr, "ARCHIVO", tmp_path / "fotos.csv")
    fr._leer_trozos.clear()
    buf = io.BytesIO()
    Image.new("RGB", (800, 600), (240, 240, 240)).save(buf, "JPEG")
    grande, _ = fr.preparar(buf.getvalue())
    e = cg.estado_nuevo("Silvia")
    e["foto"] = grande
    persona = {"nombre": "Silvia B.", "puesto": "Mostrador"}
    r = cg._guardador(persona, e)("💰 Reclamo diferencias en haberes/hs extras", "Período: noviembre 2026\nDiferencia: 20 horas")
    assert fr.leer_recibo(r["id"]) == base64.b64decode(grande)  # lo abre la bandeja con leer_recibo
    assert fr.leer(r["id"], fr.MARCA) is None  # y no está como foto común
    assert fr.borrar_recibos([r["id"]]) == 0 and fr.leer_recibo(r["id"]) is None  # al resolver se borra


def test_el_recibo_en_pdf_se_guarda_y_lo_ve_quien_lo_mando(tmp_path, monkeypatch):
    import base64

    import fotos_reportes as fr
    from lector import registro
    monkeypatch.setattr(registro, "_planilla", None)
    monkeypatch.setattr(registro, "ARCHIVO_PEDIDOS", tmp_path / "pedidos.csv")
    monkeypatch.setattr(fr, "ARCHIVO", tmp_path / "fotos.csv")
    fr._leer_trozos.clear()
    pdf = b"%PDF-1.4 recibo de prueba inventado " + b"x" * 500
    e = cg.estado_nuevo("Silvia")
    e["foto"] = base64.b64encode(pdf).decode()
    r = cg._guardador({"nombre": "Silvia B.", "puesto": "Mostrador"}, e)("💰 Reclamo diferencias en haberes/hs extras", "Período: noviembre 2026")
    assert fr.leer_recibo(r["id"]) == pdf
    assert r["id"] in fr.dias_de_recibos()


def test_chat_abierto_no_queda_tapado_por_el_telon():
    """28/12/2026: stMain tiene z-index:1 (PR 365) y el telón del chat (z-index 1000002) lo tapaba: pantalla en blanco en el celular."""
    import chat_german
    css = chat_german._estilo()
    assert 'has(.st-key-chat_g_pantalla) [data-testid="stMain"] { z-index: auto !important; }' in css
