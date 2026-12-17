// Tipos y listas de pedidos (sin Google ni Node): sirven en el servidor y en el navegador.
export const COLUMNAS_PEDIDOS = ["id", "fecha", "usuario", "puesto", "tipo", "mensaje", "estado", "cambio_el", "finalizado_el", "archivado_el", "area", "procesa", "foto", "urgente"] as const;
export type Pedido = Record<(typeof COLUMNAS_PEDIDOS)[number], string>;
export const PESTANA = "Pedidos Germán";
export const ESTADOS = ["nuevo", "visto", "en proceso", "procesado", "finalizado"] as const;
export const ETIQUETAS: Record<string, string> = { nuevo: "🆕 Sin ver", visto: "👀 Visto", "en proceso": "🔧 En proceso", procesado: "✅ Procesado", finalizado: "🏁 Finalizado" };
export const TIPOS = ["🚫 Faltante", "📦 Pedido de reposición", "💡 Sugerencia", "⚠️ Incidencia", "💰 Reclamo diferencias en haberes/hs extras", "🧾 Datos clientes Zafiro", "📝 Otro"];
export const GRUPOS: Record<string, string[]> = {
  "🚫 Faltantes / diferencia de stock": ["🚫 Faltante"],
  "📦 Pedido de reposición": ["📦 Pedido de reposición"],
  "💰 Diferencias en haberes / hs extras": ["💰 Reclamo diferencias en haberes/hs extras"],
  "🧾 Datos clientes Zafiro": ["🧾 Datos clientes Zafiro"],
  "📝 Otros tipos de reclamos": [],
};
export function grupoDe(tipo: string): string {
  return Object.entries(GRUPOS).find(([, t]) => t.includes(tipo))?.[0] ?? "📝 Otros tipos de reclamos";
}

