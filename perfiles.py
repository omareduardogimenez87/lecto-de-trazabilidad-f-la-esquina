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

MOSTRADOR = ["asistente", "trazabilidad", "precios", "reportes"]
TODO = MOSTRADOR + ["registros", "validar", "bandeja"]
ORDEN_DE_SIEMPRE = ["asistente", "trazabilidad", "precios", "reportes"]
VENTAS = ["Silvia", "Yessi", "Maxi"]  # Omar entra con su propio perfil (Edu, 4/12/2026)
FARMACEUTICAS = ["Claudia", "Fernanda"]
PERFUMERIA_Y_CAJA = ["Johana", "Flor", "Daiana", "Sol", "Blanca", "Sabri", "Majo"]

PERFILES = {
    # Pedido de Edu (4/12/2026): los chicos de mostrador no ven lo de las farmacéuticas, y en cada opción
    # solo aparecen sus dibujos. El resto queda como siempre.
    # 4/12/2026 (más tarde): apenas entran, Trazabilidad abierta; después Asistente, Reportes y Precios.
    "Mostrador": {"clave": "clave_app", "ve": MOSTRADOR, "abre": "trazabilidad",
                  "orden": ["asistente", "trazabilidad", "reportes", "precios"],
                  "personas": VENTAS},
    # Pedido de Edu (4/12/2026): las dos entran con la misma contraseña y adentro no se les pide otra.
    # Orden: Trazabilidad, Asistente, Reportes a Germán y al final Precios. Solo aparecen ellas dos.
    "Farmacéuticas": {"clave": "clave_farmaceuticas", "ve": MOSTRADOR + ["registros"], "abre": "trazabilidad",
                      # 4/12 (Edu): debajo de Reportes a Germán, Equipo TI grande ("ti") y al final Precios.
                      "orden": ["asistente", "trazabilidad", "reportes", "ti", "precios"],
                      "personas": FARMACEUTICAS},
    # Pedido de Edu (4/12/2026): primero su bandeja, después Precios (ya como Germán, sin elegir dibujo) y
    # tercero el Asistente. No se le pide ninguna otra clave.
    "Germán": {"clave": "clave_german", "yo": "Germán", "ve": ["bandeja", "precios", "asistente"], "abre": "bandeja",
               "orden": ["asistente", "reportes", "precios", "trazabilidad"], "solo_bandeja": True,
               # Entra como Germán en todo, sin elegir dibujo (Edu, 4/12/2026).
               "personas": {"precios": ["Germán"]}},  # en Reportes ve directo su bandeja
    # Pedido de Edu (4/12/2026): Omar ve todo y no se le pide ninguna otra clave.
    # Y entra como Omar en todas las secciones, sin elegir dibujo (Edu, 4/12/2026).
    # Igual puede elegir a otra persona con 👥 (por ejemplo, para ver lo de las farmacéuticas).
    # 11/12/2026: menú reordenado: Asistente, Gestión de Precios, Bandeja de entrada (Validar + novedades),
    # Reportes a Germán y, al final, Control de trazabilidad.
    "Omar": {"clave": "clave_omar", "ve": TODO, "abre": None, "yo": "Omar",
             "orden": ["asistente", "precios", "entrada", "reportes", "trazabilidad"]},
    # Pedido de Edu (4/12/2026): perfumeras, caja, repo y mantenimiento. Primero Precios (solo Perfumería y Caja),
    # después el Asistente y después Reportes a Germán (todos menos Omar, farmacéuticas y mostrador).
    "Perfu, Caja, Repo y Mantenimiento": {"clave": "clave_precios", "ve": ["precios", "asistente", "reportes"],
                                 "abre": "precios", "orden": ["precios", "asistente", "reportes", "trazabilidad"],
                                 "primero": "precios",  # Edu, 14/12/2026: lo primero es el escáner de Precios
                                 "personas": {"precios": PERFUMERIA_Y_CAJA,  # solo ellas (Edu, 4/12)
                                              "reportes": PERFUMERIA_Y_CAJA + ["Gastón", "Analía"]}},
    # Pedido de Edu (17/12/2026): un perfil aparte, mínimo: solo el lector de códigos de barras; cada producto
    # escaneado se suma a la lista, con Imprimir todos y Limpiar. Nada más. La contraseña ("precios") se carga en
    # Streamlit Secrets como clave_lista_precios.
    "Escáner de Precios": {"clave": "clave_lista_precios", "ve": ["precios"], "abre": "precios",
                           "orden": ["precios", "asistente", "reportes", "trazabilidad"], "primero": "precios",
                           "escaner": True},
}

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


HORAS_RECORDAR = 12  # cuánto recuerda la compu el perfil (Edu, 12/12/2026: se cerraba solo al dejarla un rato)


def _firma(clave: str, nombre: str, vence: int) -> str:
    import hashlib
    import hmac

    return hmac.new(clave.encode(), f"{nombre}|{vence}".encode(), hashlib.sha256).hexdigest()[:32]


DIAS_ENLACE = 30  # el link personal para el celular dura más (Edu, 14/12/2026: las cookies no llegan en su celu)


def hacer_ficha(nombre: str, secretos: dict, ahora: float | None = None, horas: int | None = None) -> str:
    """Ficha para recordar el perfil en esa compu: perfil|vence|firma. Firmada con la contraseña del perfil."""
    import time

    clave = claves_cargadas(secretos).get(nombre, "")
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
    clave = claves_cargadas(secretos).get(nombre)
    if not clave or vence < (ahora or time.time()):
        return None
    return nombre if hmac.compare_digest(firma, _firma(clave, nombre, vence)) else None


def al_entrar(nombre: str) -> dict:
    """Lo que se guarda en la sesión al entrar con ese perfil."""
    p = PERFILES[nombre]
    estado = {"entro": True, "perfil": nombre, "precios_ok": True}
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
ICONOS = {"Mostrador": "💊", "Farmacéuticas": "⚕️", "Germán": "👔", "Omar": "💻",
          "Perfu, Caja, Repo y Mantenimiento": "🌸", "Escáner de Precios": "📟"}


def icono(nombre: str | None) -> str:
    return ICONOS.get(nombre or "", "👤")


def orden(nombre: str | None) -> list[str]:
    """En qué orden van las secciones para ese perfil. El Asistente va siempre primero (Edu, 7/12/2026:
    ahora trae informes y atajos a todos los botones)."""
    perfil = PERFILES.get(nombre or "") or {}
    lista = list(perfil.get("orden") or ORDEN_DE_SIEMPRE)
    if perfil.get("primero") == lista[0]:  # Perfu/Caja: Precios (con el escáner) antes que el Asistente
        return lista
    return ["asistente"] + [q for q in lista if q != "asistente"]


def personas(nombre: str | None, seccion: str = "") -> list[str] | None:
    """Los únicos nombres que se muestran para elegir en esa sección (None = todos)."""
    p = (PERFILES.get(nombre or "") or {}).get("personas")
    return p.get(seccion) if isinstance(p, dict) else p


def yo(nombre: str | None) -> str | None:
    """El dueño del perfil (Omar, Germán): ya queda elegido en todas las secciones."""
    return (PERFILES.get(nombre or "") or {}).get("yo")


def escaner(nombre: str | None) -> bool:
    """Si es el perfil mínimo de solo escáner + lista (Edu, 17/12/2026)."""
    return bool((PERFILES.get(nombre or "") or {}).get("escaner"))


def solo_bandeja(nombre: str | None) -> bool | None:
    """Si en Reportes ve directo la bandeja (None = sin perfil: como antes)."""
    return bool(PERFILES[nombre].get("solo_bandeja")) if nombre in PERFILES else None


def ve(nombre: str | None, que: str) -> bool:
    """Si el perfil con que entró ve esa parte. Sin perfil (la app no pide contraseña), ve todo como siempre."""
    if not nombre or nombre not in PERFILES:
        return True
    return que in PERFILES[nombre]["ve"]


def quienes(nombre: str | None) -> list[str]:
    """Las personas que se eligen en "¿Quién sos?" apenas se pone la contraseña (pedido de Edu, 7/12/2026).
    Vacío = el perfil es de una persona ("yo") o no tiene lista: no se pregunta."""
    p = PERFILES.get(nombre or "") or {}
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
