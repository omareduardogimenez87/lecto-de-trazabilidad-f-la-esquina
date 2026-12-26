"""Avatar "Otro" del link Mostrador (Edu, 26/12/2026).

Quien no está en la lista toca "Otro" (avatar sin rostro con "?"), escribe su nombre y ese nombre queda como avatar
1 semana. Pasada la semana, Omar ve en su Bandeja de entrada si sigue (otra semana) o se borra. Mientras Omar no
conteste, el nombre sigue disponible: nunca se borra solo.
"""
from __future__ import annotations

from datetime import datetime, timedelta

import pandas as pd
import streamlit as st

from lector import registro

OTRO = "Otro"
DIAS = 7
MAX_NOMBRE = 30
SECTOR = "Otros"


@st.cache_data(ttl=20, show_spinner=False)
def _leer() -> pd.DataFrame:
    try:
        return registro.leer_otros()
    except Exception:
        return pd.DataFrame(columns=registro.COLUMNAS_OTROS)


def olvidar() -> None:
    _leer.clear()


def activos(df: pd.DataFrame | None = None) -> list[dict]:
    """Los temporales sin borrar: {id, nombre, desde, vence, vencido}. La fecha cuenta desde el alta o la última renovación."""
    df = _leer() if df is None else df
    if df is None or df.empty:
        return []
    borrados = set(df.loc[df["accion"] == "borrar", "id"])
    ahora = registro.ahora().replace(tzinfo=None)
    por_id: dict[str, dict] = {}
    for f in df[df["accion"].isin(["nuevo", "sigue"])].itertuples():
        if f.id in borrados:
            continue
        try:
            desde = datetime.strptime(f.fecha, registro.FORMATO_FECHA)
        except ValueError:
            continue
        previo = por_id.get(f.id)
        nombre = previo["nombre"] if previo else f.nombre
        if previo is None or desde >= previo["desde"]:
            por_id[f.id] = {"id": f.id, "nombre": nombre, "desde": desde}
    salida = []
    for d in por_id.values():
        d["vence"] = d["desde"] + timedelta(days=DIAS)
        d["vencido"] = ahora >= d["vence"]
        salida.append(d)
    return sorted(salida, key=lambda d: d["desde"])


def nombres() -> list[str]:
    return [d["nombre"] for d in activos()]


def usuarios_extra() -> dict[str, dict]:
    """El avatar "Otro" y los temporales, con el mismo formato que usuarios.json."""
    extra = {OTRO: {"nombre": OTRO, "boton": OTRO, "rol": "Otro", "sector": SECTOR, "dibujo": "avatares/otro.svg"}}
    for n in nombres():
        extra[n] = {"nombre": n, "boton": n, "rol": "Otro", "sector": SECTOR, "dibujo": "avatares/otro.svg"}
    return extra


def _limpio(texto: str) -> str:
    return " ".join(str(texto or "").split())[:MAX_NOMBRE]


def _guardar(fijos: tuple[str, ...], prefijo: str) -> None:
    ss = st.session_state
    nombre = _limpio(ss.get("otro_nombre_texto", ""))
    if len(nombre) < 2:
        ss["otro_error"] = "Escribí tu nombre (mínimo 2 letras)."
        return
    ocupados = {n.casefold() for n in (*fijos, OTRO, *nombres())}
    if nombre.casefold() in ocupados:
        ss["otro_error"] = f"\"{nombre}\" ya está en la lista: tocá ese nombre."
        return
    registro.anotar_otro(nombre, "nuevo")
    olvidar()
    for k in [k for k in ss if k.startswith(prefijo + "_") and k[len(prefijo) + 1:].isdigit()]:
        ss.pop(k, None)  # los botones se rearman con el nombre nuevo elegido
    ss[prefijo] = nombre
    ss["persona_activa"] = nombre
    ss.pop("otro_error", None)
    ss.pop("otro_nombre_texto", None)


def formulario(fijos: tuple[str, ...], prefijo: str = "pl_quien") -> None:
    """Si se tocó "Otro", pide el nombre. Al guardar queda elegido y como avatar 1 semana."""
    if st.session_state.get(prefijo) != OTRO:
        return
    with st.container(key="otro_formulario", border=True):
        st.markdown("**¿Cómo te llamás?** Tu nombre queda como avatar por 1 semana.")
        st.text_input("Tu nombre", key="otro_nombre_texto", max_chars=MAX_NOMBRE, label_visibility="collapsed",
                      placeholder="Escribí tu nombre")
        if st.session_state.get("otro_error"):
            st.error(st.session_state["otro_error"])
        st.button("✅ Guardar mi nombre", key="otro_guardar", on_click=_guardar, args=(fijos, prefijo), width="stretch")


def pendientes() -> list[dict]:
    return [d for d in activos() if d["vencido"]]


def bandeja() -> None:
    """Para Omar: los temporales vencidos preguntan si siguen (otra semana) o se borran; los demás, solo se listan."""
    lista = activos()
    if not lista:
        return
    st.markdown("#### 👤 Personas temporales (\"Otro\")")
    for d in lista:
        if d["vencido"]:
            st.markdown(f"**{d['nombre']}** · se sumó el {d['desde']:%d/%m} · ya pasó la semana. ¿Sigue o se borra?")
            c1, c2 = st.columns(2)
            if c1.button("✅ Sigue otra semana", key=f"otro_sigue_{d['id']}", width="stretch"):
                registro.anotar_otro(d["nombre"], "sigue", d["id"])
                olvidar()
                st.rerun()
            if c2.button("🗑️ Se borra", key=f"otro_borra_{d['id']}", width="stretch"):
                registro.anotar_otro(d["nombre"], "borrar", d["id"])
                olvidar()
                st.rerun()
        else:
            st.caption(f"{d['nombre']} · se sumó el {d['desde']:%d/%m} · vence el {d['vence']:%d/%m}")
