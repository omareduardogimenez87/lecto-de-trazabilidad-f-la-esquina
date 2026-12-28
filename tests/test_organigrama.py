import organigrama as o


def F(n, j="", p="Puesto", a="", s=""):
    return {"nombre": n, "puesto": p, "area": a, "sucursal": s, "responde_a": j}


def test_ejemplo_sin_avisos_y_con_camino():
    est = o.armar(o._ejemplo())
    assert est["avisos"] == [] and len(est["raices"]) == 1
    k = o._clave("Ejemplo Persona 1")
    assert o.camino(est, k) == ["Ejemplo Encargado", "Ejemplo Gerente 2", "Ejemplo Dueño"]


def test_avisos_sin_jefe_inexistente_y_circulo():
    filas = [F("Dueño"), F("Ana", "Dueño"), F("Beto", "Zeta"), F("Cami"), F("X", "Y"), F("Y", "X")]
    est = o.armar(filas)
    txt = " | ".join(est["avisos"])
    assert "Zeta" in txt and "Cami" in txt and "círculo" in txt
    assert est["circulo"] == [o._clave("X"), o._clave("Y")]
    cuerpo, _ = o.html_arbol(filas)  # no se cuelga con círculos
    assert "En círculo" in cuerpo and "Sin jefe asignado" in cuerpo


def test_nombres_repetidos_y_acentos():
    est = o.armar([F("Dueño"), F("Ana Pérez", "dueno"), F("ana perez", "Dueño")])
    assert any("repetido" in a for a in est["avisos"])
    assert o.camino(est, o._clave("Ana Pérez")) == ["Dueño"]


def test_html_escapa_y_muestra_cuantos():
    cuerpo, _ = o.html_arbol([F("Jefe <b>", p="x<script>"), F("Ana", "Jefe <b>")])
    assert "<script>" not in cuerpo and "&lt;script&gt;" in cuerpo
    assert "Le responden 1" in cuerpo


def test_cargar_cae_a_la_base(monkeypatch, tmp_path):
    monkeypatch.setattr(o, "ARCHIVO_LOCAL", tmp_path / "no.csv")
    o._cache.update(t=0, filas=None)
    filas, origen = o.cargar(refrescar=True)
    assert origen == "base" and filas


def test_antiguedad_y_tarjetas():
    import datetime as dt

    hoy = dt.date(2026, 12, 28)
    assert o.antiguedad("2023-12-29", hoy) == "2 años" or o.antiguedad("2023-12-29", hoy) == "2 años"
    assert o.antiguedad("2026-10-01", hoy) == "2 meses" and o.antiguedad("2026-12-20", hoy) == "Nuevo"
    assert o.antiguedad("", hoy) == "" and o.antiguedad("basura", hoy) == ""
    d = o.datos_tarjetas(o._ejemplo(), "Omar")
    assert d["raiz"] is not None and len(d["nodos"]) == 9 and d["yo"] is None
    d2 = o.datos_tarjetas([F("A"), F("B"), F("C", "A")], "")
    assert d2["raiz"] == -1 and any(n["id"] == -1 for n in d2["nodos"])
    assert set(d["nodos"][0]) == {"id", "nombre", "puesto", "area", "sucursal", "antig", "jefe", "av", "falta", "sin_ant", "conf", "con", "raw"}  # sin otros datos


def test_base_real_sin_avisos_y_con_faltantes():
    filas = o._base()
    est = o.armar(filas)
    assert est["avisos"] == [] and len(est["raices"]) == 1
    d = o.datos_tarjetas(filas, "Omar", editor=True)
    por = {n["nombre"]: n for n in d["nodos"]}
    assert por["Débora ❓"]["falta"] == ["nombre"] and not por["Germán Ibarra"]["conf"]
    assert por["Marcelo Santiago"]["sin_ant"] and not o.datos_tarjetas(filas, "Germán")["nodos"][0]["sin_ant"]  # el ❓ de antigüedad es solo de Omar
    assert o.camino(est, o._clave("Omar Giménez"))[-1] == "Marcelo Santiago"
    texto = open(o.ARCHIVO, encoding="utf-8").read().lower()
    assert "hijo" not in texto and "parent" not in texto  # el parentesco no va en la app


def test_aplicar_cambio_renombra_y_no_borra():
    filas = o._base()
    nuevas = o.aplicar_cambio(filas, "Andrés ❓", {"nombre": "Andrés Prueba", "puesto": "", "area": "ROC", "ingreso": "2020-01-01"})
    a = next(f for f in nuevas if f["nombre"] == "Andrés Prueba")
    assert a["puesto"] == "Gerente de ROC" and a["ingreso"] == "2020-01-01"  # puesto en blanco no se pisa
    assert next(f for f in nuevas if f["nombre"] == "Germán Ibarra")["responde_a"] == "Andrés Prueba"
    assert o.armar(nuevas)["avisos"] == []
    g = o.aplicar_cambio(nuevas, "Germán Ibarra", {"confirmado": 1})
    assert next(f for f in g if f["nombre"] == "Germán Ibarra")["a_confirmar"] == ""


def test_escribir_y_leer_local(tmp_path, monkeypatch):
    import marcaje

    monkeypatch.setattr(o, "ARCHIVO_LOCAL", tmp_path / "o.csv")  # sin planilla: archivo local
    monkeypatch.setattr(marcaje, "_planilla_o_none", None, raising=False)
    o.escribir(o._base())
    o._cache.update(t=0, filas=None)
    filas, origen = o.cargar(refrescar=True)
    assert origen == "planilla" and len(filas) == len(o._base()) and filas[2]["nombre"] == "Débora ❓"


def test_farmaceuticas_responden_a_la_gerenta_y_trabajan_con_german():
    filas = o._base()
    est = o.armar(filas)
    assert est["avisos"] == []
    assert o.camino(est, o._clave("Fernanda Caro")) == ["Gerenta ❓", "Marcelo Santiago"]
    assert o.camino(est, o._clave("Omar Giménez")) == ["Germán Ibarra", "Andrés ❓", "Marcelo Santiago"]
    por = {n["nombre"]: n for n in o.datos_tarjetas(filas)["nodos"]}
    assert por["Fernanda Caro"]["con"] == "Germán Ibarra" and por["Claudia Spinatto"]["sucursal"] == "Mitre"
    assert por["Gerenta ❓"]["conf"] and por["Gerenta ❓"]["falta"] == ["nombre"] and por["Omar Giménez"]["con"] == ""
