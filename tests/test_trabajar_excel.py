"""📊 Trabajar con Excel: la tabla para tildar adentro de la app (sin Streamlit)."""

import trabajar_excel as tx
from lector import registro


def _editar(hoja, cambios):
    """Simula a la persona tocando la tabla: {(n° de renglón desde 0, columna): valor}."""
    df = tx.tabla(hoja)
    for (fila, col), valor in cambios.items():
        df.iloc[fila, df.columns.get_loc(col)] = valor
    return df


def _pedidos():
    return registro.guardar_pedido("Yessi", "Faltante", "Falta ibuprofeno"), registro.guardar_pedido("Maxi", "Reposición", "Pañales")


def test_german_cambios_y_aplicar():
    a, b = _pedidos()
    hoja = tx.hojas_german(registro.leer_pedidos(), ["Compras", "RRHH"])[0]
    editada = _editar(hoja, {(0, "Estado"): "En proceso", (0, "🚨 Urgente"): True, (0, "Área"): "Compras",
                             (1, "Estado"): "Inventado"})
    actual = tx.hojas_german(registro.leer_pedidos(), ["Compras", "RRHH"])[0]
    lectura = tx.comparar(hoja, tx.foto(hoja), editada, actual)
    assert {(c.campo, c.despues) for c in lectura.cambios} == {("estado", "En proceso"), ("urgente", tx.SI),
                                                               ("area", "Compras")}
    tx.aplicar(tx.GERMAN, lectura.cambios, "Germán", [actual])
    df = registro.leer_pedidos().set_index("id")
    assert df.loc[a["id"], "estado"] == registro.EN_PROCESO and df.loc[a["id"], "urgente"] == "si"
    assert df.loc[a["id"], "area"] == "Compras" and df.loc[a["id"], "cambio_el"]
    assert df.loc[b["id"], "estado"] == registro.NUEVO


def test_no_pisa_lo_que_otro_cambio_mientras_tanto():
    a, _ = _pedidos()
    hoja = tx.hojas_german(registro.leer_pedidos(), [])[0]
    registro.cambiar_estado_pedidos([a["id"]], registro.VISTO)  # alguien lo tocó en las tarjetas
    editada = _editar(hoja, {(0, "Estado"): "Finalizado"})
    lectura = tx.comparar(hoja, tx.foto(hoja), editada, tx.hojas_german(registro.leer_pedidos(), [])[0])
    assert not lectura.cambios and "otra persona" in lectura.avisos[0]


def test_lo_finalizado_por_otro_ya_no_se_aplica():
    a, _ = _pedidos()
    hoja = tx.hojas_german(registro.leer_pedidos(), [])[0]
    registro.cambiar_estado_pedidos([a["id"]], registro.FINALIZADO)
    editada = _editar(hoja, {(0, "🚨 Urgente"): True})
    lectura = tx.comparar(hoja, tx.foto(hoja), editada, tx.hojas_german(registro.leer_pedidos(), [])[0])
    assert not lectura.cambios and "ya no está" in lectura.avisos[0]


def test_trazabilidad_revisa_y_archiva(tmp_path, monkeypatch):
    monkeypatch.setattr(registro, "ARCHIVO", tmp_path / "registros.csv")
    registro.guardar([dict(gtin="077", serie="S1", usuario="Yessi"), dict(gtin="077", serie="S2", usuario="Maxi")])
    hoja = tx.hojas_trazabilidad(registro.leer())[0]
    editada = _editar(hoja, {(1, "✔ Revisado"): True})
    lectura = tx.comparar(hoja, tx.foto(hoja), editada, tx.hojas_trazabilidad(registro.leer())[0])
    assert [c.id for c in lectura.cambios] == ["077|S2"]
    tx.aplicar(tx.TRAZABILIDAD, lectura.cambios, "Claudia", [hoja])
    assert list(registro.leer()["serie"]) == ["S1"]


def test_precios_impresos_y_borradores():
    b = registro.guardar_borrador(dict(propuso="Yessi", producto="Crema", precio="100"))
    rubros = [{"rubro": "Perfumería", "faltan": ["SHAMPOO X"], "codigos": ["779123"]}]
    carteles_h, borr_h = tx.hojas_precios(rubros, registro.leer_borradores())
    lectura = tx.Lectura()
    for h, cambios in ((carteles_h, {(0, "🖨️ Impreso"): True}),
                       (borr_h, {(0, "Decisión"): "Aprobar", (0, "Precio $"): "1.234,50"})):
        parcial = tx.comparar(h, tx.foto(h), _editar(h, cambios), h)
        lectura.cambios += parcial.cambios
    tx.validar_precios(lectura)
    assert len(lectura.cambios) == 3
    tx.aplicar(tx.PRECIOS, lectura.cambios, "Omar", [carteles_h, borr_h])
    imp = registro.leer_impresos()
    assert list(imp["codigo"]) == ["779123"] and list(imp["usuario"]) == ["Omar"]
    fila = registro.leer_borradores().set_index("id").loc[b["id"]]
    assert fila["estado"] == registro.APROBADO and fila["precio"] == "1234.50"


def test_precio_mal_escrito_no_se_aplica():
    registro.guardar_borrador(dict(propuso="Yessi", producto="Crema", precio="100"))
    h = tx.hojas_precios([], registro.leer_borradores())[1]
    lectura = tx.comparar(h, tx.foto(h), _editar(h, {(0, "Precio $"): "cien"}), h)
    tx.validar_precios(lectura)
    assert not lectura.cambios and "no es un precio" in lectura.avisos[0]


def test_borradores_solo_para_omar():
    rubros = [{"rubro": "Perfumería", "faltan": ["A"], "codigos": [""]}]
    assert [h.clave for h in tx.hojas_precios(rubros)] == ["sin_imprimir"]


def test_vacio_dice_elegir_y_estado_no_se_vacia():
    _pedidos()
    hoja = tx.hojas_german(registro.leer_pedidos(), ["Compras"])[0]
    df = tx.tabla(hoja)
    assert df.iloc[0][ "Área"] == tx.ELEGIR
    editada = _editar(hoja, {(0, "Estado"): None, (1, "Área"): tx.ELEGIR})
    assert not tx.comparar(hoja, tx.foto(hoja), editada, hoja).cambios


def test_nombre_corto():
    assert tx.nombre_corto("Omar Giménez") == "Omar G."
    assert tx.nombre_corto("Silvia Beltrán") == "Silvia B."
    assert tx.nombre_corto("Yessi") == "Yessi"


def test_orden_de_columnas_por_persona():
    assert registro.leer_orden("Claudia", "trazabilidad_a_registrar") == []
    registro.guardar_orden("Claudia", "trazabilidad_a_registrar", ["GTIN", "N° de serie"])
    registro.guardar_orden("Fernanda", "trazabilidad_a_registrar", ["Lote"])
    assert registro.leer_orden("Claudia", "trazabilidad_a_registrar") == ["GTIN", "N° de serie"]
    registro.guardar_orden("Claudia", "trazabilidad_a_registrar", [])
    assert registro.leer_orden("Claudia", "trazabilidad_a_registrar") == []
    assert tx.orden_final(["GTIN", "Vieja"], ["✔ Revisado", "N° de serie", "GTIN"]) == ["GTIN", "✔ Revisado", "N° de serie"]
