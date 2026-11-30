"""Dibuja los avatares del "¿Quién sos?" (SVG chiquitos, del estilo de los de Claudia y Fernanda).

Para cambiar a alguien (pelo, anteojos, barba...), se edita su línea en PERSONAS y se corre:
    python imagenes/avatares/generar.py
Primera versión (30/11/2026): los rasgos de las personas nuevas son a confirmar con Edu.
"""

from pathlib import Path

CARPETA = Path(__file__).parent

PIEL = {"clara": "#f6d9c4", "media": "#e8b994", "morena": "#c98e63"}
PELO = {"rubio": "#f1cb5a", "colorado": "#d2552a", "castano": "#7a4a2a", "castano_claro": "#a0703f",
        "negro": "#2e2522", "canoso": "#c9c4bf"}

# Ropa por sector y un detalle chiquito abajo a la derecha.
SECTOR = {
    "Farmacéuticas": {"ropa": "#ffffff", "cuello": "#5fb7b0", "detalle": "estetoscopio"},
    "Ventas": {"ropa": "#8B5A9E", "cuello": "#ffffff", "detalle": "cruz"},
    "Caja": {"ropa": "#3f7cc0", "cuello": "#ffffff", "detalle": "caja_registradora"},
    "Perfumería": {"ropa": "#d9679b", "cuello": "#ffffff", "detalle": "perfume"},
    "Repo/Carga": {"ropa": "#6b8e3d", "cuello": "#ffffff", "detalle": "caja"},
    "Mantenimiento": {"ropa": "#e0913a", "cuello": "#ffffff", "detalle": "balde"},
}

# archivo: (sector, piel, pelo, peinado, anteojos, barba)
# peinado: "largo" | "corto" | "colita" | "varon"
PERSONAS = {
    "claudia": ("Farmacéuticas", "clara", "rubio", "largo", True, False),
    "fernanda": ("Farmacéuticas", "clara", "colorado", "largo", False, False),
    "silvia": ("Ventas", "clara", "castano_claro", "largo", False, False),
    "yessi": ("Ventas", "clara", "negro", "largo", False, False),
    "maxi": ("Ventas", "clara", "negro", "varon", False, True),
    "omar": ("Ventas", "media", "negro", "varon", False, False),
    "blanca": ("Caja", "clara", "castano", "corto", False, False),
    "sabri": ("Caja", "clara", "castano", "colita", False, False),
    "majo": ("Caja", "clara", "negro", "largo", False, False),
    "johana": ("Perfumería", "clara", "castano", "largo", False, False),
    "flor": ("Perfumería", "clara", "castano_claro", "colita", False, False),
    "daiana": ("Perfumería", "media", "negro", "largo", False, False),
    "sol": ("Perfumería", "clara", "rubio", "largo", False, False),
    "gaston": ("Repo/Carga", "clara", "castano", "varon", False, False),
    "german": ("Repo/Carga", "clara", "negro", "varon", False, True),
    "analia": ("Mantenimiento", "media", "castano", "colita", False, False),
}


def _detalle(tipo: str) -> str:
    if tipo == "estetoscopio":
        return ('<path d="M12.5 31c-1 3 0 6 3 6.5M27.5 31c1 3 0 6-3 6.5" fill="none" stroke="#7a7a7a" stroke-width="1"/>'
                '<circle cx="15.6" cy="37.4" r="1.2" fill="#7a7a7a"/>')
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


def avatar(sector: str, piel: str, pelo: str, peinado: str, anteojos: bool, barba: bool) -> str:
    s, c_piel, c_pelo = SECTOR[sector], PIEL[piel], PELO[pelo]
    atras = {
        "largo": f'<path d="M11 13c0-6 4-9 9-9s9 3 9 9v13h-18z" fill="{c_pelo}"/>',
        "colita": f'<path d="M26 10c4 1 6 5 5 10-1-2-3-3-4-4z" fill="{c_pelo}"/>',
    }.get(peinado, "")
    adelante = {
        "largo": f'<path d="M13 15c1-5 4-7 7-7s6 2 7 7c-3-1-5-3-6-5-1 3-5 5-8 5z" fill="{c_pelo}"/>',
        "corto": f'<path d="M12.6 17c-.6-6 3-9.5 7.4-9.5s8 3.5 7.4 9.5c-1-2.5-2.5-4.5-4-5.3-2.5 1.6-7 2.2-9.2 1.5-.8 1-1.3 2.3-1.6 3.8z" fill="{c_pelo}"/>',
        "colita": f'<path d="M13 15.5c.8-5 4-7.5 7-7.5s6.2 2.5 7 7.5c-2.5-2-4.5-3.5-7-4-2.5.5-4.5 2-7 4z" fill="{c_pelo}"/>',
        "varon": f'<path d="M13 15.5c-.3-5 3-8 7-8s7.3 3 7 8c-1-2-2.2-3.4-3.5-4-2 .9-5.5 1-7.5.4-1.4.8-2.4 2-3 3.6z" fill="{c_pelo}"/>',
    }[peinado]
    barba_svg = (f'<path d="M13.4 18.5c.4 5 3 7.6 6.6 7.6s6.2-2.6 6.6-7.6c-1 2-2.3 3.3-3.5 3.5-1.6-.9-4.6-.9-6.2 0-1.2-.2-2.5-1.5-3.5-3.5z" '
                 f'fill="{c_pelo}"/>') if barba else ""
    lentes = ('<g fill="none" stroke="#3a3a3a" stroke-width=".8"><circle cx="17" cy="17.5" r="2.4"/>'
              '<circle cx="23" cy="17.5" r="2.4"/><path d="M19.4 17.3h1.2"/></g>') if anteojos else ""
    borde = ' stroke="#c9c2cc" stroke-width=".8"' if s["ropa"] == "#ffffff" else ""
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 40">
<defs><clipPath id="c"><circle cx="20" cy="20" r="20"/></clipPath></defs>
<circle cx="20" cy="20" r="20" fill="#efe6f3"/>
<g clip-path="url(#c)">
{atras}
<path d="M5 41c0-8 6-13 15-13s15 5 15 13z" fill="{s["ropa"]}"{borde}/>
<path d="M15.5 28.6l4.5 6.5 4.5-6.5c-1.4-.4-2.9-.6-4.5-.6s-3.1.2-4.5.6z" fill="{s["cuello"]}"/>
<rect x="17.5" y="22" width="5" height="6.5" fill="{c_piel}" opacity=".9"/>
<circle cx="20" cy="17" r="7" fill="{c_piel}"/>
{barba_svg}
{adelante}
<circle cx="17" cy="17.6" r=".9" fill="#3a3a3a"/><circle cx="23" cy="17.6" r=".9" fill="#3a3a3a"/>
<path d="M17.8 20.6c1.3 1 3.1 1 4.4 0" fill="none" stroke="#c0605a" stroke-width=".9" stroke-linecap="round"/>
{lentes}
{_detalle(s["detalle"])}
</g></svg>
'''


if __name__ == "__main__":
    for archivo, datos in PERSONAS.items():
        (CARPETA / f"{archivo}.svg").write_text(avatar(*datos), encoding="utf-8")
    print(f"Listo: {len(PERSONAS)} avatares en {CARPETA}")
