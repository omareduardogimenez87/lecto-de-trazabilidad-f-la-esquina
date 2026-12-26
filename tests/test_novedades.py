"""🔔 Campanitas de novedades en el ☰ Menú (Edu, 26/12/2026)."""

from datetime import date

from streamlit.testing.v1 import AppTest

import novedades
from lector import registro
from lector.ofertas import Oferta
from test_app import _con_perfiles, _entrar


def _oferta(id_, desde=None, hasta=None):
    return Oferta(id=id_, producto="X", presentacion="", codigo="1", laboratorio="", oferta="20%", descuento=0.2,
                  precio=None, desde=desde, hasta=hasta, nota="")


def test_ofertas_que_empiezan_o_terminan_hoy():
    hoy = date(2026, 12, 26)
    lista = [_oferta("a", desde=hoy), _oferta("b", hasta=hoy), _oferta("c", desde=date(2026, 12, 1), hasta=date(2026, 12, 30))]
    assert novedades.ofertas_del_dia(lista, hoy) == ("empieza:a", "termina:b")


def test_campanita_con_numero_y_se_apaga_al_abrir(monkeypatch):
    class Sesion(dict):
        def setdefault(self, k, v):
            return super().setdefault(k, v)

    import streamlit as st
    monkeypatch.setattr(st, "session_state", Sesion())
    novedades.guardar({"modo_german": ("1", "2")})
    assert novedades.con_campanita("Bandeja", "modo_german") == "Bandeja 🔔 2"
    assert novedades.con_campanita("Precios", "modo_precios") == "Precios"
    novedades.marcar_visto("modo_german")
    assert novedades.con_campanita("Bandeja", "modo_german") == "Bandeja"
    novedades.guardar({"modo_german": ("1", "2", "3")})  # llegó uno más: vuelve a sonar, con 1
    assert novedades.con_campanita("Bandeja", "modo_german") == "Bandeja 🔔 1"


def test_german_roc_ve_campanita_con_mensajes_nuevos_y_se_apaga_al_abrir():
    registro.guardar_pedido("Yessi", "Faltante", "falta algo", "Mostrador")
    registro.guardar_pedido("Silvia", "Faltante", "falta otro", "Mostrador")
    novedades._pedidos_nuevos.clear()
    at = _entrar(_con_perfiles(), "roc")
    assert not at.exception
    assert "🔔 2" in at.sidebar.button(key="menu_modo_german").label  # entra directo a su bandeja y ya le avisa
    at.sidebar.button(key="menu_inicio").click().run()
    assert "🔔 2" in at.sidebar.button(key="menu_modo_german").label
    at.sidebar.button(key="menu_modo_german").click().run()
    assert not at.exception
    assert "🔔" not in at.sidebar.button(key="menu_modo_german").label


def test_omar_ve_campanita_en_bandeja_de_entrada_por_borradores_pendientes():
    registro.guardar_borrador({"codigo": "7790000000001", "oferta": "20%", "propuso": "Yessi"})
    novedades._borradores_pendientes.clear()
    at = _entrar(_con_perfiles(), "omar1")
    assert not at.exception
    assert "🔔 1" in at.sidebar.button(key="menu_modo_entrada").label


def test_mostrador_no_ve_campanitas_de_la_bandeja_de_german():
    registro.guardar_pedido("Yessi", "Faltante", "falta algo", "Mostrador")
    novedades._pedidos_nuevos.clear()
    at = _entrar(_con_perfiles(), "mostra")
    assert not at.exception
    assert all("🔔" not in b.label for b in at.sidebar.button)


def test_campanita_de_precios_por_cambio_de_precio_de_hoy(tmp_path, monkeypatch):
    monkeypatch.setattr(registro, "ARCHIVO_CAMBIOS", tmp_path / "cambios_precio.csv")
    registro._escribir_cambios([[registro.ahora().strftime(registro.FORMATO_FECHA), "Yessi", "7790000000001", "X", "",
                                 "100", "120", "corrigio"]])
    import quien_cambio
    quien_cambio._leer.clear()
    ids = novedades.cambios_de_precio_hoy()
    assert len(ids) == 1 and ids[0].startswith("cambio:")
