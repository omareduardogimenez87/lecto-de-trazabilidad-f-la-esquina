import { NextResponse } from "next/server";
import { cookies } from "next/headers";
import { leer } from "@/lib/sesion";
import { PERFILES } from "@/lib/perfiles";
import { cambiarPedido, guardarPedido, leerPedidos, pedidoNuevo, TIPOS } from "@/lib/pedidos";

async function sesion() {
  return leer((await cookies()).get("sesion")?.value, process.env.SESSION_SECRET ?? "");
}
const puede = (perfil: string, que: string) => (PERFILES[perfil]?.ve as string[] | undefined)?.includes(que);

// Bandeja de Germán: solo perfiles con "bandeja" (Germán y Omar).
export async function GET() {
  const s = await sesion();
  if (!s || !puede(s.perfil, "bandeja")) return NextResponse.json({ error: "No autorizado" }, { status: 403 });
  try { return NextResponse.json({ pedidos: (await leerPedidos()).filter((p) => !p.archivado_el).reverse() }); }
  catch (e) { return NextResponse.json({ error: "Google está ocupado: " + String(e).slice(0, 100) }, { status: 502 }); }
}
// Mandar un reporte: perfiles con "reportes".
export async function POST(req: Request) {
  const s = await sesion();
  if (!s || !puede(s.perfil, "reportes")) return NextResponse.json({ error: "No autorizado" }, { status: 403 });
  const { tipo, mensaje, persona } = (await req.json()) as { tipo?: string; mensaje?: string; persona?: string };
  const usuario = s.persona || persona || "";
  if (!usuario) return NextResponse.json({ error: "Falta elegir quién reporta" }, { status: 400 });
  if (!tipo || !TIPOS.includes(tipo) || !mensaje?.trim()) return NextResponse.json({ error: "Falta el tipo o el mensaje" }, { status: 400 });
  try { await guardarPedido(pedidoNuevo(usuario, "", tipo, mensaje.slice(0, 2000))); return NextResponse.json({ ok: true }); }
  catch (e) { return NextResponse.json({ error: "Google está ocupado, probá de nuevo: " + String(e).slice(0, 100) }, { status: 502 }); }
}
// Germán cambia estado, urgente, área, procesa o archiva.
export async function PATCH(req: Request) {
  const s = await sesion();
  if (!s || !puede(s.perfil, "bandeja")) return NextResponse.json({ error: "No autorizado" }, { status: 403 });
  const { id, cambios } = await req.json();
  try { return NextResponse.json({ ok: await cambiarPedido(String(id), cambios ?? {}) }); }
  catch (e) { return NextResponse.json({ error: String(e).slice(0, 120) }, { status: 400 }); }
}
