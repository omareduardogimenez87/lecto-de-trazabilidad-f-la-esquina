"use client";
import { useState } from "react";
import type { Respuesta } from "@/lib/asistente";

const plata = (n: number | null) => (n == null ? "sin precio" : "$ " + n.toLocaleString("es-AR", { minimumFractionDigits: 2 }));
const caja: React.CSSProperties = { background: "#fff", border: "1px solid #e6d9ec", borderRadius: 12, padding: 12, margin: "8px 0" };

export default function Asistente() {
  const [q, setQ] = useState(""); const [r, setR] = useState<Respuesta | null>(null); const [cargando, setCargando] = useState(false);
  async function buscar(e: React.FormEvent) {
    e.preventDefault(); if (!q.trim()) return;
    setCargando(true);
    const res = await fetch("/api/asistente?q=" + encodeURIComponent(q));
    setR(res.ok ? await res.json() : null); setCargando(false);
  }
  return (
    <div style={{ ...caja, background: "#f4ecf7" }}>
      <b>🔎 Asistente La Esquina</b>
      <form onSubmit={buscar} style={{ display: "flex", gap: 6, margin: "8px 0" }}>
        <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Producto, código de barras u obra social"
          style={{ flex: 1, fontSize: 16, padding: 8, borderRadius: 8, border: "1px solid #ccc" }} />
        <button style={{ background: "#8B5A9E", color: "#fff", border: 0, borderRadius: 8, padding: "0 14px" }}>Buscar</button>
      </form>
      {cargando && <p>Buscando…</p>}
      {r?.mensaje && <div style={caja}>{r.mensaje}</div>}
      {r?.obras.map((o) => (
        <div key={o.obra} style={{ ...caja, borderColor: o.trabaja ? "#4caf50" : "#e53935" }}>
          <b>{o.trabaja ? "✅ SÍ" : "❌ NO"}</b> · La Mitre {o.trabaja ? "trabaja" : "no trabaja"} {o.obra}
          {o.nota && <div><small>{o.nota}</small></div>}
          {o.fuente === "cartel" && <div><small>⚠️ Dato del cartel viejo: a confirmar con Germán o la farmacéutica.</small></div>}
        </div>
      ))}
      {r?.productos.map((p) => (
        <div key={p.ean} style={caja}>
          <b>{p.producto}</b> {p.presentacion}<br /><small>{p.laboratorio} · código {p.ean}</small><br />
          Precio regular Zafiro: <b>{plata(p.precio)}</b>
          {p.vale && <div>✅ Vale Salud cubre {p.vale.pct} %</div>}
        </div>
      ))}
      {r && r.valeOtraPresentacion.length > 0 && (
        <div style={caja}>⚠️ Vale Salud cubre este producto, pero en otra presentación (el % no vale para esta):
          {r.valeOtraPresentacion.map((v) => <div key={v.ean}><small>{v.nombre} {v.presentacion} {v.potencia}: {v.pct} %</small></div>)}
        </div>
      )}
      {r?.textos.map((s) => (
        <details key={s.titulo} style={caja}><summary><b>{s.titulo}</b></summary><pre style={{ whiteSpace: "pre-wrap", fontFamily: "inherit" }}>{s.texto}</pre></details>
      ))}
    </div>
  );
}
