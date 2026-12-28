"""Perfiles de entrada (pedido de Edu, 4/12/2026).

Cada contraseña abre la app con lo que ve ese perfil, sin elegir nada más. Las contraseñas van en
Streamlit Secrets (nunca acá), con el nombre que dice "clave". Para cambiar qué ve un perfil, se
agregan o se sacan palabras de su lista "ve":

  asistente     el buscador del Asistente (arriba de todo)
  trazabilidad  Control de trazabilidad (leer fotos y Lo grabado)
  registros     A Registrar y Archivados de las farmacéuticas (Claudia y Fernanda en "¿Quién sos?")
  validar       la 📥 Bandeja de entrada de Omar (✅ Validar + novedades)
  precios       Gestión de Precios
  reportes      Reportes a Germán ROC (mandar un reporte)
  bandeja       la bandeja de Germán

"abre": qué sección queda abierta al entrar (trazabilidad, precios o bandeja; None = ninguna).
"primero": sección que va antes del Asistente (por defecto el Asistente va siempre primero).
"orden": en qué orden van las secciones en la pantalla (si no está, el de siempre). "ti" pone ahí
         "Reportar incidencia a Equipo TI" como botón grande (si no está, va chico al final).
"personas": los únicos dibujos que aparecen para elegir (si no está, todos). Puede ser una lista para toda la
            app, o una por sección: {"precios": [...], "reportes": [...], "trazabilidad": [...]}.
            Si en una sección queda una sola persona, ya queda elegida (no hay que tocar el dibujo).
"escaner": perfil mínimo (Edu, 17/12/2026): solo el lector de códigos, la lista, Imprimir todos y Limpiar.
"solo_bandeja": en Reportes a Germán ve directo la bandeja (sin "Hacer un reporte").
"yo": quién es el dueño del perfil: en todas las secciones ya queda elegido él (pedido de Edu, 4/12/2026).
"""

# Edu, 19/12/2026: en el link principal solo entran Omar y Germán ROC; los demás usan sus links propios.
PERFILES_LINK_PRINCIPAL = ("Omar", "Germán")

MOSTRADOR = ["asistente", "trazabilidad", "precios", "reportes"]
TODO = MOSTRADOR + ["registros", "validar", "bandeja"]
ORDEN_DE_SIEMPRE = ["asistente", "trazabilidad", "precios", "reportes"]
VENTAS = ["Silvia", "Yessi", "Heber"]  # Omar entra con su propio perfil (Edu, 4/12/2026)
FARMACEUTICAS = ["Claudia", "Fernanda"]
PERFUMERIA_Y_CAJA = ["Johana", "Flor", "Daiana", "Sol", "Blanca", "Sabri", "Majo"]

PERFILES = {
    # Pedido de Edu (4/12/2026): los chicos de mostrador no ven lo de las farmacéuticas, y en cada opción
    # solo aparecen sus dibujos. El resto queda como siempre.
    # 4/12/2026 (más tarde): apenas entran, Trazabilidad abierta; después Asistente, Reportes y Precios.
    # Edu, 26/12/2026: link ?mostrador-web (Anita, Cecilia, Agustín y Nicolás): como Mostrador pero SIN Trazabilidad
    # (es solo de las farmacéuticas). Entran por el avatar; Asistente, Reportes a Germán y Equipo TI.
    "Mostrador Web": {"clave": "clave_mostrador_web", "ve": ["asistente", "reportes"], "abre": None,
                      "orden": ["asistente", "reportes", "ti"], "personas": ["Anita", "Cecilia", "Agustín", "Nicolás", "Juan Ca.", "Juan Cr.", "Ignacio G.", "Yasmin E."]},
    # Edu, 26/12/2026: link ?caja (Blanca, Sabri y Majo): mismas opciones que Mostrador Web.
    # Edu (26/12/2026): Caja ve además Precios (Gestión de Precios).
    "Caja": {"clave": "clave_caja", "ve": ["asistente", "precios", "reportes"], "abre": None,
             "orden": ["asistente", "precios", "reportes", "ti"], "personas": ["Blanca", "Sabri", "Majo"]},
    "Mostrador": {"clave": "clave_app", "ve": ["asistente", "trazabilidad", "reportes"], "abre": "trazabilidad",
                  # 17/12/2026 (Edu): al entrar con su nombre, lo primero es Trazabilidad (sacar o cargar la foto);
                  # después el Asistente, el reporte a Germán y contactar a Equipo TI. Sin Precios.
                  "primero": "trazabilidad", "orden": ["trazabilidad", "asistente", "reportes", "ti"],
                  "personas": VENTAS},
    # Pedido de Edu (4/12/2026): solo aparecen ellas dos. 17/12/2026: igual que Mostrador (Trazabilidad primero,
    # después Asistente, Reportes a Germán y Equipo TI) y sin Precios.
    "Farmacéuticas": {"clave": "clave_farmaceuticas", "ve": ["asistente", "trazabilidad", "reportes", "registros"],
                      "abre": "trazabilidad", "primero": "trazabilidad",
                      "orden": ["trazabilidad", "asistente", "reportes", "ti"],
                      "personas": FARMACEUTICAS},
    # Pedido de Edu (4/12/2026): primero su bandeja, después Precios (ya como Germán, sin elegir dibujo) y
    # tercero el Asistente. No se le pide ninguna otra clave.
    "Germán": {"clave": "clave_german", "yo": "Germán", "ve": ["bandeja", "precios", "asistente"], "abre": "bandeja",
               "primero": "reportes",  # 17/12 (Edu): primero los reportes que le llegan, después Asistente y Precios
               "orden": ["reportes", "tablero", "organigrama", "asistente", "precios", "perfil"],  # 27/12: Experiencia de clientes a mano, es lo que más mira "solo_bandeja": True,
               # Entra como Germán en todo, sin elegir dibujo (Edu, 4/12/2026).
               "personas": {"precios": ["Germán"]}},  # en Reportes ve directo su bandeja
    # Pedido de Edu (4/12/2026): Omar ve todo y no se le pide ninguna otra clave.
    # Y entra como Omar en todas las secciones, sin elegir dibujo (Edu, 4/12/2026).
    # Igual puede elegir a otra persona con 👥 (por ejemplo, para ver lo de las farmacéuticas).
    # 11/12/2026: menú reordenado: Asistente, Gestión de Precios, Bandeja de entrada (Validar + novedades),
    # Reportes a Germán y, al final, Control de trazabilidad.
    "Omar": {"clave": "clave_omar", "ve": TODO, "abre": None, "yo": "Omar",
             "orden": ["asistente", "precios", "entrada", "tablero", "organigrama", "marcaje", "perfil", "reportes", "trazabilidad"]},
    # Pedido de Edu (4/12/2026): perfumeras, caja, repo y mantenimiento. Primero Precios (solo Perfumería y Caja),
    # después el Asistente y después Reportes a Germán (todos menos Omar, farmacéuticas y mostrador).
    # 17/12/2026 (Edu): Gastón y Analía entran con su nombre; menú: Asistente, Reportes a Germán y Equipo TI. Sin Precios.
    "Repo y Mantenimiento": {"clave": "clave_repo_mant", "ve": ["asistente", "reportes"], "abre": None,
                             "orden": ["asistente", "reportes", "ti"], "personas": ["Gastón", "Analía", "Germán F."]},
    "Perfu, Caja, Repo y Mantenimiento": {"clave": "clave_precios", "ve": ["precios", "asistente", "reportes"],
                                 "abre": "precios", "orden": ["precios", "asistente", "reportes", "trazabilidad"],
                                 "primero": "precios",  # Edu, 14/12/2026: lo primero es el escáner de Precios
                                 "personas": {"precios": PERFUMERIA_Y_CAJA,  # solo ellas (Edu, 4/12)
                                              "reportes": PERFUMERIA_Y_CAJA + ["Gastón", "Analía"]}},
    # Pedido de Edu (17/12/2026): un perfil aparte, mínimo: solo el lector de códigos de barras; cada producto
    # escaneado se suma a la lista, con Imprimir todos y Limpiar. Nada más. La contraseña ("precios") se carga en
    # Streamlit Secrets como clave_lista_precios.
    "Escáner de Precios": {"clave": "clave_lista_precios", "ve": ["precios", "asistente"], "abre": None,
                           "orden": ["precios", "asistente", "reportes", "trazabilidad"], "primero": "precios",
                           "escaner": True},
}

# Perfil "Equipo Mitre" (Edu, 18/12/2026): lo toma solo el link ?consulta-precios (sin contraseña). Solo ve el
# Asistente (al final de la página, debajo del escáner). No está en PERFILES: no tiene clave ni ficha.
EQUIPO = "Equipo Mitre"
_TODOS = {**PERFILES, EQUIPO: {"clave": "", "ve": ["asistente"], "abre": None, "orden": ["asistente", "reportes"]}}

# Lo que ya queda desbloqueado al entrar con el perfil (así adentro no se vuelve a pedir otra clave).
_LLAVES = {"registros": "farmaceutica_ok", "bandeja": "german_ok", "validar": "validar_ok"}


def claves_cargadas(secretos: dict) -> dict:
    """{perfil: contraseña} de los perfiles que tienen su contraseña en Secrets."""
    return {nombre: str(secretos.get(p["clave"], "") or "").strip() for nombre, p in PERFILES.items()
            if str(secretos.get(p["clave"], "") or "").strip()}


def buscar(escrita: str, secretos: dict) -> str | None:
    """El perfil de la contraseña escrita (o None). Compara sin dar pistas por el tiempo que tarda."""
    import hmac

    escrita = (escrita or "").strip()
    if not escrita:
        return None
    for nombre, clave in claves_cargadas(secretos).items():
        if hmac.compare_digest(escrita.encode(), clave.encode()):
            return nombre
    return None


# Entrar con el nombre (pedido de Edu, 17/12/2026): la contraseña de cada persona es su nombre, todo en minúscula
# (sin tildes ni espacios). Vale el apodo que eligió Edu para cada una. Si algún día hay dos con el mismo
# nombre, se suma la inicial del apellido ("omar j", "omar g") y, si también coincide, una letra más ("omar go").
# Cada entrada: contraseña -> (perfil, dibujo/persona de la app).
ENTRADAS = {
    "silvia": ("Mostrador", "Silvia"), "yesi": ("Mostrador", "Yessi"), "heber": ("Mostrador", "Heber"),
    "anita": ("Mostrador Web", "Anita"), "cecilia": ("Mostrador Web", "Cecilia"),
    "agustin": ("Mostrador Web", "Agustín"), "nicolas": ("Mostrador Web", "Nicolás"),
    "juanca": ("Mostrador Web", "Juan Ca."), "juancr": ("Mostrador Web", "Juan Cr."),
    "ignacio": ("Mostrador Web", "Ignacio G."), "yasmin": ("Mostrador Web", "Yasmin E."),
    "clau": ("Farmacéuticas", "Claudia"), "fer": ("Farmacéuticas", "Fernanda"),
    "roc": ("Germán", "Germán"), "omar": ("Omar", "Omar"),
    "joha": ("Perfu, Caja, Repo y Mantenimiento", "Johana"), "flor": ("Perfu, Caja, Repo y Mantenimiento", "Flor"), "dai": ("Perfu, Caja, Repo y Mantenimiento", "Daiana"),
    "sol": ("Perfu, Caja, Repo y Mantenimiento", "Sol"), "blanca": ("Perfu, Caja, Repo y Mantenimiento", "Blanca"), "sabri": ("Perfu, Caja, Repo y Mantenimiento", "Sabri"),
    "majo": ("Perfu, Caja, Repo y Mantenimiento", "Majo"), "gasti": ("Repo y Mantenimiento", "Gastón"), "ana": ("Repo y Mantenimiento", "Analía"), "franca": ("Repo y Mantenimiento", "Germán F."),
}


def _limpiar(texto: str | None) -> str:
    """Minúscula, sin tildes, sin espacios ni signos: "  Gastón " y "gaston" valen lo mismo."""
    import re
    import unicodedata

    sin = "".join(c for c in unicodedata.normalize("NFD", str(texto or "")) if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]", "", sin.lower())


# Nombre de pila de cada una, además del apodo (Edu, 18/12/2026: "solo el nombre", sin apellido). No importan
# mayúsculas, tildes ni espacios. Germán entra solo con "roc" (el "german" no vale, pedido de Edu).
_COMPLETOS = {
    "fer": ("Fernanda Caro", True), "clau": ("Claudia Spinatto", True), "silvia": ("Silvia Beltrán", True),
    "yesi": ("Yesica Guzmán", True), "joha": ("Johana Gallo", True), "flor": ("Florencia Stancampiano", True),
    "dai": ("Daiana Garnica", True), "sol": ("Solana Orellana", True), "blanca": ("Blanca Rueda", True),
    "sabri": ("Sabrina Sayago", True), "majo": ("María José Sardaña", True), "gasti": ("Gastón Colucci", True),
    "ana": ("Analía Vásquez", True), "heber": ("Heber Bautista", True), "omar": ("Omar Giménez", True), "roc": ("Germán Francavilla", False),
}


def _agregar_nombres() -> None:
    for apodo, (completo, con_pila) in _COMPLETOS.items():
        destino = ENTRADAS[apodo]
        pila = completo.split()[0]
        claves = set()  # Edu (18/12/2026): "solo el nombre", sin apellido
        if con_pila:
            claves.add(pila)
            if apodo == "majo":
                claves |= {"María José", "Mariajose", "M. José"}
        for c in claves:
            ENTRADAS.setdefault(_limpiar(c), destino)


_agregar_nombres_hecho = False


def buscar_nombre(escrita: str | None) -> tuple[str, str] | None:
    """(perfil, persona) de quien escribió su nombre como contraseña, o None."""
    global _agregar_nombres_hecho
    if not _agregar_nombres_hecho:
        _agregar_nombres_hecho = True
        _agregar_nombres()
    return ENTRADAS.get(_limpiar(escrita))


HORAS_RECORDAR = 12  # cuánto recuerda la compu el perfil (Edu, 12/12/2026: se cerraba solo al dejarla un rato)


def _firma(clave: str, nombre: str, vence: int) -> str:
    import hashlib
    import hmac

    return hmac.new(clave.encode(), f"{nombre}|{vence}".encode(), hashlib.sha256).hexdigest()[:32]


DIAS_RECORDAR_CELU = 90  # "Recordarme en este celular" (Edu, 26/12/2026): dura hasta Salir o 90 días
DIAS_ENLACE = 30  # el link personal para el celular dura más (Edu, 14/12/2026: las cookies no llegan en su celu)


def _clave_firma(perfil: str, secretos: dict) -> str:
    """Con qué se firma la ficha. Si el perfil tiene contraseña en Secrets, esa; si se entra con el nombre (sin
    contraseña por perfil), se firma con un dato privado de Secrets (la cuenta de Google o cualquier clave)."""
    propia = claves_cargadas(secretos).get(perfil)
    if propia:
        return propia
    cuenta = secretos.get("cuenta_google")
    try:
        privada = str(cuenta.get("private_key", "") if hasattr(cuenta, "get") else cuenta or "")
    except Exception:
        privada = ""
    resto = "|".join(v for v in claves_cargadas(secretos).values())
    return (privada or resto)[:512]


def hacer_ficha(nombre: str, secretos: dict, ahora: float | None = None, horas: int | None = None) -> str:
    """Ficha para recordar el perfil en esa compu: perfil|vence|firma. Firmada con la contraseña del perfil."""
    import time

    clave = _clave_firma(nombre.split("~")[0], secretos)
    vence = int((ahora or time.time()) + (horas or HORAS_RECORDAR) * 3600)
    return f"{vence}.{_firma(clave, nombre, vence)}.{nombre}" if clave else ""


def leer_ficha(ficha: str | None, secretos: dict, ahora: float | None = None) -> str | None:
    """El perfil de una ficha vigente y bien firmada (o None). Si se cambia la contraseña, la ficha deja de valer."""
    import hmac
    import time

    try:
        vence_txt, firma, nombre = str(ficha or "").split(".", 2)
        vence = int(vence_txt)
    except ValueError:
        return None
    perfil, _, persona = nombre.partition("~")
    clave = _clave_firma(perfil, secretos)
    if perfil not in PERFILES or not clave or vence < (ahora or time.time()):
        return None
    if not hmac.compare_digest(firma, _firma(clave, nombre, vence)):
        return None
    return perfil


def persona_de_ficha(ficha: str | None) -> str | None:
    """La persona que quedó en una ficha ya validada con leer_ficha (entró con su nombre)."""
    try:
        return str(ficha).split(".", 2)[2].partition("~")[2] or None
    except IndexError:
        return None


def al_entrar(nombre: str, persona: str | None = None) -> dict:
    """Lo que se guarda en la sesión al entrar con ese perfil (y, si entró con su nombre, quién es)."""
    p = PERFILES[nombre]
    estado = {"entro": True, "perfil": nombre, "precios_ok": True}
    if persona:
        estado.update(persona_activa=persona, entro_con_nombre=True)
    estado.update({llave: True for que, llave in _LLAVES.items() if que in p["ve"]})
    abre = p.get("abre")
    if abre == "trazabilidad":
        estado["modo_trazabilidad"] = True
    elif abre == "precios":
        estado["modo_precios"] = True
    elif abre == "bandeja":
        estado.update(modo_german=True, abrir_bandeja=True)
    return estado


# Un ícono por perfil para "Entraste como" (pedido de Edu, 4/12/2026).
# Íconos de un solo dibujo: 🧑‍💻 en algunas PCs salía como dos dibujos encimados (4/12/2026).
ICONOS = {"Mostrador": "💊", "Mostrador Web": "💊", "Caja": "💵", "Farmacéuticas": "⚕️", "Germán": "👔", "Omar": "💻",
          "Perfu, Caja, Repo y Mantenimiento": "🌸", "Repo y Mantenimiento": "📦", "Escáner de Precios": "📟"}


def icono(nombre: str | None) -> str:
    return ICONOS.get(nombre or "", "👤")


def orden(nombre: str | None) -> list[str]:
    """En qué orden van las secciones para ese perfil. El Asistente va siempre primero (Edu, 7/12/2026:
    ahora trae informes y atajos a todos los botones)."""
    perfil = _TODOS.get(nombre or "") or {}
    lista = list(perfil.get("orden") or ORDEN_DE_SIEMPRE)
    if perfil.get("primero") == lista[0]:  # Perfu/Caja: Precios (con el escáner) antes que el Asistente
        return lista
    return ["asistente"] + [q for q in lista if q != "asistente"]


def personas(nombre: str | None, seccion: str = "") -> list[str] | None:
    """Los únicos nombres que se muestran para elegir en esa sección (None = todos)."""
    p = (_TODOS.get(nombre or "") or {}).get("personas")
    return p.get(seccion) if isinstance(p, dict) else p


def yo(nombre: str | None) -> str | None:
    """El dueño del perfil (Omar, Germán): ya queda elegido en todas las secciones."""
    return (_TODOS.get(nombre or "") or {}).get("yo")


def escaner(nombre: str | None) -> bool:
    """Si es el perfil mínimo de solo escáner + lista (Edu, 17/12/2026)."""
    return bool((_TODOS.get(nombre or "") or {}).get("escaner"))


def solo_bandeja(nombre: str | None) -> bool | None:
    """Si en Reportes ve directo la bandeja (None = sin perfil: como antes)."""
    return bool(_TODOS[nombre].get("solo_bandeja")) if nombre in _TODOS else None


def ve(nombre: str | None, que: str) -> bool:
    """Si el perfil con que entró ve esa parte. Sin perfil (la app no pide contraseña), ve todo como siempre."""
    if not nombre or nombre not in _TODOS:
        return True
    return que in _TODOS[nombre]["ve"]


def quienes(nombre: str | None) -> list[str]:
    """Las personas que se eligen en "¿Quién sos?" apenas se pone la contraseña (pedido de Edu, 7/12/2026).
    Vacío = el perfil es de una persona ("yo") o no tiene lista: no se pregunta."""
    p = _TODOS.get(nombre or "") or {}
    if p.get("yo"):
        return []
    gente = p.get("personas") or []
    if isinstance(gente, dict):
        juntos: list[str] = []
        for lista in gente.values():
            juntos += [n for n in lista if n not in juntos]
        gente = juntos
    return list(gente)


def ve_seccion_la_persona(nombre: str | None, seccion: str, persona: str | None) -> bool:
    """Si la persona elegida al entrar puede usar esa sección: en Perfu, Gastón y Analía no ven Precios
    (Edu, 4/12/2026: Precios solo para Perfumería y Caja)."""
    if not persona:
        return True
    lista = personas(nombre, seccion)
    return not lista or persona in lista
