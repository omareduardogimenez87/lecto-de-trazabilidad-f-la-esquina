import { NextResponse } from "next/server";
import { cookies } from "next/headers";
import { leer } from "@/lib/sesion";
import { PERFILES } from "@/lib/perfiles";
import { parsearGs1 } from "@/lib/gs1";
import { esDuplicado, filaNueva, guardarRegistros, leerRegistros } from "@/lib/registro";

async function sesion() {
  const s = leer((await cookies()).get("sesion")?.value, process.env.SESSION_SECRET ?? "");
  return s && PERFILES[s.perfil]?.ve.includes("trazabilidad") ? s : null;
}

// Guarda lecturas de DataMatrix ya decodificadas en el celular. Descarta sin preguntar lo ya cargado (GTIN + serie).
export async function POST(req: Request) {
  const s = await sesion();
  if (!s) return NextResponse.json({ error: "No autorizado" }, { status: 403 });
  const { lecturas, persona } = (await req.json()) as { lecturas: { texto: string; archivo?: string; fechaFoto?: string }[]; persona?: string };
  const usuario = s.persona || persona || "";
  if (!usuario) return NextResponse.json({ error: "Falta elegir quién sos" }, { status: 400 });
  try {
    const existentes = await leerRegistros();
    const nuevas = [] as ReturnType<typeof filaNueva>[]; let repetidas = 0; const dudosas: string[] = [];
    for (const l of lecturas.slice(0, 50)) {
      const g = parsearGs1(l.texto);
      if (!g.gtin || !g.serie) { dudosas.push(l.archivo ?? "foto"); continue; }
      if (esDuplicado([...existentes, ...nuevas], g.gtin, g.serie)) { repetidas++; continue; }
      nuevas.push(filaNueva({ fecha_foto: l.fechaFoto, origen_fecha_foto: l.fechaFoto ? "EXIF de la foto" : "fecha de carga", usuario, sucursal: "Mitre", archivo_foto: l.archivo, gtin: g.gtin, serie: g.serie, lote: g.lote, vencimiento: g.vencimiento, elaboracion: g.elaboracion, fuente: g.fuente, estado: "Leído del DataMatrix", gtin_valido: g.gtinValido ? "True" : "False", avisos: g.avisos.join("; ") }));
    }
    if (nuevas.length) await guardarRegistros(nuevas);
    return NextResponse.json({ guardadas: nuevas.length, repetidas, dudosas });
  } catch (e) { return NextResponse.json({ error: "Google está ocupado, probá de nuevo: " + String(e).slice(0, 100) }, { status: 502 }); }
}
