"""Imprimir y PDF para las tablas de la app (pedido de Omar, 4/12/2026): Trazabilidad de las farmacéuticas
y Reportes a Germán, con los mismos íconos clásicos que Gestión de Precios (impresora, PDF, Word, Excel).

- 🖨️ Imprimir: abre la ventana de imprimir del navegador con la tabla lista (A4 apaisada).
- PDF: la misma tabla en un PDF para bajar (sirve en el celular: se abre y se imprime o se comparte).
"""

from __future__ import annotations

import functools
import html as _html
import io
import json
from urllib.parse import quote

import streamlit as st

from lector.cache_tabla import por_tabla
import streamlit.components.v1 as components


def _svg_url(svg: str) -> str:
    return "url(\"data:image/svg+xml," + quote(svg) + "\")"


ICONO_IMPRIMIR = _svg_url(
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="6" y="2.5" width="12" height="6" rx="1" fill="#fff"'
    ' stroke="#455A64" stroke-width="1.4"/><rect x="2" y="8" width="20" height="9" rx="2.2" fill="#546E7A"/>'
    '<circle cx="18.2" cy="11" r="1" fill="#A5D6A7"/><rect x="6" y="14" width="12" height="7.5" rx="1" fill="#fff"'
    ' stroke="#455A64" stroke-width="1.4"/><path d="M8.5 17h7M8.5 19.3h5" stroke="#90A4AE" stroke-width="1.2"/></svg>')
ICONO_PDF = _svg_url(
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path d="M5 1.5h10l5 5v16H5z" fill="#fff" stroke="#C62828"'
    ' stroke-width="1.3"/><path d="M15 1.5v5h5" fill="#FFCDD2" stroke="#C62828" stroke-width="1.3"/>'
    '<rect x="2" y="11" width="15.5" height="8" rx="1.5" fill="#D32F2F"/><text x="9.75" y="17.4" font-family="Arial,Helvetica'
    ',sans-serif" font-weight="700" font-size="6.2" fill="#fff" text-anchor="middle">PDF</text></svg>')
ICONO_WORD = _svg_url(
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path d="M8 2h11.5A1.5 1.5 0 0 1 21 3.5v17a1.5 1.5 0 0 1-1.5'
    ' 1.5H8z" fill="#fff" stroke="#1E5BB8" stroke-width="1.2"/><path d="M12 7h6.5M12 10h6.5M12 13h6.5M12 16h6.5"'
    ' stroke="#2B7CD3" stroke-width="1.3"/><rect x="2" y="5.5" width="12.5" height="13" rx="1.6" fill="#185ABD"/>'
    '<text x="8.25" y="15.6" font-family="Arial,Helvetica,sans-serif" font-weight="700" font-size="9" fill="#fff"'
    ' text-anchor="middle">W</text></svg>')
ICONO_EXCEL = _svg_url(
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path d="M8 2h11.5A1.5 1.5 0 0 1 21 3.5v17a1.5 1.5 0 0 1-1.5'
    ' 1.5H8z" fill="#fff" stroke="#107C41" stroke-width="1.2"/><path d="M12 7h7M12 10.5h7M12 14h7M12 17.5h7M15.5 4v17"'
    ' stroke="#33C481" stroke-width="1.1"/><rect x="2" y="5.5" width="12.5" height="13" rx="1.6" fill="#107C41"/>'
    '<text x="8.25" y="15.6" font-family="Arial,Helvetica,sans-serif" font-weight="700" font-size="9" fill="#fff"'
    ' text-anchor="middle">X</text></svg>')


def estilo_iconos(botones: dict[str, list[str]]) -> str:
    """CSS que pone el ícono delante del texto de cada botón (por su key): {ícono: [keys]}."""
    reglas = []
    for icono, claves in botones.items():
        if claves:
            reglas.append(", ".join(f".st-key-{k} button p::before" for k in claves)
                          + f" {{ content: ''; display: inline-block; width: 1.35em; height: 1.35em; background: {icono}"
                            " center / contain no-repeat; vertical-align: -0.3em; margin-right: .45em; }")
    return "<style>" + "\n".join(reglas) + "</style>"


def _acepta_diferido() -> bool:
    """st.download_button acepta una función en vez de los datos desde Streamlit 1.54 (la nube tiene 1.67)."""
    try:
        return tuple(int(x) for x in st.__version__.split(".")[:2]) >= (1, 54)
    except ValueError:
        return False


def diferido(func, *args):
    """Para el `data` de st.download_button: el archivo (Excel, PDF) se arma recién cuando alguien toca el botón, y no en
    cada toque de la pantalla (17/12/2026: con 3.000 registros eran unos 6 s por toque). Las funciones ya guardan lo
    armado mientras la tabla no cambie (lector.cache_tabla)."""
    import functools

    llamada = functools.partial(func, *args)
    return llamada if _acepta_diferido() else llamada()


# ------------------------------------------------------------ imprimir (en el navegador)
def pedir_impresion(clave: str, pagina) -> None:
    """`pagina` es el texto HTML o una función que lo arma (se arma recién al tocar Imprimir)."""
    st.session_state.setdefault("_para_imprimir", {})[clave] = pagina


def lanzar_impresion(clave: str) -> None:
    """Abre la ventana de imprimir del navegador con la página (una sola vez por toque).
    Cada toque lleva un número distinto: si no, Streamlit reusaba el mismo cuadro y la segunda vez no
    imprimía nada (lo vio Omar el 4/12/2026)."""
    pagina = st.session_state.get("_para_imprimir", {}).pop(clave, None)
    if not pagina:
        return
    if callable(pagina):
        pagina = pagina()
    vez = st.session_state["_veces_impreso"] = st.session_state.get("_veces_impreso", 0) + 1
    components.html(f"""<!-- impresión {vez} --><script>
const f = document.createElement('iframe');
f.style.cssText = 'position:fixed;width:0;height:0;border:0;';
(document.body || document.documentElement).appendChild(f);
f.onload = () => setTimeout(() => {{ f.contentWindow.focus(); f.contentWindow.print(); }}, 200);
f.srcdoc = {json.dumps(pagina).replace("</", "<\\/")};
</script>""", height=0)


def _texto(v) -> str:
    if v is None:
        return ""
    t = str(v)
    return "" if t in ("nan", "NaT", "None") else t


@por_tabla()
def tabla_html(df, titulo: str) -> str:
    """La tabla en una página para imprimir: A4 apaisada, con el título arriba y los encabezados en violeta."""
    cab = "".join(f"<th>{_html.escape(str(c))}</th>" for c in df.columns)
    filas = "".join("<tr>" + "".join(f"<td>{_html.escape(_texto(v))}</td>" for v in fila) + "</tr>"
                    for fila in df.itertuples(index=False))
    return f"""<!doctype html><html lang="es"><head><meta charset="utf-8"><title>{_html.escape(titulo)}</title><style>
@page {{ size: A4 landscape; margin: 10mm; }}
* {{ -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
body {{ font-family: Arial, Helvetica, sans-serif; font-size: 8.5pt; color: #222; margin: 0; }}
h1 {{ font-size: 14pt; margin: 0 0 6px; color: #5B2C83; }}
table {{ border-collapse: collapse; width: 100%; }}
th {{ background: #EDE3F5; color: #3D1B5C; text-align: left; }}
th, td {{ border: 1px solid #C9BDD6; padding: 3px 4px; vertical-align: top; word-break: break-word; }}
tr {{ break-inside: avoid; }}
thead {{ display: table-header-group; }}
</style></head><body><h1>{_html.escape(titulo)}</h1><table><thead><tr>{cab}</tr></thead><tbody>{filas}</tbody></table>
</body></html>"""


@por_tabla()
def tabla_pdf(df, titulo: str) -> bytes:
    """La misma tabla en PDF (A4 apaisada), con los textos largos en varios renglones dentro de su celda."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import LongTable, Paragraph, SimpleDocTemplate, Spacer, TableStyle

    salida = io.BytesIO()
    doc = SimpleDocTemplate(salida, pagesize=landscape(A4), leftMargin=10 * mm, rightMargin=10 * mm,
                            topMargin=10 * mm, bottomMargin=10 * mm, title=titulo)
    chico = ParagraphStyle("chico", fontName="Helvetica", fontSize=7, leading=8.4)
    cabeza = ParagraphStyle("cabeza", parent=chico, fontName="Helvetica-Bold", textColor=colors.HexColor("#3D1B5C"))
    p = lambda t, e=chico: Paragraph(_html.escape(t).replace("\n", "<br/>"), e)
    columnas = [str(c) for c in df.columns]
    datos = [[p(c, cabeza) for c in columnas]]
    largos = [max([len(c)] + [len(_texto(v)) for v in df[c].head(200)]) for c in df.columns] if columnas else []
    for fila in df.itertuples(index=False):
        datos.append([p(_texto(v)) for v in fila])
    ancho = doc.width
    pesos = [min(max(n, 6), 60) for n in largos] or [1]
    anchos = [ancho * w / sum(pesos) for w in pesos]
    tabla = LongTable(datos, colWidths=anchos, repeatRows=1)
    tabla.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EDE3F5")),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#C9BDD6")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#FAF7FC")]),
    ]))
    titulo_p = Paragraph(_html.escape(titulo), ParagraphStyle("t", fontName="Helvetica-Bold", fontSize=13, leading=16,
                                                              textColor=colors.HexColor("#5B2C83")))
    doc.build([titulo_p, Spacer(1, 4 * mm), tabla])
    return salida.getvalue()


def _estilo_grande(clave: str, color: str, fondo: str) -> str:
    """El mismo tamaño y forma que el botón verde de "Descargar trazabilidad a Excel" (pedido de Omar, 4/12/2026)."""
    return (f".st-key-{clave} button {{ min-height: 3.4rem; border-radius: 14px; border: 2px solid {color} !important;"
            f" background: linear-gradient(90deg, {fondo}, #ffffff) !important; box-shadow: 0 3px 10px {color}2e; }}"
            f" .st-key-{clave} button p {{ font-size: 1.2rem !important; font-weight: 800; color: {color}; }}")


def botones(df, titulo: str, archivo: str, clave: str, grande: bool = False) -> None:
    """"Descargar en PDF" e "Imprimir" de una tabla, uno abajo del otro (en ese orden, debajo del Excel), con
    sus íconos. Con grande=True, del mismo tamaño que el botón verde de Excel de Trazabilidad."""
    k_imp, k_pdf = f"imprimir_{clave}", f"pdf_{clave}"
    estilo = estilo_iconos({ICONO_IMPRIMIR: [k_imp], ICONO_PDF: [k_pdf]})
    if grande:
        estilo = estilo.replace("</style>", _estilo_grande(k_pdf, "#C62828", "#FDECEC")
                                + _estilo_grande(k_imp, "#37474F", "#ECEFF1") + "</style>")
    st.markdown(estilo, unsafe_allow_html=True)
    st.download_button("Descargar en PDF", diferido(tabla_pdf, df, titulo), f"{archivo}.pdf", "application/pdf", key=k_pdf,
                       use_container_width=True, help="Baja la tabla en PDF (para el celular: abrir e imprimir o compartir)")
    st.button("Imprimir", key=k_imp, use_container_width=True, on_click=pedir_impresion,
              args=(k_imp, functools.partial(tabla_html, df, titulo)), help="Abre la ventana de imprimir con esta tabla")
    lanzar_impresion(k_imp)
