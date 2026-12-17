// Carteles para la térmica 3nStar (rollo de 80 mm). Port de lector/carteles.py, formato "P" (precio regular, estilo B).
// Sin Node: sirve en el navegador. Medidas en dxa (1 cm = 567 dxa), como el original.
export const ANCHO_HOJA = 4422, MARGEN_LATERAL = 170, ANCHO_CARTEL = ANCHO_HOJA - 2 * MARGEN_LATERAL;
const MM = 25.4 / 1440;
const ANCHO_UTIL_PT = (4082 - 160) / 20 - 6;
const POR_GRUPO = 6, HOLGURA = 120;
const PRECIO_PT = 24, AIRE = 24;
const NOMBRE_PT = 11, NOMBRE_MIN = 7, LARGO_MAX = 34;

const ANCHO: Record<string, number> = {
  ...Object.fromEntries([..."ABCDHKNRUVXÁÚÑ"].map((c) => [c, 0.722])), ...Object.fromEntries([..."GOQÓ"].map((c) => [c, 0.778])),
  ...Object.fromEntries([..."EPSYZÉ"].map((c) => [c, 0.667])), F: 0.611, L: 0.611, T: 0.611, I: 0.278, Í: 0.278, J: 0.556, M: 0.833, W: 0.944,
  " ": 0.278, ".": 0.278, ",": 0.278, "-": 0.333, "/": 0.278, "%": 0.889, "+": 0.584, "(": 0.333, ")": 0.333,
};
const anchoArial = (t: string) => [...t.toUpperCase()].reduce((n, c) => n + (ANCHO[c] ?? 0.556), 0);

/** $6.850,00: 2 decimales; la mitad de un centavo redondea hacia arriba (Omar, 11/12/2026). */
export function plata(valor: number): string {
  const cent = Math.round((Math.round(valor * 1e6) / 1e6) * 100 + 1e-9);
  const [ent, dec] = (cent / 100).toFixed(2).split(".");
  return "$" + ent.replace(/\B(?=(\d{3})+(?!\d))/g, ".") + "," + dec;
}

const ABREVIATURAS: [string, string][] = [["RAPIDA ACCION", "RAP ACC"], ["CAPS.GELATIN.BLANDA", "CAPS.GEL.BL."], ["CAPS.GELAT.BLANDA", "CAPS.GEL.BL."], ["CAPS.BLANDAS", "CAPS.BL."], ["JARABE PEDIATRICO", "JBE.PED."], ["C/DOSIFICADOR", "C/DOSIF."], ["DESINFLAMANTE", "DESINF."], ["BLISTER", "BL."], ["VITAMINA", "VIT."], ["SHAMP.", "SH."]];
const PALABRAS: Record<string, string> = { ACCION: "ACC", RAPIDA: "RAP", RAPIDO: "RAP", COMPRIMIDOS: "COMP.", COMPRIMIDO: "COMP.", CAPSULAS: "CAPS.", CAPSULA: "CAPS.", GRAGEAS: "GRAG.", SOBRES: "SOB.", SUSPENSION: "SUSP.", SOLUCION: "SOL.", JARABE: "JBE.", PEDIATRICO: "PED.", PEDIATRICA: "PED.", GOTAS: "GTS.", CREMA: "CR.", LOCION: "LOC.", SHAMPOO: "SH.", ACONDICIONADOR: "ACOND.", DESODORANTE: "DESOD.", ANTITRANSPIRANTE: "ANTITRANSP.", PROTECTOR: "PROT.", HIDRATANTE: "HIDRAT.", RECUBIERTOS: "REC.", RECUBIERTO: "REC.", EFERVESCENTES: "EFERV.", EFERVESCENTE: "EFERV.", MASTICABLES: "MAST.", PROLONGADA: "PROL.", LIBERACION: "LIB.", INFANTIL: "INF.", ADULTOS: "AD.", FRASCO: "FCO.", UNIDADES: "UN.", BLISTER: "BL.", BLANDAS: "BL.", BLANDA: "BL.", VITAMINA: "VIT.", DESINFLAMANTE: "DESINF." };
const sinTildes = (t: string) => t.normalize("NFD").replace(/[\u0300-\u036f]/g, "");
const entraEnUnRenglon = (n: string, pt = 11) => anchoArial(n) * pt <= ANCHO_UTIL_PT * 0.97;

/** Nombre + presentación en mayúsculas, abreviando la descripción (nunca la primera palabra) si no entra en un renglón. */
export function nombreDelCartel(producto: string, presentacion = ""): string {
  let nombre = `${producto} ${presentacion}`.toUpperCase().split(/\s+/).filter(Boolean).join(" ");
  const ok = (n: string) => n.length <= LARGO_MAX && entraEnUnRenglon(n);
  for (const [largo, corto] of ABREVIATURAS) {
    if (ok(nombre)) break;
    const i = nombre.indexOf(" ");
    if (i > 0) nombre = nombre.slice(0, i) + " " + nombre.slice(i + 1).split(largo).join(corto);
  }
  const p = nombre.split(" ");
  for (let i = 1; i < p.length; i++) {
    if (entraEnUnRenglon(p.join(" "))) break;
    const corto = PALABRAS[sinTildes(p[i]).toUpperCase().replace(/[.,]+$/, "")];
    if (corto) p[i] = corto;
  }
  return p.join(" ");
}
export function tamanoNombre(nombre: string): number {
  const a = anchoArial(nombre);
  if (!a) return NOMBRE_PT;
  return Math.max(NOMBRE_MIN, Math.min(NOMBRE_PT, Math.floor((ANCHO_UTIL_PT * 0.97) / a * 2) / 2));
}

export type CartelPrecio = { nombre: string; codigo: string; regular: number };
export function cartelDePrecio(producto: string, presentacion: string, codigo: string, regular: number): CartelPrecio {
  return { nombre: nombreDelCartel(producto, presentacion), codigo, regular };
}
/** Alto aproximado en dxa (nombre + código + vacío, "PRECIO REGULAR" y el importe). */
export function alto(c: CartelPrecio): number {
  const renglones = tamanoNombre(c.nombre) > NOMBRE_MIN ? 1 : 1 + Math.floor(c.nombre.length / 30);
  return 260 + 270 * (renglones + 2) + 340 + 760;
}
const esc = (t: string) => t.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]!);

function htmlCartel(c: CartelPrecio): string {
  const precio = plata(c.regular);
  const k = Math.min(1, ANCHO_UTIL_PT / (anchoArial(precio) * PRECIO_PT + (precio.length * AIRE) / 20));
  const sp = (t: string, estilo: string) => `<span style="${estilo};color:#000">${esc(t)}</span>`;
  return `<div class="cartel">
<p>${sp(c.nombre, `font-family:Arial,sans-serif;font-weight:bold;font-size:${tamanoNombre(c.nombre)}pt`)}</p>
<p>${sp(c.codigo, "font-family:Arial,sans-serif;font-size:11pt")}</p>
<p class="grande">${sp("PRECIO REGULAR", "font-family:'Arial Narrow',Arial,sans-serif;font-stretch:condensed;font-size:14pt")}</p>
<p class="grande">${sp(precio, `font-family:Arial,sans-serif;font-weight:bold;font-size:${(PRECIO_PT * k).toFixed(1)}pt;letter-spacing:${((AIRE / 20) * k).toFixed(2)}pt;white-space:pre`)}</p>
<p>&nbsp;</p></div>`;
}

/** Página lista para imprimir en la 3nStar: hoja de 7,8 cm y, cada 6 carteles, un corte. */
export function htmlCarteles(carteles: CartelPrecio[], imprimirAlAbrir = false): string {
  if (!carteles.length) throw new Error("No hay carteles para imprimir.");
  const paginas: string[] = [], hojas: string[] = [];
  for (let i = 0; i * POR_GRUPO < carteles.length; i++) {
    const g = carteles.slice(i * POR_GRUPO, (i + 1) * POR_GRUPO);
    const altoMm = Math.max(g.reduce((n, c) => n + alto(c), 0) + HOLGURA, ANCHO_HOJA + 10) * MM; // nunca más baja que ancha
    paginas.push(`@page g${i} { size: ${(ANCHO_HOJA * MM).toFixed(1)}mm ${altoMm.toFixed(1)}mm; margin: 0 ${(MARGEN_LATERAL * MM).toFixed(1)}mm; }`);
    hojas.push(`<section class="hoja" style="page: g${i}">${g.map(htmlCartel).join("")}</section>`);
  }
  const ajustar = `<script>function ajustar(){document.querySelectorAll('.cartel p.grande').forEach(p=>{for(let i=0;i<40&&p.scrollWidth>p.clientWidth+1;i++)p.querySelectorAll('span').forEach(s=>s.style.fontSize=(parseFloat(getComputedStyle(s).fontSize)*0.96)+'px')})}document.addEventListener('DOMContentLoaded',ajustar);</script>`;
  const imprimir = imprimirAlAbrir ? `<script>window.addEventListener('load',()=>setTimeout(()=>window.print(),300));</script>` : "";
  return `<!doctype html><html lang="es"><head><meta charset="utf-8"><title>Carteles</title><style>
${paginas.join("\n")}
*{box-sizing:border-box;-webkit-print-color-adjust:exact;print-color-adjust:exact}
html,body{margin:0;padding:0;background:#fff}
.hoja{width:${(ANCHO_CARTEL * MM).toFixed(1)}mm;margin:0 auto;break-after:page}
.hoja:last-child{break-after:auto}
.cartel{border-top:4.5pt double #000;border-bottom:4.5pt double #000;padding:.7mm 1.4mm;text-align:center;break-inside:avoid}
.cartel+.cartel{border-top:none}
.cartel p{margin:0;line-height:1.15}
.cartel p.grande{white-space:nowrap;overflow:hidden;line-height:1.25}
@media screen{body{background:#eee;padding:8px 0}.hoja{background:#fff;margin-bottom:8px}}
</style></head><body>${hojas.join("")}${ajustar}${imprimir}</body></html>`;
}
