# Stack: Python + FastAPI

Archivos listos para copiar a un proyecto FastAPI (probados en un proyecto real).

| Archivo | Qué hace |
|---|---|
| `lint-on-edit` | Reglas del hook lint-on-edit de Claude Code (spec 0004). Cópialo a `.blueprint/lint-on-edit`. |
| `.github/workflows/ci.yml` | Jobs `tests` (Ruff, una sola cabeza de Alembic, pytest contra Postgres), `audit` (pip-audit) y `contract-export` (contrato al día). Ajusta versiones de Python y la base. |
| `pyproject.toml` | Ruff con reglas E, W, F, B y S (seguridad). |
| `.pre-commit-config.yaml` | Ruff y ganchos básicos (conflictos, archivos grandes, llaves privadas). |
| `app/scripts/export_openapi.py` | Escribe `docs/contract/openapi.json` desde `app.main:app`; `--check` en CI. Cambia el import si tu app vive en otro lado. |

Notas:

- Los gates comunes (secretos, CHANGELOG y compatibilidad del contrato) están en `.github/workflows/quality-gates.yml`, que instala el blueprint. Este CI solo trae lo del stack; `contract-export` revisa que el contrato esté al día.
- `code-paths`: rutas que cuentan como código para el gate de CHANGELOG; el instalador las pone en `quality-gates.yml`.
- Si tienes rutas con `include_in_schema=False` que algún cliente llama, no quedarán en el contrato. Decide si deben estar.
- **Secretos al arrancar:** valida la configuración al iniciar la app (por ejemplo, con `pydantic-settings`) y no arranques en producción si falta un secreto o tiene un valor de ejemplo. Un error al arrancar es mejor que uno en la primera petición.
- Agrega un test que exija el contrato al día (`assert CONTRACT.read_text() == render()`), así falla también en local.
