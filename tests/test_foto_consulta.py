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
    assert any("farmacity" in u and "Ean" in u for u in pedidos)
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
    assert miniaturas.foto_de_la_esquina(datos, nombre="ADERMICINA crema facial") == "https://le/a.jpg"
    assert miniaturas.foto_de_la_esquina(datos, nombre="ADERMICINA crema x 100 g") is None  # otro tamaño
    assert miniaturas.foto_de_la_esquina({"error": 1}, nombre="x") is None


def test_por_nombre_elige_el_mas_parecido_y_no_otro_producto():
    from lector import miniaturas
    # Caso real (Dermaglos): el catálogo pone la marca en el medio y la tienda escribe distinto.
    datos = {"products": [
        {"productName": "Dermaglós Facial Serum Retinol 25 Ml", "items": [{"images": [{"imageUrl": "https://fc/retinol.jpg"}]}]},
        {"productName": "Sérum Facial Dermaglós Niacinamida x 30 ml", "items": [{"images": [{"imageUrl": "https://fc/nia.jpg"}]}]}]}
    assert miniaturas.url_de_la_respuesta(datos, "Dermaglos Facial Serum Facial Niacinamida 30 ml", "Dermaglos") == "https://fc/nia.jpg"
    assert miniaturas.url_de_la_respuesta({"products": datos["products"][:1]},
                                          "Dermaglos Facial Serum Facial Niacinamida 30 ml", "Dermaglos") is None
    assert miniaturas.parecido("Crema Gel Dermaglós Repuesto Facial Ultra Hidratacion 50g",
                               "Dermaglós Crema Gel Facial Ultra Hidratación Repuesto x 50 g", "Dermaglos") == 1
    assert miniaturas.busqueda_corta("Crema Gel Dermaglós Repuesto Facial Ultra Hidratacion 50g", "Dermaglos") == "dermaglos crema gel"


def test_si_el_nombre_largo_no_encuentra_prueba_la_busqueda_corta(monkeypatch):
    from lector import miniaturas
    busquedas = []

    def falso(url, cuerpo=None):
        if cuerpo:  # La Esquina
            busquedas.append(cuerpo["search"])
            if cuerpo["search"] == "dermaglos crema gel":
                return {"data": {"shop": {"products": [{"name": "Dermaglós Crema Gel Ultra Hidratación Repuesto 50 g",
                                                        "images": [{"square": {"fullUrl": "https://le/cg.jpg"}}]}]}}}
            return {"data": {"shop": {"products": []}}}
        return {"products": []}  # Farmacity sin resultados

    monkeypatch.setattr(miniaturas, "_pedir", falso)
    miniaturas._memoria.clear()
    assert miniaturas.foto_de_la_tienda("", "Crema Gel Dermaglós Repuesto Facial Ultra Hidratacion 50g", "Dermaglos") == "https://le/cg.jpg"
    assert "dermaglos crema gel" in busquedas


def test_link_y_precio_web_de_la_esquina(monkeypatch):
    from lector import miniaturas

    def falso(url, cuerpo=None):
        if cuerpo:
            return {"data": {"shop": {"products": [{
                "id": 123, "urlName": "serum-retinol-dermaglos", "name": "Serum Retinol Dermaglós Facial Antiage 25 ml",
                "variants": [{"ean": "7790", "pvPrice": {"price": 25683, "prevPrice": 51365}}],
                "images": [{"square": {"fullUrl": "https://le/r.jpg"}}]}]}}}
        return {"products": []}

    monkeypatch.setattr(miniaturas, "_pedir", falso)
    miniaturas._memoria.clear()
    miniaturas.precargar([("", "Dermaglos Facial Serum Retinol 25 ml", "Dermaglos")])
    web = miniaturas.web_de_la_esquina("", "Dermaglos Facial Serum Retinol 25 ml", "Dermaglos")
    assert web == {"link": "https://farmacialaesquina.com.ar/p/serum-retinol-dermaglos/123",
                   "precio": 25683, "antes": 51365, "sku": "", "ean": "7790", "descripcion": "", "accion": ""}


def test_si_no_esta_en_la_esquina_ni_farmacity_prueba_otras_farmacias(monkeypatch):
    from lector import miniaturas

    def falso(url, cuerpo=None):
        if cuerpo or "farmacity" in url or "farmalife" in url:
            return {"data": {"shop": {"products": []}}} if cuerpo else []
        return [{"productName": "Minicam 2 mg x 10 comprimidos", "items": [{"images": [{"imageUrl": "https://fo/m.jpg"}]}]}]

    monkeypatch.setattr(miniaturas, "_pedir", falso)
    miniaturas._memoria.clear()
    assert miniaturas.foto_de_la_tienda("7796285286507", "MINICAM 2 mg comp.x 10") == "https://fo/m.jpg"
    assert miniaturas.web_de_la_esquina("7796285286507", "MINICAM 2 mg comp.x 10") is None


def test_accion_terapeutica_copiada_de_la_ficha_web():
    from lector import miniaturas
    prod = {"name": "Minicam 2 mg", "description": "<p><b>Acción terapéutica:</b> Antidiarreico.</p><p>Presentación x 10</p>"}
    assert miniaturas.accion_de_la_ficha(prod) == "Antidiarreico"
    assert miniaturas.accion_de_la_ficha({"name": "Crema", "description": "Hidrata la piel"}) == ""


def test_bengue_lo_encuentra_buscando_solo_la_marca_y_por_codigo(monkeypatch):
    from lector import miniaturas
    buscadas = []

    def falso(url, cuerpo=None):
        if cuerpo:
            buscadas.append(cuerpo["search"])
            if cuerpo["search"] == "bengue":
                return {"data": {"shop": {"products": [
                    {"id": 1, "urlName": "bengue-clasico", "name": "Bengue Crema Clásica X 30 Gr",
                     "variants": [{"ean": "111", "pvPrice": {"price": 9000}}]},
                    {"id": 2, "urlName": "bengue-sin-olor", "name": "Bengue Gel Sin Olor 12hs X 50 G",
                     "variants": [{"ean": "7798420160062", "pvPrice": {"price": 12500}}],
                     "images": [{"square": {"fullUrl": "https://le/b.jpg"}}]}]}}}
            return {"data": {"shop": {"products": []}}}
        return []

    monkeypatch.setattr(miniaturas, "_pedir", falso)
    miniaturas._memoria.clear()
    assert miniaturas.foto_de_la_tienda("7798420160062", "BENGUE SIN OLOR 12 HS pomo x 50 g") == "https://le/b.jpg"
    web = miniaturas.web_de_la_esquina("7798420160062", "BENGUE SIN OLOR 12 HS pomo x 50 g")
    assert web["link"].endswith("/p/bengue-sin-olor/2") and web["precio"] == 12500
    assert buscadas[-1] == "bengue"


def test_productos_de_la_esquina_y_link_de_busqueda(monkeypatch):
    from lector import miniaturas
    monkeypatch.setattr(miniaturas, "_pedir", lambda url, cuerpo=None: {"data": {"shop": {"products": [
        {"id": 7, "urlName": "ultra-bengue-gel-x65", "name": "Ultra Bengue Gel x65", "brand": {"name": "Bengue"},
         "variants": [{"ean": "779", "sku": "0000123", "pvPrice": {"price": 28990}}]},
        {"name": "sin link"}]}}})
    miniaturas._busquedas_web.clear()
    lista = miniaturas.productos_de_la_esquina("Bengue")
    assert [w["nombre"] for w in lista] == ["Ultra Bengue Gel x65"]
    assert lista[0]["precio"] == 28990 and lista[0]["sku"] == "0000123" and lista[0]["marca"] == "Bengue"
    assert miniaturas.link_de_busqueda("Bengue") == "https://farmacialaesquina.com.ar/shop?search=Bengue"


def test_referencia_por_marca_o_tipo_de_producto():
    from lector import referencias
    t = referencias.leer()
    assert "uso tópico" in referencias.buscar(t, "BENGUE SIN OLOR 12 HS pomo x 50 g")["accion"]
    assert referencias.buscar(t, "TAFIROL PLUS RAPIDA ACCION")["accion"].startswith("Analgésico y antiinflamatorio")
    assert referencias.buscar(t, "Shampoo x 102 ml")["accion"] == "Shampoo"  # "102" solo vale al principio
    assert referencias.buscar(t, "Set Nro 5", "Regalería")["fuente"] == "categoría del catálogo"
    assert referencias.buscar(t, "Set Nro 5") is None


def test_no_pone_el_precio_de_otra_presentacion(monkeypatch):
    from lector import miniaturas

    def falso(url, cuerpo=None):
        if cuerpo:
            return {"data": {"shop": {"products": [
                {"id": 5, "urlName": "actron-600-x10", "name": "Actron 600 Rápida Acción X 10 Cápsulas",
                 "variants": [{"ean": "7793640215615", "sku": "0000161279", "pvPrice": {"price": 11050}}],
                 "images": [{"square": {"fullUrl": "https://le/actron10.jpg"}}]}]}}}
        return []

    monkeypatch.setattr(miniaturas, "_pedir", falso)
    miniaturas._memoria.clear()
    nombre = "ACTRON 600 RAPIDA ACCION caps.blandas x 20"
    miniaturas.foto_de_la_tienda("7793640215622", nombre)
    assert miniaturas.web_de_la_esquina("7793640215622", nombre) is None  # x 20 no está en la página
    miniaturas._memoria.clear()
    miniaturas.foto_de_la_tienda("", nombre)  # sin código: el 20 no coincide
    assert miniaturas.web_de_la_esquina("", nombre) is None
    miniaturas._memoria.clear()
    miniaturas.foto_de_la_tienda("7793640215615", "ACTRON 600 RAPIDA ACCION x 10")
    assert miniaturas.web_de_la_esquina("7793640215615", "ACTRON 600 RAPIDA ACCION x 10")["precio"] == 11050


def test_raquiferol_es_vitamina_d():
    """Nota de Edu (26/12/2026): Raquiferol es vitamina D; el D3 es colecalciferol."""
    from lector import referencias
    t = referencias.leer()
    assert "Vitamina D" in referencias.buscar(t, "RAQUIFEROL gts. x 4")["accion"]
    assert "D3" in referencias.buscar(t, "RAQUIFEROL D3 CB 100000u caps. x 1")["accion"]
