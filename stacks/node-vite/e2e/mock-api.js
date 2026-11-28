// Simula la API con respuestas grabadas (e2e/fixtures/*.json) de la API real.
// Una petición sin simular falla la prueba y nada sale a internet.
import { readFileSync } from "node:fs";
import { API } from "../playwright.config.js";

export const fixture = (name) => JSON.parse(readFileSync(new URL(`./fixtures/${name}.json`, import.meta.url), "utf8"));
const cors = { "access-control-allow-origin": "*", "access-control-allow-headers": "*", "access-control-allow-methods": "*" };

/** routes: [[método, ruta, (request) => cuerpo | [status, cuerpo]], ...] */
export async function mockApi(page, routes) {
  const calls = { unexpected: [], external: [] };

  // Todo lo externo se corta; agrega aquí sustitutos si tu app navega a otros sitios.
  await page.route(/^https?:\/\/(?!localhost[:/]|api\.e2e\.test)/, (route) => {
    calls.external.push(route.request().url());
    return route.abort();
  });

  await page.route(`${API}/**`, async (route) => {
    const req = route.request();
    const { pathname } = new URL(req.url());
    if (req.method() === "OPTIONS") return route.fulfill({ status: 204, headers: cors });
    const match = routes.find(([m, p]) => m === req.method() && (p instanceof RegExp ? p.test(pathname) : p === pathname));
    if (!match) {
      calls.unexpected.push(`${req.method()} ${pathname}`);
      return route.fulfill({ status: 404, headers: cors, json: { detail: "No simulada" } });
    }
    const out = match[2](req);
    const [status, body] = Array.isArray(out) && typeof out[0] === "number" ? out : [200, out];
    return route.fulfill({ status, headers: cors, json: body });
  });

  return calls;
}
