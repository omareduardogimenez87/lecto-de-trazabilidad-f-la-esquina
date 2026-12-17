import { test } from "node:test";
import assert from "node:assert/strict";
import { aplicarCambios, aPedidos, COLUMNAS_PEDIDOS, grupoDe, pedidoNuevo } from "./pedidos.ts";

test("pedido nuevo queda en estado nuevo", () => {
  const p = pedidoNuevo("Silvia", "", "🚫 Faltante", "  falta ibuprofeno ", "abc");
  assert.equal(p.estado, "nuevo"); assert.equal(p.mensaje, "falta ibuprofeno"); assert.match(p.fecha, /^\d{2}\/\d{2}\/\d{4} /);
});
test("estados: fecha de cambio y de finalizado", () => {
  const p = pedidoNuevo("Silvia", "", "📝 Otro", "x", "a");
  const v = aplicarCambios(p, { estado: "en proceso", area: " Compras ", procesa: "Germán" }, "H1");
  assert.equal(v.cambio_el, "H1"); assert.equal(v.finalizado_el, ""); assert.equal(v.area, "Compras");
  const f = aplicarCambios(v, { estado: "finalizado", urgente: true }, "H2");
  assert.equal(f.finalizado_el, "H2"); assert.equal(f.urgente, "si");
  const n = aplicarCambios(f, { estado: "nuevo", urgente: false }, "H3");
  assert.equal(n.cambio_el, ""); assert.equal(n.finalizado_el, ""); assert.equal(n.urgente, "");
  assert.equal(aplicarCambios(n, { archivar: true }, "H4").archivado_el, "H4");
  assert.throws(() => aplicarCambios(n, { estado: "raro" }));
});
test("estados viejos se traducen", () => {
  const fila = (e: string) => COLUMNAS_PEDIDOS.map((c) => (c === "estado" ? e : ""));
  const r = aPedidos([[...COLUMNAS_PEDIDOS], fila("hecho"), fila("archivado"), fila("xx")]);
  assert.deepEqual(r.map((p) => p.estado), ["finalizado", "finalizado", "nuevo"]);
});
test("grupos del filtro", () => {
  assert.equal(grupoDe("🚫 Faltante"), "🚫 Faltantes / diferencia de stock");
  assert.equal(grupoDe("💡 Sugerencia"), "📝 Otros tipos de reclamos");
});
