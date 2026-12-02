# Stack: Node + Vite (React)

Archivos listos para copiar a un front con Vite (probados en un proyecto real).

| Archivo | Qué hace |
|---|---|
| `lint-on-edit` | Reglas del hook lint-on-edit de Claude Code (spec 0004). Cópialo a `.blueprint/lint-on-edit`. |
| `.github/workflows/ci.yml` | Jobs `build` (npm audit, lint, Vitest, build) y `e2e` (Playwright, sube el reporte si falla). |
| `vitest.config.snippet.js` | Bloque `test` para `vite.config.js`. |
| `playwright.config.js` | Celular y computadora; levanta Vite con `VITE_API_URL` apuntando a una API falsa. |
| `e2e/mock-api.js` | Simula la API con respuestas grabadas; falla si hay una petición sin simular y corta todo lo externo. |
| `scripts/check-api-contract.mjs` | Revisa que cada ruta que llama el front exista en el contrato de la API. Configurable: `[contrato] --resources <archivo> --call-re <regex>`, o `CONTRACT`, `API_RESOURCES` y `API_CALL_RE`. |

Los gates comunes (secretos y CHANGELOG) están en `.github/workflows/quality-gates.yml`, que instala el blueprint; este CI solo trae lo del stack. `code-paths` tiene las rutas que cuentan como código para el gate de CHANGELOG.

Scripts de `package.json`:

```json
"test": "vitest run",
"test:e2e": "playwright test",
"check:api": "node scripts/check-api-contract.mjs"
```

Notas:

- **Proyecto sin tests ni lint todavía:** empieza solo con `npm ci`, `npm audit --omit=dev --audit-level=high`, `npm run build`, más los gates comunes de `quality-gates.yml`; agrega `lint`, `test` y `e2e` cuando existan los scripts.

- **Respuestas grabadas:** grábalas de la API real (un script que crea datos de ejemplo y guarda cada respuesta en `e2e/fixtures/`). Vuelve a grabarlas cuando el contrato avise un cambio.
- **Contrato en otro repo privado:** el `GITHUB_TOKEN` no lo puede leer. Usa un secreto con un token de solo lectura y haz que el job solo avise si falta.
- **Nada de tokens en `localStorage`:** cualquier script de la página los lee (XSS). Usa cookies `HttpOnly` y `Secure` que pone la API, y nada secreto en variables `VITE_`, que terminan en el build.
- Comprueba que las pruebas detectan errores: rompe a propósito una regla (p. ej. un precio) y confirma que fallan.
