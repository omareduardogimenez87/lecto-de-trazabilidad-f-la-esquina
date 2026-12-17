import { test } from "node:test";
import assert from "node:assert/strict";
import { parsearGs1, gtinEsValido, fechaGs1 } from "./gs1.ts";
import { esDuplicado, filaNueva, aFilas, COLUMNAS } from "./registro.ts";

test("DataMatrix con paréntesis", () => {
  const l = parsearGs1("(01)07795312020770(21)11185T9C59E11T(17)280229(10)6F950A");
  assert.equal(l.gtin, "07795312020770"); assert.equal(l.serie, "11185T9C59E11T"); assert.equal(l.lote, "6F950A");
  assert.equal(l.vencimiento, "29/02/2028"); assert.equal(l.gtinValido, true);
});
test("DataMatrix crudo con separador GS", () => {
  const l = parsearGs1("]d20107795312020770" + "21ABC123\x1d" + "17280200" + "10LOTE9");
  assert.equal(l.serie, "ABC123"); assert.equal(l.lote, "LOTE9"); assert.equal(l.vencimiento, "29/02/2028");
});
test("GTIN malo avisa", () => {
  assert.equal(gtinEsValido("07795312020771"), false);
  assert.ok(parsearGs1("(01)07795312020771(21)X").avisos.length === 1);
});
test("fecha día 00 = fin de mes", () => assert.equal(fechaGs1("270200"), "28/02/2027"));
test("duplicado por GTIN + serie", () => {
  assert.equal(esDuplicado([{ gtin: "1", serie: "a" }], "1", "a"), true);
  assert.equal(esDuplicado([{ gtin: "1", serie: "a" }], "1", "b"), false);
  assert.equal(esDuplicado([], "", "a"), false);
});
test("fila nueva y lectura de la hoja", () => {
  const f = filaNueva({ gtin: "07795312020770" });
  assert.match(f.fecha_registro, /^\d{2}\/\d{2}\/\d{4} \d{2}:\d{2}:\d{2}$/);
  assert.equal(aFilas([[...COLUMNAS], ["x", ...Array(17).fill("")]])[0].fecha_registro, "x");
});
test("separador <GS> de zxing-wasm", () => {
  const l = parsearGs1("010779531202077021ABC123<GS>1728022910LOTE9");
  assert.equal(l.serie, "ABC123"); assert.equal(l.lote, "LOTE9"); assert.equal(l.vencimiento, "29/02/2028");
});
