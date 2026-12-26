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

SIN_GRUPO = "Sin grupo"


def _fila(texto: str) -> tuple[str, int] | None:
    """Código (solo dígitos, 6 o más) y cantidad de carteles ("x2", "×3" o ";2") de una línea."""
    cant = 1
    m = re.search(r"[x×]\s*(\d{1,2})\b", texto, re.I)
    if m:
        cant = int(m.group(1))
        texto = texto[:m.start()] + texto[m.end():]
    cod = re.search(r"\d{6,14}", texto.replace(".", ""))
    return (cod.group(0), cant) if cod else None


def leer(texto: str) -> dict[str, list[tuple[str, int]]]:
    """Texto → {grupo: [(código, copias)]}. Respeta el orden; repetidos del mismo grupo suman cartel."""
    grupos: dict[str, list[tuple[str, int]]] = {}
    actual = SIN_GRUPO
    for linea in (texto or "").splitlines():
        linea = linea.strip()
        if not linea:
            continue
        if linea.startswith("#"):
            actual = linea.lstrip("# ").strip() or SIN_GRUPO
            continue
        partes = [p.strip() for p in re.split(r"[;\t,]", linea)]
        grupo = actual
        # fila "Grupo;código;cantidad" (la primera parte no es número)
        if len(partes) >= 2 and not re.fullmatch(r"[\d.\s]+(x\d+)?", partes[0], re.I) and _fila(partes[1]):
            grupo = partes[0] or actual
            fila = _fila(";".join(partes[1:2]))
            if fila and len(partes) >= 3 and partes[2].isdigit():
                fila = (fila[0], int(partes[2]))
        else:
            fila = _fila(linea)
        if not fila:
            continue
        lista = grupos.setdefault(grupo, [])
        for i, (c, n) in enumerate(lista):
            if c == fila[0]:
                lista[i] = (c, n + fila[1])
                break
        else:
            lista.append(fila)
    return grupos


def leer_archivo(nombre: str, datos: bytes) -> dict[str, list[tuple[str, int]]]:
    if nombre.lower().endswith((".xlsx", ".xlsm")):
        from openpyxl import load_workbook

        hoja = load_workbook(io.BytesIO(datos), read_only=True, data_only=True).active
        filas = [";".join("" if c is None else str(c).split(".0")[0] if isinstance(c, float) else str(c) for c in r)
                 for r in hoja.iter_rows(values_only=True)]
        return leer("\n".join(filas))
    return leer(datos.decode("utf-8-sig", errors="replace"))


def ejemplo() -> str:
    return "# Góndola 1\n7793742004346\n7790000000000 x2\n# Góndola 2\n7791111111111"


def mostrar(sumar, ficha, plata) -> None:
    """sumar(codigo) suma un cartel a la lista; ficha(codigo) → dict de Zafiro o None; plata(n) → "$1.234,00"."""
    import streamlit as st

    st.caption("Mandame la foto por el chat: te devuelvo los grupos listos para pegar acá (o un archivo para subir).")
    with st.expander("❓ Cómo se arma"):
        st.markdown("Cada grupo empieza con `# Nombre`. Abajo, un código de barras por renglón; "
                    "`x2` al final pide 2 carteles.")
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
        with st.expander(f"📦 {g} · {len(filas)} artículos" + (" ✅" if g in hechos else "")):
            faltan = 0
            for cod, n in filas:
                f = ficha(cod)
                if not f:
                    faltan += 1
                    st.markdown(f"⚠️ `{cod}` no está en Zafiro")
                    continue
                precio = plata(f["precio"]) if f.get("precio") else "sin precio"
                st.markdown(f"• {f['producto']} {f.get('presentacion', '')}".rstrip()
                            + f" · {precio}" + (f" · ×{n}" if n > 1 else ""))
            if st.button(f"➕ Sumar «{g}» a la lista para imprimir", key=f"gond_sumar_{g}", type="primary"):
                for cod, n in filas:
                    for _ in range(n):
                        sumar(cod)
                hechos.add(g)
                st.success("Sumado. Está en la lista de 📟 Escanear y armar carteles, lista para imprimir."
                           + (f" ({faltan} no están en Zafiro: revisalos.)" if faltan else ""))
