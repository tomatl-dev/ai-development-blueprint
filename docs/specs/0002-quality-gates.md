# 0002. Quality gates comunes y Gitleaks

- **Estado:** Hecha (2026-11-27). Aprobada el mismo día con las decisiones de §12; ajustes de implementación en §13. Estado verificado en el [handoff de T4](../sessions/2026-11-27-t4-quality-gates.md)
- **Fecha:** 2026-11-27
- **Tarea:** T4, clase L ([IMPLEMENTATION_PLAN §4](../IMPLEMENTATION_PLAN.md#t4-quality-gates-y-gitleaks--clase-l-spec-docsspecs0002-quality-gatesmd))
- **Rama:** `feature/t4-quality-gates`
- **Requisitos:** [PRD](../PRD.md) F9, F10, N1 y N4 · **Diseño:** [ARCHITECTURE §2 y §5](../ARCHITECTURE.md#5-quality-gates) (catálogo y reglas de estado, que esta spec no repite) · **Depende de:** [spec 0001](0001-installer.md) §13 (D1-D3)

## 1. Problema

- `check-changelog.sh` y `check-contract.sh` salen **en verde cuando no pueden correr**: sin commit base, o cuando la base no tiene contrato. Eso contradice la regla de estados honestos.
- Las marcas de omisión (`[sin changelog]`, `[rompe contrato]`) no exigen motivo y no se distinguen de un APROBADO.
- No hay gate de secretos.
- Cada stack repite los jobs comunes en su CI. Desde T3, esos workflows llaman a rutas que ya no se instalan (D1).
- No hay un workflow común que el instalador deje en el proyecto.

## 2. Alcance

**Dentro:**
- estados y códigos de salida comunes para las herramientas de gate (§3);
- `check-changelog.sh` y `check-contract.sh` con esos estados y con las marcas de ARCHITECTURE §5;
- gate de secretos: `tools/check-secrets.sh` sobre Gitleaks, y la obtención de Gitleaks con versión fija y checksum (§5);
- módulo `quality-gates/`: el catálogo (`README.md`) y `github/quality-gates.yml`;
- instalación del workflow y de la configuración de Gitleaks con `install.sh`, con API y sin ella;
- migración de los CI de los stacks (D1) y el archivo `code-paths` de cada stack;
- `check.sh` del blueprint: secretos, `actionlint` y el estado de ShellCheck (§7);
- plantilla de PR con «Gates omitidos» y la regla de agentes en `AGENTS.md` (core y blueprint).

**Fuera:**
- correr el workflow en GitHub: el repo no tiene remoto, así que queda **NO EJECUTADO** (§9, R1);
- gates de lint, tests y dependencias: son de cada stack;
- fijar las acciones de GitHub por SHA: se usan etiquetas (`@v4`), como los stacks (R4);
- plataformas de Gitleaks distintas de Linux x86-64 (§5);
- reaplicar el blueprint en proyectos ya instalados (v0.3.0).

## 3. Estados y códigos de salida

Las tres herramientas de gate (`check-changelog.sh`, `check-contract.sh` y `check-secrets.sh`) usan el mismo contrato:

| Estado | Código | Anotación de GitHub | Cuándo |
|---|---|---|---|
| APROBADO | 0 | — | Corrió y pasó |
| NO APLICA | 0 | `::notice::` con el motivo | No hay nada que revisar. Por ejemplo, no cambió código o la base no tenía contrato |
| OMITIDO | 0 | `::warning::` con el commit (abreviado) y el motivo | Falló, pero un commit del rango trae la marca **con motivo** |
| FALLÓ | 1 | `::error::` | Corrió y encontró el problema |
| Uso incorrecto | 2 | `::error::` | Faltan o sobran argumentos |
| NO EJECUTADO | 3 | `::error::` con el motivo | No pudo correr: sin commit base (vacío, ceros o inexistente), falta la herramienta o falta el archivo que debe revisar |

- La última línea siempre es `Resultado: <ESTADO>`, para que una persona o una prueba la lean sin interpretar el resto.
- **NO EJECUTADO hace fallar el job**, porque su código es distinto de 0. Usa el código 3, y no el 1, para distinguirlo de FALLÓ en scripts y en `check.sh`.
- **Marcas:** `[skip-changelog: <motivo>]` y `[breaking-contract: <motivo>]`. El motivo debe tener al menos un carácter que no sea espacio. Una marca sin motivo no omite nada y se avisa con `::warning::`. Las marcas anteriores (`[sin changelog]`, `[rompe contrato]`) dejan de valer: si aparecen, el mensaje sugiere la nueva. Es un cambio incompatible, que la serie 0.x permite y se anota en el CHANGELOG.
- **Ninguna salida** muestra secretos, URLs con credenciales ni correos: solo el tipo de problema, el archivo y la línea (PRD N4).

### `check-changelog.sh <base> <head> [<regex de código>]`

- Cuenta como código lo que coincide con la expresión regular.
- **Sin expresión, o con una vacía** (un proyecto sin stack), cuenta como código **todo cambio salvo** `CHANGELOG.md`, `docs/` y los `*.md`. Es la opción conservadora: es preferible pedir un CHANGELOG de más que dar un verde falso (decisión P3).
- **APROBADO** exige que `CHANGELOG.md` **agregue** al menos una línea en el rango. Solo borrar no cuenta.
- El rango empieza en el **merge-base** de `<base>` y `<head>` (donde nace la rama), no en la punta de `<base>`: en un PR, `pull_request.base.sha` es la punta de la rama destino, y lo que entró ahí después se leía al revés (un APROBADO falso si la base quitó líneas del CHANGELOG, un FALLÓ falso si cambió código). Si `<base>` es ancestro de `<head>`, el merge-base es `<base>`. Sin ancestro común (historias no relacionadas o un clon superficial), NO EJECUTADO.
- No comprueba en qué sección está la línea agregada. Es una limitación conocida; T5 puede afinarla.

### `check-contract.sh <base> <head> [<contrato>]`

- **NO APLICA:** la base no tiene contrato (el primer contrato).
- **NO EJECUTADO:**
  - no hay commit base;
  - falta el contrato en `<head>`;
  - no está `python3`;
  - `contract_diff.py` no puede leer un JSON. En ese caso termina con 2, que el script traduce a NO EJECUTADO; hoy termina con un traceback.

### `check-secrets.sh [<base>]`

- Con `<base>`, revisa los commits de `<base>..HEAD`. Sin `<base>`, revisa **todo el historial**, así que no necesita commit base.
- Corre `gitleaks git --redact --no-banner` y genera un reporte JSON en una carpeta temporal.
- De ese reporte imprime solo la regla, el archivo, la línea y el commit abreviado. **Nunca** imprime los campos del secreto (`Secret`, `Match`) ni el autor o el correo.
- Busca Gitleaks en este orden: `$GITLEAKS`, `.blueprint/bin/gitleaks` y `PATH`. Si no está, o si su versión no es la fijada: **NO EJECUTADO**.
- Los falsos positivos van a `.gitleaksignore` (por huella), con aprobación humana. No hay marca de commit.

## 4. Quality gates del proyecto instalado

ARCHITECTURE §5 es el catálogo. Esta spec solo fija cómo se conecta:

| Gate | Job del workflow común | Con API | Sin API |
|---|---|---|---|
| Secretos | `secrets` | Obligatorio | Obligatorio |
| CHANGELOG | `changelog` | Obligatorio | Obligatorio |
| Contrato compatible | `contract` | Obligatorio | No se instala |
| Contrato al día | Job del stack (`contract-export` en python-fastapi) | Obligatorio si el stack lo define | — |
| Lint, tests, dependencias | Jobs del stack | Obligatorios si el stack los define | Igual |

**`quality-gates/github/quality-gates.yml`:**
- Corre en `pull_request` y en `push` a `develop` y `main`, con `permissions: contents: read` y `fetch-depth: 0`.
- La base es `pull_request.base.sha` en un PR y `event.before` en un push. Si no hay base (el primer push de una rama nueva), los gates quedan en NO EJECUTADO y el job falla. Es lo honesto, y el README del módulo lo explica.
- Llama a `.blueprint/tools/`. No contiene lógica propia (regla de dependencias de ARCHITECTURE §2).
- `CODE_PATHS` va en `env` como `{{CODE_PATHS}}`. El instalador la llena con `stacks/<stack>/code-paths`, o la deja vacía sin stack.
- El job `contract` va entre `# >>> if:api` y `# <<< if:api`. Con `--no-api`, el instalador borra el bloque; con API, solo las dos líneas de marca. La marca de línea de 3.x (`<!-- if:api -->`) no sirve en YAML.

**Instalador (D3 de la spec 0001):**
- `.github/workflows/quality-gates.yml`, procesado como plantilla. Si ya existe, queda Pendiente como cualquier archivo.
- `.blueprint/tools/check-secrets.sh` y `get-gitleaks.sh`, siempre.
- `.blueprint/tools/gitleaks.env` y `gate-lib.sh` (§13).
- `.blueprint/bin/` en el `.gitignore` del blueprint (`core/.gitignore.blueprint`).

**Stacks (D1):**
- Los `ci.yml` pierden los jobs comunes (`changelog` y el paso de compatibilidad del contrato) y conservan los propios. En python-fastapi, `contract-export` corre el export con `--check`.
- Cada stack trae `code-paths`, con la expresión que hoy está en su workflow.
- Se quitan la excepción de `tests/test_legacy_markers.py` y los avisos «no operativo hasta T4» de sus README.

## 5. Gitleaks: obtención y versión

- **`tools/gitleaks.env`** es la **única fuente** de la versión y del SHA-256 del binario de Linux x86-64. Se instala como `.blueprint/tools/gitleaks.env` (§13).
- **`tools/get-gitleaks.sh`:**
  - lee ese archivo y descarga el release oficial con `curl`;
  - verifica el SHA-256 antes de extraer;
  - deja el binario en `.blueprint/bin/gitleaks`, ignorado por git.

  Si el checksum no coincide, no instala nada y termina con 1. En otra plataforma, o sin `curl`, termina en NO EJECUTADO.
- **Un solo camino** para local y CI: el job `secrets` corre `get-gitleaks.sh` y después `check-secrets.sh`. No usa la acción oficial de Gitleaks, que pide licencia a las organizaciones.
- **La versión** se elige en la tarea 4.3: el release estable más reciente con al menos dos semanas de antigüedad. El SHA-256 se toma del archivo de checksums oficial del release y se registra en `gitleaks.env` y en el handoff.

## 6. Dependencias y herramientas que faltan

| Herramienta | Dónde | Si falta |
|---|---|---|
| bash, git, coreutils | Todas | Requisito (PRD N1) |
| `python3` 3.10+ | `check-contract.sh`, `check-secrets.sh` (lee el reporte JSON) | NO EJECUTADO, con el motivo |
| Gitleaks | `check-secrets.sh` | NO EJECUTADO (código 3); el job falla |
| `curl` | `get-gitleaks.sh` | NO EJECUTADO |
| `actionlint`, `shellcheck` | `check.sh` del blueprint | NO EJECUTADO, opcional, no bloquea |

## 7. `check.sh` del blueprint y ShellCheck

- **Secretos:** control **obligatorio** nuevo (`check-secrets.sh` sobre el historial). Sin Gitleaks, queda NO EJECUTADO y `check.sh` falla, con la indicación de correr `tools/get-gitleaks.sh`. Depende de la decisión P1.
- **`actionlint`:** control **opcional** nuevo sobre `quality-gates/github/*.yml` y `stacks/*/.github/workflows/*.yml`.
- **ShellCheck, estado actual:**
  - es un control **opcional** de `check.sh` desde T1;
  - **nunca se ejecutó**, porque no está instalado;
  - cubre los scripts de bash del repo: hoy son 4 (`check.sh`, `install.sh`, `tools/check-changelog.sh` y `tools/check-contract.sh`), y T4 agrega 2.

  T4 lo mantiene opcional y lo documenta así en ARCHITECTURE §5. Ver la decisión P4.

## 8. Criterios de aceptación

| # | Dado / cuando / entonces |
|---|---|
| CA1 | **Sin commit base** (vacío, ceros o inexistente), `check-changelog.sh` y `check-contract.sh` terminan con 3, `Resultado: NO EJECUTADO` y `::error::` |
| CA2 | **NO APLICA** se distingue: sin cambios de código (changelog) o con una base sin contrato (contract) terminan con 0, `::notice::` y `Resultado: NO APLICA` |
| CA3 | **Marcas:** `[skip-changelog]` o `[skip-changelog:  ]` no omiten (código 1, con un aviso de marca sin motivo). `[skip-changelog: refactor interno]` da 0, `Resultado: OMITIDO` y `::warning::` con el commit abreviado y el motivo. Lo mismo para `[breaking-contract: …]`. `[sin changelog]` y `[rompe contrato]` ya no omiten, y el mensaje sugiere la marca nueva |
| CA4 | **CHANGELOG:** código con líneas agregadas a `CHANGELOG.md` da APROBADO. Si solo se borran líneas, da FALLÓ. Sin expresión regular, un cambio en `scripts/x.sh` exige CHANGELOG y uno en `docs/a.md` da NO APLICA |
| CA5 | **Contrato:** compatible, APROBADO; incompatible, FALLÓ con la lista de cambios. Sin contrato en `<head>`, con un JSON inválido o sin `python3`: NO EJECUTADO |
| CA6 | **Secretos:** en un repo temporal con un secreto de prueba generado en la prueba, `check-secrets.sh` con el Gitleaks real termina con 1 y nombra la regla, el archivo y la línea. Ni el valor del secreto ni el correo del autor aparecen en stdout ni en stderr. Sin secretos: APROBADO. Sin Gitleaks, o con otra versión: 3 y NO EJECUTADO. Con `.gitleaksignore` que contiene la huella: APROBADO |
| CA7 | **Obtención:** `get-gitleaks.sh` con un checksum que no coincide termina con 1 y no deja binario. Con el correcto, deja `.blueprint/bin/gitleaks` y la versión fijada. Las pruebas usan un `curl` falso; no descargan nada |
| CA8 | **Workflow:** `quality-gates.yml` tiene los jobs `secrets`, `changelog` y `contract`, `permissions: contents: read`, `fetch-depth: 0`, llama solo a `.blueprint/tools/` y usa `--redact` (vía `check-secrets.sh`). `actionlint` lo aprueba si está disponible; si no, NO EJECUTADO |
| CA9 | **Instalación con API y sin ella:** con API, `.github/workflows/quality-gates.yml` tiene los tres jobs y ninguna marca. Con `--no-api`, no tiene el job `contract` ni la marca. Con `--stack python-fastapi`, `CODE_PATHS` es el contenido de su `code-paths`; sin stack, queda vacía. Un workflow previo con el mismo nombre queda Pendiente. Las pruebas de T3 siguen en verde |
| CA10 | **Extremo a extremo:** en un destino instalado (repo git temporal, identidad de prueba), los tres gates corren desde `.blueprint/tools/` como los llama el workflow y dan los estados esperados |
| CA11 | **Stacks:** sus `ci.yml` no tienen jobs de CHANGELOG ni de compatibilidad del contrato, ni rutas anteriores a T3. Cada stack tiene `code-paths` con una expresión regular válida para `grep -E`. `test_legacy_markers` pasa sin excepciones |
| CA12 | **Documentación de proceso:** la plantilla de PR tiene «Gates omitidos». `AGENTS.md` (core y blueprint) dice que un agente no agrega marcas de omisión ni toca `.gitleaksignore` sin aprobación. No quedan marcas anteriores en `core/`, `tools/` ni `AGENTS.md` |
| CA13 | **`check.sh`:** informa `secretos` (obligatorio), `shellcheck` y `actionlint` (opcionales) con estados honestos. Sin Gitleaks, el resultado es FALLÓ con el motivo |

## 9. Plan de tareas

Cada tarea es un commit en `feature/t4-quality-gates`, con su CHANGELOG.

| # | Tarea | Criterios |
|---|---|---|
| 4.1 | **Pruebas primero** (rojo registrado). Los casos `T4_` existentes se reemplazan por los nuevos | Todos |
| 4.2 | Estados, códigos y marcas en `check-changelog.sh` y `check-contract.sh`; error de lectura en `contract_diff.py` | CA1-CA5 |
| 4.3 | Gitleaks: elegir la versión, `gitleaks.env`, `get-gitleaks.sh`, `check-secrets.sh` y el control de secretos en `check.sh`; correrlo sobre el historial del blueprint | CA6, CA7, CA13 |
| 4.4 | Módulo `quality-gates/` (README y workflow), instalación, `code-paths` y migración de los stacks | CA8-CA11 |
| 4.5 | Plantilla de PR, `AGENTS.md`, CONTRIBUTING y `docs/contract/README.md` del core, ARCHITECTURE §5 y README; `actionlint` en `check.sh`; spec en Hecha y handoff | CA12, CA13 |

## 10. Pruebas

- **`tools/tests/`:**
  - `test_check_changelog.py` y `test_check_contract.py` (se reemplazan los casos `T4_`);
  - `test_check_secrets.py`: un Gitleaks falso para los estados y para comprobar qué campos se imprimen; el **Gitleaks real** para CA6;
  - `test_get_gitleaks.py`, con un `curl` falso.

  Todas usan repos temporales con `_gitrepo.py` y la identidad de prueba.
- **`tests/`:**
  - `test_quality_gates.py`: estructura del workflow (texto, sin dependencias), `code-paths` y la plantilla de PR;
  - `test_install.py`: se amplía para CA9 y CA10;
  - `test_legacy_markers.py`: sin excepciones.
- **El secreto de prueba** se genera al correr la prueba, con un formato que detectan las reglas por defecto de Gitleaks. Nunca se commitea.
- **Gitleaks real:** si no está disponible, CA6 queda **OMITIDO** (`skipTest` con el motivo). La tarea no se da por terminada hasta que corra en APROBADO.

## 11. Riesgos

| # | Riesgo | Mitigación |
|---|---|---|
| R1 | El workflow nunca corre en GitHub en T4 (no hay remoto) | Las pruebas lo validan como texto, `actionlint` lo revisa si está disponible y los mismos scripts corren en local (CA10). El handoff lo deja como NO EJECUTADO |
| R2 | Gitleaks encuentra en el historial del blueprint los datos de prueba de T3 (por ejemplo, la URL con credenciales falsas de `test_install.py`) | Se revisa cada hallazgo en 4.3. Un falso positivo va a `.gitleaksignore` **solo con la aprobación del usuario** (regla de `AGENTS.md`) |
| R3 | NO EJECUTADO en el primer push de una rama nueva hace fallar el CI | Es el comportamiento honesto (ARCHITECTURE §5). El README del módulo explica cómo seguir: abrir un PR, que sí tiene base |
| R4 | Acciones de GitHub por etiqueta y no por SHA | Riesgo de cadena de suministro aceptado en 0.1.0, como en los stacks. Se anota en el ROADMAP |
| R5 | Cambio incompatible de las marcas | Mensaje que sugiere la marca nueva y entrada en el CHANGELOG. No hay usuarios externos |

## 12. Decisiones del usuario (2026-11-27)

- **P1, opción A:** `get-gitleaks.sh` descarga una sola vez el binario fijado a `.blueprint/bin/`, ignorado por git, y verifica su checksum. Está autorizado descargar desde los releases oficiales de Gitleaks en GitHub.
- **P2:** marcas en inglés (`[skip-changelog: …]`, `[breaking-contract: …]`), sin aceptar las anteriores. Es un cambio incompatible y va al CHANGELOG.
- **P3:** sin stack, cuenta como código todo cambio salvo `CHANGELOG.md`, `docs/` y `*.md`.
- **P4, opción A:** ShellCheck sigue opcional en `check.sh`. En 4.3 se corre una vez con una imagen de Docker fijada, sin instalar nada global, sobre los scripts de bash del repo; se corrigen sus hallazgos y se registra la evidencia.

## 13. Ajustes de implementación (2026-11-27)

- `gitleaks.env` vive en `tools/` y no en `quality-gates/`, por la regla de dependencias (ARCHITECTURE §2: `quality-gates` usa `tools`, no al revés).
- `tools/gate-lib.sh` reúne los estados, los códigos y la búsqueda de marcas comunes a los tres gates. Se instala junto a ellos.
- Gitleaks fijado: **8.30.1**, `gitleaks_8.30.1_linux_x64.tar.gz`, SHA-256 `551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb`. Coincide con el `checksums.txt` del release y con el digest de la API de GitHub.
- CA12 («no quedan marcas anteriores en `tools/`») exceptúa la detección: `check-changelog.sh` y `check-contract.sh` nombran la marca anterior para sugerir la nueva (CA3). La prueba lista esos dos archivos.

