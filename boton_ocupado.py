"""El botón tocado se nota y no se puede tocar dos veces (Edu, 27/12/2026): al tocar cualquier botón de la app que tarda, el mismo
botón queda con una ruedita suave y sin respuesta a un segundo toque hasta que Streamlit termina. Así se ve que el toque fue
tomado y no se carga dos veces. Va sumado al aviso suave de "cargando" (indicador_carga). El chat con Germán tiene lo suyo
(burbuja de "escribiendo…", chat_german.SCRIPT_OCUPADO), por eso acá se lo saltea."""

SCRIPT = """<script>
const doc = window.parent.document, w = window.parent;
if (!doc.getElementById('boton-ocupado-css')) {
  const e = doc.createElement('style'); e.id = 'boton-ocupado-css';
  e.textContent = 'button.boton-procesando { pointer-events: none !important; opacity: .72; position: relative; }' +
    'button.boton-procesando::after { content: ""; position: absolute; right: .55rem; top: 50%; width: .95rem; height: .95rem; margin-top: -.475rem;' +
    ' border: 2px solid rgba(0,0,0,.25); border-top-color: rgba(0,0,0,.7); border-radius: 50%; animation: boton-gira .8s linear infinite; }' +
    '@keyframes boton-gira { to { transform: rotate(360deg); } }';
  doc.head.appendChild(e);
}
let activo = null, corrio = false, fin = null;
const app = () => doc.querySelector('[data-testid="stApp"]');
function soltar() { if (activo) activo.classList.remove('boton-procesando'); activo = null; corrio = false; clearTimeout(fin); }
function alTocar(ev) {
  if (!ev.isTrusted) return;
  const b = ev.target.closest && ev.target.closest('button[data-testid="stBaseButton-secondary"], button[data-testid="stBaseButton-primary"]');
  if (!b || b.closest('.st-key-chat_g_pantalla, [data-testid="stFileUploader"], [data-testid="stPopover"], [data-testid="stDownloadButton"], [data-testid="stPopoverBody"]')) return;
  if (b.disabled) return;
  soltar(); activo = b; b.classList.add('boton-procesando');
  fin = setTimeout(soltar, 15000);  // por si no hubo recarga, nunca queda trabado
}
function revisar() {
  const a = app(); if (!a || !activo) return;
  const e = a.getAttribute('data-test-script-state');
  if (e === 'running') corrio = true; else if (corrio) soltar();
}
if (w.__boton_ocupado_click) doc.removeEventListener('click', w.__boton_ocupado_click, true);
if (w.__boton_ocupado_obs) w.__boton_ocupado_obs.disconnect();
w.__boton_ocupado_click = alTocar; doc.addEventListener('click', alTocar, true);
w.__boton_ocupado_obs = new MutationObserver(revisar);
if (app()) w.__boton_ocupado_obs.observe(app(), {attributes: true, attributeFilter: ['data-test-script-state']});
</script>"""
