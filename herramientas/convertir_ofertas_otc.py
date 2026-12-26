"""Pasa el Excel "Ofertas Otc" de comercial al formato de consultas/Ofertas_OTC_completo.xlsx.

Uso (10/12/2026):  python herramientas/convertir_ofertas_otc.py "Ofertas Otc.xlsx" 09-12-2026 07-01-2027
El Excel de comercial trae Id, Descripción (NOMBRE|presentación), Cod. Barra, Proveedor, OFERTA (0.25 o "2X1")
y TIPO DE OFERTAS (va a la Nota). Los 50% quedan como "2x1 / 50%" (la app los muestra -50% hasta nuevo aviso).
"""
import re, sys
from datetime import datetime
from pathlib import Path

import openpyxl
from openpyxl.styles import PatternFill, Font

src = sys.argv[1]
DESDE, HASTA = (datetime.strptime(f, "%d-%m-%Y") for f in sys.argv[2:4])
dst = Path(__file__).resolve().parent.parent / "consultas" / "Ofertas_OTC_completo.xlsx"
TIPO = {"NEGOCIADO":"Negociado","POR LIQUIDACION":"Por liquidación","VALIDACION":"Se valida","VALE SALUD":"Vale Salud: venta libre, para todos los clientes; en Zafiro se valida con los fidelizados de Mi Esquina"}
def partir(d):
    d=" ".join(str(d).split())
    if "|" in d:
        a,b=d.split("|",1); return a.strip(), b.strip()
    w=d.split(" ")
    for i,x in enumerate(w):
        if re.search(r"[a-z]", x):
            if i>0 and re.fullmatch(r"[\d.,]+", w[i-1]) and re.match(r"(mg|g|ml|mcg)\b", x): i-=1
            return " ".join(w[:i]), " ".join(w[i:])
    return d, ""
def lab(s):
    s=re.sub(r"\s+0$","",str(s or "")).strip().replace("¢","ó")
    s=" ".join(s.split())
    return {"Biosintex Retai0":"Biosintex","GlaxoSmithKline0":"GlaxoSmithKline","Opella Healthca0":"Opella Healthcare"}.get(s,s)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from lector.ofertas import suspendida  # Suerox y otros sin oferta a pedido de Edu (24/12/2026)
filas=[r for r in openpyxl.load_workbook(src,data_only=True).worksheets[0].iter_rows(min_row=2,values_only=True) if r[1] and not suspendida(str(r[1]))]
wb=openpyxl.Workbook(); ws=wb.active; ws.title="Ofertas OTC"
ws.append([f"OFERTAS OTC – FARMACIA LA ESQUINA (vigencia {DESDE:%d-%m} al {HASTA:%d-%m})"])
ws.append(['Celdas amarillas = precio regular a completar. "Paga el cliente" y "Precio por unidad" se calculan solas. Hasta nuevo aviso los 50% se muestran como -50% (no 2x1). Fuente: Excel "Ofertas Otc" de comercial. La nota dice el tipo de oferta del Excel.'])
ws.append([])
ws.append(["Id","Producto","Presentación","Cod. Barra","Laboratorio","Oferta","% Desc.","Precio regular","Unidades","Paga el cliente","Precio por unidad","Desde","Hasta","Nota"])
for c in ws[4]: c.font=Font(bold=True)
amarillo=PatternFill("solid",fgColor="FFFF00")
for r in filas:
    idp,desc,cod,prov,of,tipo=r[:6]
    prod,pres=partir(desc)
    if isinstance(of,str) and of.replace(" ","").lower()=="2x1": oferta,pct="2x1",None
    elif of is not None and abs(float(of)-0.5)<0.005: oferta,pct="2x1 / 50%",0.5
    else: oferta,pct="Descuento",float(of)
    n=ws.max_row+1
    ws.append([idp,prod,pres,str(cod) if cod else None,lab(prov),oferta,pct,None,
      f'=IF(OR(F{n}="2x1",F{n}="2x1 / 50%"),2,IF(F{n}="3x2",3,1))',
      f'=IF(H{n}="","",IF(OR(F{n}="2x1",F{n}="2x1 / 50%"),H{n},IF(F{n}="3x2",H{n}*2,IF(F{n}="2da unidad",H{n}+H{n}*(1-G{n}),H{n}*(1-G{n})))))',
      f'=IF(J{n}="","",J{n}/I{n})', DESDE, HASTA, TIPO.get(tipo, tipo)])
    ws[f"G{n}"].number_format="0%"; ws[f"H{n}"].fill=amarillo
    for k in "HJK": ws[f"{k}{n}"].number_format='"$"#,##0.00'
    for k in "LM": ws[f"{k}{n}"].number_format="dd/mm/yyyy"
for k,w in zip("ABCDEFGHIJKLMN",[12,38,30,16,20,12,8,14,9,14,14,11,11,18]): ws.column_dimensions[k].width=w
wb.save(dst); print(len(filas))
