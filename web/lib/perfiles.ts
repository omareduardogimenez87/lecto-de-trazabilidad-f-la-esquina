// Port de perfiles.py (17/12/2026). Mismos perfiles, mismas entradas por apodo.
export type Seccion = "asistente" | "trazabilidad" | "registros" | "validar" | "precios" | "reportes" | "bandeja";
export type Perfil = { clave: string; ve: Seccion[]; orden: string[]; abre: string | null; yo?: string; escaner?: boolean };

const TODO: Seccion[] = ["asistente", "trazabilidad", "precios", "reportes", "registros", "validar", "bandeja"];

export const PERFILES: Record<string, Perfil> = {
  "Mostrador": { clave: "CLAVE_APP", ve: ["asistente", "trazabilidad", "reportes"], abre: "trazabilidad", orden: ["trazabilidad", "asistente", "reportes", "ti"] },
  "Farmacéuticas": { clave: "CLAVE_FARMACEUTICAS", ve: ["asistente", "trazabilidad", "reportes", "registros"], abre: "trazabilidad", orden: ["trazabilidad", "asistente", "reportes", "ti"] },
  "Germán": { clave: "CLAVE_GERMAN", yo: "Germán", ve: ["bandeja", "precios", "asistente"], abre: "bandeja", orden: ["reportes", "asistente", "precios"] },
  "Omar": { clave: "CLAVE_OMAR", yo: "Omar", ve: TODO, abre: null, orden: ["asistente", "precios", "entrada", "reportes", "trazabilidad"] },
  "Repo y Mantenimiento": { clave: "CLAVE_REPO_MANT", ve: ["asistente", "reportes"], abre: null, orden: ["asistente", "reportes", "ti"] },
  "Perfu, Caja, Repo y Mantenimiento": { clave: "CLAVE_PRECIOS", ve: ["precios", "asistente", "reportes"], abre: "precios", orden: ["precios", "asistente", "reportes", "trazabilidad"] },
  "Escáner de Precios": { clave: "CLAVE_LISTA_PRECIOS", ve: ["precios"], abre: "precios", orden: ["precios", "asistente", "reportes", "trazabilidad"], escaner: true },
};

const PC = "Perfu, Caja, Repo y Mantenimiento";
export const ENTRADAS: Record<string, [string, string]> = {
  silvia: ["Mostrador", "Silvia"], yesi: ["Mostrador", "Yessi"],
  clau: ["Farmacéuticas", "Claudia"], fer: ["Farmacéuticas", "Fernanda"],
  roc: ["Germán", "Germán"], omar: ["Omar", "Omar"],
  joha: [PC, "Johana"], flor: [PC, "Flor"], dai: [PC, "Daiana"], sol: [PC, "Sol"], blanca: [PC, "Blanca"], sabri: [PC, "Sabri"], majo: [PC, "Majo"],
  gasti: ["Repo y Mantenimiento", "Gastón"], ana: ["Repo y Mantenimiento", "Analía"],
};

export function limpiar(t: string | null | undefined): string {
  return String(t ?? "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z0-9]/g, "");
}

export function buscarNombre(escrita: string): [string, string] | null {
  return ENTRADAS[limpiar(escrita)] ?? null;
}

// Contraseña de perfil (variables de entorno). Devuelve el perfil o null.
export function buscarClave(escrita: string, env: Record<string, string | undefined> = process.env): string | null {
  const e = (escrita ?? "").trim();
  if (!e) return null;
  for (const [nombre, p] of Object.entries(PERFILES)) {
    const c = (env[p.clave] ?? "").trim();
    if (c && c === e) return nombre;
  }
  return null;
}
