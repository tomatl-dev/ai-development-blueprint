# 0004. Hooks de Claude Code: proteger `.env` y lint al editar

- **Estado:** Hecha (2026-12-01). Aprobada el mismo día: el usuario pidió hacer de forma autónoma las cinco tareas de v0.2.0, con un PR por tarea revisado al final. Evidencia en §7
- **Fecha:** 2026-12-01
- **Tarea:** v0.2.0 ([ROADMAP](../ROADMAP.md#v020-guardas-del-agente-y-autoauditoría)), clase L: seguridad y adaptador
- **Rama:** `feature/claude-hooks`
- **Requisitos:** [PRD](../PRD.md) F13 y N4

## 1. Problema

- La regla «nunca leas `.env`» de `AGENTS.md` depende de que el agente la obedezca. Nada la hace cumplir.
- El lint corre en el CI o en pre-commit, minutos después de que el agente editó. El agente no ve el error mientras trabaja en el archivo.

## 2. Alcance

**Dentro:**
- `adapters/claude/.claude/settings.json` con:
  - reglas `permissions.deny` para `.env` exacto, como respaldo si el hook no puede correr;
  - un hook `PreToolUse` que bloquea leer, editar, buscar o usar en Bash archivos `.env` y `.env.*`, salvo `.env.example` (el mismo criterio que `core/.gitignore.blueprint`);
  - un hook `PostToolUse` que corre el linter del proyecto sobre el archivo recién editado.
- `adapters/claude/.claude/hooks/protect-env.py` y `lint-on-edit.py`, solo con la biblioteca estándar de Python (N1).
- El linter se configura por proyecto en `.blueprint/lint-on-edit`. Sin ese archivo, el hook no hace nada. Cada stack trae un ejemplo.
- El equivalente para los agentes sin hooks, documentado en ARCHITECTURE §3 y en el README.

**Fuera:**
- Hooks para otros agentes: hoy solo Claude Code los tiene en el blueprint.
- Instalar los hooks en el propio repo del blueprint. Bloquearían las búsquedas de `.env` que hacen sus propias pruebas y herramientas; queda como idea en el ROADMAP.
- Detectar secretos dentro de archivos que no se llaman `.env`: eso lo hace Gitleaks.

## 3. Diseño

### `protect-env.py` (PreToolUse)

- Lee el JSON de stdin. Revisa `tool_input.file_path`, `path` y `notebook_path`; en `Grep`, también `glob`; en `Bash`, `command`.
- Es archivo protegido si su nombre es `.env` o empieza con `.env.`, salvo `.env.example`. `.envrc`, `.venv` y `dotenv` no cuentan.
- En `Bash` busca nombres así como palabras sueltas del comando (`cat .env`, `source config/.env.local`, `$(<.env)`).
- **Bloquea con código 2** y un mensaje en stderr que nombra el archivo, cita la regla de `AGENTS.md` y sugiere `.env.example`. Nunca muestra el contenido.
- **Entrada ilegible:** también código 2. Un hook de seguridad que no entiende lo que va a pasar no lo deja pasar.
- **Respaldo:** si `python3` no existe, Claude Code trata el error como no bloqueante. Por eso `permissions.deny` niega además `Read` y `Edit` de `.env` exacto.

### `lint-on-edit.py` (PostToolUse)

- Lee `tool_input.file_path`. Si el archivo no está dentro del proyecto, no hace nada.
- Lee `.blueprint/lint-on-edit`: una regla por línea, `<patrón> <comando>`, con `{file}` donde va la ruta. Las líneas vacías o con `#` se ignoran. Aplica la primera regla cuyo patrón coincide con el nombre del archivo o con su ruta relativa.
- Corre el comando **sin shell**, en la raíz del proyecto, con un límite de 120 segundos.
- **Linter con errores:** código 2 y las últimas 40 líneas en stderr. Claude Code se las muestra al agente, que corrige en el momento.
- **Linter no instalado o sin respuesta a tiempo:** código 1, que es un aviso no bloqueante: «lint-on-edit: NO EJECUTADO». Nunca se presenta como aprobado.
- **Sin configuración, o sin una regla que coincida:** código 0, sin salida.

### Equivalente para agentes sin hooks

| Guarda | Claude Code | Otros agentes |
|---|---|---|
| No leer `.env` | Hook y `permissions.deny` | Regla en `AGENTS.md`, `.gitignore`, Gitleaks en CI y las exclusiones de contenido de cada herramienta (por ejemplo, `.cursorignore` o la exclusión de contenido de Copilot) |
| Lint al editar | Hook con `.blueprint/lint-on-edit` | El linter en pre-commit (stack `python-fastapi`) y en CI; el mismo archivo sirve de lista de comandos |

## 4. Criterios de aceptación

- [x] **CA1.** `adapters/claude/.claude/settings.json` es JSON válido. Tiene `permissions.deny` con `Read` y `Edit` de `.env`, un `PreToolUse` cuyo matcher cubre `Read`, `Edit`, `Write`, `MultiEdit`, `NotebookEdit`, `Grep` y `Bash`, y un `PostToolUse` para `Edit`, `Write` y `MultiEdit`. Los comandos apuntan a scripts que existen en el adaptador.
- [x] **CA2.** `protect-env.py` bloquea con 2 la lectura o edición de `.env`, `.env.local` y `config/.env.production`, `Grep` sobre `.env` o con glob `.env*`, y en Bash `cat .env`, `source config/.env.local` y `$(<.env)`.
- [x] **CA3.** `protect-env.py` deja pasar con 0 `.env.example`, `README.md`, `.envrc`, `.venv/bin/python` y `pip install python-dotenv`.
- [x] **CA4.** Con una entrada que no es JSON, `protect-env.py` bloquea con 2. Su mensaje nombra el archivo y `AGENTS.md`.
- [x] **CA5.** `lint-on-edit.py`:
  - linter que pasa: 0;
  - linter que falla: 2, con su salida en stderr;
  - sin configuración, sin regla que coincida o archivo fuera del proyecto: 0, sin correr nada;
  - linter que no existe: 1, con «NO EJECUTADO».
- [x] **CA6.** El instalador deja `.claude/settings.json` y `.claude/hooks/` con `--adapters claude`. Si el proyecto ya tiene `.claude/settings.json`, queda **Pendiente de revisión** y no se modifica.
- [x] **CA7.** Los stacks `python-fastapi` y `node-vite` traen un `lint-on-edit` de ejemplo con `{file}`.
- [x] **CA8.** ARCHITECTURE §3 y el README documentan los hooks y su equivalente para agentes sin hooks.

## 5. Plan y tareas

| # | Tarea | Criterios |
|---|---|---|
| 1 | Pruebas en rojo | Todos |
| 2 | `settings.json` y `protect-env.py` | CA1-CA4 |
| 3 | `lint-on-edit.py` y ejemplos de los stacks | CA5, CA7 |
| 4 | Instalación y documentación | CA6, CA8 |

## 6. Riesgos

| # | Riesgo | Mitigación |
|---|---|---|
| R1 | Falsos positivos en Bash, como un `echo` que menciona `.env` | El mensaje explica la regla; el usuario puede ajustar el hook en su proyecto |
| R2 | Sin `python3`, el hook no corre | `permissions.deny` cubre `.env` exacto; N1 ya exige Python 3.10 |
| R3 | `.blueprint/lint-on-edit` ejecuta comandos de un archivo del repo | Es tan confiable como el propio `settings.json` del proyecto, que Claude Code solo aplica en carpetas de confianza. Corre sin shell |
| R4 | Los hooks no están validados en una sesión real de Claude Code | Pruebas con la entrada documentada; validación real en un proyecto, como el resto de los adaptadores (ARCHITECTURE §3) |

## 7. Evidencia

- **Rojo antes del código:** `tests/test_claude_hooks.py`, 10 pruebas con 43 fallas contando subcasos. La prueba del instalador (CA6), agregada después, pasó sin cambios en `install.sh`: el instalador ya copia el adaptador completo y nunca sobrescribe. Queda como prueba de caracterización.
- **`CHECK_STRICT=1 ./check.sh`:** APROBADO, con `tests` 149, ShellCheck y actionlint.
- **Sin validar:** los hooks en una sesión real de Claude Code (R4).
