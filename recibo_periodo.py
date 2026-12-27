"""Lee SOLO el período (mes y año) de un recibo de sueldo subido en el chat (Edu, 27/12/2026). Todo pasa por el lector de texto que ya
tiene la app (Tesseract para fotos y capturas, texto del PDF); nada se manda a un servicio de afuera y el resto del texto no se
guarda ni se muestra: de acá sale únicamente (año, mes). Con el CUIL o la cuenta tapados anda igual: no se usan."""

import io
import re
import unicodedata

MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
_M = "|".join(MESES + ["setiembre"])


def _sin(t: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")


def periodos_en_texto(texto: str) -> list[tuple[int, int]]:
    """Los períodos liquidados que nombra el texto, el más probable primero: busca cerca de 'período / liquidación / mes'
    y NO toma la fecha de pago, de ingreso ni de depósito. Sin duplicados."""
    u = _sin(texto)
    hallados: list[tuple[int, int]] = []

    def anotar(a: int, m: int) -> None:
        if 1 <= m <= 12 and 2000 <= a <= 2100 and (a, m) not in hallados:
            hallados.append((a, m))
    # se sacan las fechas que NO son el período: de pago, de ingreso, de depósito, de nacimiento
    u = re.sub(r"fecha\s+(?:de\s+)?(?:pago|ingreso|deposito|egreso|nacimiento|alta|baja)[^\n\d]{0,12}[\d/.\-]+", " ", u)
    for linea in re.split(r"\n+", u):
        if re.search(r"fecha de (?:pago|ingreso|deposito|egreso|nacimiento)|lugar de pago|depositad|cuil|c\.u\.i\.l", linea) and not re.search(r"periodo|liquidacion", linea):
            continue
        if not re.search(r"periodo|liquidacion|\bmes\b|remuneracion", linea):
            continue
        # rango "01/12/2026 al 31/12/2026": vale el mes del final
        for m in re.finditer(r"\d{1,2}[/\-.](\d{1,2})[/\-.](\d{4})\s*(?:al|a|-|hasta)\s*(\d{1,2})[/\-.](\d{1,2})[/\-.](\d{4})", linea):
            anotar(int(m.group(5)), int(m.group(4)))
        for m in re.finditer(rf"({_M})\s*(?:de|del)?\s*(\d{{4}})", linea):
            anotar(int(m.group(2)), (MESES + ["septiembre"]).index("septiembre" if m.group(1) == "setiembre" else m.group(1)) + 1)
        for m in re.finditer(r"(?<!\d)(\d{1,2})\s*[/\-]\s*(\d{4})(?!\d)", linea):
            anotar(int(m.group(2)), int(m.group(1)))
        for m in re.finditer(r"(\d{4})\s*[/\-]\s*(\d{1,2})(?!\d)", linea):
            anotar(int(m.group(1)), int(m.group(2)))
    return hallados


def texto_de(datos: bytes, nombre: str = "") -> str:
    """El texto del archivo: del PDF directo, o por OCR si es una foto o captura. Vacío si no se puede leer."""
    if (nombre or "").lower().endswith(".pdf") or datos[:4] == b"%PDF":
        try:
            from pypdf import PdfReader
            return "\n".join((p.extract_text() or "") for p in PdfReader(io.BytesIO(datos)).pages[:2])
        except Exception:
            return ""
    try:
        from lector.imagen import abrir, leer_texto, ocr_disponible
        if not ocr_disponible():
            return ""
        return "\n".join(leer_texto(abrir(io.BytesIO(datos)), rapido=True))
    except Exception:
        return ""


def periodo_del_recibo(datos: bytes, nombre: str = "") -> list[tuple[int, int]]:
    """[(año, mes), ...] del recibo, el más probable primero; vacío si no se entendió."""
    return periodos_en_texto(texto_de(datos, nombre))
