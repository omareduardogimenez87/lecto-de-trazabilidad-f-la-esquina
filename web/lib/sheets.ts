// Conexión a Google Sheets con la misma cuenta de servicio que usa Streamlit (gspread).
import { google } from "googleapis";

export function idPlanilla(url = process.env.PLANILLA_URL ?? ""): string {
  const m = url.match(/\/d\/([a-zA-Z0-9-_]+)/);
  return m ? m[1] : url;
}
export function cliente() {
  const cred = JSON.parse(process.env.CUENTA_GOOGLE ?? "{}");
  const auth = new google.auth.GoogleAuth({ credentials: cred, scopes: ["https://www.googleapis.com/auth/spreadsheets"] });
  return google.sheets({ version: "v4", auth });
}
export async function nombresDeHojas(): Promise<string[]> {
  const r = await cliente().spreadsheets.get({ spreadsheetId: idPlanilla(), fields: "sheets.properties.title" });
  return (r.data.sheets ?? []).map((s) => s.properties?.title ?? "");
}
export async function leerHoja(hoja: string): Promise<string[][]> {
  const r = await cliente().spreadsheets.values.get({ spreadsheetId: idPlanilla(), range: hoja });
  return (r.data.values as string[][]) ?? [];
}
export async function agregarFila(hoja: string, fila: string[]) {
  await cliente().spreadsheets.values.append({ spreadsheetId: idPlanilla(), range: hoja, valueInputOption: "USER_ENTERED", requestBody: { values: [fila] } });
}
