"""Animaciones del cartel de "cargando" (pedido de Edu, 18/12/2026).

Reemplazan a las frases (antes frases_carga.py): el cartel muestra solo un dibujo que se mueve, sin texto ni nombre.
Cada vez que aparece sale una animación distinta (se alternan todas, sin repetir hasta que pasaron todas).
Para agregar una: sumá un dict a ANIMACIONES con su HTML y su CSS (clases con el prefijo "an-" + nombre).
"navidad": True = solo se muestra del 1/12 al 6/1 (ver HASTA_NAVIDAD). No usar comillas dobles ni barras
invertidas ni comillas invertidas: van dentro del código de la app.
"""

# Las navideñas salen del 1 de diciembre al 6 de enero (Reyes).
HASTA_NAVIDAD = "6/1"

ANIMACIONES = [
    {"nombre": "capsula", "navidad": False,
     "html": '<div class=\'an-capsula\'><i class=\'o1\'></i><i class=\'o2\'></i></div><div class=\'an-sombra\'></div>',
     "css": """
      .an-capsula { position: absolute; left: 50%; top: 18%; margin-left: -1.6rem; width: 3.2rem; height: 5.6rem; border-radius: 1.6rem;
        background: linear-gradient(#8B5A9E 50%, #f3d94a 50%); border: 3px solid #4a2a57; transform-origin: 50% 100%;
        animation: an-salta 1s ease-in infinite; }
      .an-capsula:before { content: ''; position: absolute; left: .45rem; top: .4rem; width: .4rem; height: 1.9rem; border-radius: .2rem; background: rgba(255,255,255,.5); }
      .an-capsula i { position: absolute; top: 1.7rem; width: .5rem; height: .5rem; background: #222; border-radius: 50%; }
      .an-capsula .o1 { left: .7rem; } .an-capsula .o2 { left: 1.7rem; }
      .an-sombra { position: absolute; left: 50%; bottom: 16%; margin-left: -2.2rem; width: 4.4rem; height: .6rem; border-radius: 50%;
        background: rgba(74,42,87,.25); animation: an-sombra 1s ease-in infinite; }
      @keyframes an-salta { 0%, 100% { transform: translateY(2rem) scale(1.15, .8); } 45% { transform: translateY(-1.4rem) rotate(180deg) scale(.95, 1.05); }
        90% { transform: translateY(2rem) rotate(360deg) scale(1.15, .8); } }
      @keyframes an-sombra { 0%, 100% { transform: scale(1.2); } 45% { transform: scale(.6); opacity: .4; } }"""},
    {"nombre": "cruz", "navidad": True,
     "html": ('<div class=\'an-cruz\'><i></i><i></i></div><div class=\'an-gorro\'>🎅</div>'
              '<span class=\'an-nieve\' style=\'left:8%\'>❄️</span><span class=\'an-nieve\' style=\'left:32%;animation-delay:.8s\'>❄️</span>'
              '<span class=\'an-nieve\' style=\'left:60%;animation-delay:1.5s\'>❄️</span><span class=\'an-nieve\' style=\'left:86%;animation-delay:.4s\'>❄️</span>'),
     "css": """
      .an-cruz { position: absolute; left: 50%; top: 36%; margin-left: -2.2rem; width: 4.4rem; height: 4.4rem; animation: an-late 1s ease-in-out infinite; }
      .an-cruz i { position: absolute; background: #1fa35c; border-radius: .35rem; }
      .an-cruz i:nth-child(1) { left: 1.55rem; top: 0; width: 1.3rem; height: 4.4rem; }
      .an-cruz i:nth-child(2) { left: 0; top: 1.55rem; width: 4.4rem; height: 1.3rem; }
      .an-gorro { position: absolute; left: 50%; top: 12%; margin-left: -2rem; font-size: 3.3rem; transform-origin: 20% 90%; animation: an-gorro 1s ease-in-out infinite; }
      .an-nieve { position: absolute; top: -1rem; font-size: .9rem; animation: an-cae 2.4s linear infinite; }
      @keyframes an-late { 50% { transform: scale(1.12); } }
      @keyframes an-gorro { 0%, 100% { transform: rotate(-8deg) translateY(0); } 50% { transform: rotate(10deg) translateY(-.5rem); } }
      @keyframes an-cae { to { transform: translateY(15rem) rotate(180deg); } }"""},
    {"nombre": "frasco", "navidad": False,
     "html": '<div class=\'an-frasco\'></div><div class=\'an-tapa\'></div><span class=\'an-pil\' style=\'left:44%\'>💊</span><span class=\'an-pil\' style=\'left:52%;animation-delay:.4s\'>💊</span><span class=\'an-pil\' style=\'left:60%;animation-delay:.8s\'>💊</span>',
     "css": """
      .an-frasco { position: absolute; left: 50%; top: 38%; margin-left: -2.8rem; width: 5.6rem; height: 5.6rem; border: 3px solid #4a2a57;
        border-radius: .5rem .5rem .9rem .9rem; background: rgba(139,90,158,.15); animation: an-tiembla 1s linear infinite; }
      .an-tapa { position: absolute; left: 50%; top: 31%; margin-left: -3.1rem; width: 6.2rem; height: 1.1rem; border-radius: .3rem; background: #8B5A9E; animation: an-tapa 2.4s ease-in-out infinite; }
      .an-pil { position: absolute; top: 4%; font-size: 1.4rem; animation: an-cae2 1.2s ease-in infinite; }
      @keyframes an-cae2 { 0% { transform: translateY(0) rotate(0); opacity: 1; } 70% { transform: translateY(7rem) rotate(240deg); opacity: 1; } 100% { transform: translateY(8rem) rotate(300deg); opacity: 0; } }
      @keyframes an-tiembla { 0%, 100% { transform: rotate(0); } 25% { transform: rotate(-2deg); } 75% { transform: rotate(2deg); } }
      @keyframes an-tapa { 0%, 70% { transform: translateY(0); } 80% { transform: translateY(-1.2rem) rotate(-10deg); } 100% { transform: translateY(0); } }"""},
    {"nombre": "termometro", "navidad": False,
     "html": '<div class=\'an-termo\'><div class=\'an-mercurio\'></div></div><div class=\'an-bulbo\'></div><span class=\'an-gota\' style=\'left:62%\'>💦</span><span class=\'an-cara\'>🥵</span>',
     "css": """
      .an-termo { position: absolute; left: 50%; top: 10%; margin-left: -.9rem; width: 1.8rem; height: 6.4rem; border: 3px solid #4a2a57; border-radius: .9rem .9rem 0 0; overflow: hidden; background: #fff; }
      .an-mercurio { position: absolute; left: .4rem; right: .4rem; bottom: 0; background: #e53935; border-radius: .3rem; animation: an-sube 2s ease-in-out infinite alternate; }
      .an-bulbo { position: absolute; left: 50%; top: 62%; margin-left: -1.4rem; width: 2.8rem; height: 2.8rem; border-radius: 50%; background: #e53935; border: 3px solid #4a2a57; animation: an-late 1s ease-in-out infinite; }
      .an-gota { position: absolute; top: 22%; font-size: 1.4rem; animation: an-gota 1s ease-in infinite; }
      .an-cara { position: absolute; left: 50%; top: 61%; margin-left: -.85rem; font-size: 1.7rem; }
      @keyframes an-sube { from { height: 10%; } to { height: 95%; } }
      @keyframes an-gota { 0% { transform: translateY(0); opacity: 1; } 100% { transform: translateY(3rem); opacity: 0; } }"""},
    {"nombre": "jeringa", "navidad": False,
     "html": '<div class=\'an-jer\'><div class=\'an-aguja\'></div><div class=\'an-cuerpo\'><div class=\'an-liquido\'></div></div><div class=\'an-embolo\'></div></div><span class=\'an-burb\' style=\'left:22%\'>🫧</span><span class=\'an-burb\' style=\'left:12%;animation-delay:.5s\'>🫧</span><span class=\'an-burb\' style=\'left:30%;animation-delay:1s\'>🫧</span>',
     "css": """
      .an-jer { position: absolute; left: 50%; top: 42%; margin-left: -5rem; width: 10rem; height: 2.2rem; animation: an-jer 2s ease-in-out infinite; }
      .an-aguja { position: absolute; left: 0; top: 1rem; width: 2.4rem; height: .18rem; background: #6b6b6b; }
      .an-cuerpo { position: absolute; left: 2.4rem; top: .2rem; width: 5rem; height: 1.8rem; border: 3px solid #4a2a57; border-radius: .3rem; background: #fff; overflow: hidden; }
      .an-liquido { position: absolute; left: 0; top: 0; bottom: 0; background: #b57bd0; animation: an-liq 2s ease-in-out infinite; }
      .an-embolo { position: absolute; left: 7.4rem; top: .95rem; width: 1rem; height: .3rem; background: #4a2a57; }
      .an-embolo:after { content: ''; position: absolute; left: 1rem; top: -.55rem; width: .35rem; height: 1.4rem; border-radius: .15rem; background: #4a2a57; }
      .an-burb { position: absolute; top: 40%; font-size: 1.2rem; animation: an-burb 1.5s ease-out infinite; }
      @keyframes an-jer { 0%, 100% { transform: rotate(-6deg); } 50% { transform: rotate(6deg); } }
      @keyframes an-liq { 0%, 100% { width: 95%; } 50% { width: 20%; } }
      @keyframes an-burb { 0% { transform: translateY(0) scale(.6); opacity: 0; } 20% { opacity: 1; } 100% { transform: translateY(-4rem) scale(1.1); opacity: 0; } }"""},
    {"nombre": "regalo", "navidad": True,
     "html": '<div class=\'an-regalo\'>🎁</div><span class=\'an-pil\' style=\'left:40%\'>💊</span><span class=\'an-pil\' style=\'left:56%;animation-delay:.6s\'>💊</span><span class=\'an-estrella\' style=\'left:14%\'>⭐</span><span class=\'an-estrella\' style=\'left:78%;animation-delay:.7s\'>✨</span>',
     "css": """
      .an-regalo { position: absolute; left: 50%; top: 40%; margin-left: -2.2rem; font-size: 4.4rem; line-height: 1; transform-origin: 50% 100%; animation: an-regalo 1s ease-in-out infinite; }
      .an-estrella { position: absolute; top: 12%; font-size: 1.3rem; animation: an-brilla 1.2s ease-in-out infinite; }
      @keyframes an-regalo { 0%, 100% { transform: rotate(0) scale(1); } 25% { transform: rotate(-8deg) scale(1.05); } 75% { transform: rotate(8deg) scale(1.05); } }
      @keyframes an-brilla { 0%, 100% { transform: scale(.6); opacity: .3; } 50% { transform: scale(1.2); opacity: 1; } }"""},
    {"nombre": "brindis", "navidad": True,
     "html": '<span class=\'an-copa i\'>🥂</span><span class=\'an-chispa\'>✨</span><span class=\'an-estrella\' style=\'left:18%\'>🎆</span><span class=\'an-estrella\' style=\'left:76%;animation-delay:.6s\'>🎇</span>',
     "css": """
      .an-copa { position: absolute; left: 50%; top: 38%; margin-left: -2.4rem; font-size: 4.8rem; line-height: 1; animation: an-brinda 1.2s ease-in-out infinite; }
      .an-chispa { position: absolute; left: 50%; top: 30%; margin-left: -.7rem; font-size: 1.4rem; animation: an-brilla 1.2s ease-in-out infinite; }
      @keyframes an-brinda { 0%, 100% { transform: rotate(-12deg); } 50% { transform: rotate(12deg) scale(1.08); } }"""},
    {"nombre": "estetoscopio", "navidad": False,
     "html": '<div class=\'an-esteto\'>🩺</div><span class=\'an-corazon\'>❤️</span>',
     "css": """
      .an-esteto { position: absolute; left: 50%; top: 34%; margin-left: -2.4rem; font-size: 4.8rem; line-height: 1; animation: an-late 1s ease-in-out infinite; }
      .an-corazon { position: absolute; left: 50%; top: 12%; margin-left: -.9rem; font-size: 1.8rem; animation: an-latido 1s ease-in-out infinite; }
      @keyframes an-latido { 0%, 100% { transform: scale(.8); } 20% { transform: scale(1.5); } 40% { transform: scale(1); } 60% { transform: scale(1.3); } }"""},
    {"nombre": "probeta", "navidad": False,
     "html": '<div class=\'an-probeta\'>🧪</div><span class=\'an-burb\' style=\'left:44%\'>🫧</span><span class=\'an-burb\' style=\'left:54%;animation-delay:.6s\'>🫧</span><span class=\'an-burb\' style=\'left:49%;animation-delay:1.1s\'>🫧</span>',
     "css": """
      .an-probeta { position: absolute; left: 50%; top: 42%; margin-left: -2.2rem; font-size: 4.4rem; line-height: 1; transform-origin: 50% 90%; animation: an-agita 1.2s ease-in-out infinite; }
      @keyframes an-agita { 0%, 100% { transform: rotate(-10deg); } 50% { transform: rotate(10deg); } }"""},
    # Clásicas genéricas (ruedita, puntos, barra, aro): estilo común, sin copiar logos ni diseños de marca (Edu, 19/12/2026).
    {"nombre": "ruedita", "navidad": False,
     "html": '<div class=\'an-ruedita\'></div>',
     "css": """
      .an-ruedita { position: absolute; left: 50%; top: 50%; margin: -2.4rem 0 0 -2.4rem; width: 4.8rem; height: 4.8rem; border-radius: 50%; box-sizing: border-box;
        border-style: solid; border-width: .55rem; border-color: #8B5A9E #8B5A9E rgba(139,90,158,.18) rgba(139,90,158,.18); animation: an-gira .9s linear infinite; }
      @keyframes an-gira { to { transform: rotate(360deg); } }"""},
    {"nombre": "puntos", "navidad": False,
     "html": '<div class=\'an-puntos\'><i></i><i></i><i></i></div>',
     "css": """
      .an-puntos { position: absolute; left: 50%; top: 50%; margin: -.6rem 0 0 -3rem; width: 6rem; display: flex; justify-content: space-between; }
      .an-puntos i { width: 1.2rem; height: 1.2rem; border-radius: 50%; background: #8B5A9E; animation: an-rebota 1s ease-in-out infinite; }
      .an-puntos i:nth-child(2) { animation-delay: .15s; } .an-puntos i:nth-child(3) { animation-delay: .3s; }
      @keyframes an-rebota { 0%, 60%, 100% { transform: translateY(0); opacity: .5; } 30% { transform: translateY(-1.1rem); opacity: 1; } }"""},
    {"nombre": "barra", "navidad": False,
     "html": '<div class=\'an-barra\'><i></i></div>',
     "css": """
      .an-barra { position: absolute; left: 50%; top: 50%; margin: -.4rem 0 0 -4.5rem; width: 9rem; height: .8rem; border-radius: .4rem; background: rgba(139,90,158,.2); overflow: hidden; }
      .an-barra i { position: absolute; top: 0; bottom: 0; width: 40%; border-radius: .4rem; background: #8B5A9E; animation: an-barra 1.2s ease-in-out infinite; }
      @keyframes an-barra { 0% { left: -40%; } 100% { left: 100%; } }"""},
    {"nombre": "radios", "navidad": False,
     "html": '<div class=\'an-radios\'><i></i><i></i><i></i><i></i><i></i><i></i><i></i><i></i></div>',
     "css": """
      .an-radios { position: absolute; left: 50%; top: 50%; width: 0; height: 0; }
      .an-radios i { position: absolute; left: -.2rem; top: -2.6rem; width: .4rem; height: 1.2rem; border-radius: .2rem; background: #8B5A9E; transform-origin: 50% 2.6rem; opacity: .15; animation: an-radio .8s linear infinite; }
      .an-radios i:nth-child(1) { transform: rotate(0deg); animation-delay: 0s; } .an-radios i:nth-child(2) { transform: rotate(45deg); animation-delay: .1s; }
      .an-radios i:nth-child(3) { transform: rotate(90deg); animation-delay: .2s; } .an-radios i:nth-child(4) { transform: rotate(135deg); animation-delay: .3s; }
      .an-radios i:nth-child(5) { transform: rotate(180deg); animation-delay: .4s; } .an-radios i:nth-child(6) { transform: rotate(225deg); animation-delay: .5s; }
      .an-radios i:nth-child(7) { transform: rotate(270deg); animation-delay: .6s; } .an-radios i:nth-child(8) { transform: rotate(315deg); animation-delay: .7s; }
      @keyframes an-radio { 0% { opacity: 1; } 100% { opacity: .15; } }"""},
    {"nombre": "pulso", "navidad": False,
     "html": '<div class=\'an-pulso\'></div><div class=\'an-pulso\' style=\'animation-delay:.6s\'></div>',
     "css": """
      .an-pulso { position: absolute; left: 50%; top: 50%; margin: -2.4rem 0 0 -2.4rem; width: 4.8rem; height: 4.8rem; border-radius: 50%; border: .3rem solid #8B5A9E; animation: an-pulso 1.4s ease-out infinite; }
      @keyframes an-pulso { 0% { transform: scale(.3); opacity: 1; } 100% { transform: scale(1.5); opacity: 0; } }"""},
]


def validar() -> None:
    for a in ANIMACIONES:
        for t in (a["html"], a["css"]):
            assert not any(x in t for x in ('"', "\\", "`", "${")), a["nombre"]
