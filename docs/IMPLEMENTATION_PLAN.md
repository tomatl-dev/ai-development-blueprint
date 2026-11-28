# Plan de implementación: v0.1.0

- **Estado:** Aprobado (2026-11-27), con los ajustes de la revisión. Se ejecuta **una tarea a la vez**.
- **PRD:** [PRD.md](PRD.md) · **Arquitectura:** [ARCHITECTURE.md](ARCHITECTURE.md) · **ADR:** [0001](adr/0001-adopt-own-methodology.md), [0002](adr/0002-modular-architecture.md)

Este documento es la spec de la versión. Las tareas de clase **L** tienen además su propia spec en `docs/specs/`, que se aprueba antes de programar.

## 1. Diagnóstico de partida

**Base:** 4 commits, unas 1 500 líneas. `herramientas/tests`: 8 tests en verde (2026-11-27).

| Hallazgo | Tarea |
|---|---|
| Sin `AGENTS.md`, CHANGELOG ni pruebas del propio repo | T1 |
| `check-changelog.sh` y `check-contract.sh` sin tests | T1 (pruebas de caracterización) |
| `.gitignore` ignora solo `AUDIT_REPORT.md`, no todo `docs/research/` | T1 |
| Estructura mezclada y nombres en español | T2 |
| Instalador sin `--help`, `--dry-run`, validación ni pruebas; modifica un `.gitignore` existente sin permiso | T3 |
| Jobs `changelog` y `contract` duplicados en cada stack; sin escaneo de secretos | T4 |
| Un gate obligatorio que no puede correr sale en verde («se omite» con `exit 0`) | T4 |
| Las marcas de omisión no exigen motivo | T4 |
| Sin PRD, DoR ni DoD proporcionales; CHANGELOG impone CalVer | T5 |
| Nombres privados y piezas atadas al origen en lo distribuible | T6 |
| Referencias al nombre anterior: ninguna versionada. Fuera del repo hay tres (memoria de otro proyecto, bitácora de otro repo, la auditoría privada) | No se tocan |
| Historial: autor con un correo corporativo y mensajes que nombran proyectos privados | Fuera de v0.1.0; se resuelve antes de publicar |

## 2. Restricciones

- No modificar el proyecto de origen ni otros proyectos. Sin despliegues, sin repositorios remotos, sin push y sin reescribir el historial.
- No instalar dependencias globales sin autorización. Gitleaks en local requiere autorización (T4).
- No copiar información privada. No agregar nada fuera del MVP.
- Conservar los 4 commits: los movimientos se hacen con `git mv`.

## 3. Cómo se ejecuta cada tarea

1. Criterios de aceptación: los de §4 y, en las tareas L, la spec aprobada.
2. Pruebas preparadas **antes** del código. En lo nuevo, se registra el rojo.
3. Implementación.
4. `./check.sh` y las validaciones propias de la tarea.
5. Revisión del diff (`git diff --stat` y `git diff`).
6. Evidencia: tabla de archivos, pruebas, resultados, riesgos y siguiente tarea.
7. Handoff: se actualiza la entrada de `docs/sessions/`.
8. **Aprobación del usuario** antes del commit y antes de pasar a la siguiente tarea.

Cada tarea va en una rama `feature/<tarea>` desde `develop` y se mergea a `develop` con `--no-ff` cuando el usuario lo aprueba. No hay remoto, así que no hay PRs en GitHub: la revisión es el diff local más la evidencia. Antes de mergear se revisa que la base sea `develop`.

## 4. Tareas

### T0. Documentos de diseño · clase M

- [x] PRD, ARCHITECTURE, ROADMAP, este plan y los ADR 0001 y 0002 actualizados con la revisión del 2026-11-27.
- [x] ADR 0001 y 0002 en **Aceptada**.
- [x] Commit aprobado por el usuario (2026-11-27).

### T1. Fundamentos del propio blueprint · clase M

El repo se aplica la metodología antes de cambiar su estructura.

**Criterios:**

- [x] `AGENTS.md` del repo (< 150 líneas): qué es, estado actual y estructura objetivo, cómo se trabaja una tarea (§3), clases de cambio con DoR/DoD, restricciones, comandos y estados honestos.
- [x] `CLAUDE.md` con `@AGENTS.md` y la regla «el repo gana a la memoria».
- [x] `CHANGELOG.md` con Keep a Changelog y SemVer, y una sección **[Sin publicar]** que registra T0 y T1.
- [x] `./check.sh` corre todos los tests, `bash -n` sobre cada `.sh` y `shellcheck` si existe. Imprime una tabla con APROBADO, FALLÓ o NO EJECUTADO por control y su tipo (obligatorio u opcional). **Termina distinto de 0** si un obligatorio falla o no se ejecutó; un opcional nunca bloquea.
- [x] Pruebas de caracterización de `check-changelog.sh` y `check-contract.sh`, sobre repos git temporales con una identidad ficticia. Documentan el comportamiento **actual**, incluido el `exit 0` sin commit base, que T4 corregirá.
- [x] Pruebas de `check.sh`: un obligatorio que falla o que no se ejecuta lo hace terminar distinto de 0.
- [x] `.gitignore` ignora `/docs/research/`, y `git check-ignore` lo confirma.
- [x] Primera entrada de handoff en `docs/sessions/`.

- [x] Commit aprobado por el usuario (2026-11-27).

**Fuera de T1:** mover archivos, corregir comportamientos de las herramientas y el instalador.

### T2. Estructura modular y nombres en inglés · clase M

**DoR (cumplida):** criterios escritos aquí y mapa de renombres definido. Rama `feature/t2-structure` desde `develop`.

**Mapa de renombres** (todos con `git mv`):

| Hoy | Después de T2 |
|---|---|
| `plantilla/{AGENTS,CONTRIBUTING,CHANGELOG}.md` | `core/{AGENTS,CONTRIBUTING,CHANGELOG}.md` |
| `plantilla/.gitignore.plantilla` | `core/.gitignore.blueprint` |
| `plantilla/.github/pull_request_template.md` | `core/.github/pull_request_template.md` |
| `plantilla/.github/scripts/check-changelog.sh` | `tools/check-changelog.sh` |
| `plantilla/docs/README.md` | `core/docs/README.md` |
| `plantilla/docs/{arquitectura,modulos,glosario,pendientes}.md` | `core/docs/{architecture,modules,glossary,backlog}.md` |
| `plantilla/docs/adr/{README,0000-plantilla,0001-adoptar-esta-metodologia}.md` | `core/docs/adr/{README,0000-template,0001-adopt-this-methodology}.md` |
| `plantilla/docs/specs/{README,0000-plantilla}.md` | `core/docs/specs/{README,0000-template}.md` |
| `plantilla/docs/sesiones/{README,plantilla}.md` | `core/docs/sessions/{README,template}.md` |
| `plantilla/docs/contrato/README.md` | `core/docs/contract/README.md` |
| `plantilla/docs/operacion/{runbook,correcciones}.md` | `core/docs/operations/{runbook,corrections}.md` |
| `plantilla/docs/integraciones/_plantilla.md` | `core/docs/integrations/_template.md` |
| `plantilla/CLAUDE.md`, `plantilla/.claude/skills/{nueva-spec,nuevo-adr,cerrar-sesion}/` | `adapters/claude/CLAUDE.md`, `adapters/claude/.claude/skills/{new-spec,new-adr,close-session}/` |
| `plantilla/.cursor/rules/agents.mdc` | `adapters/cursor/.cursor/rules/agents.mdc` |
| `plantilla/.github/copilot-instructions.md` | `adapters/copilot/.github/copilot-instructions.md` |
| `herramientas/{contract_diff.py,check-contract.sh,tests/}` | `tools/{contract_diff.py,check-contract.sh,tests/}` |
| `instalar.sh` | `install.sh` |
| `stacks/` | sin cambios de ruta |

**Criterios:**

- [x] **Tests primero, con el rojo registrado:**
  - `tests/test_links.py`: todo enlace relativo de los `.md` del repo (sin `docs/research/`) apunta a un archivo existente;
  - `tests/test_layout.py`: existen `core/`, `adapters/{claude,cursor,copilot}/`, `tools/` e `install.sh`, y no quedan `plantilla/`, `herramientas/` ni `instalar.sh`;
  - `tests/test_install_smoke.py`: `install.sh` instala en un directorio temporal con espacios en la ruta, termina en 0 y deja `AGENTS.md`, `CLAUDE.md` y `docs/sessions/template.md`.
- [x] **Commit 1, solo renombres:** `git diff -M100% --stat` muestra únicamente renombres al 100 % de similitud. Los enlaces de este commit pueden quedar rotos; `develop` solo lo recibe con el merge, cuando ya está todo en verde.
- [x] **Commit 2, rutas y enlaces:**
  - las referencias a las rutas viejas se corrigen en los documentos, los scripts, los tests (`test_suites` de `check.sh`, la ruta en `test_check_changelog.py`) y los stacks (`docs/contrato` pasa a `docs/contract`);
  - `install.sh` se adapta **solo en las rutas**, para que siga funcionando: copia `core/` y todos los adaptadores, como hoy;
  - `grep -rnE "plantilla/|herramientas/|instalar\.sh|docs/(sesiones|contrato|operacion|integraciones)|arquitectura\.md|modulos\.md|glosario\.md|pendientes\.md|nueva-spec|nuevo-adr|cerrar-sesion"` da 0 coincidencias. Se excluyen el CHANGELOG (es historial), `docs/sessions/` del repo (también historial) y `docs/research/`.
    Excepción aprobada por el usuario (2026-11-27): también se excluyen `docs/IMPLEMENTATION_PLAN.md`, `docs/ARCHITECTURE.md` §8, `docs/adr/` y `tests/test_layout.py`. Describen a propósito el estado anterior, y el plan contiene el propio patrón.
- [x] `git log --follow --oneline core/AGENTS.md` llega a `112f4ac`.
- [x] `README.md` con la estructura nueva y la tabla de compatibilidad de ARCHITECTURE §3 (Codex nativo, sin adaptador). `AGENTS.md` del repo sin la nota de «transición».
- [x] CHANGELOG: entrada en **[Sin publicar]** bajo **Cambiado**.
- [x] `./check.sh` termina en `Resultado: APROBADO`, sin obligatorios NO EJECUTADOS.

- [x] Commits aprobados por el usuario (2026-11-27): `f3e854a`, `20e5e65`; merge `--no-ff` `456018f`.

**Fuera de T2:**

- las marcas `{{PROYECTO}}` y `<!-- si:api -->` siguen igual; pasan a `{{PROJECT}}` y `<!-- if:api -->` en T3, junto con el instalador que las reemplaza;
- `quality-gates/` (no se puede versionar una carpeta vacía; nace en T4);
- cualquier cambio de comportamiento del instalador o de las herramientas.

### T3. Instalador · clase L, spec `docs/specs/0001-installer.md`

**Estado: Hecha (2026-11-27).** Evidencia en el [handoff de T3](sessions/2026-11-27-t3-installer.md).

**DoR (cumplida):** spec 0001 **Aprobada** el 2026-11-27, con los ajustes de la revisión final (seguridad de rutas, SemVer estricto, idempotencia con conflictos previos, recuperación de la fecha y pruebas de fechas). Decisiones del usuario del 2026-11-27: las pruebas del instalador van en `tests/` (P1), la versión sale de `VERSION` (P2) y la idempotencia vale en cualquier día (P3); ver la [spec, §14](specs/0001-installer.md#14-decisiones-del-usuario-2026-11-27).

- [x] `--help`, `--dry-run`, `--no-api` (y el alias `--sin-api`), `--adapters claude,cursor,copilot,codex`, `--stack`, `--update-gitignore`.
- [x] Valida los argumentos: opción desconocida, adaptador o stack inexistente, nombre vacío o con saltos de línea, destino que es un archivo o la carpeta del blueprint. Códigos de salida 0, 2 y 3 (ARCHITECTURE §4).
- [x] Resumen con **Creados**, **Omitidos (idénticos)** y **Pendientes de revisión**, cada pendiente con su motivo.
- [x] Revisa las configuraciones existentes de PRD F4. Los mensajes no muestran la URL del remoto ni valores sensibles.
- [x] `VERSION` en la raíz (`0.1.0-dev`) es la única fuente de la versión. `install.sh` lo lee y valida antes de modificar el destino (inexistente, vacío o inválido según SemVer 2.0.0 estricto, por ejemplo `01.2.3`, `1.2.3-01` o `1.2.3-alpha..beta`: código 1, sin escribir) y no duplica la versión como constante. T7 lo cambia a `0.1.0`.
- [x] `.blueprint/version` con `version` (de `VERSION`), `installed` (fecha de la primera instalación), `adapters`, `stack` y `api`. No quedan `{{…}}` sin reemplazar.
- [x] **Idempotencia en cualquier día:** se conserva la fecha de la primera instalación. Una instalación posterior, otro día, no modifica el ADR 0001 ni lo reporta como conflicto solo por la fecha. Sin `.blueprint/version`, la fecha se recupera del ADR solo si coincide con la plantilla salvo por su campo de fecha válido; si no, se usa la de hoy, con aviso. Toda comparación es byte a byte. Repetir la instalación no crea, no modifica y no agrega conflictos: 0 pendientes si la primera fue limpia, los conflictos previos pueden seguir y los avisos no cuentan. Las pruebas demuestran que se simulan dos fechas distintas, sin exigir que `date` se llame en la reinstalación.
- [x] **Seguridad de rutas:** no sigue enlaces simbólicos en componentes intermedios (en especial `docs/`, `.github/` y `.blueprint/`), toda escritura queda dentro del destino resuelto, y la publicación con `ln -T` no sobrescribe ni escribe dentro de una carpeta existente. Lo mismo vale para `--update-gitignore`. La fecha no se quita de la plantilla (eso sería T5).
- [x] **Pruebas** (`tests/test_install.py`, escritas antes y con su rojo registrado; las pruebas del instalador son del blueprint, y las de las herramientas siguen en `tools/tests/`):
  - destino vacío;
  - proyecto existente con archivos propios: checksums iguales antes y después, y los conflictos listados;
  - idempotencia: la segunda corrida da 0 creados y 0 modificados;
  - reinstalación en otra fecha, simulada sin cambiar el reloj del sistema: el ADR 0001 y `.blueprint/version` conservan la fecha original y salen como idénticos;
  - `VERSION` inexistente, vacío o inválido: código 1 y destino sin cambios;
  - `--dry-run`: el árbol del destino queda igual byte a byte;
  - rutas con espacios en el destino y en el blueprint;
  - `--no-api` y `--adapters`;
  - argumentos inválidos devuelven el código esperado;
  - un remoto con credenciales genera aviso y la URL no aparece en la salida;
  - sin `--update-gitignore`, el `.gitignore` no cambia;
  - reinstalación sobre un proyecto con conflictos previos: mismos pendientes, ninguno nuevo;
  - enlaces simbólicos a carpetas externas: lo externo queda intacto.
- [x] **Deuda de T2** (aprobada por el usuario el 2026-11-27):
  - El enlace `core/docs/README.md → ../README.md` se cambia por texto sin enlace y se quita la excepción `TEMPLATE_LINKS` de `tests/test_links.py`; el test pasa sin excepciones. El instalador no crea ni modifica el README del destino.
  - El instalador no copia `__pycache__/`, `*.pyc` ni otros artefactos temporales. Prueba: con un `__pycache__/` y un `.pyc` en el blueprint, ninguno aparece en el destino.
  - `.blueprint/tools/` se instala **sin** los tests internos del blueprint. Prueba: en un destino instalado, `.blueprint/tools/check-changelog.sh` corre y da el resultado esperado (rojo con código sin CHANGELOG, verde con CHANGELOG). Las pruebas de integración viven en el blueprint y corren contra destinos temporales.
  - Se quitan las marcas y rutas heredadas: `{{PROYECTO}}`, `{{DESCRIPCION}}`, `{{FECHA}}`, `<!-- si:api -->`, `.plantilla-stack/` y `.github/scripts/`. Pasan a `{{PROJECT}}`, `{{DESCRIPTION}}`, `{{DATE}}`, `<!-- if:api -->`, `.blueprint/stack/` y `.blueprint/tools/`. Prueba: un `grep` de las marcas viejas en `core adapters stacks install.sh` y en un destino instalado da 0. La única excepción son los dos workflows de stack, listados por nombre (ver la dependencia con T4).
  - La neutralización de referencias privadas sigue en T6.
- [x] **Dependencia con T4** (aprobada por el usuario el 2026-11-27): `stacks/python-fastapi/.github/workflows/ci.yml` y `stacks/node-vite/.github/workflows/ci.yml` siguen llamando a `.github/scripts/check-changelog.sh` y a `tools/check-contract.sh`. **No son operativos** hasta que T4 los migre a `.blueprint/tools/` y quite sus jobs comunes. T3 no los toca. Su excepción del `grep` cubre solo esos dos archivos y la vigila un test: si aparece la ruta vieja en otro archivo, el test falla; si T4 la quita de un workflow, también falla, para obligar a quitar la excepción.

### T4. Quality gates y Gitleaks · clase L, spec `docs/specs/0002-quality-gates.md`

**Estado: Hecha (2026-11-27).** Evidencia en el [handoff de T4](sessions/2026-11-27-t4-quality-gates.md). Mergeada a `develop` con `--no-ff` (`5515834`); `./check.sh` APROBADO sobre `develop`. **Pendientes sin validar** (no se ejecutaron): el workflow en GitHub Actions (no hay remoto), actionlint (no instalado), Gitleaks en plataformas distintas de Linux x86-64 y las acciones fijadas por SHA (ROADMAP v0.2.0).

**DoR (cumplida):** spec 0002 **Aprobada** el 2026-11-27. Gitleaks en local: binario fijado con checksum en `.blueprint/bin/`, ignorado por git (P1, opción A). Las demás decisiones (P2-P4) están en la [spec, §12](specs/0002-quality-gates.md#12-decisiones-del-usuario-2026-11-27).

- [x] `quality-gates/README.md` con el catálogo de ARCHITECTURE §5: obligatorios y opcionales, y cómo se omite cada uno.
- [x] `quality-gates/github/quality-gates.yml`: jobs `secrets`, `changelog` y `contract` (este se quita con `--no-api`). Gitleaks con versión fija, checksum verificado y `--redact`.
- [x] **Tests primero (rojo registrado):**
  - sin commit base, `check-changelog.sh` y `check-contract.sh` terminan en NO EJECUTADO con código distinto de 0;
  - «no aplica» se distingue;
  - una marca sin motivo no omite;
  - una marca con motivo da OMITIDO con `::warning::` y el motivo.
- [x] Los CI de stack quedan sin los jobs comunes; cada stack trae `code-paths`.
- [x] Gitleaks detecta un secreto de prueba en un repo temporal y no imprime su valor. Si Gitleaks no está disponible, la fila queda NO EJECUTADO y la tarea **no se da por terminada**.
- [x] La plantilla de PR tiene la sección «Gates omitidos» y `AGENTS.md` dice que un agente no agrega omisiones sin aprobación.

### T5. Contenido del core · clase M

**Estado: Hecha (2026-11-27).** Evidencia en el [handoff de T5](sessions/2026-11-27-t5-core-content.md).

**DoR (clase M, sin spec):** criterios de aceptación de abajo, autorizados por el usuario el 2026-11-27. Cada uno tiene su prueba en `tests/test_core_content.py` (o en `test_install.py`), escrita antes del cambio.

1. `core/docs/prd.md`: plantilla de **una página** (menos de 60 líneas), con problema, usuarios, objetivos y métricas, alcance (dentro y fuera), requisitos y riesgos. La enlazan el índice de `docs/` y el `AGENTS.md` del core.
2. La plantilla de spec tiene **Plan y tareas**. La plantilla de PR tiene **Clase (S/M/L)** y **Test en rojo**.
3. `CONTRIBUTING.md` del core es la **única** fuente de la DoR y la DoD por clase en el proyecto instalado (la tabla del ADR 0001), con la regla de **PRs encadenados** y la alternativa cuando **no se puede proteger** la rama de producción. El `AGENTS.md` del core la enlaza sin copiarla.
4. La plantilla de CHANGELOG sigue Keep a Changelog **sin imponer CalVer**: el esquema lo elige el proyecto. CONTRIBUTING no impone CalVer al publicar.
5. **Cursor** lee `AGENTS.md` de forma nativa (documentación oficial, ver ARCHITECTURE §3): se quita `adapters/cursor/`. `--adapters cursor` se acepta y, como `codex`, no copia nada. El adaptador por defecto pasa a `claude,copilot`. **Copilot** lo lee solo en algunas superficies: el adaptador se conserva y queda *sin validar*.
6. El `AGENTS.md` instalado tiene menos de 150 líneas.

- [x] `core/docs/prd.md`, de una página.
- [x] Spec con **Plan y tareas**. Plantilla de PR con **Test en rojo** y **Clase (S/M/L)**.
- [x] `CONTRIBUTING.md` con DoR y DoD por clase (las del ADR 0001), regla de PRs encadenados y alternativa cuando no se puede proteger la rama de producción.
- [x] CHANGELOG de plantilla sin CalVer impuesto: Keep a Changelog y el esquema del proyecto.
- [x] Soporte nativo de `AGENTS.md` en Cursor y Copilot comprobado en su documentación oficial. Si se confirma, se quita el adaptador. Si no, se conserva como *sin validar*.
- [x] El `AGENTS.md` instalado tiene menos de 150 líneas (`wc -l` en la prueba del instalador).

### T6. Neutralizar y generalizar · clase M

**Estado: Hecha (2026-11-27).** Pruebas en `tests/test_neutral.py`. La lista local de términos privados (fuera del repo) da 0 coincidencias en lo distribuible y en todo el árbol actual; el historial de git no se reescribe. Evidencia en el [handoff de la v0.1.0](sessions/2026-11-27-release-0.1.0.md).

- [x] La búsqueda de términos privados (lista local fuera del repo) da **0** coincidencias en `core adapters tools quality-gates stacks install.sh README.md`.
- [x] `check-api-contract.mjs` es configurable (archivo y regex por argumento o variable de entorno).
- [x] Se quitan `record_fixtures.py`, «catálogo», `wa.me` y «romper al front».
- [x] Notas de los stacks: validación de secretos al arrancar (python) y nada de tokens en `localStorage` (node).

### T7. Liberación local v0.1.0 · clase M

**Estado: Hecha (2026-11-27), sin tag, push ni publicación.** Evidencia en el [handoff de la v0.1.0](sessions/2026-11-27-release-0.1.0.md).

- [x] `README.md` con qué es, el ciclo, los módulos, la instalación y la tabla de compatibilidad y validación.
- [x] `CHANGELOG.md` con `[0.1.0] - AAAA-MM-DD`.
- [x] `VERSION` dice `0.1.0` y coincide con la última versión publicada en `CHANGELOG.md`. `VERSION` es la única fuente de verdad (spec 0001, R7).
- [x] Lista de liberación (§6) completa.
- [ ] Tag local `v0.1.0`, solo si el usuario lo pide. Sin push. **NO EJECUTADO:** espera la aprobación del usuario.

## 5. Trazabilidad

| Requisito (PRD) | Tarea | Prueba |
|---|---|---|
| F1 No sobrescribir | T3 | Checksums en proyecto existente; idempotencia |
| F2 `--help`, `--dry-run`, validación | T3 | Árbol idéntico en simulación; códigos de salida |
| F3 Conflictos y resumen | T3 | Proyecto existente con archivos distintos |
| F4 Configuraciones existentes | T3 | `CLAUDE.md` sin import, `.gitignore` sin `.env`, remoto con credenciales |
| F5 Adaptadores, Codex nativo | T2, T3 | `--adapters codex` no copia nada |
| F6, F7, F8 Stack, `--no-api`, versión | T3 | Pruebas del instalador |
| F9, F10 Gates y omisiones | T4 | Tests de estados y marcas; secreto de prueba |
| F11 Plantillas, DoR y DoD | T5 | Revisión; `wc -l` |
| F12 Compatibilidad documentada | T2, T5 | Tabla en el README; fuentes citadas |
| N2, N3 Idempotencia y espacios | T3 | Pruebas del instalador |
| N4 Sin datos sensibles en salidas | T3, T4 | Las salidas no contienen la URL ni el secreto de prueba |
| N7 Versionado | T5 | Plantilla de CHANGELOG |
| N8 Metodología aplicada | T1 en adelante | `AGENTS.md`, `check.sh`, specs 0001 y 0002, bitácora |
| Handoff real (PRD §6) | T1 y la sesión siguiente | La entrada de esa sesión dice si arrancó sin preguntas repetidas |

## 6. Lista de liberación

1. `./check.sh` sin FALLÓ ni obligatorios NO EJECUTADOS, con la salida en la bitácora.
2. 0 coincidencias de términos privados en lo distribuible.
3. `git status` limpio y `git check-ignore docs/research/AUDIT_REPORT.md`.
4. Instalación manual en un directorio temporal y lectura del `AGENTS.md` resultante.
5. Al menos un handoff real entre sesiones registrado.
6. Bitácora de cierre con **Estado verificado**.

## 7. Riesgos

- **Sin remoto no corre el CI real.** `check.sh` lo sustituye en local. Los workflows quedan en NO EJECUTADO, sin reportarlos como aprobados, hasta que haya remoto.
- **Gitleaks en local** depende de una autorización (T4). Sin ella, T4 no se puede cerrar.
- **El handoff real** necesita una sesión nueva. No se puede validar dentro de la misma conversación.
