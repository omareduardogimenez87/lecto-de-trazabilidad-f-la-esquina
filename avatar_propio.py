"""✏️ Cada uno puede cambiar su dibujo (pedido de Edu, 2/12/2026), hasta 2 veces por día.

Se elige de una galería de dibujos listos (parecidos al suyo, más algunos emojis) o se arma uno con
piel, pelo, peinado, anteojos y barba. La ropa y el detalle del sector no cambian. Lo elegido se guarda en
la planilla de Google (hoja "Avatares"), así se ve igual en todos los celulares y en la PC.
"""

from __future__ import annotations

import base64
import importlib.util
from pathlib import Path

import streamlit as st

from lector import registro

CARPETA = Path(__file__).parent
_spec = importlib.util.spec_from_file_location("generar_avatares", CARPETA / "imagenes" / "avatares" / "generar.py")
generar = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(generar)

PIELES = {"clara": "Clara", "media_clara": "Trigueña clara", "media": "Trigueña", "morena": "Morena"}
PELOS = {"rubio": "Rubio", "castano_claro": "Castaño claro", "castano": "Castaño", "negro": "Negro",
         "colorado": "Colorado", "canoso": "Canoso"}
PEINADOS = {"largo": "Largo", "corto": "Corto", "colita": "Con colita", "varon": "Corto de varón"}
BARBAS = {"no": "Sin barba", "poca": "Poquita", "si": "Con barba"}
EMOJIS = ["😀", "😎", "🤓", "🥳", "😺", "🦁", "🐼", "🦊", "🌻", "⭐", "💊", "🩺"]
SECTOR_POR_DEFECTO = {"Farmacéuticas y ROC": "Farmacéuticas"}


def _base(nombre: str, u: dict) -> dict:
    """Cómo es hoy el dibujo de la persona (de generar.py), o uno parecido si tiene emoji o un dibujo hecho a mano."""
    archivo = Path(u.get("dibujo", "")).stem
    if archivo in generar.PERSONAS:
        sector, piel, pelo, peinado, anteojos, barba, ropa, detalle = generar.PERSONAS[archivo]
    else:
        sector = u.get("sector") or "Ventas"
        sector = SECTOR_POR_DEFECTO.get(sector, sector)
        if sector not in generar.SECTOR:
            sector = "Ventas"
        piel, pelo, peinado, anteojos, barba, ropa, detalle = "clara", "castano", "varon", False, False, None, None
    return {"sector": sector, "piel": piel, "pelo": pelo, "peinado": peinado, "anteojos": bool(anteojos),
            "barba": {True: "si", False: "no"}.get(barba, barba or "no"), "ropa": ropa, "detalle": detalle}


def svg(receta: dict) -> str:
    barba = {"si": True, "no": False}.get(receta.get("barba"), receta.get("barba"))
    return generar.avatar(receta["sector"], receta["piel"], receta["pelo"], receta["peinado"],
                          bool(receta.get("anteojos")), barba, receta.get("ropa"), receta.get("detalle"))


def en_base64(receta: dict) -> str:
    return base64.b64encode(svg(receta).encode("utf-8")).decode()


def galeria(nombre: str, u: dict) -> list[dict]:
    """Unos dibujos listos parecidos al de la persona (cambia pelo, peinado, anteojos y barba)."""
    b = _base(nombre, u)
    varon = b["peinado"] == "varon"
    cambios = [{"anteojos": not b["anteojos"]}]
    cambios += [{"pelo": p} for p in PELOS if p != b["pelo"]]
    cambios += [{"peinado": p} for p in (["varon", "corto"] if varon else ["largo", "corto", "colita"]) if p != b["peinado"]]
    if varon:
        cambios += [{"barba": x} for x in BARBAS if x != b["barba"]]
    else:
        cambios += [{"pelo": "negro", "peinado": "colita"}, {"pelo": "rubio", "peinado": "corto", "anteojos": True}]
    vistos, salida = set(), []
    for c in cambios:
        r = {**b, **c}
        clave = tuple(sorted((k, str(v)) for k, v in r.items()))
        if clave not in vistos:
            vistos.add(clave)
            salida.append(r)
    return salida[:9]


@st.cache_data(ttl=60, show_spinner=False)
def _elegidos_cache() -> dict[str, dict]:
    try:
        return registro.avatares_elegidos()
    except Exception:  # sin planilla o sin conexión: quedan los dibujos de siempre
        return {}


def elegidos() -> dict[str, dict]:
    return _elegidos_cache()


def con_propios(usuarios: dict[str, dict]) -> dict[str, dict]:
    """Los usuarios con el dibujo (o emoji) y el apodo que eligió cada uno. El nombre no cambia nunca."""
    propios = elegidos()
    if not propios:
        return usuarios
    salida = {}
    for n, u in usuarios.items():
        r = propios.get(n)
        if not r:
            salida[n] = u
            continue
        u = dict(u)
        if r.get("emoji"):
            u.pop("dibujo", None)
            u["avatar"] = r["emoji"]
        elif r.get("sector"):
            try:
                u["svg_propio"] = en_base64(r)
            except (KeyError, TypeError):
                pass
        if r.get("apodo"):
            u["apodo"] = r["apodo"]
        salida[n] = u
    return salida


def guardar(nombre: str, receta: dict) -> bool:
    apodo = (elegidos().get(nombre) or {}).get("apodo")
    if apodo and "apodo" not in receta:
        receta = {**receta, "apodo": apodo}
    ok = registro.guardar_avatar(nombre, receta)
    _elegidos_cache.clear()
    return ok


def _miniatura(receta: dict) -> str:
    return f'<img src="data:image/svg+xml;base64,{en_base64(receta)}" style="width:3.2rem;height:3.2rem">'


def editor(nombre: str, u: dict, donde: str = "", etiqueta: str = "✏️") -> None:
    """El lapicito ✏️ al lado de "Sos …" (pedido de Edu, 2/12/2026). 4/12/2026: abre una ventana (antes era un
    menú que en el celular quedaba cortado abajo y no se podía llegar a "Mi apodo" ni a "Armar el mío")."""
    if aviso := st.session_state.pop("_avatar_guardado", None):
        st.toast(aviso)
    st.session_state.pop("_avatar_cerrar", None)  # la ventana ya se cerró: que no se cierre sola la próxima vez
    # Sin "help": en el celular el primer toque abría el cartelito de ayuda en vez del botón.
    if st.button(etiqueta, key=f"lapiz_pop_{nombre}{donde}"):
        _ventana(nombre, u, donde)


@st.dialog("✏️ Mi dibujo y apodo")
def _ventana(nombre: str, u: dict, donde: str = "") -> None:
    if st.session_state.pop("_avatar_cerrar", False):
        st.rerun()  # ya se guardó: se cierra la ventana y se ve el dibujo nuevo
    try:
        hechos = registro.cambios_de_hoy(nombre)
    except Exception:
        hechos = 0
    quedan = registro.CAMBIOS_POR_DIA - hechos
    if True:
        # En el celular, los 3 dibujos de cada fila quedan uno al lado del otro (si no, la lista sería larguísima).
        st.markdown("<style>[role='dialog'] [data-testid='stHorizontalBlock'] { flex-wrap: nowrap !important; gap: .4rem; }"
                    "[role='dialog'] [data-testid='stColumn'] { min-width: 0 !important; width: 33% !important;"
                    " flex: 1 1 0 !important; text-align: center; }</style>", unsafe_allow_html=True)
        if quedan <= 0:
            st.info(f"Ya cambiaste tu dibujo {registro.CAMBIOS_POR_DIA} veces hoy. Mañana podés de nuevo. 🙂")
            return
        st.caption(f"Podés cambiarlo {quedan} vez más hoy." if quedan == 1 else f"Podés cambiarlo {quedan} veces hoy.")
        st.markdown("**Elegí uno**")
        opciones = galeria(nombre, u)
        for fila in range(0, len(opciones), 3):
            cols = st.columns(3)
            for c, r in zip(cols, opciones[fila:fila + 3]):
                c.markdown(_miniatura(r), unsafe_allow_html=True)
                c.button("Este", key=f"av_g_{nombre}{donde}_{fila}_{opciones.index(r)}", on_click=_elegir,
                         args=(nombre, r), use_container_width=True)
        emoji = st.pills("O un emoji", EMOJIS, key=f"av_emoji_{nombre}{donde}")
        if emoji:
            st.button(f"Usar {emoji}", key=f"av_usar_emoji_{nombre}{donde}", on_click=_elegir, args=(nombre, {"emoji": emoji}))
        with st.expander("🏷️ Mi apodo"):
            from textos_ayuda import ayuda_oculta as ayuda
            ayuda("Sale en los carteles y arriba, al lado de tu nombre. Tu nombre no cambia.")
            st.text_input("Apodo", (elegidos().get(nombre) or {}).get("apodo", ""), max_chars=15,
                                  key=f"av_apodo_{nombre}{donde}", placeholder="Ej. Yesi, Silvita, Omarcito")
            st.button("💾 Guardar apodo", key=f"av_guardar_apodo_{nombre}{donde}", on_click=_poner_apodo, args=(nombre, donde))
        with st.expander("🎨 Armar el mío"):
            b = _base(nombre, u)
            actual = elegidos().get(nombre) or {}
            if actual.get("sector"):
                b.update({k: actual[k] for k in ("piel", "pelo", "peinado", "anteojos", "barba") if k in actual})
            r = dict(b)
            r["piel"] = st.selectbox("Piel", list(PIELES), list(PIELES).index(b["piel"]), format_func=PIELES.get,
                                     key=f"av_piel_{nombre}{donde}")
            r["pelo"] = st.selectbox("Pelo", list(PELOS), list(PELOS).index(b["pelo"]), format_func=PELOS.get,
                                     key=f"av_pelo_{nombre}{donde}")
            r["peinado"] = st.selectbox("Peinado", list(PEINADOS), list(PEINADOS).index(b["peinado"]),
                                        format_func=PEINADOS.get, key=f"av_peinado_{nombre}{donde}")
            r["barba"] = st.selectbox("Barba", list(BARBAS), list(BARBAS).index(b["barba"]), format_func=BARBAS.get,
                                      key=f"av_barba_{nombre}{donde}")
            r["anteojos"] = st.toggle("Anteojos", b["anteojos"], key=f"av_anteojos_{nombre}{donde}")
            st.markdown(_miniatura(r).replace("3.2rem", "5rem"), unsafe_allow_html=True)
            st.button("💾 Guardar mi dibujo", key=f"av_guardar_{nombre}{donde}", type="primary", on_click=_elegir,
                      args=(nombre, r))


def _elegir(nombre: str, receta: dict) -> None:
    try:
        ok = guardar(nombre, receta)
    except Exception:  # sin conexión con la planilla
        ok = False
    st.session_state["_avatar_guardado"] = ("¡Listo! Ya tenés tu dibujo nuevo. 🎉" if ok
                                            else "No se pudo guardar el dibujo. Probá de nuevo en un rato.")
    st.session_state["_avatar_cerrar"] = True


def _poner_apodo(nombre: str, donde: str = "") -> None:
    """El apodo se guarda junto con el dibujo que ya tiene (cuenta como uno de los cambios del día)."""
    apodo = st.session_state.get(f"av_apodo_{nombre}{donde}", "")
    actual = {k: v for k, v in (elegidos().get(nombre) or {}).items() if k != "apodo"}
    limpio = " ".join(str(apodo or "").replace('"', "").replace("\\", "").replace("`", "").split())[:15]
    try:
        ok = registro.guardar_avatar(nombre, {**actual, "apodo": limpio})
    except Exception:  # sin conexión con la planilla
        ok = False
    _elegidos_cache.clear()
    st.session_state["_avatar_guardado"] = ((f"¡Listo! Ahora te decimos {limpio}. 🎉" if limpio else "Listo, sin apodo.")
                                            if ok else "No se pudo guardar el apodo. Probá de nuevo en un rato.")
    st.session_state["_avatar_cerrar"] = True


def apodo(nombre: str) -> str:
    return (elegidos().get(nombre) or {}).get("apodo", "")


def como_te_decimos(nombre: str) -> str:
    """El apodo si tiene, si no el nombre (para los carteles)."""
    return apodo(nombre) or nombre
