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


def test_cargar_cae_al_ejemplo(monkeypatch):
    o._cache.update(t=0, filas=None)
    filas, origen = o.cargar(refrescar=True)
    assert origen == "ejemplo" and filas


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
    assert d["nodos"][0].keys() == {"id", "nombre", "puesto", "area", "sucursal", "antig", "jefe", "av"}  # sin otros datos
