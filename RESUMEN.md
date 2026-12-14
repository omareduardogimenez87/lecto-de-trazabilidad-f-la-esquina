# RESUMEN de la app (leer esto primero)

Este archivo es el punto de partida para cualquier hilo nuevo: qué hace la app, cómo está armada, las reglas fijas de Edu y qué se cambió. El detalle largo está en [README.md](README.md) y [PUBLICAR_EN_LA_NUBE.md](PUBLICAR_EN_LA_NUBE.md).

Actualizado: 4/12/2026 (hasta el PR 100).

## Qué es

**App Compa IA F La Esquina**: app interna de Farmacia La Esquina, Sucursal Mitre (Santiago del Estero). Empezó como lector de trazabilidad y hoy junta varias herramientas del día a día.

- Link: https://trazabilidad-mitre.streamlit.app
- En la farmacia a Edu lo conocen como **Omar**: en los textos de la app siempre "Omar", nunca "Edu".

## Secciones

| Sección | Qué hace | Archivos principales |
|---|---|---|
| 📷 Control de trazabilidad | Lee el DataMatrix (o el texto impreso) de la foto del envase y guarda GTIN, serie, lote, vencimiento, fecha de la foto y quién la subió. No guarda fotos. Avisa duplicados. Las farmacéuticas tienen **A Registrar** (siempre primera), Leer fotos y Archivados; "Revisado" = archivar. | `app.py`, `lector/gs1.py`, `lector/imagen.py`, `lector/registro.py`, `quien_sos.py` |
| 🔎 Asistente La Esquina | Buscador sin IA (voz 🎤, foto 📷): obras sociales y cobertura (cartel SÍ/NO), padrones por DNI, cajones, catálogo, ofertas, precios web, horarios, instructivos y accesos rápidos. | `lector/consultas.py`, `lector/respuesta.py` y demás de `lector/` |
| 📨 Reportes a Germán (ROC) | El personal manda pedidos/reclamos (primero quién reporta, después el tipo en desplegable). Germán tiene su **bandeja**: reportes por día, urgentes, Nuevos / En proceso / Finalizados, 🔧 Procesar, Excel. | `seccion_german.py` |
| 🏷️ Gestión de Precios | Carteles de ofertas para la impresora 3nStar (6 por hoja, PDF, imprimir directo), escáner de códigos, Descuentos comerciales OTC por grupo, borradores que valida Omar y 📈 Seguimientos de Precios. | `seccion_precios.py`, `informe_precios.py`, `lector/carteles.py`, `lector/ofertas.py` |
| 🛠️ Equipo TI | Botón grande para reportar incidencias, en todos los perfiles. | `app.py` |

## Perfiles y contraseñas

Al abrir la app se pide una contraseña; cada una abre un perfil (`perfiles.py`). Las claves están **solo en Streamlit Secrets**, nunca en el código ni acá.

| Perfil | Secret | Qué ve |
|---|---|---|
| Mostrador (Silvia, Yessi, Maxi) | `clave_app` | Trazabilidad, Asistente, Reportes, Precios |
| Farmacéuticas (Claudia, Fernanda) | `clave_farmaceuticas` | Lo de mostrador + A Registrar/Archivados + TI grande |
| Germán | `clave_german` | Su bandeja, Precios y Asistente (entra como él) |
| Omar | `clave_omar` | Todo (entra como él) |
| Perfu, Caja, Repo y Mantenimiento | `clave_precios` | Precios (solo Perfumería y Caja), Asistente, Reportes |

Otros secrets: `planilla_url`, `cuenta_google` (el .json de la cuenta de servicio), `padron_clave` (padrones ISSPSE/OSDOP; va arriba de todo, fuera de cualquier [sección]), `clave_validar` (opcional, si no usa `clave_app`), `clave_acceso`, `escaneo_activo`, `fotos_tienda`, `correo_destino`, `whatsapp_destino`.

Quién aparece en cada "¿Quién sos?": `usuarios.json`, `personal.json` y `perfiles.py`. La persona elegida queda activa en todas las secciones hasta Salir o "🔄 Cambiar de usuario".

## Tecnología

- **Python + Streamlit**, publicada en **Streamlit Community Cloud** (se actualiza sola al fusionar en `main`).
- Registros y reportes en **Google Sheets** ("Registros trazabilidad - Mitre") con `gspread`.
- Lectura: `zxing-cpp` (DataMatrix / código de barras) y `pytesseract` (texto). PDFs de carteles con `reportlab`.
- Pruebas en `tests/` (`pytest`).

## Archivos de datos (carpeta `consultas/`) y cada cuánto se cambian

| Archivo | Qué es | Frecuencia |
|---|---|---|
| `Base_Consultas_Mostrador_Mitre.md` | Horarios (sección 2.1), promos, obras sociales | **Semanal** (horario cada viernes) |
| `padron_osdop.json` | Padrón OSDOP (cifrado con `padron_clave`) | **Mensual**; después borrar los Excel con datos personales del proyecto |
| `padron_isspse.json`, `Matriculas_Medicos.xlsx` | ISSPSE y médicos/matrículas | **Fijo** hasta nuevo aviso |
| `Ofertas_Mes_Sucursales.xlsx` | Ofertas de sucursales (vigencia en fila 1; vencidas se ocultan) | **Mensual** |
| `Acciones_Proveedores_Mes.xlsx` | Acciones de proveedores | **Mensual** |
| `Precios_Quincena.docx` | Lista de precios | **Quincenal** |
| `Ofertas_OTC_completo.xlsx` | Ofertas OTC de comercial (se arma con `herramientas/convertir_ofertas_otc.py` + fechas del mail) | **Mensual** |
| `Instructivos_Zafiro.md` | Instructivos de obras sociales, Zafiro, bonos | Con cada manual nuevo que manda Edu |
| `CAJONES_corregido.xlsx`, `Ventas_Producto_Categoria_Marcas.xlsx`, `Vademecum_Vale_Salud.csv`, `Obras_Sociales_por_Sucursal.csv`, `alfabeta_marcas.csv`, `Referencia_Productos.csv`, `Accion_Terapeutica.csv` | Cajones, catálogo, vademécum, obras por sucursal, AlfaBeta, referencias | Cuando cambian |

Para reemplazar uno: subirlo con **el mismo nombre** a `consultas/`.

## Reglas fijas de Edu

- **"Omar"** en todos los textos visibles, nunca "Edu".
- **Preguntar** lo que esté en duda y proponer opciones. Armar los cambios, pero abrir el PR **solo cuando Edu escriba "pr"**; ahí se abre **y se fusiona**.
- Antes de pedir que reinicie la app: prueba completa (todos los perfiles y secciones). Avisar antes de algo pesado. Reinicio: Administrar aplicación → ⋮ → **Reboot app**.
- **Un hilo por tema** (Reportes de Germán, Precios/Carteles, Horarios, Trazabilidad, Asistente, Avatares/perfiles).
- Precio web, ID y datos de la web **solo con coincidencia exacta** de código/presentación.
- Carteles del **50%**: mostrar -50% y precio de oferta, **no 2x1** (hasta nuevo aviso).
- Carteles: descripción **en un renglón**; se pueden abreviar palabras descriptivas (acción → acc), **nunca el nombre del producto**.
- Textos de ayuda e instructivos **escondidos detrás de un ❓**.
- Trazabilidad: se ve N° de serie (con copiar), GTIN, quién + fecha; el resto en "Más detalles".
- Botones con texto largo: en 2 renglones. Íconos que representen cada opción.
- Manuales/circulares que manda Edu: leer, comparar con lo cargado y cargarlos como instructivo.
- No cargar en la app pública datos de salud de afiliados sin cifrar.

## Problemas resueltos (para no repetirlos)

- **PicklingError / UnserializableReturnValueError** después de un merge (bandeja de Germán, Precios, Asistente): las cachés que devuelven objetos propios (Oferta, Base, Item…) van con `cache_objetos` de `cache_seguro.py`, **no** con `st.cache_data`. Salida rápida si pasa: **Reboot app**. (PR 95, 96)
- Si la app se borra en Streamlit Cloud: volver a desplegar con la misma URL y recargar Secrets (`planilla_url`, `cuenta_google`, `clave_app` y las demás claves).
- `.gitignore` dejaba afuera íconos y el vademécum (PR 24).
- Tesseract en Windows (PR 2). Precio web de otra presentación (PR 41).

## PRs importantes

- 1–12: lector, cámara/galería, Registros de farmacéuticas, versión en la nube con Google Sheets, guardado automático y archivo por mes.
- 14–40: Asistente (consultas, catálogo, voz, precios, vademécum, AlfaBeta, fotos y precio web).
- 42–54, 76–77, 98: Gestión de Precios y carteles para la 3nStar.
- 55–61, 69, 80, 87, 94, 100: Reportes a Germán y su bandeja.
- 63–67, 83, 87, 92–94: personas, dibujos, "¿Quién sos?", cambiar de usuario.
- 71, 81, 89, 99: padrones ISSPSE / OSDOP y accesos rápidos.
- 79: Asistente arriba y secciones desplegables. 86: respuesta principal grande (SÍ/NO cubre).
- 90: contraseña por perfil.
- 95–96: arreglo de caché (PicklingError).
- 32, 97, y el de 12/12 al 18/12 (11/12): horarios semanales.

## Versión

La app es la **versión 1.0** (5/12/2026); el número se ve chico abajo de todo (`VERSION` en `app.py`). Formato mayor.menor.arreglo: **1.0.1** arreglos, **1.1** funciones nuevas, **2.0** cambio grande. Cada PR que cambie algo visible sube el número.

## Cómo mantener este archivo

Cada PR que se fusione suma **una línea** abajo (número, fecha, qué cambió y por qué). Si cambia una regla, un perfil, un secret o un archivo de datos, se corrige también la sección de arriba.

- PR 100 (4/12): Reportes a Germán más limpios: tipo en desplegable, 🔧 Procesar y sin botón Nuevos.
- PR 101 (4/12): se crea RESUMEN.md para que cada hilo nuevo arranque leyéndolo.
- PR 78 (4/12): acciones de proveedores de diciembre (Sistema/Valida), carteles "Antes / Ahora / MI ESQUINA"; precios pendientes del informe de Zafiro de Germán.
- PR 98 (4/12): carteles sin líneas laterales, nombre en un renglón (abrevia la descripción, nunca el nombre), 🖨️ Imprimir directo y PDF para celular.
- PR 102 (4/12): íconos clásicos (impresora, PDF, Word, Excel) e Imprimir/PDF también en Trazabilidad y Reportes a Germán (exportar.py).
- PR 103 (4/12): Trazabilidad: Excel, Descargar en PDF e Imprimir del mismo tamaño y en ese orden.
- PR 104 (4/12): bandeja de Germán con cada reporte plegado en una línea (tipo · quién · fecha · espera) y en acordeón.

- PR 105 (4/12): Imprimir anda también la segunda vez, el cartel sale derecho como el de Word, todo en negro y "50%DTO" sin encimarse con el precio.
- PR 106 (4/12): el cartel "✅ Entraste como" mide lo justo para el texto (ya no ocupa todo el ancho), en todos los perfiles.
- PR 107 (4/12): la prueba de Ofertas ya no depende de la promo Naranja X (venció el 29/11); ahora verifica una vigente y que la vencida no se vea.
- PR 108 (4/12): si falta padron_clave en Secrets, la app lo dice (antes decía "padrones no cargados") y la encuentra aunque quede debajo de una sección [algo].
- PR 109 (5/12): "Descuentos comerciales OTC" pasa a llamarse "Ofertas Perfu/Salón"; se sacó "Ofertas por línea"; los carteles de laboratorio salen con el formato de Perfu/Salón (el de MI ESQUINA queda con carteles.CARTEL_MI_ESQUINA); en Acciones de proveedores se carga el precio regular, queda "temporal" en Precios borradores, ya sale en los carteles y Omar lo confirma o corrige en su Validar (no se rechaza); en Perfu/Salón y Proveedores cada rubro, marca, % o proveedor se despliega y se tildan los que se imprimen o pasan a PDF; en Ofertas agrupadas se tildan filas de la tabla.
- PR 110 (5/12): ✏️ "Cargar o editar precio" al escanear (laboratorio y todo artículo con código sin precio), en cada artículo de Elegir uno por uno (Perfu/Salón y Proveedores) y en Ofertas agrupadas. Graba un precio temporal (no vence ni se borra solo), que manda sobre el del Excel en los carteles, y llega al ✅ Validar de Omar: al aprobarlo queda definitivo.
- PR 111 (5/12): los desplegables de Gestión de Precios tienen título fijo y los grupos dibujan sus artículos solo al abrirse. Antes, en el celular, dejaban de responder después del primer toque. En Perfu/Salón, Proveedores y Ofertas agrupadas el orden es búsqueda, código de barras (la misma pistola, con el último escaneado) y "Ver por"; los filtros y "imprimir todo" van abajo. ✏️ "Cargar o editar precio" se ve solo en los artículos sin precio; en los que tienen precio, la opción queda escondida en "⋯". Cada artículo lleva su foto en miniatura, buscada solo por el código exacto.
- PR 112 (5/12): menú de Gestión de Precios. El lector de códigos está directo arriba y, al escanear, abre la lista. Se sacó Ofertas agrupadas y se sumó "📋 Precios que faltan" (informe_precios.cuerpo). Cómo imprimir pasó a un ❓ chico y Notas para Omar a un botoncito; Para revisar va en un desplegable. Cambiar de usuario tiene ícono propio (quien_sos.ICONO_CAMBIO). Un código que no está en las listas trae sus datos de la app y de la web (lector/ficha_codigo.py, código exacto): solo se carga el precio de Zafiro y "Guardar artículo nuevo" lo deja temporal para que Omar lo valide. Germán figura como ROC y la barra de arriba tiene fondo.
- PR 113 (5/12): Gestión de Precios. Un código nuevo se usa una sola vez y va a Validar de Omar. Se sacaron "Crear o editar artículo", "Filtrar e imprimir todo junto" y Word (quedan Imprimir y PDF). El precio regular sale tachado en todos los carteles. "Ver por" activo en violeta; % de mayor a menor; Perfu/Salón sin "Por proveedor". Botón "📦 Toda la línea" (sin código ni $, carteles.es_toda_la_linea) y botón de menú "2️⃣ 2x1" (carteles.va_en_2x1): esos artículos no aparecen en los otros grupos. "Tipo de producto" pasa a "Rubro". "Acciones de proveedores" pasa a "Ofertas Proveedores/Laboratorio" (ícono propio imagenes/iconos/perfume.svg + 💄💅); Perfu/Salón con 🛍️. "🔑 Sistema o Valida" lo ve solo Omar. Textos de ayuda de toda la app detrás de un ❓ chico (textos_ayuda.ayuda_oculta; ojo: no va dentro de otro popover).
- PR 114 (5/12): Trazabilidad descarta sin preguntar los envases ya cargados (mismo GTIN + serie, o repetidos en la misma carga) y solo avisa "Se descartaron X fotos porque ya estaban cargadas en el sistema". Se sacaron Reemplazar/Descartar.
- PR 115 (5/12): Gestión de Precios. Precio grande de todos los carteles en Arial negrita con aire entre números (la letra angosta empastaba el 5 y el 6 en la 3nStar). 2x1: arriba "OFERTA PAGÁS C/U $mitad" (sin tachar) y abajo "2X1 PAGÁS $X". Grupos: uno abierto por vez, fotos pedidas al abrir y ruedita mientras cargan. "Ver por" igual en Perfu/Salón y Proveedores/Laboratorio, con "2️⃣ 2x1" (los 2x1 no aparecen en otros grupos); "Toda la línea" se sacó y esos artículos van al final de cada grupo. Proveedores/Laboratorio con "Por rubro": consultas/Rubros_Proveedores.csv (revisado con la web por EAN y aprobado por Omar) y, si no está, lector/rubros.py por palabras; lo dudoso va a "Otros". "🎟️ Descuentos por laboratorio" (resumen_descuentos.py) en Precios y en Accesos rápidos; los labs sin % cargado dicen "aplica descuento, el % se ve en Zafiro".
- PR 116 (5/12): "🟢 En línea" debajo de "Entraste como": dibujos con nombre de quienes usan la app ahora (en_linea.py, memoria del servidor, se actualiza sola cada 30 s, sale a los 2 min o al tocar Salir) y 👀 Ver quiénes con la lista. "Versión 1.0" chica en el pie (VERSION en app.py).
- PR 118 (7/12): Reportes a Germán: si la planilla de Google está ocupada (APIError), reintenta 3 veces; si sigue, avisa sin borrar lo cargado (registro.con_reintentos / PlanillaOcupada).
- PR 119 (7/12): Imprimir el cartel de precio donde se escanea o busca un código (Asistente, Catálogo y Reportes a Germán): "Imprimir cartel de precio" + PDF de a uno, ✏️ para cargar el precio de Zafiro si falta (temporal, se elige quién), y ➕ para ir sumando a la misma lista de Gestión de Precios con "🧾 Imprimir la lista" (una vez por pantalla, seccion_precios.boton_imprimir / lista_para_imprimir). Mismas reglas de carteles. Sin oferta no aparece nada; Trazabilidad no lo lleva (lo recomendado, Edu no lo cambió). Claves de los botones fijas entre recargas.
- PR 120 (7/12): el Asistente entiende frases sin IA (lector/pedidos_asistente.py). Informes con el título de una opción + día ("faltantes de ayer", "A Registrar", "carteles impresos esta semana", "novedades"): cartel, lista corta y Excel, según lo que ve cada perfil. Atajos: el nombre de un botón ("2x1", "mandar faltante", "abrir archivados", "equipo ti") abre esa opción ya elegida; guardar, imprimir o mandar lo sigue tocando la persona. Con día siempre es informe; los tipos de reporte piden verbo. ❓ con las frases del perfil en Accesos rápidos.
- PR 121 (7/12): el Asistente va primero en los 5 perfiles (perfiles.orden lo pone siempre adelante). Al entrar, la sección del perfil se abre igual, pero la pantalla ya no baja sola: lo primero que se ve es el Asistente.
- PR 122 (7/12): 📋 Vista general en la bandeja de Germán (Sin finalizar, Todos, 👥 Por persona, 🔁 Faltantes repetidos), en A Registrar, Archivados y Lo grabado, todas con el buscador común vista_general.buscador (sin acentos, todas las palabras). Trazabilidad solo para farmacéuticas: el mostrador ve solo lo suyo en Lo grabado ("Todo el equipo" solo en el perfil de Omar).
- PR 123 (7/12): Gestión de Precios: "📋 Vista general" como última opción de Ver por (Perfu/Salón, Proveedores, 2x1), y botón 🗒️ Vistas generales en el menú (Carteles impresos, Por vencer 7 días, Precios que faltan, Descuentos por laboratorio; Borradores y Notas solo Omar). Todas en lista compacta con el buscador común (vista_general.buscador). Son solo para mirar.
- PR 124 (7/12): Asistente. "📋 Vista general de los listados" en Accesos rápidos (Novedades con accesos, Mi semana, Quién entró hoy, Horarios, Médicos e ISSPSE, Vademécums, Psicotrópicos, Obras sociales, Instructivos, Más buscados, Padrones solo mes y cantidad), con vista_general.buscador. Farmacéuticas y Germán ven solo sus listados. La info de trazabilidad en informes, Novedades y Mi semana la ven solo Farmacéuticas y Omar (permiso "farmaceuticas" en ve()).
- PR 125 (7/12): Accesos rápidos del Asistente en una sola grilla por grupos (GRUPOS_ACCESOS en app.py: Precios y ofertas, Medicamentos, Obras sociales y médicos, Personal e instructivos). Al elegir uno se pliega en "🔄 Ver otro" y se ve solo eso, con vista_general.buscador. Se sacaron Más buscados, No encontrados y, para todos, Novedades, Mi semana, Quién entró hoy y Padrones de la lista. La ayuda de médicos/ISSPSE/OSDOP va en el ❓ de Médicos e ISSPSE (textos_ayuda.titulo_con_ayuda deja título y ❓ en un renglón).
- PR 126 (7/12): "📊 Trabajar con Excel" en A Registrar (solo farmacéuticas y Omar), bandeja de Germán y Gestión de Precios: una tabla estilo Excel adentro de la app (trabajar_excel.py, st.data_editor), aparte de las tarjetas. Se tilda o elige (Revisado; Estado, Urgente, Área, Quién lo procesa; Impreso; Borradores Aprobar/Rechazar + precio solo Omar), 💾 Guardar muestra "Vas a aplicar X cambios" y ✅ Confirmar guarda con las mismas funciones de la app, a nombre de quien entró. Antes de guardar vuelve a leer la planilla: lo que otro cambió mientras tanto no se pisa. Destildar, desde las tarjetas. Cada tabla se baja a Excel.
- PR 127 (7/12): cada sección es su propia página (Asistente arriba, solo esa sección y al final dos cuadros con las otras secciones del perfil + 🏠 Menú principal; app.PAGINA / accesos_rapidos_abajo). Al poner la contraseña, primero "¿Quién sos?" con las personas del perfil (perfiles.quienes; Omar y Germán directo): queda fija hasta Salir, "🔄 Cambiar de usuario" y ✏️ arriba, y en las secciones ya no se ven los dibujos. Perfu: Gastón y Analía no ven Precios. Equipo TI y Contactos solo en el menú. Versión 1.1.
- PR 128 (7/12): retoques de "📊 Trabajar con Excel". Botón grande verde. Germán: sin Fecha/Quién lo manda/Puesto/Tipo (todo en "Reporte": "Omar G. 07/12 · Faltante", apellido con inicial), Estado y Reporte fijos al correr la tabla (angostos: Streamlit deja de fijar si pasan el 60% del ancho), ▼ en Estado y Área y "▼ Elegir" en vez de "None". A Registrar: ✔ Revisado primera columna y fija, sin Avisos. "📋 Copiar datos": se elige el renglón y sus datos (serie, GTIN, lote; mensaje, área, quién lo procesa) se copian con un toque. "Bajar esta tabla a Excel" y "Seleccionar todo" más grandes. Pendiente: guardar el orden de columnas que arma cada uno (la tabla de Streamlit no avisa el orden).
- PR 129 (7/12): Gestión de Precios: nombres más grandes en Cómo imprimir, Descuentos por laboratorio, Notas para Omar y Para revisar; "🔀 Ir a otra opción de Precios" al final de cada pantalla (_atajos); 📋 código de barras e ID para copiar con un toque en Elegir uno por uno y en ✏️; arreglo: el escáner le robaba el cursor al precio (los escuchadores de SCRIPT_FOCO quedaban de un cuadro viejo de Streamlit y dejaban de andar; ahora se renuevan en cada recarga) + no roba el cursor si se escribe en otra caja (del hilo del Asistente).
- PR 130 (7/12): 🏠 Menú principal grande al final de cada página y "¿Quién sos?" de entrada centrado y con los dibujos más grandes (todos los perfiles). Versión 1.1.1.
- PR 131 (7/12): "⚙️ Ordenar columnas" en las tablas de Trabajar con Excel: cada persona elige el orden de las columnas y queda guardado en la pestaña "Orden columnas" (registro.guardar_orden / leer_orden, por persona y tabla; vale la última fila). Las dos primeras del orden quedan fijas. Arrastrar columnas en la tabla no se guarda (st.data_editor no informa el orden).
- PR 132 (10/12): Ofertas OTC de diciembre (mail de comercial: 09-12 desde las 16 h al 07-01 inclusive, 254 productos; algunas sucursales todavía esperan el stock). El Excel de comercial se pasa al formato de la app con `herramientas/convertir_ofertas_otc.py` (separa nombre y presentación, limpia laboratorios, 50% = -50% y no 2x1, el tipo de oferta va a la Nota). Sin precios regulares: se cargan con ✏️ (temporal, Omar valida). AZIATOP vino sin código de barras y no se cargó. Las pruebas usan un Excel de ejemplo fijo (tests/datos, variable OFERTAS_OTC_PRUEBA) para no romperse cada mes.
- PR 117 (10/12): instructivo "Día del Empleado Público" (10 % extra, solo lunes 7/12: Cliente/OS 220004174, Plan 1) y `vigencia:` en consultas/Instructivos_Zafiro.md (lector/instructivos.py): antes de la fecha dice "Rige solo el …", el día "Rige hoy" y después el instructivo se oculta solo (el del 7/12 ya está oculto desde el 8/12). `instructivos.buscar(lista, pregunta, hoy)`.
- PR 135 (11/12): Ofertas OTC: la nota de Vale Salud dice "venta libre, para todos los clientes; en Zafiro se valida con los fidelizados de Mi Esquina". Pruebas: el Excel de ejemplo de ofertas se arma solo al correrlas (tests/ofertas_ejemplo.py, variable OFERTAS_OTC_PRUEBA); no se sube ningún Excel de ejemplo. Pendiente: código de barras del AZIATOP 20 mg x 14.
- PR (11/12): botón "🧹 Limpiar" al lado de "Resultados de: …" en el Asistente; borra de una vez el texto y los resultados (la ✕ de la caja sola no alcanzaba con la caja vacía). Opción 1 elegida entre 3.
- PR (11/12): pantalla temporal "Comparar con la web" en ✅ Validar de Omar (comparar_zafiro.py): 85 productos cuyo PVP del Excel de ofertas no coincidía con la lista de Zafiro (consultas/Comparar_Zafiro_Dif.csv), cruzados por EAN exacto con el catálogo web, en 3 listados (Coinciden, Raros o sin precio, Dudosos) y Excel. Zafiro siempre muestra precio sin descuento. Borrar cuando Omar termine.
- PR (11/12): "Carteles a retirar" con un botón por fecha de vencimiento ("Vencen el 12/12", "Vencieron el 07/12", con cantidad); al tocar uno se ve la lista de ese día. Las vencidas se anotan solas en la pestaña "Carteles vencidos" de la planilla (registro.anotar_vencidos / leer_vencidos) y se guardan 30 días, aunque se reemplace el Excel (carteles.retirar_por_fecha). Nota: 10 pruebas fallan igual en main porque falta tests/datos/Ofertas_OTC_ejemplo.xlsx.
- PR (11/12): Gestión de Precios, solo Omar: "📝 Lista a confirmar" (raros, dudosos y OTC sin precio regular, lista_confirmar.py + consultas/Lista_A_Confirmar.csv) y "💲 Productos sin precio" (todo lo vigente sin precio regular, con el precio de Zafiro de arranque o $0, filtro por laboratorio; consultas/Zafiro_Precios.csv). Todo tildado, precio y % editables en la fila, Guardar pasa a la lista final (aprobados, registro.guardar_aprobados). Regla: Zafiro = precio regular real, el descuento aparte; precio fijo del Excel se mantiene y se muestra el % real. Los sin precio ya no salen en Perfu/Salón ni Proveedores; editar precio escondido en "⋯" donde ya hay precio. Antes, pantalla temporal "Comparar con la web" (PR 133).
- PR (11/12): menú de Omar reordenado: Asistente, Gestión de Precios, 📥 Bandeja de entrada (novedades Hoy/Esta semana + ✅ Validar, que salió de Trazabilidad; perfiles.py orden y app.seccion_entrada), Reportes a Germán y Control de trazabilidad. Fondos difuminados con velo crema (opción B de Edu), uno por página: menú principal (frente de la farmacia), Precios, Trazabilidad, Reportes a Germán y Bandeja de entrada (los dos últimos dibujados) en imagenes/fondo_*_b.jpg; Estilo en app.py (FONDO_MENU, _FONDOS).
- PR (11/12): el precio regular de Zafiro sale solo (lector/zafiro.py + consultas/Zafiro_Precios.csv, código de barras exacto): al escanear, en carteles y en el Asistente, para las ofertas que no traen precio propio (decorador con_zafiro en los lectores de ofertas, proveedores y precios). El precio cargado con ✏️ o aprobado manda sobre el de Zafiro; la nota dice "Precio regular de Zafiro (9/12/2026)". "Productos sin precio" queda solo con los que no están en Zafiro ($0). Para probar el lector tal cual: ofertas.leer.__wrapped__().
- 11/12: los fondos no se veían porque .gitignore excluía *.jpg; ahora imagenes/fondo_*.jpg se suben (excepción en .gitignore).
- PR (11/12): cartel de salón con "Oferta válida hasta el dd/mm/aaaa" al pie (Cartel.vigencia; no en proveedores, ni con vencimiento 13/12 que comercial puede extender —carteles.SIN_VIGENCIA_EN_CARTEL—, ni sin fecha de fin). La fecha igual queda en la oferta para Carteles a retirar y Por vencer. Los centavos redondean hacia arriba en la mitad (plata(2283.225) = $2.283,23).
- PR (11/12): Zafiro como base de toda la app: Zafiro_Precios.csv trae los 39.318 códigos con nombre, laboratorio y precio (lector/zafiro.ficha/buscar). El Asistente busca por código o nombre en esa lista y muestra el precio Zafiro y el de Vale Salud; el escáner reconoce los códigos de Zafiro sin oferta; pegar en el Asistente o el escáner busca solo (JS paste, 250 ms).
- PR (11/12): velocidad (hilo "Hacer la app más rápida"): registro.usar_planilla ya no borra el caché de 15 s en cada toque (antes cada toque bajaba toda la hoja Registros); pestañas de Google recordadas 2 min (_pestanas/_hoja_por_titulo; al crear o borrar se refrescan); notas del equipo en caché 15 s; encabezado de Registros verificado una sola vez; anotar_uso y anotar_impresos van en segundo plano en la nube (_en_segundo_plano). Guardar registros y reportes a Germán siguen esperando a Google a propósito. Pendiente: cache_objetos hace deepcopy en cada toque (con la lista de Zafiro de 39 mil es ~0,25 s por lista); medir en la nube.
- PR (11/12): Asistente limpio: sin carteles amarillo/celeste, oferta con % grande, paga y regular tachado y vigencia al último; código e ID en la Ficha; descuento de laboratorio solo si existe; Zafiro_Precios.csv con todos los códigos y fichas (zafiro.ficha/buscar); pegar busca solo; Zafiro_Equivalentes.csv (16 códigos que en Zafiro son el mismo artículo con otro código, lista "🔗 Verificar" en Lista a confirmar); la web trae varios códigos por artículo separados por coma (miniaturas._eans).
- PR (11/12): botón "➕ Agregar artículo" (Precios y, en el Asistente, cuando un código no se encuentra): código, nombre, presentación, laboratorio, precio regular o "unificar con código de Zafiro", oferta opcional y casilla "sin fecha de vencimiento" (genéricos). Entra como temporal (aprobado si lo carga Omar) y el Asistente lo muestra con "✋ cargado a mano" (seccion_precios.formulario_agregar / articulos_manuales).
- PR (11/12): artículo cargado a mano con oferta sale como cualquier oferta (% grande, paga, regular tachado, agregar e imprimir; sin vencimiento = cartel sin "Oferta válida hasta"); si se unifica con un código de Zafiro (de barras o interno, con o sin ceros: Zafiro_Precios.csv ahora tiene la columna id) se oculta la fila repetida de Zafiro y la Ficha muestra el ID.
- PR (11/12): Asistente: los productos solo de Zafiro salen con foto y Ficha (código e ID adentro); los artículos a mano se editan (nombre, presentación, ID de Zafiro) y no muestran "borrador-xxxx"; cartel de precio regular sin oferta ("PRECIO REGULAR" chico y el importe grande, carteles.cartel_de_precio, ESTILO_PRECIO "B") con Imprimir/PDF/Agregar en todo lo que se busca y tiene precio de Zafiro (seccion_precios.boton_imprimir_regular).
- PR (12/12): la búsqueda del Asistente muestra primero Zafiro y los artículos a mano (antes salían al final) y "gen"/"genérico" valen lo mismo; cada resultado de Zafiro tiene "⋯ Editar o cargar oferta" (nombre, código, precio, oferta sin vencimiento, unificar con otro código de barras; seccion_precios.formulario_agregar con valores de arranque).
- PR (12/12): en "⋯ Editar o cargar oferta" del Asistente ya no se pregunta "¿Quién lo carga?": se toma a la persona que inició sesión (avatar elegido); si no eligió avatar, se pide elegirlo antes de guardar
- PR (12/12): la app recuerda el perfil 12 h en la compu o el celular: al entrar queda una ficha firmada con la contraseña del perfil (perfiles.hacer_ficha/leer_ficha) en la dirección (?f=) y en localStorage; si Chrome descarta la pestaña o se corta la conexión, vuelve a entrar sola. Salir la borra; cambiar la contraseña la invalida. Además un latido cada 3 min (/_stcore/health) con la pestaña abierta. Hay que volver a elegir "¿Quién sos?".
- PR (12/12): Sancor ya no se trabaja en la Mitre (lo informó Omar): el Asistente responde ❌ NO (Obras_Sociales_por_Sucursal.csv = todas_menos Mitre, tabla 4.1 de la Base) y el instructivo "Sancor con receta física" dice "Ya no aplica en sucursal Mitre". Pendiente: Omar confirma qué otras sucursales la reciben.
- PR (12/12): el perfil recordado ahora va en una cookie del navegador (trz_ficha, 12 h, st.context.cookies); la ficha en la dirección/localStorage del PR 151 no sobrevivía a cerrar y abrir la app. Salir borra la cookie; después de Salir no se vuelve a leer en esa sesión (ficha_leida). Probado en Chrome real: cierra y abre entra solo; tras Salir pide clave.
- PR (12/12): en las tablas tipo Excel (st.data_editor) al tocar una celda con un código de barras (6 a 14 números) se copia solo con aviso "📋 Copiado" (script SCRIPT_COPIAR v3 en app.py, lee la celda con aria-selected)
- PR 159 (12/12): 2da tanda de ofertas de diciembre (mail de comercial: 15/12 al 03/01 inclusive; el archivo dice 14-12 pero el mail dice martes 15). Reemplaza consultas/Ofertas_Mes_Sucursales.xlsx (fila 1 con la vigencia 15-12 al 03-01; la columna H trae exhibición: punteras y camino de caja) y consultas/Precios_Quincena.docx (304 productos, igual que el Excel). Salen 27 artículos (Rayito de Sol, Felpita, Scott, Always, Tortulan, etc.), entran 6 (Aven y Chicco, Pantene SH/AC x400, Close Up, Smart Sun, Hinds Rosa Plus x250, Palmolive jabón 3x90 al 50%) y cambian 19 precios. Palmolive 3x125 salió y 3x90 entró al 50%: no estaban en el resumen del mail. Las pruebas que usan los archivos reales fijan la fecha en 16/12/2026 (seccion_precios.hoy) y hay que actualizarlas con cada tanda nueva. Ojo: hasta el 15/12 la app no muestra las ofertas de sucursales como vigentes (las anteriores vencen el 13/12).
- PR 159 (13/12): ⚠️ Carteles a retirar: cada vencimiento tiene su botón ("Vencen hoy / Vencieron el 14/12") activo una semana desde que vence (antes 30 días; registro.DIAS_VENCIDOS = 7). Como al cambiar el Excel mensual se pierden las ofertas anteriores, `herramientas/guardar_tanda_anterior.py` guarda la tanda vieja en consultas/Carteles_Tanda_Anterior.csv (se lee con carteles.tanda_anterior) **antes** de reemplazar Ofertas_Mes_Sucursales.xlsx. Ya está cargada la tanda que vence el 14/12 (324 carteles). Las ofertas de sucursales anteriores se extendieron a 14-12 (Edu, 13/12).
- PR (12/12): la cookie del perfil recordado usa SameSite=None; Secure (por si la app va embebida o instalada en el celular) y Salir también borra ?f. Se probó que redirigir desde el iframe a la dirección con la ficha NO anda (el iframe de Streamlit no deja navegar la página). Si en el celular instalado sigue pidiendo clave, falta probar otra vía.
- PR (14/12): las ofertas de sucursales de la tanda anterior valen hasta el 14/12 (antes 13/12), pedido de Edu; la tanda nueva rige desde el 15/12.
- PR 159 (14/12): Gestión de Precios. Se sacó el botón "📋 Precios que faltan" (SIN_BOTON; el informe sigue en Vistas generales y en el atajo del Asistente). Botón nuevo "⏰ Vencen hoy 14/12" / "Vencieron el …" (seccion_precios._vencen; activo una semana) con las vistas de Perfu/Salón (rubro, marca, %, 2x1, vista general, uno por uno) para tildar lo retirado, sin imprimir, más "📃 Lista simple" (LISTA_SIMPLE). Sale de las listas de ahora y de consultas/Carteles_Tanda_Anterior.csv (ahora con rubro, %, precios y desde; lo arma herramientas/guardar_tanda_anterior.py). Botón "📈 Precios que suben" (carteles.suben compara la tanda anterior con la nueva por código; muestra Antes/Ahora y "A partir del …", con Lista simple de segunda opción; visible ±7 días del inicio de la tanda). Las tarjetas de Elegir uno por uno ya no llevan el código en el nombre (está abajo para copiar) y muestran "🗓️ Vigencia: del … al …" debajo del precio; la Vista general muestra la vigencia con 🗓️. Ojo: según el mail también suben Rexona masculino y Dove Deo Fem, pero la app ya los tenía al precio nuevo (correcciones de Omar del 1/12), por eso no salen en "suben".
- PR 159 (14/12): Ofertas_Mes_Sucursales.xlsx ahora trae varias tandas, una debajo de otra: cada una con su fila "vigencia dd-mm al dd-mm" y su encabezado (ofertas.leer_mes cambia las fechas en cada fila de vigencia). Así la tanda vieja (01-12 al 14-12) se ve hoy y la 2da (15-12 al 03-01) arranca sola el 15/12, sin reemplazar el archivo. Para la próxima tanda: agregar sus filas abajo con su fila de vigencia (no reemplazar) y correr herramientas/guardar_tanda_anterior.py para no perder lo que vence. Los que suben de precio se ven desde el 14/12 (±7 días del inicio de la tanda).
- PR (14/12): en el celu de Edu la cookie no llega (ni instalada ni en Chrome). Botón "📲 Entrar sin clave en este celu" (popover junto a Salir): da un link ?f=ficha firmada de 30 días (perfiles.DIAS_ENLACE) que se guarda como favorito o en la pantalla de inicio y entra solo. Es como la contraseña: no se comparte; cambiar la contraseña en Secrets lo invalida. La cookie de 12 h sigue andando en la PC.
