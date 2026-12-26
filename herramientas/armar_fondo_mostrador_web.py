"""Arma los fondos de Mostrador Web (Edu, 26/12/2026): la portada de la web de Farmacia La Esquina muy difuminada
(que no se lean ofertas ni porcentajes) y, encima, el carrito y el WhatsApp de la barra de abajo, reconocibles.

Uso: python herramientas/armar_fondo_mostrador_web.py captura_portada.png
La captura es la de la portada tomada con el celular (1080 x 2400). Se guardan solo las imágenes ya difusas:
imagenes/fondo_mostrador_web.jpg (celular, vertical) e imagenes/fondo_mostrador_web_pc.jpg (PC, ancha).
La captura original no se guarda en el repositorio (tiene precios y ofertas que cambian).
"""
import sys
from pathlib import Path

from PIL import Image, ImageFilter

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


def armar(origen: Path) -> list[Path]:
    captura = Image.open(origen).convert("RGB")
    portada = difuso(captura.crop(CONTENIDO))  # 1080 x 1768
    # Celular: vertical
    cel = portada.resize((720, 1179), Image.LANCZOS)
    cel = poner_iconos(cel, captura, [("whatsapp", 40, 70, 170), ("carrito", 420, 210, 190), ("whatsapp", 470, 560, 140),
                                      ("carrito", 40, 520, 150), ("whatsapp", 120, 880, 150), ("carrito", 430, 930, 170),
                                      ("whatsapp", 300, 1060, 100)])
    # PC: ancha (la portada a todo el ancho, una franja con los banners)
    ancho = portada.resize((1600, int(portada.height * 1600 / portada.width)), Image.LANCZOS)
    franja = ancho.crop((0, 250, 1600, 1150))
    pc = poner_iconos(franja, captura, [("whatsapp", 60, 70, 200), ("carrito", 560, 120, 220), ("whatsapp", 1120, 90, 180),
                                        ("carrito", 1340, 400, 200), ("whatsapp", 300, 440, 170), ("carrito", 40, 600, 180),
                                        ("whatsapp", 820, 620, 210), ("carrito", 1180, 720, 150)])
    salidas = []
    for im, nombre in ((cel, "fondo_mostrador_web.jpg"), (pc, "fondo_mostrador_web_pc.jpg")):
        destino = RAIZ / "imagenes" / nombre
        im.save(destino, quality=82)
        salidas.append(destino)
    return salidas


if __name__ == "__main__":
    for s in armar(Path(sys.argv[1])):
        print(s)
