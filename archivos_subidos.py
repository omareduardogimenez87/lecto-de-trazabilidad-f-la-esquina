"""Archivos periódicos que Omar sube desde la app (23/12/2026): lista de Zafiro, ofertas, proveedores...

Cada archivo se revisa antes de guardar, se guarda en la planilla de Google (así no se pierde al reiniciar la app;
en la PC, en registros/archivos/) y se deja también en su lugar de consultas/, donde ya lo leen todos los lectores.
Siempre queda la versión anterior para volver. Lo que no se subió nunca desde la app no tiene "fecha de carga":
no se inventa ninguna.

Nube: pestaña "Archivos subidos" (una fila por archivo: clave, fecha, quién, nombre, huella, resumen) y una pestaña
"Archivo <clave>" y otra "Archivo <clave> anterior" con el contenido comprimido en pedazos de una celda.
"""
from __future__ import annotations

import base64
import gzip
import hashlib
import io
import json
import os
import re
import time
import unicodedata
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Callable

import pandas as pd

from lector import registro

CONSULTAS = Path(__file__).resolve().parent / "consultas"
CARPETA_PC = registro.CARPETA / "archivos"
PEDAZO = 45000  # una celda de Google admite 50.000 caracteres
INDICE = "Archivos subidos"
COLUMNAS_INDICE = ["clave", "fecha", "quien", "nombre", "huella", "resumen"]
SEGUNDOS_SINCRONIZAR = 120
RELLENO = {1.82, 1.26, 1.0}  # precios de relleno de Zafiro (regla de Omar, 10-11/12): se descartan
MINIMO_ZAFIRO = 20000  # la lista completa tiene ~39.700 artículos: bastante menos es un archivo equivocado


@dataclass
class Revision:
    """Resultado de revisar un archivo subido. `datos` es lo que se guardaría (ya en el formato de consultas/)."""
    errores: list[str] = field(default_factory=list)
    avisos: list[str] = field(default_factory=list)
    resumen: list[str] = field(default_factory=list)  # qué trae y qué cambia
    datos: bytes = b""
    pide_vigencia: bool = False  # el archivo no trae fechas: Omar las pone en pantalla
    confirmar: str = ""  # si no está vacío, hay que tildar "guardar igual" antes de guardar

    @property
    def ok(self) -> bool:
        return not self.errores and bool(self.datos)


@dataclass
class Archivo:
    clave: str
    titulo: str
    icono: str
    destino: str  # nombre dentro de consultas/
    frecuencia: str
    cada_dias: int  # cada cuántos días toca de nuevo
    que_subir: str
    tipos: tuple[str, ...]
    revisar: Callable[..., Revision] | None  # None = tiene su propia pantalla (OSDOP)


# ------------------------------------------------------------ lector de tablas (Excel o CSV)
def _plano(t) -> str:
    t = "".join(c for c in unicodedata.normalize("NFD", str(t).lower()) if not unicodedata.combining(c))
    return " ".join(re.sub(r"[^a-z0-9]+", " ", t).split())


def _tabla(datos: bytes, nombre: str) -> pd.DataFrame:
    if nombre.lower().endswith((".xlsx", ".xlsm", ".xls")):
        return pd.read_excel(io.BytesIO(datos), dtype=str).fillna("")
    texto = datos.decode("utf-8-sig", errors="replace")
    primera = texto.split("\n", 1)[0]
    sep = max(";,\t", key=primera.count)
    return pd.read_csv(io.StringIO(texto), sep=sep, dtype=str, keep_default_na=False)


def _numero(valor) -> float | None:
    from tablero import numero
    return numero(valor)


def _columna(df: pd.DataFrame, *claves: str, exacto: bool = False) -> str | None:
    """La primera columna cuyo nombre (sin tildes ni signos) contiene alguna de las claves."""
    for clave in claves:
        for c in df.columns:
            p = _plano(c)
            if p == clave or (not exacto and re.search(rf"(^| ){re.escape(clave)}( |$)", p)):
                return c
    return None


def _dmy(iso: str) -> str:
    return f"{iso[8:10]}/{iso[5:7]}/{iso[:4]}"


def _fecha_iso(valor) -> str:
    from tablero import fecha
    d = fecha(valor)
    return d.isoformat() if d else ""


# ------------------------------------------------------------ Zafiro
ZAFIRO_COLUMNAS = ["ean", "precio", "fecha", "descripcion", "laboratorio", "id"]


def revisar_zafiro(datos: bytes, nombre: str, actual: bytes | None) -> Revision:
    """Lista de precios de venta de Zafiro Mitre (Excel o CSV) -> consultas/Zafiro_Precios.csv.
    Sirve el informe tal cual sale de Zafiro (código de barras, descripción, laboratorio, Pcio.Venta, fecha) o el
    CSV ya armado (ean, precio, fecha, descripcion, laboratorio, id)."""
    rev = Revision()
    try:
        df = _tabla(datos, nombre)
    except Exception as e:
        rev.errores.append(f"No pude leer el archivo: {e}")
        return rev
    c_ean = _columna(df, "ean", "codigo de barras", "codigo de barra", "cod barra", "barras", "barra")
    c_precio = _columna(df, "precio", "pcio")
    c_desc = _columna(df, "descripcion", "producto", "nombre")
    c_lab = _columna(df, "laboratorio", "laborat")
    c_fecha = _columna(df, "fecha")
    c_id = _columna(df, "id", exacto=True) or _columna(df, "codigo id", "codigo articulo", "cod articulo", "codigo art", "articulo")
    faltan = [n for n, c in (("código de barras", c_ean), ("precio", c_precio), ("descripción", c_desc)) if not c]
    if faltan:
        rev.errores.append("Este archivo no parece la lista de precios de Zafiro: no encuentro la columna de "
                           + ", ".join(faltan) + f". Columnas que veo: {', '.join(map(str, df.columns))[:200]}.")
        return rev
    filas, vistos, relleno, sin_precio = [], set(), 0, 0
    for _, f in df.iterrows():
        ean = re.sub(r"\D", "", str(f[c_ean]))
        if not ean:
            continue
        if ean in vistos:
            continue
        vistos.add(ean)
        p = _numero(f[c_precio])
        if p is not None and round(p, 2) in RELLENO:
            p, relleno = None, relleno + 1
        if p is None:
            sin_precio += 1
        filas.append({"ean": ean, "precio": "" if p is None else f"{p:.2f}",
                      "fecha": _fecha_iso(f[c_fecha]) if c_fecha else "",
                      "descripcion": str(f[c_desc]).strip() if c_desc else "",
                      "laboratorio": str(f[c_lab]).strip() if c_lab else "",
                      "id": re.sub(r"\D", "", str(f[c_id])) if c_id else ""})
    if len(filas) < MINIMO_ZAFIRO:
        rev.errores.append(f"Trae solo {len(filas)} artículos y la lista completa tiene unos 39.700. "
                           "Parece un archivo parcial o equivocado: no lo guardo.")
        return rev
    nuevo = pd.DataFrame(filas, columns=ZAFIRO_COLUMNAS)
    rev.datos = nuevo.to_csv(index=False).encode("utf-8")
    rev.resumen.append(f"**{len(nuevo):,}** artículos leídos (códigos de barras distintos).".replace(",", "."))
    rev.resumen.append(f"Sin precio válido: {sin_precio} (de esos, {relleno} eran precios de relleno 1,82 / 1,26 / 1,00).")
    if not c_id:
        rev.avisos.append("El archivo no trae el código interno (ID): las fichas quedarían sin ID.")
    if actual:
        try:
            ant = pd.read_csv(io.BytesIO(actual), dtype=str, keep_default_na=False).set_index("ean")
            nvo = nuevo.set_index("ean")
            comunes = nvo.index.intersection(ant.index)
            pa = pd.to_numeric(ant.loc[comunes, "precio"], errors="coerce")
            pn = pd.to_numeric(nvo.loc[comunes, "precio"], errors="coerce")
            sube, baja = int((pn > pa).sum()), int((pn < pa).sum())
            rev.resumen.append(f"Contra la lista cargada: **{len(nvo.index.difference(ant.index))}** artículos nuevos, "
                               f"**{len(ant.index.difference(nvo.index))}** que ya no figuran, **{sube}** subieron de precio "
                               f"y **{baja}** bajaron.")
            f_nueva = nuevo["fecha"].replace("", pd.NA).dropna().max()
            f_vieja = ant["fecha"].replace("", pd.NA).dropna().max()
            if pd.notna(f_nueva) and pd.notna(f_vieja):
                rev.resumen.append(f"Último cambio de precio en el archivo: {_dmy(f_nueva)} (la lista cargada llega al {_dmy(f_vieja)}).")
                if f_nueva < f_vieja:
                    rev.confirmar = ("⚠️ Esta lista es MÁS VIEJA que la que está cargada: los precios \"bajarían\" porque son de antes. "
                                     "Si la subís por error, pisás precios nuevos con viejos.")
            if len(ant) and len(nuevo) < 0.8 * len(ant):
                rev.avisos.append("Trae más de un 20% menos artículos que la lista actual: revisá que sea la completa.")
        except Exception:
            rev.avisos.append("No pude comparar con la lista anterior (se guarda igual).")
    return rev


# ------------------------------------------------------------ Excel de ofertas / proveedores
def _revisar_excel(datos: bytes, minimo_filas: int, buscar: tuple[str, ...], que: str) -> Revision:
    rev = Revision()
    try:
        from openpyxl import load_workbook
        libro = load_workbook(io.BytesIO(datos), read_only=True, data_only=True)
        hojas = libro.worksheets
        filas = [tuple(f) for f in hojas[0].iter_rows(values_only=True)]
    except Exception as e:
        rev.errores.append(f"No pude abrir el Excel: {e}")
        return rev
    texto = _plano(" ".join(str(c) for f in filas[:40] for c in f if c is not None))
    if len(filas) < minimo_filas:
        rev.errores.append(f"El Excel trae solo {len(filas)} filas: no parece {que}.")
    if buscar and not any(b in texto for b in buscar):
        rev.errores.append(f"No encuentro {' / '.join(buscar)} en las primeras filas: no parece {que}.")
    rev.datos = datos if not rev.errores else b""
    rev.resumen.append(f"Excel con {len(hojas)} solapa(s) y {len(filas)} filas en la primera.")
    return rev


# ------------------------------------------------------------ Ofertas OTC: el Excel tal como llega de comercial
TIPO_OTC = {"NEGOCIADO": "Negociado", "POR LIQUIDACION": "Por liquidación", "VALIDACION": "Se valida",
            "VALE SALUD": "Vale Salud: venta libre, para todos los clientes; en Zafiro se valida con los fidelizados de Mi Esquina"}


def _partir(d: str) -> tuple[str, str]:
    d = " ".join(str(d).split())
    if "|" in d:
        a, b = d.split("|", 1)
        return a.strip(), b.strip()
    w = d.split(" ")
    for i, x in enumerate(w):
        if re.search(r"[a-z]", x):
            if i > 0 and re.fullmatch(r"[\d.,]+", w[i - 1]) and re.match(r"(mg|g|ml|mcg)\b", x):
                i -= 1
            return " ".join(w[:i]), " ".join(w[i:])
    return d, ""


def _laboratorio(s) -> str:
    s = re.sub(r"\s+0$", "", str(s or "")).strip().replace("¢", "ó")
    s = " ".join(s.split())
    return {"Biosintex Retai0": "Biosintex", "GlaxoSmithKline0": "GlaxoSmithKline", "Opella Healthca0": "Opella Healthcare"}.get(s, s)


def es_otc_de_comercial(datos: bytes) -> bool:
    """True si es el Excel crudo de comercial (Id, Descripción, Cod. Barra, Proveedor, OFERTA, TIPO DE OFERTAS)."""
    from openpyxl import load_workbook
    fila = next(load_workbook(io.BytesIO(datos), read_only=True, data_only=True).worksheets[0].iter_rows(max_row=1, values_only=True), ())
    cols = [_plano(c) for c in fila]
    return "cod barra" in cols and "oferta" in cols and "hasta" not in cols


def convertir_otc(datos: bytes, desde: date, hasta: date) -> bytes:
    """Pasa el Excel de comercial al formato de consultas/Ofertas_OTC_completo.xlsx (el mismo de herramientas/convertir_ofertas_otc.py)."""
    from openpyxl import Workbook, load_workbook
    from openpyxl.styles import Font, PatternFill
    filas = [r for r in load_workbook(io.BytesIO(datos), data_only=True).worksheets[0].iter_rows(min_row=2, values_only=True) if r[1]]
    wb = Workbook()
    ws = wb.active
    ws.title = "Ofertas OTC"
    ws.append([f"OFERTAS OTC – FARMACIA LA ESQUINA (vigencia {desde:%d-%m} al {hasta:%d-%m})"])
    ws.append(['Celdas amarillas = precio regular a completar. "Paga el cliente" y "Precio por unidad" se calculan solas. Hasta nuevo aviso '
               'los 50% se muestran como -50% (no 2x1). Fuente: Excel "Ofertas Otc" de comercial. La nota dice el tipo de oferta del Excel.'])
    ws.append([])
    ws.append(["Id", "Producto", "Presentación", "Cod. Barra", "Laboratorio", "Oferta", "% Desc.", "Precio regular", "Unidades",
               "Paga el cliente", "Precio por unidad", "Desde", "Hasta", "Nota"])
    for c in ws[4]:
        c.font = Font(bold=True)
    amarillo = PatternFill("solid", fgColor="FFFF00")
    for r in filas:
        idp, desc, cod, prov, of, tipo = (list(r) + [None] * 6)[:6]
        prod, pres = _partir(desc)
        if isinstance(of, str) and of.replace(" ", "").lower() == "2x1":
            oferta, pct = "2x1", None
        elif of is not None and abs(float(of) - 0.5) < 0.005:
            oferta, pct = "2x1 / 50%", 0.5
        else:
            oferta, pct = "Descuento", float(of)
        n = ws.max_row + 1
        ws.append([idp, prod, pres, str(cod) if cod else None, _laboratorio(prov), oferta, pct, None,
                   f'=IF(OR(F{n}="2x1",F{n}="2x1 / 50%"),2,IF(F{n}="3x2",3,1))',
                   f'=IF(H{n}="","",IF(OR(F{n}="2x1",F{n}="2x1 / 50%"),H{n},IF(F{n}="3x2",H{n}*2,IF(F{n}="2da unidad",H{n}+H{n}*(1-G{n}),H{n}*(1-G{n})))))',
                   f'=IF(J{n}="","",J{n}/I{n})', datetime.combine(desde, datetime.min.time()),
                   datetime.combine(hasta, datetime.min.time()), TIPO_OTC.get(str(tipo).strip(), tipo)])
        ws[f"G{n}"].number_format = "0%"
        ws[f"H{n}"].fill = amarillo
        for k in "HJK":
            ws[f"{k}{n}"].number_format = '"$"#,##0.00'
        for k in "LM":
            ws[f"{k}{n}"].number_format = "dd/mm/yyyy"
    for k, w in zip("ABCDEFGHIJKLMN", [12, 38, 30, 16, 20, 12, 8, 14, 9, 14, 14, 11, 11, 18]):
        ws.column_dimensions[k].width = w
    salida = io.BytesIO()
    wb.save(salida)
    return salida.getvalue()


_VIGENCIA = re.compile(r"vigencia\D*\d{1,2}[-/]\d{1,2}\D+\d{1,2}[-/]\d{1,2}", re.I)


def _tiene_vigencia(datos: bytes) -> bool:
    from openpyxl import load_workbook
    filas = load_workbook(io.BytesIO(datos), read_only=True, data_only=True).worksheets[0].iter_rows(max_row=5, values_only=True)
    return any(_VIGENCIA.search(str(c or "")) for f in filas for c in f)


def con_vigencia(datos: bytes, desde: date, hasta: date, titulo: str) -> bytes:
    """Agrega arriba la fila "TITULO (vigencia dd-mm al dd-mm)" que lee el lector de ofertas del mes."""
    from openpyxl import load_workbook
    wb = load_workbook(io.BytesIO(datos))
    wb.worksheets[0].insert_rows(1)
    wb.worksheets[0]["A1"] = f"{titulo} (vigencia {desde:%d-%m} al {hasta:%d-%m})"
    salida = io.BytesIO()
    wb.save(salida)
    return salida.getvalue()


def _chequear_fechas(rev: Revision, vigencia) -> bool:
    if vigencia and vigencia[1] < vigencia[0]:
        rev.errores.append("La fecha \"hasta\" es anterior a la \"desde\".")
        return False
    return True


def revisar_ofertas_sucursales(datos: bytes, nombre: str, actual: bytes | None, vigencia=None) -> Revision:
    """Excel de ofertas de sucursales tal como llega de comercial. Si no trae la fila "vigencia dd-mm al dd-mm", se piden las fechas."""
    rev = Revision()
    try:
        tiene = _tiene_vigencia(datos)
    except Exception as e:
        rev.errores.append(f"No pude abrir el Excel: {e}")
        return rev
    if not tiene:
        if not vigencia:
            rev.pide_vigencia = True
            rev.resumen.append("Este Excel no trae las fechas de vigencia: poné desde cuándo y hasta cuándo valen las ofertas.")
            return rev
        if not _chequear_fechas(rev, vigencia):
            return rev
        datos = con_vigencia(datos, *vigencia, "OFERTAS SUCURSALES")
    rev = _revisar_excel(datos, 20, ("vigencia",), "el Excel de ofertas de sucursales")
    if rev.ok:
        _ofertas_comparar(rev, datos, actual, mes=True)
    return rev


def revisar_ofertas_otc(datos: bytes, nombre: str, actual: bytes | None, vigencia=None) -> Revision:
    """Excel de ofertas OTC tal como llega de comercial (se convierte solo) o ya convertido."""
    rev = Revision()
    try:
        crudo = es_otc_de_comercial(datos)
    except Exception as e:
        rev.errores.append(f"No pude abrir el Excel: {e}")
        return rev
    if crudo:
        if not vigencia:
            rev.pide_vigencia = True
            rev.resumen.append("Es el Excel de comercial: no trae fechas. Poné desde cuándo y hasta cuándo valen las ofertas.")
            return rev
        if not _chequear_fechas(rev, vigencia):
            return rev
        try:
            datos = convertir_otc(datos, *vigencia)
        except Exception as e:
            rev.errores.append(f"No pude convertir el Excel de comercial: {e}")
            return rev
        rev.resumen.append("Convertido del formato de comercial. Sin precios regulares: salen de Zafiro por código de barras.")
    rev2 = _revisar_excel(datos, 20, ("cod", "barra", "ean"), "el Excel de ofertas OTC")
    rev2.resumen = rev.resumen + rev2.resumen
    if rev2.ok:
        _ofertas_comparar(rev2, datos, actual, mes=False)
    return rev2


def _ofertas_comparar(rev: Revision, datos: bytes, actual: bytes | None, mes: bool) -> None:
    """Prueba el archivo con el lector real y cuenta ofertas; compara con el cargado."""
    from lector import ofertas

    def leer(b: bytes):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            ruta = Path(d) / "x.xlsx"
            ruta.write_bytes(b)
            return ofertas.leer_mes(ruta, hoy=date.today()) if mes else ofertas.leer(ruta)
    try:
        nuevas = leer(datos)
    except Exception as e:
        rev.errores.append(f"El lector de ofertas no pudo leer este Excel ({e}). No lo guardo.")
        rev.datos = b""
        return
    if not nuevas:
        rev.errores.append("El lector no encontró ninguna oferta en este Excel. No lo guardo.")
        rev.datos = b""
        return
    hasta = sorted({str(o.hasta) for o in nuevas if getattr(o, "hasta", None)})
    rev.resumen.append(f"**{len(nuevas)}** ofertas leídas" + (f"; vigencia hasta {hasta[-1]}." if hasta else "."))
    if actual:
        try:
            viejas = leer(actual)
            rev.resumen.append(f"Antes había {len(viejas)} ofertas.")
        except Exception:
            pass


def revisar_proveedores(datos: bytes, nombre: str, actual: bytes | None) -> Revision:
    rev = _revisar_excel(datos, 5, (), "el Excel de acciones de proveedores")
    if not rev.ok:
        return rev
    from lector import proveedores
    import tempfile
    try:
        with tempfile.TemporaryDirectory() as d:
            ruta = Path(d) / "x.xlsx"
            ruta.write_bytes(datos)
            lectura = proveedores.leer(ruta, date.today())
    except Exception as e:
        rev.errores.append(f"El lector de proveedores no pudo leer este Excel ({e}). No lo guardo.")
        rev.datos = b""
        return rev
    if not lectura.ofertas:
        rev.errores.append("El lector no encontró ninguna acción de proveedor en este Excel. No lo guardo.")
        rev.datos = b""
        return rev
    rev.resumen.append(f"**{len(lectura.ofertas)}** acciones de proveedores leídas.")
    return rev


# ------------------------------------------------------------ Padrón OSDOP (3 Excel, solo códigos cifrados)
def _filas_dbf(datos: bytes) -> list[dict]:
    """Lee un .dbf (dBase) y devuelve SOLO las columnas NROSDOP y DOC: nombres, domicilios y demás no se leen."""
    import struct
    n, largo_enc, largo_reg = struct.unpack("<xxxxIHH", datos[:12])
    campos, p, desde = [], 32, 1
    while datos[p] != 0x0D:
        nombre = datos[p:p + 11].split(b"\0")[0].decode("ascii", "replace").strip().upper()
        campos.append((nombre, desde, datos[p + 16]))
        desde += datos[p + 16]
        p += 32
    todos = {nombre: (d, l) for nombre, d, l in campos}
    pedidos = [c for c in ("NROSDOP", "DOC") if c in todos]
    filas = []
    for i in range(n):
        reg = datos[largo_enc + i * largo_reg: largo_enc + (i + 1) * largo_reg]
        if not reg or reg[0:1] == b"*":  # marcado como borrado
            continue
        filas.append({c: reg[todos[c][0]:todos[c][0] + todos[c][1]].decode("ascii", "ignore").strip() for c in pedidos})
    return filas


def _filas_osdop(datos: bytes) -> list[dict]:
    if datos[:2] != b"PK":  # Excel (.xlsx) empieza con "PK"; lo demás se lee como .dbf
        return _filas_dbf(datos)
    from openpyxl import load_workbook
    todas = list(load_workbook(io.BytesIO(datos), read_only=True, data_only=True).worksheets[0].iter_rows(values_only=True))
    if not todas:
        return []
    enc = [str(c or "").split(",")[0].strip().upper() for c in todas[0]]
    return [dict(zip(enc, f)) for f in todas[1:]]


def _tipo_osdop(nombre: str, filas: list[dict]) -> str:
    """'osdop', 'mono' (monotributo) o 'especial' (cobertura especial, sin DOC) según el archivo."""
    cols = set(filas[0]) if filas else set()
    if "DOC" not in cols:
        return "especial"
    return "mono" if "mono" in nombre.lower() else "osdop"


def revisar_osdop(archivos: list[tuple[str, bytes]], clave: str, mes: str, actual: bytes | None) -> Revision:
    """Arma el padrón de OSDOP del mes con los 3 Excel (afiliados, monotributistas y cobertura especial).
    Guarda solo un código cifrado de cada DNI (sin nombres, domicilios ni enfermedades)."""
    from lector import padron
    rev = Revision()
    if not clave:
        rev.errores.append("Falta la clave del padrón (padron_clave) en Secrets.")
        return rev
    if len(archivos) != 3:
        rev.errores.append(f"Subí los 3 Excel juntos (afiliados, monotributistas y cobertura especial); subiste {len(archivos)}.")
        return rev
    por_tipo: dict[str, list[dict]] = {}
    try:
        for nombre, datos in archivos:
            filas = _filas_osdop(datos)
            tipo = _tipo_osdop(nombre, filas)
            if tipo in por_tipo:
                rev.errores.append("Dos de los archivos parecen ser el mismo tipo. El de monotributistas tiene que llevar "
                                   "\"mono\" en el nombre.")
                return rev
            por_tipo[tipo] = filas
    except Exception as e:
        rev.errores.append(f"No pude leer uno de los Excel: {e}")
        return rev
    if set(por_tipo) != {"osdop", "mono", "especial"}:
        rev.errores.append("No reconozco los 3 archivos. Tienen que ser: afiliados (columna DOC), monotributistas "
                           "(columna DOC y \"mono\" en el nombre) y cobertura especial (sin DOC).")
        return rev
    nro_a_dni, listas = {}, {}
    for nombre_lista, tipo in (("OSDOP", "osdop"), ("OSDOP Monotributo", "mono")):
        cods = set()
        for f in por_tipo[tipo]:
            if f.get("DOC"):
                dni = str(int(float(f["DOC"])))
                nro_a_dni[str(f.get("NROSDOP") or "").split(".")[0]] = dni
                cods.add(padron.codigo(dni, clave))
        listas[nombre_lista] = sorted(cods)
    esp = set()
    for f in por_tipo["especial"]:
        dni = nro_a_dni.get(str(f.get("NROSDOP") or "").split(".")[0])
        if dni:
            esp.add(padron.codigo(dni, clave))
    listas["Cobertura especial"] = sorted(esp)
    if len(listas["OSDOP"]) < 1000:
        rev.errores.append(f"El padrón de afiliados trae solo {len(listas['OSDOP'])} DNI: parece incompleto. No lo guardo.")
        return rev
    mes = padron.normalizar_mes(mes)
    nuevo = {"mes": mes, "control": padron.control(clave), "cargado": padron.hoy_argentina(), "listas": listas}
    ant, vigente = {}, ""
    if actual:
        try:
            previo = json.loads(actual)
            ant = (previo.get("proximo") or previo).get("listas", {})
            vigente = previo.get("mes", "")
        except Exception:
            previo, ant = {}, {}
    futuro = padron._año_mes(mes) and padron._año_mes(mes) > padron._año_mes(padron.mes_en_curso())
    if futuro and ant:
        # Todavía no empezó ese mes: queda guardado y se activa solo cuando llegue; hoy sigue valiendo el actual.
        base = {k: v for k, v in previo.items() if k != "proximo"}
        rev.datos = json.dumps({**base, "proximo": nuevo}, ensure_ascii=False).encode("utf-8")
    else:
        rev.datos = json.dumps(nuevo, ensure_ascii=False).encode("utf-8")
    for nombre_lista, cods in listas.items():
        linea = f"**{nombre_lista}:** {len(cods)} DNI"
        if nombre_lista in ant:
            viejo = set(ant[nombre_lista])
            linea += f" · altas {len(set(cods) - viejo)} · bajas {len(viejo - set(cods))}"
        rev.resumen.append(linea)
    if futuro and ant:
        rev.resumen.append(f"Es el padrón de **{mes}**: la app lo usa recién desde que empiece ese mes; hasta entonces "
                           f"sigue valiendo el de {vigente}.")
    rev.resumen.append(f"Mes: {mes}. Se guardan solo códigos cifrados: no queda ningún DNI ni nombre.")
    return rev


# ------------------------------------------------------------ Horarios (desde imagen)
MD_BASE = CONSULTAS / "Base_Consultas_Mostrador_Mitre.md"
_DIAS_LARGO = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]


def _bloque_21(texto: str) -> tuple[int, int]:
    ini = texto.index("### 2.1 Período vigente")
    fin = texto.index("### 2.2", ini)
    return ini, fin


def bloque_horario_actual() -> bytes | None:
    if not MD_BASE.exists():
        return None
    t = MD_BASE.read_text(encoding="utf-8")
    try:
        i, f = _bloque_21(t)
    except ValueError:
        return None
    return t[i:f].encode("utf-8")


def _inicio_periodo(bloque: str) -> date | None:
    m = re.search(r"Per[ií]odo:\**\s*[^\n]*?(\d{1,2})/(\d{1,2})/(\d{4})", bloque)
    return date(int(m.group(3)), int(m.group(2)), int(m.group(1))) if m else None


def armar_bloque(filas: list[list[str]], inicio: date, cargado: date, fuente: str, feriados: str, notas: list[str]) -> str:
    dias = [inicio + timedelta(days=i) for i in range(7)]
    fin = dias[-1]
    from lector.horarios_imagen import etiqueta_dia
    cab = "| Persona | Puesto | " + " | ".join(etiqueta_dia(d) for d in dias) + " |"
    lineas = [
        "### 2.1 Período vigente", "",
        f"- **Período:** {_DIAS_LARGO[inicio.weekday()]} {inicio:%d/%m/%Y} al {_DIAS_LARGO[fin.weekday()]} {fin:%d/%m/%Y}",
        f"- **Cargado el:** {cargado:%d/%m/%Y}",
        f"- **Fuente:** {fuente}",
        f"- **Feriados en el período:** {feriados.strip() or 'ninguno'}",
        "- **Leyenda:** `—` = no figura en el horario de ese día (franco o no programado). `VAC` = vacaciones. `COMP` = franco compensatorio.",
        "", cab, "|---|---|" + "---|" * 7,
    ]
    for f in filas:
        lineas.append("| " + " | ".join(c.strip().replace("|", "/") for c in f) + " |")
    lineas += ["", "**Notas de esta semana:**"] + [f"- {n}" for n in notas if n.strip()]
    lineas += ["", "> Si el horario de Germán trae personas que no están en la tabla, se agregan como filas nuevas.", "", ""]
    return "\n".join(lineas)


def aplicar_horarios(datos: bytes, fecha: datetime | None = None, forzar: bool = False) -> bool:
    """Reemplaza SOLO la sección 2.1 de la base de consultas por el bloque guardado (si es de un período igual o más
    nuevo que el que está), sube la fecha `actualizado:` y deja una fila en el registro (una sola vez)."""
    nuevo = datos.decode("utf-8")
    texto = MD_BASE.read_text(encoding="utf-8")
    i, f = _bloque_21(texto)
    ini_nuevo, ini_viejo = _inicio_periodo(nuevo), _inicio_periodo(texto[i:f])
    if ini_nuevo is None or (not forzar and ini_viejo and ini_nuevo < ini_viejo):
        return False
    if texto[i:f] == nuevo:
        return True
    texto = texto[:i] + nuevo + texto[f:]
    cuando = fecha or datetime.now()
    texto = re.sub(r"^actualizado: .*$", f"actualizado: {cuando:%Y-%m-%d}", texto, count=1, flags=re.M)
    m = re.search(r"Per[ií]odo:\**\s*(.+)", nuevo)
    fila = f"| {cuando:%d/%m/%Y} | Horario cargado desde la app (imagen revisada): {m.group(1).strip() if m else ''} | Omar |"
    if fila not in texto:
        lineas = texto.rstrip("\n").split("\n")
        ultima = max((k for k, l in enumerate(lineas) if l.startswith("| ")), default=None)
        if ultima is not None:
            lineas.insert(ultima + 1, fila)
            texto = "\n".join(lineas) + "\n"
    tmp = MD_BASE.with_suffix(".md.tmp")
    tmp.write_text(texto, encoding="utf-8")
    os.replace(tmp, MD_BASE)
    return True


def revisar_horarios(filas: list[list[str]], inicio: date, fuente: str, feriados: str, notas: list[str], actual: bytes | None) -> Revision:
    """Revisa la tabla de horarios ya corregida por Omar y arma el bloque 2.1 que se guardaría."""
    from lector.horarios_imagen import celda_valida, etiqueta_dia, SIN_DATO
    rev = Revision()
    dias = [inicio + timedelta(days=i) for i in range(7)]
    nombres = [f[0].strip() for f in filas if f and f[0].strip()]
    if len(set(nombres)) != len(nombres):
        rev.errores.append("Hay una persona repetida en la tabla.")
    for f in filas:
        if not f or not f[0].strip():
            continue
        if len(f) != 9:
            rev.errores.append(f"La fila de {f[0]} no tiene los 7 días.")
            continue
        for d, c in zip(dias, f[2:]):
            if not celda_valida(c):
                rev.errores.append(f"{f[0]} · {etiqueta_dia(d)}: «{c}» no se entiende. Usá 9–13 / 18–22, VAC, FRANCO o —.")
    con_horario = sum(1 for f in filas if any(c.strip() not in ("", SIN_DATO, "VAC", "FRANCO", "COMP") for c in f[2:]))
    if con_horario < 5:
        rev.errores.append(f"Solo {con_horario} personas tienen algún horario: parece incompleto. No lo guardo.")
    if rev.errores:
        return rev
    limpias = [[c.strip() or SIN_DATO if i >= 2 else c.strip() for i, c in enumerate(f)] for f in filas if f and f[0].strip()]
    bloque = armar_bloque(limpias, inicio, date.today(), fuente, feriados, notas)
    rev.datos = bloque.encode("utf-8")
    rev.resumen.append(f"**Período:** {inicio:%d/%m/%Y} al {dias[-1]:%d/%m/%Y} · {con_horario} personas con horario")
    previo = _inicio_periodo(actual.decode("utf-8")) if actual else None
    if previo and previo > inicio:
        rev.confirmar = f"Este período empieza el {inicio:%d/%m} y ya hay cargado uno más nuevo (desde el {previo:%d/%m})."
    elif previo and previo == inicio:
        rev.avisos.append("Reemplaza el horario de este mismo período.")
    return rev


ARCHIVOS: dict[str, Archivo] = {a.clave: a for a in (
    Archivo("zafiro", "Lista de precios de Zafiro", "💲", "Zafiro_Precios.csv", "cuando hay lista nueva", 30,
            "La lista de precios de venta de Zafiro Mitre (Excel o CSV, completa).", ("xlsx", "xls", "csv"), revisar_zafiro),
    Archivo("ofertas_sucursales", "Ofertas de sucursales", "🏷️", "Ofertas_Mes_Sucursales.xlsx", "cada quincena", 15,
            "El Excel de descuentos comerciales de comercial, tal como llega (si no trae fechas, las ponés).", ("xlsx",),
            revisar_ofertas_sucursales),
    Archivo("ofertas_otc", "Ofertas OTC", "💊", "Ofertas_OTC_completo.xlsx", "cada mes", 30,
            "El Excel de ofertas OTC de comercial, tal como llega (después ponés las fechas).", ("xlsx",), revisar_ofertas_otc),
    Archivo("proveedores", "Acciones de proveedores", "🧴", "Acciones_Proveedores_Mes.xlsx", "cada mes", 30,
            "El Excel con una solapa por proveedor (Loreal, Isdin, Cetaphil...).", ("xlsx",), revisar_proveedores),
    Archivo("osdop", "Padrón de OSDOP", "🪪", "padron_osdop.json", "cada mes", 30,
            "Los 3 archivos del mes juntos (.dbf o Excel): afiliados, monotributistas (con \"mono\" en el nombre) y cobertura especial.",
            ("dbf", "xlsx"), None),
    Archivo("horarios", "Horarios del personal", "🗓️", "Base_Consultas_Mostrador_Mitre.md", "cada semana", 7,
            "La imagen que manda Germán con el horario (una o varias). La app la lee y vos revisás la tabla antes de guardar.",
            ("png", "jpg", "jpeg", "webp"), None),
)}


# ------------------------------------------------------------ almacenamiento
def _huella(datos: bytes) -> str:
    return hashlib.sha256(datos).hexdigest()[:16]


def _empaquetar(datos: bytes) -> list[str]:
    texto = base64.b64encode(gzip.compress(datos, 6)).decode("ascii")
    return [texto[i:i + PEDAZO] for i in range(0, len(texto), PEDAZO)] or [""]


def _desempaquetar(pedazos: list[str]) -> bytes:
    return gzip.decompress(base64.b64decode("".join(pedazos)))


def _libro():
    return registro._planilla.spreadsheet if registro._planilla is not None else None


def _pestana(titulo: str, crear: bool = False):
    libro = _libro()
    hoja = registro._hoja_por_titulo(libro, titulo)
    if hoja is None and crear:
        hoja = registro._nueva_pestana(libro, title=titulo, rows=100, cols=2)
    return hoja


def _escribir_pestana(titulo: str, datos: bytes) -> None:
    hoja = _pestana(titulo, crear=True)
    pedazos = _empaquetar(datos)
    hoja.clear()
    if len(pedazos) > hoja.row_count:
        hoja.add_rows(len(pedazos) - hoja.row_count)
    hoja.update([[p] for p in pedazos], "A1", value_input_option="RAW")


def _leer_pestana(titulo: str) -> bytes | None:
    hoja = _pestana(titulo)
    if hoja is None:
        return None
    pedazos = [p for p in hoja.col_values(1) if p]
    return _desempaquetar(pedazos) if pedazos else None


def _indice() -> dict[str, dict]:
    """Una fila por archivo: lo último que se subió desde la app."""
    if registro._planilla is None:
        ruta = CARPETA_PC / "indice.json"
        return json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else {}
    hoja = _pestana(INDICE)
    if hoja is None:
        return {}
    valores = hoja.get_all_values()
    return {f[0]: dict(zip(COLUMNAS_INDICE, f)) for f in valores[1:] if f and f[0]}


def _guardar_indice(indice: dict[str, dict]) -> None:
    if registro._planilla is None:
        CARPETA_PC.mkdir(parents=True, exist_ok=True)
        (CARPETA_PC / "indice.json").write_text(json.dumps(indice, ensure_ascii=False, indent=1), encoding="utf-8")
        return
    hoja = _pestana(INDICE, crear=True)
    filas = [COLUMNAS_INDICE] + [[str(f.get(c, "")) for c in COLUMNAS_INDICE] for f in indice.values()]
    hoja.clear()
    hoja.update(filas, "A1", value_input_option="RAW")


def _poner_en_consultas(a: Archivo, datos: bytes, fecha: datetime | None = None) -> None:
    if a.clave == "horarios":
        aplicar_horarios(datos, fecha)  # solo reemplaza la sección 2.1 del archivo, no todo
        return
    destino = CONSULTAS / a.destino
    tmp = destino.with_suffix(destino.suffix + ".tmp")
    tmp.write_bytes(datos)
    os.replace(tmp, destino)
    if fecha:
        t = fecha.timestamp()
        os.utime(destino, (t, t))


def actual(clave: str) -> bytes | None:
    """Lo que está cargado ahora (el archivo de consultas/)."""
    if clave == "horarios":
        return bloque_horario_actual()
    ruta = CONSULTAS / ARCHIVOS[clave].destino
    return ruta.read_bytes() if ruta.exists() else None


def _guardar_version(clave: str, sufijo: str, datos: bytes) -> None:
    if registro._planilla is None:
        CARPETA_PC.mkdir(parents=True, exist_ok=True)
        (CARPETA_PC / f"{clave}{sufijo}.bin").write_bytes(datos)
    else:
        _escribir_pestana(f"Archivo {clave}{' anterior' if sufijo else ''}", datos)


def _leer_version(clave: str, sufijo: str) -> bytes | None:
    if registro._planilla is None:
        ruta = CARPETA_PC / f"{clave}{sufijo}.bin"
        return ruta.read_bytes() if ruta.exists() else None
    return _leer_pestana(f"Archivo {clave}{' anterior' if sufijo else ''}")


def hay_anterior(clave: str) -> bool:
    if registro._planilla is None:
        return (CARPETA_PC / f"{clave}_anterior.bin").exists()
    return _pestana(f"Archivo {clave} anterior") is not None


def guardar(clave: str, rev: Revision, nombre: str, quien: str) -> None:
    """Guarda lo revisado: el cargado pasa a "anterior", lo nuevo queda en la planilla y en consultas/."""
    if not rev.ok:
        raise ValueError("El archivo no pasó la revisión.")
    a = ARCHIVOS[clave]
    previo = actual(clave)
    if previo:
        _guardar_version(clave, "_anterior", previo)
    _guardar_version(clave, "", rev.datos)
    ahora = registro.ahora()
    indice = _indice()
    indice[clave] = {"clave": clave, "fecha": ahora.strftime("%Y-%m-%d %H:%M"), "quien": quien, "nombre": nombre,
                     "huella": _huella(rev.datos), "resumen": (rev.resumen[0] if rev.resumen else "").replace("**", "")}
    _guardar_indice(indice)
    if clave == "horarios":
        aplicar_horarios(rev.datos, ahora, forzar=True)  # ya lo revisó Omar (y confirmó si era un período más viejo)
    else:
        _poner_en_consultas(a, rev.datos, ahora)
    _aplicado[clave] = indice[clave]["huella"]
    limpiar()


def volver_a_anterior(clave: str, quien: str) -> bool:
    """Deja como cargado el archivo anterior (y el actual pasa a ser el "anterior", por si fue un error)."""
    anterior = _leer_version(clave, "_anterior")
    if not anterior:
        return False
    previo = actual(clave)
    if previo:
        _guardar_version(clave, "_anterior", previo)
    _guardar_version(clave, "", anterior)
    indice = _indice()
    ahora = registro.ahora()
    indice[clave] = {"clave": clave, "fecha": ahora.strftime("%Y-%m-%d %H:%M"), "quien": quien,
                     "nombre": "(versión anterior restaurada)", "huella": _huella(anterior), "resumen": ""}
    _guardar_indice(indice)
    if clave == "horarios":
        aplicar_horarios(anterior, ahora, forzar=True)
    else:
        _poner_en_consultas(ARCHIVOS[clave], anterior, ahora)
    _aplicado[clave] = indice[clave]["huella"]
    limpiar()
    return True


# ------------------------------------------------------------ al abrir la app (nube)
_aplicado: dict[str, str] = {}
_ultima: dict = {"t": 0.0, "indice": {}}


def limpiar() -> None:
    _ultima.update(t=0.0, indice={})


def sincronizar(forzar: bool = False) -> None:
    """En la nube, cada reinicio arranca con los archivos del repositorio. Si Omar subió uno más nuevo desde la app,
    se baja de la planilla y se pone en consultas/ antes de que lo lean los lectores. Cada 2 minutos como mucho."""
    if registro._planilla is None:
        return
    if not forzar and time.time() - _ultima["t"] < SEGUNDOS_SINCRONIZAR:
        return
    _ultima["t"] = time.time()
    try:
        indice = _indice()
    except Exception:
        return
    _ultima["indice"] = indice
    for clave, fila in indice.items():
        a = ARCHIVOS.get(clave)
        if not a or _aplicado.get(clave) == fila.get("huella"):
            continue
        try:
            datos = _leer_version(clave, "")
            if datos and _huella(datos) == fila.get("huella"):
                fecha = datetime.strptime(fila["fecha"], "%Y-%m-%d %H:%M")
                _poner_en_consultas(a, datos, fecha)
                _aplicado[clave] = fila["huella"]
        except Exception:
            continue


def ultima_carga(clave: str) -> dict | None:
    """{'fecha': datetime, 'quien': ..., 'nombre': ...} o None si nunca se subió desde la app."""
    fila = (_ultima["indice"] or _indice()).get(clave)
    if not fila or not fila.get("fecha"):
        return None
    try:
        return {**fila, "fecha": datetime.strptime(fila["fecha"], "%Y-%m-%d %H:%M")}
    except ValueError:
        return None


def estado(clave: str, hoy: date | None = None) -> tuple[str, str]:
    """('verde'|'naranja'|'rojo'|'gris', texto 'Actualizado el dd/mm/aaaa' o 'Todavía no se cargó desde la app')."""
    hoy = hoy or registro.ahora().date()
    u = ultima_carga(clave)
    if not u:
        return "gris", "Todavía no se subió desde la app (sigue la versión que ya estaba cargada)."
    dias = (hoy - u["fecha"].date()).days
    a = ARCHIVOS[clave]
    texto = f"Actualizado el {u['fecha']:%d/%m/%Y} por {u['quien']}"
    if dias >= a.cada_dias:
        return "rojo", texto + f" · hace {dias} días: toca de nuevo"
    if dias >= a.cada_dias - 5:
        return "naranja", texto + f" · toca en {a.cada_dias - dias} días"
    return "verde", texto


def etiqueta(clave: str, hoy: date | None = None) -> str:
    """Título del botón cerrado: punto de color + nombre + 'Actualizado el dd/mm/aaaa' (o 'sin fecha de carga')."""
    a = ARCHIVOS[clave]
    color, _ = estado(clave, hoy)
    punto = {"verde": "🟢", "naranja": "🟠", "rojo": "🔴", "gris": "⚪"}[color]
    u = ultima_carga(clave)
    cuando = f"Actualizado el {u['fecha']:%d/%m/%Y}" if u else "sin fecha de carga"
    return f"{punto} {a.icono} {a.titulo} · {cuando}"
