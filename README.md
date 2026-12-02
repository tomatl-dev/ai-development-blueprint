# Plantilla de desarrollo

Metodología de desarrollo lista para copiar a cualquier proyecto, **sin depender del stack ni del proveedor de IA**. Cada pieza salió de un proyecto real (una API y su front) y se probó primero ahí.

## Principios

1. **El repo es la memoria.** Las reglas, decisiones y el estado del trabajo viven en archivos versionados, no en la cabeza de nadie ni en la memoria de un asistente.
2. **Una sola fuente de reglas para cualquier IA:** `AGENTS.md`. Los demás archivos (`CLAUDE.md`, `.github/copilot-instructions.md`) solo apuntan a él; Cursor y Codex lo leen sin archivos extra.
3. **Lo grande se especifica antes:** spec corta y aprobada; sus criterios de aceptación se vuelven tests antes del código.
4. **«Listo» = probado donde importa**, con evidencia (tabla «Estado verificado»).
5. **El CI hace cumplir lo que se puede automatizar:** tests, lint, CHANGELOG, contrato de la API, dependencias vulnerables.
6. **Ligera:** cada regla tiene que ganarse su lugar. Si no se usa, se quita.

## Ciclo

**Contexto** (`AGENTS.md` y la última sesión) → **producto** (PRD) → **función** (spec con criterios, plan y tareas, en los cambios L) → **decisión** (ADR) → **pruebas en rojo** → **verificación** (quality gates y Estado verificado) → **cierre** (handoff en `docs/sessions/`). Cada cambio se clasifica como S, M o L, con su preparación y su cierre en el `CONTRIBUTING.md` instalado. Detalle: [ARCHITECTURE §6](docs/ARCHITECTURE.md#6-metodología-en-los-artefactos).

## Qué trae

Cinco módulos ([ARCHITECTURE §2](docs/ARCHITECTURE.md#2-módulos)); `install.sh` los compone en el proyecto destino.

```
core/                           → se copia a la raíz del proyecto (no nombra IA, framework ni CI)
  AGENTS.md                     reglas para cualquier IA y persona (llenar los <!-- -->)
  CONTRIBUTING.md               flujo, CI, Definición de terminado, Estado verificado
  CHANGELOG.md                  Keep a Changelog + CalVer
  .github/pull_request_template.md
  docs/
    README.md                   índice Diátaxis
    architecture.md             C4 niveles 1 y 2
    modules.md, glossary.md, backlog.md
    adr/                        README (reglas), 0000-template, 0001 «adoptar esta metodología»
    specs/                      README (cuándo y cómo), 0000-template
    sessions/                   bitácora de sesiones: README y template
    contract/README.md          qué rompe y qué no; cómo se revisa
    operations/runbook.md       tareas + «No repetir»
    operations/corrections.md   cambios hechos a mano en producción
    integrations/_template.md
adapters/                       → uno por proveedor que lo necesita; solo apuntan a AGENTS.md
  claude/                       CLAUDE.md (importa AGENTS.md), .claude/skills/: new-spec, new-adr, close-session;
                                .claude/settings.json y hooks/: protect-env.py, lint-on-edit.py
  copilot/                      .github/copilot-instructions.md
tools/                          gates sin dependencias, con tests; se instalan en .blueprint/tools/
  check-secrets.sh              secretos con Gitleaks (--redact); get-gitleaks.sh lo obtiene fijado (gitleaks.env)
  check-changelog.sh            código cambiado sin entrada en CHANGELOG → FALLÓ
  check-contract.sh             contrato del commit base contra el actual (contract_diff.py, solo biblioteca estándar)
  maturity.py                   autoauditoría de madurez 0-5 de cualquier proyecto (no se instala; se corre desde el blueprint)
  check-private-terms.py        términos privados con una lista fuera del repo; nunca imprime el término (no se instala)
  gate-lib.sh                   estados y códigos comunes: APROBADO, NO APLICA, OMITIDO, FALLÓ, NO EJECUTADO
  tests/                        python3 -m unittest discover -s tools/tests
quality-gates/                  catálogo de gates (README) y workflow común github/quality-gates.yml
stacks/                         ejemplos probados, para copiar a mano; cada uno con su code-paths
  python-fastapi/               CI (Ruff, pytest+Postgres, pip-audit, contrato al día), pyproject, pre-commit, export_openapi.py
  node-vite/                    CI (audit, lint, Vitest, build, Playwright), API simulada para E2E, check de rutas contra el contrato
install.sh                      instalador no destructivo e idempotente (docs/specs/0001-installer.md)
VERSION                         versión del blueprint; única fuente de verdad
```

Los gates comunes (secretos, CHANGELOG y contrato) se describen en [quality-gates/README.md](quality-gates/README.md).

## Instalar en un proyecto

```bash
./install.sh --dry-run ~/repo/mi-proyecto "Mi proyecto" "Qué es, en una frase"   # primero, ver qué haría
./install.sh ~/repo/mi-proyecto "Mi proyecto" "Qué es, en una frase"
./install.sh --help
```

| Opción | Qué hace |
|---|---|
| `-n`, `--dry-run` | Simula: el mismo resumen, sin escribir nada en el destino |
| `--no-api` (alias `--sin-api`) | Proyecto sin API propia: sin `docs/contract/`, sin herramientas de contrato y sin las líneas marcadas `<!-- if:api -->` |
| `--adapters LISTA` | `claude`, `copilot`, `cursor` y `codex`, separados por comas. Por defecto, `claude,copilot`. Cursor y Codex leen `AGENTS.md` de forma nativa: se aceptan y no copian nada |
| `--stack NOMBRE` | Copia los ejemplos de `stacks/NOMBRE` a `.blueprint/stack/`, para revisarlos a mano |
| `--update-gitignore` | Agrega al `.gitignore` existente solo las líneas que faltan |

- **Nunca sobrescribe.** Cada archivo sale como **Creado**, **Omitido (idéntico)** o **Pendiente de revisión** (con su motivo), y el resumen final los lista. No sigue enlaces simbólicos dentro del destino.
- **Idempotente en cualquier día:** repetirlo no crea ni modifica nada. La fecha de la primera instalación se conserva en `.blueprint/version` y en el ADR 0001.
- **Revisa sin corregir:** `CLAUDE.md` sin `@AGENTS.md`, un `.gitignore` al que le faltan líneas, un CI que ya revisa el CHANGELOG y remotos de git con credenciales (sin mostrar la URL).
- Deja `.blueprint/version` (versión, fecha y opciones), `.blueprint/tools/` (los gates y, con API, las herramientas de contrato) y `.github/workflows/quality-gates.yml` (sin el job `contract` con `--no-api`). Agrega `.blueprint/bin/` al `.gitignore`, donde `get-gitleaks.sh` deja Gitleaks.
- **Códigos de salida:** `0` terminó (puede haber pendientes); `1` falló una escritura o el blueprint está roto (por ejemplo, `VERSION` inválido); `2` uso incorrecto; `3` destino inválido. Con 1, volver a correr el mismo comando completa la instalación.
- **Cambio incompatible:** el stack ya no es el cuarto argumento; usa `--stack`.
- **Requisitos:** bash ≥ 4, GNU coreutils (`ln -T`, `stat -c`, `chmod --reference`), `find`, `grep`, `sed` y `cmp`. git es opcional. Validado en Linux; macOS y Windows nativo están **sin validar**.

## Plan de adopción

Por fases; cada una deja el proyecto mejor aunque no sigas con la siguiente.

| Fase | Qué | Listo cuando |
|---|---|---|
| 0. Contexto | `AGENTS.md` lleno, adaptadores de IA, ADR 0001 aceptado | Una sesión nueva arranca sin depender de la memoria |
| 1. Guardas | Revisión de secretos (repo, remoto, build), lint + pre-commit, `check-changelog`, auditoría de dependencias, validaciones de arranque en producción | El CI sale rojo si falta el CHANGELOG o hay una vulnerabilidad conocida |
| 2. Contrato (si hay API propia) | Contrato generado en `docs/contract/`, `check-contract.sh`, check de rutas de los clientes | Un cambio que rompe falla el CI, no producción |
| 3. Pruebas | Unitarias de la lógica de dinero, permisos y validación; una E2E del flujo principal | Romper a propósito una regla hace fallar las pruebas |
| 4. Specs y sesiones | Primera spec aprobada antes de programar; bitácora al cerrar cada sesión | Tres funciones seguidas con spec → PR → estado verificado |

## Madurez: lista rápida

Úsala para auditar un proyecto (0 = no existe, 5 = existe, se usa y el CI lo hace cumplir). `tools/maturity.py` la llena con evidencia del repo, tenga o no el blueprint instalado:

```bash
python3 tools/maturity.py ~/repo/mi-proyecto          # tabla en Markdown
python3 tools/maturity.py --json ~/repo/mi-proyecto   # para guardar y comparar antes y después
```

Solo da 0, 1, 3 o 5, siempre con evidencia, y nunca 5 sin un workflow que lo haga cumplir. El 2 y el 4, y lo que no se ve desde el repo (rama protegida, configuración del asistente, vulnerabilidades actuales), quedan en «Revisar a mano». Solo lee: no cambia nada del proyecto.

- [ ] `AGENTS.md` como fuente única, sin contradicciones con otros archivos de instrucciones ni con la configuración global del asistente
- [ ] ADR para decisiones difíciles de revertir
- [ ] Specs con criterios de aceptación antes de lo grande
- [ ] Contrato de la API versionado y revisado en CI
- [ ] Tests: unitarios donde hay reglas, integración contra una base real, una E2E del flujo principal
- [ ] CI: lint, tests, CHANGELOG, contrato, dependencias; rama de producción protegida
- [ ] Seguridad: secretos fuera del repo, de la URL del remoto de git y del build del front; validación al arrancar; dependencias sin vulnerabilidades conocidas
- [ ] Bitácora de sesiones y «No repetir» al día

## Términos privados

Antes de publicar un repo, o en cada commit, revisa que no lleve nombres de clientes, proyectos o personas. La lista vive **fuera del repo**, en `~/.config/blueprint/private-terms.txt` (o en `BLUEPRINT_PRIVATE_TERMS`, o con `--terms`): un término por línea, y las líneas con `#` se ignoran.

```bash
python3 ~/repo/ai-development-blueprint/tools/check-private-terms.py            # archivos versionados
python3 ~/repo/ai-development-blueprint/tools/check-private-terms.py --staged   # lo preparado para el commit
```

Si encuentra uno, sale FALLÓ con el archivo, la línea y el **número** del término en la lista, nunca el término. Sin lista, sale NO EJECUTADO. Como gancho opcional de [pre-commit](https://pre-commit.com/):

```yaml
- repo: local
  hooks:
    - id: private-terms
      name: términos privados
      entry: python3 /ruta/al/blueprint/tools/check-private-terms.py --staged
      language: system
      pass_filenames: false
```

En el propio blueprint, `./check.sh` lo corre: es obligatorio si hay lista y queda NO EJECUTADO (opcional) si no, como en el CI público.

## Compatibilidad con agentes

Copia de [ARCHITECTURE §3](docs/ARCHITECTURE.md#3-compatibilidad-con-agentes); se actualiza en cuanto cambia una validación.

**Soporte:** *nativo* (lee `AGENTS.md` sin archivos extra) o *adaptador* (un archivo que apunta a `AGENTS.md`). **Validación:** *validado*, *probado en piloto* o *sin validar*.

| Proveedor | Lee | Soporte | Qué instala el blueprint | Validación |
|---|---|---|---|---|
| **Claude Code** | `CLAUDE.md` (importa `@AGENTS.md`), `.claude/skills/`, `.claude/settings.json` (hooks) | Adaptador | `adapters/claude/` | `CLAUDE.md` → `AGENTS.md`: **validado** en el proyecto de origen. Skills: **sin validar** que carguen. Hooks: **probados** con la entrada documentada, **sin validar** en una sesión real |
| **Codex** | `AGENTS.md` | Nativo | **Nada** (no hay adaptador redundante) | **Sin validar** en un proyecto con el blueprint |
| **Cursor** | `AGENTS.md` en la raíz y en subcarpetas ([documentación oficial](https://cursor.com/docs/context/rules)) | Nativo | **Nada** desde T5 (se quitó `adapters/cursor/`) | **Sin validar** en un proyecto con el blueprint |
| **GitHub Copilot** | `.github/copilot-instructions.md` en todas sus superficies; `AGENTS.md` solo en el agente en la nube, el chat de VS Code y la CLI ([matriz oficial](https://docs.github.com/en/copilot/reference/custom-instructions-support)) | Adaptador (nativo parcial) | `adapters/copilot/` | **Sin validar** |

Las skills son atajos: todo lo que hacen está escrito en los README de `docs/`, así que un asistente sin skills sigue las mismas reglas.

**Guardas del agente (spec 0004).**

Claude Code las hace cumplir con hooks que instala `adapters/claude/`; los demás agentes tienen un equivalente.

| Guarda | Claude Code | Otros agentes |
|---|---|---|
| No leer `.env` | `.claude/hooks/protect-env.py` (PreToolUse) bloquea leer, editar, buscar o usar en Bash `.env` y `.env.*`, salvo `.env.example`. `permissions.deny` niega `.env` exacto por si el hook no puede correr | La regla de `AGENTS.md`, el `.gitignore`, Gitleaks en CI y las exclusiones de contenido de cada herramienta (por ejemplo, `.cursorignore` o la exclusión de contenido de Copilot) |
| Lint al editar | `.claude/hooks/lint-on-edit.py` (PostToolUse) corre la regla de `.blueprint/lint-on-edit` sobre el archivo editado y le muestra los errores al agente. Sin ese archivo no hace nada; cada stack trae un ejemplo | El linter en pre-commit y en CI; `.blueprint/lint-on-edit` sirve de lista de comandos |


## Configuración del asistente

Revisa que la configuración global de tu asistente (memoria, modo automático, instrucciones de usuario) no describa otro proyecto: las reglas de este viven en su `AGENTS.md`. Las protecciones de producción (no desplegar, no mergear a la rama de producción) van por proyecto.

