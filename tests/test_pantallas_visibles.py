"""Prueba con navegador real (celular de 360 px): cada opción del ☰ Menú tiene que MOSTRAR contenido, no solo existir.

Nació del Organigrama vacío (28/12/2026): una regla de app.py sacaba de la pantalla todo iframe (ancho 16 px) y la prueba con
AppTest no lo veía porque no dibuja CSS. Acá se abre la app de verdad, se entra como Omar y como Germán ROC, se toca cada opción y se
mide: texto en pantalla y ningún cuadro de contenido (iframe alto) colapsado. Se saltea sola si no hay playwright o navegador.
"""
import os
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import pytest

pytest.importorskip("playwright")
from playwright.sync_api import sync_playwright  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
NAVEGADOR = os.environ.get("CHROMIUM_PATH") or ("/opt/pw-browsers/chromium" if Path("/opt/pw-browsers/chromium").exists() else None)

# perfil -> opciones del ☰ que tienen que verse (clave del botón del menú)
OPCIONES = {
    "omar1": ["menu_modo_trazabilidad", "menu_modo_entrada", "menu_modo_tablero", "menu_modo_organigrama", "menu_modo_marcaje", "menu_modo_perfil"],
    "roc": ["menu_modo_german", "menu_modo_tablero", "menu_modo_organigrama", "menu_modo_perfil"],
}


@pytest.fixture(scope="module")
def servidor(tmp_path_factory):
    carpeta = tmp_path_factory.mktemp("srv")
    secretos = carpeta / "secrets.toml"
    secretos.write_text('clave_app="mostra"\nclave_farmaceuticas="farma"\nclave_german="roc"\nclave_omar="omar1"\nclave_precios="perfu"\n'
                        'clave_lista_precios="precios"\nentran_todos_los_perfiles=true\n')
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        puerto = s.getsockname()[1]
    env = dict(os.environ, LECTO_REGISTROS_TMP=str(carpeta))
    proc = subprocess.Popen([sys.executable, "-m", "streamlit", "run", "app.py", "--server.port", str(puerto), "--server.headless", "true",
                             "--browser.gatherUsageStats", "false", "--secrets.files", str(secretos)],
                            cwd=RAIZ, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(60):
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{puerto}/_stcore/health", timeout=2)
                break
            except Exception:
                time.sleep(1)
        else:
            pytest.skip("el servidor no arrancó")
        yield f"http://127.0.0.1:{puerto}"
    finally:
        proc.terminate()


def revisar(pagina, opciones):
    """Toca cada opción del ☰ y devuelve las fallas: poco texto, cuadros de contenido colapsados, organigrama que no se ve."""
    fallas = []
    for opcion in opciones:
        boton = pagina.locator(f".st-key-{opcion} button").first
        expandir = pagina.locator('[data-testid="stExpandSidebarButton"]')
        if expandir.count():  # el botón ☰ solo existe con el menú plegado (arranca plegado y se pliega solo al elegir)
            expandir.first.click()
            pagina.wait_for_timeout(1500)
        if not boton.is_visible():  # las herramientas de Precios están en un grupo plegado del ☰: se abren los grupos
            for grupo in pagina.locator('[data-testid="stSidebar"] summary').all():
                try:
                    grupo.click(timeout=1500)
                except Exception:
                    pass
        boton.wait_for(state="visible", timeout=15000)
        boton.dispatch_event("click")  # sin comprobar posición: lo que se mide es la pantalla que se abre
        pagina.wait_for_timeout(4500)
        medidas = pagina.evaluate("""() => {
            const main = document.querySelector('[data-testid="stMain"]');
            const cuadros = [...main.querySelectorAll('iframe')].map(f => f.getBoundingClientRect()).filter(r => r.height > 40);
            return {texto: main.innerText.replace(/\\s+/g, ' ').trim().length, colapsados: cuadros.filter(r => r.width < 100).length,
                    cuadros: cuadros.length};
        }""")
        if medidas["texto"] < 80:
            fallas.append(f"{opcion}: casi sin texto ({medidas['texto']})")
        if medidas["colapsados"]:
            fallas.append(f"{opcion}: {medidas['colapsados']} cuadro(s) de contenido colapsado(s) (iframe angosto)")
        if opcion == "menu_modo_organigrama":
            marco = next((f for f in pagina.frames if f.url == "about:srcdoc" and f.locator("#lienzo").count()), None)
            if marco is None:
                fallas.append("organigrama: no está el cuadro")
            else:
                caja = marco.locator(".nodo").first.bounding_box()
                if not caja or caja["width"] < 150 or caja["x"] < -5:
                    fallas.append(f"organigrama: la primera tarjeta no se ve bien ({caja})")
                ancho = pagina.evaluate("() => { const f=[...document.querySelectorAll('iframe')].find(f=>(f.srcdoc||'').includes('.lienzo{')); return f.getBoundingClientRect().width }")
                if ancho < 280:
                    fallas.append(f"organigrama: el cuadro mide {ancho:.0f} px de ancho")
    return fallas


@pytest.mark.parametrize("clave", list(OPCIONES))
def test_cada_opcion_del_menu_se_ve_en_el_celular(servidor, clave):
    with sync_playwright() as pw:
        try:
            nav = pw.chromium.launch(executable_path=NAVEGADOR) if NAVEGADOR else pw.chromium.launch()
        except Exception:
            pytest.skip("no hay navegador para la prueba")
        pagina = nav.new_context(viewport={"width": 360, "height": 780}, is_mobile=True, has_touch=True).new_page()
        pagina.goto(servidor)
        pagina.wait_for_selector("input", timeout=60000)
        pagina.fill("input", clave)
        pagina.keyboard.press("Enter")
        pagina.wait_for_timeout(6000)
        fallas = revisar(pagina, OPCIONES[clave])
        nav.close()
        assert not fallas, "; ".join(fallas)


# links propios: (dirección, nombre en "Tocá tu nombre", clave si la pide, opciones del ☰ que tienen que verse)
LINKS = [("?mostrador", "Silvia", "", ["menu_escaner_precios"]),  # 28/12: sin "Control de trazabilidad" en el ☰ (Edu)
         ("?caja", "Blanca", "", ["menu_herr_escanear", "menu_herr_mes", "menu_modo_precios"]),
         ("?consulta-precios", "Johana", "", ["menu_herr_escanear", "menu_modo_precios"])]


@pytest.mark.parametrize("ruta,nombre,clave,opciones", LINKS)
def test_las_opciones_de_cada_link_propio_se_ven(servidor, ruta, nombre, clave, opciones):
    with sync_playwright() as pw:
        try:
            nav = pw.chromium.launch(executable_path=NAVEGADOR) if NAVEGADOR else pw.chromium.launch()
        except Exception:
            pytest.skip("no hay navegador para la prueba")
        pagina = nav.new_context(viewport={"width": 360, "height": 780}, is_mobile=True, has_touch=True).new_page()
        pagina.goto(f"{servidor}/{ruta}")
        avatar = pagina.locator('[data-testid="stMain"] button', has_text=nombre).first
        avatar.wait_for(timeout=60000)
        avatar.click()
        pagina.wait_for_timeout(6000)
        fallas = revisar(pagina, opciones)
        nav.close()
        assert not fallas, "; ".join(fallas)
