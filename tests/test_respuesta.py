from lector import respuesta, vademecum
from lector.vademecum import Cobertura

VADE = [
    Cobertura("SERTAL PERLAS cáps.blandas x 10", "Roemmers", "propinox", "20 %", "7795345121512", "SERTAL PERLAS"),
    Cobertura("SERTAL comp.rec.x 10", "Roemmers", "propinox", "20 %", "7795345001418", "SERTAL"),
]


def test_si_cubre_con_porcentaje():
    v = respuesta.cobertura(VADE, "sertal perlas")
    assert v.estado == "si" and v.porcentajes == ["20 %"] and len(v.filas) == 1


def test_no_cubre():
    assert respuesta.cobertura(VADE, "buscapina").estado == "no"


def test_otra_presentacion_no_toma_el_porcentaje_como_propio():
    v = respuesta.cobertura(VADE, "sertal 20 comp")
    assert v.estado == "otra" and v.filas


def test_vademecum_real_sertal_perlas_vale_salud():
    nombre, ruta = vademecum.fuentes()["vale"]
    v = respuesta.cobertura(vademecum.leer(ruta), "sertal perlas")
    assert v.estado == "si" and v.porcentajes == ["20 %"]


def test_obra_en_la_pregunta_y_tramite():
    obras = respuesta.obras_de_la_mitre()
    obra, resto = respuesta.obra_en_la_pregunta("sertal osde", obras)
    assert obra.nombre == "OSDE" and resto == "sertal" and obra.estado == "si"
    galeno, resto = respuesta.obra_en_la_pregunta("galeno", obras)
    assert galeno.estado == "no" and resto == ""
    assert respuesta.es_de_tramite("imprime la validacion")
    assert not respuesta.es_de_tramite("sertal perlas")


def test_sucursales():
    lista, mitre = respuesta.obras_por_sucursal(), respuesta.obras_de_la_mitre()
    scis = respuesta.pregunta_de_sucursal("scis bolivia", lista, mitre)
    assert scis["sucursal"] == "Bolivia" and scis["dato"].trabaja("Bolivia") is False
    assert "Mitre" in scis["dato"].donde_si()
    bramed = respuesta.pregunta_de_sucursal("bramed trabaja en sucursal bolivia", lista, mitre)
    assert bramed["dato"] is None and bramed["mitre"].nombre == "Bramed"
    ospif = respuesta.pregunta_de_sucursal("ospif norte", lista, mitre)
    assert ospif["dato"].trabaja("Norte") is True
    osde = respuesta.pregunta_de_sucursal("osde termas 2", lista, mitre)
    assert osde["dato"].trabaja("Termas 2") is None  # no figura en el cartel
    assert respuesta.pregunta_de_sucursal("sertal perlas vale salud", lista, mitre) is None


def test_web_exacto_solo_misma_presentacion():
    web = [{"nombre": "Tafirol 1 g x 30 comprimidos"}, {"nombre": "Tafirol 500 mg x 16 comprimidos"}]
    assert respuesta.web_exacto("tafirol 500", web)["nombre"].startswith("Tafirol 500")
    assert respuesta.web_exacto("tafirol", web) is None  # dos presentaciones: no se elige ninguna
    assert respuesta.web_exacto("tafirol 650", web) is None
