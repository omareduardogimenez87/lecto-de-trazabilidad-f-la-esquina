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
    assert d["raiz"] is not None and len([n for n in d["nodos"] if not n["grupo"]]) == len(o._ejemplo()) and d["yo"] is None
    d2 = o.datos_tarjetas([F("A"), F("B"), F("C", "A")], "")
    assert d2["raiz"] == -1 and any(n["id"] == -1 for n in d2["nodos"])
    assert set(d["nodos"][0]) == {"id", "nombre", "puesto", "area", "sucursal", "antig", "jefe", "jefe2", "av", "falta", "sin_ant", "conf", "con", "rol", "raw", "sector", "vj", "grupo"}  # sin otros datos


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


def test_farmaceuticas_con_dos_jefes_sin_duplicarse():
    filas = o._base()
    est = o.armar(filas)
    assert est["avisos"] == []
    fer, ger, gta = (o._clave(x) for x in ("Fernanda Caro", "Germán Ibarra", "Gerenta ❓"))
    assert est["jefe"][fer] == ger and est["jefe2"][fer] == gta
    assert o.camino(est, fer) == ["Germán Ibarra", "Andrés ❓", "Marcelo Santiago"]
    d = o.datos_tarjetas(filas)
    nombres = [n["nombre"] for n in d["nodos"]]
    assert nombres.count("Fernanda Caro") == 1 and len([n for n in d["nodos"] if not n["grupo"]]) == len(filas)  # una sola persona, buscador una sola vez
    por = {n["nombre"]: n for n in d["nodos"]}
    assert por["Fernanda Caro"]["jefe2"] == por["Gerenta ❓"]["id"] and por["Gerenta ❓"]["conf"]
    # al completar el nombre de la gerenta se actualiza en los dos lados
    nuevas = o.aplicar_cambio(filas, "Gerenta ❓", {"nombre": "Gerenta Prueba"})
    assert all(f["tambien_responde_a"] == "Gerenta Prueba" for f in nuevas if f["nombre"] in ("Fernanda Caro", "Claudia Spinatto"))
    # segundo jefe cargado desde la edición, y se puede sacar
    otra = o.aplicar_cambio(filas, "Omar Giménez", {"tambien_responde_a": "Eliseo Santiago"})
    assert o.armar(otra)["jefe2"][o._clave("Omar Giménez")] == o._clave("Eliseo Santiago")
    assert o.armar(o.aplicar_cambio(otra, "Omar Giménez", {"tambien_responde_a": ""}))["jefe2"][o._clave("Omar Giménez")] is None
    rota = o.aplicar_cambio(filas, "Omar Giménez", {"tambien_responde_a": "Nadie"})
    assert any("Nadie" in a for a in o.armar(rota)["avisos"])
    html_todo, _ = o.html_arbol(filas)
    assert "también le responde" in html_todo


def test_direccion_tecnica_de_fernanda(tmp_path, monkeypatch):
    por = {n["nombre"]: n for n in o.datos_tarjetas(o._base())["nodos"]}
    assert por["Fernanda Caro"]["rol"] == "Dirección Técnica Mitre" and por["Claudia Spinatto"]["rol"] == ""
    assert por["Fernanda Caro"]["jefe2"] is not None  # las dos dependencias siguen igual
    # pestaña ya existente sin la columna rol: el dato se ve, y lo completado por Omar no se pisa
    monkeypatch.setattr(o, "ARCHIVO_LOCAL", tmp_path / "o.csv")
    viejas = [dict(f, rol="") for f in o._base()]
    viejas[7]["puesto"] = "Puesto cambiado por Omar"
    nombre7 = viejas[7]["nombre"]
    o.escribir(viejas)
    o._cache.update(t=0, filas=None)
    filas, origen = o.cargar(refrescar=True)
    por = {f["nombre"]: f for f in filas}
    assert origen == "planilla" and por["Fernanda Caro"]["rol"] == "Dirección Técnica Mitre" and por[nombre7]["puesto"] == "Puesto cambiado por Omar"
    # Omar le pone otro rol / se lo saca
    nuevas = o.aplicar_cambio(filas, "Fernanda Caro", {"rol": "Otro rol"})
    assert next(f for f in nuevas if f["nombre"] == "Fernanda Caro")["rol"] == "Otro rol"
    sin = o.aplicar_cambio(filas, "Fernanda Caro", {"rol": ""})
    assert next(f for f in sin if f["nombre"] == "Fernanda Caro")["rol"] == "-"
    o.escribir(sin)
    o._cache.update(t=0, filas=None)
    assert next(f for f in o.cargar(refrescar=True)[0] if f["nombre"] == "Fernanda Caro")["rol"] == "-"  # no vuelve solo
    assert {n["nombre"]: n for n in o.datos_tarjetas(sin)["nodos"]}["Fernanda Caro"]["rol"] == ""


def test_sectores_agrupan_sin_ser_jefes_y_areas_sin_duplicar(tmp_path, monkeypatch):
    filas = o._base()
    est = o.armar(filas)
    assert est["avisos"] == []
    d = o.datos_tarjetas(filas)
    por = {n["nombre"]: n for n in d["nodos"]}
    grupos = [n["nombre"] for n in d["nodos"] if n["grupo"]]
    assert grupos == ["Farmacia", "Mostrador", "Caja", "Perfumería", "Reposición", "Mantenimiento"]
    omar = por["Omar Giménez"]
    assert omar["jefe"] == por["Germán Ibarra"]["id"] and omar["vj"] == next(n["id"] for n in d["nodos"] if n["nombre"] == "Mostrador")
    assert por["Fernanda Caro"]["jefe2"] == por["Gerenta ❓"]["id"]  # sigue respondiendo a Germán y a la gerenta
    assert o.camino(est, o._clave("Omar Giménez"))[0] == "Germán Ibarra"  # el sector no es un jefe
    # áreas: sin responsable bajo "Otras áreas ❓", y las que ya tienen gerente no se repiten
    assert por["Otras áreas ❓"]["jefe"] == por["Marcelo Santiago"]["id"] and por["Compras Medicamentos ❓"]["conf"]
    areas = [f["area"] for f in filas]
    for ya in ("Recursos Humanos", "TI", "Comercial"):
        assert areas.count(ya) == 1
    assert not any(f["nombre"].startswith(("Desarrollo", "Gerencia", "Área T.I")) for f in filas)
    # pestaña vieja: se suman las áreas faltantes, no se pisa lo de Omar, y no se duplican si ya les puso nombre
    monkeypatch.setattr(o, "ARCHIVO_LOCAL", tmp_path / "o.csv")
    viejas = [dict(f, sector="", rol="") for f in o._base() if f["nombre"] not in ("Otras áreas ❓",) and not f["responde_a"] == "Otras áreas ❓"]
    viejas[8]["puesto"] = "Lo de Omar"
    n8 = viejas[8]["nombre"]
    o.escribir(viejas)
    o._cache.update(t=0, filas=None)
    cargadas, _ = o.cargar(refrescar=True)
    por2 = {f["nombre"]: f for f in cargadas}
    assert por2[n8]["puesto"] == "Lo de Omar" and por2["Omar Giménez"]["sector"] == "Mostrador" and "Otras áreas ❓" in por2
    assert o.armar(cargadas)["avisos"] == []
    o.escribir(o.aplicar_cambio(cargadas, "Compras Medicamentos ❓", {"nombre": "Alguien Real"}))
    o._cache.update(t=0, filas=None)
    otra, _ = o.cargar(refrescar=True)
    assert sum(1 for f in otra if f["area"] == "Compras Medicamentos") == 1
