"""Instructivos paso a paso del mostrador (consultas/Instructivos_Zafiro.md).

Cada instructivo: "## Título", "claves: a, b, c", "estado: ✅ ..." y los pasos.
Se muestra cuando la búsqueda contiene alguna de sus claves (sin tildes ni mayúsculas).
Opcional: "vigencia: 07/12/2026" (un día) o "vigencia: 01/12/2026 al 31/12/2026". Pasada la
última fecha el instructivo ya no aparece; antes de la primera sale con el aviso de cuándo rige.
"vigencia: desde 17/12/2026" (sin fin): antes dice "Rige desde…" y después "Vigente desde…".
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from .consultas import _fecha, normalizar

ARCHIVO = Path(__file__).resolve().parent.parent / "consultas" / "Instructivos_Zafiro.md"


@dataclass
class Instructivo:
    titulo: str
    claves: list[str]
    estado: str
    texto: str  # pasos y notas, en markdown
    desde: date | None = None
    hasta: date | None = None
    resumen: str = ""  # 3 a 5 pasos para el mostrador; el texto completo queda en un desplegable

    def aviso(self, hoy: date) -> str:
        """'Rige solo el lunes 07/12/2026' / 'Rige hoy' (vacío si no tiene vigencia)."""
        if not self.hasta:
            if self.desde:
                return (f"🗓️ **Rige desde el {self.desde:%d/%m/%Y}.**" if hoy < self.desde
                        else f"🗓️ Vigente desde el {self.desde:%d/%m/%Y}.")
            return ""
        if self.desde == self.hasta:
            return "🗓️ **Rige hoy.**" if hoy == self.hasta else f"🗓️ **Rige solo el {self.hasta:%d/%m/%Y}.**"
        if self.desde and hoy < self.desde:
            return f"🗓️ **Rige del {self.desde:%d/%m/%Y} al {self.hasta:%d/%m/%Y}.**"
        return f"🗓️ Vigente hasta el {self.hasta:%d/%m/%Y}."


def leer(archivo: Path = ARCHIVO) -> list[Instructivo]:
    if not archivo.exists():
        return []
    salida = []
    for parte in re.split(r"(?m)^## ", archivo.read_text(encoding="utf-8"))[1:]:
        titulo, _, cuerpo = parte.partition("\n")
        claves, estado, resto, desde, hasta = [], "", [], None, None
        resumen, en_resumen = [], False
        for r in cuerpo.splitlines():
            if r.lower().startswith("resumen:"):
                en_resumen = True  # hasta la línea "detalle:"
            elif r.lower().startswith("detalle:"):
                en_resumen = False
            elif en_resumen:
                resumen.append(r)
            elif r.lower().startswith("claves:"):
                claves = [normalizar(c.strip()) for c in r.split(":", 1)[1].split(",") if c.strip()]
            elif r.lower().startswith("estado:"):
                estado = r.split(":", 1)[1].strip()
            elif r.lower().startswith("vigencia:"):
                fechas = re.findall(r"\d{1,2}/\d{1,2}/\d{4}", r)
                desde, hasta = _fecha(fechas[0]) if fechas else None, _fecha(fechas[-1]) if fechas else None
                if "desde" in r.lower() and len(fechas) == 1:
                    hasta = None  # "vigencia: desde 17/12/2026": rige desde esa fecha, sin fin
            else:
                resto.append(r)
        if claves:
            salida.append(Instructivo(titulo.strip(), claves, estado, "\n".join(resto).strip(), desde, hasta,
                                    "\n".join(resumen).strip()))
    return salida


# Palabras que se escriben al buscar un instructivo y no son parte de lo que se busca ("instructivo iosep insulina",
# "cómo cargo el bono megalabs"). Se ignoran tanto en la búsqueda como en las claves.
RELLENO = {"instructivo", "instructivos", "procedimiento", "procedimientos", "manual", "pasos", "paso", "como", "hago",
           "hacer", "cargo", "cargar", "carga", "explicame", "explicar", "necesito", "quiero", "info", "informacion",
           "de", "del", "la", "el", "los", "las", "en", "con", "para", "que", "se", "un", "una", "y", "a"}


# Cómo se dice en el mostrador y cómo figura en los instructivos ("cómo cierro iosep" = "iosep cierre").
EQUIVALENTES = {"cierro": "cierre", "cerrar": "cierre", "cierra": "cierre", "cerramos": "cierre",
                "presento": "presentacion", "presentar": "presentacion", "presentamos": "presentacion",
                "facturo": "factura", "facturar": "factura", "cobro": "cobrar", "cobrarle": "cobrar"}


def _palabras(texto: str) -> set[str]:
    """Palabras sin tildes, sin relleno y en singular ("insulinas" = "insulina", "vales" = "vale")."""
    salida = set()
    for w in re.findall(r"[a-z0-9]+", normalizar(texto)):
        if w in RELLENO:
            continue
        w = EQUIVALENTES.get(w, w)
        salida.add(w[:-1] if len(w) > 4 and w.endswith("s") else w)
    return salida


def _parecidas(clave: set[str], palabras: set[str]) -> bool:
    """Todas las palabras de la clave están en la pregunta, aunque haya una errata ("insulna", "megalabz")."""
    from difflib import SequenceMatcher

    return all(c in palabras or (len(c) >= 5 and any(
        len(p) >= 5 and p[0] == c[0] and SequenceMatcher(None, c, p).ratio() >= 0.86 for p in palabras)) for c in clave)


def coincide(i: Instructivo, pregunta: str) -> bool:
    """¿Alguna clave aparece en la pregunta? Como frase entera, o con todas sus palabras en cualquier orden
    y en singular o plural ("iosep insulina", "insulinas iosep", "instructivo iosep insulina")."""
    q = " " + re.sub(r"\s+", " ", normalizar(pregunta)).strip() + " "
    palabras = _palabras(pregunta)
    for c in i.claves:
        if re.search(r"(?<![a-z0-9])" + re.escape(c) + r"(?![a-z0-9])", q):
            return True
        clave = _palabras(c)
        if clave and clave <= palabras:
            return True
    return False


def buscar(lista: list[Instructivo], pregunta: str, hoy: date | None = None) -> list[Instructivo]:
    """Los instructivos cuyas claves aparecen en la pregunta (como frase entera o con todas sus palabras, en cualquier
    orden, en singular o plural y sin contar "instructivo", "cómo", etc.).

    Con `hoy`, se dejan afuera los que ya vencieron (vigencia pasada)."""
    if hoy:
        lista = [i for i in lista if not i.hasta or i.hasta >= hoy]
    if len(re.sub(r"\s+", " ", normalizar(pregunta)).strip()) < 3:
        return []
    exactos = [i for i in lista if coincide(i, pregunta)]
    palabras = _palabras(pregunta)  # y los que coinciden con errores de tipeo (Edu, 29/12/2026), después de los exactos
    return exactos + [i for i in lista if i not in exactos
                      and any((c := _palabras(k)) and _parecidas(c, palabras) for k in i.claves)]
