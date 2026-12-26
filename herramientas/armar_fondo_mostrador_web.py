"""Arma los fondos de Mostrador Web (Edu, 26/12/2026): la portada de la web de Farmacia La Esquina muy difuminada
(que no se lean ofertas ni porcentajes) y, encima, el carrito y el WhatsApp de la barra de abajo, reconocibles.

Uso: python herramientas/armar_fondo_mostrador_web.py captura_portada.png
La captura es la de la portada tomada con el celular (1080 x 2400). Se guardan solo las imágenes ya difusas:
imagenes/fondo_mostrador_web.jpg (celular, vertical) e imagenes/fondo_mostrador_web_pc.jpg (PC, ancha).
La captura original no se guarda en el repositorio (tiene precios y ofertas que cambian).
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

RAIZ = Path(__file__).resolve().parent.parent
VERDE = (15, 91, 63)
# Recorte (px de la captura de 1080 x 2400): contenido sin barras del teléfono ni del navegador, y los dos íconos.
CONTENIDO = (0, 258, 1080, 2026)
ICONOS = {"carrito": (618, 2058, 702, 2124), "whatsapp": (888, 2058, 972, 2124)}


def difuso(im: Image.Image, radio: float = 8) -> Image.Image:
    """Achica a un tercio, difumina y vuelve al tamaño: ningún texto queda legible."""
    chico = im.resize((im.width // 3, im.height // 3), Image.LANCZOS).filter(ImageFilter.GaussianBlur(radio))
    return chico.resize(im.size, Image.BICUBIC)


def icono(captura: Image.Image, nombre: str, ancho: int) -> Image.Image:
    """El ícono de la barra de abajo, en verde oscuro y con fondo transparente (se descarta el globito amarillo)."""
    x0, y0, x1, y1 = ICONOS[nombre]
    c = captura.crop((x0, y0, x1, y1)).convert("L")
    if nombre == "carrito":  # sin el "0" amarillo de arriba a la derecha
        c = c.crop((0, 0, int(c.width * .91), c.height))
    c = c.resize((ancho, int(ancho * c.height / c.width)), Image.LANCZOS)
    alfa = c.point(lambda v: max(0, min(255, int((225 - v) * 255 / 150))))
    im = Image.new("RGBA", c.size, VERDE + (0,))
    im.putalpha(alfa)
    return im


def poner_iconos(fondo: Image.Image, captura: Image.Image, lugares) -> Image.Image:
    base = fondo.convert("RGBA")
    for nombre, x, y, ancho in lugares:
        ic = icono(captura, nombre, ancho).filter(ImageFilter.GaussianBlur(.8))
        capa = Image.new("RGBA", base.size, (0, 0, 0, 0))
        capa.alpha_composite(ic, (x, y))
        base.alpha_composite(capa)
    return base.convert("RGB")


def lockup(ancho: int) -> Image.Image:
    """Logo de la farmacia + "la esquina" (letra manuscrita de la marca) + la dirección de la web, en verde oscuro."""
    logo = Image.open(RAIZ / "imagenes" / "icono.png").convert("RGBA")
    marca = Image.open(RAIZ / "imagenes" / "marca_de_agua.png").convert("RGBA")
    alfa = marca.getchannel("A")
    alfa = alfa.crop(alfa.getbbox())
    texto = alfa.crop((int(alfa.width * .27), 0, alfa.width, alfa.height))  # solo "la esquina", sin el logo calado
    texto = texto.crop(texto.getbbox())
    alto = 300  # se arma a este tamaño y al final se achica al ancho pedido
    logo = logo.resize((alto, alto), Image.LANCZOS)
    texto = texto.resize((int(texto.width * alto * .75 / texto.height), int(alto * .75)), Image.LANCZOS)
    tinta = Image.new("RGBA", texto.size, VERDE + (255,))
    tinta.putalpha(texto.point(lambda v: min(255, int(v * 8))))  # la marca de agua es muy clara: se refuerza
    web = "farmacialaesquina.com.ar"
    fuente = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 52)
    hueco = 40
    ancho_fila = alto + hueco + tinta.width
    base = Image.new("RGBA", (ancho_fila, alto + 90), (0, 0, 0, 0))
    base.alpha_composite(logo, (0, 0))
    base.alpha_composite(tinta, (alto + hueco, int(alto * .12)))
    d = ImageDraw.Draw(base)
    d.text(((ancho_fila - d.textlength(web, font=fuente)) / 2, alto + 20), web, font=fuente, fill=VERDE + (255,))
    return base.resize((ancho, int(base.height * ancho / base.width)), Image.LANCZOS)


def poner_lockup(fondo: Image.Image, lugares) -> Image.Image:
    base = fondo.convert("RGBA")
    for x, y, ancho in lugares:
        capa = Image.new("RGBA", base.size, (0, 0, 0, 0))
        capa.alpha_composite(lockup(ancho).filter(ImageFilter.GaussianBlur(1.2)), (x, y))
        capa.putalpha(capa.getchannel("A").point(lambda a: int(a * .85)))  # suave, como el resto
        base.alpha_composite(capa)
    return base.convert("RGB")


def armar(origen: Path) -> list[Path]:
    captura = Image.open(origen).convert("RGB")
    portada = difuso(captura.crop(CONTENIDO))  # 1080 x 1768
    # Celular: vertical
    cel = portada.resize((720, 1179), Image.LANCZOS)
    cel = poner_iconos(cel, captura, [("whatsapp", 40, 70, 170), ("carrito", 420, 200, 190), ("whatsapp", 560, 700, 110),
                                      ("carrito", 40, 720, 140), ("whatsapp", 300, 820, 110), ("carrito", 560, 830, 120)])
    cel = poner_lockup(cel, [(100, 930, 520), (100, 470, 520)])
    # PC: ancha (la portada a todo el ancho, una franja con los banners)
    ancho = portada.resize((1600, int(portada.height * 1600 / portada.width)), Image.LANCZOS)
    franja = ancho.crop((0, 250, 1600, 1150))
    pc = poner_iconos(franja, captura, [("whatsapp", 60, 70, 200), ("carrito", 560, 120, 220), ("whatsapp", 1120, 90, 180),
                                        ("carrito", 1340, 400, 200), ("whatsapp", 300, 440, 170), ("carrito", 560, 520, 140),
                                        ("whatsapp", 820, 620, 210), ("carrito", 1180, 720, 150)])
    pc = poner_lockup(pc, [(780, 200, 700), (40, 690, 640)])
    salidas = []
    for im, nombre in ((cel, "fondo_mostrador_web.jpg"), (pc, "fondo_mostrador_web_pc.jpg")):
        destino = RAIZ / "imagenes" / nombre
        im.save(destino, quality=82)
        salidas.append(destino)
    return salidas


if __name__ == "__main__":
    for s in armar(Path(sys.argv[1])):
        print(s)
