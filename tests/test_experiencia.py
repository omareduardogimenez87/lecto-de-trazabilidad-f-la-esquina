"""😊 Experiencia de clientes (Edu, 23/12/2026): 5 caritas en ?consulta-clientes y resumen para Omar."""
from datetime import datetime
from pathlib import Path

import pandas as pd
from streamlit.testing.v1 import AppTest

import experiencia
from lector import registro

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def _app():
    at = AppTest.from_file(APP, default_timeout=60)
    at.secrets.update(clave_app="mostra", clave_omar="omar1", clave_lista_precios="precios", entran_todos_los_perfiles=True)
    at.query_params["consulta-clientes"] = ""
    return at


def test_carita_feliz_se_anota_sin_preguntar(tmp_path, monkeypatch):
    monkeypatch.setattr(registro, "ARCHIVO_EXPERIENCIA", tmp_path / "exp.csv")
    at = _app()
    at.run()
    assert not at.exception and [b for b in at.button if b.key == "exp_4"]
    at.button(key="exp_4").click().run()
    assert not at.exception and any("Gracias" in m.value for m in at.markdown)
    df = registro.leer_experiencia()
    assert list(df["puntaje"]) == ["4"]


def test_sugerencia_y_contacto_opcionales(tmp_path, monkeypatch):
    monkeypatch.setattr(registro, "ARCHIVO_EXPERIENCIA", tmp_path / "exp.csv")
    at = _app()
    at.run()
    at.button(key="exp_1").click().run()  # se anota al toque
    assert list(registro.leer_experiencia()["puntaje"]) == ["1"]
    at.button(key="exp_abrir").click().run()
    assert not at.text_input  # nombre y celular solo aparecen si tilda que quiere que lo contacten (Edu, 27/12/2026)
    at.button(key="exp_enviar").click().run()  # vacío: no guarda
    assert at.error and len(registro.leer_experiencia()) == 1
    at.checkbox(key="_exp_acepta").check().run()
    at.text_input(key="_exp_celular").input("3851234567").run()
    at.text_area(key="_exp_comentario").input("Tardaron mucho").run()
    at.button(key="exp_enviar").click().run()
    df = registro.leer_experiencia()
    assert len(df) == 2 and df.iloc[1]["tipo"] == "detalle" and df.iloc[1]["celular"] == "3851234567" and df.iloc[1]["contactar"] == "SI"
    assert "_exp_celular" not in at.session_state  # se borró lo escrito
    r = experiencia.resumen(df.assign(fecha=registro.ahora().strftime(registro.FORMATO_FECHA)), "hoy", registro.ahora())
    assert r["cantidad"] == 1 and r["comentarios"][0]["celular"] == "3851234567"


def test_cancelar_borra_lo_escrito(tmp_path, monkeypatch):
    monkeypatch.setattr(registro, "ARCHIVO_EXPERIENCIA", tmp_path / "exp.csv")
    at = _app()
    at.run()
    at.button(key="exp_4").click().run()
    at.button(key="exp_abrir").click().run()
    at.checkbox(key="_exp_acepta").check().run()
    at.text_input(key="_exp_celular").input("3851234567").run()
    at.button(key="exp_cancelar").click().run()
    assert "_exp_celular" not in at.session_state and len(registro.leer_experiencia()) == 1


def test_resumen_promedio_y_periodos():
    df = pd.DataFrame({"fecha": ["20/12/2026 10:00:00", "23/12/2026 09:00:00", "23/12/2026 11:00:00"],
                       "puntaje": ["5", "2", "4"], "comentario": ["", "Mucha espera", ""],
                       "celular": ["", "", ""], "nombre": ["", "", ""], "contactar": ["", "", ""], "tipo": ["", "", ""]})
    hoy = datetime(2026, 12, 23, 12, 0)
    r = experiencia.resumen(df, "hoy", hoy)
    assert r["cantidad"] == 2 and r["promedio"] == 3.0 and r["comentarios"][0]["texto"] == "Mucha espera"
    assert experiencia.resumen(df, "todo", hoy)["cantidad"] == 3
    assert experiencia.resumen(df.iloc[0:0], "hoy", hoy)["promedio"] is None


def test_listo_vuelve_el_escaner_y_la_encuesta_tapa_el_escaner(tmp_path, monkeypatch):
    monkeypatch.setattr(registro, "ARCHIVO_EXPERIENCIA", tmp_path / "exp.csv")
    at = _app()
    at.run()
    assert at.text_input(key="pistola_0")  # pantalla normal con escáner
    at.button(key="exp_5").click().run()
    assert not [t for t in at.text_input if t.key == "pistola_0"]  # la encuesta ocupa su lugar
    assert not at.exception and at.button(key="exp_listo")
    at.button(key="exp_listo").click().run()
    assert at.button(key="exp_volver") and [t for t in at.text_input if t.key == "pistola_0"]  # 10 s de gracias, con el escáner listo
    at.button(key="exp_volver").click().run()
    assert [t for t in at.text_input if t.key == "pistola_0"] and not [b for b in at.button if b.key == "exp_listo"]
    assert len(registro.leer_experiencia()) == 1


def test_sin_tocar_un_minuto_vuelve_el_escaner(tmp_path, monkeypatch):
    monkeypatch.setattr(registro, "ARCHIVO_EXPERIENCIA", tmp_path / "exp.csv")
    at = _app()
    at.run()
    at.button(key="exp_2").click().run()
    at.button(key="exp_abrir").click().run()
    at.checkbox(key="_exp_acepta").check().run()
    at.text_input(key="_exp_celular").input("3851234567").run()
    at.button(key="exp_vencio").click().run()  # lo aprieta el navegador al pasar 1 minuto sin actividad
    assert [t for t in at.text_input if t.key == "pistola_0"] and "_exp_celular" not in at.session_state
    assert len(registro.leer_experiencia()) == 1 and experiencia.SEGUNDOS_INACTIVO == 60


def test_las_caritas_vuelven_solas_por_los_tres_caminos_varias_veces(tmp_path, monkeypatch):
    """Edu (24/12/2026): después de cada encuesta (Listo, Enviar o el minuto sin uso) las caritas vuelven solas."""
    monkeypatch.setattr(registro, "ARCHIVO_EXPERIENCIA", tmp_path / "exp.csv")
    at = _app()
    at.run()

    def hay_caritas():
        return all([b for b in at.button if b.key == f"exp_{n}"] for n in range(1, 6)) and any(t.key == "pistola_0" for t in at.text_input)

    for _ in range(2):  # dos vueltas seguidas, sin recargar
        at.button(key="exp_4").click().run()  # camino 1: Listo
        at.button(key="exp_listo").click().run()
        at.button(key="exp_volver").click().run()  # termina la cuenta de 10 s (o un toque la saltea)
        assert hay_caritas() and "_exp_listo" not in at.session_state
        at.button(key="exp_3").click().run()  # camino 2: Enviar con sugerencia
        at.button(key="exp_abrir").click().run()
        at.text_area(key="_exp_comentario").input("Todo bien").run()
        at.button(key="exp_enviar").click().run()
        at.button(key="exp_volver").click().run()
        assert hay_caritas() and "_exp_listo" not in at.session_state
        at.button(key="exp_2").click().run()  # camino 3: un minuto sin uso
        at.button(key="exp_vencio").click().run()
        assert hay_caritas() and "_exp_listo" not in at.session_state
    assert len(registro.leer_experiencia()) == 8  # 6 caritas + 2 sugerencias


def test_escanear_durante_el_gracias_lo_corta_y_muestra_el_precio(tmp_path, monkeypatch):
    """Edu (24/12/2026): al empezar a escanear el siguiente producto, las caritas vuelven solas."""
    monkeypatch.setattr(registro, "ARCHIVO_EXPERIENCIA", tmp_path / "exp.csv")
    at = _app()
    at.run()
    at.button(key="exp_5").click().run()
    at.button(key="exp_listo").click().run()
    assert [b for b in at.button if b.key == "exp_volver"]  # agradeciendo
    at.text_input(key="pistola_0").input("7795345125862").run()  # escanea otro producto
    assert not at.exception and any("INVICTUS" in m.value for m in at.markdown)  # no se pierde el código
    assert [b for b in at.button if b.key == "exp_5"] and not [b for b in at.button if b.key == "exp_volver"]


def test_omar_ve_los_resultados_a_un_toque_en_el_menu_y_los_demas_no(tmp_path, monkeypatch):
    """Edu (24/12/2026): ☰ Menú → 😊 Experiencia de clientes, sin pedir otra clave; solo el perfil Omar."""
    from test_app import _con_perfiles, _entrar, abrir

    monkeypatch.setattr(registro, "ARCHIVO_EXPERIENCIA", tmp_path / "exp.csv")
    registro.anotar_experiencia(5)
    registro.anotar_experiencia(2, "Mucha espera", "3851234567", "Ana", True, "detalle")
    experiencia.olvidar()
    at = _entrar(_con_perfiles(), "omar1")
    assert "menu_modo_tablero" in [b.key for b in at.sidebar.button]  # va adentro del Tablero (Edu, 27/12/2026)
    abrir(at, "modo_tablero")
    at.session_state["tab_tema"] = "clientes"
    at.run()
    assert not at.exception and any("Mucha espera" in m.value and "3851234567" in m.value for m in at.markdown)
    for clave in ("mostra", "farma", "perfu"):
        otro = _entrar(_con_perfiles(), clave)
        assert "menu_modo_tablero" not in [b.key for b in otro.button]


def _comentarios(*pares):
    return {"cantidad": 6, "promedio": 3.0, "por_puntaje": {1: 1, 2: 1, 3: 1, 4: 1, 5: 2},
            "comentarios": [{"cuando": "24/12 10:00", "puntaje": p, "texto": t, "celular": "", "nombre": "", "contactar": False}
                            for p, t in pares]}


def test_temas_de_los_comentarios():
    assert "trato" in experiencia.temas_de("Me atendieron con mala cara")
    assert "espera" in experiencia.temas_de("Esperé muchísimo, había una cola enorme")
    assert "asesoramiento" in experiencia.temas_de("No me explicaron cómo tomarlo")
    assert "precios" in experiencia.temas_de("Todo muy caro, falta una oferta")
    assert "stock" in experiencia.temas_de("No tenían el medicamento")
    assert experiencia.temas_de("Gracias por todo") == []
    assert "precios" not in experiencia.temas_de("Me atendieron con mala cara")  # "cara" de rostro no es de precio
    assert "stock" not in experiencia.temas_de("Me explicaron cómo tomar el medicamento")


def test_que_mejorar_pone_la_atencion_primero_y_las_bajas_adelante():
    r = _comentarios((5, "Excelente atención de Silvia"), (2, "Esperé mucho en la fila"), (1, "Me trataron mal, mala cara"),
                      (4, "Los precios podrían ser mejores"), (3, "Quiero más variedad"), (4, "Gracias"))
    m = experiencia.que_mejorar(r)
    assert m["bajas"] == 2 and m["pct_bajas"] == 33
    titulos = [f["clave"] for f in m["atencion"]]
    assert titulos[0] == "trato" and "espera" in titulos  # trato: 1 baja + 1 alta; espera: 1 baja
    assert m["atencion"][0]["comentarios"][0]["puntaje"] == 1  # la baja va antes que la alta
    assert [f["clave"] for f in m["otros"]] == ["precios", "stock"] or {"precios", "stock"} <= {f["clave"] for f in m["otros"]}
    assert [c["texto"] for c in m["sin_tema"]] == ["Gracias"]


def test_omar_ve_el_resumen_de_que_mejorar(tmp_path, monkeypatch):
    from test_app import _con_perfiles, _entrar, abrir

    monkeypatch.setattr(registro, "ARCHIVO_EXPERIENCIA", tmp_path / "exp.csv")
    registro.anotar_experiencia(1)
    registro.anotar_experiencia(1, "Mala atención, me trataron mal", tipo="detalle")
    experiencia.olvidar()  # la lectura se guarda 60 s: que no traiga datos de otra prueba
    at = _entrar(_con_perfiles(), "omar1")
    abrir(at, "modo_tablero")
    at.session_state["tab_tema"] = "clientes"
    at.run()
    assert not at.exception and any("Qué mejorar en la atención" in m.value for m in at.markdown)
    assert any("Trato y amabilidad" in e.label for e in at.expander)


def test_area_y_motivos_van_en_columnas_propias(tmp_path, monkeypatch):
    """Edu, 27/12/2026: el área (opcional) y los motivos para tocar se guardan aparte del texto, en columnas nuevas."""
    monkeypatch.setattr(registro, "ARCHIVO_EXPERIENCIA", tmp_path / "exp.csv")
    at = _app()
    at.run()
    at.button(key="exp_2").click().run()
    at.button(key="exp_abrir").click().run()
    at.button(key="exp_area_2").click().run()  # Caja
    assert at.session_state["_exp_area"] == "Caja"
    at.pills(key="_exp_mot_baja").set_value(["Mucha espera", "Precio"]).run()
    at.button(key="exp_enviar").click().run()
    df = registro.leer_experiencia()
    assert df.iloc[1]["area"] == "Caja" and df.iloc[1]["motivos"] == "Mucha espera | Precio" and df.iloc[1]["comentario"] == ""
    assert list(df.columns)[-2:] == ["area", "motivos"]


def test_pregunta_cambia_con_las_estrellas(tmp_path, monkeypatch):
    monkeypatch.setattr(registro, "ARCHIVO_EXPERIENCIA", tmp_path / "exp.csv")
    at = _app()
    at.run()
    at.button(key="exp_5").click().run()
    at.button(key="exp_abrir").click().run()
    assert at.text_area(key="_exp_comentario").label == "¿Qué fue lo que más te gustó?" and at.pills(key="_exp_mot_alta")
    at2 = _app()
    at2.run()
    at2.button(key="exp_1").click().run()
    at2.button(key="exp_abrir").click().run()
    assert at2.text_area(key="_exp_comentario").label.startswith("¿Qué pasó?")


def test_archivo_viejo_sin_area_se_actualiza_sin_perder_nada(tmp_path, monkeypatch):
    arch = tmp_path / "exp.csv"
    arch.write_text("fecha;puntaje;comentario;celular;nombre;contactar;tipo;punto\n01/01/2026 10:00;4;Todo bien;;;;detalle;\n", encoding="utf-8-sig")
    monkeypatch.setattr(registro, "ARCHIVO_EXPERIENCIA", arch)
    registro._anotar_experiencia(3, "x", tipo="detalle", area="Caja", motivos="Precio")
    df = registro.leer_experiencia()
    assert len(df) == 2 and df.iloc[0]["comentario"] == "Todo bien" and df.iloc[1]["area"] == "Caja"


# ------------------------------------------------------------------ campanita y resumen por área (Edu, 27/12/2026)
def _df_ejemplo():
    f = lambda d: f"{d} 10:00:00"  # noqa: E731
    filas = [  # fecha, puntaje, comentario, celular, nombre, contactar, tipo, punto, area, motivos
        [f("05/12/2026"), "5", "", "", "", "", "carita", "", "", ""],      # vieja, sin área
        [f("06/12/2026"), "2", "", "", "", "", "carita", "", "", ""],      # vieja, sin área, baja
        [f("20/12/2026"), "1", "", "", "", "", "carita", "", "", ""],
        [f("20/12/2026"), "1", "Mucha cola", "3851234567", "Ana", "SI", "detalle", "", "Caja", "Mucha espera | Precio"],
        [f("21/12/2026"), "5", "", "", "", "", "carita", "", "", ""],
        [f("21/12/2026"), "5", "Genial", "", "", "", "detalle", "", "Caja", "Buena atención"],
        [f("22/12/2026"), "4", "", "", "", "", "carita", "", "", ""],
    ]
    return pd.DataFrame(filas, columns=registro.COLUMNAS_EXPERIENCIA)


def test_resumen_por_area_cuenta_las_viejas_como_sin_area():
    t = experiencia.por_area(_df_ejemplo())
    dic = {(r.mes, r.area): r for r in t.itertuples()}
    caja = dic[("2026-12", "Caja")]
    assert caja.respuestas == 2 and caja.promedio == 3.0 and caja.pct_bajas_1_2_estrellas == 50.0
    assert "Mucha espera (1)" in caja.motivos_principales and "Buena atención (1)" in caja.motivos_principales
    sin = dic[("2026-12", "Sin área")]
    assert sin.respuestas == 3 and round(sin.promedio, 2) == 3.67 and round(sin.pct_bajas_1_2_estrellas, 1) == 33.3
    assert t["respuestas"].sum() == 5 and "3851234567" not in t.to_csv()


def test_excel_en_tablas_limpias_sin_datos_personales():
    import io

    from openpyxl import load_workbook

    wb = load_workbook(io.BytesIO(experiencia.excel_resumen(_df_ejemplo())))
    assert wb.sheetnames == ["Resumen", "Motivos", "Respuestas"]
    assert [c.value for c in wb["Resumen"][1]] == experiencia.COLUMNAS_RESUMEN and wb["Resumen"].tables
    todo = " ".join(str(c.value) for ws in wb for fila in ws.iter_rows() for c in fila)
    assert "3851234567" not in todo and "Ana" not in todo and "Mucha cola" not in todo


def test_campanita_con_opiniones_bajas_recientes(tmp_path, monkeypatch):
    monkeypatch.setattr(registro, "ARCHIVO_EXPERIENCIA", tmp_path / "exp.csv")
    experiencia.olvidar()
    assert experiencia.bajas_recientes() == ()
    registro._anotar_experiencia(5)
    registro._anotar_experiencia(2)
    registro._anotar_experiencia(1, "no me gustó", "3851234567", "Ana", True, "detalle")  # el detalle no suma otra campanita
    experiencia.olvidar()
    ids = experiencia.bajas_recientes()
    assert len(ids) == 1 and "3851234567" not in "".join(ids) and "Ana" not in "".join(ids)


def test_linea_sin_contacto_oculta_nombre_y_celular():
    c = {"cuando": "20/12 10:00", "puntaje": 1, "texto": "Mucha cola", "celular": "3851234567", "nombre": "Ana",
         "contactar": True, "area": "Caja", "motivos": "Mucha espera | Precio"}
    con, sin = experiencia._linea_comentario(c, True), experiencia._linea_comentario(c, False)
    assert "3851234567" in con and "Ana" in con
    assert "3851234567" not in sin and "Ana" not in sin and "contacten" not in sin and "Caja" in sin and "Mucha espera, Precio" in sin


def _entrar_con(clave, tmp_path, monkeypatch):
    monkeypatch.setattr(registro, "ARCHIVO_EXPERIENCIA", tmp_path / "exp.csv")
    experiencia.olvidar()
    registro._anotar_experiencia(1)
    registro._anotar_experiencia(1, "Mala atención", "3851234567", "Ana", True, "detalle", area="Caja", motivos="Mucha espera")
    experiencia.olvidar()
    at = AppTest.from_file(APP, default_timeout=90)
    at.secrets.update(clave_app="mostra", clave_german="roc", clave_omar="omar1", entran_todos_los_perfiles=True)
    at.run()
    at.text_input(key="clave_ingresada").input(clave).run()
    assert not at.exception
    return at


import pytest  # noqa: E402


@pytest.mark.parametrize("clave", ["omar1", "roc"])
def test_omar_y_german_ven_la_campanita_de_opiniones_bajas(clave, tmp_path, monkeypatch):
    if True:
        at = _entrar_con(clave, tmp_path, monkeypatch)
        botones = [b.label for b in at.sidebar.button] + [e.label for e in at.sidebar.expander]
        assert any("Tablero de información" in b and "🔔" in b for b in botones), (clave, botones)
        at.sidebar.button(key="menu_modo_tablero").click().run()
        at.session_state["tab_tema"] = "clientes"  # desde la portada del 28/12: el tema Clientes
        at.run()
        txt = " ".join(str(m.value) for m in at.markdown)
        assert "3851234567" in txt and "Ana" in txt and "opinión baja" in txt, clave  # Germán ROC ve lo mismo que Omar (Edu, 27/12/2026)
