"""Cartel de "Aplicación en mantenimiento" (Edu, 24/12/2026).

Se prende desde Secrets de Streamlit Cloud con:  mantenimiento = "si"
(o con la variable de entorno MANTENIMIENTO=si en la PC). Se apaga borrando esa línea o poniendo "no".
Mientras está prendido, toda la app (todos los perfiles y links) muestra solo este cartel y se vuelve a
intentar sola cada 20 segundos: cuando se apaga, vuelve a la app sin que nadie toque nada.
"""
from __future__ import annotations

import os

import streamlit as st

SEGUNDOS_REINTENTO = 20

_CARTEL = """
<style>
[data-testid="stApp"] { background: linear-gradient(180deg, #F8FBEA 0%, #FBF8EE 45%, #F4EEFA 100%) !important; }
.mant-fondo { position: fixed; inset: 0; z-index: 999990; overflow: auto; padding: 0 14px 40px 14px;
              background: linear-gradient(180deg, #F8FBEA 0%, #FBF8EE 45%, #F4EEFA 100%); }
.mant { max-width: 560px; margin: 8vh auto 0 auto; text-align: center; padding: 28px 22px;
        background: rgba(255,255,255,.88); border: 2px solid #8B5A9E; border-radius: 22px;
        box-shadow: 0 8px 28px rgba(93,58,107,.18); font-family: "Source Sans Pro", sans-serif; }
.mant .eng { font-size: 4rem; display: inline-block; animation: mant-giro 6s linear infinite; }
.mant .eng.chico { font-size: 2.2rem; margin-left: -6px; vertical-align: top; animation-direction: reverse; }
@keyframes mant-giro { to { transform: rotate(360deg); } }
.mant h1 { color: #5d3a6b; font-size: 1.9rem; margin: 10px 0 6px 0; line-height: 1.15; }
.mant p { color: #4a4a4a; font-size: 1.12rem; margin: 6px 0; }
.mant .vuelve { color: #2e7d32; font-weight: 800; }
.mant .barra { height: 8px; border-radius: 8px; margin: 18px auto 4px auto; width: 70%;
               background: linear-gradient(90deg, #d7e84a, #8B5A9E, #d7e84a); background-size: 200% 100%;
               animation: mant-barra 2.2s linear infinite; }
@keyframes mant-barra { to { background-position: -200% 0; } }
</style>
<div class="mant-fondo"><div class="mant">
  <span class="eng">⚙️</span><span class="eng chico">⚙️</span>
  <h1>Aplicación en mantenimiento</h1>
  <p>Estamos trabajando para mejorarla.</p>
  <p class="vuelve">Volvemos a estar activos en unos instantes.</p>
  <div class="barra"></div>
  <p style="font-size:.95rem;color:#777;">Gracias por la paciencia · Farmacia La Esquina</p>
</div></div>
"""


def activo() -> bool:
    """True si está prendido el modo mantenimiento (Secrets o variable de entorno)."""
    valor = os.environ.get("MANTENIMIENTO", "")
    try:
        valor = valor or str(st.secrets.get("mantenimiento", ""))
    except Exception:
        pass
    return valor.strip().lower() in ("si", "sí", "1", "true", "on")


def mostrar_cartel() -> None:
    """Dibuja el cartel (tapa toda la pantalla) y hace que la página se vuelva a intentar sola."""
    import streamlit.components.v1 as components
    st.markdown(_CARTEL, unsafe_allow_html=True)
    components.html(f"<script>setTimeout(function(){{window.parent.location.reload();}}, {SEGUNDOS_REINTENTO * 1000});</script>", height=0)


def mostrar_si_corresponde() -> None:
    """Si está prendido, muestra el cartel (se recarga solo) y corta el resto de la app."""
    if not activo():
        return
    mostrar_cartel()
    st.stop()


def correr_con_resguardo(archivo: str, ambito: dict) -> None:
    """Corre el programa `archivo` (app.py) y, si algo falla, en vez del recuadro rojo de Streamlit muestra el
    cartel de mantenimiento (Edu, 24/12/2026). El error completo queda en los logs de la nube ("Manage app").
    Las pausas normales de Streamlit (st.stop, st.rerun) no son errores y pasan de largo. En las pruebas
    (pytest) el error se vuelve a lanzar, para que no se esconda."""
    import traceback
    from pathlib import Path
    ambito["_dentro_del_resguardo"] = True
    try:
        codigo = compile(Path(archivo).read_text(encoding="utf-8"), archivo, "exec")
        exec(codigo, ambito)
    except Exception:
        if os.environ.get("PYTEST_CURRENT_TEST"):
            raise
        print("[MANTENIMIENTO] La app falló y se mostró el cartel:\n" + traceback.format_exc(), flush=True)
        mostrar_cartel()
