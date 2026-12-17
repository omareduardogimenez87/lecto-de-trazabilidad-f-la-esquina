// Lector de CSV mínimo (comillas, saltos de línea dentro de comillas). Sin dependencias.
export function parsearCsv(texto: string, sep = ","): Record<string, string>[] {
  const filas: string[][] = [];
  let fila: string[] = [], cel = "", entre = false;
  const t = texto.replace(/^\uFEFF/, "");
  for (let i = 0; i < t.length; i++) {
    const c = t[i];
    if (entre) {
      if (c === '"') { if (t[i + 1] === '"') { cel += '"'; i++; } else entre = false; } else cel += c;
    } else if (c === '"') entre = true;
    else if (c === sep) { fila.push(cel); cel = ""; }
    else if (c === "\n" || c === "\r") {
      if (c === "\r" && t[i + 1] === "\n") i++;
      fila.push(cel); cel = "";
      if (fila.length > 1 || fila[0] !== "") filas.push(fila);
      fila = [];
    } else cel += c;
  }
  if (cel !== "" || fila.length) { fila.push(cel); filas.push(fila); }
  const [cab, ...resto] = filas;
  return resto.map((f) => Object.fromEntries(cab.map((h, i) => [h.trim(), (f[i] ?? "").trim()])));
}
