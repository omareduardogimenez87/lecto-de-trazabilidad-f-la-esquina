"""La respuesta principal del Asistente, grande y con color, arriba de los detalles (pedido de Edu, 2/12/2026).

Ejemplos:
- "sertal perlas vale salud" -> ✅ SÍ, Vale Salud cubre SERTAL PERLAS: 20 %
- "buscapina vale salud"     -> ❌ Vale Salud NO cubre BUSCAPINA
- "sertal 20 comp vale"      -> ⚠️ cubre SERTAL, pero en otra presentación (la regla de Edu: el dato
                                 vale solo para la misma presentación, nunca se toma el de otra)
- "sertal osde"              -> 🟡 OSDE no tiene vademécum cargado (y si la Mitre la trabaja)
- "galeno"                   -> ❌ La Mitre no trabaja Galeno

Las obras sociales de la Mitre salen de la tabla 4.1 de la Base de consultas.
"""

from __future__ import annotations

import html
import re
from dataclasses import dataclass, field
from pathlib import Path

from . import vademecum
from .consultas import normalizar

BASE = Path(__file__).resolve().parent.parent / "consultas" / "Base_Consultas_Mostrador_Mitre.md"

# Si la pregunta trae una de estas palabras, es sobre el trámite de la obra social ("vale salud imprime
# la validación"), no sobre un medicamento: no se responde "no cubre".
PALABRAS_DE_TRAMITE = {
    "receta", "recetas", "imprime", "imprimir", "impresion", "validacion", "validar", "valida", "como", "carga",
    "cargar", "firma", "firmar", "factura", "facturar", "afiliado", "afiliados", "plan", "planes", "token", "dni",
    "carnet", "credencial", "telefono", "pagina", "autorizacion", "autoriza", "trabaja", "trabajan", "trabajamos",
    "sucursal", "sucursales", "procedimiento", "instructivo", "que", "se", "hay", "tope", "forma", "convenio",
    "electronica", "manuscrita", "papel", "sello", "troquel", "troqueles", "si", "no",
}


# Cómo la llaman en el mostrador (pedido de Edu, 14/12/2026: "servicio municipal").
ALIAS_EXTRA = {"serv. social municipal": {"servicio social municipal", "servicio municipal", "municipal"},
               "osfatlyf (luz y fuerza)": {"luz fuerza"}}  # Luz y Fuerza = OSFATLYF (Edu, 18/12/2026)


@dataclass
class Obra:
    nombre: str           # "Camioneros (OSCOCA)"
    estado: str           # "si" | "no" | "duda"
    mitre: str            # lo que dice la columna ¿Mitre? ("✅ Sí", "❌ No")
    convenio: str = ""
    forma: str = ""
    pagina: str = ""
    nota: str = ""
    alias: list[str] = field(default_factory=list)


def _limpio(texto: str) -> str:
    return re.sub(r"\*\*|__", "", texto).strip()


def obras_de_la_mitre(archivo: Path = BASE) -> list[Obra]:
    """Lee la tabla "4.1 ¿Se trabaja en la Mitre?" de la Base de consultas."""
    try:
        texto = archivo.read_text(encoding="utf-8")
    except OSError:
        return []
    inicio = texto.find("### 4.1")
    if inicio < 0:
        return []
    fin = texto.find("\n### ", inicio + 5)
    salida = []
    for linea in texto[inicio:fin if fin > 0 else None].splitlines():
        if not linea.startswith("|") or set(linea) <= set("|-: "):
            continue
        celdas = [_limpio(c) for c in linea.strip().strip("|").split("|")]
        if len(celdas) < 2 or normalizar(celdas[0]) == "obra social":
            continue
        nombre, mitre = celdas[0], celdas[1]
        estado = "no" if "❌" in mitre else ("si" if "✅" in mitre and "⚠️" not in mitre else "duda")
        extra = (celdas + [""] * 6)[2:6]
        alias = {normalizar(nombre)}
        for parte in re.split(r"[()/]|\bex\b", nombre):  # "Camioneros (OSCOCA)", "Ospecon / UOCRA", "(ex ACA Salud)"
            parte = normalizar(parte).strip()
            if len(parte) >= 3 and parte not in ("todas", "salud"):
                alias.add(parte)
        alias |= ALIAS_EXTRA.get(normalizar(nombre).rstrip("."), set())
        salida.append(Obra(nombre, estado, mitre, *extra, alias=sorted(alias, key=len, reverse=True)))
    return salida


def _palabras(texto: str) -> list[str]:
    return re.findall(r"[a-z0-9+]+", normalizar(texto))


def obra_en_la_pregunta(pregunta: str, obras: list[Obra]) -> tuple[Obra, str] | None:
    """"sertal osde" -> (OSDE, "sertal"). Busca el nombre más largo que aparezca entero en la pregunta."""
    palabras_q = _palabras(pregunta)
    mejor = None
    for o in obras:
        for a in o.alias:
            pa = _palabras(a)
            for i in range(len(palabras_q) - len(pa) + 1):
                if palabras_q[i:i + len(pa)] == pa and (mejor is None or len(pa) > mejor[2]):
                    mejor = (o, i, len(pa))
    if not mejor:
        return None
    o, i, n = mejor
    resto = " ".join(palabras_q[:i] + palabras_q[i + n:])
    return o, resto


def es_de_tramite(resto: str) -> bool:
    """"imprime la validacion" sí; "sertal perlas" no."""
    return any(w in PALABRAS_DE_TRAMITE for w in _palabras(resto))


@dataclass
class Veredicto:
    estado: str                 # "si" | "otra" | "no"
    filas: list                 # las presentaciones del vademécum que coinciden
    porcentajes: list[str]


def cobertura(lista: list, medicamento: str, limite: int = 300) -> Veredicto:
    """¿El vademécum de una obra social tiene el medicamento?

    Si no está con la presentación pedida ("sertal 20 comp") pero sí la marca, es "otra": no se
    toma el % de otra presentación como si fuera el mismo producto.
    """
    filas = vademecum.buscar(lista, medicamento, limite=limite)
    if filas:
        return Veredicto("si", filas, _porcentajes(filas))
    sin_numeros = " ".join(w for w in _palabras(medicamento) if not re.search(r"\d", w) and w not in FORMAS_Y_UNIDADES)
    if sin_numeros and sin_numeros != " ".join(_palabras(medicamento)):
        filas = vademecum.buscar(lista, sin_numeros, limite=limite)
        if filas:
            return Veredicto("otra", filas, _porcentajes(filas))
    return Veredicto("no", [], [])


FORMAS_Y_UNIDADES = {"x", "mg", "ml", "g", "mcg", "comp", "comprimidos", "caps", "capsulas", "gotas", "gts", "jarabe",
                     "jbe", "un", "unidades", "sobres", "crema", "gel", "amp", "ampollas", "susp", "suspension"}


def _porcentajes(filas: list) -> list[str]:
    salida = []
    for c in filas:
        if c.porcentaje and c.porcentaje not in salida:
            salida.append(c.porcentaje)
    def primero(p: str) -> float:  # "40 % general · 70 % crónicos" -> 40; "Requiere autorización" -> 0
        m = re.search(r"\d+(?:[.,]\d+)?", p)
        return float(m.group().replace(",", ".")) if m else 0

    return sorted(salida, key=primero)


def texto_porcentaje(porcentajes: list[str]) -> str:
    if not porcentajes:
        return "sin % cargado"
    if len(porcentajes) == 1:
        return porcentajes[0]
    if all(re.fullmatch(r"\d+(?:[.,]\d+)? ?%", p) for p in porcentajes):
        return f"de {porcentajes[0]} a {porcentajes[-1]} según la presentación"
    return " / ".join(porcentajes[:3]) + (" …" if len(porcentajes) > 3 else "") + " (según la presentación)"


COLORES = {
    "si": ("#e6f4ea", "#1e7b34", "#1e7b34"),
    "no": ("#fdecea", "#b3261e", "#b3261e"),
    "otra": ("#fff4e0", "#a15c00", "#d98a00"),
    "info": ("#fff8d6", "#6b5400", "#c9a400"),
}


def cartel(tipo: str, titulo: str, detalle: str = "") -> str:
    """HTML del cartel principal: título grande y con color; el detalle, en letra normal debajo."""
    fondo, letra, borde = COLORES.get(tipo, COLORES["info"])
    det = f"<div style='font-size:1.125rem;color:inherit;margin-top:.3rem;font-weight:400'>{detalle}</div>" if detalle else ""
    return (f"<div class='respuesta-principal' style='background:{fondo};border-left:6px solid {borde};"
            f"border-radius:12px;padding:.8rem 1rem;margin:.3rem 0 .8rem'>"
            f"<div style='font-size:1.5rem;line-height:1.3;font-weight:800;color:{letra}'>{titulo}</div>{det}</div>")


def esc(texto: str) -> str:
    return html.escape(texto, quote=False)


# ---------------------------------------------------------------------------------------------------------
# ¿Qué sucursales trabajan cada obra social? ("bramed bolivia", "galeno trabaja en oeste")
# consultas/Obras_Sociales_por_Sucursal.csv, armado con la sección 4.4 de la Base. Edu (2/12/2026): el cartel
# está desactualizado, se muestra como referencia y siempre con el aviso de confirmar con el ROC o las farmacéuticas.
# ---------------------------------------------------------------------------------------------------------

SUCURSALES_CSV = BASE.parent / "Obras_Sociales_por_Sucursal.csv"

SUCURSALES = [
    "Esquina 1", "Esquina 2", "Independencia", "Mitre", "Avellaneda", "25 de Mayo", "9 de Julio", "Aconcagua",
    "Camino de la Costa", "Costanera Sur", "Bolivia", "Oeste", "Chasqui", "Fernández", "Termas 1", "Termas 2",
    "Villa Balnearia", "Depósito", "Norte", "Inmigrantes", "Alsina", "Esquina Solís", "Belgrano", "Belgrano Centro",
    "Belgrano Cassafousth", "Belgrano Central", "Belgrano San Fernando", "Belgrano Ruta", "Belgrano Clodomira",
    "Belgrano Sauce", "Belgrano Aristóbulo del Valle",
]
# Otras formas de nombrarlas (sección 3.3 de la Base; las ⚠️ son probables, no confirmadas).
OTROS_NOMBRES = {
    "esquina i": "Esquina 1", "la esquina srl": "Esquina 1", "plata y pellegrini": "Esquina 1",
    "esquina ii": "Esquina 2", "la esquina ii": "Esquina 2", "libertad": "Avellaneda",
    "esquina norte": "Norte", "termas": "Termas 1", "25 mayo": "25 de Mayo", "9 julio": "9 de Julio",
}
# Las 10 columnas del cartel viejo (…/05/25). Las demás sucursales no figuran en él.
EN_EL_CARTEL = ["Esquina 2", "9 de Julio", "Independencia", "Mitre", "25 de Mayo", "Avellaneda", "Chasqui",
                "Esquina 1", "Bolivia", "Oeste"]

AVISO_CARTEL = ("⚠️ Dato de referencia: sale del cartel viejo de obras sociales por sucursal (mayo/25), que no está "
                "actualizado. Confirmalo con Germán (ROC) o con las farmacéuticas.")
AVISO_INSTRUCTIVO = "Según el {fuente}. Ante cualquier duda, confirmalo con Germán (ROC) o con las farmacéuticas."


@dataclass
class ObraPorSucursal:
    obra: str
    alias: list[str]
    regla: str          # "todas" | "todas_cartel" | "todas_menos" | "solo"
    sucursales: list[str]
    fuente: str
    nota: str = ""

    def de_cartel(self) -> bool:
        return self.fuente.strip().lower() == "cartel"

    def universo(self) -> list[str]:
        return EN_EL_CARTEL if self.de_cartel() and self.regla != "solo" else SUCURSALES

    def donde_si(self) -> list[str]:
        if self.regla == "solo":
            return list(self.sucursales)
        if self.regla == "todas_menos":
            return [s for s in self.universo() if s not in self.sucursales]
        return list(self.universo())

    def trabaja(self, sucursal: str) -> bool | None:
        """True/False, o None si la sucursal no está en la fuente (no figura en el cartel)."""
        if self.regla == "solo":
            return sucursal in self.sucursales
        if sucursal not in self.universo():
            return None
        return sucursal not in self.sucursales

    def aviso(self) -> str:
        return AVISO_CARTEL if self.de_cartel() else AVISO_INSTRUCTIVO.format(fuente=self.fuente)


def obras_por_sucursal(archivo: Path = SUCURSALES_CSV) -> list[ObraPorSucursal]:
    import csv

    try:
        with archivo.open(encoding="utf-8-sig", newline="") as f:
            filas = list(csv.DictReader(f, delimiter=";"))
    except OSError:
        return []
    salida = []
    for f in filas:
        obra = (f.get("obra") or "").strip()
        if not obra:
            continue
        alias = {normalizar(obra)} | {normalizar(a).strip() for a in (f.get("alias") or "").split(",") if a.strip()}
        lista = [sucursal_oficial(s) or s.strip() for s in (f.get("sucursales") or "").split(",") if s.strip()]
        salida.append(ObraPorSucursal(obra, sorted(alias, key=len, reverse=True), (f.get("regla") or "").strip(),
                                      lista, (f.get("fuente") or "").strip(), (f.get("nota") or "").strip()))
    return salida


def _nombres_de_sucursal() -> list[tuple[list[str], str]]:
    pares = [(s, s) for s in SUCURSALES] + list(OTROS_NOMBRES.items())
    return sorted(((_palabras(n), s) for n, s in pares), key=lambda p: len(p[0]), reverse=True)


def sucursal_oficial(texto: str) -> str | None:
    pal = _palabras(texto)
    return next((s for p, s in _nombres_de_sucursal() if p == pal), None)


def sucursal_en_la_pregunta(pregunta: str) -> tuple[str, str] | None:
    """"bramed trabaja en sucursal bolivia" -> ("Bolivia", "bramed trabaja en sucursal")."""
    palabras_q = _palabras(pregunta)
    for p, s in _nombres_de_sucursal():
        for i in range(len(palabras_q) - len(p) + 1):
            if palabras_q[i:i + len(p)] == p:
                return s, " ".join(palabras_q[:i] + palabras_q[i + len(p):])
    return None


def pregunta_de_sucursal(pregunta: str, lista: list[ObraPorSucursal], obras_mitre: list[Obra]) -> dict | None:
    """"bramed bolivia" / "galeno sucursales": la obra social y la sucursal (o None si pregunta en cuáles).

    Solo responde si se nombra una obra social Y (una sucursal o la palabra sucursal/sucursales).
    """
    norm = _palabras(pregunta)
    hay_sucursal = sucursal_en_la_pregunta(pregunta)
    pide_lista = any(w in ("sucursal", "sucursales", "donde") for w in norm)
    if not (hay_sucursal or pide_lista):
        return None
    texto = hay_sucursal[1] if hay_sucursal else pregunta
    # La obra: primero en el listado por sucursal, si no en la tabla de la Mitre (para decir "no tengo el dato").
    pseudo = [Obra(o.obra, "", "", alias=o.alias) for o in lista]
    encontrada = obra_en_la_pregunta(texto, pseudo) or obra_en_la_pregunta(texto, obras_mitre)
    if not encontrada:
        return None
    nombre = encontrada[0].nombre
    dato = next((o for o in lista if o.obra == nombre), None)
    if dato is None:  # nombrada por la tabla de la Mitre: puede estar con otro alias en el listado
        dato = next((o for o in lista if set(o.alias) & set(encontrada[0].alias)), None)
    mitre = next((o for o in obras_mitre if o.nombre == nombre or set(o.alias) & set(encontrada[0].alias)), None)
    return {"obra": dato.obra if dato else nombre, "dato": dato, "mitre": mitre,
            "sucursal": hay_sucursal[0] if hay_sucursal else None}


# ---------------------------------------------------------------------------------------------------------
# Productos: la app todavía no tiene el stock (Edu, 2/12/2026). Se responde con las ofertas (OTC y de
# laboratorio) y, si no está, con la página web de La Esquina (siempre la nuestra).
# ---------------------------------------------------------------------------------------------------------

AVISO_OFERTAS = ("Respuesta que sale solo de las ofertas cargadas (OTC y de laboratorio): la app todavía no tiene "
                 "el stock de la sucursal.")
VERIFICAR_STOCK = "Verificar el stock en Zafiro."


def web_exacto(pregunta: str, lista: list[dict]) -> dict | None:
    """El producto de la web que es exactamente lo pedido, o None si hay dudas.

    Regla de Edu: precio e ID solo con la misma presentación. Tiene que tener todas las palabras y todos los
    números de la pregunta, y ser uno solo (si hay varios parecidos, no se elige ninguno).
    """
    pedidas = _palabras(pregunta)
    if not pedidas:
        return None
    numeros = [w for w in pedidas if w.isdigit()]
    candidatos = []
    for w in lista:
        nombre = _palabras(w.get("nombre", ""))
        if all(any(n.startswith(p) for n in nombre) for p in pedidas if not p.isdigit()) \
                and all(n in nombre for n in numeros):
            candidatos.append(w)
    return candidatos[0] if len(candidatos) == 1 else None


# ---------------------------------------------------------------------------------------------------------
# PAMI: no hay vademécum en archivo; se consulta la página de AlfaBeta de cada marca (lector/alfabeta.py).
# Si la presentación tiene "AF $..." (lo que paga el afiliado), PAMI la cubre.
# ---------------------------------------------------------------------------------------------------------

def pami(paginas: list, medicamento: str) -> tuple[str, list]:
    """("si" | "otra" | "no" | "sin_dato", [(marca, presentacion), ...]).

    Con números en la pregunta ("singulair 10") solo cuenta esa presentación (regla de Edu).
    """
    todas = [(m, p) for m in paginas if m for p in m.presentaciones]
    if not todas:
        return "sin_dato", []
    numeros = [w for w in _palabras(medicamento) if w.isdigit()]
    if numeros:
        iguales = [(m, p) for m, p in todas if all(n in _palabras(p.nombre) for n in numeros)]
        if not iguales:
            con_af = [(m, p) for m, p in todas if p.pami_af]
            return ("otra", con_af) if con_af else ("no", [])
        todas = iguales
    con_af = [(m, p) for m, p in todas if p.pami_af]
    return ("si", con_af) if con_af else ("no", [])
