// Port de lector/gs1.py (rama DataMatrix). El texto impreso con OCR queda para después.
const GS = "\x1d";
const LARGO_FIJO: Record<string, number> = { "01": 14, "17": 6, "11": 6, "13": 6, "15": 6 };

export type Lectura = { gtin: string; serie: string; lote: string; vencimiento: string; elaboracion: string; fuente: string; avisos: string[]; gtinValido: boolean };

export function digitoVerificador(sinDv: string): number {
  let t = 0;
  [...sinDv].reverse().forEach((c, i) => (t += Number(c) * (i % 2 === 0 ? 3 : 1)));
  return (10 - (t % 10)) % 10;
}
export function gtinEsValido(g: string): boolean {
  return /^\d{14}$/.test(g ?? "") && digitoVerificador(g.slice(0, 13)) === Number(g[13]);
}
const ultimoDia = (a: number, m: number) => new Date(a, m, 0).getDate();
function fecha(anio: number, mes: number, dia: number | null): string {
  if (anio < 100) anio += 2000;
  if (mes < 1 || mes > 12 || anio < 2000 || anio > 2099) return "";
  const d = dia || ultimoDia(anio, mes);
  if (d > ultimoDia(anio, mes)) return "";
  return `${String(d).padStart(2, "0")}/${String(mes).padStart(2, "0")}/${anio}`;
}
export function fechaGs1(aammdd: string): string {
  if (!/^\d{6}$/.test(aammdd)) return "";
  return fecha(Number(aammdd.slice(0, 2)), Number(aammdd.slice(2, 4)), Number(aammdd.slice(4)) || null); // día 00 = fin de mes
}

export function parsearGs1(texto: string): Lectura {
  texto = texto.replace(/<GS>/g, GS); // zxing-wasm muestra el separador como "<GS>"
  const avisos: string[] = []; const datos: Record<string, string> = {};
  if (texto.includes("(")) {
    for (const m of texto.matchAll(/\((\d{2,4})\)([^(]*)/g)) datos[m[1]] = m[2].trim();
  } else {
    let s = texto.replace(/^\]d2/, "").replace(new RegExp(`^${GS}+`), "");
    while (s.length >= 2) {
      const ai = s.slice(0, 2);
      if (ai in LARGO_FIJO) { const n = LARGO_FIJO[ai]; datos[ai] = s.slice(2, 2 + n); s = s.slice(2 + n); }
      else if (ai === "21" || ai === "10") { let fin = s.indexOf(GS, 2); if (fin === -1) fin = s.length; datos[ai] = s.slice(2, fin); s = s.slice(fin); }
      else { avisos.push(`Dato GS1 no reconocido: ${s.slice(0, 10)}…`); break; }
      s = s.replace(new RegExp(`^${GS}+`), "");
    }
  }
  const gtin = datos["01"] ?? "";
  const gtinValido = gtinEsValido(gtin);
  if (gtin && !gtinValido) avisos.push("El GTIN no pasa el dígito verificador");
  return { gtin, serie: datos["21"] ?? "", lote: datos["10"] ?? "", vencimiento: fechaGs1(datos["17"] ?? ""), elaboracion: fechaGs1(datos["11"] ?? ""), fuente: "DataMatrix", avisos, gtinValido };
}
