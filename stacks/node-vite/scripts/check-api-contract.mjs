#!/usr/bin/env node
// Revisa que cada ruta que llama el front exista en el contrato de la API
// (OpenAPI), con el mismo método. Así, una ruta mal escrita o una ruta que la API
// quitó se detecta antes de desplegar, no en producción.
//
//   node scripts/check-api-contract.mjs [contrato] [--resources <archivo>] [--call-re <regex>]
//
// contrato:    argumento, $CONTRACT o ../api/docs/contract/openapi.json
// --resources: archivo con las llamadas; $API_RESOURCES o src/api/resources.js
// --call-re:   regex de una llamada con grupos (método, comilla, ruta); $API_CALL_RE o api.get("…")
// Códigos: 0 todas existen, 1 alguna no existe, 2 falta un archivo o un argumento.

import { readFileSync, existsSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const root = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const options = { positional: [] };
for (let i = 2; i < process.argv.length; i++) {
  const arg = process.argv[i];
  if (arg === "--resources" || arg === "--call-re") {
    if (i + 1 >= process.argv.length) { console.error(`${arg} necesita un valor.`); process.exit(2); }
    options[arg] = process.argv[++i];
  } else options.positional.push(arg);
}
const contractPath = resolve(options.positional[0] || resolve(root, process.env.CONTRACT || "../api/docs/contract/openapi.json"));
const resourcesPath = resolve(options["--resources"] || resolve(root, process.env.API_RESOURCES || "src/api/resources.js"));
const callPattern = options["--call-re"] || process.env.API_CALL_RE || String.raw`\bapi\.(get|post|put|patch|delete)\(\s*(["\`])((?:\\.|(?!\2).)*)\2`;

for (const [what, path] of [["el contrato", contractPath], ["el archivo de llamadas", resourcesPath]]) {
  if (!existsSync(path)) {
    console.error(`No encuentro ${what} en ${path}.`);
    process.exit(2);
  }
}

// "/orders/{order_id}/remind" → "/orders/{}/remind"
const normalize = (path) => path.replace(/\{[^}]+\}/g, "{}").replace(/\/+$/, "") || "/";

const contract = JSON.parse(readFileSync(contractPath, "utf8"));
const known = new Set();
for (const [path, item] of Object.entries(contract.paths || {})) {
  for (const method of Object.keys(item)) known.add(`${method.toUpperCase()} ${normalize(path)}`);
}

// Literal path of a call: "…" or `…` (with ${…} inside).
function literalPath(raw) {
  let path = raw.replace(/\$\{[^}]*\}/g, "{}");
  path = path.split("?")[0];
  return path;
}

const source = readFileSync(resourcesPath, "utf8");
const calls = [];
let callRe;
try {
  callRe = new RegExp(callPattern, "g");
} catch (error) {
  console.error(`--call-re no es una expresión válida: ${error.message}`);
  process.exit(2);
}
for (const m of source.matchAll(callRe)) {
  calls.push({ method: m[1].toUpperCase(), path: literalPath(m[3]), line: source.slice(0, m.index).split("\n").length });
}
// Direct links like `${API_BASE}/public/orders/${token}/receipt.pdf` are GETs.
const linkRe = /`\$\{API_BASE\}(\/[^`]*)`/g;
for (const m of source.matchAll(linkRe)) {
  calls.push({ method: "GET", path: literalPath(m[1]), line: source.slice(0, m.index).split("\n").length });
}

const missing = [];
for (const call of calls) {
  const path = normalize(call.path);
  // `/products${qs}` builds the query string in an expression: drop a trailing {}.
  const candidates = [path, normalize(path.replace(/\{\}$/, ""))];
  if (!candidates.some((p) => known.has(`${call.method} ${p}`))) missing.push(call);
}

console.log(`${calls.length} llamadas revisadas contra ${known.size} rutas del contrato.`);
if (missing.length) {
  console.error(`${missing.length} llamada(s) a rutas que la API no tiene:`);
  for (const c of missing) console.error(`  ${resourcesPath}:${c.line}  ${c.method} ${c.path}`);
  process.exit(1);
}
console.log("Todas las llamadas existen en la API.");
