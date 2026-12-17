// Sesión en cookie firmada (HMAC). 12 horas, igual que HORAS_RECORDAR de perfiles.py.
import { createHmac, timingSafeEqual } from "node:crypto";
export const HORAS = 12;
export type Sesion = { perfil: string; persona: string; vence: number };

function firma(datos: string, secreto: string) {
  return createHmac("sha256", secreto).update(datos).digest("base64url");
}
export function crear(perfil: string, persona: string, secreto: string, ahora = Date.now()): string {
  const cuerpo = Buffer.from(JSON.stringify({ perfil, persona, vence: ahora + HORAS * 3600_000 })).toString("base64url");
  return `${cuerpo}.${firma(cuerpo, secreto)}`;
}
export function leer(cookie: string | undefined, secreto: string, ahora = Date.now()): Sesion | null {
  if (!cookie || !secreto) return null;
  const [cuerpo, f] = cookie.split(".");
  if (!cuerpo || !f) return null;
  const esperada = firma(cuerpo, secreto);
  if (f.length !== esperada.length || !timingSafeEqual(Buffer.from(f), Buffer.from(esperada))) return null;
  try {
    const s = JSON.parse(Buffer.from(cuerpo, "base64url").toString()) as Sesion;
    return s.vence > ahora ? s : null;
  } catch { return null; }
}
