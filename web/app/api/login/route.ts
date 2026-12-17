import { NextResponse } from "next/server";
import { buscarNombre, buscarClave } from "@/lib/perfiles";
import { crear, HORAS } from "@/lib/sesion";

export async function POST(req: Request) {
  const { clave } = (await req.json().catch(() => ({}))) as { clave?: string };
  const secreto = process.env.SESSION_SECRET ?? "";
  if (!secreto) return NextResponse.json({ error: "Falta SESSION_SECRET" }, { status: 500 });
  const porNombre = buscarNombre(clave ?? "");
  const perfil = porNombre?.[0] ?? buscarClave(clave ?? "");
  const persona = porNombre?.[1] ?? "";
  if (!perfil) return NextResponse.json({ error: "No reconozco esa clave" }, { status: 401 });
  const r = NextResponse.json({ ok: true });
  r.cookies.set("sesion", crear(perfil, persona, secreto), { httpOnly: true, secure: true, sameSite: "lax", path: "/", maxAge: HORAS * 3600 });
  return r;
}
