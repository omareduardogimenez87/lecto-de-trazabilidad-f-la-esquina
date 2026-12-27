"""27/12/2026: los cambios de precio anotados aparte no se pierden si Google falla, y grabar lee lo actual."""

import pandas as pd

from lector import registro


class Hoja:
    def __init__(self, falla=0):
        self.falla, self.filas, self.id = falla, [], 99

    def append_rows(self, filas, **k):
        if self.falla > 0:
            self.falla -= 1
            raise RuntimeError("Google no responde")
        self.filas += filas

    def row_values(self, n):
        return registro.COLUMNAS_CAMBIOS


def test_si_google_falla_queda_pendiente_y_se_reintenta(monkeypatch):
    hoja = Hoja(falla=99)
    monkeypatch.setattr(registro, "_lugar_cambios", lambda crear=False: hoja)
    monkeypatch.setattr(registro, "ESPERAS_REINTENTO", (0, 0))
    registro.CAMBIOS_SIN_GUARDAR.clear()
    fila = ["27/12", "Omar", "123", "Prod", "x", "", "100", "Precio aprobado"]
    registro._escribir_cambios_seguro([fila])
    assert registro.CAMBIOS_SIN_GUARDAR == [fila]            # no se perdió
    assert registro.reintentar_cambios_pendientes() == 1     # sigue fallando: se avisa
    hoja.falla = 0
    assert registro.reintentar_cambios_pendientes() == 0     # Google vuelve: se anota
    assert hoja.filas == [fila] and not registro.CAMBIOS_SIN_GUARDAR


def test_antes_de_grabar_se_lee_lo_actual_no_lo_viejo(monkeypatch):
    class Planilla:
        def __init__(self):
            self.valores = [registro.COLUMNAS]
            self.lecturas = 0

        def get_all_values(self):
            self.lecturas += 1
            return [list(f) for f in self.valores]

    hoja = Planilla()
    monkeypatch.setattr(registro, "_planilla", hoja)
    monkeypatch.setattr(registro, "_cache", None)
    registro.leer(hoja)
    hoja.valores.append([""] * len(registro.COLUMNAS))  # otra persona agregó una fila
    registro._cache = (registro.time.monotonic() - 30, registro._cache[1])  # lo guardado ya está viejo
    assert len(registro.leer(hoja)) == 0                  # para mostrar: lo último, al instante
    registro._olvidar_cache()                             # lo que hacen los que graban
    assert len(registro.leer(hoja)) == 1                  # para grabar: lo actual
