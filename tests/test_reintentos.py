"""La planilla de Google a veces contesta 'probá de nuevo': se reintenta y, si sigue, se avisa sin caerse (7/12/2026)."""
import pytest

from lector import registro


class _Respuesta:
    def __init__(self, codigo):
        self.status_code = codigo

    def json(self):
        return {"error": {"code": self.status_code, "message": "cuota", "status": "RESOURCE_EXHAUSTED"}}

    text = "cuota"


def _error(codigo):
    from gspread.exceptions import APIError

    return APIError(_Respuesta(codigo))


def test_reintenta_y_sale_bien(monkeypatch):
    monkeypatch.setattr(registro, "ESPERAS_REINTENTO", (0, 0, 0))
    intentos = []

    @registro.con_reintentos
    def leer():
        intentos.append(1)
        if len(intentos) < 3:
            raise _error(429)
        return "ok"

    assert leer() == "ok" and len(intentos) == 3


def test_si_sigue_fallando_avisa_planilla_ocupada(monkeypatch):
    monkeypatch.setattr(registro, "ESPERAS_REINTENTO", (0, 0))

    @registro.con_reintentos
    def leer():
        raise _error(503)

    with pytest.raises(registro.PlanillaOcupada):
        leer()


def test_un_error_que_no_es_de_esperar_no_se_reintenta(monkeypatch):
    monkeypatch.setattr(registro, "ESPERAS_REINTENTO", (0, 0))
    intentos = []

    @registro.con_reintentos
    def leer():
        intentos.append(1)
        raise _error(403)

    with pytest.raises(Exception) as e:
        leer()
    assert not isinstance(e.value, registro.PlanillaOcupada) and len(intentos) == 1


def test_borradores_reintentan_con_google(monkeypatch):
    """7/12/2026: guardar un precio temporal se caía con APIError al leer la fila 1 de la hoja de borradores."""
    monkeypatch.setattr(registro, "ESPERAS_REINTENTO", (0, 0))
    intentos = []

    class Hoja:
        def row_values(self, n):
            intentos.append(1)
            raise _error(503)

    monkeypatch.setattr(registro, "_lugar_borradores", lambda crear=False: Hoja())
    with pytest.raises(registro.PlanillaOcupada):
        registro.guardar_borrador({"propuso": "Yessi", "producto": "Crema"}, estado=registro.TEMPORAL)
    assert len(intentos) == 3
