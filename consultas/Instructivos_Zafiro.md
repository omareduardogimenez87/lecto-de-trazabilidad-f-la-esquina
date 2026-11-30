---
archivo: Instructivos_Zafiro.md
uso: instructivos paso a paso del mostrador (Zafiro y páginas de validación). El Asistente los muestra cuando la búsqueda coincide con las "claves".
fuentes: Contexto_Farmacia_La_Esquina.md · Circuito_Real_Mostrador.pdf · Zafiro_Atajos_Mostrador.pdf · Base_Consultas_Mostrador_Mitre.md
actualizado: 2026-11-30
---

# Instructivos del mostrador

Cómo se escribe cada instructivo (para sumar más):
- Un título con `## `.
- Un renglón `claves:` con las palabras que lo encuentran, separadas por coma.
- Un renglón `estado:` con ✅ (verificado) o ⚠️ (a confirmar o incompleto).
- Los pasos numerados (1., 2., 3.). Las notas sueltas van con guion.

## Bono Megalabs (cupón de descuento)
claves: megalabs, mega labs, bono megalabs, cupon megalabs, cupón megalabs
estado: ✅ verificado
1. El bono se valida directo desde Zafiro, como los otros laboratorios.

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
