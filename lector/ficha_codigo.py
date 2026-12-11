"""Qué se sabe de un código de barras que no está en las listas de precios (pedido de Omar, 5/12/2026).

Primero la base de la app (borradores, acciones de proveedores de todo el mes, vademécums, fotos cargadas)
y después la web, solo lo que falte. Siempre con el código EXACTO: nunca se toma otra presentación.
La persona solo tiene que cargar el precio regular que ve en Zafiro (el precio web no se usa para el cartel).
"""

from __future__ import annotations

import urllib.parse
from dataclasses import dataclass, field

from . import miniaturas, proveedores, vademecum, zafiro
from .ofertas import mismo_codigo


@dataclass
class Ficha:
    codigo: str
    producto: str = ""
    presentacion: str = ""
    laboratorio: str = ""
    foto: str | None = None
    fuentes: list[str] = field(default_factory=list)

    def completar(self, fuente: str, producto: str = "", presentacion: str = "", laboratorio: str = "") -> None:
        """Llena solo lo que falta y anota de dónde salió."""
        sumo = False
        for campo, valor in (("producto", producto), ("presentacion", presentacion), ("laboratorio", laboratorio)):
            valor = (valor or "").strip()
            if valor and not getattr(self, campo):
                setattr(self, campo, valor)
                sumo = True
        if sumo and fuente not in self.fuentes:
            self.fuentes.append(fuente)


def de_la_app(codigo: str, borradores: list[dict] | None = None) -> Ficha:
    ficha = Ficha(codigo)
    for b in reversed(borradores or []):  # el último cargado primero
        if mismo_codigo(str(b.get("codigo", "")), codigo):
            ficha.completar("artículos cargados en la app", b.get("producto", ""), b.get("presentacion", ""),
                            b.get("laboratorio", ""))
    try:
        for o in proveedores.leer().ofertas:
            if o.codigo and mismo_codigo(o.codigo, codigo):
                ficha.completar("acciones de proveedores", o.producto, o.presentacion, o.laboratorio)
                break
    except Exception:
        pass
    try:
        for nombre, ruta in vademecum.fuentes().values():
            for c in vademecum.leer(ruta):
                if c.codigo and mismo_codigo(c.codigo, codigo):
                    ficha.completar(f"vademécum {nombre}", c.marca or c.producto, "", c.laboratorio)
                    break
    except Exception:
        pass
    z = zafiro.ficha(codigo)
    if z:
        ficha.completar("lista de Zafiro", z["producto"], z["presentacion"], z["laboratorio"])
    local = miniaturas.foto_local(codigo)
    if local:
        ficha.foto = str(local)
    return ficha


def _vtex_por_codigo(base: str, codigo: str) -> dict | None:
    url = (f"{base}/api/catalog_system/pub/products/search?fq="
           + urllib.parse.quote(f"alternateIds_Ean:{codigo}") + "&_from=0&_to=2")
    try:
        datos = miniaturas._pedir(url)
    except Exception:
        return None
    for prod in miniaturas._productos_vtex(datos):
        eans = {str(i.get("ean") or "") for i in prod.get("items") or [] if isinstance(i, dict)}
        if any(mismo_codigo(e, codigo) for e in eans):  # solo si el código es exactamente el mismo
            return prod
    return None


def de_la_web(ficha: Ficha) -> Ficha:
    """Lo que falte, de la web (Farmacity, Farmalife, Farmaonline), solo con el mismo código."""
    if ficha.producto and ficha.laboratorio and ficha.foto:
        return ficha
    for base in miniaturas.VTEX_TIENDAS:
        prod = _vtex_por_codigo(base, ficha.codigo)
        if not prod:
            continue
        tienda = base.split("//")[1].removeprefix("www.").split(".")[0].capitalize()
        ficha.completar(f"web ({tienda})", prod.get("productName", ""), "", prod.get("brand", ""))
        if not ficha.foto:
            ficha.foto = miniaturas._primera_imagen_vtex(prod)
        if ficha.producto and ficha.laboratorio and ficha.foto:
            break
    return ficha
