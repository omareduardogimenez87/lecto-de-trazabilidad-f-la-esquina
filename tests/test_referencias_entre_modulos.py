"""Que ninguna pantalla llame a una función de otro módulo del proyecto que no existe.

Pasó el 27/12/2026: seccion_precios llamaba a gondola.antes_y_despues() y esa función nunca llegó a main (un parche que no
encontró su lugar), y la prueba completa pasó igual. Este recorrido mira, en todo el código, cada `modulo.funcion` hacia un
módulo propio y comprueba que exista.
"""
import ast
import importlib
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ARCHIVOS = sorted(p for p in list(RAIZ.glob("*.py")) + list((RAIZ / "lector").glob("*.py")) if p.name != "conftest.py")


def _modulo_propio(nombre: str, de_lector: bool):
    if de_lector:
        return importlib.import_module(f"lector.{nombre}") if (RAIZ / "lector" / f"{nombre}.py").exists() else None
    return importlib.import_module(nombre) if (RAIZ / f"{nombre}.py").exists() else None


def _referencias(ruta: Path):
    """(módulo, de_lector, atributo, línea) de cada `alias.atributo` donde alias es un módulo propio importado en ese archivo."""
    arbol = ast.parse(ruta.read_text(encoding="utf-8"))
    alias = {}
    for n in ast.walk(arbol):
        if isinstance(n, ast.Import):
            for a in n.names:
                if "." not in a.name:
                    alias[a.asname or a.name] = (a.name, False)
        elif isinstance(n, ast.ImportFrom) and n.module == "lector":
            for a in n.names:
                alias[a.asname or a.name] = (a.name, True)
    for n in ast.walk(arbol):
        if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id in alias:
            yield *alias[n.value.id], n.attr, n.lineno


def test_todo_lo_que_se_llama_en_otro_modulo_existe():
    faltan = []
    for ruta in ARCHIVOS:
        for nombre, de_lector, atributo, linea in _referencias(ruta):
            try:
                modulo = _modulo_propio(nombre, de_lector)
            except Exception:
                continue  # un módulo que no se puede importar acá (dependencia opcional) lo cubren otras pruebas
            if modulo is not None and not hasattr(modulo, atributo):
                faltan.append(f"{ruta.name}:{linea} → {nombre}.{atributo}")
    assert not faltan, "Funciones que no existen:\n" + "\n".join(faltan)
