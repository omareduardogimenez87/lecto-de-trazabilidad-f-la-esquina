"""Cruza TODAS las ofertas (sucursales, proveedores, Word de comercial) con el último listado de Zafiro y arma UN Excel.

Uso:  python herramientas/cruce_zafiro.py aaaa-mm-dd salida.xlsx
(el día es el que se quiere mirar: ej. 2027-01-04 para ver las ofertas de la quincena que empieza ese lunes)

Hojas: Carteles a imprimir (primero los que con el precio del Excel dirían menos de lo que cobra la caja), Dudosos a confirmar
(con columnas para tildar/corregir), Sin precio o sin código, Word vs Excel, Proveedores y Qué se cargó.
No lleva costos. Regla de Edu: Zafiro = precio regular; % = Zafiro x (1 - %); precio fijo queda y se calcula el % real.
"""
import sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
from lector import ofertas, precios, proveedores, zafiro  # noqa: E402


def _f(d):
    return f"{d:%d/%m/%Y}" if d else ""


def hoja(wb, titulo, cols, filas, anchos=None):
    ws = wb.create_sheet(titulo[:31])
    ws.append(cols)
    for c in ws[1]:
        c.font, c.fill = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="4C2F96")
    for f in filas:
        ws.append(list(f))
    for i, c in enumerate(cols, 1):
        ws.column_dimensions[get_column_letter(i)].width = (anchos or {}).get(c, 18)
    ws.freeze_panes = "A2"
    return ws


def main(dia: date, salida: str) -> None:
    mes = [o for o in ofertas.leer_mes(hoy=dia) if o.vigencia(dia) == "vigente"]
    word = [o for o in precios.leer() if o.vigencia(dia) == "vigente"]
    prov = [o for o in proveedores.leer(hoy=dia).ofertas if o.vigencia(dia) == "vigente"]
    todas = mes + prov  # el Word se compara aparte (trae las mismas ofertas que el Excel de sucursales)
    wb = Workbook()
    wb.remove(wb.active)

    # 1) Carteles a imprimir: cuánto diría el Excel y cuánto tiene que decir con el regular de Zafiro
    filas = []
    for o in todas:
        if o.precio_excel is not None and o.oferta_excel is not None and o.precio_oferta is not None:
            dif = o.precio_oferta - o.oferta_excel
            filas.append((o.producto + " " + o.presentacion, o.codigo, o.laboratorio or o.origen or "Sucursales",
                          f"{round((o.descuento or 0) * 100)}%", o.oferta_excel, o.precio_oferta, round(dif, 2), o.precio_excel,
                          o.precio, _f(o.hasta),
                          "Con el Excel diría MENOS de lo que cobra la caja" if dif > 0 else "Con el Excel diría MÁS que la caja"))
    filas.sort(key=lambda f: -f[6])
    hoja(wb, "Carteles a imprimir", ["Producto", "Código", "Origen", "%", "Oferta según Excel $", "Tiene que decir $", "Diferencia $",
                                      "Regular Excel $", "Regular Zafiro $", "Vence", "Qué pasa"], filas, {"Producto": 44, "Qué pasa": 46})

    # 2) Dudosos
    dud = zafiro.dudosas_vigentes(todas, dia)
    hoja(wb, "Dudosos a confirmar", ["Producto", "Código", "Precio Excel $", "Precio Zafiro $", "Fecha Zafiro", "Tanda desde",
                                      "✔ Cuál vale (Excel o Zafiro)", "Corregir a $"],
         [(o.producto + " " + o.presentacion, o.codigo, o.precio, p, f, _f(o.desde), "", "") for o, p, f in dud],
         {"Producto": 44, "✔ Cuál vale (Excel o Zafiro)": 26})

    # 3) Sin precio o sin código en Zafiro
    sin = []
    for o in todas:
        if not o.codigo or not o.codigo.isdigit():
            continue
        z = zafiro.ficha(o.codigo)
        if z is None:
            sin.append((o.producto + " " + o.presentacion, o.codigo, o.laboratorio or o.origen or "Sucursales", o.oferta,
                        o.precio, "El código no está en Zafiro"))
        elif o.precio is None and o.precio_oferta is None:
            sin.append((o.producto + " " + o.presentacion, o.codigo, o.laboratorio or o.origen or "Sucursales", o.oferta,
                        None, "Está en Zafiro pero sin precio (de relleno o en blanco)"))
    hoja(wb, "Sin precio o sin código", ["Producto", "Código", "Origen", "Oferta", "Precio Excel $", "Motivo"], sin,
         {"Producto": 44, "Motivo": 50})

    # 4) Word vs Excel (por código)
    ex = {o.codigo.lstrip("0"): o for o in mes if o.codigo}
    wd = {o.codigo.lstrip("0"): o for o in word if o.codigo}
    dif = []
    # El Word trae algunas ofertas de línea completa sin código ("TODAS LAS REFERENCIAS"): el Excel las abre por código.
    # Se comparan por nombre y precio de oferta: si coinciden, no es una diferencia.
    por_nombre = {" ".join(o.producto.lower().split()): o for o in word if not o.codigo}

    def _igual_que_la_linea(e):
        w = por_nombre.get(" ".join(e.producto.lower().split()))
        if not w:
            return False
        oe, ow = e.oferta_excel or e.precio_oferta, w.oferta_excel or w.precio_oferta
        return round((e.descuento or 0) * 100) == round((w.descuento or 0) * 100) and (not oe or not ow or abs(oe - ow) < 0.02)

    for c in sorted(set(ex) | set(wd)):
        e, w = ex.get(c), wd.get(c)
        if e and not w:
            if _igual_que_la_linea(e):
                continue
            dif.append((e.producto, c, "Solo en el Excel", f"{round((e.descuento or 0) * 100)}%", e.precio_oferta, "", "", ""))
        elif w and not e:
            dif.append((w.producto, c, "Solo en el Word", "", "", f"{round((w.descuento or 0) * 100)}%", w.precio_oferta, w.precio))
        else:
            # Lo que importa es lo que paga el cliente: el % y el precio de oferta. El regular solo se compara si los dos lo traen
            # (en las ofertas de precio fijo el Word no trae regular y el Excel sí: eso no es una diferencia).
            pe, pw = round((e.descuento or 0) * 100), round((w.descuento or 0) * 100)
            oe = round(e.oferta_excel or e.precio_oferta or 0, 2)
            ow = round(w.oferta_excel or w.precio_oferta or 0, 2)
            re_, rw = e.precio_excel or e.precio, w.precio_excel or w.precio
            if pe != pw or (oe and ow and abs(oe - ow) > 0.01) or (re_ and rw and abs(re_ - rw) > 0.01):
                dif.append((e.producto, c, "Distinto", f"{pe}%", oe or "", f"{pw}%", ow or "", rw or ""))
    sin_codigo_w = [o for o in word if not o.codigo]
    hoja(wb, "Word vs Excel", ["Producto", "Código", "Diferencia", "% Excel", "Oferta Excel $", "% Word", "Oferta Word $", "Regular Word $"],
         dif, {"Producto": 44})
    if sin_codigo_w:
        wb["Word vs Excel"].append([])
        wb["Word vs Excel"].append([f"El Word trae {len(sin_codigo_w)} ofertas sin código (toda la línea / todas las referencias): no se comparan por código."])

    # 5) Proveedores
    por = defaultdict(Counter)
    for o in prov:
        por[(o.laboratorio, o.desde, o.hasta)]["ofertas"] += 1
        if o.precio is None:
            por[(o.laboratorio, o.desde, o.hasta)]["sin precio Zafiro"] += 1
    hoja(wb, "Proveedores", ["Proveedor", "Desde", "Hasta", "Ofertas", "Sin precio en Zafiro"],
         [(k[0], _f(k[1]), _f(k[2]), v["ofertas"], v["sin precio Zafiro"]) for k, v in sorted(por.items(), key=lambda x: (x[0][0], x[0][1]))])

    c = zafiro.cargas()
    hoja(wb, "Qué se cargó", ["Concepto", "Cantidad"], [
        ("Día mirado", _f(dia)), ("Ofertas de sucursales vigentes", len(mes)), ("Ofertas de proveedores vigentes", len(prov)),
        ("Ofertas del Word vigentes", len(word)), ("Último listado de Zafiro cargado", c[0]["carga"] if c else ""),
        ("Carteles que cambian por el regular de Zafiro", sum(1 for f in filas)), ("Dudosos", len(dud)), ("Sin precio o sin código", len(sin)),
        ("Diferencias Word vs Excel", len(dif))])
    wb.save(salida)
    print("Guardado:", salida, {w.title: w.max_row - 1 for w in wb.worksheets})


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    main(date.fromisoformat(sys.argv[1]), sys.argv[2])
