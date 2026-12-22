"""Que Chrome no ofrezca traducir la app (Edu, 22/12/2026).

Streamlit publica la página con <html lang="en">, así que Chrome ofrece traducirla del inglés; al traducir cambia los
textos y la pantalla falla con "NotFoundError: removeChild" (el 2º escaneo no entra). Avisarlo con JavaScript ya
cargada la página llega tarde: Chrome decide al abrirla. Por eso se corrige el index.html de Streamlit una sola vez
(se sirve en cada visita, no hace falta reiniciar). Si no se puede escribir el archivo, no pasa nada: queda lo de JavaScript.
"""

from __future__ import annotations

from pathlib import Path

META = '<meta name="google" content="notranslate">'


def corregir_html(texto: str) -> str:
    """Devuelve el index.html con lang="es", translate="no" y el meta notranslate (si ya está, no lo cambia)."""
    if 'translate="no"' in texto:
        return texto
    nuevo = texto.replace('<html lang="en">', '<html lang="es" translate="no" class="notranslate">', 1)
    if META not in nuevo:
        nuevo = nuevo.replace("<head>", "<head>" + META, 1)
    return nuevo


def aplicar() -> bool:
    """Corrige el index.html instalado de Streamlit. True si quedó corregido (ahora o antes)."""
    try:
        import streamlit

        ruta = Path(streamlit.__file__).parent / "static" / "index.html"
        texto = ruta.read_text(encoding="utf-8")
        nuevo = corregir_html(texto)
        if nuevo != texto:
            ruta.write_text(nuevo, encoding="utf-8")
        return 'translate="no"' in nuevo
    except Exception:
        return False
