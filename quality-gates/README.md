# Quality gates

Controles comunes que el CI hace cumplir en cualquier proyecto, sin importar el stack. La lógica vive en `tools/` (en el proyecto instalado, `.blueprint/tools/`). `github/quality-gates.yml` solo los conecta con GitHub Actions; el instalador lo deja en `.github/workflows/quality-gates.yml`. Diseño: [spec 0002](../docs/specs/0002-quality-gates.md).

## Catálogo

| Gate | Tipo | Herramienta | Cómo se omite |
|---|---|---|---|
| **Secretos** | Obligatorio | `check-secrets.sh` (Gitleaks fijado en `gitleaks.env`, `--redact`) | No se omite por commit. Un falso positivo va a `.gitleaksignore` (su huella), con revisión humana en el PR |
| **CHANGELOG** | Obligatorio | `check-changelog.sh` | `[skip-changelog: <motivo>]` en un commit del rango |
| **Contrato** compatible | Obligatorio con API (sin API no se instala) | `check-contract.sh` + `contract_diff.py` | `[breaking-contract: <motivo>]` en un commit del rango |
| Contrato al día, lint, tests, dependencias | Obligatorios si el stack los define | CI del stack (`stacks/<stack>/.github/workflows/ci.yml`) | No se omiten |
| ShellCheck, actionlint | Opcionales en el `check.sh` del blueprint; obligatorios en su CI (`CHECK_STRICT=1`) | Si están instalados | Opcional: NO EJECUTADO, sin bloquear. Estricto: NO EJECUTADO falla |

Una marca sin motivo no omite nada. Un agente **nunca** agrega una marca ni toca `.gitleaksignore` sin la aprobación explícita del usuario.

## Estados

| Estado | Código | En GitHub |
|---|---|---|
| APROBADO | 0 | — |
| NO APLICA | 0 | `::notice::` con el motivo (por ejemplo, no cambió código) |
| OMITIDO | 0 | `::warning::` con el commit y el motivo; se revisa en «Gates omitidos» del PR |
| FALLÓ | 1 | `::error::` |
| Uso incorrecto | 2 | `::error::` |
| NO EJECUTADO | 3 | `::error::` con el motivo; **el job falla** |

Cada herramienta termina con la línea `Resultado: <ESTADO>`. Ninguna muestra secretos, URLs con credenciales ni correos.

## Uso

```bash
.blueprint/tools/get-gitleaks.sh                       # una vez: Gitleaks fijado en .blueprint/bin/ (ignorada por git)
.blueprint/tools/check-secrets.sh [<base>]             # sin base: todo el historial
.blueprint/tools/check-changelog.sh <base> <head> [<regex de código>]
.blueprint/tools/check-contract.sh <base> <head> [docs/contract/openapi.json]
```

- **Rutas de código:** la variable `CODE_PATHS` del workflow, que el instalador llena con `stacks/<stack>/code-paths`. Vacía: todo cambio salvo `CHANGELOG.md`, `docs/` y `*.md`.
- **Sin commit base** (el primer push de una rama nueva), CHANGELOG y contrato quedan en NO EJECUTADO y el job falla. Abre un PR: ahí la base es la de la rama destino.
- El gate de CHANGELOG compara desde el punto donde nace la rama (el merge-base con la base), así que no le afecta que la rama destino haya avanzado. Por eso el checkout necesita `fetch-depth: 0`: en un clon superficial no hay merge-base y queda en NO EJECUTADO.
- **Dependencias:** bash, git y coreutils; `python3` para el contrato y para leer el reporte de Gitleaks; `curl` y `sha256sum` o `shasum` para `get-gitleaks.sh`. Gitleaks tiene checksum fijado para Linux (x86-64 y arm64) y macOS (arm64 y x86-64); el CI del blueprint lo valida en Linux x86-64, Linux arm64 y macOS arm64. En otra plataforma, instálalo a mano en esa versión y usa `GITLEAKS=<ruta>`.
- **Acciones de GitHub** fijadas por SHA de 40 caracteres, con la etiqueta en un comentario (`actions/checkout@<sha> # v7.0.1`). Para actualizar una, cambia el SHA y el comentario juntos, tomando el SHA del tag oficial.
- **Dependabot** lo hace por ti: un `.github/dependabot.yml` con `package-ecosystem: github-actions` abre cada semana un PR que cambia SHA y comentario juntos. El del blueprint (`.github/dependabot.yml`) sirve de ejemplo; copia lo que necesites, porque el instalador no lo agrega.
