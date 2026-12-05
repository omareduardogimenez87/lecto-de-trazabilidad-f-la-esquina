from datetime import date

from lector import bonos


def _por_nombre(q):
    return [b.laboratorio for b in bonos.buscar(bonos.leer(), q)]


def test_andromaco_panalab_casasco_traen_su_codigo():
    lista = bonos.leer()
    for q, lab in (("andromaco", "Andrómaco"), ("Andrómaco", "Andrómaco"), ("panalab", "Panalab"), ("bono casasco", "Casasco")):
        r = bonos.buscar(lista, q)
        assert [b.laboratorio for b in r] == [lab], q
        assert r[0].tiene_codigo and r[0].codigo.isdigit()


def test_marca_trae_el_codigo_del_laboratorio():
    assert _por_nombre("hipoglos") == ["Andrómaco"]
    assert _por_nombre("cetaphil") == ["Galderma"]
    assert _por_nombre("la roche posay") == ["L'Oréal"]


def test_no_confunde_palabras_sueltas():
    assert _por_nombre("protector solar") == []
    assert _por_nombre("ibuprofeno") == []


def test_dominguez_sin_codigo():
    d = bonos.buscar(bonos.leer(), "dominguez")[0]
    assert not d.tiene_codigo and "sin código" in d.codigo


def test_promo_con_codigo_solo_mientras_esta_vigente():
    a = bonos.buscar(bonos.leer(), "andromaco")[0]
    for p in a.promos:
        assert p.codigo.isdigit()
        if p.hasta:
            assert p not in bonos.promos_vigentes(a, date(p.hasta.year + 1, 1, 1))
            assert p in bonos.promos_vigentes(a, p.hasta)


def test_laboratorios_sin_porcentaje_aplican_descuento():
    """Omar, 5/12/2026: Domínguez, Panalab, Casasco, Eucerin, Codina, Eximia y Pierre Fabre aplican descuento (el % se ve en Zafiro)."""
    from lector import bonos
    marcados = {b.laboratorio for b in bonos.leer() if b.sin_porcentaje_cargado}
    assert {"Domínguez", "Panalab", "Casasco", "Eucerin", "Pierre Fabre"} <= marcados
    assert "Andrómaco" not in marcados


def test_resumen_de_descuentos_se_arma_de_lo_cargado():
    """Omar, 5/12/2026: 🎟️ Descuentos por laboratorio (Precios y Accesos rápidos), armado de los archivos cargados."""
    from datetime import date
    import resumen_descuentos
    t = resumen_descuentos.texto(date(2026, 12, 5), 0, 0, 0)
    assert "Panalab" in t and "aplica descuento" in t and "Domínguez" in t
