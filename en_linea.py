"""🟢 En línea: quién está usando la app en este momento (pedido de Edu, 5/12/2026).

Cada pestaña abierta avisa "sigo acá" cada LATIDO segundos. La lista vive en la memoria del servidor
(st.cache_resource), compartida por todos los que usan la app; no va a la planilla ni se guarda.
"En línea" = avisó en los últimos VENTANA segundos. Si alguien cierra la app o bloquea el celular, deja
de avisar y a los ~2 minutos sale de la lista. Si nadie más está, se ve solo quien la está usando.
"""

from __future__ import annotations

import html
import threading
import time
import uuid

import streamlit as st

LATIDO = 30      # cada cuántos segundos avisa cada pestaña (y se actualiza la fila)
VENTANA = 120    # cuántos segundos sin avisar hasta que deja de figurar en línea
_CLAVE = "en_linea_id"


@st.cache_resource
def _tablero() -> dict:
    """{id de pestaña: {"persona", "perfil", "visto"}}: uno solo para todo el servidor."""
    return {"sesiones": {}, "candado": threading.Lock(), "entradas": {}}


def _mi_id() -> str:
    if _CLAVE not in st.session_state:
        st.session_state[_CLAVE] = uuid.uuid4().hex
    return st.session_state[_CLAVE]


def latir(persona: str | None, perfil: str | None, ahora: float | None = None) -> None:
    t = _tablero()
    ahora = ahora or time.time()
    with t["candado"]:
        t["sesiones"][_mi_id()] = {"persona": persona or "", "perfil": perfil or "", "visto": ahora}
        # 👥 Quién entró hoy (Edu, 7/12/2026): primera y última vez que se lo vio, por día. En memoria: se borra si
        # se reinicia la app.
        dia = _dia(ahora)
        entradas = t.setdefault("entradas", {})
        for viejo in [d for d in entradas if d != dia]:
            del entradas[viejo]
        clave = persona or f"perfil:{perfil or ''}"
        e = entradas.setdefault(dia, {}).setdefault(clave, {"persona": persona or "", "perfil": perfil or "",
                                                              "primera": ahora, "ultima": ahora})
        e["ultima"] = ahora


def _dia(segundos: float) -> str:
    """El día en Argentina (el servidor de la nube tiene la hora de otro país)."""
    from datetime import datetime

    from lector.registro import ZONA

    return datetime.fromtimestamp(segundos, ZONA).strftime("%Y-%m-%d")


def hora(segundos: float) -> str:
    from datetime import datetime

    from lector.registro import ZONA

    return datetime.fromtimestamp(segundos, ZONA).strftime("%H:%M")


def entradas_de_hoy(ahora: float | None = None) -> list[dict]:
    """Quién usó la app hoy: [{"persona", "perfil", "primera", "ultima"}], por hora de entrada."""
    ahora = ahora or time.time()
    dia = _dia(ahora)
    t = _tablero()
    with t["candado"]:
        hoy = list((t.get("entradas") or {}).get(dia, {}).values())
    return sorted((dict(e) for e in hoy), key=lambda e: e["primera"])


def salir() -> None:
    """Al tocar Salir: deja de figurar enseguida."""
    t = _tablero()
    with t["candado"]:
        t["sesiones"].pop(st.session_state.get(_CLAVE), None)


def conectados(ahora: float | None = None) -> list[dict]:
    """Quiénes están en línea, sin repetir (la misma persona en dos celulares cuenta una vez).
    Primero yo, después el resto por nombre."""
    ahora = ahora or time.time()
    t = _tablero()
    yo = st.session_state.get(_CLAVE)
    gente: dict[str, dict] = {}
    with t["candado"]:
        for sid, s in list(t["sesiones"].items()):
            if ahora - s["visto"] > VENTANA:
                del t["sesiones"][sid]  # se fue: se limpia
                continue
            clave = s["persona"] or f"perfil:{s['perfil']}"
            g = gente.setdefault(clave, {**s, "yo": False})
            g["yo"] = g["yo"] or sid == yo
            g["visto"] = max(g["visto"], s["visto"])
    return sorted(gente.values(), key=lambda g: (not g["yo"], (g["persona"] or g["perfil"]).lower()))


def _cara(g: dict, usuarios: dict, alto: str) -> str:
    """El dibujo de la persona (o el ícono del perfil si todavía no eligió quién es)."""
    import avatar_propio
    import perfiles
    import quien_sos

    if g["persona"]:
        n = quien_sos.usuario_de(g["persona"], usuarios)
        dibujo = quien_sos._dibujos({n: usuarios[n]}).get(n) if n else None
        if dibujo:
            return (f'<img src="data:image/svg+xml;base64,{dibujo}" alt="" '
                    f'style="height:{alto}; width:{alto}; border-radius:50%; background:#fff">')
        emoji = usuarios.get(n, {}).get("avatar") if n else None
        if emoji:
            return f'<span class="el-emoji" style="font-size:calc({alto} * .7)">{emoji}</span>'
    return f'<span class="el-emoji" style="font-size:calc({alto} * .7)">{perfiles.icono(g["perfil"])}</span>'


def _nombre(g: dict, usuarios: dict) -> str:
    import avatar_propio
    import quien_sos

    if g["persona"]:
        n = quien_sos.usuario_de(g["persona"], usuarios)
        if n:
            return usuarios[n].get("boton", n)  # Edu, 20/12/2026: sin diminutivos
        return g["persona"]
    return f"{g['perfil']} (sin elegir)"


def _hace(visto: float, ahora: float) -> str:
    seg = int(ahora - visto)
    return "ahora" if seg < 45 else f"hace {max(1, round(seg / 60))} min"


CSS = """<style>
.st-key-en_linea { gap: .6rem !important; align-items: flex-start; }
.el-fila { display: flex; align-items: center; flex-wrap: wrap; gap: .35rem .2rem; }
.el-cara { position: relative; display: inline-flex; flex-direction: column; align-items: center;
  font-size:1rem; color: #33691E; line-height: 1.3; width: 4.6rem; text-align: center; }
.el-cara .el-foto { position: relative; width: 2.6rem; height: 2.6rem; border-radius: 50%;
  border: 2px solid #43A047; background: #fff; display: flex; align-items: center; justify-content: center; }
.el-cara .el-foto::after { content: ""; position: absolute; right: -1px; bottom: -1px; width: .7rem; height: .7rem;
  border-radius: 50%; background: #22C55E; border: 2px solid #fff; }
.el-cara.el-yo .el-foto { border-color: #7E57C2; }
.el-cara span.el-n { margin-top: .15rem; padding-bottom: .15rem; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; width: 100%; }
.el-pastilla { display: inline-flex; align-items: center; gap: .35rem; padding: .25rem .75rem .25rem .6rem;
  border-radius: 2rem; background: #E8F5E9; border: 2px solid #43A047; font-weight: 800; color: #1B5E20; }
.el-punto { width: .7rem; height: .7rem; border-radius: 50%; background: #22C55E; box-shadow: 0 0 0 0 #22C55E99;
  animation: el-late 2s infinite; }
@keyframes el-late { 0% { box-shadow: 0 0 0 0 #22C55E99; } 70% { box-shadow: 0 0 0 .45rem #22C55E00; }
  100% { box-shadow: 0 0 0 0 #22C55E00; } }
.el-lista { display: flex; align-items: center; gap: .6rem; padding: .3rem 0; }
.el-lista small { color: #6b7280; }
</style>"""


def fila_html(gente: list[dict], usuarios: dict) -> str:
    # Solo yo en línea: nada más que la pastilla, sin mi cara repetida (Edu, 18/12/2026: pantalla de inicio más limpia).
    caras = "" if len(gente) < 2 else "".join(
        f'<span class="el-cara{" el-yo" if g["yo"] else ""}"><span class="el-foto">{_cara(g, usuarios, "2.3rem")}</span>'
        f'<span class="el-n">{html.escape("Vos" if g["yo"] else _nombre(g, usuarios))}</span></span>'
        for g in gente)
    return (f'<div class="el-fila"><span class="el-pastilla"><span class="el-punto"></span>En línea · {len(gente)}'
            f'</span>{caras}</div>')


@st.fragment(run_every=LATIDO)
def mostrar(persona: str | None, perfil: str | None) -> None:
    """La fila "🟢 En línea" con los dibujos de quienes están usando la app. Se actualiza sola."""
    import avatar_propio
    import quien_sos

    # La persona elegida puede cambiar sin recargar (Cambiar de usuario): se lee cada vez.
    persona = st.session_state.get(quien_sos.ACTIVA) or persona
    latir(persona, perfil)
    usuarios = avatar_propio.con_propios(quien_sos.cargar_usuarios())
    gente = conectados()
    ahora = time.time()
    with st.container(key="en_linea"):
        st.markdown(CSS + fila_html(gente, usuarios), unsafe_allow_html=True)
        if len(gente) < 2:  # solo vos: no hay a quién ver
            return
        with st.popover("👀 Ver quiénes"):
            for g in gente:
                quien = "Vos" if g["yo"] else _nombre(g, usuarios)
                st.markdown(f'<div class="el-lista">{_cara(g, usuarios, "2rem")}<b>{html.escape(quien)}</b>'
                            f'<small>{html.escape(g["perfil"])} · {_hace(g["visto"], ahora)}</small></div>',
                            unsafe_allow_html=True)

