"""Dictado de corrido (Edu, 27/12/2026): una frase dicha (o escrita) en cualquier orden se separa, por reglas y sin IA, en los
campos de un reporte de faltante / sobrante / reposición. Pieza compartida: la usa el chat con Germán y puede usarla el
formulario. No inventa nada: lo que no se entendió queda vacío o como duda, y lo que no entra en un campo va a observaciones.

    r = entender("Faltante. El ID es 41495, en Zafiro figuran 7 y en físico tengo 3.")
    r["items"][0]  -> {"nombre": "BAYASPIRINA comp.x 30", "id": "0000041495", "codigo": "7793640000747", "zafiro": "7",
                       "fisico": "3", "faltan": 4, ...}
    corregir(r, "No, el físico es 5.")  -> cambia solo ese dato y recalcula (faltan 2)

Los datos de cada artículo: nombre, id, codigo, zafiro (stock actual en Zafiro), fisico (stock físico), faltan (la cuenta),
pedir (cantidad a reponer), presentacion (el "por 10"), donde (dónde buscó), ingreso (último ingreso), estado (ok / elegir /
no_encontrado / sin_nombre), candidatos, conflicto, propuestos, dudas.
"""

import re
import unicodedata

TIPOS = {"faltante": "🚫 Faltante", "sobrante": "🚫 Faltante", "reposicion": "📦 Pedido de reposición"}  # faltante y sobrante comparten tipo

_UNIDADES = {"cero": 0, "uno": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7, "ocho": 8, "nueve": 9,
             "diez": 10, "once": 11, "doce": 12, "trece": 13, "catorce": 14, "quince": 15, "dieciseis": 16, "diecisiete": 17,
             "dieciocho": 18, "diecinueve": 19, "veinte": 20, "veintiuno": 21, "veintidos": 22, "veintitres": 23,
             "veinticuatro": 24, "veinticinco": 25, "veintiseis": 26, "veintisiete": 27, "veintiocho": 28, "veintinueve": 29}
_DECENAS = {"treinta": 30, "cuarenta": 40, "cincuenta": 50, "sesenta": 60, "setenta": 70, "ochenta": 80, "noventa": 90}
_MESES = {"enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6, "julio": 7, "agosto": 8, "septiembre": 9,
          "setiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12}
_LUGARES = (("salon", "salón"), ("deposito", "depósito"), ("mostrador", "mostrador"), ("gondola", "góndola"), ("vidriera", "vidriera"),
            ("perfumeria", "perfumería"), ("caja", "caja"), ("heladera", "heladera"), ("repo", "reposición"), ("farmacia", "farmacia"))
_SALUDOS = {"escucha", "escuchame", "hola", "buenas", "buen", "dia", "tardes", "german", "tenemos", "un", "una", "te", "aviso",
            "quiero", "reportar", "reporto", "decirte", "decime", "mira", "che", "ok", "dale", "bueno", "ah", "no", "para", "pera", "mmm", "eh"}
_RELLENO = {"de", "del", "el", "la", "los", "las", "es", "son", "que", "y", "e", "en", "me", "mi", "le", "lo", "por", "con", "al", "se",
            "anos", "ano", "comprimidos", "comprimido", "comp", "capsulas", "capsula", "caps", "tabletas", "unidades", "unidad", "u",
            "tengo", "hay", "figuran", "figura", "dice", "marca", "tiene", "tenemos", "ya", "falta", "faltan", "faltante", "faltantes",
            "sobra", "sobran", "sobrante", "sobrantes", "articulo", "producto", "es", "seria", "para", "reponer", "reposicion"}


def sin_acentos(t: str) -> str:
    """Minúsculas y sin acentos, del MISMO largo que el texto (para poder recortar el original con las mismas posiciones)."""
    return "".join(unicodedata.normalize("NFD", c)[0] for c in t.lower())


_CIENTOS = {"cien": 100, "ciento": 100, "doscientos": 200, "trescientos": 300, "cuatrocientos": 400, "quinientos": 500,
            "seiscientos": 600, "setecientos": 700, "ochocientos": 800, "novecientos": 900}


def _valor_palabras(p: list[str]) -> str:
    """Una tanda de palabras de número -> cifras. Solo dígitos sueltos ('cuatro uno cuatro') se pegan: 414; si no, se suma ('cuarenta y uno mil')."""
    if len(p) >= 2 and all(w in _UNIDADES and _UNIDADES[w] <= 9 for w in p):
        return "".join(str(_UNIDADES[w]) for w in p)
    total = actual = 0
    for w in p:
        if w == "mil":
            total += (actual or 1) * 1000
            actual = 0
        elif w in _UNIDADES:
            actual += _UNIDADES[w]
        elif w in _DECENAS:
            actual += _DECENAS[w]
        elif w in _CIENTOS:
            actual += _CIENTOS[w]
    return str(total + actual)


def palabras_a_cifras(texto: str) -> str:
    """'dos Actron' -> '2 Actron'; 'treinta y cinco' -> '35'; 'cuarenta y uno mil cuatrocientos noventa y cinco' -> '41495'."""
    nums = "|".join(sorted([*_UNIDADES, *_DECENAS, *_CIENTOS, "mil"], key=len, reverse=True))
    patron = rf"\b(?:{nums})(?:(?:\s+y)?\s+(?:{nums}))*\b"

    def _cambiar(m: re.Match) -> str:
        p = sin_acentos(m.group(0)).split()
        grupos, actual = [], []
        for k, w in enumerate(p):
            if w == "y":
                if actual and actual[-1] in _DECENAS and k + 1 < len(p) and p[k + 1] in _UNIDADES and 1 <= _UNIDADES[p[k + 1]] <= 9:
                    continue  # "treinta y cinco": la y une decena con unidad
                grupos.append(actual)
                actual = []
                grupos.append(["y"])
                continue
            actual.append(w)
        grupos.append(actual)
        return " ".join("y" if g == ["y"] else _valor_palabras(g) for g in grupos if g)
    return _preservar(texto, patron, _cambiar)


def _preservar(texto: str, patron: str, f) -> str:
    """Aplica el cambio sobre el texto original (con acentos), buscando sobre la versión sin acentos."""
    base = sin_acentos(texto)
    salida, pos = [], 0
    for m in re.finditer(patron, base, flags=re.I):
        salida.append(texto[pos:m.start()])
        salida.append(f(m))
        pos = m.end()
    salida.append(texto[pos:])
    return "".join(salida)


def _cifras(t: str) -> str:
    return re.sub(r"\D", "", t)


def _numero(m: re.Match | None, grupo: int = 1) -> str | None:
    return str(int(m.group(grupo))) if m else None


def _tipo_de(u: str) -> str | None:
    hallados = [(m.start(), t) for t, p in (("faltante", r"\bfalt\w*|\bno hay\b|\bsin stock\b"), ("sobrante", r"\bsobr\w*|\bde mas\b"),
                                           ("reposicion", r"\brepon\w*|\breposicion\b|\bpedir\b|\bpedido\b")) for m in re.finditer(p, u)]
    return min(hallados)[1] if hallados else None


def parece(frase: str, paso: str = "tipo") -> bool:
    """¿Es una frase dictada de corrido (y no una respuesta suelta)? En el menú alcanza con decir qué es o dar un dato con su
    nombre; con el artículo ya pedido, hace falta un dato con nombre (ID, código, Zafiro, físico)."""
    t = (frase or "").strip()
    if not t or t.isdigit() or len(t.split()) < 2:
        return False
    u = sin_acentos(palabras_a_cifras(t))
    dato = bool(re.search(r"\b(?:id|codigo|zafiro|fisico)\b\D{0,25}\d", u) or re.search(r"\d\D{0,12}\b(?:en zafiro|fisic\w*)", u))
    return dato or (paso == "tipo" and _tipo_de(u) is not None and len(t.split()) >= 3)


# ------------------------------------------------------------------------------------------------- campos sueltos
def _campos(t: str) -> tuple[dict, str]:
    """Saca de la frase (ya con cifras) los datos con nombre. Devuelve (campos, lo que sobró sin usar)."""
    u = sin_acentos(t)
    gastado = [False] * len(t)
    c: dict = {}

    def usar(m: re.Match, g: int = 0) -> None:
        for i in range(m.start(g), m.end(g)):
            gastado[i] = True

    def buscar(campo, patron, g=1, f=_cifras):
        m = re.search(patron, u)
        if m and m.group(g):
            v = f(m.group(g))
            if v:
                c[campo] = v
                usar(m)
        return m

    buscar("id", r"\bid\b[\s:]*(?:es |numero |nro |n°)?[\s:]*(\d[\d ]*\d|\d)")
    buscar("codigo", r"\bcodigo(?: de barras?)?[\s:]*(?:es )?[\s:]*(\d[\d ]*\d|\d)")
    if not buscar("zafiro", r"\bzafiro\b[\s:]*(?:me |nos )?(?:figura\w*|dice|hay|tiene|marca|tengo|es|aparece\w*|muestra)?[\s:]*(\d+)", f=lambda x: str(int(x))):
        if not buscar("zafiro", r"(\d+)\s*(?:unidades |u )?(?:en|segun|de) zafiro", f=lambda x: str(int(x))):
            buscar("zafiro", r"\b(?:me|nos)\s+figura\w*\s+(\d+)", f=lambda x: str(int(x)))
    if not buscar("fisico", r"\bfisic\w*[\s:]*(?:tengo|hay|es|tiene|son|contado|conte|cuento)?[\s:]*(\d+)", f=lambda x: str(int(x))):
        buscar("fisico", r"(?:tengo|hay|conte|cuento)\s*(\d+)\s*(?:en\s*)?(?:fisic\w*|el estante|la gondola)", f=lambda x: str(int(x)))
    buscar("faltan_dicho", r"\b(?:me |nos )?falt(?:a|an)\s+(\d+)\b(?!\s*(?:comprimidos|capsulas|unidades)? ?\w* por)", f=lambda x: str(int(x)))
    m = re.search(r"\bpor\s+(\d+)\s*(?:comprimidos|comp|capsulas|caps|tabletas|unidades|u|ml|gr|g)?\b", u)
    if m:
        c["presentacion"] = str(int(m.group(1)))
        usar(m)
    m = re.search(r"\bultima fecha de ingreso\b[\w\s]{0,12}?(\d{1,2}) de (\w+)(?: de (este ano|\d{4}))?|\bingreso\b[\w\s]{0,20}?(\d{1,2}) de (\w+)(?: de (este ano|\d{4}))?", u)
    if m:
        dia, mes, anio = (m.group(1), m.group(2), m.group(3)) if m.group(1) else (m.group(4), m.group(5), m.group(6))
        if mes in _MESES:
            from lector import registro
            a = registro.ahora().year if not anio or "este" in anio else int(anio)
            c["ingreso"] = f"{int(dia)}/{_MESES[mes]}/{a}"
            usar(m)
    m = re.search(r"\b(?:busc\w+|revis\w+|mir\w+)\b[^.]*?\b(?:en|por)\b([^.]*)", u)
    if m:
        lugares = [bonito for crudo, bonito in _LUGARES if re.search(rf"\b{crudo}\b", m.group(1))]
        todos = re.search(r"todo el equipo|todos los sectores|entre todos|todo el mundo", u)
        if lugares:
            c["donde"] = ", ".join(lugares[:-1]) + (" y " if len(lugares) > 1 else "") + lugares[-1]
            usar(m)
    if re.search(r"todo el equipo|entre todos|todos lo (?:buscamos|buscaron)", u):
        c["equipo"] = True
        for mm in re.finditer(r"[^.,;]*todo el equipo[^.,;]*|[^.,;]*entre todos[^.,;]*", u):
            usar(mm)
    resto = "".join(ch if not gastado[i] else " " for i, ch in enumerate(t))
    return c, resto


def _tokens_nombre(resto: str) -> list[str]:
    """El nombre dictado: la primera frase con algo que parezca un producto, sin saludos ni palabras de relleno."""
    u = sin_acentos(resto)
    # "ah, no, para, es el más 50": la última corrección manda; lo negado ("no el más 50") se descarta si no se reafirma
    partes = re.split(r"\b(?:ah,? )?no,? (?:para|pera|espera)\b|\bperdon\b|\bmejor dicho\b", u)
    antes, despues = partes[0], " ".join(partes[1:])
    antes = re.sub(r"\bno\s+(?:es\s+)?(?:el|la|lo)?\s*([^,.;]*)", lambda m: "" if despues else m.group(0), antes)
    clausulas = [x.strip() for x in re.split(r"[.,;]", antes) if x.strip()]
    nombre: list[str] = []
    for cl in clausulas:
        cl = re.sub(r"\bmas\s+(\d+)", r"+\1", cl)
        pal = [p for p in cl.split() if p not in _SALUDOS and p not in _RELLENO]
        if not pal:
            continue
        if nombre and (re.search(r"\d", cl) or len(pal) > 2):  # lo que sigue con números o largo ya es otra cosa (otro intento / otro dato)
            break
        nombre += pal
        if len(nombre) >= 1 and not re.search(r"^\d+$", pal[-1]) and len(clausulas) > 1 and len(pal) > 2:
            break
    for extra in re.findall(r"\bmas\s+(\d+)", despues):  # "es el más 50" -> +50
        if f"+{extra}" not in nombre:
            nombre.append(f"+{extra}")
    return nombre


# ------------------------------------------------------------------------------------------------- búsqueda en Zafiro
def _con_zafiro(item: dict, buscar) -> None:
    """Completa nombre / ID / código con la lista de Zafiro. El ID o el código exactos mandan; el nombre solo verifica o busca."""
    from lector import zafiro
    nombre_dicho = (item.get("nombre_dicho") or "").strip()
    ficha = None
    for clave in ("id", "codigo"):
        if item.get(clave):
            ficha = zafiro.ficha(item[clave])
            if ficha:
                break
            if clave == "id":
                item.setdefault("dudas", []).append(f"El ID {item['id']} no está en la lista de Zafiro: lo dejo como lo dijiste.")
    if ficha:
        item.update(nombre=f"{ficha['producto']} {ficha['presentacion']}".strip(), codigo=ficha["ean"], id=zafiro.id_interno(ficha["ean"]),
                    estado="ok", candidatos=[])
        pal = [p for p in sin_acentos(nombre_dicho).split() if len(p) > 2 and p not in _RELLENO]
        if pal and not all(p in sin_acentos(item["nombre"]) for p in pal):
            item["conflicto_nombre"] = nombre_dicho
        return
    if not nombre_dicho:
        item["estado"] = "id_no_esta" if (item.get("id") or item.get("codigo")) else "sin_nombre"
        return
    hallados = buscar(nombre_dicho)
    pres = item.get("presentacion")
    if pres and hallados:
        iguales = [z for z in hallados if re.search(rf"x\s*{pres}\b", sin_acentos(f"{z['producto']} {z['presentacion']}"))]
        hallados = iguales or hallados
    if len(hallados) == 1:
        z = hallados[0]
        item.update(nombre=f"{z['producto']} {z['presentacion']}".strip(), codigo=z["ean"], id=zafiro.id_interno(z["ean"]),
                    estado="ok", candidatos=[])
    elif hallados:
        item.update(estado="elegir", candidatos=hallados[:5])
        item.setdefault("nombre", nombre_dicho)
    else:
        item.update(estado="no_encontrado", nombre=(nombre_dicho + (f" x{pres}" if pres else "")).upper(), candidatos=[])
        item.setdefault("dudas", []).append("No lo encontré en la lista de Zafiro: lo dejo como lo dijiste.")


def _cuenta(item: dict, tipo: str | None) -> str | None:
    """Zafiro menos físico: faltan o sobran. Devuelve el tipo que corresponde por la cuenta."""
    z, f = item.get("zafiro"), item.get("fisico")
    if z is None or f is None:
        return tipo
    dif = int(z) - int(f)
    item["faltan"] = max(dif, 0)
    item["sobran"] = max(-dif, 0)
    item.pop("conflicto", None)
    d = item.get("faltan_dicho")
    if d is not None and dif > 0 and int(d) != dif:
        item["conflicto"] = {"dicho": int(d), "cuenta": dif}
    if dif < 0:
        return "sobrante"
    if dif > 0 and tipo in (None, "sobrante"):
        return "faltante"
    return tipo


def _items_por_cantidad(t: str) -> list[dict]:
    """'2 Actron Mujer por 10 y 3 Bayaspirina por 30' -> dos artículos (solo sin datos de Zafiro / físico / ID)."""
    u = sin_acentos(t)
    if re.search(r"\b(?:zafiro|fisic\w*|id|codigo)\b", u):
        return []
    trozos = re.split(r"\s+y\s+(?=\d+\s+[a-z])|[,;]\s*(?=\d+\s+[a-z])", u)
    items = []
    for z in trozos:
        m = re.search(r"(?:^|\s)(\d+)\s+([a-z][a-z0-9 +]*?)(?:\s+por\s+(\d+)(?:\s+\w+)?)?\s*[.,;]?\s*$", z.strip())
        if m and m.group(2).split()[0] not in _RELLENO:
            items.append({"pedir": str(int(m.group(1))), "nombre_dicho": m.group(2).strip(), **({"presentacion": m.group(3)} if m.group(3) else {})})
    return items if len(items) >= 2 else []


def entender(frase: str, buscar=None) -> dict:
    """Una frase -> {"tipo", "items": [...], "observaciones": [...], "frase"}. `buscar(texto) -> lista de fichas de Zafiro`."""
    if buscar is None:
        from lector import zafiro
        buscar = lambda x: zafiro.buscar(x, maximo=8)  # noqa: E731
    t = palabras_a_cifras((frase or "").strip())
    u = sin_acentos(t)
    r: dict = {"frase": frase, "tipo": _tipo_de(u), "items": [], "observaciones": []}
    varios = _items_por_cantidad(t) if r["tipo"] else []
    if varios:
        r["items"] = varios
    else:
        campos, resto = _campos(t)
        item = {k: v for k, v in campos.items() if k not in ("equipo",)}
        nombre = _tokens_nombre(resto)
        if nombre and not (item.get("id") or item.get("codigo")):  # con el ID o el código exactos el nombre no hace falta
            item["nombre_dicho"] = " ".join(nombre)
        if campos.get("equipo"):
            item["equipo"] = True
        r["items"] = [item]
        # lo que no entró en ningún campo (y no es saludo ni el nombre) va a observaciones, con sus palabras
        usados = set(nombre)
        for cl in re.split(r"[.;]|,\s", resto):
            pal = [p for p in sin_sin(cl).split() if p not in _SALUDOS and p not in _RELLENO and p not in usados]
            u_cl = sin_acentos(cl)
            if (len(cl.split()) >= 4 and len(pal) >= 2 and not re.search(r"\bfalt\w*|\bsobr\w*|\brepon\w*|\d|todo el equipo|\bmas\b", u_cl)
                    and not re.search(r"\bno\s+(?:el|la|es)\b|\bpara\b", u_cl)):
                r["observaciones"].append(cl.strip(" ,"))
    if r["observaciones"] and r["items"]:
        r["items"][0]["observaciones"] = list(r["observaciones"])
    for item in r["items"]:
        _con_zafiro(item, buscar)
        item["tipo_cuenta"] = None
        if item.get("zafiro") is not None and item.get("fisico") is None and re.search(r"no lo (?:venimos |hemos )?encontr|no (?:aparece|esta|lo vemos)|no lo tenemos", u):
            item["fisico"], item["propuestos"] = "0", ["fisico"]  # "no lo venimos encontrando": se propone 0 y se pide confirmar
        r["tipo"] = _cuenta(item, r["tipo"])
    if r["tipo"] is None and r["items"] and r["items"][0].get("fisico") is not None:
        r["tipo"] = "faltante"
    return r


def sin_sin(t: str) -> str:
    return sin_acentos(t)


def corregir(r: dict, frase: str, buscar=None) -> dict:
    """Una corrección dicha sobre lo ya entendido ('no, el físico es 5'): cambia solo los datos nombrados y recalcula."""
    if buscar is None:
        from lector import zafiro
        buscar = lambda x: zafiro.buscar(x, maximo=8)  # noqa: E731
    t = palabras_a_cifras(re.sub(r"^\s*(?:no|ah|perdon|mejor dicho)[\s,.]*", "", frase.strip(), flags=re.I))
    campos, resto = _campos(t)
    item = r["items"][-1] if r["items"] else {}
    nuevo = _tipo_de(sin_acentos(t))
    if nuevo:
        r["tipo"] = nuevo
    cambio_busqueda = False
    for k, v in campos.items():
        if k == "equipo":
            item["equipo"] = True
        elif k in ("id", "codigo") and v != item.get(k):
            item[k] = v
            cambio_busqueda = True
        else:
            item[k] = v
    if "fisico" in campos:
        item.pop("propuestos", None)
    nombre = _tokens_nombre(resto)
    if nombre and not any(k in campos for k in ("id", "codigo")) and re.search(r"[a-z]{3,}", " ".join(nombre)):
        item["nombre_dicho"] = " ".join(nombre)
        cambio_busqueda = True
    if cambio_busqueda:
        for k in ("candidatos", "conflicto_nombre", "dudas", "estado"):
            item.pop(k, None)
        _con_zafiro(item, buscar)
    r["tipo"] = _cuenta(item, r["tipo"])
    return r


def a_producto(item: dict, tipo: str | None) -> dict:
    """El artículo en la forma del reporte (los mismos campos que el formulario): nombre, id, codigo, cantidad (stock en Zafiro),
    no_encontrado y otros (físico, sobrante, a reponer, dónde buscó, último ingreso, observaciones)."""
    otros = []
    if item.get("fisico") is not None:
        otros.append(f"Stock físico {item['fisico']}")
    if item.get("sobran"):
        otros.append(f"Sobrante {item['sobran']}")
    if item.get("pedir"):
        otros.append(f"Reponer {item['pedir']}")
    if item.get("donde"):
        otros.append(f"Dónde busqué: {item['donde']}")
    elif item.get("equipo"):
        otros.append("Lo buscó todo el equipo")
    if item.get("ingreso"):
        otros.append(f"Último ingreso: {item['ingreso']}")
    otros += item.get("observaciones", [])
    prod = {"nombre": item.get("nombre") or item.get("nombre_dicho") or ""}
    for campo, valor in (("id", item.get("id")), ("codigo", item.get("codigo")), ("cantidad", item.get("zafiro")),
                         ("no_encontrado", str(item["faltan"]) if item.get("faltan") else (item.get("faltan_dicho") if item.get("pedir") is None and item.get("zafiro") is None else None)),
                         ("otros", " · ".join(otros))):
        if valor not in (None, ""):
            prod[campo] = str(valor)
    return prod


def poner(r: dict, i: int, campo: str, valor: str, buscar=None) -> None:
    """Cambia a mano un dato del artículo i (nombre, id, codigo, zafiro, fisico) y recalcula lo que depende de él."""
    if buscar is None:
        from lector import zafiro
        buscar = lambda x: zafiro.buscar(x, maximo=8)  # noqa: E731
    item = r["items"][i]
    if campo in ("zafiro", "fisico"):
        item[campo] = str(int(_cifras(valor) or 0))
        if campo == "fisico":
            item.pop("propuestos", None)
        r["tipo"] = _cuenta(item, r["tipo"])
        return
    if campo in ("id", "codigo"):
        item[campo] = _cifras(valor)
        item.pop("nombre_dicho", None)
    else:
        item["nombre_dicho"] = valor.strip()
        item.pop("id", None)
        item.pop("codigo", None)
    for k in ("candidatos", "conflicto_nombre", "dudas", "estado"):
        item.pop(k, None)
    _con_zafiro(item, buscar)


def elegir(r: dict, i: int, ficha: dict) -> None:
    """Toca una de las sugerencias parecidas: queda ese artículo, con su ID y código."""
    from lector import zafiro
    item = r["items"][i]
    item.update(nombre=f"{ficha['producto']} {ficha['presentacion']}".strip(), codigo=ficha["ean"], id=zafiro.id_interno(ficha["ean"]),
                estado="ok", candidatos=[])
    item.pop("dudas", None)


def pendientes(r: dict) -> list[str]:
    """Lo que falta para poder seguir (sin adivinar): qué es, qué artículo."""
    faltas = []
    if not r.get("tipo"):
        faltas.append("qué es (faltante, sobrante o reposición)")
    for n, it in enumerate(r["items"], 1):
        if it.get("estado") == "elegir":
            faltas.append(f"elegir el artículo {n}")
        elif not (it.get("nombre") or it.get("nombre_dicho") or it.get("id") or it.get("codigo")):
            faltas.append(f"el artículo {n}")
        if it.get("conflicto"):
            faltas.append("confirmar la cuenta de faltantes")
    return faltas
