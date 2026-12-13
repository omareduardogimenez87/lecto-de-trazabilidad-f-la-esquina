"""Guarda las ofertas de la tanda que se va a reemplazar, para que sigan en "⚠️ Carteles a retirar".

Uso (ANTES de cambiar consultas/Ofertas_Mes_Sucursales.xlsx por el nuevo de comercial):
    python herramientas/guardar_tanda_anterior.py [consultas/Ofertas_Mes_Sucursales.xlsx]
Suma las filas a consultas/Carteles_Tanda_Anterior.csv (sin repetir). Cada vencimiento tiene su botón activo
una semana desde que vence; lo más viejo del CSV no se ve y se puede borrar.
"""
import csv
import sys
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from lector import carteles, ofertas  # noqa: E402

origen = Path(sys.argv[1]) if len(sys.argv) > 1 else ofertas.ARCHIVO_MES
destino = carteles.ARCHIVO_TANDA_ANTERIOR
lista = ofertas.leer_mes(origen, hoy=date.today())
nuevas = [[o.hasta.isoformat(), o.codigo, o.producto, o.presentacion, o.laboratorio, o.oferta] for o in lista if o.hasta]
viejas = carteles.tanda_anterior(destino)
claves = {tuple(f[:4]) for f in viejas}
todas = viejas + [f for f in nuevas if tuple(f[:4]) not in claves]
with open(destino, "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f, delimiter=";")
    w.writerow(["hasta", "codigo", "producto", "presentacion", "laboratorio", "oferta"])
    w.writerows(todas)
print(f"{len(todas) - len(viejas)} ofertas nuevas guardadas en {destino.name} ({len(todas)} en total)")
