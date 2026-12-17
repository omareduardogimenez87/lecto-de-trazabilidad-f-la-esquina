// Asistente La Esquina (port de lector/zafiro.py, vademecum.py, respuesta.py y consultas.py). Sin IA.
// Reglas de Edu: precio/ID/cobertura solo con coincidencia EXACTA de código de barras; no inventar; salud -> farmacéutica.
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { parsearCsv } from "./csv.ts";

export const SIN_DATO = "No tengo ese dato cargado. Consultá con Germán (ROC) o la farmacéutica.";
export const SALUD = "Eso lo responde la farmacéutica (Claudia Spinatto o Fernanda Caro). La app no da dosis, indicaciones ni consejos de salud.";
const PALABRAS_SALUD = ["dosis", "cuanto tomar", "cuantas veces", "cada cuanto", "para que sirve", "sirve para", "efecto", "contraindic", "embaraz", "lactancia", "amamant", "puedo tomar", "se puede tomar", "como se toma", "como tomar", "como se usa", "como usar", "indicacion", "mezclar con", "alcohol", "alergia a", "dolor de", "me duele", "le duele", "sintoma", "fiebre", "presion alta"];

export function normalizar(t: string): string {
  return String(t ?? "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/\bgener\w*/g, "gen");
}
const ceros = (c: string) => c.replace(/\D/g, "").replace(/^0+/, "");
const dir = (a: string) => join(process.cwd(), "data", a);

// ---------- Zafiro (lista de precios regulares) ----------
export type Producto = { ean: string; producto: string; presentacion: string; laboratorio: string; precio: number | null; fecha: string };
type FilaZ = Producto & { nombreN: string; id: string };
let _zafiro: { filas: FilaZ[]; porEan: Map<string, FilaZ>; porId: Map<string, FilaZ> } | null = null;

export function zafiro() {
  if (_zafiro) return _zafiro;
  const filas: FilaZ[] = parsearCsv(readFileSync(dir("Zafiro_Precios.csv"), "utf-8")).map((r) => {
    const [nombre, ...resto] = (r.descripcion ?? "").split("|");
    return {
      ean: r.ean, producto: nombre.trim(), presentacion: resto.join(" ").trim(), laboratorio: r.laboratorio ?? "",
      precio: r.precio ? Number(r.precio) : null, fecha: r.fecha ?? "", nombreN: normalizar(r.descripcion ?? ""), id: r.id ?? "",
    };
  });
  _zafiro = { filas, porEan: new Map(filas.map((f) => [ceros(f.ean), f])), porId: new Map(filas.filter((f) => f.id).map((f) => [ceros(f.id), f])) };
  return _zafiro;
}
const sinInterno = ({ nombreN, id, ...p }: FilaZ): Producto => p;

export function buscarProductos(texto: string, maximo = 8): Producto[] {
  const t = texto.trim(); const z = zafiro();
  if (/^\d{6,}$/.test(t)) {
    const f = z.porEan.get(ceros(t)) ?? z.porId.get(ceros(t));
    return f ? [sinInterno(f)] : [];
  }
  const palabras = normalizar(t).split(/\s+/).filter(Boolean);
  if (!palabras.length || palabras.reduce((n, w) => n + w.length, 0) < 3) return [];
  const hallados = z.filas.filter((f) => palabras.every((w) => f.nombreN.includes(w)));
  hallados.sort((a, b) => Number(a.precio == null) - Number(b.precio == null));
  return hallados.slice(0, maximo).map(sinInterno);
}

// ---------- Vale Salud (vademécum) ----------
export type Cobertura = { nombre: string; presentacion: string; potencia: string; laboratorio: string; pct: number; ean: string };
let _vale: Cobertura[] | null = null;
function vale(): Cobertura[] {
  return (_vale ??= parsearCsv(readFileSync(dir("Vademecum_Vale_Salud.csv"), "utf-8"), ";").map((r) => ({
    nombre: r["Nombre"], presentacion: r["Presentacion"], potencia: r["Potencia"], laboratorio: r["Laboratorio"],
    pct: Number(r["%Cobertura"]), ean: r["Código Barra"] ?? "",
  })));
}
/** Cobertura de Vale Salud SOLO si el código de barras coincide exacto (misma presentación). */
export function coberturaValeSalud(ean: string): Cobertura | null {
  const c = ceros(ean);
  return vale().find((v) => ceros(v.ean) === c) ?? null;
}
/** Productos del vademécum cuyo nombre tiene todas las palabras (para decir "cubre, pero en otra presentación"). */
export function valePorNombre(texto: string): Cobertura[] {
  const p = normalizar(texto).split(/\s+/).filter((w) => w.length >= 3);
  return p.length ? vale().filter((v) => p.every((w) => normalizar(`${v.nombre} ${v.presentacion}`).includes(w))) : [];
}

// ---------- Obras sociales por sucursal (la Mitre) ----------
export type ObraMitre = { obra: string; trabaja: boolean; nota: string; fuente: string };
let _obras: Record<string, string>[] | null = null;
export function obrasMitre(texto: string): ObraMitre[] {
  const filas = (_obras ??= parsearCsv(readFileSync(dir("Obras_Sociales_por_Sucursal.csv"), "utf-8"), ";"));
  const q = normalizar(texto);
  return filas.filter((r) => [r.obra, ...(r.alias ?? "").split(",")].map(normalizar).filter((n) => n.length >= 3).some((n) => q.includes(n)))
    .map((r) => {
      const lista = (r.sucursales ?? "").split(",").map((s) => s.trim());
      const trabaja = r.regla === "solo" ? lista.includes("Mitre") : !lista.includes("Mitre");
      return { obra: r.obra, trabaja, nota: r.nota ?? "", fuente: r.fuente ?? "" };
    });
}

// ---------- Texto de la Base de consultas + instructivos ----------
export type Seccion = { titulo: string; texto: string; archivo: string };
let _secciones: Seccion[] | null = null;
export function secciones(): Seccion[] {
  if (_secciones) return _secciones;
  const out: Seccion[] = [];
  for (const archivo of ["Base_Consultas_Mostrador_Mitre.md", "Instructivos_Zafiro.md"]) {
    const partes = readFileSync(dir(archivo), "utf-8").split(/^(?=#{2,3} )/m);
    for (const p of partes) {
      const titulo = (p.match(/^#{2,3} (.+)/)?.[1] ?? "").trim();
      if (!titulo || /^(0|11)[\.\s]/.test(titulo)) continue; // reglas internas y registro de cambios
      out.push({ titulo, texto: p.replace(/^#{2,3} .+\n/, "").trim(), archivo });
    }
  }
  return (_secciones = out);
}
const VACIAS = new Set("el la los las un una unos unas de del al a en y o que se es por para con como cual cuales donde quien quienes hay me mi tu su lo le si no esta estan son va van trabaja trabajan trabajamos tiene tienen sabes saber dato datos cuanto cuando".split(" "));
export function buscarTexto(texto: string, maximo = 3): Seccion[] {
  const p = normalizar(texto).split(/\s+/).filter((w) => w.length >= 3 && !VACIAS.has(w));
  if (!p.length) return [];
  return secciones()
    .map((s) => ({ s, n: p.filter((w) => normalizar(s.titulo + " " + s.texto).includes(w)).length, t: p.filter((w) => normalizar(s.titulo).includes(w)).length }))
    .filter((x) => x.n === p.length)
    .sort((a, b) => b.t - a.t || a.s.texto.length - b.s.texto.length)
    .slice(0, maximo).map((x) => x.s);
}

// ---------- Respuesta ----------
export type Respuesta = {
  salud: boolean; productos: (Producto & { vale: Cobertura | null })[]; obras: ObraMitre[]; valeOtraPresentacion: Cobertura[]; textos: Seccion[]; sinDato: boolean; mensaje?: string;
};
export function responder(consulta: string): Respuesta {
  const q = normalizar(consulta);
  if (PALABRAS_SALUD.some((s) => q.includes(s))) return { salud: true, productos: [], obras: [], valeOtraPresentacion: [], textos: [], sinDato: false, mensaje: SALUD };
  const obras = obrasMitre(consulta);
  const pideVale = /\bvale\b/.test(q);
  const sinObra = obras.reduce((t, o) => t.replace(normalizar(o.obra), " "), q).replace(/\bvale( salud)?\b/g, " ").trim();
  const productos = buscarProductos(sinObra).map((p) => ({ ...p, vale: coberturaValeSalud(p.ean) }));
  const valeOtraPresentacion = pideVale && !productos.some((p) => p.vale) ? valePorNombre(sinObra).slice(0, 5) : [];
  const textos = obras.length || productos.length ? [] : buscarTexto(consulta);
  const sinDato = !obras.length && !productos.length && !valeOtraPresentacion.length && !textos.length;
  return { salud: false, productos, obras, valeOtraPresentacion, textos, sinDato, mensaje: sinDato ? SIN_DATO : undefined };
}
