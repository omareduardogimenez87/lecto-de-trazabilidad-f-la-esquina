# Migración a Vercel: estado (17/12/2026)

Regla de Edu: la app de Streamlit (raíz del repo) NO se toca ni se apaga. La versión nueva vive en `web/` (Next.js + TypeScript).
Sin PR, merge ni publicación sin OK de Edu. Se frena al llegar al 90 % del uso semanal (no puedo medirlo desde acá: hay que avisar a Edu cada vez que cierre una etapa).

## Hecho
- **Etapa 0 (base):** Next.js 15, login por apodo y por clave de perfil (`lib/perfiles.ts`, port de `perfiles.py`), sesión en cookie firmada de 12 h (`lib/sesion.ts`), conexión a Google Sheets (`lib/sheets.ts`, ruta `/api/sheets-check` solo Omar), pantalla de inicio con las secciones del perfil ("próximamente"), `.env.example` con las Variables de Entorno que reemplazan los Secrets. 3 pruebas pasan, `next build` compila.

## Falta (orden del plan)
1. Asistente (`lector/`: consultas, respuesta, zafiro, ofertas, instructivos, padrones) — alto, 2-3 sesiones.
2. Trazabilidad (zxing-wasm + parser GS1 + registro en Sheets + A Registrar) — 2 sesiones.
3. Reportes a Germán y bandeja — 1-2 sesiones.
4. Precios y carteles (escáner, PDF 3nStar) — 2-3 sesiones.
5. Perfiles/avatares, En línea, tabla estilo Excel, vistas generales — 1-2 sesiones.
6. Pruebas de los 6 perfiles, pasar a producción, apagar Streamlit (solo con OK de Edu).

## Para probar en Vercel (lo hace Edu)
Importar el repo en Vercel con *Root Directory* = `web`, cargar las variables de `web/.env.example`.
