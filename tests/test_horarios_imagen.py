"""Cargar horarios desde la imagen de Germán (27/12/2026): lectura sin IA + tabla para revisar."""
import io
import shutil
from datetime import date, datetime
from pathlib import Path

import pytest
from PIL import Image, ImageDraw, ImageFont

import archivos_subidos as av
from lector import consultas, horarios_imagen as hi, registro

GENTE = ["Sabrina Sayago", "Majo (M. José Sardaña)", "Edu (Omar Giménez)", "Yessi Guzmán", "Flor Stancampiano", "Fernanda Caro"]


def test_normaliza_horarios_como_vienen_en_las_imagenes():
    n = hi.normalizar_horario
    assert n("7 A 15:30 HS") == "7–15:30"
    assert n("10:00 A 14:00 Y 18:00 A 22:00 HS") == "10–14 / 18–22"
    assert n("9 a 13 y 18 a 22") == "9–13 / 18–22"
    assert n("16:00 A 00 hs") == "16–00"
    assert n("15:30a00hs") == "15:30–00"
    assert n("7:00A12:00HSY17:00A20:00") == "7–12 / 17–20"
    assert n("99 A 13") == "" and n("") == "" and n("hola") == ""


def test_reconoce_nombres_aunque_el_ocr_se_equivoque():
    assert hi.reconocer("SABRINA SAYAGO", GENTE)[0] == "Sabrina Sayago"
    assert hi.reconocer("SABRINA SAYAG0", GENTE)[0] == "Sabrina Sayago"
    assert hi.reconocer("M. JOSE SARDAÑA", GENTE) == ("Majo (M. José Sardaña)", 1.0)
    assert hi.reconocer("OMAR GIMENEZ", GENTE)[0] == "Edu (Omar Giménez)"
    assert hi.reconocer("YESICA GUZMAN", GENTE)[0] == "Yessi Guzmán" and hi.reconocer("YESICA GUZMAN", GENTE)[1] < 1
    assert hi.reconocer("PEDRO PEREZ", GENTE)[1] < hi.UMBRAL_DUDOSO
    assert hi.reconocer("", GENTE) == ("", 0.0)


def test_fechas_de_los_titulos():
    assert hi._dia_a_dia("SABADO 26/12", date(2026, 12, 27)) == [date(2026, 12, 26)]
    assert hi._dia_a_dia("LA ESQUINA MITRE DEL 28/12 AL 31/12 (01/01 no se trabaja)", date(2026, 12, 27)) == [date(2026, 12, d) for d in (28, 29, 30, 31)]
    assert hi._dia_a_dia("sin fechas", date(2026, 12, 27)) == []


def _fila(persona, horario, dias, dudas=()):
    return hi.FilaLeida(dias=dias, nombre_leido=persona.upper(), persona=persona, parecido=1.0, horario_leido=horario,
                        horario=horario, dudas=list(dudas))


def test_arma_la_tabla_con_lo_leido_y_marca_lo_dudoso():
    actuales = [["Sabrina Sayago", "Caja"] + ["—"] * 7, ["Yessi Guzmán", "Mostrador"] + ["—"] * 7]
    sab, dom = date(2026, 12, 26), date(2026, 12, 27)
    lec = hi.Lectura(filas=[_fila("Sabrina Sayago", "7:30–15:30", [sab, dom]),
                            _fila("Yessi Guzmán", "9–13", [sab], dudas=["las lecturas del horario no coinciden"]),
                            hi.FilaLeida(dias=[sab], nombre_leido="PEDRO NUEVO", persona="", parecido=.2, horario_leido="8 A 16",
                                         horario="8–16", dudas=["persona nueva o nombre ilegible"])])
    filas, avisos, dudas = hi.armar_tabla([lec], actuales, sab)
    assert filas[0][:4] == ["Sabrina Sayago", "Caja", "7:30–15:30", "7:30–15:30"] and filas[0][4] == "—"
    assert filas[1][2] == "9–13" and "no coinciden" in dudas[1]
    assert filas[2][0] == "Pedro Nuevo" and filas[2][2] == "8–16" and dudas[2]
    assert any("Mar 29" in a or "Lun 28" in a for a in avisos)  # días sin dato avisados


def test_no_da_por_buena_una_celda_rara():
    assert hi.celda_valida("9–13 / 18:30–22:30") and hi.celda_valida("VAC") and hi.celda_valida("—")
    assert not hi.celda_valida("9 a 13") and not hi.celda_valida("7A15")


@pytest.fixture
def md_aislado(tmp_path, monkeypatch):
    copia = tmp_path / "Base.md"
    shutil.copy(av.MD_BASE, copia)
    monkeypatch.setattr(av, "MD_BASE", copia)
    monkeypatch.setattr(av, "CONSULTAS", tmp_path)
    monkeypatch.setattr(av, "CARPETA_PC", tmp_path / "archivos")
    monkeypatch.setattr(registro, "_planilla", None)
    av._aplicado.clear()
    av.limpiar()
    return copia


def _tabla_nueva(inicio):
    base = consultas.leer(av.MD_BASE)
    filas = [[f[0], f[1]] + ["9–13 / 18–22"] * 7 for f in base.tabla_horario[1]]
    return filas


def test_revision_rechaza_celdas_que_no_se_entienden(md_aislado):
    filas = _tabla_nueva(date(2027, 1, 2))
    filas[0][3] = "9 a 13"
    rev = av.revisar_horarios(filas, date(2027, 1, 2), "fuente", "", [], av.actual("horarios"))
    assert not rev.ok and any("no se entiende" in e for e in rev.errores)
    rev = av.revisar_horarios([filas[0]], date(2027, 1, 2), "fuente", "", [], None)
    assert not rev.ok  # pocas personas: parece incompleto


def test_guardar_reemplaza_solo_la_seccion_21_y_se_puede_volver(md_aislado):
    antes = md_aislado.read_text(encoding="utf-8")
    inicio = date(2027, 1, 2)
    rev = av.revisar_horarios(_tabla_nueva(inicio), inicio, "horario de Germán, 1 imagen", "01/01 no se trabaja",
                              ["Nota de prueba"], av.actual("horarios"))
    assert rev.ok, rev.errores
    av.guardar("horarios", rev, "horario.jpg", "Omar")
    despues = md_aislado.read_text(encoding="utf-8")
    base = consultas.leer(md_aislado)
    assert base.periodo == (date(2027, 1, 2), date(2027, 1, 8))
    assert len(base.tabla_horario[1]) == len(consultas.leer().tabla_horario[1])
    assert "Nota de prueba" in despues and "actualizado: " in despues
    # el resto del archivo no se toca (menos la fecha de actualizado y la fila del registro)
    i, f = av._bloque_21(antes)
    j, g = av._bloque_21(despues)
    assert antes[f:].split("\n## 11")[0] == despues[g:].split("\n## 11")[0]
    assert despues.count("Horario cargado desde la app") == 1
    # volver a la versión anterior deja el período de antes
    assert av.volver_a_anterior("horarios", "Omar")
    assert consultas.leer(md_aislado).periodo == consultas.leer().periodo


def test_un_periodo_mas_viejo_pide_confirmar_y_la_sincronizacion_no_lo_pisa(md_aislado):
    actual = av.actual("horarios").decode()
    viejo = av.armar_bloque(_tabla_nueva(None), date(2026, 12, 5), date(2026, 12, 6), "f", "", ["n"])
    # al reiniciar la app, un horario guardado más viejo que el del repositorio no lo pisa
    assert av.aplicar_horarios(viejo.encode()) is False
    assert av.actual("horarios").decode() == actual
    rev = av.revisar_horarios(_tabla_nueva(None), date(2026, 12, 5), "f", "", [], av.actual("horarios"))
    assert rev.ok and rev.confirmar


def _imagen_de_prueba() -> bytes:
    """Tabla parecida a la de Germán: PUESTO | NOMBRE Y APELLIDO | HORARIO, con título de día."""
    fuente = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 15)
    filas = [("CAJA", "SABRINA SAYAGO", "7:30 A 15:30HS"), ("CAJA", "M. JOSE SARDAÑA", "15:30 A 23:30"),
             ("VENTAS", "OMAR GIMENEZ", "9 A 14 y 18 a 22"), ("VENTAS", "HEBER BAUTISTA", "15:30 A 23:30 HS")]
    ancho, alto_f = 600, 26
    img = Image.new("RGB", (ancho, alto_f * (len(filas) + 2) + 6), "white")
    d = ImageDraw.Draw(img)
    xs = [3, 140, 360, 597]
    d.text((150, 5), "SABADO 26/12", font=fuente, fill="black")
    for i in range(len(filas) + 2):
        d.line([(xs[0], 3 + i * alto_f), (xs[-1], 3 + i * alto_f)], fill="black", width=2)
    d.line([(xs[0], 3 + alto_f * 1), (xs[0], 3 + alto_f * (len(filas) + 1))], fill="black", width=2)
    for x in xs[1:]:
        d.line([(x, 3), (x, 3 + alto_f * (len(filas) + 1))], fill="black", width=2)
    d.text((xs[1] + 10, 3 + alto_f + 5), "NOMBRE Y APELLIDO", font=fuente, fill="black")
    for i, (p, n, h) in enumerate(filas):
        y = 3 + alto_f * (i + 2) + 5
        d.text((xs[0] + 10, y), p, font=fuente, fill="black")
        d.text((xs[1] + 10, y), n, font=fuente, fill="black")
        d.text((xs[2] + 10, y), h, font=fuente, fill="black")
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()


@pytest.mark.skipif(not hi.disponible(), reason="Tesseract no está instalado")
def test_lee_una_imagen_de_horario():
    gente = GENTE + ["Heber Bautista"]
    lec = hi.leer_imagen(_imagen_de_prueba(), gente, date(2026, 12, 27))
    leido = {f.persona: f.horario for f in lec.filas}
    assert leido.get("Sabrina Sayago") == "7:30–15:30"
    assert leido.get("Majo (M. José Sardaña)") == "15:30–23:30"
    assert leido.get("Heber Bautista") == "15:30–23:30"
    assert all(f.dias == [date(2026, 12, 26)] for f in lec.filas)


def test_la_pantalla_de_archivos_periodicos_trae_horarios():
    assert "horarios" in av.ARCHIVOS and av.ARCHIVOS["horarios"].revisar is None
    assert "jpg" in av.ARCHIVOS["horarios"].tipos


def test_vacaciones_de_la_observacion_pasan_a_VAC_hasta_esa_fecha():
    d = [date(2026, 12, n) for n in (29, 30, 31)]
    f = _fila("Fernanda Caro", "9–17:30", d)
    f.observacion = "Vacaciones hasta el 30/12 Inclusive"
    filas, _, dudas = hi.armar_tabla([hi.Lectura(filas=[f])], [["Fernanda Caro", "Farmacéutica"] + ["—"] * 7], date(2026, 12, 29))
    assert filas[0][2:5] == ["VAC", "VAC", "9–17:30"]
    assert "VAC hasta esa fecha" in dudas[0]


def test_el_anio_sale_de_la_fecha_mas_cercana():
    assert hi._dia_a_dia("SABADO 2/01", date(2026, 12, 27)) == [date(2027, 1, 2)]
    assert hi._dia_a_dia("DOMINGO 27/12", date(2027, 1, 3)) == [date(2026, 12, 27)]


def test_un_turno_con_pinta_de_error_de_lectura_queda_marcado():
    assert hi._raro("7–1") and hi._raro("7–22") and not hi._raro("7–15") and not hi._raro("16–00") and not hi._raro("9–13 / 18–22")
