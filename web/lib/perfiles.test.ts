import { test } from "node:test";
import assert from "node:assert/strict";
import { buscarNombre, buscarClave, limpiar } from "./perfiles.ts";
import { crear, leer } from "./sesion.ts";

test("login por apodo ignora mayúsculas, tildes y espacios", () => {
  assert.deepEqual(buscarNombre("  Gasti "), ["Repo y Mantenimiento", "Gastón"]);
  assert.deepEqual(buscarNombre("ROC"), ["Germán", "Germán"]);
  assert.equal(buscarNombre("mitre"), null);
  assert.equal(limpiar("Analía "), "analia");
});
test("clave de perfil sale del entorno", () => {
  assert.equal(buscarClave("abc", { CLAVE_OMAR: "abc" }), "Omar");
  assert.equal(buscarClave("x", { CLAVE_OMAR: "abc" }), null);
  assert.equal(buscarClave("", { CLAVE_OMAR: "" }), null);
});
test("sesión firmada: vale, vence y detecta cambios", () => {
  const c = crear("Omar", "Omar", "sec", 1000);
  assert.equal(leer(c, "sec", 2000)?.persona, "Omar");
  assert.equal(leer(c, "otro", 2000), null);
  assert.equal(leer(c, "sec", 1000 + 13 * 3600_000), null);
  assert.equal(leer(c.replace(/^./, "x"), "sec", 2000), null);
});
