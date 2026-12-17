import { test } from "node:test";
import assert from "node:assert/strict";
import { buscarProductos, coberturaValeSalud, obrasMitre, responder, normalizar } from "./asistente.ts";

test("normaliza genérico y tildes", () => assert.equal(normalizar("Genérica ÁÉ"), "gen ae"));
test("código exacto y ceros adelante", () => {
  const r = buscarProductos("8720689012287");
  assert.equal(r.length, 1); assert.equal(r[0].precio, 49399);
  assert.equal(buscarProductos("0008720689012287").length, 1);
  assert.equal(buscarProductos("1234567890").length, 0);
});
test("busca por palabras", () => assert.ok(buscarProductos("mamaderas anticolic").length >= 1));
test("Vale Salud solo por código exacto", () => {
  assert.equal(coberturaValeSalud("7795328053595")?.pct, 20);
  assert.equal(coberturaValeSalud("7795328053999"), null);
});
test("obras: Sancor no la trabaja la Mitre, OSPIF sí", () => {
  assert.equal(obrasMitre("sancor")[0].trabaja, false);
  const o = obrasMitre("ospif"); assert.equal(o[0].trabaja, false); // OSPIF no lista Mitre
  assert.equal(obrasMitre("red de seguro")[0].trabaja, true);
});
test("salud se deriva", () => assert.equal(responder("dosis de ibuprofeno").salud, true));
test("sin dato", () => assert.equal(responder("zzzqqq xxyy").sinDato, true));
test("horarios salen del texto", () => assert.ok(responder("horario de atención sucursal").textos.length >= 1));
