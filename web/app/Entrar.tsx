"use client";
import { useState } from "react";
export default function Entrar() {
  const [clave, setClave] = useState(""); const [error, setError] = useState("");
  async function enviar(e: React.FormEvent) {
    e.preventDefault();
    const r = await fetch("/api/login", { method: "POST", body: JSON.stringify({ clave }) });
    if (r.ok) location.reload(); else setError((await r.json()).error ?? "Error");
  }
  return (
    <form onSubmit={enviar} style={{ marginTop: 60, textAlign: "center" }}>
      <h1 style={{ color: "#8B5A9E" }}>Farmacia La Esquina</h1>
      <p>Escribí tu nombre para entrar</p>
      <input value={clave} onChange={(e) => setClave(e.target.value)} type="password" autoFocus
        style={{ fontSize: 18, padding: 10, width: "80%", borderRadius: 8, border: "1px solid #ccc" }} />
      <div><button style={{ marginTop: 12, fontSize: 18, padding: "10px 24px", background: "#8B5A9E", color: "#fff", border: 0, borderRadius: 8 }}>Entrar</button></div>
      {error && <p style={{ color: "crimson" }}>{error}</p>}
    </form>
  );
}
