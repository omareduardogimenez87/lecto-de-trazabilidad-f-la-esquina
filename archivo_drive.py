"""☁️ Archivo en Drive (Edu, 27/12/2026): respaldo de Zafiro, historial de Excel, carteles en PDF y manuales.

Solo perfil Omar y solo con los Secrets de Drive. Todo queda privado en «Uso - <nombre>» del Drive de Edu, con subcarpeta
por día. Nada se borra solo. No va ahí nada con datos de afiliados (DNI, padrones) ni recetas.
"""
from __future__ import annotations

from pathlib import Path

import streamlit as st

from lector import fotos_drive, registro

RAIZ = Path(__file__).resolve().parent
ARCHIVOS_ZAFIRO = [  # lo que hace falta para trabajar si se cae Zafiro: precios, ofertas y cambios
    "consultas/Zafiro_Precios.csv", "consultas/Zafiro_Cambios.csv", "consultas/Ofertas_Mes_Sucursales.xlsx",
    "consultas/Ofertas_OTC_completo.xlsx", "consultas/Ofertas_Clientes_Aprobados.csv",
]
MIMES = {".csv": "text/csv", ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
         ".pdf": "application/pdf", ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
         ".md": "text/markdown", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}


def disponible() -> bool:
    return st.session_state.get("perfil") == "Omar" and fotos_drive.listo()


def _mime(nombre: str) -> str:
    return MIMES.get(Path(nombre).suffix.lower(), "application/octet-stream")


def con_fecha(nombre: str) -> str:
    return f"{registro.ahora().strftime('%Y-%m-%d')}_{nombre}"


def respaldar_zafiro() -> tuple[int, list[str]]:
    """Sube lo que haya de ARCHIVOS_ZAFIRO. Devuelve (cuántos subió, los que fallaron o no existen)."""
    bien, mal = 0, []
    for ruta in ARCHIVOS_ZAFIRO:
        p = RAIZ / ruta
        if not p.exists():
            mal.append(f"{p.name} (no está)")
            continue
        try:
            fotos_drive.subir_archivo(p.read_bytes(), con_fecha(p.name), _mime(p.name), "Respaldo Zafiro")
            bien += 1
        except Exception:
            mal.append(p.name)
    return bien, mal


def _lista(uso: str) -> None:
    """Lo guardado en ese uso, con un botón para traer el que elijas y abrirlo o bajarlo."""
    items = fotos_drive.listar(uso)
    if not items:
        st.caption("Todavía no hay nada guardado acá (o falta pegar el script v2 de Google).")
        return
    nombres = [f"{i['dia']} · {i['nombre']}" for i in items]
    elegido = st.selectbox("Guardado", nombres, key=f"arch_sel_{uso}")
    item = items[nombres.index(elegido)]
    if st.button("📥 Traer este archivo", key=f"arch_traer_{uso}"):
        r = fotos_drive.traer(fotos_drive.PREFIJO + item["id"])
        if r is None:
            st.error("No pude traerlo de Drive. Probá de nuevo.")
        else:
            contenido, nombre, mime = r
            if mime.startswith("image/"):
                st.image(contenido, width=420)
            st.download_button("⬇️ Bajar", contenido, file_name=nombre, mime=mime or None, key=f"arch_bajar_{uso}")


def _subir(uso: str, tipos: list[str], con_prefijo_de_fecha: bool = True) -> None:
    archivos = st.file_uploader("Elegí uno o más archivos", type=tipos, accept_multiple_files=True, key=f"arch_up_{uso}")
    if archivos and st.button(f"☁️ Guardar {len(archivos)} en Drive", key=f"arch_guardar_{uso}", type="primary"):
        bien = 0
        for a in archivos:
            try:
                nombre = con_fecha(a.name) if con_prefijo_de_fecha else a.name
                fotos_drive.subir_archivo(a.getvalue(), nombre, a.type or _mime(a.name), uso)
                bien += 1
            except Exception:
                st.error(f"No pude guardar «{a.name}».")
        if bien:
            st.success(f"☁️ Guardados {bien} en «Uso - {uso}».")


def mostrar() -> None:
    if not disponible():
        st.info("☁️ Esto se activa cuando están cargados los Secrets de Drive (fotos_drive_url y fotos_drive_clave).")
        return
    st.caption("Todo queda privado en tu Drive y no se borra solo. Acá no subas padrones, DNI ni recetas.")
    t1, t2, t3, t4, t5 = st.tabs(["💾 Respaldo Zafiro", "🗂️ Historial de Excel", "🖨️ Carteles PDF", "📚 Manuales",
                                  "🧾 Recibos"])
    with t1:
        st.caption("La última lista de precios de Zafiro y las ofertas, para abrirlas desde el celular si se cae Zafiro.")
        if st.button("💾 Respaldar ahora", key="arch_respaldar", type="primary"):
            bien, mal = respaldar_zafiro()
            st.success(f"☁️ Respaldados {bien} archivos.") if bien else st.error("No se respaldó nada.")
            if mal:
                st.warning("No se pudieron: " + ", ".join(mal))
        _lista("Respaldo Zafiro")
    with t2:
        st.caption("Cada Excel de ofertas y precios con su fecha, para ver cómo cambió un precio (sirve para Power BI).")
        _subir("Historial Excel", ["xlsx", "xls", "csv", "docx"])
        _lista("Historial Excel")
    with t3:
        st.caption("Carteles ya armados, para reimprimir sin armarlos de nuevo.")
        _subir("Carteles PDF", ["pdf"])
        _lista("Carteles PDF")
    with t4:
        st.caption("Manuales y circulares de obras sociales, con el original a mano.")
        _subir("Manuales", ["pdf", "docx", "png", "jpg", "jpeg"], con_prefijo_de_fecha=False)
        _lista("Manuales")
    with t5:
        st.caption("Recibos de sueldo de los reclamos: se borran solos al resolverse y, si no, a los 2 meses. "
                   "Acá no se ven nombres ni fotos, solo la cantidad.")
        n = len(fotos_drive.listar("Recibos", 200))
        st.write(f"Recibos guardados en Drive: **{n}**")
        if n and st.checkbox("Quiero borrarlos todos ahora", key="arch_recibos_ok") and \
                st.button("🗑️ Borrar todos los recibos", key="arch_recibos_borrar"):
            malos = sum(not fotos_drive.borrar(fotos_drive.PREFIJO + r["id"], definitivo=True)
                        for r in fotos_drive.listar("Recibos", 200))
            st.warning(f"No pude borrar {malos}. Probá de nuevo.") if malos else st.success("Borrados.")
