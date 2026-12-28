"""🧭 Organigrama (Edu, 27/12/2026): el dueño arriba, abajo los gerentes y, tocando cada uno, se van abriendo las áreas y los nombres.

Solo para Omar y Germán ROC. Solo nombre, puesto, área y sucursal (sin otros datos personales).
Datos: pestaña "Organigrama" de la planilla (nombre, puesto, area, sucursal, responde_a, y ingreso opcional); si no existe, organigrama.json (ejemplo).
Se desplega con <details> del navegador: no vuelve a correr la página (sin "cargando"). Letra grande, apto celular de 360 px.
"""
from __future__ import annotations

import html
import json
import time
import unicodedata
from pathlib import Path

PESTANA = "Organigrama"
COLUMNAS = ["nombre", "puesto", "area", "sucursal", "responde_a", "ingreso", "a_confirmar", "dia_a_dia", "tambien_responde_a", "rol", "sector"]  # sector = agrupador visual (Mostrador, Caja...), NO es un jefe; rol = función especial ("Dirección Técnica Mitre"; "-" = sin rol, aunque la base tenga uno); dia_a_dia = con quién trabaja en la sucursal si no le responde; ingreso (AAAA-MM-DD) opcional; a_confirmar = "si"
NUEVAS_DE_LA_BASE: set[str] = set()  # se completa al cargar (_nuevas_de_la_base)
FALTA = "❓"  # lo que falta completar se escribe así en la planilla
ARCHIVO = Path(__file__).parent / "organigrama.json"  # base real (con ❓ donde falta)
ARCHIVO_EJEMPLO = Path(__file__).parent / "organigrama_ejemplo.json"  # solo para pruebas y capturas
ARCHIVO_LOCAL = Path(__file__).parent / "lector" / "registros" / "organigrama.csv"
_TTL = 120  # segundos: la planilla se lee a lo sumo cada 2 minutos
_cache: dict = {"t": 0.0, "filas": None, "origen": ""}


def _clave(texto: str) -> str:
    t = unicodedata.normalize("NFD", str(texto or "").strip().lower())
    return " ".join("".join(c for c in t if unicodedata.category(c) != "Mn").split())


def _ejemplo(archivo: Path | None = None) -> list[dict]:
    try:
        datos = json.loads((archivo or ARCHIVO_EJEMPLO).read_text(encoding="utf-8"))["personas"]
    except Exception:
        return []
    return [{c: str(p.get(c, "") or "") for c in COLUMNAS} for p in datos]


def _base() -> list[dict]:
    return _ejemplo(ARCHIVO)


def _nuevas_de_la_base() -> None:
    """Las áreas sin responsable (la tarjeta «Otras áreas ❓» y sus hijas) se suman solas a una pestaña ya existente si no están."""
    for b in _base():
        if _clave(b["nombre"]) == _clave("Otras áreas ❓") or _clave(b["responde_a"]) == _clave("Otras áreas ❓"):
            NUEVAS_DE_LA_BASE.add(_clave(b["nombre"]))


ORDEN_SECTORES = ["Farmacia", "Mostrador", "Caja", "Perfumería", "Reposición", "Mantenimiento"]


_nuevas_de_la_base()


def cargar(refrescar: bool = False) -> tuple[list[dict], str]:
    """(filas, origen): origen = 'planilla' o 'ejemplo'. Con caché corto para no ir a Google en cada toque."""
    if not refrescar and _cache["filas"] is not None and time.time() - _cache["t"] < _TTL:
        return _cache["filas"], _cache["origen"]
    filas, origen = [], "base"
    try:
        import marcaje

        leidas = [f for f in marcaje._leer_tabla(PESTANA, COLUMNAS, ARCHIVO_LOCAL) if f["nombre"].strip()]
        if leidas:
            filas, origen = leidas, "planilla"
            # lo nuevo de la base (por ejemplo un rol) se ve igual, sin pisar lo que Omar completó: solo rellena huecos
            base = {_clave(b["nombre"]): b for b in _base()}
            for f in filas:
                for c in ("rol", "sector"):
                    if not f.get(c, "").strip() and base.get(_clave(f["nombre"]), {}).get(c):
                        f[c] = base[_clave(f["nombre"])][c]
            # áreas sin responsable: se suman solo si la pestaña no tiene esa ÁREA (así no se duplican si Omar ya les puso nombre)
            areas = {_clave(f["area"]): f["nombre"] for f in filas}
            for k, b in base.items():
                if k in NUEVAS_DE_LA_BASE and _clave(b["area"]) not in areas:
                    nueva = dict(b)
                    if _clave(b["responde_a"]) == _clave("Otras áreas ❓"):
                        nueva["responde_a"] = areas.get(_clave("Otras áreas"), b["responde_a"])
                    filas.append(nueva)
                    areas[_clave(b["area"])] = nueva["nombre"]
    except Exception:
        pass
    if not filas:
        filas = _base()
    _cache.update(t=time.time(), filas=filas, origen=origen)
    return filas, origen


def crear_pestana_con_ejemplo() -> bool:
    """Crea la pestaña en la planilla con la base (solo si todavía no tiene filas). Devuelve si escribió."""
    import marcaje

    if [f for f in marcaje._leer_tabla(PESTANA, COLUMNAS, ARCHIVO_LOCAL) if f["nombre"].strip()]:
        return False
    for fila in _base():
        marcaje._agregar_fila(PESTANA, COLUMNAS, ARCHIVO_LOCAL, fila)
    _cache["filas"] = None
    return True


def escribir(filas: list[dict]) -> None:
    """Guarda TODA la tabla en la pestaña Organigrama (la crea si falta) con una sola escritura."""
    import csv

    import marcaje

    lugar = marcaje._lugar(PESTANA, COLUMNAS, ARCHIVO_LOCAL, crear=True)
    if isinstance(lugar, Path):
        lugar.parent.mkdir(parents=True, exist_ok=True)
        with open(lugar, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=COLUMNAS, delimiter=";")
            w.writeheader()
            w.writerows({c: fila.get(c, "") for c in COLUMNAS} for fila in filas)
    else:
        lugar.clear()
        lugar.update([COLUMNAS] + [[fila.get(c, "") for c in COLUMNAS] for fila in filas], "A1", value_input_option="RAW")
    _cache["filas"] = None


CAMPOS_EDITABLES = ("nombre", "puesto", "area", "sucursal", "ingreso", "dia_a_dia", "responde_a", "tambien_responde_a", "rol", "sector")


def aplicar_cambio(filas: list[dict], original: str, cambios: dict) -> list[dict]:
    """Devuelve las filas con la persona `original` cambiada. Nombre, puesto y área en blanco no se tocan (siguen con ❓ si faltaban);
    sucursal e ingreso en blanco quedan vacíos. Si cambia el nombre, a quienes le respondían se les actualiza responde_a."""
    clave = _clave(original)
    nuevas = [dict(f) for f in filas]
    fila = next((f for f in nuevas if _clave(f["nombre"]) == clave), None)
    if fila is None:
        return nuevas
    viejo = fila["nombre"]
    for c in CAMPOS_EDITABLES:
        if c not in cambios:
            continue
        v = " ".join(str(cambios[c] or "").split())[:80]
        if c == "rol" and not v:
            # en blanco = sin rol; si la base trae uno para esta persona se guarda "-" para que no vuelva solo
            v = "-" if any(_clave(b["nombre"]) == _clave(fila["nombre"]) and b.get("rol") for b in _base()) else ""
        if c in ("nombre", "puesto", "area", "responde_a") and not v:
            continue
        fila[c] = v
    if cambios.get("confirmado"):
        fila["a_confirmar"] = ""
    if fila["nombre"] != viejo:
        for f in nuevas:
            if _clave(f["responde_a"]) == clave:
                f["responde_a"] = fila["nombre"]
            if _clave(f.get("tambien_responde_a", "")) == clave:
                f["tambien_responde_a"] = fila["nombre"]
    return nuevas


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
    # Segundo jefe (opcional): la persona se ve también debajo de él, pero sigue siendo UNA sola (no se duplica en la lista).
    jefe2: dict[str, str | None] = {k: None for k in por_clave}
    extra: dict[str, list[str]] = {k: [] for k in por_clave}
    for k, f in por_clave.items():
        j2 = _clave(f.get("tambien_responde_a", ""))
        if not j2 or j2 == k or j2 == jefe[k]:
            continue
        if j2 not in por_clave:
            avisos.append(f"«{f['nombre']}» también responde a «{f['tambien_responde_a']}», que no está en la lista.")
            continue
        jefe2[k] = j2
        extra[j2].append(k)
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
    return {"personas": por_clave, "hijos": hijos, "jefe": jefe, "jefe2": jefe2, "extra": extra, "raices": sin_jefe, "circulo": en_circulo, "avisos": avisos}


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
    extras = est["extra"][k]
    directos = len(hijos) + len(extras)
    total = _total_debajo(est, k)
    chips = []
    if p["area"]:
        chips.append(f'<span class="org-chip">{e(p["area"])}</span>')
    if str(p.get("sector", "")).strip():
        chips.append(f'<span class="org-chip org-suc">{e(p["sector"].strip())}</span>')
    if p["sucursal"]:
        chips.append(f'<span class="org-chip org-suc">{e(p["sucursal"])}</span>')
    cuenta = f'<span class="org-n">{directos}</span>' if directos else ""
    resumen = (f'<summary class="org-s org-n{min(nivel, 3)}"><span class="org-t"><b>{e(p["nombre"])}</b>'
               f'<span class="org-p">{e(p["puesto"])}</span></span>{"".join(chips)}{cuenta}</summary>')
    ruta = camino(est, k)
    if ruta:
        otro = est["jefe2"].get(k)
        y = f' y <b>{e(est["personas"][otro]["nombre"])}</b>' if otro else ""
        quien = f'<div class="org-i">⬆️ Responde a <b>{e(ruta[0])}</b>{y}'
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
    cuerpo += "".join(f'<div class="org-i">↪ <b>{e(est["personas"][x]["nombre"])}</b> (también le responde)</div>' for x in extras)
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


import datetime as dt
import base64


def antiguedad(ingreso: str, hoy: dt.date | None = None) -> str:
    """'3 años', '8 meses' o 'Nuevo' desde la fecha de ingreso AAAA-MM-DD (o DD/MM/AAAA). Vacío si no hay fecha válida."""
    texto = str(ingreso or "").strip()
    f = None
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            f = dt.datetime.strptime(texto[:10], fmt).date()
            break
        except ValueError:
            pass
    if f is None:
        return ""
    hoy = hoy or dt.date.today()
    meses = (hoy.year - f.year) * 12 + hoy.month - f.month - (1 if hoy.day < f.day else 0)
    if meses < 0:
        return ""
    if meses < 1:
        return "Nuevo"
    if meses < 12:
        return f"{meses} mes" + ("es" if meses > 1 else "")
    a = meses // 12
    return f"{a} año" + ("s" if a > 1 else "")


def _avatar(nombre: str) -> str:
    """Dibujo de la app para esa persona (base64 SVG) o vacío: entonces se ve un círculo con las iniciales."""
    try:
        import quien_sos

        usuarios = quien_sos.cargar_usuarios()
        n = quien_sos.usuario_de(nombre, usuarios)
        return (quien_sos._dibujos({n: usuarios[n]}).get(n) or "") if n else ""
    except Exception:
        return ""


YO = {"Omar": "Omar Giménez", "Germán": "Germán Ibarra"}  # quién es cada perfil en el organigrama (para "Mi lugar")


def datos_tarjetas(filas: list[dict], yo: str = "", hoy: dt.date | None = None, editor: bool = False) -> dict:
    """Todo lo que necesita la vista de tarjetas, listo para pasar al navegador (solo nombre, puesto, área, sucursal, antigüedad)."""
    est = armar(filas)
    raices = est["raices"]
    ids = {k: i for i, k in enumerate(est["personas"])}
    nodos = []
    for k, p in est["personas"].items():
        if k in est["circulo"]:
            continue
        j = est["jefe"].get(k)
        j2 = est["jefe2"].get(k)
        nodos.append({"id": ids[k], "nombre": p["nombre"], "puesto": p["puesto"], "area": p["area"], "sucursal": p["sucursal"],
                      "antig": antiguedad(p.get("ingreso", ""), hoy), "jefe": ids[j] if j else None, "jefe2": ids[j2] if j2 else None, "av": _avatar(p["nombre"]),
                      # lo que falta completar (lo ven todos), la antigüedad faltante (solo quien edita) y "a confirmar"
                      "falta": [c for c in ("nombre", "puesto", "area") if FALTA in p[c] or not p[c].strip()],
                      "sin_ant": bool(editor and (not str(p.get("ingreso", "")).strip() or FALTA in str(p.get("ingreso", "")))),
                      "con": p.get("dia_a_dia", "").strip(), "rol": ("" if str(p.get("rol", "")).strip() == "-" else str(p.get("rol", "")).strip()), "conf": str(p.get("a_confirmar", "")).strip().lower() in ("si", "sí", "1", "x"),
                      "raw": {c: ("" if FALTA in str(p.get(c, "")) else str(p.get(c, ""))) for c in CAMPOS_EDITABLES},
                      "sector": str(p.get("sector", "")).strip(), "vj": None, "grupo": False})
    # Sectores: agrupador visual debajo de un jefe (no es un jefe). Se arma si ese jefe tiene personas de 2 o más sectores.
    por_jefe: dict = {}
    for n in nodos:
        if n["jefe"] is not None and n["sector"]:
            por_jefe.setdefault(n["jefe"], {}).setdefault(n["sector"], []).append(n)
    gid = 10000
    for jefe_id, grupos in por_jefe.items():
        if len(grupos) < 2:
            continue
        for sec in sorted(grupos, key=lambda x: (ORDEN_SECTORES.index(x) if x in ORDEN_SECTORES else 99, x)):
            gid += 1
            miembros = grupos[sec]
            nodos.append({"id": gid, "nombre": sec, "puesto": f"Sector · {len(miembros)} " + ("persona" if len(miembros) == 1 else "personas"),
                          "area": "", "sucursal": "", "antig": "", "jefe": jefe_id, "jefe2": None, "vj": None, "av": "", "falta": [],
                          "sin_ant": False, "conf": False, "con": "", "rol": "", "raw": {}, "sector": "", "grupo": True})
            for m in miembros:
                m["vj"] = gid
    raiz = ids[raices[0]] if len(raices) == 1 else None
    if len(raices) > 1:  # varias cabezas: una tarjeta aparte las junta para poder verlas y corregirlas
        nodos.append({"id": -1, "nombre": "Sin jefe asignado", "puesto": "Revisar la planilla", "area": "", "sucursal": "",
                      "antig": "", "jefe": None, "jefe2": None, "av": "", "falta": [], "sin_ant": False, "conf": False, "con": "", "rol": "", "raw": {},
                      "sector": "", "vj": None, "grupo": False})
        for n in nodos:
            if n["id"] != -1 and n["jefe"] is None:
                n["jefe"] = -1
        raiz = -1
    mi = None
    quiero = _clave(YO.get(yo, ""))
    if quiero:
        for k in est["personas"]:
            if k == quiero and k not in est["circulo"]:
                mi = ids[k]
    return {"nodos": nodos, "raiz": raiz, "yo": mi, "avisos": est["avisos"], "editor": editor}


COMPONENTE = r"""<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<style>
*{box-sizing:border-box} body{margin:0;font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:#1d1d2b;background:transparent}
button{font:inherit;cursor:pointer}
.barra{display:flex;gap:8px;flex-wrap:wrap;margin:2px 0 10px}
.barra button{flex:1 1 90px;min-height:48px;border:2px solid #7a4fb5;background:#fff;color:#53307f;border-radius:14px;font-size:1rem;font-weight:800;padding:8px 10px}
.barra button.on{background:#7a4fb5;color:#fff}
#vista{width:100%;overflow-x:auto;padding:0 0 6px;-webkit-overflow-scrolling:touch}
.lienzo{position:relative;width:max-content;min-width:min-content;margin:0 auto;padding:0 8px}
.lienzo svg{position:absolute;left:0;top:0;pointer-events:none;z-index:0}
.nivel{display:flex;gap:12px;width:max-content;position:relative;z-index:1;margin-top:58px}
.nivel:first-of-type{margin-top:34px}
.nivel.cad{width:100%}
.nivel.cad .nodo{position:sticky;left:8px;z-index:2}
.nodo{position:relative;width:230px;flex:0 0 230px;background:#fff;border:3px solid #e4e0ee;border-radius:18px;padding:34px 12px 10px;text-align:left;box-shadow:0 2px 6px rgba(0,0,0,.08);display:flex;flex-direction:column;gap:4px}
.nodo.sel{border-color:#3b63ff;box-shadow:0 0 0 3px rgba(59,99,255,.22)}
.nodo.en-camino{border-color:#9db2ff}
.av{position:absolute;top:-30px;left:calc(50% - 30px);width:60px;height:60px;border-radius:50%;border:3px solid #fff;background:#ede7f6;overflow:hidden;display:flex;align-items:center;justify-content:center;font-weight:800;color:#53307f;font-size:1.2rem;box-shadow:0 1px 4px rgba(0,0,0,.2)}
.av img{width:100%;height:100%;object-fit:cover}
.area{font-size:1rem;font-weight:800;color:#1b6fd1;min-height:1.2em;overflow-wrap:anywhere}
.nom{font-size:1.1rem;font-weight:800;line-height:1.2;overflow-wrap:anywhere}
.pue{font-size:1rem;color:#444;line-height:1.25}
.pie{display:flex;align-items:center;justify-content:space-between;gap:6px;margin-top:6px}
.ant{font-size:.95rem;font-weight:700;background:#e4eeff;color:#1d3f7a;border-radius:8px;padding:3px 9px}
.cuenta{font-size:1.05rem;font-weight:800;color:#2f55d4}
.ficha-b{min-width:44px;min-height:44px;border:2px solid #c9c3d9;background:#fff;border-radius:12px;font-size:1.2rem;position:absolute;top:6px;right:6px;min-height:40px;min-width:40px}
.caja{position:fixed;inset:0;background:rgba(20,20,40,.5);display:none;align-items:flex-end;justify-content:center;z-index:9}
.caja.ver{display:flex}
.hoja{background:#fff;width:min(100%,520px);max-height:88vh;overflow:auto;border-radius:20px 20px 0 0;padding:16px 16px 22px;font-size:1.05rem}
.hoja h2{margin:0 0 2px;font-size:1.25rem}
.hoja .sub{color:#444;margin-bottom:10px}
.hoja .item{display:block;width:100%;text-align:left;min-height:48px;border:2px solid #e4e0ee;background:#fff;border-radius:12px;padding:8px 12px;margin:6px 0;font-size:1.02rem}
.hoja .item small{display:block;color:#555}
.hoja .cerrar{width:100%;min-height:48px;border:0;border-radius:12px;background:#7a4fb5;color:#fff;font-weight:800;font-size:1.05rem;margin-top:10px}
.hoja input{width:100%;min-height:48px;font-size:1.05rem;border:2px solid #c9c3d9;border-radius:12px;padding:8px 12px}
.camino{background:#f6f4fb;border-radius:10px;padding:8px 10px;margin:6px 0}
#todo{display:none}
.marcas{display:flex;flex-wrap:wrap;gap:4px;margin-top:2px}
.marca{font-size:.92rem;font-weight:800;border-radius:8px;padding:3px 8px;background:#fff3cd;color:#5a4300;border:2px solid #e0b100}
.marca.r{background:#efe7fb;border-color:#7a4fb5;color:#53307f}
.marca.d{background:#e4eeff;border-color:#3b63ff;color:#1d3f7a}
.marca.m{background:#e6f6ec;border-color:#2e9e5b;color:#1e6b3c}
.marca.c{background:#ffe9d6;border-color:#e0773c;color:#8a3d0c}
.hoja label{display:block;font-weight:800;margin:10px 0 2px}
.hoja .ed{background:#fff;color:#53307f;border:2px solid #7a4fb5;border-radius:12px;min-height:48px;width:100%;font-weight:800;margin:8px 0}
.hoja .ok{display:flex;align-items:center;gap:8px;min-height:44px;font-weight:700}
.hoja .ok input{width:24px;min-height:24px}
</style>
<div class="barra"><button id="b-buscar">🔍 Buscar</button><button id="b-yo">📍 Mi lugar</button><button id="b-todo">📋 Ver todo</button></div>
<div id="vista"><div class="lienzo" id="lienzo"></div></div><div id="todo">@TODO@</div>
<div class="caja" id="caja"><div class="hoja" id="hoja"></div></div>
<script>
const D=@DATOS@;
const N={};D.nodos.forEach(n=>N[n.id]=n);
const padreVista=n=>n.vj!=null?n.vj:n.jefe;
const H={};D.nodos.forEach(n=>{(H[padreVista(n)]=H[padreVista(n)]||[]).push(n.id);if(n.jefe2!=null)(H[n.jefe2]=H[n.jefe2]||[]).push(n.id)});
const via={};  // por cuál de sus dos jefes se llegó a una persona
function jefeDe(id){const n=N[id];return(n.jefe2!=null&&via[id]===n.jefe2)?n.jefe2:padreVista(n)}
const kids=id=>H[id]||[];
let sel=D.raiz!==null?D.raiz:null, todo=false;
try{const g=sessionStorage.getItem('org_sel');if(g!==null&&N[+g])sel=+g}catch(e){}
const $=i=>document.getElementById(i);
function el(t,c,x){const e=document.createElement(t);if(c)e.className=c;if(x!==undefined)e.textContent=x;return e}
function ruta(id,desde){const r=[];let j=desde!==undefined?desde:(N[id]&&jefeDe(id));const v=new Set([id]);while(j!==null&&j!==undefined&&!v.has(j)){r.push(j);v.add(j);j=jefeDe(j)}return r}
function ini(n){return n.nombre.replace(/❓/g,'').split(/\s+/).filter(Boolean).slice(0,2).map(x=>x[0].toUpperCase()).join('')}
function tarjeta(id,clase,padre){
  const n=N[id],b=el('div','nodo '+(clase||''));b.dataset.id=id;
  const av=el('div','av');
  if(n.grupo)av.textContent='👥';else if(n.av){const i=el('img');i.src='data:image/svg+xml;base64,'+n.av;i.alt='';av.appendChild(i)}else av.textContent=ini(n);
  b.appendChild(av);
  if(!n.grupo){const i=el('button','ficha-b','ⓘ');i.title='Ver la ficha';i.setAttribute('aria-label','Ficha de '+n.nombre);
  i.onclick=e=>{e.stopPropagation();ficha(id)};b.appendChild(i)}
  b.appendChild(el('div','area',n.area||(n.sucursal?'':' ')));
  b.appendChild(el('div','nom',n.nombre));b.appendChild(el('div','pue',n.puesto));
  const mk=el('div','marcas');
  if(n.falta&&n.falta.length)mk.appendChild(el('span','marca','❓ Completar'));
  if(D.editor&&n.sin_ant)mk.appendChild(el('span','marca','❓ Antigüedad'));
  if(n.conf)mk.appendChild(el('span','marca c','⚠️ A confirmar'));
  if(n.rol)mk.appendChild(el('span','marca r','🏛️ '+n.rol));
  if(n.jefe2!=null)mk.appendChild(el('span','marca d','🔀 Responde a 2 jefes'));
  if(n.con)mk.appendChild(el('span','marca m','🏪 '+(n.sucursal||'En la sucursal')+' con '+n.con));
  if(mk.firstChild)b.appendChild(mk);
  const p=el('div','pie');if(n.antig||n.sucursal)p.appendChild(el('span','ant',n.antig||n.sucursal));else p.appendChild(el('span'));
  const c=kids(id).length;p.appendChild(el('span','cuenta',c?'👥 '+c:''));b.appendChild(p);
  b.onclick=()=>{ if(id===sel){ const p=jefeDe(id); if(p!==null) sel=p; } else { sel=id; if(padre!==undefined&&N[id].jefe2===padre)via[id]=padre; else delete via[id]; } dibujar(true)};
  return b}
function centrar(){
  // Centra la tarjeta elegida. Si el cuadro todavía está angosto (recién abierto, mide 16-30 px) no hace nada: se repite al ensancharse.
  const v=$('vista'),s=document.querySelector('.nodo.sel');
  if(!s||v.clientWidth<s.offsetWidth+20)return;
  v.scrollLeft=Math.max(0,s.offsetLeft-(v.clientWidth-s.offsetWidth)/2)}
function dibujar(){
  try{sessionStorage.setItem('org_sel',sel)}catch(e){}
  const L=$('lienzo');L.textContent='';
  if(sel===null){L.appendChild(el('div','pue','No hay personas cargadas.'));ajustar();return}
  const r=ruta(sel).reverse(), padre=N[sel].jefe===undefined?null:jefeDe(sel);
  const niveles=[];  // {ids, padreId}
  r.forEach(id=>niveles.push({ids:[id],cadena:true,p:jefeDe(id)}));
  niveles.push({ids:padre!==null?kids(padre):[sel],sel:true,p:padre});
  const hijos=kids(sel);
  if(hijos.length)niveles.push({ids:hijos,hijos:true,p:sel});
  const filas=niveles.map(n=>{const f=el('div','nivel'+(n.cadena?' cad':''));n.ids.forEach(id=>f.appendChild(tarjeta(id,n.sel&&id===sel?'sel':n.cadena?'en-camino':'',n.p)));L.appendChild(f);return f});
  const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');L.insertBefore(svg,L.firstChild);
  function tr(){
    svg.textContent='';const b0=L.getBoundingClientRect();
    svg.setAttribute('width',L.scrollWidth);svg.setAttribute('height',L.scrollHeight);
    const R=e=>{const b=e.getBoundingClientRect();return{x:b.left-b0.left+b.width/2,t:b.top-b0.top,b:b.bottom-b0.top}};
    function linea(x1,y1,x2,y2,azul){const l=document.createElementNS('http://www.w3.org/2000/svg','line');
      l.setAttribute('x1',x1);l.setAttribute('y1',y1);l.setAttribute('x2',x2);l.setAttribute('y2',y2);
      l.setAttribute('stroke',azul?'#3b63ff':'#c9c3d9');l.setAttribute('stroke-width',azul?4:3);l.setAttribute('stroke-linecap','round');svg.appendChild(l)}
    function unir(padreEl,hijosEls,selEl,azulPadre){
      const p=R(padreEl),h=hijosEls.map(R),ty=Math.min(...h.map(c=>c.t)),bus=(p.b+ty)/2-8;
      const xs=[p.x,...h.map(c=>c.x)],x0=Math.min(...xs),x1=Math.max(...xs);
      linea(x0,bus,x1,bus,false);
      hijosEls.forEach((e,i)=>linea(h[i].x,bus,h[i].x,h[i].t,selEl===e));
      if(selEl){const c=R(selEl);linea(Math.min(p.x,c.x),bus,Math.max(p.x,c.x),bus,true)}
      linea(p.x,p.b,p.x,bus,azulPadre)}
    for(let i=0;i<filas.length-1;i++){
      const a=filas[i],c=filas[i+1];
      if(niveles[i].cadena){unir(a.firstChild,[...c.children],niveles[i+1].sel?c.querySelector('.sel'):niveles[i+1].cadena?c.firstChild:null,true)}
      else if(niveles[i].sel){unir(a.querySelector('.sel'),[...c.children],null,true)}
    }
  }
  const sl=L.querySelector('.nodo.sel');
  if(hijos.length){const lb=L.getBoundingClientRect().left;filas[filas.length-1].style.marginLeft=(sl.getBoundingClientRect().left-lb-8)+'px'}
  tr();ajustar();L._tr=tr;
  L._manual=false;centrar();
}
function ficha(id){
  const n=N[id],h=$('hoja');h.textContent='';
  h.appendChild(el('h2','',n.nombre));h.appendChild(el('div','sub',[n.puesto,n.rol,n.sector,n.area,n.sucursal,n.antig].filter((x,i,l)=>x&&l.indexOf(x)===i).join(' · ')));
  const jefes=[n.jefe,n.jefe2].filter(x=>x!==null&&x!==undefined);
  if(jefes.length){const c=el('div','camino');c.appendChild(el('div','', '⬆️ Responde a '+jefes.map(x=>N[x].nombre).join(' y ')));
    jefes.forEach(j=>{const r=[j,...ruta(j)];if(r.length>1||jefes.length>1)c.appendChild(el('div','',(jefes.length>1?'Por '+N[j].nombre+': ':'Camino hasta arriba: ')+r.map(x=>N[x].nombre).join(' › ')))});h.appendChild(c)}
  else h.appendChild(el('div','camino','🔝 Está arriba de todo'));
  const k=kids(id);
  h.appendChild(el('div','',k.length?'⬇️ Le responden '+k.length+':':'Nadie le responde directamente'));
  k.forEach(x=>{const b=el('button','item');b.appendChild(el('b','',N[x].nombre));b.appendChild(el('small','',N[x].puesto));b.onclick=()=>{sel=x;cerrar();dibujar()};h.appendChild(b)});
  if(n.falta&&n.falta.length)h.appendChild(el('div','camino','❓ Falta completar: '+n.falta.map(x=>({nombre:'nombre y apellido',puesto:'puesto',area:'área'})[x]).join(', ')+'.'));
  if(n.con)h.appendChild(el('div','camino','🏪 En la sucursal'+(n.sucursal?' '+n.sucursal:'')+': trabaja en el día a día con '+n.con+' (responde a otra gerencia).'));
  const aca=D.nodos.filter(x=>x.con&&N[x.id]&&x.con===n.nombre);
  if(aca.length)h.appendChild(el('div','camino','🏪 En su sucursal trabajan con '+n.nombre+' sin responderle: '+aca.map(x=>x.nombre).join(', ')+'.'));
  if(n.conf)h.appendChild(el('div','camino','⚠️ A confirmar: este lugar en el organigrama todavía no está confirmado.'));
  if(D.editor){const e=el('button','ed','✏️ Editar / completar');e.onclick=()=>editar(id);h.appendChild(e)}
  const c=el('button','cerrar','Cerrar');c.onclick=cerrar;h.appendChild(c);abrir()}
function editar(id){
  const n=N[id],h=$('hoja');h.textContent='';h.appendChild(el('h2','','Completar: '+n.nombre));
  const campos=[['nombre','Nombre y apellido'],['puesto','Puesto'],['area','Área'],['sucursal','Sucursal (si corresponde)'],['ingreso','Fecha de ingreso (AAAA-MM-DD)'],['responde_a','Responde a (jefe/a)'],['tambien_responde_a','También responde a (segundo jefe/a, opcional)'],['dia_a_dia','Trabaja en el día a día con (si no le responde)'],['rol','Rol especial (ej.: Dirección Técnica Mitre)'],['sector','Sector (solo agrupa: Mostrador, Caja, Farmacia...)']],ins={};
  campos.forEach(([k,t])=>{const l=el('label','',t);l.htmlFor='f_'+k;h.appendChild(l);const i=el('input');i.id='f_'+k;if(k==='responde_a'||k==='tambien_responde_a')i.setAttribute('list','nombres');i.value=n.raw[k]||'';i.placeholder='❓ falta';ins[k]=i;h.appendChild(i)});
  const dl=el('datalist');dl.id='nombres';D.nodos.filter(x=>x.id!==-1&&!x.grupo).forEach(x=>{const o=el('option');o.value=x.nombre;dl.appendChild(o)});h.appendChild(dl);
  let chk=null;
  if(n.conf){const l=el('label','ok');chk=el('input');chk.type='checkbox';l.appendChild(chk);l.appendChild(document.createTextNode(' Ya está confirmado'));h.appendChild(l)}
  const g=el('button','cerrar','💾 Guardar');
  g.onclick=()=>{const o={orig:n.nombre};campos.forEach(([k])=>{o[k]=ins[k].value});if(chk&&chk.checked)o.confirmado=1;
    g.disabled=true;g.textContent='Se está guardando, aguardá unos instantes…';
    if(!enviar(o)){g.disabled=false;g.textContent='No se pudo guardar. Probá de nuevo'}};
  h.appendChild(g);const c=el('button','cerrar','Cancelar');c.style.background='#999';c.onclick=cerrar;h.appendChild(c);abrir()}
function enviar(o){
  try{const i=window.parent.document.querySelector('.st-key-org_envio input');if(!i)return false;
    Object.getOwnPropertyDescriptor(window.parent.HTMLInputElement.prototype,'value').set.call(i,JSON.stringify(o)+'#'+Date.now());
    i.dispatchEvent(new Event('input',{bubbles:true}));
    i.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',code:'Enter',keyCode:13,which:13,bubbles:true}));return true}catch(e){return false}}
function buscar(){
  const h=$('hoja');h.textContent='';const q=el('input');q.placeholder='Escribí un nombre, puesto o área';q.setAttribute('aria-label','Buscar persona');h.appendChild(q);
  const l=el('div');h.appendChild(l);
  const c=el('button','cerrar','Cerrar');c.onclick=cerrar;h.appendChild(c);
  const sin=t=>t.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
  function lista(){l.textContent='';const t=sin(q.value.trim());
    D.nodos.filter(n=>n.id!==-1&&!n.grupo&&(!t||sin(n.nombre+' '+n.puesto+' '+(n.sector||'')+' '+(n.rol||'')+' '+n.area+' '+n.sucursal+' '+(n.con||'')).includes(t))).slice(0,40).forEach(n=>{
      const b=el('button','item');b.appendChild(el('b','',n.nombre));b.appendChild(el('small','',[n.puesto,n.rol,n.area,n.sucursal,n.con?'con '+n.con:''].filter(Boolean).join(' · ')));
      b.onclick=()=>{sel=n.id;todo=false;cerrar();vista();dibujar()};l.appendChild(b)})}
  q.oninput=lista;lista();abrir();setTimeout(()=>q.focus(),50)}
function abrir(){$('caja').classList.add('ver')} function cerrar(){$('caja').classList.remove('ver')}
$('caja').onclick=e=>{if(e.target.id==='caja')cerrar()};
function vista(){$('todo').style.display=todo?'block':'none';$('vista').style.display=todo?'none':'flex';$('b-todo').classList.toggle('on',todo);$('b-todo').textContent=todo?'🧭 Ver tarjetas':'📋 Ver todo';ajustar()}
$('b-buscar').onclick=buscar;
$('b-yo').onclick=()=>{if(D.yo===null){const h=$('hoja');h.textContent='';h.appendChild(el('div','camino','Todavía no estás en el organigrama (tu nombre no figura en la planilla).'));const c=el('button','cerrar','Cerrar');c.onclick=cerrar;h.appendChild(c);abrir();return}
  sel=D.yo;todo=false;vista();dibujar()};
$('b-todo').onclick=()=>{todo=!todo;vista()};
function ajustar(){try{const f=window.frameElement;if(f)f.style.height=(document.documentElement.scrollHeight+8)+'px'}catch(e){}}
$('vista').addEventListener('scroll',()=>{const L=$('lienzo');if(L&&L._tr&&!L._q){L._q=1;requestAnimationFrame(()=>{L._q=0;L._tr()})}},{passive:true});
new ResizeObserver(()=>{ajustar();const L=$('lienzo');if(L&&L._tr){L._tr();if(!L._manual)centrar()}}).observe(document.body);
['touchstart','wheel','pointerdown'].forEach(e=>$('vista').addEventListener(e,()=>{$('lienzo')._manual=true},{passive:true}));
vista();dibujar();
</script>"""


ESTILO_CAJA = ("<style>.st-key-org_envio { position: absolute !important; width: 1px; height: 1px; overflow: hidden; "
               "opacity: 0; pointer-events: none; }</style>")


def _recibir(editor: bool) -> None:
    """Recibe lo que manda la ficha (solo si quien está es Omar) y lo guarda en la pestaña Organigrama con una sola escritura."""
    import streamlit as st

    crudo = str(st.session_state.get("org_envio", "") or "")
    st.session_state["org_envio"] = ""
    if not crudo or not editor:
        return
    try:
        orden = json.loads(crudo.rsplit("#", 1)[0])
    except ValueError:
        return
    if not isinstance(orden, dict) or not orden.get("orig"):
        return
    filas, _ = cargar(refrescar=True)
    nuevas = aplicar_cambio(filas, str(orden["orig"]), orden)
    try:
        escribir(nuevas)
    except Exception:
        st.session_state["org_error"] = True
        return
    _cache.update(t=time.time(), filas=nuevas, origen="planilla")


def mostrar(puede_editar: bool = False, yo: str = "") -> None:
    import streamlit as st
    import streamlit.components.v1 as components

    st.markdown(ESTILO_CAJA, unsafe_allow_html=True)
    st.text_input("org_envio", key="org_envio", label_visibility="collapsed", max_chars=700, on_change=_recibir, args=(puede_editar,))
    if st.session_state.pop("org_error", False):
        st.error("No se pudo guardar el cambio. Probá de nuevo en un rato.")
    filas, origen = cargar()
    datos = datos_tarjetas(filas, yo, editor=puede_editar)
    todo, _ = html_arbol(filas)
    with st.expander("❓ Cómo se usa y cómo se edita", expanded=False):
        st.markdown(
            "**Tocá una tarjeta** para abrir a quienes le responden; tocala otra vez para cerrarlos. Deslizá con el dedo para ver a los "
            "compañeros del mismo nivel. La línea azul marca el camino desde arriba. **ⓘ** abre la ficha: a quién responde y quiénes le "
            "responden. **Buscar** encuentra a una persona, **Mi lugar** te lleva a vos y **Ver todo** muestra la lista completa.\n\n"
            "**❓ Completar** marca lo que todavía falta. **⚠️ A confirmar** marca un lugar que no está confirmado. "
            + ("Para completarlo, abrí la ficha (ⓘ) y tocá **✏️ Editar / completar**: se guarda en la pestaña **Organigrama** de la planilla "
               "(columnas `nombre`, `puesto`, `area`, `sucursal`, `responde_a`, `ingreso` y `a_confirmar`). Solo nombre y puesto, sin otros datos."
               if puede_editar else "Lo completa Omar."))
        if puede_editar and origen == "base":
            if st.button("📄 Crear la pestaña «Organigrama» en la planilla", key="org_crear"):
                st.success("Pestaña creada." if crear_pestana_con_ejemplo() else "La pestaña ya tiene datos.")
    for a in datos["avisos"]:
        st.warning(a)
    pagina = COMPONENTE.replace("@DATOS@", json.dumps(datos, ensure_ascii=False).replace("</", "<\\/")).replace("@TODO@", todo)
    components.html(pagina, height=620, scrolling=False)
