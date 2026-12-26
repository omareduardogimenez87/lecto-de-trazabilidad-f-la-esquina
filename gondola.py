"""📸 Góndola (Edu, 26/12/2026): los artículos que Claude lee de una foto de la góndola llegan agrupados
(grupo + código de barras de Zafiro) y se suman a la lista de carteles para imprimir, grupo por grupo.

Formato de texto (pegado o archivo .csv/.txt):
    # Nombre del grupo          ← o "Grupo;código;cantidad" en una fila por artículo
    7793742004346
    7790000000000 x2            ← "x2" = 2 carteles
"""
from __future__ import annotations

import io
import re
from pathlib import Path

SIN_GRUPO = "Sin grupo"


def _precio(texto: str) -> float | None:
    """"1.500,50", "1500" o "$ 1500,5" → número; vacío o raro → None."""
    t = re.sub(r"[^\d,.]", "", texto or "")
    if not t:
        return None
    if "," in t:
        t = t.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"\d{1,3}(\.\d{3})+", t):
        t = t.replace(".", "")
    try:
        return float(t)
    except ValueError:
        return None


def _item(linea: str) -> dict | None:
    """Un renglón: "código", "código x2", "código ; precio" o "Nombre ; precio" (sin código)."""
    cant = 1
    m = re.search(r"[x×]\s*(\d{1,2})\b", linea, re.I)
    if m:
        cant = int(m.group(1))
        linea = linea[:m.start()] + linea[m.end():]
    partes = [p.strip() for p in re.split(r"[;\t]", linea)]
    cod = re.fullmatch(r"\d{6,14}", partes[0].replace(".", "").replace(" ", ""))
    if cod:
        return {"codigo": cod.group(0), "nombre": "", "copias": cant,
                "precio": _precio(partes[1]) if len(partes) > 1 else None}
    if len(partes) > 1 and re.search(r"[A-Za-zÁÉÍÓÚáéíóúÑñ]", partes[0]):
        return {"codigo": "", "nombre": partes[0], "copias": cant, "precio": _precio(partes[1])}
    return None


def leer(texto: str) -> dict[str, list[dict]]:
    """Texto → {grupo: [artículos]}. Respeta el orden; el mismo artículo repetido suma cartel."""
    grupos: dict[str, list[dict]] = {}
    actual = SIN_GRUPO
    for linea in (texto or "").splitlines():
        linea = linea.strip()
        if not linea:
            continue
        if linea.startswith("#"):
            actual = linea.lstrip("# ").strip() or SIN_GRUPO
            continue
        it = _item(linea)
        if not it:
            continue
        lista = grupos.setdefault(actual, [])
        for o in lista:
            if (o["codigo"], o["nombre"]) == (it["codigo"], it["nombre"]):
                o["copias"] += it["copias"]
                o["precio"] = it["precio"] or o["precio"]
                break
        else:
            lista.append(it)
    return grupos


def leer_archivo(nombre: str, datos: bytes) -> dict[str, list[dict]]:
    if nombre.lower().endswith((".xlsx", ".xlsm")):
        from openpyxl import load_workbook

        hoja = load_workbook(io.BytesIO(datos), read_only=True, data_only=True).active
        filas = [";".join("" if c is None else str(c).split(".0")[0] if isinstance(c, float) else str(c) for c in r)
                 for r in hoja.iter_rows(values_only=True)]
        return leer("\n".join(filas))
    return leer(datos.decode("utf-8-sig", errors="replace"))


def ejemplo() -> str:
    return "# Góndola 1\n7793742004346\n7790000000000 x2\n# Góndola 2\n7791111111111"


def mostrar(sumar, ficha, plata, sumar_a_mano) -> None:
    """sumar(codigo) suma un cartel con el precio de Zafiro; ficha(codigo) → dict de Zafiro o None; plata(n) → "$1.234,00";
    sumar_a_mano(codigo, nombre, precio) suma un cartel con el precio escrito acá."""
    import streamlit as st

    st.caption("Mandame la foto por el chat: te devuelvo los grupos listos para pegar acá (o un archivo para subir).")
    with st.expander("❓ Cómo se arma"):
        st.markdown("Cada grupo empieza con `# Nombre`. Abajo, un código de barras por renglón; `x2` al final pide "
                    "2 carteles. Lo que no tiene precio queda aparte para que lo completes antes de imprimir "
                    "(también se puede escribir `código ; precio` o `Nombre ; precio`).")
        st.code(ejemplo())
    texto = st.text_area("Pegá acá los grupos", key="gondola_texto", height=150)
    arch = st.file_uploader("o subí el archivo (.csv, .txt, .xlsx)", type=["csv", "txt", "xlsx"], key="gondola_arch")
    grupos = leer(texto)
    if arch is not None:
        for g, filas in leer_archivo(arch.name, arch.getvalue()).items():
            grupos.setdefault(g, []).extend(filas)
    if not grupos:
        st.info("Todavía no hay grupos cargados.")
        return
    hechos = st.session_state.setdefault("_gondola_hechos", set())
    st.markdown(f"**{len(grupos)} grupo(s), {sum(len(f) for f in grupos.values())} artículos**")
    for g, filas in grupos.items():
        con_precio, sin_precio = [], []
        for it in filas:
            f = ficha(it["codigo"]) if it["codigo"] else None
            precio = it["precio"] or (f or {}).get("precio")
            (con_precio if precio else sin_precio).append((it, f, precio))
        with st.expander(f"📦 {g} · {len(filas)} artículos" + (" ✅" if g in hechos else "")):
            for it, f, precio in con_precio:
                nombre = (f"{f['producto']} {f.get('presentacion', '')}".strip() if f
                          else it["nombre"] or it["codigo"])
                st.markdown(f"• {nombre} · {plata(precio)}" + (f" · ×{it['copias']}" if it["copias"] > 1 else ""))
            completados = []
            if sin_precio:
                st.markdown("**Sin precio, completalo para imprimirlo:**")
            for i, (it, f, _) in enumerate(sin_precio):
                nombre = (f"{f['producto']} {f.get('presentacion', '')}".strip() if f
                          else it["nombre"] or f"Código {it['codigo']} (no está en Zafiro)")
                c1, c2 = st.columns([3, 2])
                c1.markdown(f"⚠️ {nombre}")
                p = c2.number_input("Precio", min_value=0.0, step=100.0, format="%.2f",
                                    key=f"gond_p_{g}_{it['codigo'] or it['nombre']}_{i}", label_visibility="collapsed")
                if p > 0:
                    completados.append((it, f, p, nombre))
            if st.button(f"➕ Sumar «{g}» a la lista para imprimir", key=f"gond_sumar_{g}", type="primary"):
                for it, f, precio in con_precio:
                    for _ in range(it["copias"]):
                        if it["precio"] or not it["codigo"]:
                            sumar_a_mano(it["codigo"], it["nombre"], precio)
                        else:
                            sumar(it["codigo"])
                for it, f, p, nombre in completados:
                    for _ in range(it["copias"]):
                        sumar_a_mano(it["codigo"], nombre, p)
                hechos.add(g)
                quedan = len(sin_precio) - len(completados)
                st.success("Sumado. Está en la lista de 📟 Escanear y armar carteles, lista para imprimir."
                           + (f" Quedaron {quedan} sin precio: completalos y volvé a tocar el botón." if quedan else ""))


CROQUIS = Path(__file__).resolve().parent / "consultas" / "Croquis_Gondola_OTC.jpg"  # fuera de static/ (no se abre por dirección directa)

CRITERIO = """**Cómo se arma una góndola (criterio de Omar)**
- Las góndolas miden más o menos **1,50 m** de alto.
- **A la altura de la vista:** lo más rentable (y lo que más se vende). Se ve primero y no cuesta alcanzarlo.
- **Abajo:** lo menos rentable o lo que menos stock tiene. Se ve menos y cuesta agacharse.
- Se agrupa por bloques de competencia (por ejemplo ibuprofenos, paracetamol y aspirina).
- Si falta stock: ampliar el producto vecino del mismo bloque con mayor rentabilidad.
- El croquis es una **guía**, no la góndola real. Más adelante: armar por stock y rentabilidad cuando se cargue el stock."""


def mostrar_armado() -> None:
    """🧭 Armado: croquis de referencia y criterio de ubicación. Lo ve todo el que entra a Gestión de Precios
    (Edu, 26/12/2026: la rentabilidad está a la vista de todos); el link de clientes no lo tiene."""
    import streamlit as st

    st.markdown(CRITERIO)
    if CROQUIS.exists():
        st.image(CROQUIS.read_bytes(), caption="Croquis OTC de referencia (2,66 m, 6 estantes, 60 frentes).",
                 use_container_width=True)
