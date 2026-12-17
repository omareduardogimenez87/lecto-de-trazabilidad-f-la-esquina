import { NextResponse } from "next/server";
import { cookies } from "next/headers";
import { leer } from "@/lib/sesion";
import { nombresDeHojas } from "@/lib/sheets";

// Prueba de conexión: solo Omar. Lista los nombres de las hojas de la planilla (no lee datos).
export async function GET() {
  const s = leer((await cookies()).get("sesion")?.value, process.env.SESSION_SECRET ?? "");
  if (s?.perfil !== "Omar") return NextResponse.json({ error: "No autorizado" }, { status: 403 });
  try { return NextResponse.json({ hojas: await nombresDeHojas() }); }
  catch (e) { return NextResponse.json({ error: String(e) }, { status: 500 }); }
}
