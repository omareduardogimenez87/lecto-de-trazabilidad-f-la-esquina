"""🧭 Organigrama (Edu, 27/12/2026): el dueño arriba, abajo los gerentes y, tocando cada uno, se van abriendo las áreas y los nombres.

Solo para Omar y Germán ROC. Solo nombre, puesto, área y sucursal (sin otros datos personales).
Datos: pestaña "Organigrama" de la planilla (nombre, puesto, area, sucursal, responde_a); si no existe, organigrama.json (ejemplo).
Se desplega con <details> del navegador: no vuelve a correr la página (sin "cargando"). Letra grande, apto celular de 360 px.
"""
from __future__ import annotations

import html
import json
import time
import unicodedata
from pathlib import Path

PESTANA = "Organigrama"
COLUMNAS = ["nombre", "puesto", "area", "sucursal", "responde_a"]
ARCHIVO = Path(__file__).parent / "organigrama.json"
ARCHIVO_LOCAL = Path(__file__).parent / "lector" / "registros" / "organigrama.csv"
_TTL = 120  # segundos: la planilla se lee a lo sumo cada 2 minutos
_cache: dict = {"t": 0.0, "filas": None, "origen": ""}


def _clave(texto: str) -> str:
    t = unicodedata.normalize("NFD", str(texto or "").strip().lower())
    return " ".join("".join(c for c in t if unicodedata.category(c) != "Mn").split())


def _ejemplo() -> list[dict]:
    try:
        datos = json.loads(ARCHIVO.read_text(encoding="utf-8"))["personas"]
    except Exception:
        return []
    return [{c: str(p.get(c, "") or "") for c in COLUMNAS} for p in datos]


def cargar(refrescar: bool = False) -> tuple[list[dict], str]:
    """(filas, origen): origen = 'planilla' o 'ejemplo'. Con caché corto para no ir a Google en cada toque."""
    if not refrescar and _cache["filas"] is not None and time.time() - _cache["t"] < _TTL:
        return _cache["filas"], _cache["origen"]
    filas, origen = [], "ejemplo"
    try:
        import marcaje

        leidas = [f for f in marcaje._leer_tabla(PESTANA, COLUMNAS, ARCHIVO_LOCAL) if f["nombre"].strip()]
        if leidas:
            filas, origen = leidas, "planilla"
    except Exception:
        pass
    if not filas:
        filas = _ejemplo()
    _cache.update(t=time.time(), filas=filas, origen=origen)
    return filas, origen


def crear_pestana_con_ejemplo() -> bool:
    """Crea la pestaña en la planilla con el ejemplo (solo si todavía no tiene filas). Devuelve si escribió."""
    import marcaje

    if [f for f in marcaje._leer_tabla(PESTANA, COLUMNAS, ARCHIVO_LOCAL) if f["nombre"].strip()]:
        return False
    for fila in _ejemplo():
        marcaje._agregar_fila(PESTANA, COLUMNAS, ARCHIVO_LOCAL, fila)
    _cache["filas"] = None
    return True


def armar(filas: list[dict]) -> dict:
    """Estructura lista para dibujar: raíces, hijos por persona, camino hacia arriba y avisos."""
    avisos: list[str] = []
    por_clave: dict[str, dict] = {}
    for f in filas:
        k = _clave(f["nombre"])
        if not k:
            continue
        if k in por_clave:
            avisos.append(f"El nombre «{f['nombre']}» está repetido: se usa la primera fila.")
            continue
        por_clave[k] = f
    hijos: dict[str, list[str]] = {k: [] for k in por_clave}
    jefe: dict[str, str | None] = {}
    sin_jefe: list[str] = []
    for k, f in por_clave.items():
        j = _clave(f["responde_a"])
        if not j:
            jefe[k] = None
            sin_jefe.append(k)
        elif j == k:
            jefe[k] = None
            avisos.append(f"«{f['nombre']}» figura respondiéndose a sí mismo/a.")
            sin_jefe.append(k)
        elif j not in por_clave:
            jefe[k] = None
            avisos.append(f"«{f['nombre']}» responde a «{f['responde_a']}», que no está en la lista.")
            sin_jefe.append(k)
        else:
            jefe[k] = j
            hijos[j].append(k)
    # Raíces: con jefe vacío. La primera es la cabeza (dueño); el resto queda marcado "sin jefe".
    if len(sin_jefe) > 1:
        for k in sin_jefe[1:]:
            if not _clave(por_clave[k]["responde_a"]):
                avisos.append(f"«{por_clave[k]['nombre']}» no tiene a quién responder (falta completar «responde_a»).")
    # Círculos: lo que no se alcanza desde ninguna raíz.
    vistos: set[str] = set()
    pila = list(sin_jefe)
    while pila:
        k = pila.pop()
        if k in vistos:
            continue
        vistos.add(k)
        pila.extend(hijos[k])
    en_circulo = [k for k in por_clave if k not in vistos]
    if en_circulo:
        nombres = ", ".join(por_clave[k]["nombre"] for k in en_circulo)
        avisos.append(f"Hay un círculo (se responden entre sí): {nombres}.")
    return {"personas": por_clave, "hijos": hijos, "jefe": jefe, "raices": sin_jefe, "circulo": en_circulo, "avisos": avisos}


def camino(est: dict, k: str) -> list[str]:
    """Nombres desde quien responde directo hasta lo más alto (sin repetir, aguanta círculos)."""
    out, visto = [], {k}
    j = est["jefe"].get(k)
    while j and j not in visto:
        out.append(est["personas"][j]["nombre"])
        visto.add(j)
        j = est["jefe"].get(j)
    return out


def _total_debajo(est: dict, k: str, vistos: set | None = None) -> int:
    vistos = vistos or {k}
    n = 0
    for h in est["hijos"][k]:
        if h not in vistos:
            vistos.add(h)
            n += 1 + _total_debajo(est, h, vistos)
    return n


def _nodo(est: dict, k: str, nivel: int, visitados: set) -> str:
    visitados.add(k)
    p = est["personas"][k]
    e = html.escape
    hijos = [h for h in est["hijos"][k] if h not in visitados]
    directos = len(hijos)
    total = _total_debajo(est, k)
    chips = []
    if p["area"]:
        chips.append(f'<span class="org-chip">{e(p["area"])}</span>')
    if p["sucursal"]:
        chips.append(f'<span class="org-chip org-suc">{e(p["sucursal"])}</span>')
    cuenta = f'<span class="org-n">{directos}</span>' if directos else ""
    resumen = (f'<summary class="org-s org-n{min(nivel, 3)}"><span class="org-t"><b>{e(p["nombre"])}</b>'
               f'<span class="org-p">{e(p["puesto"])}</span></span>{"".join(chips)}{cuenta}</summary>')
    ruta = camino(est, k)
    if ruta:
        quien = f'<div class="org-i">⬆️ Responde a <b>{e(ruta[0])}</b>'
        if len(ruta) > 1:
            quien += f'<br>Camino hasta arriba: {" › ".join(e(x) for x in ruta)}'
        quien += "</div>"
    else:
        quien = '<div class="org-i">🔝 Está arriba de todo en esta rama</div>'
    if directos:
        abajo = f'<div class="org-i">⬇️ Le responden {directos}' + (f" (en total {total} personas debajo)" if total != directos else "") + "</div>"
    else:
        abajo = '<div class="org-i">Nadie le responde directamente</div>'
    cuerpo = "".join(_nodo(est, h, nivel + 1, visitados) for h in hijos)
    return f'<details class="org-d">{resumen}<div class="org-c">{quien}{abajo}{cuerpo}</div></details>'


ESTILO = """<style>
.org { margin: 4px 0 10px; font-size: 1.05rem; }
.org details { margin: 6px 0; }
.org .org-s { list-style: none; cursor: pointer; display: flex; flex-wrap: wrap; align-items: center; gap: 6px 8px;
  padding: 12px 14px; min-height: 48px; border-radius: 14px; border: 2px solid #c9c3d9; background: #fff; color: #222; line-height: 1.25; }
.org .org-s::-webkit-details-marker { display: none; }
.org .org-s::before { content: "▸"; font-size: 1.1rem; color: #5b4a99; transition: transform .15s; }
.org details[open] > .org-s::before { transform: rotate(90deg); }
.org .org-t { flex: 1 1 150px; display: flex; flex-direction: column; min-width: 0; }
.org .org-t b { font-size: 1.08rem; }
.org .org-p { font-size: .98rem; color: #4a4a4a; }
.org .org-chip { font-size: .92rem; font-weight: 700; background: #e7f0ff; color: #1d3f7a; border-radius: 999px; padding: 3px 10px; }
.org .org-suc { background: #e6f6ec; color: #1e6b3c; }
.org .org-n { font-size: .95rem; font-weight: 800; background: #5b4a99; color: #fff; border-radius: 999px; min-width: 26px; text-align: center; padding: 2px 8px; }
.org .org-n0 { background: #fff3c4; border-color: #e0b100; }
.org .org-n1 { background: #ffe9d6; border-color: #e0773c; }
.org .org-n2 { background: #e4f5f7; border-color: #1e9aa8; }
.org .org-n3 { background: #fff; }
.org .org-c { margin: 4px 0 2px 10px; padding-left: 10px; border-left: 4px solid #d7d1ea; }
.org .org-i { font-size: 1rem; color: #333; background: #f6f4fb; border-radius: 10px; padding: 8px 10px; margin: 4px 0; }
.org .org-aviso { background: #fff3cd; border: 2px solid #e0b100; border-radius: 12px; padding: 10px 12px; margin: 8px 0; font-size: 1rem; color: #5a4300; }
</style>"""


def html_arbol(filas: list[dict]) -> tuple[str, list[str]]:
    est = armar(filas)
    visitados: set[str] = set()
    cuerpo = "".join(_nodo(est, r, 0, visitados) for r in est["raices"][:1])
    otros = est["raices"][1:]
    if otros:
        cuerpo += '<div class="org-aviso">⚠️ Sin jefe asignado (revisá la columna «responde_a»):</div>'
        cuerpo += "".join(_nodo(est, r, 1, visitados) for r in otros)
    if est["circulo"]:
        cuerpo += '<div class="org-aviso">⚠️ En círculo (revisá «responde_a»):</div>'
        for k in est["circulo"]:
            p = est["personas"][k]
            cuerpo += f'<div class="org-i"><b>{html.escape(p["nombre"])}</b> · {html.escape(p["puesto"])} → responde a {html.escape(p["responde_a"])}</div>'
    return f'{ESTILO}<div class="org">{cuerpo}</div>', est["avisos"]


def mostrar(puede_editar: bool = False) -> None:
    import streamlit as st

    filas, origen = cargar()
    cuerpo, avisos = html_arbol(filas)
    if origen == "ejemplo":
        st.info("Esto es un ejemplo: todavía no hay datos reales cargados.")
    with st.expander("❓ Cómo se usa y cómo se edita", expanded=False):
        st.markdown(
            "**Tocá una persona** para ver a quién responde, el camino hasta arriba y quiénes le responden. "
            "El número violeta es cuántos le responden directo.\n\n"
            "**Para cambiar la estructura:** pestaña **Organigrama** de la planilla, una fila por persona, con las columnas "
            "`nombre`, `puesto`, `area`, `sucursal`, `responde_a`. En `responde_a` va el nombre exacto de su jefe/a; "
            "el dueño lo deja vacío. Solo nombre y puesto, sin otros datos. Los cambios se ven en unos 2 minutos.")
        if puede_editar and origen == "ejemplo":
            if st.button("📄 Crear la pestaña «Organigrama» con este ejemplo", key="org_crear"):
                st.success("Pestaña creada. Ya podés editarla en la planilla." if crear_pestana_con_ejemplo()
                           else "La pestaña ya tiene datos.")
    for a in avisos:
        st.warning(a)
    st.markdown(cuerpo, unsafe_allow_html=True)
