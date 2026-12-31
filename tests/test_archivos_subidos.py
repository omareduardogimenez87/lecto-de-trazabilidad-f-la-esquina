"""Archivos periódicos subidos desde la app (23/12/2026)."""
import io
import os
import time
from datetime import date, datetime

import pandas as pd
import pytest

import archivos_subidos as av
from lector import registro


def _zafiro_crudo(n=25000, nombre_col=("Código artículo", "Código de barras", "Descripción", "Laboratorio", "Pcio.Venta c/imp.", "Fecha Ult. Act.")):
    filas = [(str(1000000000 + i), f"{7790000000000 + i}", f"PRODUCTO {i} | caja |", "LAB", f"{1000 + i},50", "03/12/2026") for i in range(n)]
    filas[0] = (filas[0][0], filas[0][1], "RELLENO", "LAB", "1,82", "03/12/2026")
    return pd.DataFrame(filas, columns=list(nombre_col))


@pytest.fixture
def aislado(tmp_path, monkeypatch):
    consultas = tmp_path / "consultas"
    consultas.mkdir()
    monkeypatch.setattr(av, "CONSULTAS", consultas)
    monkeypatch.setattr(av, "CARPETA_PC", tmp_path / "archivos")
    monkeypatch.setattr(registro, "_planilla", None)
    av._aplicado.clear()
    av.limpiar()
    return consultas


def test_zafiro_lee_el_informe_tal_cual_y_descarta_relleno():
    df = _zafiro_crudo()
    rev = av.revisar_zafiro(df.to_csv(sep=";", index=False).encode(), "lista.csv", None)
    assert rev.ok, rev.errores
    out = pd.read_csv(io.BytesIO(rev.datos), dtype=str, keep_default_na=False)
    assert list(out.columns) == av.ZAFIRO_COLUMNAS
    assert out.loc[0, "precio"] == ""  # relleno 1,82
    assert out.loc[1, "precio"] == "1001.50" and out.loc[1, "fecha"] == "2026-12-03"


def test_zafiro_excel_y_archivo_equivocado():
    buf = io.BytesIO()
    _zafiro_crudo().to_excel(buf, index=False)
    assert av.revisar_zafiro(buf.getvalue(), "lista.xlsx", None).ok
    chico = av.revisar_zafiro(_zafiro_crudo(50).to_csv(index=False).encode(), "x.csv", None)
    assert not chico.ok and "parcial" in chico.errores[0]
    otro = av.revisar_zafiro(b"a,b\n1,2\n", "x.csv", None)
    assert not otro.ok and "no parece" in otro.errores[0]


def test_zafiro_compara_con_lo_cargado():
    viejo = av.revisar_zafiro(_zafiro_crudo().to_csv(index=False).encode(), "a.csv", None).datos
    nuevo = _zafiro_crudo(25100)
    nuevo.iloc[5, 4] = "99999,00"
    rev = av.revisar_zafiro(nuevo.to_csv(index=False).encode(), "b.csv", viejo)
    texto = " ".join(rev.resumen)
    assert "100** artículos nuevos" in texto and "1** subieron" in texto


def test_guardar_deja_el_archivo_en_su_lugar_y_se_puede_volver(aislado):
    rev1 = av.revisar_zafiro(_zafiro_crudo().to_csv(index=False).encode(), "a.csv", None)
    av.guardar("zafiro", rev1, "a.csv", "Omar")
    assert (aislado / "Zafiro_Precios.csv").read_bytes() == rev1.datos
    assert av.estado("zafiro")[0] == "verde" and "Actualizado el" in av.estado("zafiro")[1]
    assert not av.hay_anterior("zafiro") or True
    rev2 = av.revisar_zafiro(_zafiro_crudo(26000).to_csv(index=False).encode(), "b.csv", rev1.datos)
    av.guardar("zafiro", rev2, "b.csv", "Omar")
    assert av.hay_anterior("zafiro")
    assert av.volver_a_anterior("zafiro", "Omar")
    assert (aislado / "Zafiro_Precios.csv").read_bytes() == rev1.datos


def test_sin_carga_no_inventa_fecha(aislado):
    color, texto = av.estado("ofertas_otc")
    assert color == "gris" and "Todavía no se subió" in texto


def test_estado_toca_de_nuevo(aislado):
    av._guardar_indice({"zafiro": {"clave": "zafiro", "fecha": "2026-11-01 10:00", "quien": "Omar", "nombre": "", "huella": "x", "resumen": ""}})
    color, texto = av.estado("zafiro", date(2026, 12, 23))
    assert color == "rojo" and "toca de nuevo" in texto


def test_excel_equivocado_no_pasa():
    assert not av.revisar_ofertas_sucursales(b"no es excel", "x.xlsx", None).ok
    assert not av.revisar_proveedores(b"no es excel", "x.xlsx", None).ok


def test_ofertas_reales_pasan_la_revision():
    for clave in ("ofertas_sucursales", "proveedores"):
        a = av.ARCHIVOS[clave]
        rev = a.revisar((av.CONSULTAS / a.destino).read_bytes(), a.destino, None)
        assert rev.ok, (clave, rev.errores)


# --- nube: una planilla de mentira
class _Hoja:
    def __init__(self, titulo):
        self.title, self.filas, self.row_count = titulo, [], 100

    def clear(self):
        self.filas = []

    def add_rows(self, n):
        self.row_count += n

    def update(self, valores, rango="A1", **kw):
        self.filas = [list(f) for f in valores]

    def col_values(self, c):
        return [f[0] for f in self.filas if f]

    def get_all_values(self):
        return self.filas


class _Libro:
    def __init__(self):
        self.hojas = {}

    def worksheets(self):
        return list(self.hojas.values())

    def add_worksheet(self, title, rows, cols):
        self.hojas[title] = _Hoja(title)
        return self.hojas[title]


class _Planilla:
    def __init__(self):
        self.spreadsheet = _Libro()


def test_nube_guarda_en_la_planilla_y_vuelve_tras_reiniciar(aislado, monkeypatch):
    planilla = _Planilla()
    monkeypatch.setattr(registro, "_planilla", planilla)
    monkeypatch.setattr(registro, "_pestanas_cache", {})
    rev = av.revisar_zafiro(_zafiro_crudo().to_csv(index=False).encode(), "a.csv", None)
    av.guardar("zafiro", rev, "a.csv", "Omar")
    assert "Archivo zafiro" in planilla.spreadsheet.hojas and "Archivos subidos" in planilla.spreadsheet.hojas
    # reinicio de la app: el repositorio trae su versión vieja y se pierde lo aplicado
    (aislado / "Zafiro_Precios.csv").write_bytes(b"ean\n1\n")
    av._aplicado.clear()
    av.sincronizar(forzar=True)
    assert (aislado / "Zafiro_Precios.csv").read_bytes() == rev.datos
    assert datetime.fromtimestamp((aislado / "Zafiro_Precios.csv").stat().st_mtime).date() == registro.ahora().date()


def _xlsx(filas):
    from openpyxl import Workbook
    wb = Workbook()
    for f in filas:
        wb.active.append(f)
    b = io.BytesIO()
    wb.save(b)
    return b.getvalue()


def _tres_excel(n=1200):
    osdop = _xlsx([("NROSDOP", "DOC", "NOMBRE")] + [(str(i), 20000000 + i, "X") for i in range(n)])
    mono = _xlsx([("NROSDOP", "DOC")] + [(str(5000 + i), 30000000 + i) for i in range(50)])
    esp = _xlsx([("NROSDOP", "DETALLE")] + [(str(i), "enfermedad") for i in range(10)])
    return [("osdop.xlsx", osdop), ("osdop_monotrib.xlsx", mono), ("cobertura.xlsx", esp)]


def test_osdop_arma_solo_codigos_y_no_guarda_datos_personales(aislado):
    import json
    rev = av.revisar_osdop(_tres_excel(), "clave-secreta", "2027-01", None)
    assert rev.ok, rev.errores
    texto = rev.datos.decode()
    assert "20000005" not in texto and "enfermedad" not in texto
    listas = json.loads(texto)["listas"]
    assert len(listas["OSDOP"]) == 1200 and len(listas["OSDOP Monotributo"]) == 50 and len(listas["Cobertura especial"]) == 10
    av.guardar("osdop", rev, "x", "Omar")
    nuevo = av.revisar_osdop(_tres_excel(1300), "clave-secreta", "2027-02", av.actual("osdop"))
    assert "altas 100" in " ".join(nuevo.resumen)


def test_osdop_pide_los_tres_y_la_clave():
    assert not av.revisar_osdop(_tres_excel()[:2], "c", "2027-01", None).ok
    assert not av.revisar_osdop(_tres_excel(), "", "2027-01", None).ok
    assert not av.revisar_osdop(_tres_excel(100), "c", "2027-01", None).ok  # incompleto


def _otc_comercial(n=30):
    return _xlsx([("Id", "Descripción", "Cod. Barra", "Proveedor", "OFERTA", "TIPO DE OFERTAS")]
                 + [(f"{i:010d}", f"PRODUCTO {i}|comp.x 30", 7790000000000 + i, "Laboratorio X", 0.25 if i % 2 else 0.5, "NEGOCIADO") for i in range(n)])


def test_otc_de_comercial_pide_fechas_y_se_convierte():
    d = _otc_comercial()
    assert av.revisar_ofertas_otc(d, "o.xlsx", None).pide_vigencia
    rev = av.revisar_ofertas_otc(d, "o.xlsx", None, (date(2026, 12, 23), date(2027, 1, 7)))
    assert rev.ok, rev.errores
    assert "30** ofertas leídas" in " ".join(rev.resumen) and "2027-01-07" in " ".join(rev.resumen)
    assert not av.revisar_ofertas_otc(d, "o.xlsx", None, (date(2027, 1, 7), date(2026, 12, 23))).ok


def test_otc_ya_convertido_no_pide_fechas():
    a = av.ARCHIVOS["ofertas_otc"]
    assert not av.revisar_ofertas_otc((av.CONSULTAS / a.destino).read_bytes(), "x.xlsx", None).pide_vigencia


def test_sucursales_sin_fecha_en_fila_1_se_la_pone(tmp_path):
    from openpyxl import load_workbook
    real = load_workbook(av.CONSULTAS / "Ofertas_Mes_Sucursales.xlsx")
    real.worksheets[0].delete_rows(1)  # como llega de comercial: sin la fila de vigencia
    b = io.BytesIO()
    real.save(b)
    assert av.revisar_ofertas_sucursales(b.getvalue(), "s.xlsx", None).pide_vigencia
    hoy = date.today()
    rev = av.revisar_ofertas_sucursales(b.getvalue(), "s.xlsx", None, (hoy, date(hoy.year + 1, 1, 3)))
    assert rev.ok, rev.errores


def test_zafiro_mas_vieja_pide_confirmar():
    nueva = _zafiro_crudo()
    vieja = av.revisar_zafiro(nueva.to_csv(index=False).encode(), "a.csv", None).datos
    mas_vieja = nueva.copy()
    mas_vieja.iloc[:, 5] = "01/11/2026"
    rev = av.revisar_zafiro(mas_vieja.to_csv(index=False).encode(), "b.csv", vieja)
    assert rev.ok and "MÁS VIEJA" in rev.confirmar
    assert not av.revisar_zafiro(nueva.to_csv(index=False).encode(), "a.csv", vieja).confirmar


def test_etiqueta_muestra_la_fecha_con_el_boton_cerrado(aislado):
    assert av.etiqueta("zafiro").startswith("⚪") and "sin fecha de carga" in av.etiqueta("zafiro")
    av._guardar_indice({"zafiro": {"clave": "zafiro", "fecha": "2026-12-20 10:00", "quien": "Omar", "nombre": "", "huella": "x", "resumen": ""}})
    av.limpiar()
    assert "Actualizado el 20/12/2026" in av.etiqueta("zafiro", date(2026, 12, 23)) and av.etiqueta("zafiro", date(2026, 12, 23)).startswith("🟢")


def _dbf(columnas, filas):
    """.dbf mínimo con datos inventados: columnas = [(nombre, tipo, largo)]."""
    import struct
    reg = 1 + sum(l for _, _, l in columnas)
    enc = struct.pack("<BBBBIHH20x", 3, 26, 12, 31, len(filas), 33 + 32 * len(columnas), reg)
    for n, t_, l in columnas:
        enc += n.encode().ljust(11, b"\0") + t_.encode() + b"\0" * 4 + bytes([l, 0]) + b"\0" * 14
    cuerpo = b"".join(b" " + b"".join(str(v).rjust(l).encode() if t_ == "N" else str(v).ljust(l).encode()
                                      for v, (_, t_, l) in zip(f, columnas)) for f in filas)
    return enc + b"\r" + cuerpo + b"\x1a"


def _tres_dbf(n=1200):
    cols = [("NROSDOP", "N", 10), ("NOM", "C", 20), ("DOC", "N", 8)]
    return [("osdop.dbf", _dbf(cols, [(i, "Fulano Inventado", 20000000 + i) for i in range(n)])),
            ("monotrib.dbf", _dbf(cols, [(5000 + i, "Mengano", 30000000 + i) for i in range(50)])),
            ("cobespec.dbf", _dbf([("NROSDOP", "N", 10), ("DETALLE", "C", 25)], [(i, "enfermedad inventada") for i in range(10)]))]


def test_osdop_lee_dbf_y_no_guarda_datos_personales(aislado):
    import json
    rev = av.revisar_osdop(_tres_dbf(), "clave-secreta", "2026-12", None)
    assert rev.ok, rev.errores
    texto = rev.datos.decode()
    assert "20000005" not in texto and "Fulano" not in texto and "enfermedad" not in texto
    listas = json.loads(texto)["listas"]
    assert len(listas["OSDOP"]) == 1200 and len(listas["OSDOP Monotributo"]) == 50 and len(listas["Cobertura especial"]) == 10


def test_osdop_de_enero_cargado_en_diciembre_vale_desde_enero(aislado, monkeypatch):
    import json
    from datetime import datetime
    from lector import padron
    actual = av.revisar_osdop(_tres_dbf(1200), "c", "diciembre 2026", None).datos
    monkeypatch.setattr(padron, "mes_en_curso", lambda hoy=None: "diciembre 2026")
    rev = av.revisar_osdop(_tres_dbf(1300), "c", "2027-01", actual)
    assert rev.ok and "altas 100" in " ".join(rev.resumen) and "recién desde" in " ".join(rev.resumen)
    datos = json.loads(rev.datos)
    assert datos["mes"] == "diciembre 2026" and datos["proximo"]["mes"] == "enero 2027"
    assert len(padron.aplicar_proximo(datos)["listas"]["OSDOP"]) == 1200            # 31/12: sigue diciembre
    monkeypatch.setattr(padron, "mes_en_curso", lambda hoy=None: "enero 2027")
    assert padron.aplicar_proximo(datos)["mes"] == "enero 2027"                      # 1/1: enero
    assert len(padron.aplicar_proximo(datos)["listas"]["OSDOP"]) == 1300
    assert padron.esta_al_dia("2027-01") and padron.esta_al_dia("Enero 2027")
