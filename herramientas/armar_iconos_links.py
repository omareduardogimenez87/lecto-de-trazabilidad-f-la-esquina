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
    "caja": ((240, 125, 30), "CAJA"),                        # naranja (Edu, 26/12/2026)
    "precios_equipo_mitre": ((233, 84, 140), "PRECIOS SALÓN\n/REPO"),    # rosa (Edu, 26/12/2026)
    "planilla_trazabilidad": ((66, 165, 245), "PLANILLA"),  # celeste (Edu, 26/12/2026)
    "consulta_clientes": ((245, 190, 20), "CLIENTES"),      # amarillo
    "principal": ((176, 38, 48), "APP"),                     # bordó: la app completa de Omar y Germán ROC (Edu, 26/12/2026)
}


def caja_registradora(d: ImageDraw.ImageDraw, lado: int, tinta) -> None:
    """Dibujo de una caja registradora (pantalla, teclas y cajón), para el ícono de Caja."""
    u = lado / 100
    d.rounded_rectangle([22 * u, 52 * u, 78 * u, 76 * u], radius=3 * u, fill=tinta)             # cajón / base
    d.rounded_rectangle([30 * u, 36 * u, 70 * u, 54 * u], radius=2 * u, fill=tinta)             # cuerpo
    d.polygon([(34 * u, 36 * u), (66 * u, 36 * u), (62 * u, 24 * u), (38 * u, 24 * u)], fill=tinta)  # pantalla inclinada
    d.rounded_rectangle([41 * u, 26.5 * u, 59 * u, 33 * u], radius=u, fill=(255, 240, 200))
    for fila in range(2):  # teclas
        for col in range(4):
            x = (34 + col * 9) * u
            y = (39 + fila * 7) * u
            d.rounded_rectangle([x, y, x + 6 * u, y + 4.5 * u], radius=u, fill=(255, 240, 200))
    d.rounded_rectangle([34 * u, 63 * u, 66 * u, 70 * u], radius=u, fill=(255, 240, 200))       # ranura del cajón
    d.ellipse([46 * u, 64 * u, 54 * u, 69 * u], fill=tinta)


def icono(color, rotulo, lado=512, dibujo="cruz", cuadrado=False) -> Image.Image:
    im = Image.new("RGBA", (lado, lado), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, lado - 1, lado - 1], radius=0 if cuadrado else lado // 5, fill=color + (255,))
    if dibujo == "caja":  # Edu, 26/12/2026: Caja lleva una caja registradora
        capa = Image.new("RGBA", (lado, lado), (0, 0, 0, 0))
        caja_registradora(ImageDraw.Draw(capa), lado, (255, 255, 255, 255))
        im.alpha_composite(capa.transform((lado, lado), Image.AFFINE, (1, 0, 0, 0, 1, int(lado * .10))))
    else:
        logo = Image.open(RAIZ / "imagenes" / "icono.png").convert("RGBA")
        lado_logo = int(lado * .6)
        logo = logo.resize((lado_logo, lado_logo), Image.LANCZOS)
        im.alpha_composite(logo, ((lado - lado_logo) // 2, int(lado * .07)))  # el logo de la farmacia tal cual, sobre el color
    oscuro = tuple(int(c * .45) for c in color) if sum(color) > 450 else (255, 255, 255)  # amarillo: letra oscura
    lineas = rotulo.split("\n")
    tam = int(lado * .105) if len(lineas) == 1 else int(lado * .085)
    while True:
        fuente = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", tam)
        if max(d.textlength(l, font=fuente) for l in lineas) <= lado * .88:
            break
        tam -= 2
    y = int(lado * (.75 if len(lineas) == 1 else .70))
    for l in lineas:
        d.text(((lado - d.textlength(l, font=fuente)) / 2, y), l, font=fuente, fill=oscuro + (255,))
        y += int(tam * 1.2)
    return im


def armar(*carpetas: Path) -> None:
    for nombre, (color, rotulo) in LINKS.items():
        grande = icono(color, rotulo, 512, "caja" if nombre == "caja" else "cruz")
        for carpeta in carpetas:
            carpeta.mkdir(parents=True, exist_ok=True)
            grande.save(carpeta / f"{nombre}_512.png")
            grande.resize((256, 256), Image.LANCZOS).save(carpeta / f"{nombre}.png")
            grande.save(carpeta / f"{nombre}.ico", sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)])


def armar_celular() -> None:
    """Íconos del acceso directo del celular (Edu, 27/12/2026): cuadrados y sin transparencia (iPhone rellena de negro lo
    transparente; el sistema les pone su propia máscara redonda). Van a static/ (se sirven en app/static/)."""
    carpeta = RAIZ / "static"
    for nombre, (color, rotulo) in LINKS.items():
        grande = icono(color, rotulo, 512, "caja" if nombre == "caja" else "cruz", cuadrado=True).convert("RGB")
        grande.save(carpeta / f"cel_{nombre}_512.png")
        grande.resize((192, 192), Image.LANCZOS).save(carpeta / f"cel_{nombre}_192.png")


if __name__ == "__main__":
    armar(RAIZ / "imagenes" / "iconos_links", *[Path(a) for a in sys.argv[1:]])
    armar_celular()
