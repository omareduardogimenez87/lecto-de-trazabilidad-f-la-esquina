"""Edu (27/12/2026): el chat tiene que entender frases naturales de mostrador y decidir dónde cargarlas; si duda, pregunta."""
import re

import pytest

import chat_german
import dictado
from frases_mostrador import FRASES


def test_hay_al_menos_60_frases_de_todos_los_tipos():
    assert len(FRASES) >= 60
    destinos = {d.split(":")[0] for _, d in FRASES}
    assert {"faltante", "sobrante", "reposicion", "haberes", "sugerencia", "insumos", "zafiro", "otro", "duda"} <= destinos


@pytest.mark.parametrize("frase,esperado", FRASES)
def test_cada_frase_va_a_su_lugar(frase, esperado):
    got = dictado.destino(frase, chat_german._buscar)
    if esperado.startswith("duda:"):
        assert got.startswith("duda:") and set(got[5:].split("|")) <= set(esperado[5:].split("|")) | {"faltante", "reposicion"}, got
    else:
        assert got == esperado, got
