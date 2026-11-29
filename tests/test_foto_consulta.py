from lector import foto_consulta as fc


def test_encuentra_el_producto_en_el_texto_del_envase():
    conocidas = fc.vocabulario(["TAFIROL FORTE", "IBUPROFENO 400 comp", "GENIOL"])
    texto = "TAFIROL\nForte 650 mg\nComprimidos x 30\nVenta libre\nIndustria Argentina\nTafirol"
    assert fc.producto_en_la_foto([texto], conocidas)[0] == "tafirol"


def test_no_inventa_si_no_hay_palabras_conocidas():
    conocidas = fc.vocabulario(["TAFIROL", "GENIOL"])
    assert fc.producto_en_la_foto(["Comprimidos venta libre industria argentina"], conocidas) == []


def test_ignora_tildes_y_palabras_comunes():
    conocidas = fc.vocabulario(["Buscapina Duo comprimidos"])
    assert "comprimidos" not in conocidas
    assert fc.producto_en_la_foto(["BUSCAPÍNA comprimidos"], conocidas) == ["buscapina"]


def test_miniatura_local_por_codigo_o_sku(tmp_path):
    from lector import miniaturas
    (tmp_path / "35384.png").write_bytes(b"x")
    assert miniaturas.foto_local("", "0000035384", carpeta=tmp_path).name == "35384.png"
    assert miniaturas.foto_local("7796285289362", carpeta=tmp_path) is None


def test_miniatura_lee_la_respuesta_de_la_tienda():
    from lector import miniaturas
    datos = [{"items": [{"images": [{"imageUrl": "https://x.vteximg.com.br/a.jpg"}]}]}]
    assert miniaturas.url_de_la_respuesta(datos) == "https://x.vteximg.com.br/a.jpg"
    assert miniaturas.url_de_la_respuesta({"error": 1}) is None


def test_por_nombre_solo_acepta_la_misma_marca():
    from lector import miniaturas
    datos = [{"productName": "Hipoglós Crema", "items": [{"images": [{"imageUrl": "https://x/otro.jpg"}]}]},
             {"productName": "Adermicina Crema Facial 100 g", "items": [{"images": [{"imageUrl": "https://x/a.jpg"}]}]}]
    assert miniaturas.url_de_la_respuesta(datos, "ADERMICINA crema") == "https://x/a.jpg"
    assert miniaturas.url_de_la_respuesta(datos[:1], "ADERMICINA crema") is None


def test_prueba_la_esquina_y_despues_farmacity(monkeypatch):
    from lector import miniaturas
    pedidos = []

    def falso(url, cuerpo=None):
        pedidos.append(url)
        if url.startswith(miniaturas.TIENDA):
            raise OSError("no contesta")
        return [{"productName": "Oxagesic", "items": [{"images": [{"imageUrl": "https://fc/ox.jpg"}]}]}]

    monkeypatch.setattr(miniaturas, "_pedir", falso)
    miniaturas._memoria.clear()
    assert miniaturas.foto_de_la_tienda("7795328053595", "OXAGESIC") == "https://fc/ox.jpg"
    assert "farmacity" in pedidos[-1] and "Ean" in pedidos[-1]
    n = len(pedidos)
    miniaturas.precargar([("7795328053595", "OXAGESIC")])  # ya está en memoria: no vuelve a pedir
    assert len(pedidos) == n


def test_foto_de_la_esquina_por_codigo_y_por_nombre():
    from lector import miniaturas
    datos = {"data": {"shop": {"products": [
        {"name": "Hipoglós crema", "variants": [{"ean": "111"}], "images": [{"square": {"fullUrl": "https://le/h.jpg"}}]},
        {"name": "Adermicina crema facial", "variants": [{"ean": "7790000000222"}],
         "images": [{"thumb": {"fullUrl": "https://le/a.jpg"}}]}]}}}
    assert miniaturas.foto_de_la_esquina(datos, ean="7790000000222") == "https://le/a.jpg"
    assert miniaturas.foto_de_la_esquina(datos, ean="999") is None
    assert miniaturas.foto_de_la_esquina(datos, nombre="ADERMICINA x 100 g") == "https://le/a.jpg"
    assert miniaturas.foto_de_la_esquina({"error": 1}, nombre="x") is None
