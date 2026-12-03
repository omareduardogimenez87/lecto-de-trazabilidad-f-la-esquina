"""Lector de códigos de trazabilidad de medicamentos (Farmacia La Esquina)."""

# Fotos de iPhone (HEIC): si está pillow-heif, Pillow las abre como cualquier JPG (pedido de Edu, 2/12/2026).
try:
    from pillow_heif import register_heif_opener

    register_heif_opener()
except ImportError:  # sin pillow-heif, el iPhone igual las manda en JPG (ver "accept" en app.py)
    pass
