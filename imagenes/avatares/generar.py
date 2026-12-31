"""Dibuja los avatares del "¿Quién sos?" (SVG chiquitos, del estilo de los de Claudia y Fernanda).

Para cambiar a alguien (pelo, anteojos, barba...), se edita su línea en PERSONAS y se corre:
    python imagenes/avatares/generar.py
Todos con dibujo del mismo estilo (pedido de Edu, 4/12/2026): mostrador de blanco, farmacéuticas de verde agua.
Primera versión (30/11/2026): los rasgos de las personas nuevas son a confirmar con Edu.
"""

from pathlib import Path

CARPETA = Path(__file__).parent

PIEL = {"muy_clara": "#fbe6d6", "clara": "#f6d9c4", "media_clara": "#efc6a4", "media": "#e8b994", "morena": "#c98e63"}
PELO = {"rubio": "#f1cb5a", "colorado": "#d2552a", "castano": "#7a4a2a", "castano_claro": "#a0703f", "castano_rubio": "#c9a35c",
        "negro": "#2e2522", "canoso": "#c9c4bf"}

# Ropa por sector y un detalle chiquito abajo a la derecha.
SECTOR = {
    "Farmacéuticas": {"ropa": "#8fd8cf", "cuello": "#ffffff", "detalle": "estetoscopio"},  # verde agua (Edu, 4/12/2026)
    "Ventas": {"ropa": "#ffffff", "cuello": "#8B5A9E", "detalle": "cruz"},  # uniforme blanco de mostrador (Edu, 4/12/2026)
    "Caja": {"ropa": "#3f7cc0", "cuello": "#ffffff", "detalle": "caja_registradora"},
    "Perfumería": {"ropa": "#d9679b", "cuello": "#ffffff", "detalle": "perfume"},
    "Repo/Carga": {"ropa": "#6b8e3d", "cuello": "#ffffff", "detalle": "caja"},
    "Mantenimiento": {"ropa": "#e0913a", "cuello": "#ffffff", "detalle": "balde"},
}

# archivo: (sector, piel, pelo, peinado, anteojos, barba, ropa, detalle_de_la_ropa)
# peinado: "largo" | "corto" | "colita" | "varon" · barba: False | True | "poca"
# ropa y detalle: None = el color del sector. Rasgos que pasó Edu el 30/11/2026.
NEGRO, BLANCO, VIOLETA, VERDE = "#2b2b2b", "#ffffff", "#8B5A9E", "#2e9e5b"
PERSONAS = {
    "claudia": ("Farmacéuticas", "clara", "rubio", "largo", True, False, None, None),
    "fernanda": ("Farmacéuticas", "clara", "colorado", "largo", False, False, None, None),
    "yessi": ("Ventas", "clara", "negro", "largo", True, False, None, None),
    # Silvia y Omar tenían emoji; ahora dibujo como el resto (rasgos tomados de su emoji, a confirmar con Edu).
    "silvia": ("Ventas", "media_clara", "castano_claro", "largo", False, False, None, None),
    # Heber (21/12/2026): pelo negro, tez blanca (Edu). Desde el 31/12/2026 queda fijo en la sucursal (Ventas, Mostrador).
    "heber": ("Ventas", "clara", "negro", "varon", False, False, None, None),
    # Mostrador Web (Edu, 26/12/2026): Anita pelo castaño claro; Cecilia tez blanca, pelo negro y anteojos;
    # Agustín (más flaco, un poco más morocho) y Nicolás (bien blanco): pelo negro corto, peinados distintos.
    "anita": ("Ventas", "clara", "castano_claro", "largo", False, False, None, None),
    "cecilia": ("Ventas", "clara", "negro", "largo", True, False, None, None),
    "agustin": ("Ventas", "media", "negro", "corto", False, False, None, None, True),
    "nicolas": ("Ventas", "muy_clara", "negro", "varon", False, False, None, None),
    # Rasgos que pasó Edu (26/12/2026). Piel de Ignacio no dicha: a confirmar. Última columna: True = flaco, "ancho" = morrudo.
    "juan_ca": ("Ventas", "clara", "castano_claro", "corto", False, False, NEGRO, NEGRO, True),  # flaco
    "juan_cr": ("Ventas", "clara", "castano_claro", "varon", False, False, None, None, "ancho"),  # un poco más morrudo
    "ignacio": ("Ventas", "media_clara", "negro", "varon", True, False, NEGRO, NEGRO),
    "yasmin": ("Ventas", "clara", "negro", "largo", False, False, None, None),
    # Germán Francavilla ("Germán F.", Repo/Carga): castaño clarito tirando a rubio, poco pelo y un poco enrulado, anteojos, blanco, flaco.
    "german_f": ("Repo/Carga", "clara", "castano_rubio", "ralo", True, False, None, None, True),
    "omar": ("Ventas", "media", "castano", "varon", False, False, None, None),
    "blanca": ("Caja", "clara", "castano", "largo", False, False, BLANCO, VERDE),  # uniforme blanco como las otras cajeras (Edu, 4/12/2026)
    "sabri": ("Caja", "clara", "rubio", "largo", False, False, BLANCO, VERDE),
    "majo": ("Caja", "clara", "castano", "largo", True, False, BLANCO, VERDE),
    "johana": ("Perfumería", "clara", "castano", "largo", True, False, NEGRO, VIOLETA),
    "flor": ("Perfumería", "clara", "rubio", "largo", False, False, NEGRO, VIOLETA),
    "daiana": ("Perfumería", "clara", "castano", "largo", True, False, NEGRO, VIOLETA),
    "sol": ("Perfumería", "clara", "castano", "largo", False, False, NEGRO, VIOLETA),
    "gaston": ("Repo/Carga", "clara", "rubio", "varon", False, False, NEGRO, NEGRO),
    "german": ("Repo/Carga", "clara", "rubio", "varon", True, "poca", BLANCO, "#e6e1e8"),
    "analia": ("Mantenimiento", "media_clara", "rubio", "corto", False, False, NEGRO, NEGRO),
}


def _detalle(tipo: str) -> str:
    if tipo == "estetoscopio":
        return ('<path d="M12.5 31c-1 3 0 6 3 6.5M27.5 31c1 3 0 6-3 6.5" fill="none" stroke="#7a7a7a" stroke-width="1"/>'
                '<circle cx="15.6" cy="37.4" r="1.2" fill="#7a7a7a"/>')
    if tipo == "cruz_pecho":  # logo verde de la farmacia sobre el pecho de la chomba (Edu, 26/12/2026)
        return '<path d="M26.9 31.4h2.2v2.2h2.2v2.2h-2.2v2.2h-2.2v-2.2h-2.2v-2.2h2.2z" fill="#2e9e5b"/>'
    fondo = '<circle cx="31" cy="32" r="6" fill="#ffffff" stroke="#d8cfdc" stroke-width=".6"/>'
    figura = {
        "cruz": '<path d="M29.8 28.5h2.4v2.3h2.3v2.4h-2.3v2.3h-2.4v-2.3h-2.3v-2.4h2.3z" fill="#2e9e5b"/>',
        "caja_registradora": ('<rect x="27.5" y="31" width="7" height="4" rx=".6" fill="#555"/>'
                              '<rect x="28.5" y="28.3" width="5" height="2.4" rx=".4" fill="#7fc4e8"/>'
                              '<rect x="28.3" y="32" width="1.2" height="1" fill="#ddd"/><rect x="30.4" y="32" width="1.2" height="1" fill="#ddd"/>'
                              '<rect x="32.5" y="32" width="1.2" height="1" fill="#ddd"/>'),
        "perfume": ('<rect x="30.2" y="27.6" width="1.6" height="1.6" fill="#555"/>'
                    '<rect x="28.3" y="29.2" width="5.4" height="6" rx="1.4" fill="#f3a6c8" stroke="#c9578d" stroke-width=".5"/>'
                    '<circle cx="34.6" cy="28.2" r=".5" fill="#c9578d"/><circle cx="35.6" cy="27.4" r=".4" fill="#c9578d"/>'),
        "caja": ('<path d="M27.5 30l3.5-1.6 3.5 1.6v4.3l-3.5 1.6-3.5-1.6z" fill="#c8964f" stroke="#8a6230" stroke-width=".5"/>'
                 '<path d="M27.5 30l3.5 1.6 3.5-1.6M31 31.6v4.3" fill="none" stroke="#8a6230" stroke-width=".5"/>'),
        "balde": ('<path d="M28 29.5h6l-.8 5.6h-4.4z" fill="#4a90d9"/>'
                  '<path d="M28.4 29.5c0-2.4 5.2-2.4 5.2 0" fill="none" stroke="#555" stroke-width=".6"/>'),
    }[tipo]
    return fondo + figura


def avatar(sector: str, piel: str, pelo: str, peinado: str, anteojos: bool, barba, ropa=None, detalle=None, flaco=False) -> str:
    s, c_piel, c_pelo = dict(SECTOR[sector]), PIEL[piel], PELO[pelo]
    s["ropa"] = ropa or s["ropa"]
    s["cuello"] = detalle or s["cuello"]
    polo = ropa == NEGRO and detalle == NEGRO  # chomba: cuellito blanco en vez de la V
    if polo and sector == "Ventas":
        s["detalle"] = "cruz_pecho"
    cuello_polo = ('<path d="M15.5 28.6l4.5 3.6 4.5-3.6M15.5 28.6l-1.5 2.8 3.2 1M24.5 28.6l1.5 2.8-3.2 1" '
                   'fill="#ffffff" stroke="#ffffff" stroke-width=".7"/>') if polo else ""
    atras = {
        "largo": f'<path d="M11 13c0-6 4-9 9-9s9 3 9 9v13h-18z" fill="{c_pelo}"/>',
        "colita": f'<path d="M26 10c4 1 6 5 5 10-1-2-3-3-4-4z" fill="{c_pelo}"/>',
    }.get(peinado, "")
    adelante = {
        "largo": f'<path d="M13 15c1-5 4-7 7-7s6 2 7 7c-3-1-5-3-6-5-1 3-5 5-8 5z" fill="{c_pelo}"/>',
        "corto": f'<path d="M12.6 17c-.6-6 3-9.5 7.4-9.5s8 3.5 7.4 9.5c-1-2.5-2.5-4.5-4-5.3-2.5 1.6-7 2.2-9.2 1.5-.8 1-1.3 2.3-1.6 3.8z" fill="{c_pelo}"/>',
        "colita": f'<path d="M13 15.5c.8-5 4-7.5 7-7.5s6.2 2.5 7 7.5c-2.5-2-4.5-3.5-7-4-2.5.5-4.5 2-7 4z" fill="{c_pelo}"/>',
        # poco pelo y un poco enrulado (Germán F., 26/12/2026): gorrito finito arriba con rulitos
        "ralo": (f'<path d="M14 14.6c.8-3.6 3.2-5.6 6-5.6s5.2 2 6 5.6c-1.6-1.6-3.6-2.4-6-2.4s-4.4.8-6 2.4z" fill="{c_pelo}"/>'
                 f'<g fill="{c_pelo}"><circle cx="15.2" cy="12.6" r="1.7"/><circle cx="18.2" cy="10.6" r="1.7"/>'
                 f'<circle cx="21.8" cy="10.6" r="1.7"/><circle cx="24.8" cy="12.6" r="1.7"/></g>'),
        "varon": f'<path d="M13 15.5c-.3-5 3-8 7-8s7.3 3 7 8c-1-2-2.2-3.4-3.5-4-2 .9-5.5 1-7.5.4-1.4.8-2.4 2-3 3.6z" fill="{c_pelo}"/>',
    }[peinado]
    opacidad = ' opacity=".45"' if barba == "poca" else ""
    barba_svg = (f'<path d="M13.4 18.5c.4 5 3 7.6 6.6 7.6s6.2-2.6 6.6-7.6c-1 2-2.3 3.3-3.5 3.5-1.6-.9-4.6-.9-6.2 0-1.2-.2-2.5-1.5-3.5-3.5z" '
                 f'fill="{c_pelo}"{opacidad}/>') if barba else ""
    lentes = ('<g fill="none" stroke="#3a3a3a" stroke-width=".8"><circle cx="17" cy="17.5" r="2.4"/>'
              '<circle cx="23" cy="17.5" r="2.4"/><path d="M19.4 17.3h1.2"/></g>') if anteojos else ""
    borde = ' stroke="#c9c2cc" stroke-width=".8"' if s["ropa"] == BLANCO else ""
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 40">
<defs><clipPath id="c"><circle cx="20" cy="20" r="20"/></clipPath></defs>
<circle cx="20" cy="20" r="20" fill="#efe6f3"/>
<g clip-path="url(#c)">
{atras}
<path d="M5 41c0-8 6-13 15-13s15 5 15 13z" fill="{s["ropa"]}"{borde}/>
<path d="M15.5 28.6l4.5 6.5 4.5-6.5c-1.4-.4-2.9-.6-4.5-.6s-3.1.2-4.5.6z" fill="{s["cuello"]}"/>
{cuello_polo}
<rect x="17.5" y="22" width="5" height="6.5" fill="{c_piel}" opacity=".9"/>
<ellipse cx="20" cy="17" rx="{6 if flaco is True else 7.8 if flaco == 'ancho' else 7}" ry="7" fill="{c_piel}"/>
{barba_svg}
{adelante}
<circle cx="17" cy="17.6" r=".9" fill="#3a3a3a"/><circle cx="23" cy="17.6" r=".9" fill="#3a3a3a"/>
<path d="M17.8 20.6c1.3 1 3.1 1 4.4 0" fill="none" stroke="#c0605a" stroke-width=".9" stroke-linecap="round"/>
{lentes}
{_detalle(s["detalle"])}
</g></svg>
'''


def avatar_otro() -> str:
    """"Otro" (Edu, 26/12/2026): persona sin rostro con un signo de pregunta, uniforme blanco de mostrador."""
    return '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 40">
<defs><clipPath id="c"><circle cx="20" cy="20" r="20"/></clipPath></defs>
<circle cx="20" cy="20" r="20" fill="#efe6f3"/>
<g clip-path="url(#c)">
<path d="M5 41c0-8 6-13 15-13s15 5 15 13z" fill="#ffffff" stroke="#c9c2cc" stroke-width=".8"/>
<path d="M15.5 28.6l4.5 6.5 4.5-6.5c-1.4-.4-2.9-.6-4.5-.6s-3.1.2-4.5.6z" fill="#8B5A9E"/>
<rect x="17.5" y="22" width="5" height="6.5" fill="#cfc8d4"/>
<circle cx="20" cy="17" r="7" fill="#cfc8d4"/>
<text x="20" y="21.6" font-family="Arial, Helvetica, sans-serif" font-size="12" font-weight="700" text-anchor="middle" fill="#6b3f80">?</text>
</g></svg>
'''


if __name__ == "__main__":
    (CARPETA / "otro.svg").write_text(avatar_otro(), encoding="utf-8")
    for archivo, datos in PERSONAS.items():
        (CARPETA / f"{archivo}.svg").write_text(avatar(*datos), encoding="utf-8")
    print(f"Listo: {len(PERSONAS)} avatares en {CARPETA}")
