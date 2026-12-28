"""☁️ Estado de Drive en el Tablero de Omar (Edu, 28/12/2026): la última copia de la planilla y la última foto guardada.

- Copia: la lee del archivo `limpieza.txt` que el script deja en la carpeta de la app (renglones "copia AAAA-MM-DD: ..."),
  con la acción `leer` que el script ya tiene: no hace falta volver a pegar nada en Google.
- Fotos: la app anota cada guardado en la pestaña "Fotos reportes" (id "@estado"): "ok" si fue a Drive y "planilla" si Drive
  no respondió y la foto cayó a la planilla. Sin nombres ni contenido: solo fecha y hora.
- Se calcula en segundo plano: el Tablero abre al instante y la tarjeta se completa sola cuando llega el dato.
"""
from __future__ import annotations

import datetime as dt
import re
import threading
import time

import streamlit as st

from lector import fotos_drive, registro

ID_ESTADO = "@estado"
LIMPIEZA_ID_POR_DEFECTO = "1VkHiYH3OnLIzz2fItw5fE7KXdd5Kgrt8"  # limpieza.txt en «Fotos app La Esquina» (Secret fotos_drive_limpieza_id lo cambia)
DIAS_SIN_COPIA = 2  # más de 2 días sin copia = rojo
VIGENCIA = 120  # segundos que se reutiliza lo calculado
VERDE, ROJO, GRIS = "🟢", "🔴", "⚪"

_cache: dict = {"datos": None, "hora": 0.0, "hilo": None}


# ---- anotar eventos de fotos ---------------------------------------------------------------------------------------
SINCRONO = False  # solo las pruebas lo ponen en True


def _anotar_ahora(evento: str, ahora: str) -> None:
    try:
        import fotos_reportes
        fotos_reportes._agregar_filas([[ID_ESTADO, ahora, evento]])
    except Exception:
        pass  # anotar es un extra: si falla, no pasa nada


def anotar(evento: str) -> None:
    """Anota 'ok' (foto en Drive) o 'planilla' (Drive no respondió y cayó a la planilla). Va en segundo plano y nunca
    frena ni rompe el guardado: el reporte se envía igual y sin demora."""
    try:
        ahora = registro.ahora().strftime("%Y-%m-%d %H:%M:%S")
        if SINCRONO:
            _anotar_ahora(evento, ahora)
        else:
            threading.Thread(target=_anotar_ahora, args=(evento, ahora), daemon=True).start()
    except Exception:
        pass


def _eventos() -> list[tuple[str, str]]:
    import fotos_reportes
    return [(f[1], f[2]) for f in fotos_reportes._filas()[1:] if len(f) >= 3 and f[0] == ID_ESTADO]


# ---- lo que se calcula --------------------------------------------------------------------------------------------
def ultima_copia(texto: str) -> tuple[str, str]:
    """(fecha AAAA-MM-DD de la última copia, aviso si lo hubo) a partir del contenido de limpieza.txt."""
    fecha, aviso = "", ""
    for linea in texto.splitlines():
        m = re.match(r"copia (\d{4}-\d{2}-\d{2}):", linea.strip())
        if m:
            fecha = m.group(1)
            aviso = linea.split("AVISO", 1)[1].strip(" :·") if "AVISO" in linea else ""
    return fecha, aviso


def _limpieza_id() -> str:
    try:
        return str(st.secrets.get("fotos_drive_limpieza_id", "")).strip() or LIMPIEZA_ID_POR_DEFECTO
    except Exception:
        return LIMPIEZA_ID_POR_DEFECTO


def calcular(hoy: dt.date | None = None) -> dict:
    """Todo el estado, listo para dibujar. No lanza errores: lo que falla queda en el dato."""
    hoy = hoy or registro.ahora().date()
    d = {"conectado": fotos_drive.activo(), "copia": "", "aviso": "", "copia_error": False, "foto": "", "en_planilla": 0,
         "hoy": hoy.isoformat()}
    if d["conectado"]:
        r = fotos_drive.traer(fotos_drive.PREFIJO + _limpieza_id())
        if r is None:
            d["copia_error"] = True
        else:
            d["copia"], d["aviso"] = ultima_copia(r[0].decode("utf-8", "replace"))
    try:
        eventos = _eventos()
    except Exception:
        eventos = []
    ultimo_ok = max((i for i, (_, e) in enumerate(eventos) if e == "ok"), default=-1)  # por orden de anotado, no por hora
    d["foto"] = eventos[ultimo_ok][0] if ultimo_ok >= 0 else ""
    d["en_planilla"] = sum(1 for _, e in eventos[ultimo_ok + 1:] if e == "planilla")
    return d


def _fecha(iso: str) -> str:
    """AAAA-MM-DD [HH:MM[:SS]] → DD/MM/AAAA [HH:MM]"""
    dia, _, hora = iso.partition(" ")
    a, m, d = dia.split("-")
    return f"{d}/{m}/{a}" + (f" {hora[:5]}" if hora else "")


def semaforo(d: dict) -> dict:
    """{'copia': (color, texto), 'foto': (color, texto), 'que_hacer': [pasos]}"""
    pasos = []
    hoy = dt.date.fromisoformat(d["hoy"])
    if not d["conectado"]:
        copia = (GRIS, "Drive todavía no está conectado (faltan los Secrets fotos_drive_url y fotos_drive_clave).")
    elif d["copia_error"]:
        copia = (ROJO, "No pude leer el registro de copias de Drive.")
        pasos.append("Revisá en Secrets que fotos_drive_url y fotos_drive_clave sean las del script, y que el script esté implementado.")
    elif not d["copia"]:
        copia = (ROJO, "Todavía no hay ninguna copia de la planilla.")
        pasos.append("En Apps Script → Activadores, comprobá que esté copiaDiaria (diario) y correla una vez con ▶ Ejecutar.")
    else:
        dias = (hoy - dt.date.fromisoformat(d["copia"])).days
        cuando = "hoy" if dias == 0 else "ayer" if dias == 1 else f"hace {dias} días"
        if dias > DIAS_SIN_COPIA:
            copia = (ROJO, f"Última copia: {_fecha(d['copia'])} ({cuando}). Hace más de {DIAS_SIN_COPIA} días que no se copia.")
            pasos.append("En Apps Script → Ejecuciones mirá si copiaDiaria falló; si no está el activador, agregalo (diario, 2 a 3 a. m.).")
        else:
            copia = (VERDE, f"Última copia: {_fecha(d['copia'])} ({cuando}).")
        if d["aviso"]:
            pasos.append("La copia avisa pestañas nuevas sin clasificar: sumalas a PERMITIDAS o EXCLUIDAS del script.")
    if d["en_planilla"]:
        foto = (ROJO, f"{d['en_planilla']} foto(s) cayeron en la planilla porque Drive no respondió"
                      + (f" (última en Drive: {_fecha(d['foto'])})." if d["foto"] else "."))
        pasos.append("Comprobá que la URL y la clave de Secrets sigan siendo las del script, y que el script esté implementado; después Reboot app.")
    elif d["foto"]:
        foto = (VERDE, f"Última foto guardada en Drive: {_fecha(d['foto'])}.")
    else:
        foto = (GRIS, "Todavía no se guardó ninguna foto en Drive.")
    return {"copia": copia, "foto": foto, "que_hacer": pasos}


# ---- en segundo plano ---------------------------------------------------------------------------------------------
def _trabajar() -> None:
    try:
        _cache["datos"] = calcular()
    except Exception:
        _cache["datos"] = None
    _cache["hora"] = time.time()
    _cache["hilo"] = None


def _arrancar() -> bool:
    """Lanza el cálculo en segundo plano si hace falta. Devuelve True si ya hay un dato a mano."""
    fotos_drive.listo()  # lee los Secrets acá, en el hilo de la pantalla
    vencido = time.time() - _cache["hora"] > VIGENCIA
    if vencido and _cache["hilo"] is None:
        hilo = threading.Thread(target=_trabajar, daemon=True)
        _cache["hilo"] = hilo
        hilo.start()
    return _cache["datos"] is not None


def _dibujar() -> None:
    datos = _cache["datos"]
    if datos is None:
        st.caption("☁️ Estado de Drive: revisando…")
        return
    s = semaforo(datos)
    st.markdown("**☁️ Estado de Drive**")
    st.markdown(f"{s['copia'][0]} {s['copia'][1]}  \n{s['foto'][0]} {s['foto'][1]}")
    if s["que_hacer"]:
        with st.expander("Qué hacer"):
            for p in s["que_hacer"]:
                st.markdown(f"- {p}")


def tarjeta() -> None:
    """La tarjeta para el Tablero de Omar. No frena la pantalla: muestra 'revisando…' y se completa sola."""
    listo = _arrancar()
    st.fragment(run_every=None if listo else 2)(_dibujar)()
