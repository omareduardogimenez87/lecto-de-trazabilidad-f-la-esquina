// Reportes a Germán (port de lector/registro.py: pedidos). Misma pestaña "Pedidos Germán" y mismas columnas.
import { cliente, idPlanilla } from "./sheets.ts";
import { ahora } from "./registro.ts";

import { COLUMNAS_PEDIDOS, type Pedido, ESTADOS, PESTANA } from "./pedidos-tipos.ts";
export * from "./pedidos-tipos.ts";

export function pedidoNuevo(usuario: string, puesto: string, tipo: string, mensaje: string, id = crypto.randomUUID().replace(/-/g, "").slice(0, 10)): Pedido {
  const p = Object.fromEntries(COLUMNAS_PEDIDOS.map((c) => [c, ""])) as Pedido;
  return Object.assign(p, { id, fecha: ahora(), usuario, puesto, tipo, mensaje: mensaje.trim(), estado: "nuevo" });
}

export type Cambios = { estado?: string; urgente?: boolean; area?: string; procesa?: string; archivar?: boolean };
/** Mismas reglas que cambiar_estado_pedidos / aplicar_cambios_pedidos / archivar_pedidos. */
export function aplicarCambios(p: Pedido, c: Cambios, cuando = ahora()): Pedido {
  const r = { ...p };
  if (c.estado) {
    if (!(ESTADOS as readonly string[]).includes(c.estado)) throw new Error("Estado desconocido: " + c.estado);
    r.estado = c.estado;
    r.cambio_el = c.estado !== "nuevo" ? cuando : "";
    r.finalizado_el = c.estado === "finalizado" ? cuando : "";
  }
  if (c.urgente !== undefined) r.urgente = c.urgente ? "si" : "";
  if (c.area !== undefined) r.area = c.area.trim();
  if (c.procesa !== undefined) r.procesa = c.procesa.trim();
  if (c.archivar !== undefined) r.archivado_el = c.archivar ? cuando : "";
  return r;
}
export function aPedidos(valores: string[][]): Pedido[] {
  const [cab, ...resto] = valores;
  if (!cab) return [];
  return resto.map((v) => {
    const p = Object.fromEntries(COLUMNAS_PEDIDOS.map((c) => [c, v[cab.indexOf(c)] ?? ""])) as Pedido;
    if (["hecho", "archivado"].includes(p.estado)) p.estado = "finalizado";
    if (!(ESTADOS as readonly string[]).includes(p.estado)) p.estado = "nuevo";
    return p;
  });
}

async function asegurarPestana() {
  const sh = cliente(); const spreadsheetId = idPlanilla();
  const r = await sh.spreadsheets.get({ spreadsheetId, fields: "sheets.properties.title" });
  if (r.data.sheets?.some((s) => s.properties?.title === PESTANA)) return;
  await sh.spreadsheets.batchUpdate({ spreadsheetId, requestBody: { requests: [{ addSheet: { properties: { title: PESTANA, gridProperties: { rowCount: 500, columnCount: COLUMNAS_PEDIDOS.length } } } }] } });
  await sh.spreadsheets.values.update({ spreadsheetId, range: `'${PESTANA}'!A1`, valueInputOption: "RAW", requestBody: { values: [[...COLUMNAS_PEDIDOS]] } });
}
export async function leerPedidos(): Promise<Pedido[]> {
  await asegurarPestana();
  const r = await cliente().spreadsheets.values.get({ spreadsheetId: idPlanilla(), range: `'${PESTANA}'` });
  return aPedidos((r.data.values as string[][]) ?? []);
}
export async function guardarPedido(p: Pedido) {
  await asegurarPestana();
  await cliente().spreadsheets.values.append({ spreadsheetId: idPlanilla(), range: `'${PESTANA}'!A1`, valueInputOption: "RAW", requestBody: { values: [COLUMNAS_PEDIDOS.map((c) => p[c])] } });
}
/** Cambia un pedido en su propia fila (no reescribe toda la hoja). */
export async function cambiarPedido(id: string, c: Cambios): Promise<boolean> {
  const sh = cliente(); const spreadsheetId = idPlanilla();
  const r = await sh.spreadsheets.values.get({ spreadsheetId, range: `'${PESTANA}'` });
  const valores = (r.data.values as string[][]) ?? [];
  const todos = aPedidos(valores);
  const i = todos.findIndex((p) => p.id === id);
  if (i < 0) return false;
  const nuevo = aplicarCambios(todos[i], c);
  const cab = valores[0];
  const fila = cab.map((h) => (h in nuevo ? nuevo[h as keyof Pedido] : (valores[i + 1][cab.indexOf(h)] ?? "")));
  await sh.spreadsheets.values.update({ spreadsheetId, range: `'${PESTANA}'!A${i + 2}`, valueInputOption: "RAW", requestBody: { values: [fila] } });
  return true;
}
