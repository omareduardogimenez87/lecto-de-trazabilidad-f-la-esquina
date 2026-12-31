"""Contador de Año Nuevo (Edu, 31/12/2026).

Cuenta regresiva hasta las 00:00 del 1/1/2027 (hora de Argentina, UTC-3) dentro del cartel "¡Felices Fiestas!".
A las 00:00 el cartel cambia solo a "¡Feliz 2027!" con fuegos artificiales suaves y difusos de fondo.
Cuenta en el navegador (sin recargar la página). Para sacarlo: NUEVO_ANIO = False.
"""
NUEVO_ANIO = True
OBJETIVO_UTC_MS = 1798772400000  # 2027-01-01 00:00 en Argentina = 03:00 UTC

SCRIPT = """<script>
(function () {
  const w = window.parent, doc = w.document, OBJ = %d;
  if (w.__nuevoAnioTimer) w.clearInterval(w.__nuevoAnioTimer);
  const quieto = w.matchMedia && w.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const dos = n => String(n).padStart(2, '0');
  function cuenta(ms) {
    const s = Math.floor(ms / 1000), d = Math.floor(s / 86400), h = Math.floor(s %% 86400 / 3600);
    return (d ? d + ' d ' : '') + dos(h) + ':' + dos(Math.floor(s %% 3600 / 60)) + ':' + dos(s %% 60);
  }
  // Fuegos artificiales: dibujo chico, difuso y de fondo
  let cv = null, ctx = null, chispas = [], pr = 0;
  function lienzo(cont) {
    if (cv && cv.parentNode === cont) return;
    cv = doc.createElement('canvas'); cv.className = 'fuegos-2027';
    cv.style.cssText = 'position:absolute;inset:0;width:100%%;height:100%%;z-index:-1;pointer-events:none;filter:blur(1.6px);opacity:.75';
    cont.appendChild(cv); ctx = cv.getContext('2d');
  }
  function lanzar() {
    const W = cv.width, H = cv.height, x = W * (.1 + Math.random() * .8), y = H * (.15 + Math.random() * .5);
    const col = ['#ffd54f', '#ff8a80', '#80d8ff', '#b9f6ca', '#ffffff'][Math.floor(Math.random() * 5)];
    for (let i = 0; i < 26; i++) { const a = Math.PI * 2 * i / 26, v = 1 + Math.random() * 1.6;
      chispas.push({x, y, vx: Math.cos(a) * v, vy: Math.sin(a) * v, v: 1, c: col}); }
  }
  function cuadro() {
    if (!cv || !cv.isConnected) return;
    const r = cv.getBoundingClientRect();
    if (cv.width !== Math.round(r.width) || cv.height !== Math.round(r.height)) { cv.width = Math.round(r.width); cv.height = Math.round(r.height); }
    ctx.clearRect(0, 0, cv.width, cv.height);
    if (Math.random() < .035) lanzar();
    chispas = chispas.filter(p => p.v > 0);
    for (const p of chispas) { p.x += p.vx; p.y += p.vy; p.vy += .03; p.v -= .012;
      ctx.globalAlpha = Math.max(p.v, 0); ctx.fillStyle = p.c; ctx.beginPath(); ctx.arc(p.x, p.y, 2.2, 0, 7); ctx.fill(); }
    pr = w.requestAnimationFrame(cuadro);
  }
  let fuegos = false;
  function tick() {
    const falta = OBJ - Date.now(), nuevo = falta <= 0;
    const cinta = doc.querySelector('.cinta-fiestas'), fondo = doc.querySelector('.fiesta-fondo span');
    if (cinta) {
      const t = nuevo ? '\\uD83C\\uDF86 \\u00A1Feliz 2027! \\uD83C\\uDF86'
        : '\\u00A1Felices Fiestas!<div style="font-size:1rem;font-weight:700;margin-top:.2rem">\\u23F3 Faltan ' + cuenta(falta) + ' para el 2027</div>';
      if (cinta.dataset.t !== t) { cinta.dataset.t = t; cinta.innerHTML = t; cv = null; }
      if (nuevo && !quieto) { lienzo(cinta); if (!fuegos) { fuegos = true; cuadro(); } }
    }
    if (fondo) fondo.innerHTML = nuevo ? '\\uD83C\\uDF86 \\u00A1Feliz 2027! \\uD83C\\uDF86'
      : '\\uD83C\\uDF84 \\u00A1Felices Fiestas! \\uD83C\\uDF81<br><small style="font-size:1rem">\\u23F3 Faltan ' + cuenta(falta) + ' para el 2027</small>';
  }
  tick(); w.__nuevoAnioTimer = w.setInterval(tick, 1000);
})();
</script>""" % OBJETIVO_UTC_MS
