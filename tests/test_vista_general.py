import pandas as pd

import vista_general


def test_filtrar_sin_acentos_ni_mayusculas_y_todas_las_palabras():
    t = pd.DataFrame({"usuario": ["Yesi", "Maxi", "Germán"], "mensaje": ["Falta Ibupirac 600", "Reponer gasas", "Ibupirac"]})
    assert list(vista_general.filtrar(t, ["usuario", "mensaje"], "ibupirac")["usuario"]) == ["Yesi", "Germán"]
    assert list(vista_general.filtrar(t, ["usuario", "mensaje"], "german IBUPIRAC")["usuario"]) == ["Germán"]
    assert list(vista_general.filtrar(t, ["usuario", "mensaje"], "  ")["usuario"]) == ["Yesi", "Maxi", "Germán"]
    assert vista_general.filtrar(t, ["usuario", "no_existe"], "nada").empty
