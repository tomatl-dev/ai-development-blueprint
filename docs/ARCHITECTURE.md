# Arquitectura: AI Development Blueprint

- **Estado:** Aprobada (2026-11-27)
- **Decisiones:** [ADR 0001](adr/0001-adopt-own-methodology.md) (metodología), [ADR 0002](adr/0002-modular-architecture.md) (módulos)

## 1. Principios

1. **El repo es la memoria.** Las reglas, las decisiones y el estado del trabajo viven en archivos versionados.
2. **Una sola fuente de reglas:** `AGENTS.md`. Un adaptador solo existe si el proveedor no lee `AGENTS.md` por sí mismo, y nunca repite reglas.
3. **Automatizar antes que documentar.** Lo que un script puede revisar se vuelve un quality gate.
4. **El núcleo no conoce el stack, la IA ni el esquema de versiones.**
5. **Nada se sobrescribe.** El instalador solo crea archivos nuevos. Lo existente se reporta para que una persona lo revise.
6. **Estados honestos.** Cada control termina en APROBADO, FALLÓ, NO EJECUTADO u OMITIDO (con motivo). Solo APROBADO cuenta como aprobado.

## 2. Módulos

```
ai-development-blueprint/
├── core/            Lo que todo proyecto recibe: AGENTS.md, CONTRIBUTING, CHANGELOG, plantilla de PR, docs/
├── adapters/        Uno por proveedor que lo necesite; solo apuntan a AGENTS.md
│   ├── claude/        CLAUDE.md, .claude/skills/
│   └── copilot/       .github/copilot-instructions.md
├── tools/           Scripts sin dependencias, con tests: check-changelog, check-contract, contract_diff
├── quality-gates/   Catálogo de gates (README) y su conexión con CI (workflow independiente del stack)
├── stacks/          Solo lo que depende del lenguaje: lint, tests, auditoría, export del contrato
│   ├── python-fastapi/
│   └── node-vite/
└── install.sh       Compone los módulos en el proyecto destino
```

### Regla de dependencias

```
core  ←  adapters
core  ←  quality-gates  →  tools
core, tools, quality-gates  ←  stacks
install.sh compone todos; nadie depende de install.sh
```

- **core** no depende de nada y no nombra proveedores de IA, frameworks ni CI. La única excepción es la plantilla de PR en `.github/`, porque GitHub la busca ahí.
- **adapters** solo hacen referencia a rutas del core (`AGENTS.md` y `docs/*/README.md`).
- **tools** son ejecutables independientes del CI. Cada uno documenta su uso en la cabecera y tiene tests en `tools/tests/`.
- **quality-gates** define qué se exige y lo conecta al CI llamando a `tools/`. No contiene lógica propia.
- **stacks** solo agregan jobs que dependen del lenguaje y no repiten los gates comunes.

| Módulo | Responde | Se extiende con |
|---|---|---|
| core | ¿Cómo trabajamos y cuándo algo está listo o terminado? | Cambios con un caso real detrás |
| adapters | ¿Cómo encuentra esta IA las reglas? | `adapters/<proveedor>/` + una fila en la tabla de §3 |
| tools | ¿Cómo se revisa automáticamente? | Script + tests + una fila en el catálogo de gates |
| quality-gates | ¿Qué bloquea un merge y cómo se omite con justificación? | Fila en el catálogo + job |
| stacks | ¿Cómo se hace lint, test y export en este lenguaje? | `stacks/<stack>/` con README, CI y `code-paths` |

## 3. Compatibilidad con agentes

**Soporte:** *nativo* (el proveedor lee `AGENTS.md` sin archivos extra) o *adaptador* (hace falta un archivo que apunte a `AGENTS.md`).

**Validación:** *validado* (usado en un proyecto real con evidencia), *probado en piloto* o *sin validar*.

| Proveedor | Lee | Soporte | Qué instala el blueprint | Validación |
|---|---|---|---|---|
| **Claude Code** | `CLAUDE.md` (importa `@AGENTS.md`), `.claude/skills/`, `.claude/settings.json` (hooks) | Adaptador | `adapters/claude/` | `CLAUDE.md` → `AGENTS.md`: **validado** en el proyecto de origen. Skills: **sin validar** que carguen. Hooks: **probados** con la entrada documentada, **sin validar** en una sesión real |
| **Codex** | `AGENTS.md` | Nativo | **Nada** (no hay adaptador redundante) | **Sin validar** en un proyecto con el blueprint |
| **Cursor** | `AGENTS.md` en la raíz y en subcarpetas ([documentación oficial](https://cursor.com/docs/context/rules)) | Nativo | **Nada** desde T5 (se quitó `adapters/cursor/`) | **Sin validar** en un proyecto con el blueprint |
| **GitHub Copilot** | `.github/copilot-instructions.md` en todas sus superficies; `AGENTS.md` solo en el agente en la nube, el chat de VS Code y la CLI ([matriz oficial](https://docs.github.com/en/copilot/reference/custom-instructions-support)) | Adaptador (nativo parcial) | `adapters/copilot/` | **Sin validar** |

- Un adaptador se quita en cuanto la documentación oficial confirma que el proveedor lee `AGENTS.md` en todas sus superficies, en lugar de mantenerse por si acaso. Así pasó con **Cursor** en T5 (2026-11-27). Copilot conserva el suyo porque varias superficies (el chat en GitHub.com, JetBrains, Visual Studio y Xcode, y la revisión de código en los IDE) solo leen `.github/copilot-instructions.md`.
- *Nativo* según la documentación no es *validado*: falta usarlo en un proyecto con el blueprint (ROADMAP v0.2.0).
- Las skills de Claude son atajos: cada una remite a un README de `docs/`, así que un agente sin skills sigue las mismas reglas.
- La tabla vive en el `README.md` del blueprint y se actualiza en cuanto cambia una validación.

### Guardas del agente (spec 0004)

Claude Code las hace cumplir con hooks que instala `adapters/claude/`; los demás agentes tienen un equivalente.

| Guarda | Claude Code | Otros agentes |
|---|---|---|
| No leer `.env` | `.claude/hooks/protect-env.py` (PreToolUse) bloquea leer, editar, buscar o usar en Bash `.env` y `.env.*`, salvo `.env.example`. `permissions.deny` niega `.env` exacto por si el hook no puede correr | La regla de `AGENTS.md`, el `.gitignore`, Gitleaks en CI y las exclusiones de contenido de cada herramienta (por ejemplo, `.cursorignore` o la exclusión de contenido de Copilot) |
| Lint al editar | `.claude/hooks/lint-on-edit.py` (PostToolUse) corre la regla de `.blueprint/lint-on-edit` sobre el archivo editado y le muestra los errores al agente. Sin ese archivo no hace nada; cada stack trae un ejemplo | El linter en pre-commit y en CI; `.blueprint/lint-on-edit` sirve de lista de comandos |

## 4. Proyecto instalado

```
mi-proyecto/
├── AGENTS.md, CONTRIBUTING.md, CHANGELOG.md                    ← core
├── docs/  prd.md, architecture.md, modules.md, glossary.md, backlog.md,
│          adr/, specs/, sessions/, contract/*, operations/, integrations/   ← core
├── CLAUDE.md, .claude/skills/, .github/copilot-instructions.md   ← adaptadores elegidos (Cursor y Codex: nada)
├── .github/pull_request_template.md                            ← core
├── .github/workflows/quality-gates.yml                         ← quality-gates
└── .blueprint/
    ├── version     versión del blueprint (de VERSION), fecha de la primera instalación, adaptadores, stack, api=yes|no
    ├── tools/      gates: check-secrets.sh, get-gitleaks.sh, gitleaks.env, check-changelog.sh, gate-lib.sh y, con API,
    │               check-contract.sh y contract_diff.py (sin tests)
    ├── bin/        gitleaks fijado, que deja get-gitleaks.sh (ignorado por git)
    └── stack/      ejemplos del stack, para revisar a mano y borrar     (* contract/ solo con API)
```

Los nombres de archivos y carpetas instalados van en inglés y el contenido en español. Las marcas de las plantillas también pasan al inglés: `{{PROJECT}}`, `<!-- if:api -->`.

### Comportamiento del instalador

| Situación | Qué hace | Cómo lo reporta |
|---|---|---|
| El archivo no existe | Lo crea | **Creado** |
| El archivo existe con un nombre anterior de `install-aliases.tsv` (por ejemplo, `docs/sesiones/`) | Nada: no crea el duplicado | **Con otro nombre (no se crea)** |
| Opciones distintas a las de `.blueprint/version` | Instala con las opciones dadas | **Aviso** con las registradas |
| El archivo existe y es idéntico a lo que se instalaría | Nada | **Omitido** |
| El archivo existe con contenido distinto | Nada (conflicto) | **Pendiente de revisión** |
| Configuración existente incoherente (ver PRD F4) | Nada | **Pendiente de revisión**, con el motivo y sin valores sensibles |
| `.gitignore` existente sin `.env` y otras líneas | Nada, salvo con `--update-gitignore` (autorización explícita, solo agrega líneas) | Pendiente o **Modificado** |
| `--dry-run` | No escribe nada en el destino | El mismo resumen, encabezado como simulación |
| La ruta es un enlace simbólico, o pasa por uno (por ejemplo, `docs` → otra carpeta) | Nada; no lo sigue | **Pendiente de revisión** |
| Reinstalación, aunque sea otro día | Usa la fecha de `.blueprint/version` (o la recupera del ADR 0001 si coincide byte a byte salvo su fecha) | **Omitido**, y un **Aviso** «ya está instalado» que no cuenta como conflicto |

No existe `--force`: el instalador no puede sobrescribir.

### Actualizar: `install.sh --diff` (spec 0005)

Solo lee. Arma el mismo plan que una instalación, con las opciones de `.blueprint/version` del destino (una opción explícita manda y el reporte lo dice), y clasifica cada archivo:

| Estado | Regla |
|---|---|
| **Al día** | Idéntico a lo que se instalaría |
| **Nuevo** | No existe, ni con un nombre anterior |
| **Con otro nombre** | Existe con un nombre de `install-aliases.tsv` (carpetas completas o patrones con `*`) |
| **Actualizable** | Archivo del blueprint con contenido distinto: `.blueprint/tools/`, `.blueprint/stack/`, `.claude/hooks/`, `.claude/skills/`, `.claude/settings.json` (marcado «revisa»), `.github/workflows/quality-gates.yml` y `.blueprint/version`. Trae el diff y, si el archivo no lleva datos del proyecto, el `cp` exacto |
| **Del proyecto** | Cualquier otro archivo con contenido distinto: lo llena el equipo y nunca se compara |

El workflow se prepara con el `CODE_PATHS` y la ruta del contrato que ya tiene el destino, así que solo muestra lo que cambió en el blueprint. Si `.blueprint/stack/` no existe (los ejemplos se revisan y se borran), sus archivos no salen como «Nuevos»: el reporte lo anota en una línea. Las skills de Claude Code se preparan con los nombres que use el proyecto (por ejemplo, `docs/sesiones/plantilla.md`), tanto al instalar como al comparar. Códigos: `0` todo al día; `1` hay algo nuevo o actualizable; `2` uso; `3` destino inválido o sin `.blueprint/version`.

**Códigos de salida:** `0` terminó (puede haber pendientes); `1` falló una escritura (la siguiente corrida completa la instalación) o hay un error interno, como un `VERSION` inexistente, vacío o que no es SemVer 2.0.0; `2` uso incorrecto; `3` el destino no es válido (un archivo, la propia carpeta del blueprint o sin permisos de escritura). Se valida en ese orden: argumentos, `VERSION` y destino, siempre antes de escribir. Detalle: [spec 0001](specs/0001-installer.md).

## 5. Quality gates

| Gate | Tipo | Bloquea | Herramienta | Omisión |
|---|---|---|---|---|
| Secretos | **Obligatorio** | Secretos en el árbol o el historial | Gitleaks (versión fija, checksum, `--redact`) | No se omite por mensaje de commit. Un falso positivo va a `.gitleaksignore` (huella), con revisión humana en el PR |
| CHANGELOG | **Obligatorio** | Código cambiado sin entrada en la sección de cambios sin publicar | `check-changelog.sh` | `[skip-changelog: <motivo>]` |
| Contrato compatible | **Obligatorio con API** | Cambio de API que rompe a los clientes | `check-contract.sh` + `contract_diff.py` | `[breaking-contract: <motivo>]` |
| Contrato al día | **Obligatorio con API** | Contrato generado distinto del versionado | Export del stack con `--check` | No se omite |
| Lint, tests, dependencias | **Obligatorio si el stack lo define** | Lo usual | Herramientas del stack | No se omite |
| `shellcheck`, `actionlint` | Opcional en el `check.sh` del blueprint; obligatorio con `CHECK_STRICT=1`, como en su CI ([spec 0003](specs/0003-repo-ci.md)) | Errores de scripts (severidad warning o mayor) y workflows | Si están instalados | Opcional: NO EJECUTADO, sin bloquear. Estricto: NO EJECUTADO falla |

Códigos de salida y detalle de cada gate: [spec 0002 §3](specs/0002-quality-gates.md#3-estados-y-códigos-de-salida) y [quality-gates/README.md](../quality-gates/README.md). En el blueprint, `check.sh` corre además el gate de secretos como **obligatorio** (Gitleaks se obtiene con `tools/get-gitleaks.sh`).

**ShellCheck, estado:** no está instalado en el entorno de desarrollo, así que en `check.sh` queda NO EJECUTADO. En T4 se corrió una vez con la imagen de Docker `koalaman/shellcheck:v0.10.0` sobre los 7 scripts de bash: se corrigieron 1 error y 1 warning, y quedan 10 avisos SC2015 de nivel info, intencionales.

Reglas de estado:

- **APROBADO** solo si el control corrió y pasó.
- Un control **obligatorio** que no puede correr (falta el commit base, la herramienta o el archivo) termina en **NO EJECUTADO** y **falla el job**. Nunca sale en verde en silencio.
- **No aplica** es distinto de NO EJECUTADO. Por ejemplo, el commit base todavía no tiene contrato. Se reporta como aviso explícito (`::notice::`) con el motivo.
- **OMITIDO** exige la marca con motivo (una marca sin motivo no cuenta). Sale como `::warning::` con el commit y el motivo. La plantilla de PR tiene la sección «Gates omitidos» para que la revise una persona.
- **Un agente nunca agrega una marca de omisión** ni toca `.gitleaksignore` sin la aprobación explícita del usuario (regla en `AGENTS.md`).
- **Salidas:** ningún gate imprime secretos, URLs con credenciales ni correos. Los mensajes dicen qué tipo de problema hay y dónde (archivo y línea), no el valor.

Las rutas que cuentan como «código» para el gate de CHANGELOG van en la variable `CODE_PATHS` del workflow. Cada stack trae su valor en `stacks/<stack>/code-paths`.

## 6. Metodología en los artefactos

El ciclo está definido en el [ADR 0001](adr/0001-adopt-own-methodology.md), junto con la Definition of Ready y la Definition of Done por clase de cambio.

| Paso | Práctica | Artefacto | Lo hace cumplir |
|---|---|---|---|
| 1. Contexto | Context Engineering | `AGENTS.md` y la última entrada de `docs/sessions/` | Soporte nativo o adaptador |
| 2. Definir el producto | PRD | `docs/prd.md` | Revisión humana |
| 3. Definir la función | SDD | `docs/specs/NNNN-*.md` (criterios, contrato, plan y tareas) | DoR; campo «Spec:» del PR |
| 4. Decidir | ADR | `docs/adr/NNNN-*.md` | DoD |
| 5. Probar primero | TDD | Criterios → tests en rojo → código | Campo «Test en rojo» del PR |
| 6. Verificar | Quality gates | `quality-gates.yml` + CI del stack | CI |
| 7. Cerrar | Handoff | `docs/sessions/AAAA-MM-DD-*.md`; lecciones en el runbook | Skill `close-session` o su equivalente manual |

## 7. Privado frente a distribuible

| Capa | Qué contiene | Dónde | En git |
|---|---|---|---|
| **Distribuible** | Lo que se instala en otros proyectos | `core/`, `adapters/`, `tools/`, `quality-gates/`, `stacks/`, `install.sh` | Sí, sin nombres, rutas, correos ni datos de proyectos reales |
| **Del proyecto blueprint** | Cómo se construye el blueprint | `README.md`, `AGENTS.md`, `CHANGELOG.md`, `check.sh`, `docs/` | Sí; cita «la auditoría de origen» sin nombrarla |
| **Privado** | Auditorías, pilotos, nombres de clientes, lista de términos privados | `docs/research/` y archivos fuera del repo (la lista, en `~/.config/blueprint/private-terms.txt`; la revisa `tools/check-private-terms.py`) | **No** (`.gitignore` excluye `/docs/research/`) |

- La configuración global del asistente (`~/.claude/`, su memoria, las skills de otros clientes) nunca entra al blueprint.
- Los tests crean sus commits con una identidad ficticia (`Test <test@example.invalid>`), nunca con la del usuario.
- El historial local conserva los 4 commits originales. **No se publica** sin una revisión y un saneamiento previos (fuera del alcance de v0.1.0).

## 8. Inventario: conservar, mejorar, crear, descartar

| Componente actual | Destino | Acción | Validación |
|---|---|---|---|
| `plantilla/AGENTS.md`, `CONTRIBUTING.md`, `CHANGELOG.md`, plantilla de PR | `core/` | Conservar; DoR y DoD proporcionales, campos «Test en rojo» y «Gates omitidos», regla de PRs encadenados, versionado libre | Validado (origen) |
| `plantilla/docs/` | `core/docs/` (nombres en inglés) | Conservar; spec con «Plan y tareas» | ADR validado; specs y sesiones sin validar |
| `plantilla/CLAUDE.md`, `.claude/skills/` | `adapters/claude/` | Conservar; skills con nombres en inglés | Parcial (ver §3) |
| `.cursor/rules/`, `copilot-instructions.md` | `adapters/copilot/` (Cursor quitado en T5: lee `AGENTS.md`) | Conservar Copilot mientras su soporte nativo sea parcial | Sin validar |
| `check-changelog.sh` | `tools/` | Mover; tests; estados honestos; marca con motivo | Validado (origen) |
| `herramientas/` | `tools/` | Mover; estados honestos; marca con motivo | Validado (8 tests) |
| `stacks/*/ci.yml` | `stacks/` + `quality-gates/` | Quitar los jobs comunes duplicados | Validado (origen) |
| `check-api-contract.mjs` | `stacks/node-vite/` | Archivo y regex del cliente configurables | Validado en origen; hoy atado a un proyecto |
| `instalar.sh` | `install.sh` | Reescribir según §4 | Probado en piloto |
| PRD, DoR/DoD | `core/` | **Crear** | Sin validar |
| Workflow de gates con Gitleaks | `quality-gates/` | **Crear** | Sin validar |
| `AGENTS.md`, `CLAUDE.md`, `CHANGELOG.md`, `check.sh` y bitácora del blueprint | raíz, `docs/sessions/` | **Crear** (T1) | — |
| Pilotos y menciones de proyectos en README y stacks; `record_fixtures.py`; textos atados al origen | — | **Descartar** | — |

## 9. Versionado

- El **blueprint** usa SemVer (`v0.1.0`). Su única fuente de verdad es el archivo `VERSION` de la raíz, que el instalador lee y copia a `.blueprint/version`. Mientras sea `0.x`, puede haber cambios incompatibles entre versiones menores, anotados en el CHANGELOG.
- Los **proyectos destino** conservan su esquema. La plantilla de CHANGELOG sigue Keep a Changelog con una sección de cambios sin publicar y deja el formato de versión al proyecto. El gate solo revisa que el CHANGELOG cambie, no el formato.
