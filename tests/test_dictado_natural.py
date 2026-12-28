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
        assert got.startswith("duda:") and set(got[5:].split("|")) <= set(esperado[5:].split("|")) | {"faltante", "sobrante", "reposicion"}, got
    else:
        assert got == esperado, got


from frases_nuevas import NUEVAS  # noqa: E402
from frases_productos import PRODUCTOS  # noqa: E402


@pytest.mark.parametrize("frase,esperado", NUEVAS)
def test_frases_nuevas_a_ciegas(frase, esperado):
    assert dictado.destino(frase, chat_german._buscar) == esperado


@pytest.mark.parametrize("frase,palabra", PRODUCTOS)
def test_productos_mal_dictados_se_encuentran(frase, palabra):
    r = dictado.entender(frase, chat_german._buscar)
    it = r["items"][0]
    cand = [it.get("nombre", "")] + [f"{c['producto']} {c['presentacion']}" for c in it.get("candidatos", [])]
    assert r["tipo"] == "faltante" and any(palabra in x.upper() for x in cand[:2]), cand[:2]


def test_dos_articulos_sin_cantidad_se_cargan_los_dos():
    r = dictado.entender("alcohol en gel y barbijos, no queda nada", chat_german._buscar)
    assert len(r["items"]) == 2 and "barbijos" in str(r["items"][1]).lower() and "alcohol" in str(r["items"][0]).lower()


from frases_nuevas import CIEGAS2  # noqa: E402


@pytest.mark.parametrize("frase,esperado", CIEGAS2)
def test_segunda_vuelta_a_ciegas(frase, esperado):
    assert dictado.destino(frase, chat_german._buscar) == esperado


def test_regla_general_sin_articulo_reconocido_no_carga_directo():
    for f in ("me falta plata en la caja", "faltó Silvia hoy", "falta el precio en la góndola de solares"):
        assert not dictado.destino(f, chat_german._buscar).split(":")[0] in ("faltante", "sobrante", "reposicion")
    assert dictado.destino("falta zzxqv por 30", chat_german._buscar) == "duda:faltante|otro"
    assert dictado.destino("Bayaspirina por 30", chat_german._buscar).startswith("duda:")
