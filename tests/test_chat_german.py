"""Chat de prueba estilo WhatsApp para reportar a Germán (Edu, 26/12/2026)."""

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


def test_no_guarda_en_bandeja_real_en_prueba():
    assert cg.GUARDAR_REAL is False
