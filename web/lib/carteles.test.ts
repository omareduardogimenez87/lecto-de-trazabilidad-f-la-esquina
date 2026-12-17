import { test } from "node:test";
import assert from "node:assert/strict";
import { plata, nombreDelCartel, cartelDePrecio, htmlCarteles, tamanoNombre } from "./carteles.ts";

test("plata con miles, coma y redondeo hacia arriba en la mitad", () => {
  assert.equal(plata(6850), "$6.850,00"); assert.equal(plata(49399), "$49.399,00");
  assert.equal(plata(2283.225), "$2.283,23"); assert.equal(plata(0.5), "$0,50"); assert.equal(plata(1234567.891), "$1.234.567,89");
});
test("nombre en mayúsculas y abreviado sin tocar la primera palabra", () => {
  assert.equal(nombreDelCartel("Ibupirac", "400 mg x 20"), "IBUPIRAC 400 MG X 20");
  const n = nombreDelCartel("Tafirol", "Rapida Accion comprimidos recubiertos blister x 30 unidades");
  assert.ok(n.startsWith("TAFIROL")); assert.ok(n.includes("RAP ACC"));
});
test("letra del nombre baja hasta 7 pt", () => {
  assert.equal(tamanoNombre("IBUPIRAC"), 11); assert.ok(tamanoNombre("X".repeat(60)) === 7);
});
test("html: 7 carteles = 2 hojas, sin carteles falla", () => {
  const c = cartelDePrecio("Ibupirac", "400", "7790000000001", 1500);
  const h = htmlCarteles(Array(7).fill(c));
  assert.equal(h.split('class="hoja"').length - 1, 2); assert.ok(h.includes("$1.500,00") && h.includes("PRECIO REGULAR"));
  assert.throws(() => htmlCarteles([]));
});
