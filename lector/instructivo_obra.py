"""Instructivo detallado de una obra social (pedido de Edu, 14/12/2026).

Cuando se busca una obra social ("osprera") el Asistente muestra, debajo del cartel
"La Mitre SÍ trabaja…", un desplegable con el paso a paso. Todo sale de la Base de consultas
(tablas 4.1, 4.3, 4.5 y 8.2) y de los instructivos de Instructivos_Zafiro.md cuyo título o claves
nombran a esa obra social. Nada se inventa: si la base no dice un paso, no aparece.
"""

from __future__ import annotations

import re

from . import instructivos
from .consultas import normalizar
from .respuesta import BASE, Obra

SIN_DATO = ("", "—", "-")
AVISO = ("⚠️ Armado desde la base de consultas (tablas 4.1, 4.3 y 4.5). Las formas A–E son una ayuda de "
         "estudio, no una clasificación oficial: ante la duda, consultá con Germán o con la farmacéutica.")


def _plano(t: str) -> str:
    """Sin tildes ni signos, y "Serv." escrito entero ("Serv. Social Municipal" = "Servicio Social Municipal")."""
    t = re.sub(r"[^a-z0-9+]+", " ", normalizar(t)).strip()
    return re.sub(r"\bserv\b", "servicio", t)


def _hay(alias: list[str], texto: str) -> bool:
    """¿Alguno de los nombres de la obra social aparece entero en el texto (sin tildes ni mayúsculas)?"""
    t = f" {_plano(texto)} "
    return any(f" {a} " in t for a in (_plano(x) for x in alias) if a)


def _limpio(t: str) -> str:
    return re.sub(r"\*\*|__", "", t).strip()


def formas(texto: str) -> dict[str, tuple[str, list[str], str]]:
    """Tabla 4.3: {"E": ("Página externa primero", ["Autorizar…", "Imprimir", …], "Varía según la O.S.")}."""
    i = texto.find("### 4.3")
    if i < 0:
        return {}
    fin = texto.find("\n### ", i + 5)
    salida = {}
    for ln in texto[i:fin if fin > 0 else None].splitlines():
        if not ln.startswith("|") or set(ln) <= set("|-: "):
            continue
        c = [_limpio(x) for x in ln.strip().strip("|").split("|")]
        if len(c) >= 4 and re.fullmatch(r"[A-E]", c[0]):
            salida[c[0]] = (c[1], [p.strip() for p in c[2].split("→") if p.strip()], c[3])
    return salida


def reglas_generales(texto: str) -> list[str]:
    i = texto.find("**3 reglas que valen")
    if i < 0:
        return []
    salida = []
    for ln in texto[i:].splitlines()[1:]:
        m = re.match(r"\d+\.\s+(.*)", ln.strip())
        if m:
            salida.append(_limpio(m.group(1)))
        elif salida:
            break
    return salida


def _linea(texto: str, inicio: str) -> str:
    for ln in texto.splitlines():
        if ln.startswith(inicio):
            return ln
    return ""


def membrete(obra: Obra, texto: str) -> bool:
    """Línea "**Membrete obligatorio** ✅: OSJERA · OSPEDYC · OSFATUN": ¿figura la obra social?"""
    ln = _linea(texto, "**Membrete obligatorio**")
    return bool(ln) and _hay(obra.alias, re.sub(r"\(.*?\)", "", ln.split(":", 1)[1]).replace("·", " "))


def forzar(obra: Obra, texto: str) -> str:
    """Tabla "Forzar descuento": la respuesta de la fila donde figura la obra social."""
    i = texto.find("**Forzar descuento**")
    if i < 0:
        return ""
    for ln in texto[i:].splitlines()[1:]:
        if ln.strip() and not ln.startswith("|"):
            if ln.strip().startswith("---") or ln.startswith("#"):
                break
            continue
        if not ln.startswith("|") or set(ln) <= set("|-: "):
            continue
        c = [_limpio(x) for x in ln.strip().strip("|").split("|")]
        if len(c) >= 2 and c[0] != "Respuesta" and _hay(obra.alias, c[1].replace("·", " ")):
            return c[0]
    return ""


def alertas(obra: Obra, texto: str) -> list[str]:
    """Viñetas de "4.5 Alertas rápidas" que empiezan nombrando a la obra social."""
    i = texto.find("### 4.5")
    if i < 0:
        return []
    fin = texto.find("\n---", i)
    salida = []
    for ln in texto[i:fin if fin > 0 else None].splitlines():
        m = re.match(r"-\s+\*\*(.+?)\*\*(.*)", ln)
        if m and _hay(obra.alias, re.sub(r"\(.*?\)", "", m.group(1))):
            salida.append(_limpio(f"{m.group(1)}{m.group(2)}"))
    return salida


def propios(obra: Obra, lista: list) -> list:
    """Los instructivos de Instructivos_Zafiro.md que nombran a la obra social (por título o por claves)."""
    return [i for i in lista if _hay(obra.alias, i.titulo) or any(_hay(obra.alias, c) for c in i.claves)]


def especificos(obra: Obra, lista: list, pregunta: str, hoy=None) -> list:
    """Instructivos de la obra social que la pregunta pide por algo más que el nombre ("instructivo iosep insulina"):
    salen directo como tarjeta, no escondidos en el desplegable de la obra social."""
    chicas = {w for a in obra.alias for w in _plano(a).split()}
    salida = []
    pidio = bool(re.search(r"\b(instructivos?|manual|paso a paso|procedimiento)\b", normalizar(pregunta)))
    for i in propios(obra, lista):
        if hoy and i.hasta and i.hasta < hoy:
            continue
        if pidio:  # "instructivo osdop": pide el instructivo, no el cartel: salen directo los de esa obra social
            salida.append(i)
            continue
        if not instructivos.buscar([i], pregunta, hoy):
            continue
        q = instructivos._palabras(pregunta)
        if any((resto := instructivos._palabras(c) - {w[:-1] if len(w) > 4 and w.endswith("s") else w for w in chicas} - chicas)
               and resto <= q for c in i.claves):
            salida.append(i)
    return salida


def aplica(obra: Obra, resto: str) -> bool:
    """El desplegable va con la obra social sola ("osprera"), no cuando se pregunta por un producto."""
    from .respuesta import es_de_tramite
    return obra.estado != "no" and not (resto.strip() and not es_de_tramite(resto))


def detalle(obra: Obra, texto: str | None = None, lista_instructivos: list | None = None, excluir=()) -> str:
    """El instructivo completo, en markdown. Vacío si la obra social no se trabaja en la Mitre."""
    if obra.estado == "no":
        return ""
    if texto is None:
        texto = BASE.read_text(encoding="utf-8") if BASE.exists() else ""
    if lista_instructivos is None:
        lista_instructivos = instructivos.leer()
    partes = []

    # Lo que dice el manual de la farmacia sobre esa obra social va primero.
    propios_ = [i for i in propios(obra, lista_instructivos) if i.titulo not in excluir]
    for ins in propios_:
        if ins.resumen:  # resumen a la vista; el detalle en un desplegable (no se puede anidar un expander)
            partes.append(f"**📋 {ins.titulo}**\n\n**⚡ En resumen**\n\n{ins.resumen}\n\n"
                          f"<details><summary>📖 Ver el detalle completo</summary>\n\n{ins.texto}\n\n</details>")
        else:
            partes.append(f"**📋 {ins.titulo}**\n{ins.texto}")

    datos = [("Convenio", obra.convenio), ("Cómo se valida", obra.forma), ("Dónde", obra.pagina)]
    filas = [f"- **{k}:** {v}" for k, v in datos if v not in SIN_DATO]
    if obra.nota not in SIN_DATO:
        filas.append(f"- **Ojo:** {obra.nota}")
    if filas:
        partes.append(f"**{obra.nombre} en la Mitre**\n" + "\n".join(filas))

    letras = [x for x in re.findall(r"\b([A-E])\b", obra.forma)]
    tabla = formas(texto)
    for letra in dict.fromkeys(letras):
        if letra in tabla:
            que_es, pasos, cierre = tabla[letra]
            n = "\n".join(f"{k}. {p[:1].upper()}{p[1:]}" for k, p in enumerate(pasos, 1))
            partes.append(f"**Paso a paso (forma {letra}: {que_es})**\n{n}\n\n**Cierre en caja:** {cierre}")

    extras = []
    if membrete(obra, texto):
        extras.append("- **Membrete obligatorio:** la receta tiene que traer membrete.")
    if (f := forzar(obra, texto)):
        extras.append(f"- **Forzar descuento:** {f}.")
    extras += [f"- {a}" for a in alertas(obra, texto)]
    if extras:
        partes.append("**Para tener en cuenta**\n" + "\n".join(extras))

    reglas = reglas_generales(texto)
    if reglas and letras:
        partes.append("**Reglas que valen para casi todas**\n" + "\n".join(f"{k}. {r}" for k, r in enumerate(reglas, 1)))

    if not partes:
        return ""
    if any(not x.startswith("**📋") for x in partes):
        partes.append(f"_{AVISO}_")
    return "\n\n".join(partes)
