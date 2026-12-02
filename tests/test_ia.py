"""Ayuda de IA del Asistente: solo con lo cargado, sin DNI, con cupo diario (sin llamar a internet)."""
from datetime import date
from types import SimpleNamespace

from lector import ia

CFG = {"anthropic_clave": "sk-ant-prueba", "limite_ia": 2}


class ClienteFalso:
    def __init__(self, texto="1. Paso uno\n📄 Fuente: Swiss Medical", stop="end_turn"):
        self.pedidos = []
        responder = lambda **kw: (self.pedidos.append(kw) or
                                  SimpleNamespace(stop_reason=stop, content=[SimpleNamespace(type="text", text=texto)]))
        self.messages = SimpleNamespace(create=responder)
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=responder))


def setup_function():
    ia._cupo.update(dia=None, usadas=0)


def test_apagada_sin_clave():
    assert not ia.disponible({})
    assert ia.disponible(CFG)
    assert ia.configuracion({"anthropic_clave": "x"})[1:] == (ia.MODELO_POR_DEFECTO, ia.LIMITE_POR_DEFECTO)


def test_no_manda_dni_ni_matriculas():
    for p in ("dni 25333620", "el paciente 25.333.620", "matricula de abalos", "cuil 20-25333620-1"):
        assert ia.tiene_datos_sensibles(p), p
    cliente = ClienteFalso()
    r = ia.preguntar("dni 25333620 osdop", CFG, date(2026, 12, 2), cliente)
    assert not r.ok and cliente.pedidos == []
    assert not ia.tiene_datos_sensibles("como cargo una receta de swiss medical 2x1 al 30%")


def test_responde_con_los_documentos_y_la_fecha():
    cliente = ClienteFalso()
    r = ia.preguntar("¿cómo cargo una receta de Swiss Medical?", CFG, date(2026, 12, 2), cliente)
    assert r.ok and "Fuente" in r.texto
    pedido = cliente.pedidos[0]
    sistema = pedido["system"][0]["text"]
    assert "Base de consultas" in sistema and "Instructivos" in sistema
    assert "## 11." not in sistema  # el registro de cambios no se manda
    assert "padron" not in sistema.lower() or "padron_osdop" not in sistema
    assert "02/12/2026" in pedido["messages"][0]["content"]
    assert pedido["model"] == "claude-sonnet-5-5" and pedido["fallbacks"] == "default"


def test_haiku_sin_respaldo():
    cliente = ClienteFalso()
    ia.preguntar("bono andromaco", {**CFG, "modelo_ia": "claude-haiku-5-5"}, date(2026, 12, 2), cliente)
    assert "fallbacks" not in cliente.pedidos[0]


def test_cupo_diario():
    cliente, hoy = ClienteFalso(), date(2026, 12, 2)
    assert ia.preguntar("a", CFG, hoy, cliente).ok
    assert ia.preguntar("b", CFG, hoy, cliente).ok
    r = ia.preguntar("c", CFG, hoy, cliente)
    assert not r.ok and r.texto == ia.SIN_CUPO and len(cliente.pedidos) == 2
    assert ia.preguntar("d", CFG, date(2026, 12, 3), cliente).ok  # al otro día se reinicia


def test_si_no_quiere_responder_dice_no_cargado():
    r = ia.preguntar("algo", CFG, date(2026, 12, 2), ClienteFalso(texto="", stop="refusal"))
    assert r.texto == ia.NO_CARGADO


def test_error_de_red():
    class Roto(ClienteFalso):
        def __init__(self):
            super().__init__()
            def falla(**kw):
                raise RuntimeError("sin internet")
            self.beta = SimpleNamespace(messages=SimpleNamespace(create=falla))
    r = ia.preguntar("algo", CFG, date(2026, 12, 2), Roto())
    assert not r.ok and r.texto == ia.ERROR
