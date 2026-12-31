# Migración a Vercel: estado (17/12/2026)

Regla de Edu: la app de Streamlit (raíz del repo) NO se toca ni se apaga. La versión nueva vive en `web/` (Next.js + TypeScript).
Sin PR, merge ni publicación sin OK de Edu. Se frena al llegar al 90 % del uso semanal (no puedo medirlo desde acá: hay que avisar a Edu cada vez que cierre una etapa).

## Hecho
- **Etapa 0 (base):** Next.js 15, login por apodo y por clave de perfil (`lib/perfiles.ts`, port de `perfiles.py`), sesión en cookie firmada de 12 h (`lib/sesion.ts`), conexión a Google Sheets (`lib/sheets.ts`, ruta `/api/sheets-check` solo Omar), pantalla de inicio con las secciones del perfil ("próximamente"), `.env.example` con las Variables de Entorno que reemplazan los Secrets. 3 pruebas pasan, `next build` compila.

- **Etapa 1 (Asistente), parte 1:** `lib/asistente.ts` + `/api/asistente` + `app/Asistente.tsx`. Busca en Zafiro (código exacto con ceros o por palabras), cobertura Vale Salud solo por código de barras exacto (avisa si es otra presentación), obras sociales de la Mitre (regla solo/todas/todas_menos, aviso de cartel viejo), texto de la Base de consultas e Instructivos (horarios, promos, procedimientos), derivación de preguntas de salud a las farmacéuticas, "no tengo ese dato". Datos copiados en `web/data/` (hay que recopiarlos cuando se actualicen en `consultas/`). 11 pruebas.
  **Pendiente del Asistente:** padrones por DNI (HMAC), ofertas del mes y OTC, cajones, precios web y fotos, acción terapéutica, voz y foto, accesos rápidos, informes por frases, imprimir cartel.
- **Etapa 2 (Trazabilidad), parte 1:** `lib/gs1.ts` (DataMatrix, con el separador `<GS>` de zxing-wasm), `lib/registro.ts` (mismas 18 columnas, hora Argentina, duplicados GTIN+serie descartados sin preguntar, guarda en la 1.ª pestaña como RAW), `/api/trazabilidad` (POST), `app/Trazabilidad.tsx` (foto o galería, lee en el celular con zxing-wasm; el `.wasm` va en `public/`). Probado: se generó un DataMatrix y se decodificó. 18 pruebas en total.
  **Pendiente de Trazabilidad:** OCR del texto impreso (hoy solo DataMatrix), fecha de la foto (EXIF), A Registrar / Archivados / Revisado, Lo grabado, avisos de duplicado detallados, avatares/“¿Quién sos?” para perfiles sin apodo.

- **Etapa 3 (Reportes a Germán), parte 1:** `lib/pedidos.ts` (+ `pedidos-tipos.ts` para el navegador), `/api/pedidos` (GET bandeja solo Germán/Omar, POST reporte, PATCH estado/urgente/área/procesa/archivar), `app/Reportes.tsx` (formulario con tipos y bandeja con filtro por grupo, estados, 🚨, archivar). Misma pestaña "Pedidos Germán" y mismas 14 columnas; cada cambio escribe solo su fila. 22 pruebas en total.
  **Pendiente de Reportes:** foto adjunta, productos de Faltante/Reposición (buscador), reportes por día, Nuevos/En proceso/Finalizados en pestañas, Procesar con área, Archivados, Excel, seguimientos, vista general, "Trabajar con Excel", reintentos de Google (PlanillaOcupada).

- **Etapa 4 (Precios y carteles), parte 1:** `lib/carteles.ts` (plata con redondeo hacia arriba, nombre abreviado, letra del nombre, cartel de precio regular estilo B en HTML de 7,8 cm, 6 por corte, auto-ajuste del precio, imprimir desde el navegador), `/api/precio` (Zafiro, código exacto, solo perfiles con Precios), `app/Precios.tsx` (foto del código o tipeo/pegado, lista guardada en el celular, Imprimir todos, Limpiar). 26 pruebas en total. Probado el endpoint con login real y permisos.
  **Pendiente de Precios:** ofertas (Excel mensual/OTC: 2x1, descuentos, precio fijo, vigencia, vencidas ocultas), carteles B/A/línea/proveedores, PDF, descuentos y Vale Salud, precio cargado a mano/validado por Omar, Lista a confirmar, Productos sin precio, Carteles a retirar, Seguimientos, informe de uso, Descuentos OTC por grupo. Para leer los Excel hace falta una librería (exceljs/xlsx).

## Falta (orden del plan)
1. Asistente (`lector/`: consultas, respuesta, zafiro, ofertas, instructivos, padrones) — alto, 2-3 sesiones.
2. Trazabilidad (zxing-wasm + parser GS1 + registro en Sheets + A Registrar) — 2 sesiones.
3. (parte 1 hecha) Reportes a Germán y bandeja — falta lo de arriba.
4. (parte 1 hecha) Precios y carteles — falta lo de arriba.
5. Perfiles/avatares, En línea, tabla estilo Excel, vistas generales — 1-2 sesiones.
6. Pruebas de los 6 perfiles, pasar a producción, apagar Streamlit (solo con OK de Edu).

## Para probar en Vercel (lo hace Edu)
Importar el repo en Vercel con *Root Directory* = `web`, cargar las variables de `web/.env.example`.

## Actualización 31/12/2026 (Edu retomó, con tope de hora)
`main` de Streamlit creció mucho desde el 17/12 (base de esta rama: PR 172): **634 commits, 157 archivos, ~28.000 líneas nuevas**. Lo que se pasó a `web/` quedó chico frente a eso.

**Lo nuevo en main que habría que sumar al plan** (archivos más grandes): `chat_german.py` (1.990 líneas, chat con Germán), `seccion_precios.py` (+2.900), `app.py` (+2.300), `seccion_german.py` (+1.400), `lector/registro.py` (+970), `archivos_subidos.py`, `tablero.py`, `experiencia.py`, `dictado.py` (voz), `organigrama.py`, `ofertas_clientes.py` y `lector/ofertas_clientes.py` (ofertas para clientes), `gondola.py`, `planilla_simple.py`, `lector/horarios_imagen.py`, `marcaje.py`/`marcaje_ui.py`, `fotos_reportes.py`, `resumen_semanal.py`, `instaladores_ui.py`, `links_propios.py`, `perfil_personal.py`, `estado_drive.py`, `lector/fotos_drive.py`, `novedades.py`, y cambios en `lector/zafiro.py` y `lector/carteles.py`. Hay que re-copiar `web/data/` desde `consultas/` (Zafiro, padrón OSDOP .dbf, horarios cambiaron).

**Orden sugerido de lo que falta pasar:** 1) re-sincronizar datos y reglas de Zafiro/carteles con main; 2) Precios: ofertas (Excel), carteles B/A/línea, PDF; 3) Asistente: padrones DNI, ofertas, cajones, voz, fotos; 4) Trazabilidad: OCR, A Registrar/Archivados; 5) Reportes: fotos, chat con Germán, Excel; 6) tablero, marcaje, gondola, horarios, organigrama y lo demás; 7) pruebas de los perfiles y corte (solo con OK de Edu).
Con este ritmo, lo que falta es varias veces lo que se hizo.

## Plan de Vercel
La página oficial del plan Hobby (docs, actualizada 12/11/2026) lista límites: función hasta 300 s, 1.000.000 de invocaciones, 4 h de CPU activa, 100 deployments por día. **No dice nada sobre uso comercial.** La restricción a uso personal y no comercial está en los términos de uso justo de Vercel (no pude confirmarla en esta sesión): como la app es de una farmacia, se mantiene la decisión de Papá Noel (23/12) de que Hobby no sirve y haría falta Pro (US$ 20 por usuario por mes). Edu debería confirmarlo en vercel.com/legal/fair-use-guidelines antes de decidir.

## 31/12/2026, 18:00: corte
Edu pidió seguir con Precios y ofertas pero con tope 18:00; al recibir el pedido quedaban unos 2 minutos, así que no se empezó código. Lo próximo, en este orden y en pedazos chicos: (1) leer `Ofertas_Mes_Sucursales.xlsx` (vigencia en fila 1, vencidas ocultas) con exceljs; (2) cartel de precio fijo "OFERTA $Y" con PRECIO REGULAR tachado; (3) 2x1 y descuento %; (4) "carteles a retirar". Reglas: se muestra un solo descuento, el de mayor beneficio al cliente; 50 % no va como 2x1; producto sin oferta va con precio regular de Zafiro.
