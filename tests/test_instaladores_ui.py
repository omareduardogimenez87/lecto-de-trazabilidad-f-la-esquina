from pathlib import Path
import base64
import io
import re
import zipfile

import instaladores_ui as iu

BATS = sorted(iu.CARPETA.glob("*.bat"))


def test_hay_instaladores_en_el_repo():
    assert iu.disponible()
    nombres = {p.name for p in BATS}
    for link in ("Mostrador", "Mostrador Web", "Caja", "Trazabilidad", "Precios Salon-Repo", "Clientes", "App Principal"):
        assert f"Instalar {link}.bat" in nombres and f"Quitar {link}.bat" in nombres
    assert not (iu.CARPETA / "Chrome").exists() and not (iu.CARPETA / "Edge").exists()  # una sola carpeta (Edu, 27/12/2026)


def test_un_solo_zip_con_todos_en_una_carpeta():
    z = zipfile.ZipFile(io.BytesIO(iu.zip_de_todos.__wrapped__()))
    nombres = z.namelist()
    assert all(n.startswith(iu.NOMBRE_ZIP + "/") and n.count("/") == 1 for n in nombres)  # sin subcarpetas
    assert f"{iu.NOMBRE_ZIP}/Instalar Clientes.bat" in nombres and f"{iu.NOMBRE_ZIP}/LEEME.md" in nombres
    assert f"{iu.NOMBRE_ZIP}/VERSION.txt" in nombres


def test_los_bat_usan_split_de_texto_no_de_caracteres():
    """Bug del 26/12: .Split('#PS#') en PowerShell 5.1 corta por cada letra '#', 'P' y 'S' (falla en Windows 10)."""
    for bat in BATS:
        crudo = bat.read_bytes()
        cabecera = crudo.decode("ascii").split("#PS#")[0]
        assert ".Split(" not in cabecera, bat.name
        if bat.name.startswith("Instalar "):
            assert "-split" in cabecera, bat.name
        assert b"\r\n" in crudo and b"\n" not in crudo.replace(b"\r\n", b""), bat.name


def _lanzador(bat, nombre):
    m = re.search(r'W "%s" "([^"]+)"' % re.escape(nombre), bat.read_text(encoding="ascii"))
    return base64.b64decode(m.group(1)).decode()


def test_lanzadores_maximizados_con_chrome_primero_y_clientes_en_pantalla_completa():
    for bat in BATS:
        if not bat.name.startswith("Instalar "):
            continue
        for l in re.findall(r'W "(abrir-[^"]+\.bat)"', bat.read_text(encoding="ascii")):
            t = _lanzador(bat, l)
            assert t.index("Chrome") < t.index("msedge"), l  # Chrome primero, Edge de respaldo
            assert 'start "" /max' in t and "--start-maximized" in t and "--user-data-dir" in t, l
            if l == "abrir-clientes.bat":
                assert "--app=" in t and "--kiosk" in t and "--start-fullscreen" not in t  # quiosco + app: sin salida para el público y con ícono propio


def test_clientes_con_icono_propio_y_pantalla_que_entra_igual():
    t = _lanzador(iu.CARPETA / "Instalar Clientes.bat", "pantalla-inicio.html")
    assert 'rel="icon"' in t and "gstatic" in t  # ícono amarillo en la barra de tareas; entra aunque falle la comprobación
    assert iu.version() and "v5" in iu.version()


def test_celular_un_icono_y_un_link_por_cada_uno():
    filas = iu.links_celular()
    assert [f[0] for f in filas][0] == "principal" and len(filas) == 7
    for clave, nombre, url in filas:
        assert (iu.STATIC / f"cel_{clave}_192.png").exists() and (iu.STATIC / f"cel_{clave}_512.png").exists()
        assert url.startswith("https://trazabilidad-mitre.streamlit.app/~/+/")
    assert len({f[2] for f in filas}) == 7


def test_datos_celular_por_link(monkeypatch):
    import links_propios as lp
    casos = {"caja": "caja", "mostrador-web": "mostrador_web", "consulta-precios": "precios_equipo_mitre",
             "consulta-clientes": "consulta_clientes", "planilla-trazabilidad": "planilla_trazabilidad", "mostrador": "mostrador"}
    for param, clave in casos.items():
        monkeypatch.setattr(lp.st, "query_params", {param: ""})
        assert lp.datos_celular()["clave"] == clave, param
    monkeypatch.setattr(lp.st, "query_params", {})
    assert lp.datos_celular()["clave"] == "principal"


def test_celular_sin_qr_y_el_menu_no_se_cierra_al_tocar_celular():
    """Edu, 27/12/2026: en el celular el menú se cerraba al tocar "Celular" (el oyente que cierra el ☰ lo tomaba por un botón de
    opción). Ahora el desplegable de Instaladores queda afuera y la opción Celular solo trae Abrir + pasos, sin QR."""
    src = (Path(__file__).resolve().parent.parent / "app.py").read_text(encoding="utf-8")
    assert ".st-key-menu_instaladores" in src.split("def _oyente_cerrar_menu")[1].split("</script>")[0]
    ui = (Path(__file__).resolve().parent.parent / "instaladores_ui.py").read_text(encoding="utf-8")
    assert "popover" not in ui and "_qr_svg" not in ui and "Agregar a la pantalla principal" in ui and "Agregar a inicio" in ui


def test_quitar_todo_solo_nombres_y_rutas_exactas():
    """Edu, 27/12/2026: "Quitar TODO.bat" saca lo de todas las versiones con nombres exactos, pide confirmar, avisa de ventanas
    abiertas y no usa comodines para borrar."""
    t = (iu.CARPETA / "Quitar TODO.bat").read_bytes()
    assert b"\r\n" in t and t.count(b"\r\n") == t.count(b"\n") and all(b < 128 for b in t)
    txt = t.decode()
    assert "-split" in txt and ".Split(" not in txt and "Read-Host" in txt and "-Recurse" in txt
    for nombre in ("LaEsquina-", "LaEsquina-Chrome-", "LaEsquina-Edge-", "ConsultaClientesQuiosco", "Precios Equipo Mitre", "Consulta Clientes",
                   "App La Esquina", "Planilla de Trazabilidad"):
        assert nombre in txt
    for linea in txt.splitlines():
        if "Remove-Item" in linea:
            assert "*" not in linea and "-LiteralPath" in linea
    assert "Stop-Process" not in txt and "taskkill" not in txt.lower() and "Get-CimInstance" in txt  # avisa, no cierra el navegador
    assert "Quitar TODO.bat" in [n.split("/")[-1] for n in __import__("zipfile").ZipFile(io.BytesIO(iu.zip_de_todos())).namelist()]


def test_botones_pc_y_celular_con_dibujo_sin_archivos_de_imagen():
    """Edu, 27/12/2026: los dos botones de Instaladores llevan dibujo (computadora con Windows; celular con Android y iPhone), en SVG
    dentro del código (el .gitignore ignora png y jpg)."""
    assert iu._SVG_PC.startswith("<svg") and iu._SVG_CEL.startswith("<svg") and "#3ddc84" in iu._SVG_CEL and "#0078d4" in iu._SVG_PC
    ui = (Path(__file__).resolve().parent.parent / "instaladores_ui.py").read_text(encoding="utf-8")
    assert "segmented_control" not in ui  # "PC (Windows)" se cortaba en tres renglones


def test_sistema_y_pasos_segun_el_celular():
    """Edu, 27/12/2026: Instaladores arranca en Celular si se entra desde Android o iPhone, y muestra los pasos de ese sistema."""
    a, i, t = iu.pasos_para("android"), iu.pasos_para("iphone"), iu.pasos_para("pc")
    assert "Android (Chrome)" in a and "iPhone" not in a and "Cada link" in a
    assert "iPhone (Safari)" in i and "Android" not in i and "Cada link" in i
    assert "Android (Chrome)" in t and "iPhone (Safari)" in t


def test_german_solo_el_instalador_de_la_app_principal():
    z = zipfile.ZipFile(io.BytesIO(iu.zip_de_principal()))
    nombres = [n.split("/")[-1] for n in z.namelist()]
    assert "Instalar App Principal.bat" in nombres and "Quitar App Principal.bat" in nombres
    assert not [n for n in nombres if n.endswith(".bat") and "App Principal" not in n]


def test_los_bat_muestran_texto_apenas_abren_y_no_se_frenan_con_un_clic():
    """Edu, 28/12/2026: en una PC real la ventana quedó negra y vacía ("Seleccionar ...cmd.exe"). Cada .bat avisa apenas abre, apaga el
    modo de selección de la ventana, y muestra los errores claros."""
    for f in sorted(iu.CARPETA.glob("Instalar *.bat")) + sorted(iu.CARPETA.glob("Quitar *.bat")):
        t = f.read_bytes().decode()
        assert t.index("echo  NO hagas clic") < t.index("powershell"), f.name  # texto antes de arrancar PowerShell
        assert 'set "LE_BAT=%~f0"' in t and "$env:LE_BAT" in t and "'%~f0'" not in t, f.name  # ruta con comillas o $ no rompe
        assert "SetConsoleMode" in t and "catch {" in t and "ERROR:" in t and "-ForegroundColor Red" in t, f.name
        assert "if errorlevel 1 echo" in t and "pause" in t, f.name
    assert "Paso 1 de 2" in (iu.CARPETA / "Instalar Caja.bat").read_text() and "LISTO. Ya esta instalado" in (iu.CARPETA / "Instalar Caja.bat").read_text()


def test_cada_link_baja_solo_su_instalador():
    """Edu, 29/12/2026: el ☰ de cada link trae solo el instalador de ese link (Instalar + Quitar), para PC."""
    assert set(iu.NOMBRE_BAT) == set(iu.links_propios.CELULAR)
    for clave, nombre in iu.NOMBRE_BAT.items():
        z = zipfile.ZipFile(io.BytesIO(iu.zip_de_link(clave)))
        bats = sorted(n.split("/")[-1] for n in z.namelist() if n.endswith(".bat"))
        assert bats == [f"Instalar {nombre}.bat", f"Quitar {nombre}.bat"], clave


def test_en_celular_cada_link_muestra_solo_el_suyo(monkeypatch):
    llamados = []
    monkeypatch.setattr(iu.st, "link_button", lambda *a, **k: llamados.append(a))
    monkeypatch.setattr(iu.st, "markdown", lambda *a, **k: None)
    import textos_ayuda
    monkeypatch.setattr(textos_ayuda, "ayuda_oculta", lambda *a, **k: None)
    iu.menu_celular("x", solo="caja")
    assert llamados == []  # ya está en ese link: sin "Abrir"
    iu.menu_celular("x")
    assert len(llamados) == len(iu.links_propios.CELULAR)


def test_pasos_para_guardar_este_link_sin_abrir():
    for sis in ("android", "iphone", "pc"):
        t = iu.pasos_aqui(sis)
        assert "Abrir" not in t and "Agregar" in t
    assert "iPhone" not in iu.pasos_aqui("android") and "Android" not in iu.pasos_aqui("iphone")
