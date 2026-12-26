"""Consultas rápidas: busca en el archivo .md y sigue sus reglas (sin IA)."""

import re
from datetime import date, timedelta
from pathlib import Path

from streamlit.testing.v1 import AppTest

from lector import consultas

APP = str(Path(__file__).resolve().parent.parent / "app.py")
BASE = consultas.leer()
# Las fechas salen del período cargado en la sección 2.1, así los tests
# siguen andando cuando Edu cambia el horario cada viernes.
INICIO, FIN = BASE.periodo
EN_PERIODO = INICIO + timedelta(days=3)  # martes, dentro del horario cargado
FUERA = FIN + timedelta(days=1)
DIA_PROMO = date(2026, 11, 24)  # para las promos (no depende del horario)


def test_lee_categorias_y_periodo():
    etiquetas = [s.etiqueta for s in BASE.secciones]
    assert "💳 Obras sociales" in etiquetas
    assert not any("Reglas" in e or "Registro" in e for e in etiquetas)
    assert INICIO.weekday() == 5 and FIN.weekday() == 4  # de sábado a viernes
    assert (FIN - INICIO).days == 6


def test_busca_sin_importar_tildes_ni_mayusculas():
    r = consultas.buscar(BASE, "galeno", EN_PERIODO)
    assert any("❌ No" in t for _, t in r["datos"])
    assert consultas.buscar(BASE, "PREVENCIÓN token", EN_PERIODO)["datos"]
    assert consultas.buscar(BASE, "prevencion token", EN_PERIODO)["datos"]


def test_lo_dudoso_dice_a_confirmar():
    r = consultas.buscar(BASE, "vale salud", EN_PERIODO)
    assert any(consultas.A_CONFIRMAR in t for _, t in r["datos"])


def test_sin_dato_no_inventa():
    r = consultas.buscar(BASE, "zzzqqq", EN_PERIODO)
    assert not r["datos"] and not r["hoy"] and not r["salud"]


def test_consultas_de_salud_van_a_la_farmaceutica():
    for q in ("dosis de ibuprofeno", "¿para qué sirve el Dutide?", "lo puede tomar una embarazada"):
        r = consultas.buscar(BASE, q, EN_PERIODO)
        assert r["salud"] and not r["datos"]


def test_quien_trabaja_hoy():
    r = consultas.buscar(BASE, "quién trabaja hoy", EN_PERIODO)
    columna, gente = r["hoy"]
    assert columna.startswith((f"Mar {EN_PERIODO.day:02d}", f"Mar {EN_PERIODO.day}"))  # puede decir "(feriado)"
    assert gente
    assert all(h != "—" for _, _, h in gente)  # solo los que figuran ese día
    assert all(p != "Germán Ibarra" for p, _, _ in gente)  # no figura en el horario


def test_horario_fuera_del_periodo():
    r = consultas.buscar(BASE, "horario", FUERA)
    assert r["sin_horario"] and not r["hoy"]
    r = consultas.buscar(BASE, "yessi", FUERA)
    assert r["sin_horario"]
    assert not any("15:30" in t for _, t in r["datos"])


def test_promo_vencida():
    r = consultas.buscar(BASE, "andromaco avanter", date(2026, 12, 1))
    assert any("vencida" in t for _, t in r["datos"])
    r = consultas.buscar(BASE, "andromaco avanter", DIA_PROMO)
    assert not any("vencida" in t for _, t in r["datos"])
    promos = next(s for s in BASE.secciones if s.numero == "7")
    assert "vencida" in consultas.marcar_promos(promos.contenido, date(2026, 12, 1))


def test_la_app_muestra_consultas():
    at = AppTest.from_file(APP, default_timeout=60).run()
    caja = next(t for t in at.text_input if t.key == "consulta_txt")
    at.text_input(key="consulta_txt").input("osde"); at.button(key="btn_buscar").click().run()
    assert not at.exception
    assert any("OSDE" in m.value for m in at.markdown)
    at.text_input(key="consulta_txt").input("zzzqqq"); at.button(key="btn_buscar").click().run()
    assert not at.exception and not any(consultas.SIN_DATO in i.value for i in at.info)
    at.text_input(key="consulta_txt").input(""); at.button(key="btn_buscar").click().run()
    # Accesos rápidos por grupo (Edu, 7/12/2026): Precios y ofertas, Medicamentos, Obras sociales, Personal.
    opciones = [o for p in at.pills if (p.key or "").startswith("acc_grupo_") for o in p.options]
    # Según la versión de Streamlit, las opciones de los botones vienen con o sin el emoji del principio.
    sin_emoji = {re.sub(r"^[^\w]+", "", o) for o in opciones}
    assert {"Ofertas", "Cajones", "Psicotrópicos y estupefacientes (ANMAT)"} <= sin_emoji
    at.session_state["consulta_cat"] = "🗄️ Cajones"
    at.run()
    assert not at.exception and any("CAJON 2-A" in str(d.value.values.tolist()) for d in at.dataframe)
    at.text_input(key="consulta_txt").input("alvetide"); at.button(key="btn_buscar").click().run()  # el PICC se sigue encontrando escribiendo
    assert any("Alvetide" in m.value for m in at.markdown)
    at.text_input(key="consulta_txt").input("andromaco"); at.button(key="btn_buscar").click().run()  # las promos se siguen encontrando escribiendo
    assert any("Andrómaco" in m.value for m in at.markdown)


def test_medicamento_de_cobertura():
    from lector.consultas import medicamento_de_cobertura
    assert medicamento_de_cobertura("ibuprofeno cobertura") == ("ibuprofeno", ["vale", "pami", "osdop"])
    assert medicamento_de_cobertura("Tafirol 1g cobertura pami") == ("Tafirol 1g", ["pami"])
    assert medicamento_de_cobertura("Clinal cobertura vale salud") == ("Clinal", ["vale"])
    assert medicamento_de_cobertura("ibuprofeno") is None
    assert medicamento_de_cobertura("Factor ae vale salud") is None
    assert medicamento_de_cobertura("Factor ae vale salud", con_fuente=True) == ("Factor ae", ["vale"])
    assert medicamento_de_cobertura("pami", con_fuente=True) is None


def test_filtros_de_variantes_del_vademecum():
    from lector import vademecum

    lista = [
        vademecum.Cobertura("LEVOTIROXINA 50 mcg comp.x 50", "Lab A", "levotiroxina", "20 %", marca="LEVOTIROXINA"),
        vademecum.Cobertura("LEVOTIROXINA 100 mcg comp.x 50", "Lab A", "levotiroxina", "20 %", marca="LEVOTIROXINA"),
        vademecum.Cobertura("T4 MONTPELLIER 100 mcg comp.x 50", "Montpellier", "levotiroxina", "40 %", marca="T4 MONTPELLIER"),
        vademecum.Cobertura("T4 MONTPELLIER 25 mcg gts.x 20", "Montpellier", "levotiroxina", "40 %", marca="T4 MONTPELLIER"),
    ]
    assert len(vademecum.buscar(lista, "t4 levo")) == 4  # t4 = levotiroxina
    v = vademecum.variantes(lista)
    assert v["Dosis"] == ["25 mcg", "50 mcg", "100 mcg"]
    assert v["Presentación"] == ["Comprimidos", "Gotas"]
    assert set(v["Marca"]) == {"LEVOTIROXINA", "T4 MONTPELLIER"}
    f = vademecum.filtrar(lista, {"Dosis": ["100 mcg"], "Laboratorio": ["Montpellier"]})
    assert [c.producto for c in f] == ["T4 MONTPELLIER 100 mcg comp.x 50"]
    assert vademecum.marca_corta(vademecum.Cobertura("IBUPIRAC 600 MG comp.", "", "", "", marca="IBUPIRAC 600 MG")) == "IBUPIRAC"


def test_horario_por_sobrenombre():
    """Los sobrenombres de personal.json encuentran la fila del horario (pedido de Edu)."""
    for apodo, apellido in (("gasti", "Colucci"), ("Majo", "Sardaña"), ("flor", "Stancampiano"),
                            ("ana", "Vásquez"), ("Ger", "Francavilla"), ("da", "Garnica"),
                            ("sol", "Orellana"), ("omarcito", "Giménez"), ("yesica", "Guzmán")):
        r = consultas.buscar(BASE, f"horario de {apodo}", EN_PERIODO)
        assert r["datos"], apodo
        titulo, texto = r["datos"][0]
        assert titulo.startswith("2.1") and apellido in texto and texto.startswith("**Persona:**"), apodo


def test_sobrenombre_corto_no_busca_dentro_de_otras_palabras():
    r = consultas.buscar(BASE, "ana", EN_PERIODO)
    assert all("Vásquez" in t for _, t in r["datos"])  # no trae "mañana" ni "Fontana"
