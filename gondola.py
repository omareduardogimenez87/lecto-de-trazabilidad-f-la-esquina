"""📸 Góndola (Edu, 26/12/2026): los artículos que Claude lee de una foto de la góndola llegan agrupados
(grupo + código de barras de Zafiro) y se suman a la lista de carteles para imprimir, grupo por grupo.

Formato de texto (pegado o archivo .csv/.txt):
    # Nombre del grupo          ← o "Grupo;código;cantidad" en una fila por artículo
    7793742004346
    7790000000000 x2            ← "x2" = 2 carteles
"""
from __future__ import annotations

import io
import re
from pathlib import Path

SIN_GRUPO = "Sin grupo"


def _precio(texto: str) -> float | None:
    """"1.500,50", "1500" o "$ 1500,5" → número; vacío o raro → None."""
    t = re.sub(r"[^\d,.]", "", texto or "")
    if not t:
        return None
    if "," in t:
        t = t.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"\d{1,3}(\.\d{3})+", t):
        t = t.replace(".", "")
    try:
        return float(t)
    except ValueError:
        return None


def _item(linea: str) -> dict | None:
    """Un renglón: "código", "código x2", "código ; precio" o "Nombre ; precio" (sin código)."""
    cant = 1
    m = re.search(r"[x×]\s*(\d{1,2})\b", linea, re.I)
    if m:
        cant = int(m.group(1))
        linea = linea[:m.start()] + linea[m.end():]
    partes = [p.strip() for p in re.split(r"[;\t]", linea)]
    cod = re.fullmatch(r"\d{6,14}", partes[0].replace(".", "").replace(" ", ""))
    if cod:
        return {"codigo": cod.group(0), "nombre": "", "copias": cant,
                "precio": _precio(partes[1]) if len(partes) > 1 else None}
    if len(partes) > 1 and re.search(r"[A-Za-zÁÉÍÓÚáéíóúÑñ]", partes[0]):
        return {"codigo": "", "nombre": partes[0], "copias": cant, "precio": _precio(partes[1])}
    return None


def leer(texto: str) -> dict[str, list[dict]]:
    """Texto → {grupo: [artículos]}. Respeta el orden; el mismo artículo repetido suma cartel."""
    grupos: dict[str, list[dict]] = {}
    actual = SIN_GRUPO
    for linea in (texto or "").splitlines():
        linea = linea.strip()
        if not linea:
            continue
        if linea.startswith("#"):
            actual = linea.lstrip("# ").strip() or SIN_GRUPO
            continue
        it = _item(linea)
        if not it:
            continue
        lista = grupos.setdefault(actual, [])
        for o in lista:
            if (o["codigo"], o["nombre"]) == (it["codigo"], it["nombre"]):
                o["copias"] += it["copias"]
                o["precio"] = it["precio"] or o["precio"]
                break
        else:
            lista.append(it)
    return grupos


def leer_archivo(nombre: str, datos: bytes) -> dict[str, list[dict]]:
    if nombre.lower().endswith((".xlsx", ".xlsm")):
        from openpyxl import load_workbook

        hoja = load_workbook(io.BytesIO(datos), read_only=True, data_only=True).active
        filas = [";".join("" if c is None else str(c).split(".0")[0] if isinstance(c, float) else str(c) for c in r)
                 for r in hoja.iter_rows(values_only=True)]
        return leer("\n".join(filas))
    return leer(datos.decode("utf-8-sig", errors="replace"))


def ejemplo() -> str:
    return "# Góndola 1\n7793742004346\n7790000000000 x2\n# Góndola 2\n7791111111111"


def leer_codigos_foto(img) -> list[str]:
    """Todos los códigos de barras (EAN-13, EAN-8, UPC) legibles en una foto de góndola, sin repetidos.

    Prueba la foto entera y, por si los códigos salen chicos, 4 cuadrantes con solapamiento. Solo lee barras
    exactas: lo que no tiene código a la vista (frentes de caja, nombres) NO se lee ni se adivina.
    La foto no se guarda: se trabaja en memoria."""
    import warnings

    try:
        import zxingcpp
    except ImportError:
        return []
    from PIL import ImageOps

    with warnings.catch_warnings():
        warnings.simplefilter("ignore", DeprecationWarning)
        formatos = (zxingcpp.BarcodeFormat.EAN13 | zxingcpp.BarcodeFormat.EAN8 | zxingcpp.BarcodeFormat.UPCA
                    | zxingcpp.BarcodeFormat.UPCE)
    base = ImageOps.exif_transpose(img).convert("L")
    base.thumbnail((3200, 3200))
    w, h = base.size
    trozos = [base] + [base.crop(c) for c in ((0, 0, int(w * .6), int(h * .6)), (int(w * .4), 0, w, int(h * .6)),
                                              (0, int(h * .4), int(w * .6), h), (int(w * .4), int(h * .4), w, h))]
    hallados: list[str] = []
    for t in trozos:
        for binarizador in (zxingcpp.Binarizer.LocalAverage, zxingcpp.Binarizer.GlobalHistogram):
            for r in zxingcpp.read_barcodes(t, formats=formatos, try_rotate=True, try_invert=True,
                                            try_downscale=True, binarizer=binarizador):
                if r.text and r.text not in hallados:
                    hallados.append(r.text)
    return hallados


def _leer_fotos(archivos, ficha) -> None:
    """Lee las fotos subidas (cámara o galería) y deja un grupo por foto en la sesión."""
    import streamlit as st
    from PIL import Image

    grupos = st.session_state.setdefault("_gondola_fotos", {})
    for a in archivos:
        try:
            try:
                from pillow_heif import register_heif_opener
                register_heif_opener()
            except Exception:
                pass
            img = Image.open(a)
            codigos = leer_codigos_foto(img)
            from lector import gondola_nombres
            _, por_nombre = gondola_nombres.leer_foto(img)
        except Exception:
            codigos, por_nombre = [], []
        nombre = f"Foto {len(grupos) + 1}"
        try:  # en memoria: solo se guarda en Drive si Omar toca "Guardar en Drive"
            st.session_state.setdefault("_gondola_para_drive", {})[nombre] = a.getvalue()
        except Exception:
            pass
        if por_nombre:
            st.session_state.setdefault("_gondola_nombres", {})[nombre] = por_nombre
            st.toast(f"📝 {nombre}: leí {len(por_nombre)} nombre(s). Confirmalos abajo.")
        if codigos:
            grupos[nombre] = [{"codigo": c, "nombre": "", "copias": 1, "precio": None} for c in codigos]
            st.toast(f"📷 {nombre}: leí {len(codigos)} código(s) de barras.")
        elif not por_nombre:
            st.session_state.setdefault("_gondola_sin_leer", []).append(nombre)
            try:  # en memoria nada más: solo si Omar la manda a Claude se guarda (y se borra al leerla)
                st.session_state.setdefault("_gondola_sin_leer_bytes", {})[nombre] = a.getvalue()
            except Exception:
                pass


def botones_foto(ficha) -> None:
    """Dos accesos directos arriba: 📷 Cámara (abre la cámara del celular) y 🖼️ Galería (elige fotos guardadas)."""
    import streamlit as st
    import streamlit.components.v1 as components

    ronda = st.session_state.get("_gondola_ronda", 0)
    import base64

    def icono(trazos: str) -> str:
        svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><circle cx="32" cy="32" r="31" fill="#ffffff"/>'
               '<g fill="none" stroke="#6A1B9A" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round">'
               + trazos + "</g></svg>")
        return "url(data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode() + ")"

    cam_svg = icono('<path d="M14 22h8l3-5h14l3 5h8a3 3 0 0 1 3 3v19a3 3 0 0 1-3 3H14a3 3 0 0 1-3-3V25a3 3 0 0 1 3-3z"/>'
                    '<circle cx="32" cy="35" r="8"/>')
    gal_svg = icono('<rect x="12" y="14" width="40" height="36" rx="4"/><circle cx="24" cy="26" r="4"/>'
                    '<path d="M12 44l11-10 9 8 8-7 12 11"/>')
    st.markdown(
        "<style>"
        ".st-key-gond_botones [data-testid='stHorizontalBlock'] { flex-wrap: nowrap !important; gap: .7rem; }"
        ".st-key-gond_botones [data-testid='stColumn'] { min-width: 0 !important; }"
        ".st-key-gond_botones label, .st-key-gond_botones small, .st-key-gond_botones [data-testid='stFileUploaderDropzoneInstructions'],"
        " .st-key-gond_botones [data-testid='stFileUploaderFile'] { display: none !important; }"
        ".st-key-gond_botones [data-testid='stFileUploaderDropzone'] { position: relative; min-height: 10.5rem; padding: 0;"
        " border: none; border-radius: 22px; color: #fff; box-shadow: 0 6px 16px rgba(106,27,154,.28); }"
        ".st-key-gond_cam [data-testid='stFileUploaderDropzone'] { background: linear-gradient(160deg, #8E24AA, #5E1A8C); }"
        ".st-key-gond_gal [data-testid='stFileUploaderDropzone'] { background: linear-gradient(160deg, #1E9AA8, #156C76); }"
        ".st-key-gond_botones [data-testid='stFileUploaderDropzone']::before { content: ''; position: absolute; left: 50%; top: 1.2rem;"
        " width: 4.4rem; height: 4.4rem; margin-left: -2.2rem; background-size: contain; filter: drop-shadow(0 2px 4px rgba(0,0,0,.25)); }"
        f".st-key-gond_cam [data-testid='stFileUploaderDropzone']::before {{ background-image: {cam_svg}; }}"
        f".st-key-gond_gal [data-testid='stFileUploaderDropzone']::before {{ background-image: {gal_svg}; }}"
        ".st-key-gond_botones [data-testid='stFileUploaderDropzone']::after { position: absolute; left: 0; right: 0; bottom: 1.1rem;"
        " text-align: center; font-weight: 800; font-size: 1.15rem; line-height: 1.2; letter-spacing: .2px; }"
        ".st-key-gond_cam [data-testid='stFileUploaderDropzone']::after { content: 'Sacar foto'; }"
        ".st-key-gond_gal [data-testid='stFileUploaderDropzone']::after { content: 'Elegir de la galería'; }"
        ".st-key-gond_botones button { position: absolute; inset: 0; width: 100%; height: 100%; opacity: 0; cursor: pointer; }"
        "</style>", unsafe_allow_html=True)
    # La cámara: el input abre directo la cámara trasera (capture) como en el escáner de Precios.
    components.html("<script>const d=window.parent.document;function aj(){d.querySelectorAll('.st-key-gond_cam input[type=file]')"
                    ".forEach(i=>{if(i.getAttribute('capture')!=='environment')i.setAttribute('capture','environment');"
                    "i.setAttribute('accept','image/*');});}aj();new MutationObserver(aj).observe(d.body,{childList:true,subtree:true});</script>",
                    height=0)
    tipos = ["jpg", "jpeg", "png", "webp", "heic", "heif"]
    with st.container(key="gond_botones"):
        c1, c2 = st.columns(2)
        with c1, st.container(key="gond_cam"):
            cam = st.file_uploader("Cámara", type=tipos, key=f"gond_cam_{ronda}")
        with c2, st.container(key="gond_gal"):
            gal = st.file_uploader("Galería", type=tipos, accept_multiple_files=True, key=f"gond_gal_{ronda}")
    archivos = ([cam] if cam is not None else []) + list(gal or [])
    if archivos:
        _leer_fotos(archivos, ficha)
        st.session_state["_gondola_ronda"] = ronda + 1  # vacía las fotos: no se guardan
        st.rerun()
    st.caption("Leo el **texto de los envases** (nombres) y los **códigos de barras** visibles. Lo que el texto no "
               "define (varias presentaciones) lo elegís vos; nada se suma solo ni se adivina. Para fotos difíciles, "
               "mandame la foto por el chat y la leo yo.")
    if st.session_state.get("_gondola_sin_leer"):
        st.warning("No pude leer nombres ni códigos en: " + ", ".join(st.session_state["_gondola_sin_leer"])
                   + ". Probá de más cerca, derecha y con buena luz, o mandame la foto por el chat.")
    panel_drive()
    panel_claude()
    if (st.session_state.get("_gondola_fotos") or st.session_state.get("_gondola_nombres")) and st.button("🧹 Borrar las fotos leídas", key="gond_borrar_fotos"):
        st.session_state.pop("_gondola_fotos", None)
        st.session_state.pop("_gondola_sin_leer", None)
        st.session_state.pop("_gondola_sin_leer_bytes", None)
        st.session_state.pop("_gondola_nombres", None)
        st.rerun()


def confirmar_nombres(plata) -> None:
    """📝 Nombres leídos de la foto (OCR): cada marca trae sus presentaciones de Zafiro y se elige a mano.
    Nada se suma solo; lo no elegido queda afuera. Lo elegido pasa a un grupo de la lista de abajo."""
    import streamlit as st

    por_foto = st.session_state.get("_gondola_nombres") or {}
    if not por_foto:
        return
    st.markdown("### 📝 Nombres leídos: confirmá cada uno")
    st.caption("Leí estas marcas en el texto de la foto. Elegí la presentación correcta de Zafiro; si no es, dejá "
               "«— ninguna —». Nada se suma solo.")
    for foto, cands in por_foto.items():
        elegidas = []
        with st.expander(f"📷 {foto} · {len(cands)} nombre(s) leído(s)", expanded=True):
            for i, c in enumerate(cands):
                ops = c["opciones"]
                etiquetas = {o["ean"]: f"{o['descripcion'].replace('|', ' ').strip()} · {plata(float(o['precio']))}"
                             for o in ops}
                mas = f" (hay {c['total']} en total, muestro las {len(ops)} más parecidas)" if c["total"] > len(ops) else ""
                e = st.selectbox(f"«{c['leido'].upper()}»{mas}", ["— ninguna —"] + list(etiquetas),
                                 format_func=lambda k, et=etiquetas: k if k == "— ninguna —" else et[k],
                                 key=f"gond_nom_{foto}_{i}")
                if e != "— ninguna —":
                    elegidas.append(e)
            if st.button(f"✅ Pasar lo elegido de «{foto}» a la lista de abajo", key=f"gond_pasar_{foto}",
                         type="primary", disabled=not elegidas):
                grupos = st.session_state.setdefault("_gondola_fotos", {})
                grupos[f"{foto} (por nombre)"] = [{"codigo": c, "nombre": "", "copias": 1, "precio": None}
                                                  for c in dict.fromkeys(elegidas)]
                st.session_state["_gondola_nombres"].pop(foto, None)
                st.rerun()


def antes_y_despues() -> None:
    """↔️ La misma góndola en dos fechas, una al lado de la otra (fotos guardadas en «Uso - Góndolas»)."""
    import streamlit as st
    import guardar_en_drive
    from lector import fotos_drive

    if not guardar_en_drive.disponible():
        st.info("Se activa con el perfil Omar y los Secrets de Drive. Guardá las fotos con ☁️ en «Desde foto».")
        return
    fotos = [f for f in fotos_drive.listar("Góndolas", 100) if f.get("mime", "").startswith("image/")]
    if len(fotos) < 2:
        st.caption("Hacen falta al menos 2 fotos guardadas en Drive (☁️ Guardar en «Desde foto»; si ya guardaste, "
                   "falta pegar el script v2).")
        return
    nombres = [f"{f['dia']} · {f['nombre']}" for f in fotos]
    c1, c2 = st.columns(2)
    antes = c1.selectbox("Antes", nombres, index=min(1, len(nombres) - 1), key="gond_antes")
    despues = c2.selectbox("Después", nombres, index=0, key="gond_despues")
    if st.button("↔️ Mostrar lado a lado", key="gond_lado", type="primary"):
        for col, elegido, rotulo in ((c1, antes, "Antes"), (c2, despues, "Después")):
            r = fotos_drive.traer(fotos_drive.PREFIJO + fotos[nombres.index(elegido)]["id"])
            if r is None:
                col.error("No pude traer la foto.")
            else:
                col.image(r[0], caption=f"{rotulo}: {elegido}", use_container_width=True)


def panel_drive() -> None:
    """☁️ Guardar en Drive: cada foto sacada o elegida se guarda solo si Omar lo pide (carpeta «Uso - Góndolas»)."""
    import streamlit as st
    import guardar_en_drive

    fotos = st.session_state.get("_gondola_para_drive") or {}
    if not fotos or not guardar_en_drive.disponible():
        return
    with st.expander(f"☁️ Guardar fotos en mi Drive ({len(fotos)})"):
        st.caption("Nada se guarda solo. Las fotos de góndola quedan privadas en tu Drive y no se borran solas.")
        for nombre, contenido in list(fotos.items()):
            if guardar_en_drive.boton("Góndolas", nombre, contenido, f"☁️ Guardar «{nombre}» en Drive"):
                fotos.pop(nombre, None)
                st.rerun()


def panel_claude() -> None:
    """📨 Mandar a Claude: las fotos que la app no pudo leer las lee Claude en el chat y la respuesta vuelve acá.
    Solo en el perfil Omar. La foto queda guardada en la planilla hasta que Claude la lee y después se borra."""
    import streamlit as st

    if st.session_state.get("perfil") != "Omar":
        return
    from lector import gondola_pendientes as gp

    sin_leer = st.session_state.get("_gondola_sin_leer_bytes") or {}
    for nombre, contenido in list(sin_leer.items()):
        if st.button(f"📨 Mandar «{nombre}» a Claude para que la lea", key=f"gond_mandar_{nombre}", type="primary"):
            try:
                gp.mandar(contenido, st.session_state.get("persona_activa") or "Omar")
                sin_leer.pop(nombre, None)
                st.session_state["_gondola_sin_leer"] = [n for n in st.session_state.get("_gondola_sin_leer", []) if n != nombre]
                st.toast("📨 Foto mandada. Escribile a Claude en el chat: «leé las pendientes».")
                st.rerun()
            except ValueError as e:
                st.error(str(e))
            except Exception:
                st.error("No pude guardar la foto en la planilla. Probá de nuevo en un rato.")
    try:
        filas = gp.leer()
    except Exception:
        return
    if not filas:
        return
    with st.expander(f"📨 Fotos con Claude ({len(filas)})", expanded=any(f["estado"] == gp.LEIDA for f in filas)):
        st.caption("Pendiente: escribile a Claude en el chat «leé las pendientes». Cuando la lee, aparece acá su "
                   "lectura y la foto se borra de la planilla.")
        if st.button("🔄 Ver si ya las leyó", key="gond_ver_claude"):
            st.rerun()
        for f in filas:
            icono = {"pendiente": "⏳", "leída": "✅", "no se pudo": "⚠️"}.get(f["estado"], "•")
            st.markdown(f"{icono} **{f['fecha']}** · {f['quien']} · {f['estado']}")
            if f["estado"] != gp.PENDIENTE:
                if f.get("respuesta"):
                    st.code(f["respuesta"], language=None)
                c1, c2 = st.columns(2)
                if f["estado"] == gp.LEIDA and f.get("respuesta") and c1.button(
                        "➕ Pasar a la lista de abajo", key=f"gond_pasar_claude_{f['id']}", type="primary"):
                    grupos = st.session_state.setdefault("_gondola_fotos", {})
                    for g, filas_g in leer(f["respuesta"]).items():
                        grupos[f"Claude {f['fecha'][:5]} · {g}"] = filas_g
                    gp.borrar(f["id"])
                    st.rerun()
            if f["estado"] != gp.PENDIENTE and st.button("🗑️ Borrar", key=f"gond_borrar_claude_{f['id']}"):
                gp.borrar(f["id"])
                st.rerun()
            elif f["estado"] == gp.PENDIENTE and st.button("🗑️ Cancelar y borrar la foto", key=f"gond_cancelar_{f['id']}"):
                gp.borrar(f["id"])
                st.rerun()


def mostrar(sumar, ficha, plata, sumar_a_mano) -> None:
    """sumar(codigo) suma un cartel con el precio de Zafiro; ficha(codigo) → dict de Zafiro o None; plata(n) → "$1.234,00";
    sumar_a_mano(codigo, nombre, precio) suma un cartel con el precio escrito acá."""
    import streamlit as st

    st.caption("Mandame la foto por el chat: te devuelvo los grupos listos para pegar acá (o un archivo para subir).")
    with st.expander("❓ Cómo se arma"):
        st.markdown("Cada grupo empieza con `# Nombre`. Abajo, un código de barras por renglón; `x2` al final pide "
                    "2 carteles. Lo que no tiene precio queda aparte para que lo completes antes de imprimir "
                    "(también se puede escribir `código ; precio` o `Nombre ; precio`).")
        st.code(ejemplo())
    botones_foto(ficha)
    confirmar_nombres(plata)
    texto = st.text_area("Pegá acá los grupos", key="gondola_texto", height=150)
    arch = st.file_uploader("o subí el archivo (.csv, .txt, .xlsx)", type=["csv", "txt", "xlsx"], key="gondola_arch")
    grupos = {g: list(f) for g, f in st.session_state.get("_gondola_fotos", {}).items()}
    for g, filas in leer(texto).items():
        grupos.setdefault(g, []).extend(filas)
    if arch is not None:
        for g, filas in leer_archivo(arch.name, arch.getvalue()).items():
            grupos.setdefault(g, []).extend(filas)
    if not grupos:
        st.info("Todavía no hay grupos cargados.")
        return
    hechos = st.session_state.setdefault("_gondola_hechos", set())
    st.markdown(f"**{len(grupos)} grupo(s), {sum(len(f) for f in grupos.values())} artículos**")
    for g, filas in grupos.items():
        con_precio, sin_precio = [], []
        for it in filas:
            f = ficha(it["codigo"]) if it["codigo"] else None
            precio = it["precio"] or (f or {}).get("precio")
            (con_precio if precio else sin_precio).append((it, f, precio))
        with st.expander(f"📦 {g} · {len(filas)} artículos" + (" ✅" if g in hechos else "")):
            st.caption("📦 Stock: todavía no hay stock de Mitre cargado. Cuando esté, se va a mostrar acá.")
            for it, f, precio in con_precio:
                nombre = (f"{f['producto']} {f.get('presentacion', '')}".strip() if f
                          else it["nombre"] or it["codigo"])
                st.markdown(f"• {nombre} · {plata(precio)}" + (f" · ×{it['copias']}" if it["copias"] > 1 else ""))
            completados = []
            if sin_precio:
                st.markdown("**Sin precio, completalo para imprimirlo:**")
            for i, (it, f, _) in enumerate(sin_precio):
                nombre = (f"{f['producto']} {f.get('presentacion', '')}".strip() if f
                          else it["nombre"] or f"Código {it['codigo']} (no está en Zafiro)")
                c1, c2 = st.columns([3, 2])
                c1.markdown(f"⚠️ {nombre}")
                p = c2.number_input("Precio", min_value=0.0, step=100.0, format="%.2f",
                                    key=f"gond_p_{g}_{it['codigo'] or it['nombre']}_{i}", label_visibility="collapsed")
                if p > 0:
                    completados.append((it, f, p, nombre))
            if st.button(f"➕ Sumar «{g}» a la lista para imprimir", key=f"gond_sumar_{g}", type="primary"):
                for it, f, precio in con_precio:
                    for _ in range(it["copias"]):
                        if it["precio"] or not it["codigo"]:
                            sumar_a_mano(it["codigo"], it["nombre"], precio)
                        else:
                            sumar(it["codigo"])
                for it, f, p, nombre in completados:
                    for _ in range(it["copias"]):
                        sumar_a_mano(it["codigo"], nombre, p)
                hechos.add(g)
                quedan = len(sin_precio) - len(completados)
                st.success("Sumado. Está en la lista de 📟 Escanear y armar carteles, lista para imprimir."
                           + (f" Quedaron {quedan} sin precio: completalos y volvé a tocar el botón." if quedan else ""))


CROQUIS = Path(__file__).resolve().parent / "consultas" / "Croquis_Gondola_OTC.jpg"  # fuera de static/ (no se abre por dirección directa)

CRITERIO = """**Cómo se arma una góndola (criterio de Omar)**
- Las góndolas miden más o menos **1,50 m** de alto.
- **A la altura de la vista:** lo más rentable (y lo que más se vende). Se ve primero y no cuesta alcanzarlo.
- **Abajo:** lo menos rentable o lo que menos stock tiene. Se ve menos y cuesta agacharse.
- Se agrupa por bloques de competencia (por ejemplo ibuprofenos, paracetamol y aspirina).
- Si falta stock: ampliar el producto vecino del mismo bloque con mayor rentabilidad.
- El croquis es una **guía**, no la góndola real. Más adelante: armar por stock y rentabilidad cuando se cargue el stock."""


def mostrar_armado() -> None:
    """🧭 Armado: croquis de referencia y criterio de ubicación. Lo ve todo el que entra a Gestión de Precios
    (Edu, 26/12/2026: la rentabilidad está a la vista de todos); el link de clientes no lo tiene."""
    import streamlit as st

    st.markdown(CRITERIO)
    if CROQUIS.exists():
        st.image(CROQUIS.read_bytes(), caption="Croquis OTC de referencia (2,66 m, 6 estantes, 60 frentes).",
                 use_container_width=True)
