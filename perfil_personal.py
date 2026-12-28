"""👤 Mi perfil (Edu, 27/12/2026). PRUEBA: solo para Omar y Germán ROC.

Cada persona carga, ve, corrige y borra SOLO lo suyo. Reglas de cuidado (datos personales):
- Los datos NO van al repo, ni a la planilla de registros (que se copia a Drive todos los días), ni a los registros de errores.
  Van a una planilla de Google APARTE (secreto `planilla_perfiles_url`, compartida con la misma cuenta de servicio). Sin ese
  secreto, quedan en un archivo local de la PC (registros/, que Git ignora) y en la nube se pierden al reiniciar.
- Antes de cargar hay que aceptar el aviso (para qué se usan y quién los ve).
- El cumpleaños se muestra al equipo solo si la persona lo permite: día y mes, nunca la edad.
- La vista "para el equipo" usa personas INVENTADAS (cartel "Ejemplo"): no hay datos reales de compañeros.
"""
from __future__ import annotations

import csv
import datetime as dt
from pathlib import Path

PESTANA = "Perfiles personales"
# Plataforma de recibos y firma digital que ya usa la empresa (Edu, 27/12/2026). Cuando Edu pase el link, se pega ACÁ y nada más.
# Vacío = el botón dice "Próximamente". La app no guarda ni pide recibos, usuario ni contraseña de esa plataforma.
URL_RECIBOS = ""
ARCHIVO_LOCAL = Path(__file__).resolve().parent / "registros" / "perfiles_personales.csv"
USUARIOS = ("Omar", "Germán")  # prueba (Edu, 27/12/2026)
TALLES = ["", "XS", "S", "M", "L", "XL", "XXL", "XXXL"]
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]

COLUMNAS = ["usuario", "nombre", "sucursal", "telefono", "direccion", "localidad", "nacimiento", "talle",
            "altura_cm", "peso_kg", "cuil", "emergencia", "acepto_el", "muestra_cumple", "actualizado"]

AVISO = ("Estos datos los cargás vos y se usan para: uniformes (talle), recordar cumpleaños, ART y llamarte si hay una emergencia. "
         "Los ven vos, Germán ROC y quien administra la app. El cumpleaños (solo día y mes, nunca la edad) lo ve el equipo si vos lo permitís. "
         "Podés corregirlos o borrarlos cuando quieras.")

# Personas INVENTADAS para mostrarle a Germán cómo se vería con todo el equipo (Edu, 27/12/2026).
EJEMPLO = [
    {"Nombre": "Persona Ejemplo Uno", "Sucursal": "Mitre", "Teléfono": "385 000-0001", "Talle": "M", "Cumpleaños": "3 de enero"},
    {"Nombre": "Persona Ejemplo Dos", "Sucursal": "Mitre", "Teléfono": "385 000-0002", "Talle": "L", "Cumpleaños": "21 de enero"},
    {"Nombre": "Persona Ejemplo Tres", "Sucursal": "Otra sucursal", "Teléfono": "385 000-0003", "Talle": "S", "Cumpleaños": "9 de febrero"},
    {"Nombre": "Persona Ejemplo Cuatro", "Sucursal": "Mitre", "Teléfono": "385 000-0004", "Talle": "XL", "Cumpleaños": "(no lo muestra)"},
]


def ahora() -> dt.datetime:
    try:
        from zoneinfo import ZoneInfo

        return dt.datetime.now(ZoneInfo("America/Argentina/Buenos_Aires"))
    except Exception:  # pragma: no cover
        return dt.datetime.now()


def _fecha(texto: str) -> dt.date | None:
    try:
        return dt.date.fromisoformat(str(texto)[:10])
    except ValueError:
        return None


def edad(nacimiento: str, hoy: dt.date) -> int | None:
    n = _fecha(nacimiento)
    if n is None:
        return None
    return hoy.year - n.year - ((hoy.month, hoy.day) < (n.month, n.day))


def texto_cumple(nacimiento: str) -> str:
    """Solo día y mes (nunca la edad)."""
    n = _fecha(nacimiento)
    return f"{n.day} de {MESES[n.month - 1]}" if n else ""


def _proximo_cumple(n: dt.date, hoy: dt.date) -> dt.date:
    for anio in (hoy.year, hoy.year + 1):
        try:
            c = dt.date(anio, n.month, n.day)
        except ValueError:  # 29 de febrero en año no bisiesto: se festeja el 1 de marzo
            c = dt.date(anio, 3, 1)
        if c >= hoy:
            return c
    return hoy  # pragma: no cover


def cumpleanios(perfiles: list[dict], hoy: dt.date, dias: int = 45) -> list[tuple[int, str, str]]:
    """Cumpleaños de quienes aceptaron mostrarlo, en los próximos `dias`: [(días que faltan, nombre, 'día de mes')]. Sin edad."""
    sal = []
    for p in perfiles:
        n = _fecha(p.get("nacimiento", ""))
        if n is None or str(p.get("muestra_cumple", "")).lower() != "si":
            continue
        falta = (_proximo_cumple(n, hoy) - hoy).days
        if falta <= dias:
            sal.append((falta, p.get("nombre", "") or p.get("usuario", ""), texto_cumple(p["nacimiento"])))
    return sorted(sal)


def validar(d: dict) -> list[str]:
    """Avisos de lo que está mal (lista vacía = se puede guardar)."""
    errores = []
    if not d.get("acepto"):
        errores.append("Tildá que leíste el aviso para poder guardar.")
    tel = "".join(c for c in str(d.get("telefono", "")) if c.isdigit())
    if d.get("telefono") and not 8 <= len(tel) <= 13:
        errores.append("El teléfono tiene que tener entre 8 y 13 números.")
    cuil = "".join(c for c in str(d.get("cuil", "")) if c.isdigit())
    if d.get("cuil") and len(cuil) != 11:
        errores.append("El CUIL tiene 11 números.")
    for campo, minimo, maximo, nombre in (("altura_cm", 100, 230, "La altura (en cm)"), ("peso_kg", 30, 300, "El peso (en kg)")):
        v = str(d.get(campo, "")).replace(",", ".").strip()
        if v:
            try:
                if not minimo <= float(v) <= maximo:
                    errores.append(f"{nombre} tiene que estar entre {minimo} y {maximo}.")
            except ValueError:
                errores.append(f"{nombre} tiene que ser un número.")
    n = _fecha(d.get("nacimiento", ""))
    if d.get("nacimiento") and (n is None or n > ahora().date()):
        errores.append("La fecha de nacimiento no es válida.")
    return errores


# ------------------------------------------------------------ guardado (planilla aparte o archivo local)
_hoja = None  # la pestaña de la planilla de perfiles, si está configurada (ver usar_planilla)


def usar_planilla(hoja) -> None:
    global _hoja
    _hoja = hoja


def sin_donde_guardar() -> bool:
    """En la nube (planilla de registros conectada) sin planilla de perfiles: los datos se perderían al reiniciar."""
    from lector import registro

    return _hoja is None and registro.en_la_nube()


def _todas() -> list[dict]:
    if _hoja is None:
        if not ARCHIVO_LOCAL.exists():
            return []
        with open(ARCHIVO_LOCAL, newline="", encoding="utf-8-sig") as f:
            filas = list(csv.DictReader(f, delimiter=";"))
    else:
        v = _hoja.get_all_values()
        filas = [dict(zip(v[0], f + [""] * (len(v[0]) - len(f)))) for f in v[1:]] if v else []
    return [{c: str(f.get(c, "") or "") for c in COLUMNAS} for f in filas]


def _escribir(filas: list[dict]) -> None:
    if _hoja is None:
        ARCHIVO_LOCAL.parent.mkdir(parents=True, exist_ok=True)
        with open(ARCHIVO_LOCAL, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=COLUMNAS, delimiter=";")
            w.writeheader()
            w.writerows(filas)
    else:
        _hoja.clear()
        _hoja.update([COLUMNAS] + [[f.get(c, "") for c in COLUMNAS] for f in filas], "A1", value_input_option="RAW")


def leer(usuario: str) -> dict:
    return next((f for f in _todas() if f["usuario"] == usuario), {})


def leer_todas() -> list[dict]:
    return _todas()


def guardar(usuario: str, datos: dict) -> dict:
    fila = {c: str(datos.get(c, "") or "").strip() for c in COLUMNAS}
    fila["usuario"] = usuario
    fila["actualizado"] = ahora().strftime("%Y-%m-%d %H:%M")
    filas = [f for f in _todas() if f["usuario"] != usuario] + [fila]
    _escribir(filas)
    return fila


def borrar(usuario: str) -> None:
    _escribir([f for f in _todas() if f["usuario"] != usuario])
