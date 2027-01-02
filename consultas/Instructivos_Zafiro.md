---
archivo: Instructivos_Zafiro.md
uso: instructivos paso a paso del mostrador (Zafiro y páginas de validación). El Asistente los muestra cuando la búsqueda coincide con las "claves".
fuentes: Contexto_Farmacia_La_Esquina.md · Circuito_Real_Mostrador.pdf · Zafiro_Atajos_Mostrador.pdf · Base_Consultas_Mostrador_Mitre.md
actualizado: 2026-12-18 (OSFATLYF Luz y Fuerza; antes: SAT,  IOSEP Plan Insulinas, Osprera, OSPE, Municipal, Jerárquicos, OSDOP)
---

# Instructivos del mostrador

Cómo se escribe cada instructivo (para sumar más):
- Un título con `## `.
- Un renglón `claves:` con las palabras que lo encuentran, separadas por coma.
- Un renglón `estado:` con ✅ (verificado) o ⚠️ (a confirmar o incompleto).
- Los pasos numerados (1., 2., 3.). Las notas sueltas van con guion.
- Un instructivo de una obra social sale también en el desplegable "📋 Instructivo detallado" que aparece debajo del cartel al buscarla: el título o las claves tienen que nombrarla.
- Si un documento nuevo reemplaza a uno viejo, se cambia el instructivo y en `estado:` va la fuente y la fecha desde la que rige.
- Si rige solo unos días, un renglón `vigencia:` con la fecha (o "desde al hasta"). Después de esa fecha la app deja de mostrarlo.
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

## Osprera (validación por la página COMPAÑÍA)
claves: osprera
estado: ✅ verificado (manual de la farmacia, página 26)
1. Todas las farmacias validan por la página de **COMPAÑÍA**.
2. En caja se saca la factura y se le hace **firmar al cliente** (debe firmar **la misma persona que firmó la receta**).
3. Después se **pega el extremo superior** de la factura **justo debajo de donde está pegado el observer**.

## OSDE: pañales con autorización (tope de 180)
claves: osde panales, osde pañales, panales osde, pañales osde, osde panal, osde autorizacion panales
estado: ✅ nota de Omar (26/12/2026)
1. Los pañales de OSDE se dan **con autorización** (autorizado).
2. El **máximo es de 180 pañales**: si la receta indica más, el tope igual es **180**.
- ⚠️ A confirmar con Germán: si el tope de 180 es **por mes o por receta**, cómo se pide la autorización y cómo se carga en Zafiro. No se afirma.

## OSPE: tiras reactivas e insulina (planes especiales)
claves: ospe tiras, ospe insulina, ospe insulinas, tiras ospe, insulina ospe, ospe planes especiales
estado: ✅ machete de las farmacéuticas (anotado por Omar, 14/12/2026)
1. Las **tiras reactivas** y la **insulina** de OSPE son de **planes especiales**.
2. Se cargan **directo en Zafiro**.

## Servicio Social Municipal: medicamentos con autorización firmada y sellada
claves: serv social municipal, servicio social municipal, servicio municipal, municipal roacutan, roacutan, isotretinoina, oleofin, orlistat
estado: ✅ machete de las farmacéuticas (anotado por Omar, 14/12/2026)
1. Para estos medicamentos hay que **pedir autorización con firma y sello**:
- **Roacután** (marca de isotretinoína)
- **Isotretinoína**
- **Oleofin** (de Casasco; el vademécum lo lista con la droga orlistat)
- **Orlistat**
2. Se **imprime la primera factura con firma**.
3. En la **parte de atrás de nuestra factura** hay que hacer **firmar y sellar en la obra social**.

## Jerárquicos Salud: recetario digital
claves: jerarquicos, jerarquicos salud, mix rx
estado: ✅ machete de las farmacéuticas (anotado por Omar, 14/12/2026)
1. El recetario digital es **solo Mix Rx** (formato tipo Recetario Solidario).
2. Si es un recetario digital del **Colegio de Médicos**, tiene que traer **sí o sí el sello original del médico**.

## OSDOP: qué recetas se aceptan
claves: osdop receta, osdop recetario, osdop recetario oficial, osdop recetario digital
estado: ✅ machete de las farmacéuticas (anotado por Omar, 14/12/2026)
1. Solo se acepta **recetario oficial** o **recetario digital** (no escrito).
- Lo demás de OSDOP sigue como está en la base (el cliente firma la factura).

## OSPIF e IOSFA: no se reciben, salvo alto costo y planes especiales
claves: ospif, iosfa
estado: ✅ machete de las farmacéuticas, anotado por Omar (14/12/2026; la excepción de alto costo y planes especiales, 26/12/2026)
1. La Mitre **no recibe OSPIF ni IOSFA**.
2. La única excepción son los medicamentos de **alto costo** y los **planes especiales**.
- ⚠️ A confirmar con Germán: cómo se validan y se cargan esos casos de alto costo y planes especiales. No se inventa.

## IOSEP: Plan Insulinas por FarmaObserver (desde el 17/12/2026)
claves: iosep insulinas, iosep insulina, insulinas iosep, insulina iosep, plan insulinas, plan iosep insulinas, santiagomed, santiago med, opf, farmaobserver, iosep coseguro, coseguro credito iosep, complemento iosep, iosep producto no reconocido, cierre iosep insulinas, factura iosep insulinas
estado: ✅ comunicado del Colegio Farmacéutico, versión actualizada del 19/12/2026 (reemplaza al del 16/12) · la Mitre está adherida (confirmado por Omar, 17/12/2026)
vigencia: desde 17/12/2026
resumen:
- Validar en **FarmaObserver** (IOSEP Santiago del Estero – Plan Insulinas) con el **N° de afiliado**; elegir la receta de insulina.
- **Obligatorio:** cargar el complemento **"Plan Insulinas Coseguro Crédito Iosep"** al validar. La validación **no se puede revertir**.
- Las insulinas llegan por el Colegio: **llamar al paciente**; el **OPF se imprime solo al entregar** y se completa con sus datos.
- **No cobrar nunca** el monto a cargo del afiliado en la farmacia. Si da "PRODUCTO NO RECONOCIDO": elegir uno con **tilde verde**.
- Al cierre: **cierre de presentación** (plan y coseguro) con solo lo retirado, y **factura al Colegio $15.000 por receta**.
detalle:
**Validar la receta**
1. El paciente se presenta con su **carnet**.
2. En **FarmaObserver** elegir el convenio/plan **IOSEP Santiago del Estero – Plan Insulinas** e ingresar el **número de afiliado**.
3. En el recuadro **"Consultar recetas electrónicas del afiliado"** aparecen las recetas disponibles para retirar.
4. Seleccionar la receta de insulina y **validarla**.
5. Al validar, abajo aparece **Complementos**: hay que cargar **obligatoriamente** el complemento **"IOSEP Santiago del Estero – Plan Insulinas Coseguro Crédito Iosep"**.
- Con la validación termina el pedido. Reemplaza al recetario de **SantiagoMED**, que convive un tiempo.
- Si da el error **"PRODUCTO NO RECONOCIDO"**: doble clic en la casilla del producto y elegir uno de los habilitados (**tilde verde** = tiene cobertura). Confirmarlo con el afiliado. Los OPF **no se pueden anular**: si necesita otra marca por recomendación médica, que llame al **Centro de Calidad de Vida de IOSEP** o use la **APP IOSEP**.

**Qué pasa al validar (se generan 2 OPF: el del plan y el del coseguro)**
- **A. Requiere coseguro:** el primer OPF sale con un monto a cargar y el segundo (coseguro) con a cargo del afiliado de **$0**.
- **B. Se aprueba al 100 %:** se aprueba el OPF del plan y se rechaza el coseguro. No hay que hacer nada más.
- **C. Se rechazan el plan y el coseguro:** el afiliado debe comunicarse con el **Centro de Calidad de Vida** en Casa Central de IOSEP o por la **APP IOSEP**.

**Recepción y entrega**
6. Las insulinas llegan **por el Colegio Farmacéutico**, en los plazos del convenio y según disponibilidad.
7. Cuando llegan, **llamar al paciente** para entregárselas.
8. Para entregar, FarmaObserver genera un **OPF**: se imprime **solo al momento de la entrega** y el paciente (o el tercero que retira) completa sus datos al pie. Si se aprobaron plan y coseguro, se completan **los dos OPF** y el **remito**.

**Qué se presenta al Colegio**
- El **OPF** (o los dos, si hubo coseguro) completo con los datos del paciente o del tercero.
- El **remito** que vino con las insulinas, también completo.
- Las **carátulas de los cierres** (plan y coseguro), impresas desde FarmaObserver.
- La **factura de las dispensas a nombre del Colegio Farmacéutico**: **$15.000 por receta** dispensada. Si la receta tiene plan y coseguro, se factura **una sola vez**. El plan se incluye en la planilla de cierres de obras sociales.

**Cierre de la presentación (FarmaObserver)**
1. Menú lateral → **Cierre de presentación**.
2. Completar obra social, plan y la fecha hasta la que se incluyen las recetas.
3. Incluir **solo las insulinas ya retiradas**: las que el Colegio no despachó o el paciente no retiró se **excluyen**.
4. Repetir para **IOSEP – Plan Insulinas** y para el **coseguro**.
5. Imprimir las **carátulas** desde el menú lateral.

**Ojo**
- **Solo insulinas:** si aparece otra medicación o un insumo, no se puede validar en este plan.
- **Cobertura menor al 100 %:** el monto a cargo del afiliado **no se cobra en la farmacia bajo ningún concepto**. El coseguro se resuelve con el complemento obligatorio.
- **La validación no se puede revertir.**
- **Paciente sin insulinas cargadas:** que consulte su esquema en la **APP IOSEP** o vaya al **Centro de Calidad de Vida** en Casa Central de IOSEP.

## IOSEP: Plan Materno (mostrar la autorización con la fecha de vigencia)
claves: iosep materno, iosep plan materno, plan materno, materno infantil, plan materno iosep
estado: ✅ notas de Omar (23/12/2026) · falta qué cubre y qué se presenta
1. El afiliado tiene que **mostrar sí o sí la autorización** del plan materno, **con la fecha de vigencia del plan**.
2. Sin la autorización con la vigencia a la vista, no se avanza con la dispensa.
3. La validación es **directa por Zafiro** (confirmado por Omar, 23/12/2026): en "Cliente/OS" la obra social, cargar los artículos y validar con **Ctrl+V**.
- ⚠️ A confirmar con Germán: qué cubre el plan materno y qué más hay que presentar después. No está cargado y no se inventa.

## SAT (SATSAID): recetario oficial y avisos por afiliado
claves: sat, satsaid, sat sgo, recetario sat, recetario oficial sat
estado: ✅ aviso de SAT que pasó Germán (ROC) el 17/12/2026 · Omar confirmó que el aviso es solo para ese afiliado
1. SAT puede **avisar de un afiliado puntual** que **solo puede recibir el recetario oficial de SAT**. Vale **solo para ese afiliado** (no para todos los de SAT).
2. Con ese afiliado: se entrega **únicamente lo que está dentro del recetario**, y se saca **en cuenta corriente**. **Lo que no esté en el recetario no se le entrega**: ni perfumería ni medicamentos.
3. Los afiliados con aviso los pasa **Germán por el grupo del equipo**: **no se cargan en la app** (ni nombre ni CUIL).
4. El **recetario oficial de SAT** es el **SATSAID, Serie "B"**, con número impreso. Trae lugar para los **Rp**, tamaño y cantidad de envases, precio unitario e importe; el **médico** (nombre y matrícula); la **farmacia** (nombre o sello y firma); la **firma del beneficiario**; y los totales: **total de la factura**, **a cargo del beneficiario** y **a cargo de S.A.T. Sgo.**. Hay que **adjuntar los troqueles**.
- ⚠️ Falta confirmar el convenio y cómo se valida SAT en la Mitre (no se cargó porque no se informó).

## OSFATLYF (Luz y Fuerza): validar en Mis Validaciones y cargar local
claves: osfatlyf, luz y fuerza, luz fuerza
estado: ✅ indicación de Omar (18/12/2026)
1. **Primero** se valida en **Mis Validaciones**, con el convenio **(33) OSFATLyF (Luz y Fuerza)**.
2. **Después** se carga en **Zafiro, en modo local**.
3. Vale para **todos los planes**.
- Se **fuerzan los %** (ver la tabla de forzar descuento de la base).

## Sancor con receta física
claves: sancor, sancor fisica, sancor receta fisica, farma observer, prestadores
estado: ⛔ Ya no aplica en sucursal Mitre (informado por Omar el 12/12/2026)
⛔ **Ya no aplica en sucursal Mitre**: la Mitre dejó de trabajar con Sancor. Vale para las sucursales que sí la reciben (a confirmar).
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
- ⚠️ Excepción (diciembre 2026): las acciones de proveedores de las solapas **«Valida»** no las descuenta el sistema solo. Ver **Acciones de proveedores: Sistema o Valida**.

## Acciones de proveedores: Sistema o Valida (diciembre 2026)
claves: acciones de proveedores, proveedores, sistema o valida, valida, avanter, loreal, lrp, vichy, cerave, isdin, cetaphil, andromaco, fisioderm, bago, bagovit, revlon, caviahue, siscom, accurato, hawaiian tropic, bhul
estado: ⚠️ a confirmar cómo se valida (Excel de acciones de proveedores de diciembre, 1/12/2026)
1. Buscá el producto en el Asistente: la ficha dice el % y cómo se aplica.
2. **💻 Sistema** (Loreal, Bhul/Hawaiian Tropic, Accurato, Revlon, Siscom, Caviahue): el descuento lo hace Zafiro solo.
3. **🔑 Valida** (LRP, Vichy, CeraVe, Isdin, Cetaphil, Andrómaco, Fisioderm, Bagovit): hay que validarlo. La solapa de Cetaphil dice "validadas por Avanter" y la de Bagovit "EDVS Avanter".
- ⚠️ El Excel no explica los pasos para validar: a confirmar con Germán.
- Algunas acciones cambian en la semana: LRP, Vichy y CeraVe tienen descuentos distintos del 1 al 13, del 14 al 20 y del 21 al 30; Isdin tiene "Especial Navidad" del 14 al 20. La app muestra la que vale ese día.
- Las de Isdin "SOLO ECOMMERCE" (Eryfotona) no son para el mostrador.

## Combos de regalo en cajas navideñas (diciembre 2026)
claves: combos, combo, cajas, caja navideña, cajas navideñas, regalo, regalos, navidad, armar combo, papel de seda, cintas, tarjetas
estado: ✅ verificado (mail de comercial de diciembre 2026)
1. Desde el martes 1 de diciembre cada sucursal recibe cajas personalizadas, cintas, papel de seda y tarjetas de felicitación.
2. Cada sucursal arma sus propios combos con el stock que tenga: maquillaje, dermocosmética, dermomasivo, regalería y otras categorías.
3. Usar **solo las cajas** que mandan: **no usar bolsas de celofán**.
4. Elegir y combinar con criterio: aprovechar el tamaño de la caja y que quede atractivo y equilibrado.
- Comercial mandó una imagen de referencia de cómo tienen que quedar.

## Día del Empleado Público: 10 % extra acumulable (solo lunes 7/12/2026)
claves: empleado publico, empleados publicos, dia del empleado publico, recibo de sueldo, plan 10, 10% adicional, 220004174
estado: ✅ circular de comercial (5/12/2026), probada en Zafiro
vigencia: 07/12/2026
1. Pedir siempre el **recibo de sueldo** para acreditar que es empleado público.
2. En Zafiro, en **Cliente/OS** cargar **220004174 EMPLEADOS PUBLICOS** y en **Plan** el **1 (Plan 10% Adicional)**. Está creado como obra social-bono para que se sume a las ofertas.
3. Cargar los productos. En la columna **Promo/Dto.** sigue la oferta que tenga (ej. "OFERTAS DICIEMBRE 40%") y en **Cob.(%)** aparece el **10**. El 10 % queda en **OS/Convenio Cliente** de la forma de pago.
4. Cobrar con cualquier medio de pago habitual: tarjetas de crédito, débito y efectivo, con la financiación de siempre.
- **Entra:** todo el salón comercial (perfumería) y **OTC**.
- **No entra:** medicamentos éticos, genéricos, descartables, alto costo ni productos con cobertura de obra social.
- **No se acumula** con las promos de **50 %** ni **2x1**, ni con obras sociales, **bonos** de laboratorio ni **Vale Salud**. Con el resto de las ofertas vigentes sí se suma.
- La comunicación va dirigida solo a empleados públicos.
- ⚠️ A confirmar con Germán: en la prueba quedaron cargados también un profesional y "Receta 1" con validación Normal. No está claro si hace falta completar esos campos o si alcanza con la obra social y el plan.

## Servicio Penitenciario Federal: validar en SINVAL
claves: servicio penitenciario federal, penitenciario, spf, sinval, sin val
estado: ✅ confirmado por Omar (18-19/12/2026)
1. Primero se valida en la plataforma **SINVAL**: https://sinval.ddaval.com.ar/
2. Convenio **Compañía** (receta manuscrita).
3. Número de afiliado: el del carnet tiene 7 dígitos y termina en "00". En SINVAL se escribe **00** adelante, los primeros dígitos, y los **2 últimos** después de una barra "/". Ejemplo inventado: carnet 1234500 → **0012345/00**.
- Formato confirmado por Omar (19/12/2026). Nota: no se aclaró si los 2 últimos dígitos cambian en un familiar.
- ⚠️ A confirmar con Germán: el resto del paso a paso dentro de SINVAL y cómo se carga después en Zafiro.

## Promo MODO 50 % con Tarjeta Sol (solo perfumería y OTC)
claves: tarjeta sol, promo modo, modo 50, reintegro modo, modo 50%
estado: ✅ aviso de la farmacia (21/12/2026): activo desde ese día, el cliente lo ve reflejado en su resumen
vigencia: desde 21/12/2026
1. El cliente paga con **MODO**, en **1 pago**, con la **Tarjeta Sol**.
2. Reintegro del **50 %** que le llega al cliente en su resumen (no es un descuento en caja).
3. **Tope de reintegro: $30.000.** **Compra mínima: $100.000.**
- **Entra:** solo **perfumería** (incluye **OTC**).
- Con la compra mínima de $100.000 el 50 % ya llega al tope, así que el reintegro máximo es de $30.000 (cuenta nuestra, no figura en el aviso).
- ⚠️ A confirmar con Germán: hasta qué fecha vale, qué días rige y si se acumula con las ofertas del mes y otros descuentos. El aviso no lo dice.
- Cualquier duda: consultar a quien mandó el aviso.

## UOCRA - OSPECON (Construcción): autorizaciones por expediente (Lafken)
claves: uocra, ospecon, construccion, lafken, expediente, autorizacion expediente
estado: ✅ comunicado de Lafken (auditoría) a las farmacias, escaneado el 22/12/2026 · el escaneo no trae fecha de emisión
1. La obra social avisa por **SMS o email** al afiliado cuando su **autorización (expediente)** fue aprobada. Con el aviso **no hace falta** que traiga el mail ni la autorización impresa (si la trae impresa también vale).
2. Alcanza con que el afiliado **muestre el número de expediente** desde el celular o lo lleve **escrito en la receta**.
3. Ese **número de expediente se ingresa en el validador como número de receta** y se valida la medicación autorizada.
4. La validación **online en "Mis Validaciones" es obligatoria**.
5. La **receta puede ser digital, pero tiene que estar impresa**: ahí se pegan los **troqueles** y se hace firmar la **conformidad**, en esa única hoja.
- **No rechazar recetas ni mandar al afiliado de vuelta al centro médico**: la medida es para agilizar y usar menos papel.
- Consultas: Lafken (011) 5263-8939 internos 202-214 · contrataciones@lafken.com
- ⚠️ A confirmar con Germán: la base decía "Zafiro (n° receta 999)" y este comunicado pide validar por **Mis Validaciones**. Falta saber si Zafiro se sigue usando después y para qué.

## Vales de entrega de las fiestas: cronograma de envíos (23 al 28/12/2026)
claves: vales, cronograma de vales, operatoria de vales, envio de vales, vales fiestas, vale de entrega navidad
estado: ✅ comunicado compartido por Omar (23/12/2026) · el aviso no dice de qué droguería es: ⚠️ a confirmar con Germán
vigencia: 23/12/2026 al 28/12/2026
Para que organicen bien los envíos, tené en cuenta este cronograma:
1. Vales generados **hasta el miércoles 23/12 a las 19:00 hs** → llegan el **jueves 24 por la mañana**.
2. Vales generados **hasta las 11:00 hs del jueves 24** → llegan recién el **sábado 26**.
3. Vales generados **después de las 11:00 hs del jueves 24** → **se envían el lunes 28 por la mañana** y se reciben **esa misma tarde**.
- Para hacer el vale en Zafiro: **Ctrl+E** (ver "Pedido con vale de entrega").
- ⚠️ A confirmar con Germán: de qué droguería/proveedor es este cronograma, y si el viernes 25 y el domingo 27 no hay envíos (el aviso no lo aclara).

## Convenio con Central Córdoba (socios): descuentos
claves: central cordoba, club central cordoba, socio central cordoba, convenio central cordoba, cacentralcordoba
estado: ⚠️ hoja de la farmacia pasada por Omar (26/12/2026), sin fecha y gastada: a confirmar con Omar y Germán que siga vigente
resumen:
- **Perfumería 10 %** · **medicamentos sin obra social 15 %** · **con obra social 10 %** (**con PAMI no hay**).
- En medicamentos el descuento va sobre el **neto que queda después de la obra social**.
- **No aplica** en productos en oferta; **solo contado o débito**.
- El socio **acredita con tarjeta o DNI** y hay que **verificar la cuota al día** en la web del club (por DNI).
- ⚠️ A confirmar con Germán: cómo se carga en Zafiro y si el convenio sigue vigente.
detalle:
**Cuánto se descuenta**
1. **Perfumería:** 10 % en todos los productos.
2. **Medicamentos sin obra social:** 15 %.
3. **Medicamentos con obra social:** 10 %, **excepto PAMI** (con PAMI no hay descuento).
- **La cuenta en medicamentos:** el descuento se aplica sobre el **monto neto que queda después de la obra social (o prepaga)**, no sobre el precio de lista. Ejemplo inventado: medicamento de $10.000 con obra social que cubre el 40 % → el socio paga $6.000 → el 10 % se calcula sobre esos $6.000 ($600) → paga **$5.400**.

**Cuándo NO se aplica**
- Si el producto **está en oferta**, no se aplica el descuento del convenio.
- Solo se aplica pagando en **efectivo (contado) o con tarjeta de débito**.

**Antes de descontar**
4. El socio tiene que **acreditar que es socio** mostrando su **tarjeta de identificación o el DNI**. El beneficio es **personal e intransferible**.
5. **Verificar que esté al día con la cuota:** entrar a la página del club (https://cacentralcordoba.com/#/loginautogestion), poner el **DNI del socio** y ver si figura con alguna cuota vencida. Si tiene cuota vencida, **no está al día y no corresponde aplicarle los descuentos**.
- ⚠️ A confirmar con Germán: cómo se carga el descuento en Zafiro (qué plan o bono se usa) y si sigue vigente el convenio. No se inventa.

## Cuentas corrientes de entidades agrupadoras: día de cierre y orden de compra
claves: cuenta corriente, cuentas corrientes, entidades agrupadoras, orden de compra, cierre de cuenta corriente, edese, hamburgo, enrese, produnoa, utepse, utefarma, apops, clinica yunes, moemf, recursos hidricos, gremio jubilados, gremio municipal, sindicato ospes, dir asunt int, dimol, dimol srl
estado: ⚠️ tabla impresa de la farmacia pasada por Omar (26/12/2026), sin fecha; la foto está cortada a los costados (ver las notas con ⚠️)
resumen:
- Cada entidad tiene su **día de cierre** y se trabaja **con o sin orden de compra** (mirar la tabla del detalle).
- **DIMOL SRL:** día 25, solo con DNI, **límite $25.000**.
- **UTEFARMA:** solo en Esquina I y Esquina II; el resto de las entidades, en todas las sucursales.
- **APOPS:** copia de la receta + ticket facturado, se envía todos los días a Administración.
- ⚠️ Hay notas a mano y papelitos cortados sin confirmar (ver el detalle).
detalle:
**Día de cierre de cada cuenta corriente y cómo se trabaja**
- **Día 10:** Poder Judicial: **sin orden de compra**.
- **Día 15:** SAT: **con orden de compra para medicamentos** · EDESE: sin orden de compra · Hamburgo: sin orden de compra · Sindicato OSPES: con orden de compra.
- **Día 20:** Dir. Asunt. Int.: sin orden de compra · ENRESE: sin orden de compra · Col. Bioq.: sin orden de compra · MOEMF: con orden de compra (Fernández) · Recursos Hídricos: con orden de compra.
- **Día 25:** **DIMOL SRL** (nota a mano de la farmacia, no figura en la tabla impresa): cuenta corriente para **afiliados cargados en el sistema**, **medicamentos y perfumería**, **sin orden ni autorización: solo con el DNI**. Tiene un **límite de compra de $25.000** (confirmado por Omar, 26/12/2026).
- **Día 26:** Produnoa: con orden de compra.
- **Último día del mes:** Gremio Municipal: con orden de compra · Gremio Jubilados: con orden de compra · UTEPSE: con orden de compra · **UTEFARMA: solo se acepta en Esquina I y Esquina II** · Clínica Yunes: sin orden de compra · **APOPS:** se hace **copia de la receta** y se **adjunta el ticket facturado**; se envía **todos los días a Administración**.
- **Todas estas entidades se aceptan en todas las sucursales, excepto UTEFARMA** (solo Esquina I y Esquina II).
- Con la **orden de compra**, el cliente la presenta antes de facturar. En los papelitos pegados al costado de la tabla (Produnoa, Gremio Municipal y Gremio Jubilados) dice que el cliente **se acerca a pedir presupuesto y luego presenta la orden de compra** para que se facture; para Produnoa aclara de qué entidad es la orden.
- ⚠️ A confirmar con Omar: los papelitos están cortados en la foto; falta leer el final de cada uno (sobre todo de qué entidad tiene que ser la orden de Produnoa) y confirmar a cuáles de las tres aplica el texto del presupuesto.
- ⚠️ A confirmar con Omar (notas a mano, no cargadas como seguras): UTEPSE trae a mano un "solo Esq 1 y Esq 2" que contradice el pie (todas menos Utefarma); una nota a mano debajo de Gremio Municipal (parece "SUDEM"); una nota a mano sobre Unión Personal y sucursales y otra sobre TARMET; y arriba, cortado, algo sobre "...PCN" con cualquier obra social.

## Pedido con vale de entrega
claves: vale de entrega, ctrl+e, hacer pedido, encargo
estado: ⚠️ de tus notas
1. En Zafiro, **Ctrl+E** (Vale Ent.) para hacer el vale de entrega del pedido.
2. Después se pide en la página de la droguería.

## Ortega Camiones: cuenta corriente de empleados (desde el 1/1/2027)
claves: ortega camiones, ortega, ortega camion, convenio ortega, cuenta corriente ortega, 460004525
estado: ✅ circular de obras sociales (obrassociales@fesquina.com.ar, 29/12/2026 13:30) pasada por Omar · tope, descuento y documento de identidad: sin datos, consultar
vigencia: desde 01/01/2027
1. **Qué es:** a partir del **1 de enero de 2027** los empleados de Ortega Camiones pueden retirar **en cuenta corriente** **perfumería y medicamentos, con y sin obra social**.
2. **Ya está cargada en el sistema** como **Ortega Camiones (460004525)**, con **todos los afiliados cargados**. Si consultan por un afiliado que no figura, se comunican al **385-5860901**.
3. **Siempre validar la identidad** de la persona y **pedir la firma de las facturas** (así se evitan reclamos).
4. **Cierre:** en **cada sucursal, el último día del mes**. Se envía **con los comprobantes firmados a Auditoría**, que hace un segundo control y lo manda a Ortega Camiones para el cobro.
- ⚠️ A consultar (la circular no lo dice): si hay **tope de compra**, si hay **descuento** y **qué documento** se pide para validar la identidad. No se inventa.
- ⚠️ Antes del 1/1/2027 todavía no rige: no cargar compras en esta cuenta.
- Es información interna de la farmacia (no va en el link de Clientes).

## Omint: se recibe, validación directa por Zafiro
claves: omint
estado: ✅ confirmado por Omar (30/12/2026): se recibe y se valida directo por Zafiro · el resto son los pasos generales de la forma B, sin confirmar para Omint
1. **Omint se recibe** en la Mitre y se **valida directo por Zafiro** (confirmado por Omar, 30/12/2026).
2. ⚠️ A confirmar con Germán: si valen para Omint los pasos generales de la forma B de la base (en "Cliente/OS" elegir la obra social, cargar los artículos, validar con **Ctrl+V**, elegir pago con **F9**, guardar con **F12** y abrochar la factura al frente). No hay un instructivo propio de Omint que los respalde.
- Si la validación falla, la base indica como respaldo **IMED** (y luego modo local): ⚠️ sin confirmar para Omint.
- ⚠️ A confirmar con Germán: porcentaje de descuento, tipo de receta que acepta (papel, digital, manuscrita) y documentación que hay que pedir. No se inventa.

## Carteles de precio: qué cartel va en cada lugar (manual de Comercial)
claves: carteles de precio, cartel de precio, manual de carteles, carteles de oferta, formato 8, formato 11, puntera, punteras, isla, islas, bochas, saliente, salientes, flecha verde, camino de caja, portaprecio, sin mi esquina, control de carteles
estado: ✅ manual de Comercial enviado a todas las sucursales (mail de obras sociales compartido por Germán ROC, 31/12/2026), para unificar cómo se señalan las ofertas y cómo se coloca el precio regular · el mail no dice desde qué día rige: ⚠️ a confirmar con Germán
resumen:
- **Un solo cartel por precio, igual en toda la cadena.** Comercial arma los precios y manda el PDF; la sucursal **imprime al 100 % y coloca sin modificar**; el ROC controla.
- **Precio regular:** góndola y punteras = **formato 8 recortado** (4,6 x 3 cm); ganchos = **formato 11** (7 x 3,4 cm). Ningún otro.
- **Toda oferta es con "mi esquina"** y muestra los dos precios: el de oferta grande y el regular como **"SIN MI ESQUINA: $..."**, con centavos, igual al de la caja y con fechas **"(DESDE EL ... AL ...)"**.
- **Papel blanco y letra negra.** Lo único amarillo es el cartel de 2x1. Nada escrito a mano, tachado ni armado por la sucursal.
- Si el precio del cartel no coincide con la caja o falta uno: **avisar a Comercial**, no armarlo. Al vencer la oferta: sacar cartel, salientes y marco y poner el regular.
detalle:
**Quién hace qué**
- **Comercial** arma los precios y los manda en PDF · **Sucursal** imprime las ofertas del PDF y los precios regulares del sistema, al 100 %, y los coloca sin modificarlos · **ROC (gerente de sucursal)** controla los precios y carteles de su sucursal · **Control de gestión y Comercial** controlan con auditorías.

**Qué cartel va en cada lugar**
- **Góndola y ganchos:** regular = formato 8 (góndola) o formato 11 (ganchos). Oferta con %: marco mi esquina + saliente rojo + cartel. Oferta de precio fijo: marco mi esquina + cartel. 2x1: marco mi esquina + saliente 2x1 + cartel.
- **Camino de caja:** igual que en góndola (cajones como los estantes, ganchos como los ganchos). Los cajones de arriba necesitan portaprecio: si no tienen, se pide uno adhesivo a Comercial. No se pegan papeles sobre el acrílico ni sobre el frente del cajón. El saliente con el % nunca va sobre la etiqueta regular: siempre con el cartel de oferta.
- **Saliente vertical:** regular no lleva. Con %: saliente **rojo con el %** (el mismo % que el del cartel; si cambia el descuento se cambian los dos). Precio fijo y 2x1: **flecha verde** ("Aquí oferta" en góndola, "Oferta exclusiva mi esquina" en puntera). Uno por oferta y por estante, al lado de su cartel; no reemplaza al cartel, no tapa el de otro producto y no va en productos regulares. Al vencer la oferta se saca junto con el cartel; si está roto o despintado se pide el cambio a Comercial.
- **Puntera, arriba:** regular = cartel "siempre de tu lado" (sin flechas de oferta); oferta con % = cartel rojo con el %; precio fijo = hoja **A4 blanca** con el precio, horizontal, recortada a **28,5 x 17,5 cm**; 2x1 = cartel amarillo de 2x1. Con productos de distintos precios: arriba el cartel de oferta sin precio y cada precio en su estante. **Todos los estantes llevan cartel**, también el de abajo, con los mismos carteles que en góndola.
- **Islas (bochas):** hoja blanca de **17,5 x 10 cm** con el precio (lleva toda la información porque no hay estante); con % y 2x1 se suma el cartel rojo con el % o el amarillo de 2x1. En % y 2x1 lo más grande es el descuento; en precio fijo y regular, el precio. Una isla lleva un solo producto o una línea con el mismo precio. Con precio regular no se usa "Aquí oferta".

**Cómo es cada cartel de oferta (estante, cajón y gancho)**
- Cartel de 6 x 3,2 cm dentro del **marco verde**, apoyado a la izquierda para que el pin no tape los centavos.
- **Con %:** el % va solo en el saliente rojo; el cartel lleva "SIN MI ESQUINA" y el precio de oferta. **Precio fijo:** va sin saliente rojo. **2x1:** el precio grande es el de cada unidad llevando dos, siempre con **"c/u"** ("LLEVA 2 X $... c/u"); "SIN MI ESQUINA" es el regular de una unidad.

**Lo que no se cambia**
- El % se escribe **"-40%"**, nunca "40%OFF" ni "40%DTO". El precio va completo, con centavos, igual al de la caja. Un producto regular no lleva marco verde, saliente ni flecha de oferta. Ningún producto queda sin precio y el nombre del cartel es el del producto que tiene al lado. El formato 5 y cualquier otro no se usan más.

**Si algo está mal**
- El precio del cartel no coincide con la caja: avisar a Comercial en el momento y esperar el PDF corregido. Falta un cartel o un precio: pedirlo a Comercial, no armarlo. Se venció la oferta: sacar cartel, salientes y marco y poner el regular (formato 8 u 11).

**Control de carteles (lista del manual)**
- Todos los productos tienen precio; regulares en formato 8 recortado y 11; el precio es igual al de la caja (probar 10 productos); sin papeles de color, tachados ni escritos a mano.
- Ofertas: marco mi esquina, "SIN MI ESQUINA" y precio de oferta, fechas vigentes, el % del saliente coincide con la cuenta, el pin no tapa los centavos, los 2x1 dicen "LLEVA 2 X $... c/u".
- Punteras, islas y camino de caja: el cartel de arriba coincide con los estantes, todos los estantes con cartel, cada isla con su hoja de 17,5 x 10 cm, cajones de arriba con portaprecio, regulares sin carteles ni flechas de oferta.
- ⚠️ A confirmar con Germán: desde qué fecha rige el manual y si la Mitre ya tiene el formato 8 y el 11 disponibles en el sistema.

## Cómo recortar el formato 8 (precio regular de góndola)
claves: formato 8, recortar formato 8, cortar formato 8, corte formato 8, instructivo de corte, recorte formato 8
estado: ✅ instructivo de corte enviado por Comercial junto con el manual de carteles (mail compartido por Germán ROC, 31/12/2026)
El formato 8 es el **precio regular oficial de góndola**. Sale del sistema con un recuadro de **4,9 x 3,4 cm** y hay que recortarlo para que entre en el estante: queda de **4,6 x 3 cm**.
1. **Arriba:** apenas por debajo de la línea del recuadro.
2. **Abajo:** justo debajo del número del código de barras. Se corta todo el renglón **"Precio sin impuestos nacionales"**, con su importe.
3. **Izquierda:** por dentro de la línea del recuadro.
4. **Derecha:** por dentro de la línea del recuadro.
- **Tiene que quedar:** precio de venta, descripción del producto, barras y número del código de barras.
- **Se corta:** el renglón "Precio sin impuestos nacionales" con su importe y las líneas del recuadro.
- **No recortar** las fechas ni el número interno del costado: salen pegados a las barras y se cortaría el código.

## PAMI: pedir y registrar el DNI de quien retira (Resolución 638/2026, desde el 1/1/2027)
claves: pami dni, dni pami, pami tercero, pami retira, pami autorizacion, pami delegacion, pami token, mi pami, token mi pami, registro de autorizados, resolucion 638, quien retira
estado: ✅ circular interna pasada por Omar (2/1/2027) sobre la Resolución 638/2026 de PAMI, vigente desde el 1/1/2027 · el validador de PAMI se actualiza de forma escalonada, con período de transición hasta el 30/6/2027
vigencia: desde 01/01/2027
resumen:
- **Primer paso obligatorio en mostrador y por WhatsApp:** pedir y registrar el **DNI de la persona que retira**, sea el titular o un tercero.
- **Retira el titular:** su **DNI** y su **credencial PAMI vigente** (física o digital de Mi PAMI). Si no usa celular, valida igual con su DNI.
- **Retira un familiar o tercero:** **su propio DNI** (no el del titular) más la **autorización o delegación**: token digital de Mi PAMI o Registro de Autorizados de PAMI si el titular no tiene teléfono. **No hace falta pedir ni archivar fotocopia** de la autorización.
- **Si el validador de PAMI todavía no muestra el campo** para los datos del tercero, **igual hay que cargar TODOS los datos en Mi Esquina** (clientes fidelizados): salen impresos en el **OPF** que se presenta a PAMI.
- Una carga incompleta o errónea puede **invalidar la dispensa** y traer problemas en auditoría. Dudas: **Sistemas** o **Auditoría de Obras Sociales**, antes de cerrar la operación.
detalle:
**Qué cambió**
- Desde el **1 de enero de 2027** rige la nueva normativa de PAMI (**Resolución 638/2026**). Como primer paso obligatorio hay que **exigir y registrar el DNI de quien retira físicamente los medicamentos**, sea el afiliado titular o un tercero. Vale **tanto en mostrador como para quien escribe por WhatsApp**.

**Cómo operar en cada caso**
1. **Retira el titular:** pedir **su DNI** y su **credencial PAMI vigente** (física o digital de Mi PAMI). Si no usa celular, valida igual con su DNI.
2. **Retira un familiar o tercero interviniente:** pedir **SU PROPIO DNI** (no el del titular) **más la autorización o delegación** correspondiente: **token digital de Mi PAMI**, o el **Registro de Autorizados de PAMI** si el titular no tiene teléfono. **No es necesario pedir ni archivar fotocopia de la autorización.**

**Validador de PAMI y carga en Mi Esquina**
- La actualización del validador de PAMI para informar en línea los datos de quien retira se habilita de forma **escalonada**: hay un **período de transición hasta el 30/6/2027**.
- Si desde el 1/1 la página o el validador de PAMI **todavía no muestra el campo** para cargar los datos del tercero, **es igualmente obligatorio hacer la carga completa en nuestro sistema**, como clientes fidelizados de **Mi Esquina**.
- Esos datos **salen impresos directamente en el OPF** que después se presenta a PAMI: hay que **completar todos los campos solicitados**, sin omitir información. Hacerlo deja respaldada la dispensa ante una auditoría, incluso mientras se termina de actualizar el validador.
- Para dudas con la validación o la carga en Mi Esquina: **Sistemas** o **Auditoría de Obras Sociales**, **antes de cerrar la operación**.

**Cómo se lleva con lo ya cargado**
- No contradice nada anterior de PAMI: la base ya decía que PAMI se valida por Zafiro (Ctrl+V, lista de recetas electrónicas) y que con PAMI preimpreso no se venden insulinas ni tiras. Esto **se suma** como paso previo.
- ⚠️ A confirmar con Germán: en qué campo exacto de Mi Esquina se cargan los datos del tercero (la circular no lo indica) y si el DNI se pide también cuando el titular retira por delivery.
- Los datos de las personas los guarda el sistema de la farmacia (Mi Esquina), no esta app.

