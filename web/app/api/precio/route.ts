import { NextResponse } from "next/server";
import { cookies } from "next/headers";
import { leer } from "@/lib/sesion";
import { PERFILES } from "@/lib/perfiles";
import { buscarProductos } from "@/lib/asistente";

// Precio regular de Zafiro por código EXACTO (regla de Edu: nunca el de otra presentación).
export async function GET(req: Request) {
  const s = leer((await cookies()).get("sesion")?.value, process.env.SESSION_SECRET ?? "");
  if (!s || !PERFILES[s.perfil]?.ve.includes("precios")) return NextResponse.json({ error: "No autorizado" }, { status: 403 });
  const codigo = (new URL(req.url).searchParams.get("codigo") ?? "").replace(/\D/g, "");
  if (codigo.length < 6) return NextResponse.json({ error: "Código muy corto" }, { status: 400 });
  const p = buscarProductos(codigo)[0];
  return NextResponse.json(p && p.precio != null ? { producto: p } : { producto: null, sinPrecio: !!p });
}
