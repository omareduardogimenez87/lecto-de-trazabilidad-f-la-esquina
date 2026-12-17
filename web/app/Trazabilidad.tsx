"use client";
import { useState } from "react";

type Estado = { archivo: string; texto?: string; error?: string };
const caja: React.CSSProperties = { background: "#fff", border: "1px solid #e6d9ec", borderRadius: 12, padding: 12, margin: "8px 0" };

// Lee el DataMatrix de cada foto en el propio celular (zxing-wasm). No se guardan fotos: solo el texto leído.
async function leerFoto(file: File): Promise<Estado> {
  try {
    const { readBarcodes, prepareZXingModule } = await import("zxing-wasm/reader");
    // El .wasm se sirve desde esta misma web (public/), no desde un CDN.
    prepareZXingModule({ overrides: { locateFile: (p: string, pref: string) => (p.endsWith(".wasm") ? "/" + p : pref + p) } });
    const bmp = await createImageBitmap(file);
    const c = document.createElement("canvas"); c.width = bmp.width; c.height = bmp.height;
    const ctx = c.getContext("2d")!; ctx.drawImage(bmp, 0, 0);
    const r = await readBarcodes(ctx.getImageData(0, 0, c.width, c.height), { formats: ["DataMatrix"], tryHarder: true, maxNumberOfSymbols: 1 });
    return r[0]?.text ? { archivo: file.name, texto: r[0].text } : { archivo: file.name, error: "No pude leer el cuadradito. Sacá otra foto más cerca y sin reflejos." };
  } catch { return { archivo: file.name, error: "No pude abrir la foto. Probá con otra." }; }
}

export default function Trazabilidad() {
  const [res, setRes] = useState<Estado[]>([]); const [msg, setMsg] = useState(""); const [ocupado, setOcupado] = useState(false);
  async function elegir(e: React.ChangeEvent<HTMLInputElement>) {
    const files = [...(e.target.files ?? [])]; e.target.value = "";
    if (!files.length) return;
    setOcupado(true); setMsg("Leyendo…");
    const leidas = await Promise.all(files.map(leerFoto));
    setRes(leidas);
    const buenas = leidas.filter((l) => l.texto);
    if (!buenas.length) { setMsg(""); setOcupado(false); return; }
    const r = await fetch("/api/trazabilidad", { method: "POST", body: JSON.stringify({ lecturas: buenas.map((l) => ({ texto: l.texto, archivo: l.archivo })) }) });
    const j = await r.json();
    setMsg(r.ok ? `✅ Guardadas ${j.guardadas}. Ya estaban cargadas: ${j.repetidas}.${j.dudosas?.length ? ` Sin serie (sacá otra foto): ${j.dudosas.join(", ")}` : ""}` : `⚠️ ${j.error}`);
    setOcupado(false);
  }
  return (
    <div style={caja}>
      <b>📷 Control de trazabilidad</b>
      <p style={{ margin: "6px 0" }}>Sacá una foto al cuadradito (DataMatrix) del envase, o elegí varias de la galería.</p>
      <input type="file" accept="image/*" multiple capture="environment" onChange={elegir} disabled={ocupado} />
      {msg && <p>{msg}</p>}
      {res.filter((r) => r.error).map((r) => <p key={r.archivo} style={{ color: "crimson" }}>{r.archivo}: {r.error}</p>)}
    </div>
  );
}
