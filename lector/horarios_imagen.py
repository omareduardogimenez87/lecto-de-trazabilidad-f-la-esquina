"""Lee la imagen del horario que manda Germán (planilla con PUESTO | NOMBRE Y APELLIDO | HORARIO) sin IA.

Cómo lee (27/12/2026): busca las líneas negras de la tabla, recorta cada casilla y le pasa Tesseract (OCR gratis)
casilla por casilla. El nombre se cruza con la gente que ya está en la tabla de horarios (así un "SABRINA SAYAGO"
mal leído igual se reconoce) y el horario se lee dos veces, de dos maneras: si las dos lecturas no dan lo mismo, la
fila queda marcada como DUDOSA. Nada se guarda sin que Omar revise la tabla.

Una imagen puede traer un solo día ("SABADO 26/12"), varios días juntos ("DEL 28/12 AL 31/12") o dos tablas una
debajo de la otra (sábado y domingo). Lo que no se pueda asegurar se marca; nunca se inventa.
"""
from __future__ import annotations

import io
import re
import unicodedata
from dataclasses import dataclass, field
from datetime import date, timedelta
from difflib import SequenceMatcher

from PIL import Image, ImageOps

from lector import imagen

try:  # Tesseract es opcional: si falta, la pantalla lo avisa
    import numpy as np
except Exception:  # pragma: no cover
    np = None

DIAS = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]
UMBRAL_SEGURO = 0.80  # parecido mínimo para dar un nombre por bueno
UMBRAL_DUDOSO = 0.55  # entre esto y lo de arriba se propone, marcado como dudoso
WHITELIST = "0123456789:AaYyHhSs. "


@dataclass
class FilaLeida:
    dias: list[date]          # a qué días corresponde (28/12 al 31/12 → 4 fechas)
    nombre_leido: str         # tal cual lo leyó el OCR
    persona: str              # como figura en la tabla de horarios ("" si no se reconoció)
    parecido: float           # qué tan seguro está del nombre (0 a 1)
    horario_leido: str        # texto crudo del horario
    horario: str              # normalizado: "9–13 / 18–22" ("" si no se pudo)
    observacion: str = ""
    dudas: list[str] = field(default_factory=list)

    @property
    def dudosa(self) -> bool:
        return bool(self.dudas)


@dataclass
class Lectura:
    filas: list[FilaLeida] = field(default_factory=list)
    titulo: str = ""
    avisos: list[str] = field(default_factory=list)

    @property
    def fechas(self) -> list[date]:
        return sorted({d for f in self.filas for d in f.dias})


def disponible() -> bool:
    return np is not None and imagen.ocr_disponible()


# ------------------------------------------------------------ texto
def plano(t: str) -> str:
    t = unicodedata.normalize("NFKD", str(t or ""))
    t = "".join(c for c in t if not unicodedata.combining(c)).lower()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", t).split())


def etiqueta_a_comparar(etiqueta: str) -> str:
    """'Edu (Omar Giménez)' → 'omar gimenez' · 'Fernanda Caro' → 'fernanda caro'."""
    m = re.search(r"\(([^)]*)\)", etiqueta)
    return plano(m.group(1) if m and "cubre" not in m.group(1).lower() else re.sub(r"\(.*?\)", "", etiqueta))


def reconocer(leido: str, candidatos: list[str]) -> tuple[str, float]:
    """(etiqueta de la tabla, parecido 0-1) de la persona que más se parece al nombre leído."""
    t = plano(leido)
    if not t:
        return "", 0.0
    mejor, mejor_p = "", 0.0
    for c in candidatos:
        ref = etiqueta_a_comparar(c)
        p = SequenceMatcher(None, t, ref).ratio()
        # mismas palabras en otro orden o con una letra de más
        pt, pr = sorted(t.split()), sorted(ref.split())
        p = max(p, SequenceMatcher(None, " ".join(pt), " ".join(pr)).ratio())
        if p > mejor_p:
            mejor, mejor_p = c, p
    return mejor, round(mejor_p, 2)


# ------------------------------------------------------------ horarios
_TRAMO = re.compile(r"(\d{1,2})(?:[:.](\d{2}))?\s*[aA]\s*(\d{1,2})(?:[:.](\d{2}))?")


def _hora(h: str, m: str | None, fin: bool = False) -> str | None:
    h, mm = int(h), int(m or 0)
    if h > 24 or mm > 59 or (h == 24 and mm):
        return None
    if h == 24:
        h = 0
    if fin and h == 0 and mm == 0:
        return "00"  # medianoche, como en la tabla ("15:30–00")
    return f"{h}" if mm == 0 else f"{h}:{mm:02d}"


def normalizar_horario(texto: str) -> str:
    """'10:00 A 14:00 Y 18:00 A 22:00 HS' → '10–14 / 18–22' · '9 a 13 y 18 a 22' → '9–13 / 18–22' ·
    '16:00 A 00 hs' → '16–00'. Devuelve '' si no se entiende o si una hora no tiene sentido."""
    t = re.sub(r"\bhs\b\.?", "", str(texto or ""), flags=re.I)
    t = re.sub(r"\s+[yY]\s+", " Y ", t.strip())
    tramos = []
    for h1, m1, h2, m2 in _TRAMO.findall(t):
        a, b = _hora(h1, m1), _hora(h2, m2, fin=True)
        if a is None or b is None:
            return ""
        tramos.append(f"{a}–{b}")
    # lo que sobra (fuera de los tramos y las "y") no tiene que traer números sueltos
    resto = _TRAMO.sub("", t)
    if re.search(r"\d", resto):
        return ""
    return " / ".join(tramos)


def _fecha_cercana(d: int, m: int, ref: date) -> date | None:
    """La fecha d/m del año que cae más cerca de `ref` (un horario de fin de año puede traer el 1/1 del año que viene)."""
    cand = []
    for y in (ref.year - 1, ref.year, ref.year + 1):
        try:
            cand.append(date(y, m, d))
        except ValueError:
            pass
    return min(cand, key=lambda x: abs((x - ref).days)) if cand else None


def _raro(horario: str) -> bool:
    """Un turno de menos de 2 o de más de 14 horas casi seguro es una lectura equivocada ('7–1' en vez de '7–15')."""
    for a, b in re.findall(r"(\d{1,2}(?::\d{2})?)–(\d{1,2}(?::\d{2})?)", horario):
        def mins(x):
            h, _, m = x.partition(":")
            return int(h) * 60 + int(m or 0)
        dur = mins(b) - mins(a)
        if dur <= 0:
            dur += 24 * 60
        if dur < 120 or dur > 14 * 60:
            return True
    return False


def _dia_a_dia(texto: str, ref: date) -> list[date]:
    """'SABADO 26/12' → [26/12] · 'DEL 28/12 AL 31/12 (01/01 no se trabaja)' → [28, 29, 30, 31]. Las fechas
    que aparecen entre paréntesis ('01/01 no se trabaja') no cuentan como días trabajados."""
    t = re.sub(r"\([^)]*\)", " ", texto)
    f = re.findall(r"(\d{1,2})\s*/\s*(\d{1,2})", t)
    out: list[date] = []
    for d, m in f:
        x = _fecha_cercana(int(d), int(m), ref)
        if x:
            out.append(x)
    if len(out) >= 2 and re.search(r"\bal\b", plano(t)):
        a, b = out[0], out[1]
        if 0 <= (b - a).days <= 10:
            return [a + timedelta(days=i) for i in range((b - a).days + 1)]
    return out[:1]


# ------------------------------------------------------------ la imagen
def _grupos(indices: list[int]) -> list[int]:
    out: list[list[int]] = []
    for i in indices:
        if out and i - out[-1][-1] <= 2:
            out[-1].append(i)
        else:
            out.append([i])
    return [(g[0] + g[-1]) // 2 for g in out]


def _abrir(datos: bytes) -> Image.Image:
    img = Image.open(io.BytesIO(datos))
    img = ImageOps.exif_transpose(img).convert("RGB")
    if img.width < 700:  # fotos chicas: más grandes leen mejor
        k = 700 / img.width
        img = img.resize((700, round(img.height * k)), Image.LANCZOS)
    return img


def _ocr(img: Image.Image, psm: int = 7, lista: str | None = None, escala: int = 4, umbral: int | None = None) -> str:
    import pytesseract
    g = ImageOps.autocontrast(img.convert("L"), cutoff=1)
    g = g.resize((g.width * escala, g.height * escala), Image.LANCZOS)
    if umbral is not None:
        g = g.point(lambda v: 255 if v > umbral else 0)
    g = ImageOps.expand(g, border=12, fill=255)
    cfg = f"--psm {psm}"
    if lista:
        cfg += f" -c tessedit_char_whitelist={lista.replace(' ', '') } -c preserve_interword_spaces=1"
    try:
        return " ".join(pytesseract.image_to_string(g, lang=_idioma(), config=cfg, timeout=20).split())
    except Exception:
        return ""


def _idioma() -> str:
    import pytesseract
    try:
        return "spa" if "spa" in pytesseract.get_languages() else "eng"
    except Exception:
        return "eng"


def _recorte(img: Image.Image, x0: int, y0: int, x1: int, y1: int, margen: int = 3) -> Image.Image:
    return img.crop((x0 + margen, y0 + margen, max(x0 + margen + 1, x1 - margen), max(y0 + margen + 1, y1 - margen)))


def _cuadricula(img: Image.Image) -> tuple[list[int], list[int]]:
    """Posición (en píxeles) de las líneas negras: columnas y filas de la tabla."""
    a = np.asarray(img.convert("L")).astype(int)
    alto, ancho = a.shape
    oscuro = a < 90
    # una línea de la tabla es una raya negra casi continua; las letras son rayas cortas
    def corrida(v) -> int:
        mejor = actual = 0
        for e in v:
            actual = actual + 1 if e else 0
            mejor = max(mejor, actual)
        return mejor
    cols = _grupos([x for x in range(ancho) if corrida(oscuro[:, x]) >= 0.25 * alto])
    # las filas se buscan solo de la columna de nombres para la derecha: PUESTO tiene casillas unidas
    x0 = cols[1] if len(cols) > 1 else ancho // 4
    banda = a[:, min(x0 + 4, ancho - 2):] < 90
    filas = _grupos([y for y in range(alto) if banda[y].mean() > 0.6])
    return cols, filas


def leer_imagen(datos: bytes, candidatos: list[str], hoy: date) -> Lectura:
    """Lee la imagen del horario. `candidatos` = la gente que figura en la tabla de horarios actual."""
    lec = Lectura()
    if not disponible():
        lec.avisos.append("El lector de imágenes (Tesseract) no está disponible en este equipo.")
        return lec
    try:
        img = _abrir(datos)
    except Exception as e:
        lec.avisos.append(f"No pude abrir la imagen: {e}")
        return lec
    cols, filas = _cuadricula(img)
    ancho, alto = img.size
    # bordes de columnas: se agrega el borde izquierdo si no se detectó
    bordes = sorted({0, *cols} | ({ancho - 1} if not cols or cols[-1] < ancho - 15 else set()))
    bordes = [b for i, b in enumerate(bordes) if i == 0 or b - bordes[i - 1] > 15]
    if len(bordes) < 4 or len(filas) < 3:
        lec.avisos.append("No encuentro la tabla en la imagen: tiene que verse completa, de frente y con las líneas negras.")
        return lec
    # PUESTO | NOMBRE | HORARIO | (OBSERVACIONES)
    c_nom, c_hor = (bordes[1], bordes[2]), (bordes[2], bordes[3])
    c_obs = (bordes[3], bordes[4]) if len(bordes) > 4 else None
    lineas = [0] + filas + ([alto - 1] if filas[-1] < alto - 10 else [])
    dias_actuales: list[date] = []
    for y0, y1 in zip(lineas, lineas[1:]):
        if y1 - y0 < 12:
            continue
        nombre_img = _recorte(img, c_nom[0], y0, c_nom[1], y1)
        nombre = _ocr(nombre_img)
        quien, par = reconocer(nombre, candidatos)
        horas_a = _ocr(_recorte(img, c_hor[0], y0, c_hor[1], y1), lista=WHITELIST)
        # fila de título (SABADO 26/12, DEL 28/12 AL 31/12): no es una persona
        titulo = _ocr(_recorte(img, c_nom[0], y0, ancho - 1, y1), psm=7)
        fechas = _dia_a_dia(titulo, hoy) if re.search(r"\d{1,2}\s*/\s*\d{1,2}", titulo) else []
        if not fechas and y0 == 0:
            fechas = _dia_a_dia(_ocr(_recorte(img, 0, y0, ancho - 1, y1)), hoy)
        es_titulo = bool(fechas) and par < UMBRAL_SEGURO
        es_persona = not es_titulo and par >= UMBRAL_DUDOSO and bool(re.search(r"\d", horas_a))
        if es_titulo:
            dias_actuales = fechas
            lec.titulo = (lec.titulo + " · " if lec.titulo else "") + titulo.strip()
            continue
        if not es_persona:
            if y0 > 0 and re.search(r"\d{1,2}\s*[aA]\s*\d{1,2}", horas_a) and len(plano(nombre)) >= 5:
                es_persona = True  # tiene horario pero no se reconoce el nombre: persona nueva, se muestra para revisar
            else:
                continue
        casilla = _recorte(img, c_hor[0], y0, c_hor[1], y1)
        horas_b = _ocr(casilla, lista=WHITELIST, escala=3, umbral=140)
        horas_c = _ocr(casilla, escala=5)
        h_a, h_b, h_c = (normalizar_horario(x) for x in (horas_a, horas_b, horas_c))
        # se da por bueno lo que coincide en al menos dos de las tres lecturas
        votos = [x for x in (h_a, h_b, h_c) if x]
        elegido = max(set(votos), key=votos.count) if votos else ""
        obs = _ocr(_recorte(img, c_obs[0], y0, c_obs[1], y1)) if c_obs else ""
        obs = obs if len(re.findall(r"[A-Za-zÁÉÍÓÚáéíóúñÑ]", obs)) >= 8 else ""
        dudas = []
        if not quien or par < UMBRAL_SEGURO:
            dudas.append("nombre dudoso" if quien else "persona nueva o nombre ilegible")
        if not elegido:
            dudas.append("horario ilegible")
        elif votos.count(elegido) < 2:
            dudas.append("las lecturas del horario no coinciden")
        elif _raro(elegido):
            dudas.append("horario poco común")
        lec.filas.append(FilaLeida(
            dias=list(dias_actuales), nombre_leido=nombre, persona=quien if par >= UMBRAL_DUDOSO else "", parecido=par,
            horario_leido=horas_a, horario=elegido, observacion=obs.strip(), dudas=dudas))
    if not lec.filas:
        lec.avisos.append("No pude leer ninguna fila de la imagen.")
    if any(not f.dias for f in lec.filas):
        lec.avisos.append("No pude leer la fecha de alguna fila: poné el día a mano.")
    return lec


# ------------------------------------------------------------ de lo leído a la tabla de horarios
SIN_DATO = "—"
CELDA_OK = re.compile(r"^(\d{1,2}(:\d{2})?–\d{1,2}(:\d{2})?)( / \d{1,2}(:\d{2})?–\d{1,2}(:\d{2})?)*$")
ESPECIALES = {"VAC", "FRANCO", "COMP", SIN_DATO}


def etiqueta_dia(d: date) -> str:
    return f"{DIAS[d.weekday()]} {d.day}"


def celda_valida(c: str) -> bool:
    c = (c or "").strip()
    return c.upper() in ESPECIALES or bool(CELDA_OK.match(c))


def armar_tabla(lecturas: list[Lectura], actuales: list[list[str]], inicio: date) -> tuple[list[list[str]], list[str], list[str]]:
    """(filas, avisos, dudas por fila): la tabla de 7 días desde `inicio`. Parte de la gente de la tabla actual (todos
    en '—'), pone los horarios leídos y suma como filas nuevas a las personas que no estaban. Fila = [persona, puesto,
    dia1..dia7]. Lo que la imagen no trae queda en '—'."""
    dias = [inicio + timedelta(days=i) for i in range(7)]
    filas = [[f[0], f[1]] + [SIN_DATO] * 7 for f in actuales]
    dudas = [""] * len(filas)
    avisos: list[str] = []
    fuera = set()
    for lec in lecturas:
        for f in lec.filas:
            if f.persona:
                i = next((k for k, r in enumerate(filas) if r[0] == f.persona), None)
            else:
                i = next((k for k, r in enumerate(filas) if plano(r[0]) == plano(f.nombre_leido)), None)
            if i is None:
                filas.append([f.nombre_leido.title() or "?", ""] + [SIN_DATO] * 7)
                dudas.append("")
                i = len(filas) - 1
            notas = []
            if f.dudas:
                notas.append(", ".join(f.dudas) + (f" (leyó «{f.horario_leido}»)" if "horario" in " ".join(f.dudas) else ""))
            hasta = None
            if f.observacion:
                m = re.search(r"vacaciones\s+hasta\s+(?:el\s+)?(\d{1,2})\s*/\s*(\d{1,2})", f.observacion, re.I)
                if m:
                    hasta = _fecha_cercana(int(m.group(1)), int(m.group(2)), inicio)
                notas.append(f"la imagen dice «{f.observacion}»" + (": puse VAC hasta esa fecha, revisalo" if hasta else ": revisá si es vacaciones (VAC)"))
            for d in f.dias:
                if d not in dias:
                    fuera.add(d)
                    continue
                k = dias.index(d)
                if filas[i][2 + k] != SIN_DATO and filas[i][2 + k] != f.horario:
                    notas.append(f"{etiqueta_dia(d)}: figura dos veces con horarios distintos")
                filas[i][2 + k] = "VAC" if hasta and d <= hasta else (f.horario or SIN_DATO)
            if notas:
                dudas[i] = (dudas[i] + " · " if dudas[i] else "") + " · ".join(notas)
    if fuera:
        avisos.append("Días de la imagen que quedan fuera de los 7 de la tabla: " + ", ".join(f"{d:%d/%m}" for d in sorted(fuera)) + ".")
    traidos = {d for lec in lecturas for f in lec.filas for d in f.dias}
    sin = [etiqueta_dia(d) for d in dias if d not in traidos]
    if sin:
        avisos.append("Las imágenes no traen horario de: " + ", ".join(sin) + ". Quedan en «—» (sin dato); si se trabaja, completalo en la tabla.")
    return filas, avisos, dudas
