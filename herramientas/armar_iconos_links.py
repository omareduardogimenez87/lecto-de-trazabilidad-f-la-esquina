"""Íconos de cada link de la app (Edu, 26/12/2026): un color por link, con la cruz de la farmacia y un rótulo corto.
Se usan de ícono de la pestaña (links_propios.icono_pestana) y para los accesos directos de las PC.
Uso: python herramientas/armar_iconos_links.py [carpeta_extra]   (deja PNG de 256 y 512 px y un .ico de cada uno)
"""
import io
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

RAIZ = Path(__file__).resolve().parent.parent
# archivo: (color de fondo, rótulo)
LINKS = {
    "mostrador": ((154, 205, 50), "MOSTRADOR"),            # verde lima (Edu, 30/12/2026: el violeta se confundía con el Turnero en la barra de Windows)
    "mostrador_web": ((30, 140, 80), "MOSTRADOR WEB"),      # verde
    "caja": ((240, 125, 30), "CAJA"),                        # naranja (Edu, 26/12/2026)
    "precios_equipo_mitre": ((233, 84, 140), "PRECIOS SALÓN\n/REPO"),    # rosa (Edu, 26/12/2026)
    "planilla_trazabilidad": ((66, 165, 245), "FARMACÉUTICAS"),  # celeste (Edu, 26/12/2026)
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


BLANCO = (255, 255, 255, 255)
CREMA = (255, 240, 200, 255)


def _cruz(d, u, cx, cy, r, tinta):
    d.rounded_rectangle([cx - r / 3, cy - r, cx + r / 3, cy + r], radius=u, fill=tinta)
    d.rounded_rectangle([cx - r, cy - r / 3, cx + r, cy + r / 3], radius=u, fill=tinta)


def mostrador(d, lado, color):
    """Mostrador de atención con la cruz de farmacia encima."""
    u = lado / 100
    d.rounded_rectangle([14 * u, 52 * u, 86 * u, 60 * u], radius=2 * u, fill=BLANCO)      # tapa
    d.rounded_rectangle([20 * u, 60 * u, 80 * u, 76 * u], radius=2 * u, fill=BLANCO)      # frente
    for x in (30, 46, 62):
        d.rounded_rectangle([x * u, 64 * u, (x + 12) * u, 72 * u], radius=u, fill=color + (255,))  # paneles
    d.ellipse([34 * u, 22 * u, 66 * u, 54 * u], fill=BLANCO)
    _cruz(d, u, 50 * u, 38 * u, 11 * u, color + (255,))


def compu(d, lado, color):
    """Compu (monitor con la cruz en pantalla) para Mostrador Web."""
    u = lado / 100
    d.rounded_rectangle([20 * u, 24 * u, 80 * u, 62 * u], radius=4 * u, fill=BLANCO)
    d.rounded_rectangle([25 * u, 29 * u, 75 * u, 57 * u], radius=2 * u, fill=color + (255,))
    _cruz(d, u, 50 * u, 43 * u, 9 * u, BLANCO)
    d.rectangle([45 * u, 62 * u, 55 * u, 70 * u], fill=BLANCO)
    d.rounded_rectangle([34 * u, 69 * u, 66 * u, 74 * u], radius=2 * u, fill=BLANCO)


def etiqueta(d, lado, color):
    """Etiqueta de precio con el signo $."""
    u = lado / 100
    d.polygon([(24 * u, 28 * u), (60 * u, 28 * u), (80 * u, 48 * u), (60 * u, 68 * u), (24 * u, 68 * u)], fill=BLANCO)
    d.ellipse([30 * u, 43 * u, 40 * u, 53 * u], fill=color + (255,))
    f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", int(lado * .30))
    d.text((52 * u, 48 * u), "$", font=f, fill=color + (255,), anchor="mm")


def bolsa(d, lado, color):
    """Bolsa de compras con asas."""
    u = lado / 100
    d.arc([38 * u, 20 * u, 62 * u, 50 * u], 180, 360, fill=BLANCO, width=int(4 * u))
    d.polygon([(28 * u, 38 * u), (72 * u, 38 * u), (79 * u, 76 * u), (21 * u, 76 * u)], fill=BLANCO)
    d.arc([38 * u, 20 * u, 62 * u, 50 * u], 180, 360, fill=BLANCO, width=int(4 * u))
    f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", int(lado * .24))
    d.text((50 * u, 59 * u), "♥", font=f, fill=color + (255,), anchor="mm")


def _cara_png(nombre, lado):
    """Cara redonda de un avatar de la app (SVG de imagenes/avatares). Necesita: pip install cairosvg."""
    import cairosvg

    png = cairosvg.svg2png(bytestring=(RAIZ / "imagenes" / "avatares" / f"{nombre}.svg").read_bytes(), output_width=lado, output_height=lado)
    return Image.open(io.BytesIO(png)).convert("RGBA")


def farmaceuticas(im, lado, color):
    """Las caras de Fernanda y Claudia, juntas, con aro blanco."""
    d = ImageDraw.Draw(im)
    u = lado / 100
    r = int(lado * .25)
    for nombre, cx in (("fernanda", 33), ("claudia", 67)):
        d.ellipse([cx * u - r - 4, 40 * u - r - 4, cx * u + r + 4, 40 * u + r + 4], fill=BLANCO)
    for nombre, cx in (("fernanda", 33), ("claudia", 67)):
        cara = _cara_png(nombre, 2 * r)
        im.alpha_composite(cara, (int(cx * u - r), int(40 * u - r)))


def icono(color, rotulo, lado=512, dibujo="cruz", cuadrado=False) -> Image.Image:
    im = Image.new("RGBA", (lado, lado), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, lado - 1, lado - 1], radius=0 if cuadrado else lado // 5, fill=color + (255,))
    if dibujo == "caja":  # Edu, 26/12/2026: Caja lleva una caja registradora
        capa = Image.new("RGBA", (lado, lado), (0, 0, 0, 0))
        caja_registradora(ImageDraw.Draw(capa), lado, (255, 255, 255, 255))
        im.alpha_composite(capa.transform((lado, lado), Image.AFFINE, (1, 0, 0, 0, 1, int(lado * .10))))
    elif dibujo in DIBUJOS:
        capa = Image.new("RGBA", (lado, lado), (0, 0, 0, 0))
        if dibujo == "farmaceuticas":
            farmaceuticas(capa, lado, color)
        else:
            DIBUJOS[dibujo](ImageDraw.Draw(capa), lado, color)
        im.alpha_composite(capa.transform((lado, lado), Image.AFFINE, (1, 0, 0, 0, 1, int(lado * .06))))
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


DIBUJOS = {"mostrador": mostrador, "mostrador_web": compu, "precios_equipo_mitre": etiqueta, "consulta_clientes": bolsa, "farmaceuticas": None}
PARA = {"caja": "caja", "planilla_trazabilidad": "farmaceuticas", "mostrador": "mostrador", "mostrador_web": "mostrador_web",
        "precios_equipo_mitre": "precios_equipo_mitre", "consulta_clientes": "consulta_clientes"}


def armar(*carpetas: Path) -> None:
    for nombre, (color, rotulo) in LINKS.items():
        grande = icono(color, rotulo, 512, PARA.get(nombre, "cruz"))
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
        grande = icono(color, rotulo, 512, PARA.get(nombre, "cruz"), cuadrado=True).convert("RGB")
        grande.save(carpeta / f"cel_{nombre}_512.png")
        grande.resize((192, 192), Image.LANCZOS).save(carpeta / f"cel_{nombre}_192.png")


if __name__ == "__main__":
    armar(RAIZ / "imagenes" / "iconos_links", *[Path(a) for a in sys.argv[1:]])
    armar_celular()
