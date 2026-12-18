# HANDOFF — App Compa IA F La Esquina (8/12/2026, Versión 1.1.1, hasta PR 131)

## Objetivo
App interna de Farmacia La Esquina, Sucursal Mitre (Santiago del Estero). Nació como lector de trazabilidad
(foto → DataMatrix/texto → GTIN, serie, lote, vencimiento, fecha de la foto y quién la subió; no guarda fotos)
y hoy suma: Asistente sin IA (obras sociales, padrones, catálogo, ofertas, precios web, instructivos),
Reportes a Germán (ROC) con bandeja, Gestión de Precios (carteles para térmica 3nStar) y Equipo TI.
Link: https://trazabilidad-mitre.streamlit.app · Detalle completo: RESUMEN.md (leer primero).

## Estructura
- `app.py` — app principal (perfiles, páginas por sección, Asistente, Trazabilidad, `VERSION`).
- `perfiles.py` (contraseña → perfil), `quien_sos.py`, `avatar_propio.py`, `en_linea.py` — personas y sesión.
- `seccion_german.py`, `seccion_precios.py`, `informe_precios.py`, `resumen_descuentos.py` — secciones.
- `vista_general.py`, `trabajar_excel.py`, `exportar.py` (PDF/Excel/Imprimir), `cache_seguro.py`, `animacion.py`, `animaciones_carga.py`, `textos_ayuda.py`.
- `lector/` — lógica: `gs1.py`, `imagen.py`, `calidad.py` (lectura), `registro.py` (Google Sheets/CSV), `carteles.py`, `precios.py`, `ofertas.py`, `padron.py`, `consultas.py`, `respuesta.py`, `pedidos_asistente.py`, etc.
- `consultas/` — datos (horarios semanal, padrones cifrados mensual/fijo, ofertas mensual, precios quincenal, vademécum, cajones).
- `usuarios.json`, `personal.json`, `areas.json` — personas fijas. `herramientas/armar_padron.py` — cifra padrones.
- `tests/` (pytest), `static/`, `imagenes/`, `packages.txt` (tesseract-ocr para la nube).

## Dependencias clave
Python + Streamlit ≥1.50, pandas, pillow (+pillow-heif), numpy, zxing-cpp, pytesseract, openpyxl, gspread, reportlab, lxml, tzdata.

## Secrets (Streamlit Secrets, solo nombres)
`planilla_url`, `cuenta_google`, `padron_clave` (arriba de todo, fuera de [secciones]),
`clave_app`, `clave_farmaceuticas`, `clave_german`, `clave_omar`, `clave_precios`, `clave_validar` (opcional),
`clave_acceso` (vieja), `fotos_tienda`, `escaneo_activo`, `whatsapp_destino`, `correo_destino`.

## Decisiones técnicas
- Streamlit Community Cloud; se actualiza sola al fusionar en `main`. Sin Secrets de Google guarda en CSV.
- Registros en Google Sheets "Registros trazabilidad - Mitre" con cuenta de servicio; reintentos ante APIError.
- Hora fija de Argentina (servidor en UTC). No se guardan fotos; si la lectura es dudosa, pide otra.
- Padrones solo como códigos HMAC de DNI; nunca nombres ni datos de salud. Excel crudos fuera del repo (.gitignore).
- Cachés con objetos propios van con `cache_objetos` (no `st.cache_data`): evita PicklingError.
- Asistente sin IA (frases → informes). Precio web/ID solo con coincidencia exacta de código/presentación.
- Cada sección es una página propia; Asistente siempre primero; trazabilidad solo para farmacéuticas y Omar.
- Versión mayor.menor.arreglo (1.0.1 arreglos, 1.1 funciones, 2.0 cambio grande).

## Reglas de Edu (no hay CLAUDE.md; salen de RESUMEN.md y del proyecto)
- En textos de la app siempre "Omar", nunca "Edu". Respuestas cortas en castellano simple.
- Un hilo por tema. Preguntar lo dudoso con opciones. Avisar antes de algo pesado.
- PR solo cuando Edu escribe "pr": abrir, fusionar y sumar una línea a RESUMEN.md; prueba completa antes; después pedir Reboot app.
- Carteles: 50% como -50% (no 2x1); descripción en un renglón (abreviar descripción, nunca el nombre);
  precio grande Arial negrita con aire; 2x1 = "OFERTA PAGÁS C/U $mitad" + "2X1 PAGÁS $precio".
- Ayudas/instructivos detrás de un ❓. Manuales nuevos: leer, comparar con lo cargado y cargar como instructivo.
- Padrones: OSDOP mensual, ISSPSE fijo; al cargar, borrar los Excel con datos personales.

## Pendientes (prioridad)
1. Rama `claude/project-thread-z00kj8` (1 commit sin PR): Precios reintenta con Google al guardar borradores. Abrir PR y fusionar.
2. Rama `claude/project-thread-fuh5gt`: botón para limpiar la búsqueda del Asistente (sin PR).
3. Rama `claude/project-thread-nn2f9f`: instructivo Día del Empleado Público (vencido, revisar si sirve).
4. Rotar la llave .json de la cuenta de servicio (se vio en una captura).
5. Actualizar datos periódicos: horario semanal, padrón OSDOP, ofertas y acciones del mes, precios quincenales.
6. En suspenso por Edu: botón de IA en el Asistente (rama `claude/project-thread-a1o5q2`).
