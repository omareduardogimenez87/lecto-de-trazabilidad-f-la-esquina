import { cookies } from "next/headers";
import { leer } from "@/lib/sesion";
import { PERFILES } from "@/lib/perfiles";
import Entrar from "./Entrar";
import Salir from "./Salir";
import Asistente from "./Asistente";
import Trazabilidad from "./Trazabilidad";
import Precios from "./Precios";
import { Bandeja, HacerReporte } from "./Reportes";

export const dynamic = "force-dynamic";
const TITULOS: Record<string, string> = {
  asistente: "🔎 Asistente La Esquina", trazabilidad: "📷 Control de trazabilidad", reportes: "📨 Reportes a Germán (ROC)",
  precios: "🏷️ Gestión de Precios", entrada: "📥 Bandeja de entrada", ti: "🛠️ Equipo TI",
};

export default async function Home() {
  const s = leer((await cookies()).get("sesion")?.value, process.env.SESSION_SECRET ?? "");
  if (!s) return <Entrar />;
  const p = PERFILES[s.perfil];
  return (
    <div>
      <p>Entraste como <b>{s.persona || s.perfil}</b> · <Salir /></p>
      {p.orden.map((k) => k === "asistente" ? <Asistente key={k} /> : k === "trazabilidad" ? <Trazabilidad key={k} /> : k === "precios" ? <Precios key={k} /> : k === "reportes" ? (
          <div key={k}>{s.perfil !== "Germán" && <HacerReporte persona={s.persona} />}{(p.ve as string[]).includes("bandeja") && <Bandeja />}</div>
        ) : (
        <div key={k} style={{ background: "#fff", border: "1px solid #e6d9ec", borderRadius: 12, padding: 14, margin: "10px 0" }}>
          {TITULOS[k] ?? k} <small style={{ color: "#999" }}>(próximamente)</small>
        </div>
      ))}
    </div>
  );
}
