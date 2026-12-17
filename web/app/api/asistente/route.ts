import { NextResponse } from "next/server";
import { cookies } from "next/headers";
import { leer } from "@/lib/sesion";
import { PERFILES } from "@/lib/perfiles";
import { responder } from "@/lib/asistente";

export async function GET(req: Request) {
  const s = leer((await cookies()).get("sesion")?.value, process.env.SESSION_SECRET ?? "");
  if (!s || !PERFILES[s.perfil]?.ve.includes("asistente")) return NextResponse.json({ error: "No autorizado" }, { status: 403 });
  const q = new URL(req.url).searchParams.get("q") ?? "";
  return NextResponse.json(responder(q.slice(0, 200)));
}
