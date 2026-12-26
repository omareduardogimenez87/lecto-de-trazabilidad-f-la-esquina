"""Íconos de cada link de la app (Edu, 26/12/2026): un color por link, con la cruz de la farmacia y un rótulo corto.
Se usan de ícono de la pestaña (links_propios.icono_pestana) y para los accesos directos de las PC.
Uso: python herramientas/armar_iconos_links.py [carpeta_extra]   (deja PNG de 256 y 512 px y un .ico de cada uno)
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

RAIZ = Path(__file__).resolve().parent.parent
# archivo: (color de fondo, rótulo)
LINKS = {
    "mostrador": ((123, 63, 160), "MOSTRADOR"),            # violeta
    "mostrador_web": ((30, 140, 80), "MOSTRADOR WEB"),      # verde
    "precios_equipo_mitre": ((233, 84, 140), "PRECIOS"),    # rosa (Edu, 26/12/2026)
    "planilla_trazabilidad": ((66, 165, 245), "PLANILLA"),  # celeste (Edu, 26/12/2026)
    "consulta_clientes": ((245, 190, 20), "CLIENTES"),      # amarillo
}


def icono(color, rotulo, lado=512) -> Image.Image:
    im = Image.new("RGBA", (lado, lado), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, lado - 1, lado - 1], radius=lado // 5, fill=color + (255,))
    logo = Image.open(RAIZ / "imagenes" / "icono.png").convert("RGBA")
    lado_logo = int(lado * .6)
    logo = logo.resize((lado_logo, lado_logo), Image.LANCZOS)
    im.alpha_composite(logo, ((lado - lado_logo) // 2, int(lado * .07)))  # el logo de la farmacia tal cual, sobre el color
    oscuro = tuple(int(c * .45) for c in color) if sum(color) > 450 else (255, 255, 255)  # amarillo: letra oscura
    tam = int(lado * .105)
    while True:
        fuente = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", tam)
        if d.textlength(rotulo, font=fuente) <= lado * .86:
            break
        tam -= 2
    d.text(((lado - d.textlength(rotulo, font=fuente)) / 2, int(lado * .75)), rotulo, font=fuente, fill=oscuro + (255,))
    return im


def armar(*carpetas: Path) -> None:
    for nombre, (color, rotulo) in LINKS.items():
        grande = icono(color, rotulo, 512)
        for carpeta in carpetas:
            carpeta.mkdir(parents=True, exist_ok=True)
            grande.save(carpeta / f"{nombre}_512.png")
            grande.resize((256, 256), Image.LANCZOS).save(carpeta / f"{nombre}.png")
            grande.save(carpeta / f"{nombre}.ico", sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)])


if __name__ == "__main__":
    armar(RAIZ / "imagenes" / "iconos_links", *[Path(a) for a in sys.argv[1:]])
