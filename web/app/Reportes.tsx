"use client";
import { useEffect, useState } from "react";
import { ESTADOS, ETIQUETAS, GRUPOS, TIPOS, grupoDe, type Pedido } from "@/lib/pedidos-cliente";

const caja: React.CSSProperties = { background: "#fff", border: "1px solid #e6d9ec", borderRadius: 12, padding: 12, margin: "8px 0" };

export function HacerReporte({ persona }: { persona: string }) {
  const [tipo, setTipo] = useState(""); const [mensaje, setMensaje] = useState(""); const [quien, setQuien] = useState(persona); const [msg, setMsg] = useState("");
  async function enviar() {
    const r = await fetch("/api/pedidos", { method: "POST", body: JSON.stringify({ tipo, mensaje, persona: quien }) });
    const j = await r.json();
    if (r.ok) { setMsg("✅ Listo, Germán ya lo tiene."); setMensaje(""); setTipo(""); } else setMsg("⚠️ " + j.error);
  }
  return (
    <div style={caja}>
      <b>📨 Reportes a Germán (ROC)</b>
      {!persona && <input value={quien} onChange={(e) => setQuien(e.target.value)} placeholder="¿Quién reporta?" style={{ display: "block", margin: "6px 0", padding: 8, width: "90%" }} />}
      <div style={{ display: "flex", flexWrap: "wrap", gap: 6, margin: "8px 0" }}>
        {TIPOS.map((t) => <button key={t} onClick={() => setTipo(t)} style={{ padding: "6px 10px", borderRadius: 16, border: "1px solid #8B5A9E", background: tipo === t ? "#8B5A9E" : "#fff", color: tipo === t ? "#fff" : "#2b2233" }}>{t}</button>)}
      </div>
      <textarea value={mensaje} onChange={(e) => setMensaje(e.target.value)} rows={4} placeholder="Escribí el reporte" style={{ width: "95%", padding: 8, fontSize: 16 }} />
      <button disabled={!tipo || !mensaje.trim() || !quien} onClick={enviar} style={{ display: "block", marginTop: 8, background: "#8B5A9E", color: "#fff", border: 0, borderRadius: 8, padding: "10px 20px" }}>Enviar a Germán</button>
      {msg && <p>{msg}</p>}
    </div>
  );
}

export function Bandeja() {
  const [pedidos, setPedidos] = useState<Pedido[] | null>(null); const [error, setError] = useState(""); const [filtro, setFiltro] = useState("");
  async function cargar() {
    const r = await fetch("/api/pedidos"); const j = await r.json();
    if (r.ok) setPedidos(j.pedidos); else setError(j.error);
  }
  useEffect(() => { cargar(); }, []);
  async function cambiar(id: string, cambios: object) {
    await fetch("/api/pedidos", { method: "PATCH", body: JSON.stringify({ id, cambios }) }); cargar();
  }
  if (error) return <div style={caja}>⚠️ {error}</div>;
  if (!pedidos) return <div style={caja}>Cargando la bandeja…</div>;
  const lista = pedidos.filter((p) => !filtro || grupoDe(p.tipo) === filtro);
  return (
    <div style={caja}>
      <b>📬 Bandeja de Germán</b> <small>({pedidos.length})</small>
      <select value={filtro} onChange={(e) => setFiltro(e.target.value)} style={{ display: "block", margin: "6px 0", padding: 6 }}>
        <option value="">Todos los tipos</option>{Object.keys(GRUPOS).map((g) => <option key={g}>{g}</option>)}
      </select>
      {lista.length === 0 && <p>No hay reportes.</p>}
      {lista.map((p) => (
        <details key={p.id} style={{ ...caja, borderColor: p.urgente ? "#e53935" : "#e6d9ec" }}>
          <summary>{p.urgente && "🚨 "}{ETIQUETAS[p.estado]} · <b>{p.tipo}</b> · {p.usuario}<br /><small>{p.fecha}</small></summary>
          <p style={{ whiteSpace: "pre-wrap" }}>{p.mensaje}</p>
          {(p.area || p.procesa) && <p><small>Área: {p.area} · Procesa: {p.procesa}</small></p>}
          <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
            {ESTADOS.filter((e) => e !== p.estado).map((e) => <button key={e} onClick={() => cambiar(p.id, { estado: e })}>{ETIQUETAS[e]}</button>)}
            <button onClick={() => cambiar(p.id, { urgente: !p.urgente })}>{p.urgente ? "Quitar 🚨" : "🚨 Urgente"}</button>
            {p.estado === "finalizado" && <button onClick={() => cambiar(p.id, { archivar: true })}>🗄️ Archivar</button>}
          </div>
        </details>
      ))}
    </div>
  );
}
