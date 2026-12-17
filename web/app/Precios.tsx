"use client";
import { useEffect, useState } from "react";
import { cartelDePrecio, htmlCarteles, plata, type CartelPrecio } from "@/lib/carteles";

const caja: React.CSSProperties = { background: "#fff", border: "1px solid #e6d9ec", borderRadius: 12, padding: 12, margin: "8px 0" };

async function leerCodigo(file: File): Promise<string | null> {
  const { readBarcodes, prepareZXingModule } = await import("zxing-wasm/reader");
  prepareZXingModule({ overrides: { locateFile: (p: string, pref: string) => (p.endsWith(".wasm") ? "/" + p : pref + p) } });
  const bmp = await createImageBitmap(file);
  const c = document.createElement("canvas"); c.width = bmp.width; c.height = bmp.height;
  const ctx = c.getContext("2d")!; ctx.drawImage(bmp, 0, 0);
  const r = await readBarcodes(ctx.getImageData(0, 0, c.width, c.height), { formats: ["EAN13", "EAN8", "UPCA", "UPCE", "Code128"], tryHarder: true, maxNumberOfSymbols: 1 });
  return r[0]?.text ?? null;
}

// Escáner de Precios: cada producto escaneado se suma a la lista; Imprimir todos y Limpiar. Precio regular de Zafiro.
export default function Precios() {
  const [lista, setLista] = useState<CartelPrecio[]>([]); const [codigo, setCodigo] = useState(""); const [msg, setMsg] = useState("");
  useEffect(() => { try { setLista(JSON.parse(localStorage.getItem("lista_carteles") ?? "[]")); } catch {} }, []);
  useEffect(() => { localStorage.setItem("lista_carteles", JSON.stringify(lista)); }, [lista]);

  async function agregar(texto: string) {
    const c = texto.replace(/\D/g, ""); if (c.length < 6) return;
    const r = await fetch("/api/precio?codigo=" + c); const j = await r.json();
    if (!r.ok) return setMsg("⚠️ " + j.error);
    if (!j.producto) return setMsg(j.sinPrecio ? "⚠️ Ese producto está en Zafiro pero sin precio." : "❌ No está en la lista de Zafiro.");
    const p = j.producto;
    setLista((l) => (l.some((x) => x.codigo === p.ean) ? l : [...l, cartelDePrecio(p.producto, p.presentacion, p.ean, p.precio)]));
    setMsg(`✅ ${p.producto} ${p.presentacion} · ${plata(p.precio)}`); setCodigo("");
  }
  async function foto(e: React.ChangeEvent<HTMLInputElement>) {
    const f = e.target.files?.[0]; e.target.value = ""; if (!f) return;
    setMsg("Leyendo…");
    try { const c = await leerCodigo(f); c ? await agregar(c) : setMsg("No pude leer el código. Probá más cerca y sin reflejos."); } catch { setMsg("No pude abrir la foto."); }
  }
  function imprimir() {
    const w = window.open("", "_blank"); if (!w) return setMsg("El navegador bloqueó la ventana. Permitila e intentá de nuevo.");
    w.document.write(htmlCarteles(lista, true)); w.document.close();
  }
  return (
    <div style={caja}>
      <b>🏷️ Gestión de Precios · Escáner</b>
      <p style={{ margin: "6px 0" }}>Sacá una foto al código de barras, o escribilo / pegalo.</p>
      <input type="file" accept="image/*" capture="environment" onChange={foto} />
      <input value={codigo} inputMode="numeric" placeholder="Código de barras" onChange={(e) => { setCodigo(e.target.value); if (e.target.value.replace(/\D/g, "").length >= 13) agregar(e.target.value); }}
        style={{ display: "block", margin: "8px 0", padding: 8, fontSize: 16, width: "90%" }} />
      {msg && <p>{msg}</p>}
      {lista.map((c) => (
        <div key={c.codigo} style={{ ...caja, display: "flex", justifyContent: "space-between" }}>
          <span><b>{c.nombre}</b><br /><small>{c.codigo} · {plata(c.regular)}</small></span>
          <button onClick={() => setLista((l) => l.filter((x) => x.codigo !== c.codigo))}>✖</button>
        </div>
      ))}
      {lista.length > 0 && <div style={{ display: "flex", gap: 8 }}>
        <button onClick={imprimir} style={{ background: "#8B5A9E", color: "#fff", border: 0, borderRadius: 8, padding: "10px 16px" }}>🖨️ Imprimir todos ({lista.length})</button>
        <button onClick={() => setLista([])}>Limpiar</button>
      </div>}
    </div>
  );
}
