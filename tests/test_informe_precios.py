"""📊 Informe de Precios: quién usó Gestión de Precios y qué carteles OTC faltan imprimir."""

from datetime import date, datetime

from lector import carteles, ofertas, registro

import informe_precios


def test_anota_el_uso_y_quien_imprimio(tmp_path, monkeypatch):
    registro.anotar_uso("Sabrina", registro.ESCANEO, "7795323002444 NUTRILON")
    registro.anotar_uso("Sabrina", registro.IMPRESION, "NUTRILON", 6)
    registro.anotar_uso("Johana", registro.BUSQUEDA, "shampoo", 0)
    uso = registro.leer_uso()
    assert list(uso["usuario"]) == ["Sabrina", "Sabrina", "Johana"]
    personas = informe_precios.resumen_por_persona(uso, None)
    assert [(p["usuario"], p["escaneos"], p["busquedas"], p["impresos"]) for p in personas] == [
        ("Sabrina", 1, 0, 6), ("Johana", 0, 1, 0)]
    # Con una fecha de inicio posterior, no entra nada.
    assert informe_precios.resumen_por_persona(uso, datetime(2999, 1, 1)) == []


def test_archivo_viejo_de_impresos_suma_la_columna_usuario():
    registro.ARCHIVO_IMPRESOS.write_text("fecha;codigo;nombre;cantidad\n01/12/2026 10:00:00;779;X;1\n",
                                         encoding="utf-8-sig")
    registro.anotar_impresos([("7790000000002", "Y", 2)], "Sabrina")
    df = registro.leer_impresos()
    assert list(df["nombre"]) == ["X", "Y"] and list(df["usuario"]) == ["", "Sabrina"]


def test_carteles_otc_sin_imprimir_por_rubro(monkeypatch):
    dia = date(2026, 12, 16)
    monkeypatch.setattr(registro, "ahora", lambda: datetime(2026, 12, 16, 10, 0))  # dentro de la vigencia (15-12 al 03-01)
    lista = ofertas.leer_mes(hoy=dia)
    nutrilon = ofertas.por_codigo(lista, "7795323002444")[0]
    df = registro.leer_impresos()
    rubros = informe_precios.sin_imprimir(lista, dia, df)
    total_antes = sum(len(r["faltan"]) for r in rubros)
    assert rubros and total_antes and not any(r["hechos"] for r in rubros)
    codigo, nombre = carteles.clave_cartel(carteles.cartel_de(nutrilon))
    assert codigo == "7795323002444"
    registro.anotar_impresos([(codigo, nombre, 1)], "Sabrina")
    rubros = informe_precios.sin_imprimir(lista, dia, registro.leer_impresos())
    hechos = [h for r in rubros for h in r["hechos"]]
    assert len(hechos) == 1 and hechos[0][1] == "Sabrina"
    assert sum(len(r["faltan"]) for r in rubros) == total_antes - 1
    # Los de toda una línea (sin código) se reconocen por el nombre.
    ena = [o for o in lista if o.producto == "ENA"][0]
    c = carteles.cartel_de(ena, leyenda="x")
    assert carteles.clave_cartel(c)[0] == ""
