"""Botón "🧾 Ticket de WhatsApp" para todos los perfiles (pedido de Edu, 17/12/2026): imprime en la 3nStar el ticket
para entregar al cliente (número de WhatsApp de ventas online + QR). Por defecto 10, cada uno en su hoja con espacio
abajo para que la impresora corte sola entre uno y otro."""

import streamlit as st

import exportar
from lector import ticket_whatsapp

CLAVE = "ticket_whatsapp"
COPIAS_INICIAL = 1  # Edu, 21/12/2026: por defecto 1 copia (se pueden elegir más)


_WA = ("M17.472 14.382c-.297-.149-1.758-.867-2.03-.967-.273-.099-.471-.148-.67.15-.197.297-.767.966-.94 1.164-.173.199-.347.223-.644.075"
       "-.3-.15-1.263-.465-2.403-1.485-.888-.795-1.484-1.77-1.66-2.07-.174-.3-.019-.465.13-.615.136-.135.301-.345.451-.52.146-.181.194-.301"
       ".297-.496.1-.21.049-.375-.025-.524-.075-.15-.672-1.62-.922-2.206-.24-.584-.487-.51-.672-.51-.172-.015-.371-.015-.571-.015-.2 0-.523"
       ".074-.797.359-.273.3-1.045 1.02-1.045 2.475s1.07 2.865 1.219 3.075c.149.195 2.105 3.195 5.1 4.485.714.3 1.27.48 1.704.629.714.227"
       " 1.365.195 1.88.121.574-.091 1.767-.721 2.016-1.426.255-.705.255-1.29.18-1.425-.074-.135-.27-.21-.57-.345m-5.446 7.443h-.016c-1.77 0"
       "-3.524-.48-5.055-1.38l-.36-.214-3.75.975 1.005-3.645-.239-.375c-.99-1.576-1.516-3.391-1.516-5.26 0-5.445 4.455-9.885 9.942-9.885 2.654"
       " 0 5.145 1.035 7.021 2.91 1.875 1.859 2.909 4.35 2.909 6.99-.004 5.444-4.46 9.885-9.935 9.885M20.52 3.449C18.24 1.245 15.24 0 12.045"
       " 0 5.463 0 .104 5.334.101 11.893c0 2.096.549 4.14 1.595 5.945L0 24l6.335-1.652c1.746.943 3.71 1.444 5.71 1.447h.006c6.585 0 11.946"
       "-5.336 11.949-11.896 0-3.176-1.24-6.165-3.495-8.411")
_SVG_WA = ("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='22' height='22' viewBox='0 0 24 24'>"
           "<path fill='%2325D366' d='" + _WA + "'/></svg>")
# Nombre: "Imprimí Cartel N° [logo WhatsApp] Ventas Online" (Edu, 19/12/2026): el logo va en el medio, dibujado con CSS.
_ESTILO_LOGO = ("<style>.st-key-ticket_wa_pop button p::after { content: \" \" url(\"" + _SVG_WA + "\") \" Ventas Online\"; }</style>")


def _pedir(n_clave: str) -> None:
    n = int(st.session_state.get(n_clave, COPIAS_INICIAL))
    st.session_state.setdefault("_para_imprimir", {})[CLAVE] = ticket_whatsapp.html(n)


def mostrar() -> None:
    # Edu, 19/12/2026: impresora + logo de WhatsApp (el logo va dibujado al final del título, con CSS).
    st.markdown(_ESTILO_LOGO, unsafe_allow_html=True)
    with st.container(key="ticket_wa_pop"), st.popover("Imprimí Cartel N°",
                                                       icon=":material/print:", use_container_width=True):
        st.caption("Para entregar al cliente: número de WhatsApp y QR. Cada ticket sale en su hoja y la impresora "
                   "corta uno por uno, como los del turno.")
        k = "ticket_wa_copias"
        st.number_input("Cuántos imprimir", min_value=1, max_value=100, value=COPIAS_INICIAL, step=1, key=k)
        c1 = st
        c1.button("🖨️ Imprimir cartel para pedido de WhatsApp", key="ticket_wa_imprimir", type="primary", use_container_width=True,
                  on_click=_pedir, args=(k,))
        st.download_button("PDF (celular)", lambda: ticket_whatsapp.pdf(int(st.session_state.get(k, COPIAS_INICIAL))),
                           file_name="Ticket WhatsApp.pdf", mime="application/pdf", key="ticket_wa_pdf",
                           use_container_width=True)
        exportar.lanzar_impresion(CLAVE)
