"""Pruebas del archivo de registros, usando una carpeta temporal."""

from lector import registro


def _fila(**extra):
    base = dict(gtin="07795312020770", serie="11185T9C59E11T", lote="6F950A", vencimiento="29/02/2028", usuario="Omar")
    base.update(extra)
    return base


def test_guardar_buscar_y_reemplazar(tmp_path):
    archivo = tmp_path / "registros.csv"
    registro.guardar([_fila(), _fila(serie="OTRA")], archivo)
    previo = registro.buscar("07795312020770", "11185T9C59E11T", archivo)
    assert previo["usuario"] == "Omar" and previo["lote"] == "6F950A"
    assert registro.buscar("07795312020770", "NO-EXISTE", archivo) is None

    registro.reemplazar(_fila(lote="NUEVO", usuario="Yessi"), archivo)
    df = registro.leer(archivo)
    assert len(df) == 2  # no se duplicó
    fila = registro.buscar("07795312020770", "11185T9C59E11T", archivo)
    assert (fila["lote"], fila["usuario"]) == ("NUEVO", "Yessi")
    assert registro.buscar("07795312020770", "OTRA", archivo) is not None


def test_revision_por_farmaceutica(tmp_path):
    archivo = tmp_path / "registros.csv"
    registro.guardar([_fila(), _fila(serie="B")], archivo)
    assert registro.marcar_revisados([("07795312020770", "B")], "Claudia", archivo) == 1
    df = registro.leer(archivo)
    revisado = df[df["serie"] == "B"].iloc[0]
    assert revisado["revisado_por"] == "Claudia" and revisado["revisado_el"]
    assert df[df["serie"] == "11185T9C59E11T"].iloc[0]["revisado_por"] == ""
    registro.desmarcar_revisado("07795312020770", "B", archivo)
    assert (registro.leer(archivo)["revisado_por"] == "").all()


def test_archivo_de_version_anterior(tmp_path):
    archivo = tmp_path / "registros.csv"
    viejas = [c for c in registro.COLUMNAS if not c.startswith("revisado")]
    archivo.write_text(";".join(viejas) + "\n" + ";".join("x" for _ in viejas) + "\n", encoding="utf-8-sig")
    registro.guardar([_fila()], archivo)
    df = registro.leer(archivo)
    assert len(df) == 2 and list(df.columns) == registro.COLUMNAS


class HojaFalsa:
    """Imita una hoja de Google Sheets (gspread) para probar sin internet."""

    def __init__(self):
        self.celdas = []

    def get_all_values(self):
        return [list(f) for f in self.celdas]

    def row_values(self, n):
        return list(self.celdas[n - 1]) if len(self.celdas) >= n else []

    def clear(self):
        self.celdas = []

    def update(self, valores, rango, value_input_option=None):
        assert rango == "A1"
        self.celdas[: len(valores)] = [list(v) for v in valores]

    def append_rows(self, filas, value_input_option=None):
        self.celdas.extend(list(f) for f in filas)


def test_planilla_de_google():
    hoja = HojaFalsa()
    registro.usar_planilla(hoja)
    try:
        assert registro.en_la_nube()
        registro.guardar([_fila(), _fila(serie="B")])
        assert hoja.celdas[0] == registro.COLUMNAS and len(hoja.celdas) == 3
        assert registro.ya_registrado("07795312020770", "B")
        assert registro.leer()["gtin"].iloc[0] == "07795312020770"  # no pierde el 0
        registro.reemplazar(_fila(lote="NUEVO", usuario="Yessi"))
        assert len(registro.leer()) == 2
        assert registro.buscar("07795312020770", "11185T9C59E11T")["lote"] == "NUEVO"
        assert registro.marcar_revisados([("07795312020770", "B")], "Fernanda") == 1
        assert registro.buscar("07795312020770", "B")["revisado_por"] == "Fernanda"
    finally:
        registro.usar_planilla(None)
    assert not registro.en_la_nube()


def test_excel_guarda_numeros_largos_como_texto():
    import io

    import openpyxl
    import pandas as pd

    df = pd.DataFrame({"GTIN": ["07795312020770"], "Serie": ["130925000000"]}, dtype=str)
    hoja = openpyxl.load_workbook(io.BytesIO(registro.a_excel(df))).active
    for celda in hoja[2]:
        assert celda.data_type == "s" and celda.number_format == "@"
    assert hoja["A2"].value == "07795312020770"


def test_rango_de_fechas():
    assert registro.rango_de_fechas(["27/11/2026 10:00:00", "22/11/2026 09:00:00"]) == "desde el domingo 22/11 al viernes 27/11"
    assert registro.rango_de_fechas(["22/11/2026 09:00:00", "22/11/2026 18:00:00"]) == "del domingo 22/11"
    assert registro.rango_de_fechas(["", "cualquier cosa"]) == ""


def test_excel_con_titulo():
    import io

    import openpyxl
    import pandas as pd

    df = pd.DataFrame({"GTIN": ["07795312020770"], "Serie": ["A1"]}, dtype=str)
    hoja = openpyxl.load_workbook(io.BytesIO(registro.a_excel(df, "Listado de revisados del domingo 22/11"))).active
    assert hoja["A1"].value == "Listado de revisados del domingo 22/11"
    assert hoja["A1"].font.size == 16 and hoja["A1"].fill.fgColor.rgb.endswith("8B5A9E")
    assert hoja["A3"].value == "GTIN" and hoja["A4"].value == "07795312020770" and hoja["A4"].number_format == "@"


def test_archivar_por_mes_y_eliminar_en_csv(tmp_path):
    archivo = tmp_path / "registros.csv"
    registro.guardar(
        [
            _fila(serie="OCT", fecha_registro="15/10/2026 10:00:00"),
            _fila(serie="NOV", fecha_registro="22/11/2026 10:00:00"),
            _fila(serie="PEND", fecha_registro="22/11/2026 11:00:00"),
        ],
        archivo,
    )
    registro.marcar_revisados([("07795312020770", "OCT"), ("07795312020770", "NOV")], "Claudia", archivo)
    assert registro.archivar_revisados(archivo) == {"2026-10": 1, "2026-11": 1}
    assert list(registro.leer(archivo)["serie"]) == ["PEND"]  # Revisados quedó vacío
    assert registro.meses_archivados(archivo) == ["2026-11", "2026-10"]
    assert list(registro.leer_mes("2026-10", archivo)["serie"]) == ["OCT"]
    assert registro.nombre_del_mes("2026-11") == "noviembre 2026"
    # un envase archivado se sigue detectando como duplicado
    assert registro.ya_registrado("07795312020770", "NOV", archivo)

    registro.guardar([_fila(serie="NUEVO")], archivo)
    registro.marcar_revisados([("07795312020770", "NUEVO")], "Fernanda", archivo)
    assert registro.eliminar_revisados(archivo) == 1
    assert list(registro.leer(archivo)["serie"]) == ["PEND"]
    assert registro.meses_archivados(archivo) == ["2026-11", "2026-10"]  # el archivo no se toca


class LibroFalso:
    """Imita una planilla de Google con varias pestañas."""

    def __init__(self):
        self.hojas = []

    def worksheets(self):
        return list(self.hojas)

    def del_worksheet(self, hoja):
        self.hojas.remove(hoja)

    def add_worksheet(self, title, rows, cols):
        hoja = HojaFalsa()
        hoja.title, hoja.spreadsheet = title, self
        self.hojas.append(hoja)
        return hoja


def test_archivar_por_mes_en_google_sheets():
    libro = LibroFalso()
    principal = libro.add_worksheet("Hoja 1", 1000, 18)
    registro.usar_planilla(principal)
    try:
        registro.guardar([_fila(serie="A", fecha_registro="22/11/2026 10:00:00"), _fila(serie="B")])
        registro.marcar_revisados([("07795312020770", "A")], "Claudia")
        assert registro.archivar_revisados() == {"2026-11": 1}
        assert [h.title for h in libro.hojas] == ["Hoja 1", "Revisados 2026-11"]
        assert list(registro.leer()["serie"]) == ["B"]
        assert list(registro.leer_mes("2026-11")["serie"]) == ["A"]
    finally:
        registro.usar_planilla(None)


def test_eliminar_mes_cerrado(tmp_path):
    import pytest

    archivo = tmp_path / "registros.csv"
    actual = registro.ahora().strftime("%d/%m/%Y 10:00:00")
    registro.guardar([_fila(serie="OCT", fecha_registro="15/10/2020 10:00:00"), _fila(serie="HOY", fecha_registro=actual)], archivo)
    registro.marcar_revisados([("07795312020770", "OCT"), ("07795312020770", "HOY")], "Claudia", archivo)
    registro.archivar_revisados(archivo)
    mes_actual = registro.ahora().strftime("%Y-%m")
    assert registro.mes_cerrado("2020-10") and not registro.mes_cerrado(mes_actual)
    with pytest.raises(ValueError):
        registro.eliminar_mes(mes_actual, archivo)
    assert registro.eliminar_mes("2020-10", archivo) == 1
    assert registro.meses_archivados(archivo) == [mes_actual]


def test_eliminar_mes_en_google_sheets():
    libro = LibroFalso()
    registro.usar_planilla(libro.add_worksheet("Hoja 1", 1000, 18))
    try:
        registro.guardar([_fila(serie="A", fecha_registro="15/10/2020 10:00:00")])
        registro.marcar_revisados([("07795312020770", "A")], "Claudia")
        registro.archivar_revisados()
        assert registro.eliminar_mes("2020-10") == 1
        assert [h.title for h in libro.hojas] == ["Hoja 1"]
    finally:
        registro.usar_planilla(None)


def test_notas_en_csv(tmp_path):
    archivo = tmp_path / "registros.csv"
    a = registro.guardar_nota("Yessi", "Botón más grande", archivo)
    registro.guardar_nota("Maxi", "Otra cosa", archivo)
    notas = registro.leer_notas(archivo)
    assert list(notas["usuario"]) == ["Maxi", "Yessi"]  # la más nueva primero
    registro.borrar_nota(a["id"], archivo)
    assert list(registro.leer_notas(archivo)["nota"]) == ["Otra cosa"]


def test_notas_en_google_sheets():
    libro = LibroFalso()
    registro.usar_planilla(libro.add_worksheet("Hoja 1", 1000, 18))
    try:
        n = registro.guardar_nota("Silvia", "Hola")
        assert [h.title for h in libro.hojas] == ["Hoja 1", "Notas"]
        assert list(registro.leer_notas()["nota"]) == ["Hola"]
        registro.borrar_nota(n["id"])
        assert registro.leer_notas().empty
    finally:
        registro.usar_planilla(None)


def test_busquedas_mas_buscadas_sin_numeros():
    from datetime import datetime
    assert registro.anotar_busqueda("Tafirol", "Omar", True)
    assert registro.anotar_busqueda("tafirol ", "Yessi", True)
    assert registro.anotar_busqueda("dermaglox zz", "Maxi", False)
    assert not registro.anotar_busqueda("dni 25333620", "Omar", True)  # los números no se anotan
    datos = registro.mas_buscados(registro.leer_busquedas())
    assert datos["total"] == 3
    assert datos["todas"][0] == ("tafirol", 2)
    assert datos["sin_resultado"] == [("dermaglox zz", 1)]
    assert registro.mas_buscados(registro.leer_busquedas(), hoy=datetime(2030, 1, 1))["total"] == 0


def test_pedidos_para_german_estados_archivar_y_eliminar():
    p = registro.guardar_pedido("Yessi", "🚫 Faltante", "  No hay Ibupirac 600  ")
    registro.guardar_pedido("Maxi", "💡 Sugerencia", "Cambiar el exhibidor")
    df = registro.leer_pedidos()
    assert list(df["usuario"]) == ["Yessi", "Maxi"] and df.loc[0, "mensaje"] == "No hay Ibupirac 600"
    assert set(df["estado"]) == {registro.NUEVO} and df.loc[0, "fecha"]

    assert registro.cambiar_estado_pedidos([p["id"]], registro.EN_PROCESO) == 1
    fila = registro.leer_pedidos().loc[0]
    assert fila["estado"] == registro.EN_PROCESO and fila["cambio_el"] and not fila["finalizado_el"]
    registro.cambiar_estado_pedidos([p["id"]], registro.FINALIZADO)
    assert registro.leer_pedidos().loc[0, "finalizado_el"]
    registro.archivar_pedidos([p["id"]])
    fila = registro.leer_pedidos().loc[0]
    assert fila["estado"] == registro.FINALIZADO and fila["archivado_el"]  # archivado guarda su estado
    registro.archivar_pedidos([p["id"]], archivar=False)
    assert registro.leer_pedidos().loc[0, "archivado_el"] == ""

    assert registro.eliminar_pedidos([p["id"]]) == 1
    assert list(registro.leer_pedidos()["usuario"]) == ["Maxi"]


def test_pedidos_viejos_sin_puesto_se_pasan_al_formato_nuevo():
    registro.ARCHIVO_PEDIDOS.parent.mkdir(parents=True, exist_ok=True)
    registro.ARCHIVO_PEDIDOS.write_text("id;fecha;usuario;tipo;mensaje;estado;hecho_el;archivado_el\n"
                                        "a1;30/11/2026 10:00:00;Yessi;🚫 Faltante;Viejo;nuevo;;\n", encoding="utf-8-sig")
    registro.guardar_pedido("Gastón Colucci", "💡 Sugerencia", "Nuevo", "Repo/Carga")
    df = registro.leer_pedidos()
    assert list(df["mensaje"]) == ["Viejo", "Nuevo"] and list(df["puesto"]) == ["", "Repo/Carga"]
    assert list(df["tipo"]) == ["🚫 Faltante", "💡 Sugerencia"]


def test_pedidos_de_la_primera_version_hecho_pasa_a_finalizado():
    registro.ARCHIVO_PEDIDOS.parent.mkdir(parents=True, exist_ok=True)
    registro.ARCHIVO_PEDIDOS.write_text("id;fecha;usuario;tipo;mensaje;estado;hecho_el;archivado_el\n"
                                        "a1;30/11/2026 10:00:00;Yessi;🚫 Faltante;Uno;hecho;30/11/2026 11:00:00;\n"
                                        "a2;30/11/2026 10:00:00;Maxi;🚫 Faltante;Dos;archivado;30/11/2026 11:00:00;30/11/2026 12:00:00\n",
                                        encoding="utf-8-sig")
    df = registro.leer_pedidos()
    assert list(df["estado"]) == [registro.FINALIZADO] * 2
    assert df.loc[0, "finalizado_el"] == "30/11/2026 11:00:00" and df.loc[1, "archivado_el"]


def test_foto_del_pedido_entra_en_una_celda_y_se_borra_con_el_pedido():
    import io

    from PIL import Image

    grande = io.BytesIO()
    Image.effect_noise((3000, 4000), 90).convert("RGB").save(grande, "JPEG", quality=95)  # foto pesada, con ruido
    texto = registro.foto_chica(grande.getvalue())
    assert 0 < len(texto) <= registro.MAXIMO_FOTO
    p = registro.guardar_pedido("Gastón Colucci", "🚫 Faltante", "Ver estante", "Repo/Carga", texto)
    assert registro.leer_pedidos().loc[0, "foto"] == texto
    registro.eliminar_pedidos([p["id"]])
    assert registro.leer_pedidos().empty
