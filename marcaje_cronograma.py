"""Marcaje contra el cronograma diario (Edu, 31/12/2026): cuánto se marcó fuera de hora y cuántas horas de más.

El horario sale del que ya está cargado en la app (lector/turnos.py, el mismo del reloj). Se muestra el tiempo EXACTO,
sin tolerancia (a decidir con Edu). Casos:
- Turno cortado (dos tramos): si se marca una entrada y una salida por tramo, cada marca se compara con su tramo.
  Si se marca una sola entrada y una sola salida para todo el día, la entrada se compara con el inicio del primer tramo,
  la salida con el fin del último, y el corte del horario NO cuenta como trabajado (se avisa en una nota).
- Día sin turno en el cronograma (franco o sin horario cargado): no hay con qué comparar; todo lo trabajado figura
  "fuera del cronograma" y se aclara.
- Salida sin marcar: se compara la entrada; las horas de más quedan pendientes.
"""
from __future__ import annotations

import datetime as dt

import marcaje

# ---- Reglas de Edu (31/12/2026), fáciles de cambiar acá ----
TOLERANCIA_MIN = 10   # hasta estos minutos de tardanza no cuentan
CONTAR = "todo"       # "todo": pasada la tolerancia cuentan TODOS los minutos (12 tarde = 12); "excedente": solo lo que pasa (12 tarde = 2)


def tardanza_contada(m: int | None) -> int:
    """Minutos de tardanza que cuentan para el mes: 0 si llegó a horario, antes o dentro de la tolerancia."""
    if m is None or m <= TOLERANCIA_MIN:
        return 0
    return m if CONTAR == "todo" else m - TOLERANCIA_MIN


def tramos_del_dia(horario: list | None, dia: dt.date) -> list[tuple[dt.datetime, dt.datetime]]:
    """Los tramos del cronograma que EMPIEZAN ese día, sin zona horaria (hora de Argentina), en orden."""
    out = []
    for ini, fin in horario or []:
        ini, fin = ini.replace(tzinfo=None), fin.replace(tzinfo=None)
        if ini.date() == dia:
            out.append((ini, fin))
    return sorted(out)


def _min(td: dt.timedelta) -> int:
    return int(round(td.total_seconds() / 60))


def texto_min(m: int) -> str:
    m = abs(int(m))
    return f"{m // 60} h {m % 60:02d} min" if m >= 60 else f"{m} min"


def texto_entrada(m: int | None) -> str:
    """m > 0 = entró tarde; m < 0 = entró antes."""
    if m is None:
        return "—"
    if m == 0:
        return "a horario"
    if 0 < m <= TOLERANCIA_MIN:
        return f"{texto_min(m)} tarde (dentro de los {TOLERANCIA_MIN} min de tolerancia)"
    return f"{texto_min(m)} {'tarde' if m > 0 else 'antes'}"


def texto_salida(m: int | None) -> str:
    """m > 0 = salió después del fin; m < 0 = salió antes."""
    if m is None:
        return "—"
    return "a horario" if m == 0 else f"{texto_min(m)} {'después' if m > 0 else 'antes'}"


def comparar_dia(registros: list[dict], usuario: str, dia: dt.date, horario: list | None, ahora: dt.datetime) -> dict:
    pares = [(e, s) for e, s in marcaje.turnos(registros, usuario) if e.date() == dia]
    prog = tramos_del_dia(horario, dia)
    esperado = sum((f - i for i, f in prog), dt.timedelta())
    r = {"dia": dia.isoformat(), "tramos": prog, "pares": pares, "esperado_min": _min(esperado), "entrada_min": [],
         "salida_min": [], "idx": [], "trabajado_min": None, "extra_min": 0, "tardanza_min": 0, "saldo_min": 0, "de_mas_min": None, "de_menos_min": None, "sin_turno": not prog,
         "pendiente": any(s is None for _, s in pares), "notas": []}
    if not pares:
        return r
    cerrados = [(e, s) for e, s in pares if s is not None]
    trabajado = sum((s - e for e, s in cerrados), dt.timedelta())
    if not prog:
        r["notas"].append("Sin turno en el cronograma ese día (franco o horario no cargado): no hay con qué comparar.")
        r["trabajado_min"] = _min(trabajado)
        return r
    if len(pares) == 1 and len(prog) >= 2:  # una sola entrada y salida para un horario cortado
        e, s = pares[0]
        r["entrada_min"] = [_min(e - prog[0][0])]
        r["idx"] = [(0, len(prog) - 1)]
        if s is not None:
            r["salida_min"] = [_min(s - prog[-1][1])]
            corte = sum((max(dt.timedelta(), min(s, prog[k + 1][0]) - max(e, prog[k][1])) for k in range(len(prog) - 1)),
                        dt.timedelta())
            trabajado -= corte
            r["notas"].append(f"Marcaste una sola entrada y salida en un horario cortado: se descontó el corte del cronograma "
                              f"({texto_min(_min(corte))}). Marcá cada tramo para que sea exacto.")
    else:
        libres = list(range(len(prog)))
        for e, s in pares:
            if not libres:
                r["notas"].append("Hay más marcas que tramos en el cronograma: las que sobran no se comparan.")
                break
            j = min(libres, key=lambda k: abs(e - prog[k][0]))
            libres.remove(j)
            r["idx"].append((j, j))
            r["entrada_min"].append(_min(e - prog[j][0]))
            if s is not None:
                r["salida_min"].append(_min(s - prog[j][1]))
    r["trabajado_min"] = _min(trabajado)
    # Banco de horas: "de más" = tiempo marcado FUERA del turno (antes de entrar o después de salir); la tardanza va aparte
    # (solo la que pasa la tolerancia), así no se cuenta dos veces lo mismo.
    r["extra_min"] = sum(-m for m in r["entrada_min"] if m < 0) + sum(m for m in r["salida_min"] if m > 0)
    r["tardanza_min"] = sum(tardanza_contada(m) for m in r["entrada_min"])
    r["saldo_min"] = r["extra_min"] - r["tardanza_min"]
    if not r["pendiente"]:
        dif = r["trabajado_min"] - r["esperado_min"]
        r["de_mas_min"], r["de_menos_min"] = max(0, dif), max(0, -dif)
    return r


def texto_resumen(c: dict) -> str:
    """Una línea para el celular. Vacía si no hay marcas ese día."""
    if not c["pares"]:
        return ""
    if c["sin_turno"]:
        return f"Sin turno en el cronograma · trabajado {texto_min(c['trabajado_min'] or 0)}"
    partes = []
    if c["entrada_min"]:
        partes.append("entró " + " · ".join(texto_entrada(m) for m in c["entrada_min"]))
    if c["salida_min"]:
        partes.append("salió " + " · ".join(texto_salida(m) for m in c["salida_min"]))
    if c["extra_min"]:
        partes.append(f"de más {texto_min(c['extra_min'])}")
    if c["tardanza_min"]:
        partes.append(f"tardanza que cuenta {texto_min(c['tardanza_min'])}")
    return " · ".join(partes)


def linea_de_marca(c: dict, tipo: str, ultima: bool = True) -> str:
    """Para el cartel al marcar: la diferencia de ESA marca contra el turno ('4 h 51 min tarde')."""
    if c["sin_turno"] or not c["pares"]:
        return "Hoy no tenés turno en el cronograma." if c["sin_turno"] else ""
    lista = c["entrada_min"] if tipo == "entrada" else c["salida_min"]
    if not lista:
        return ""
    ini_j, fin_j = c["idx"][len(lista) - 1]
    ini, fin = c["tramos"][ini_j][0], c["tramos"][fin_j][1]
    m = lista[-1]
    return f"{texto_entrada(m) if tipo == 'entrada' else texto_salida(m)} (tu turno: {ini.strftime('%H:%M')} a {fin.strftime('%H:%M')})"


def dif_de_la_marca(fila: dict, registros: list[dict], horario: list | None, ahora: dt.datetime) -> str:
    """Minutos con signo de ESTA marca contra su tramo (entrada: + tarde, - antes; salida: + después, - antes), para guardar
    en la planilla en el momento de marcar. Vacío si ese día no hay turno cargado."""
    usuario = fila["usuario"]
    todas = registros + [fila]
    momento = dt.datetime.strptime(f"{fila['fecha']} {fila['hora']}", "%Y-%m-%d %H:%M:%S")
    for e, s in marcaje.turnos(todas, usuario):
        if (fila["tipo"] == "entrada" and e == momento) or (fila["tipo"] == "salida" and s == momento):
            c = comparar_dia(todas, usuario, e.date(), horario, ahora)
            pares = c["pares"]
            if fila["tipo"] == "entrada":
                k = pares.index((e, s))
                return str(c["entrada_min"][k]) if k < len(c["entrada_min"]) else ""
            cerrados = [p for p in pares if p[1] is not None]
            k = cerrados.index((e, s))
            return str(c["salida_min"][k]) if k < len(c["salida_min"]) else ""
    return ""


def banco_mes(registros: list[dict], usuario: str, anio: int, mes: int) -> dict:
    """Banco de horas del mes calendario, en minutos, con lo guardado al marcar (columna dif_min):
    minutos de más (antes de entrar o después de salir), tardanzas que pasan la tolerancia y saldo = de más - tardanzas."""
    pref = f"{anio:04d}-{mes:02d}"
    extra, tard, detalle = 0, 0, []
    for r in registros:
        if r["usuario"] != usuario or r["resultado"] != "ok" or not r["fecha"].startswith(pref):
            continue
        try:
            m = int(r["dif_min"])
        except (TypeError, ValueError):
            continue
        if r["tipo"] == "entrada":
            if m < 0:
                extra += -m
            elif tardanza_contada(m):
                tard += tardanza_contada(m)
                detalle.append((r["fecha"], m, tardanza_contada(m)))
        elif r["tipo"] == "salida" and m > 0:
            extra += m
    return {"extra_min": extra, "tardanza_min": tard, "saldo_min": extra - tard, "tardanzas": detalle}
