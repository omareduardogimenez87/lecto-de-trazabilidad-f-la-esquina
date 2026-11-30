---
archivo: Instructivos_Zafiro.md
uso: instructivos paso a paso del mostrador (Zafiro y páginas de validación). El Asistente los muestra cuando la búsqueda coincide con las "claves".
fuentes: Contexto_Farmacia_La_Esquina.md · Circuito_Real_Mostrador.pdf · Zafiro_Atajos_Mostrador.pdf · Base_Consultas_Mostrador_Mitre.md
actualizado: 2026-11-30 (Swiss Medical: circular del 20/11/2026)
---

# Instructivos del mostrador

Cómo se escribe cada instructivo (para sumar más):
- Un título con `## `.
- Un renglón `claves:` con las palabras que lo encuentran, separadas por coma.
- Un renglón `estado:` con ✅ (verificado) o ⚠️ (a confirmar o incompleto).
- Los pasos numerados (1., 2., 3.). Las notas sueltas van con guion.
- Si un documento nuevo reemplaza a uno viejo, se cambia el instructivo y en `estado:` va la fuente y la fecha desde la que rige.
- Claves bien específicas (nombre de la obra social, del bono o del sistema), para que no salga el instructivo de una obra social cuando se busca otra.

## Bono Megalabs (cupón de descuento)
claves: megalabs, mega labs, bono megalabs, cupon megalabs, cupón megalabs
estado: ✅ verificado
1. El bono se valida directo desde Zafiro, como los otros laboratorios.

## Swiss Medical: receta electrónica obligatoria (desde el 1/12/2026)
claves: swiss, swiss medical, swiss receta, ddm, declaracion de dispensa manual, farmalink, trx aprobada, trx aprobada re
estado: ✅ verificado (circular de Swiss Medical del 20/11/2026, rige desde el 1/12/2026)
1. Siempre hacer la **consulta de receta electrónica** y **validar la receta ingresando el número** de receta electrónica.
2. Si la consulta dice **"Receta electrónica NO encontrada"** (no está en Farmalink): validar igual con el número. El validador responde **Trx Aprobada** → adjuntar **copia del PDF con los troqueles** para la presentación y liquidación.
3. Si la consulta **trae todos los datos** (está en Farmalink): validar. El validador responde **Trx Aprobada RE** → **no** hace falta imprimir el PDF; los troqueles se pegan al **comprobante de venta o CAD**.
- **Manuscritas nuevas:** solo para **fórmulas magistrales** o **productos que no están en el Manual Farmacéutico**, autorizadas antes por Swiss Medical (control visual de la farmacia). **No se validan:** se cargan en la **DDM** (Declaración de Dispensa Manual).
- **Manuscritas con fecha anterior al 1/12/2026:** valen 60 días desde la emisión (hasta el **01/02/2027**). Se validan (Trx Aprobada) y se presenta la **receta original con los troqueles** pegados.
- ⚠️ Cualquier otra receta manuscrita con fecha **posterior al 1/12/2026** se debita en la auditoría.
- ⚠️ La circular no dice qué hacer si la validación falla. Antes, para Swiss (forma B), era "IMED y luego modo local": a confirmar con Germán si sigue valiendo.

## Sancor con receta física
claves: sancor, sancor fisica, sancor receta fisica, farma observer, prestadores
estado: ✅ verificado (instructivo de la farmacia)
1. Entrar a la página de Prestadores (Farma Observer) y cargar todos los datos con el token del afiliado.
2. Imprimir la autorización.
3. Armar la hoja aparte: receta pegada en A4, troqueles al frente, observer y sello al dorso.
- ⚠️ Con receta digital el orden puede cambiar (primero Zafiro y después Prestadores): a confirmar.

## Bancarios
claves: bancarios, bancaria, admifarmgroup, admifarm
estado: ✅ verificado (instructivo de la farmacia)
1. Primero validar en la página admifarmgroup.
2. Después cargar todo a mano en Zafiro (modo local) con esos porcentajes.
- ⚠️ De tus notas: casi siempre primero por el validador con receta oficial y ojo con poner bien la provincia.

## Validar directo por Zafiro (PAMI, IOSEP, OSDE, Servicio Social Municipal)
claves: validar, validacion, ctrl+v, zafiro directo, iosep, servicio social municipal
estado: ✅ verificado (instructivo de la farmacia)
1. En "Cliente/OS" elegir la obra social del paciente.
2. Cargar los artículos de la receta.
3. Validar con **Ctrl+V** (también trae la lista de recetas electrónicas).
4. Elegir la forma de pago con **F9** y guardar la venta con **F12**.
- OSDE y OSPE: no se imprime la validación.

## Boreal, OSJERA y OSMATA (validación con firma)
claves: boreal, osjera, osmata, firma validacion
estado: ✅ verificado (instructivo de la farmacia)
1. Validar la receta.
2. Imprimir la validación y que la firme el cliente.
3. Pegar la validación al dorso de la receta (solo el extremo).
- OSJERA: la receta tiene que tener membrete o sello de institución.

## GO Cuotas
claves: go cuotas, gocuotas, cuotas sin interes
estado: ✅ verificado
1. Medio de pago habilitado en todas las sucursales: solo 1 o 3 cuotas sin interés.
- Si falta cartelería, avisar a la cadena.

## Ofertas del mes en Zafiro
claves: cargar ofertas, ofertas zafiro, ofertas automaticas
estado: ✅ verificado
1. Las ofertas ya están cargadas e impactan solas en el sistema: no hay que hacer nada manual en Zafiro.

## Pedido con vale de entrega
claves: vale de entrega, ctrl+e, hacer pedido, encargo
estado: ⚠️ de tus notas
1. En Zafiro, **Ctrl+E** (Vale Ent.) para hacer el vale de entrega del pedido.
2. Después se pide en la página de la droguería.
