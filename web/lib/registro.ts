// Registro de trazabilidad en la planilla (misma hoja y mismas columnas que lector/registro.py).
import { cliente, idPlanilla } from "./sheets.ts";

export const COLUMNAS = ["fecha_registro", "fecha_foto", "origen_fecha_foto", "usuario", "rol", "sucursal", "archivo_foto", "gtin", "serie", "lote", "vencimiento", "elaboracion", "fuente", "estado", "gtin_valido", "avisos", "revisado_por", "revisado_el"] as const;
export type Fila = Record<(typeof COLUMNAS)[number], string>;

/** Hora de Argentina con el formato de la planilla (DD/MM/AAAA HH:MM:SS). */
export function ahora(d = new Date()): string {
  const p = Object.fromEntries(new Intl.DateTimeFormat("es-AR", { timeZone: "America/Argentina/Buenos_Aires", day: "2-digit", month: "2-digit", year: "numeric", hour: "2-digit", minute: "2-digit", second: "2-digit", hourCycle: "h23" }).formatToParts(d).map((x) => [x.type, x.value]));
  return `${p.day}/${p.month}/${p.year} ${p.hour}:${p.minute}:${p.second}`;
}
export function filaNueva(parcial: Partial<Fila>): Fila {
  const f = Object.fromEntries(COLUMNAS.map((c) => [c, String(parcial[c] ?? "")])) as Fila;
  f.fecha_registro ||= ahora();
  return f;
}
/** GTIN + serie identifican una unidad única: si ya está, es duplicado. */
export function esDuplicado(existentes: Pick<Fila, "gtin" | "serie">[], gtin: string, serie: string): boolean {
  return !!gtin && !!serie && existentes.some((e) => e.gtin === gtin && e.serie === serie);
}
export function aFilas(valores: string[][]): Fila[] {
  const [cab, ...resto] = valores;
  if (!cab) return [];
  return resto.map((v) => Object.fromEntries(COLUMNAS.map((c) => [c, v[cab.indexOf(c)] ?? ""])) as Fila);
}

let _titulo: string | null = null;
async function hoja(): Promise<string> {
  if (_titulo) return _titulo;
  const r = await cliente().spreadsheets.get({ spreadsheetId: idPlanilla(), fields: "sheets.properties.title" });
  return (_titulo = r.data.sheets?.[0]?.properties?.title ?? "Hoja 1");
}
export async function leerRegistros(): Promise<Fila[]> {
  const r = await cliente().spreadsheets.values.get({ spreadsheetId: idPlanilla(), range: `'${await hoja()}'` });
  return aFilas((r.data.values as string[][]) ?? []);
}
export async function guardarRegistros(filas: Fila[]): Promise<number> {
  const h = await hoja();
  const sh = cliente();
  const cab = await sh.spreadsheets.values.get({ spreadsheetId: idPlanilla(), range: `'${h}'!1:1` });
  if (!cab.data.values?.length) await sh.spreadsheets.values.update({ spreadsheetId: idPlanilla(), range: `'${h}'!A1`, valueInputOption: "RAW", requestBody: { values: [[...COLUMNAS]] } });
  // RAW: se guarda como texto (el GTIN no pierde el 0 de adelante)
  await sh.spreadsheets.values.append({ spreadsheetId: idPlanilla(), range: `'${h}'!A1`, valueInputOption: "RAW", requestBody: { values: filas.map((f) => COLUMNAS.map((c) => f[c])) } });
  return filas.length;
}
