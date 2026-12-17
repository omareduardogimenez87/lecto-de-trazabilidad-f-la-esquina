"use client";
export default function Salir() {
  return <button onClick={async () => { await fetch("/api/logout", { method: "POST" }); location.reload(); }}>Salir</button>;
}
