"""Botones de foto de trazabilidad con un solo estilo (Edu, 28/12/2026).

Dos botones parejos: 📷 Sacar foto a trazabilidad (rojo, letra blanca) y 🖼️ Subir foto de trazabilidad (blanco, letra
oscura). Cada uno lleva un dibujo grande arriba y el texto corto abajo, en negrita. Se usan en la planilla
(?planilla-trazabilidad y ?mostrador) y en Control de trazabilidad de la app; los dos lugares piden el CSS acá, así
nunca se desparejan. El botón es el de subir archivos de Streamlit: se le esconde su texto y se dibuja el propio.
"""
from __future__ import annotations

TEXTO_CAMARA = "Sacar foto a trazabilidad"
TEXTO_GALERIA = "Subir foto de trazabilidad"

_ICONO_CAMARA = ("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 48 48' fill='none' stroke='%23fff' "
                 "stroke-width='3' stroke-linejoin='round' stroke-linecap='round'><path d='M5 16h9l3-5h14l3 5h9v22H5z'/>"
                 "<circle cx='24' cy='26' r='7.5'/></svg>")
_ICONO_GALERIA = ("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 48 48' fill='none' stroke='%23b3202f' "
                  "stroke-width='3' stroke-linejoin='round' stroke-linecap='round'><rect x='5' y='8' width='38' height='32' rx='3'/>"
                  "<circle cx='17' cy='19' r='4'/><path d='M5 35l12-11 9 8 6-5 11 9'/></svg>")


def css(camara: str, galeria: str) -> str:
    """CSS (sin <style>) de los dos botones; `camara` y `galeria` son las llaves (key=) de sus contenedores."""
    reglas = []
    for k in (camara, galeria):
        c = f".st-key-{k}"
        reglas.append(
            f"{c} [data-testid='stFileUploaderDropzoneInstructions'], {c} [data-testid='stFileChip'],"
            f" {c} [data-testid='stFileChips'] > div:not(:has(button[aria-label='Add files'])) {{ display: none !important; }}"
            f"{c} section {{ padding: 0; background: transparent; border: none; display: block; }}"
            f"{c} section > span, {c} [data-testid='stFileChips'], {c} [data-testid='stFileChips'] > *, {c} section button"
            f" {{ display: block; width: 100%; max-width: none; }}"
            f"{c} section button {{ min-height: 6.2rem !important; height: auto !important; padding: .6rem .3rem !important;"
            f" font-size: 0 !important; border-radius: .9rem !important; border-width: 2px !important; border-style: solid !important;"
            f" text-align: center; opacity: 1; }}"
            f"{c} section button * {{ display: none !important; }}"
            f"{c} section button::before {{ content: ''; display: block; width: 2.8rem; height: 2.8rem; margin: 0 auto .35rem;"
            f" background-repeat: no-repeat; background-position: center; background-size: contain; }}"
            f"{c} section button::after {{ display: block; font-size: 1.05rem; font-weight: 800; line-height: 1.2;"
            f" white-space: normal; text-align: center; }}"
            f"{c} section button:disabled {{ opacity: .6 !important; }}")
    cc, cg = f".st-key-{camara} section button", f".st-key-{galeria} section button"
    reglas.append(
        f"{cc}, {cc}:disabled {{ background: #c62f3f !important; border-color: #c62f3f !important; color: #fff !important; }}"
        f"{cc}::before {{ background-image: url(\"{_ICONO_CAMARA}\"); }}"
        f"{cc}::after {{ content: '{TEXTO_CAMARA}'; color: #fff !important; }}"
        f"{cg}, {cg}:disabled {{ background: #fff !important; border-color: #c62f3f !important; color: #31333f !important; }}"
        f"{cg}::before {{ background-image: url(\"{_ICONO_GALERIA}\"); }}"
        f"{cg}::after {{ content: '{TEXTO_GALERIA}'; color: #31333f !important; }}")
    return "".join(reglas)
