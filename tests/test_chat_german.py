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
