"""Frases de los carteles de "cargando" (pedido de Edu, 2/12/2026).

Mientras la app trabaja, el cartel va mostrando frases distintas al azar: chistes de farmacia y de médicos,
nombres de remedios mal dichos y refranes de paciencia. {n} se cambia por el nombre de quien usa la app.
Para agregar una frase: sumala a la lista que corresponda (sin comillas dobles ni barras invertidas).
"""

# La línea de arriba del cartel, con el nombre (sale una al azar cada vez).
SALUDOS = [
    "{n}! Tené paciencia 🙌",
    "{n}, ya casi 🤏",
    "Aguantá, {n} ⏳",
    "{n}, respirá hondo 😮‍💨",
    "Un toque, {n} ☝️",
    "{n}, no te vayas 🙏",
    "Tranqui, {n} 😌",
    "{n}, estoy en eso 💪",
]

# Chistes y ocurrencias de farmacia y de médicos.
CHISTES = [
    "💊 Buscando entre 3.000 cajitas que dicen casi lo mismo…",
    "📝 Descifrando letra de médico… nivel jeroglífico egipcio.",
    "🤔 Me pidieron Ibupirata. Creo que es Ibupirac, pero con parche en el ojo.",
    "🧓 Señora pidió “Amoxicilina de la que viene en caja blanca”. Todas vienen en caja blanca.",
    "😷 ¿Tenés algo para la tos? Sí: paciencia y un caramelo.",
    "🩺 El médico dijo: tomá mucha agua. La app dice: esperá un ratito.",
    "📦 Acomodando la góndola mental de la app…",
    "🧾 La obra social está pensando… y piensa despacito.",
    "💉 Esto no duele nada, es solo un segundo (dicen siempre).",
    "🤧 Cliente: ¿tiene algo para el resfrío? Yo: ¿cuál de los 47?",
    "🧪 Mezclando datos con la precisión de un farmacéutico con balanza.",
    "🍬 ¿Me das el Bayaspirina del sobrecito que tenía mi abuela?",
    "🔍 Buscando el Tafirol perdido… estaba detrás del Tafirol Forte.",
    "📞 Llamaron preguntando si tenemos “la pastillita blanca redonda”. Tenemos 900.",
    "🧴 Si el protector solar dice FPS 50, la paciencia de esta app es FPS 100.",
    "😴 La app no se durmió, está contando comprimidos de a uno.",
    "🏃 Corriendo por el depósito a buscar tu dato…",
    "🧙 Leyendo la receta con lupa, linterna y fe.",
    "🧓 ¿Tiene Diclofenac “de los fuertes”? Los fuertes somos nosotros, que atendemos todo el día.",
    "📋 Completando más casilleros que una autorización de obra social.",
    "💬 Doctor, me duele cuando hago así. Entonces no haga así. 😄",
    "🗓️ Esto tarda menos que un turno con el especialista, prometido.",
    "🤖 Soy una app, no tengo jarabe para apurarme.",
    "🌡️ Tomando la temperatura a la base de datos… 36,5, todo normal.",
    "🧸 Un chico pidió el jarabe “que tiene gusto a frutilla de verdad”. Seguimos buscando.",
    "📄 La receta dice “1 cada 8”. La app entiende: 1 cada 8 segundos de espera.",
    "🍵 Si fuera un té, ya estaría casi listo.",
    "🧮 Haciendo cuentas como en el cierre de caja del sábado.",
    "🛒 Más rápido que la fila del Hot Sale… bueno, casi.",
    "👓 Poniéndome los anteojos para leer el vencimiento chiquitito.",
    "🧓 ¿Me vendés el “Paracetamol con Te”? Paracetamol y un té, señora, por separado. ☕",
    "🧠 Pensando más que el que eligió la crema de manos en Perfumería.",
    "📟 La pistola de códigos y yo estamos trabajando en equipo.",
    "🎯 Apuntando al dato exacto, sin tomar el de otra presentación.",
    "🧓 Pidieron “el remedio que sale en la tele, el del perrito”. Investigando…",
    "💤 Shh… la planilla de Google se está despertando.",
    "🏥 Atendiendo por orden de llegada: vos sos el próximo.",
    "🧾 Ticket número 47… ¡ah no, ese es el de la fila!",
]

# El dicho de la sucursal (pedido de Edu, 2/12/2026): "¿Te parece a vos?".
TE_PARECE = [
    "🤨 ¿Te parece a vos que demoremos tanto en buscar?",
    "🤨 ¿Te parece a vos, {n}, que la app se tome su tiempo?",
    "🙄 ¿Te parece a vos que la receta venga sin fecha?",
    "🤨 ¿Te parece a vos que justo ahora se ponga lenta la planilla?",
    "😅 ¿Te parece a vos que haya 15 presentaciones del mismo jarabe?",
    "🤨 ¿Te parece a vos que el código de barras venga borroso?",
    "🙄 ¿Te parece a vos que la obra social cambie todo un viernes a la tarde?",
    "😏 ¿Te parece a vos, {n}, que yo te haga esperar? Ya casi está.",
    "🤨 ¿Te parece a vos que el vencimiento esté escrito tan chiquito?",
    "😂 ¿Te parece a vos que pidan el remedio por el color de la caja?",
    # Las quejas graciosas entre compañeros (como se dice en la sucursal).
    "😤 ¿Te parece a vos que me dejes solo y te vayas a tu casa?",
    "🥤 ¿Te parece a vos que yo tenga que pagar la gaseosa?",
    "🥐 ¿Te parece a vos que te comas la última factura del mate?",
    "🧉 ¿Te parece a vos que me ceben el mate frío, {n}?",
    "😤 ¿Te parece a vos que justo en el cierre de caja llegue la fila entera?",
    "🙄 ¿Te parece a vos que el franco me toque un martes?",
    "🍕 ¿Te parece a vos que pidan pizza y no me avisen?",
    "😅 ¿Te parece a vos que siempre me toque acomodar el pedido a mí?",
    "🕐 ¿Te parece a vos que el reloj no avance cuando falta poco para salir?",
    "🤨 ¿Te parece a vos, {n}, que me dejes la góndola desordenada?",
    "😤 ¿Te parece a vos que el aire acondicionado lo maneje siempre el mismo?",
    "🙃 ¿Te parece a vos que me pongas a hacer carteles un sábado a la tarde?",
    "🐢 ¿Te parece a vos que tenga que caer justo ahora el sistema y esté todo lento?",
]

# Refranes y frases de paciencia.
REFRANES = [
    "⏳ El que espera, desespera… pero vos no, {n}.",
    "🐢 Despacito y buena letra.",
    "🌱 Roma no se hizo en un día, y este dato tampoco.",
    "🍲 Las cosas buenas se cocinan a fuego lento.",
    "🧘 La paciencia es la mejor medicina (y no necesita receta).",
    "⌛ Todo llega para quien sabe esperar.",
    "🐌 Sin prisa pero sin pausa.",
    "🌧️ Después de la tormenta sale el sol… y después de la espera, el dato.",
    "🐦 Más vale pájaro en mano que dato a medio cargar.",
    "🧩 Paso a paso se llega lejos.",
    "🙏 Paciencia, piojo, que la noche es larga.",
    "🍷 Vísteme despacio que estoy apurado.",
    "🕰️ El tiempo pone cada cosa en su lugar… y cada dato en su planilla.",
    "🌻 A buen entendedor, pocas palabras… y un ratito de espera.",
]


def todas() -> list[str]:
    return CHISTES + TE_PARECE + REFRANES
