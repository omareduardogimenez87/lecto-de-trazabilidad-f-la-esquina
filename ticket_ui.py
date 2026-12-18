"""Botón "🧾 Ticket de WhatsApp" para todos los perfiles (pedido de Edu, 17/12/2026): imprime en la 3nStar el ticket
para entregar al cliente (número de WhatsApp de ventas online + QR). Por defecto 10, cada uno en su hoja con espacio
abajo para que la impresora corte sola entre uno y otro."""

import streamlit as st

import exportar
from lector import ticket_whatsapp

CLAVE = "ticket_whatsapp"
COPIAS_INICIAL = 5


def _pedir(n_clave: str) -> None:
    n = int(st.session_state.get(n_clave, COPIAS_INICIAL))
    st.session_state.setdefault("_para_imprimir", {})[CLAVE] = ticket_whatsapp.html(n)


def mostrar() -> None:
    with st.popover("🧾 Imprimir WhatsApp Ventas Online", use_container_width=True):
        st.caption("Para entregar al cliente: número de WhatsApp y QR. Salen todos en una sola hoja, con espacio "
                   "y una línea de puntos entre uno y otro.")
        k = "ticket_wa_copias"
        st.number_input("Cuántos imprimir", min_value=1, max_value=100, value=COPIAS_INICIAL, step=1, key=k)
        c1 = st
        c1.button("🖨️ Imprimir cartel para pedido de WhatsApp", key="ticket_wa_imprimir", type="primary", use_container_width=True,
                  on_click=_pedir, args=(k,))
        st.download_button("PDF (celular)", lambda: ticket_whatsapp.pdf(int(st.session_state.get(k, COPIAS_INICIAL))),
                           file_name="Ticket WhatsApp.pdf", mime="application/pdf", key="ticket_wa_pdf",
                           use_container_width=True)
        exportar.lanzar_impresion(CLAVE)
