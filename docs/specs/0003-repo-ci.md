# 0003. CI del propio repo en GitHub Actions

- **Estado:** Hecha (2026-12-01). Aprobada el mismo día con las decisiones de §9; ajustes en §10. Estado verificado en la [bitácora](../sessions/2026-12-01-repo-publico-y-ci.md)
- **Fecha:** 2026-12-01
- **Tarea:** primera de v0.2.0 ([ROADMAP](../ROADMAP.md#v020-guardas-del-agente-y-autoauditoría)), clase L: toca gates y el workflow que se distribuye
- **Rama:** `feature/repo-ci` · **PR:** #3
- **Requisitos:** [PRD](../PRD.md) N1, N8 y riesgo «un gate que no corre se toma como aprobado» · **Depende de:** [spec 0002](0002-quality-gates.md) (estados, R1 y R4)

## 1. Problema

- El repo ya es público, pero **no tiene CI**: no hay `.github/workflows/`. Todo se valida solo con `./check.sh` en la máquina de quien trabaja, y nada impide mergear a `main` con algo en rojo.
- El repo dice que **se aplica a sí mismo** la metodología (PRD N8), pero no usa el gate de CHANGELOG que distribuye. El PR #1 entró a `main` sin entrada en el CHANGELOG, y nada lo detectó.
- En la liberación de v0.1.0 quedaron en **NO EJECUTADO**: el workflow en GitHub Actions (sin remoto), actionlint (no instalado) y las acciones fijadas por SHA (R4 de la spec 0002).
- N1 pide Python 3.10 o mayor, pero las pruebas solo corrieron con la versión de una máquina.

## 2. Alcance

**Dentro:**
- `.github/workflows/ci.yml` del propio repo, con dos jobs:
  - `check`: corre `./check.sh` con Gitleaks, ShellCheck y actionlint disponibles, en Python 3.10 y en la versión estable más reciente;
  - `changelog`: corre `tools/check-changelog.sh` sobre el rango del PR o del push, con las rutas de código de este repo.
- Modo estricto de `check.sh` para CI: ShellCheck y actionlint pasan de opcionales a obligatorios, así que un NO EJECUTADO hace fallar el job.
- actionlint revisa también `.github/workflows/` del propio repo.
- Acciones de GitHub fijadas por SHA en el CI del repo y en lo distribuible: `quality-gates.yml` y los CI de los stacks (P2).
- Evidencia de una corrida en verde y de una en rojo a propósito en GitHub.
- Documentación: CHANGELOG, ROADMAP, README (sección de gates) y bitácora.

**Fuera:**
- Gitleaks en otras plataformas (macOS, arm64): sigue en el ROADMAP v0.2.0.
- Validar Codex, Cursor y Copilot en un proyecto real.
- La protección de la rama `main` en GitHub: es un ajuste de la cuenta que hace el usuario (§8, P4). La spec solo deja el nombre de los checks listo para exigirlos.
- Publicar releases o paquetes.

## 3. Diseño

### Disparadores y permisos

- `pull_request` y `push` a `develop` y `main` (P1).
- `permissions: contents: read`. `concurrency` por rama con `cancel-in-progress`.
- Ningún job usa secretos del repo: todo corre igual en el fork de un tercero.

### Job `check`

1. `actions/checkout` con `fetch-depth: 0`, porque el gate de secretos revisa todo el historial.
2. `actions/setup-python` con una matriz de `3.10` (mínimo de N1) y `3.x`.
3. `tools/get-gitleaks.sh` (versión y checksum de `tools/gitleaks.env`).
4. actionlint con versión fija y SHA-256 verificado, descargado como Gitleaks. ShellCheck viene en `ubuntu-latest`; se imprime su versión.
5. `CHECK_STRICT=1 ./check.sh`.

### Modo estricto de `check.sh`

- Con `CHECK_STRICT=1`, shellcheck y actionlint se registran como **obligatorios**. Sin la variable, el comportamiento local no cambia: siguen opcionales.
- La tabla de salida muestra el tipo real (`obligatorio`) para que el log de CI no confunda.
- `CHECK_STRICT` con otro valor que no sea vacío, `0` o `1`: uso incorrecto, con código 2 y mensaje claro. Nunca se interpreta como verdadero en silencio.

### Job `changelog`

- `tools/check-changelog.sh "$BASE" "$HEAD" "$CODE_PATHS"`, con `BASE` y `HEAD` como en `quality-gates.yml`.
- `CODE_PATHS` de este repo: `install.sh`, `check.sh`, `tools/`, `core/`, `adapters/`, `quality-gates/`, `stacks/`, `tests/` y `.github/`. Los cambios solo en `docs/` o `*.md` de la raíz no exigen CHANGELOG.
- Un push sin commit base (la primera vez de una rama) da NO EJECUTADO y falla, como en los proyectos instalados. Para eso se abre un PR.

### Acciones por SHA

- Cada `uses:` lleva un SHA de 40 caracteres y la etiqueta como comentario: `actions/checkout@<sha> # v4.x.y`.
- Los SHA se toman del tag oficial de cada acción al implementar, y se anotan en la bitácora.

## 4. Criterios de aceptación

- [x] **CA1.** Existe `.github/workflows/ci.yml` con los jobs `check` y `changelog`, disparadores `pull_request` y `push` a `develop` y `main`, y `permissions: contents: read`.
- [x] **CA2.** El job `check` corre `./check.sh` con `CHECK_STRICT=1` en Python 3.10 y en `3.x`.
- [x] **CA3.** Con `CHECK_STRICT=1`, shellcheck y actionlint no instalados dan NO EJECUTADO **obligatorio** y `check.sh` sale con 1. Sin la variable, siguen siendo opcionales y salen con 0.
- [x] **CA4.** `CHECK_STRICT` con un valor inválido sale con 2 y un mensaje de uso, sin correr los controles.
- [x] **CA5.** actionlint revisa también `.github/workflows/*.yml` del propio repo.
- [x] **CA6.** Todos los `uses:` del CI del repo, de `quality-gates.yml` y de los CI de los stacks están fijados por un SHA de 40 caracteres hexadecimales con la etiqueta en un comentario.
- [x] **CA7.** actionlint se descarga con versión fija y su SHA-256 se verifica antes de usarlo. Un checksum que no coincide hace fallar el paso.
- [x] **CA8.** El job `changelog` usa `tools/check-changelog.sh` con las rutas de §3. Un PR que cambia `tools/` sin tocar `CHANGELOG.md` sale **FALLÓ**.
- [x] **CA9.** En GitHub, el PR de esta tarea sale con los dos jobs en verde. Un PR de prueba, sin CHANGELOG y con código cambiado, sale en rojo y se cierra sin mergear. Los enlaces a ambas corridas quedan en la bitácora.

## 5. Plan y tareas

| # | Tarea | Criterios |
|---|---|---|
| 1 | Pruebas en rojo: workflow como texto (como `test_quality_gates.py`), modo estricto y valor inválido de `check.sh`, SHA en los `uses:` | CA1-CA8 |
| 2 | Modo estricto en `check.sh` y actionlint sobre `.github/workflows/` | CA3-CA5 |
| 3 | `.github/workflows/ci.yml` con los dos jobs, la obtención de actionlint y los SHA | CA1, CA2, CA6-CA8 |
| 4 | SHA en `quality-gates.yml` y en los CI de los stacks | CA6 |
| 5 | Corridas reales en GitHub: el PR en verde y el PR de prueba en rojo | CA9 |
| 6 | CHANGELOG, ROADMAP, README, Estado verificado y bitácora | DoD clase L |

## 6. Plan de pruebas

- **Automáticas:** `tests/` revisa el workflow como texto: jobs, disparadores, permisos, SHA y comandos. También corre `check.sh` con un PATH sin shellcheck ni actionlint, con y sin `CHECK_STRICT`, y con un valor inválido. Cada prueba nueva se ve en rojo antes del cambio.
- **En GitHub:** el PR de la tarea y el PR de prueba de CA9. Es la única forma de validar el workflow de verdad; se anota como evidencia, no como prueba automática.

## 7. Riesgos

| # | Riesgo | Mitigación |
|---|---|---|
| R1 | Un SHA desactualizado se queda sin parches de seguridad | El comentario con la etiqueta permite revisarlo; Dependabot para acciones queda como idea en el ROADMAP |
| R2 | La matriz de Python duplica el tiempo del CI | La suite tarda unos 2 minutos; los jobs corren en paralelo |
| R3 | El modo estricto rompe la experiencia local | Solo se activa con la variable; sin ella, `check.sh` se comporta igual que en v0.1.0 |
| R4 | Un PR de un fork no puede descargar Gitleaks o actionlint | Las descargas son públicas y no usan secretos |
| R5 | `pull_request` de forks corre código de terceros | Permisos de solo lectura y sin secretos: no hay nada que robar ni escribir |

## 8. Preguntas para el usuario

| # | Pregunta | Recomendación |
|---|---|---|
| P1 | `AGENTS.md` usa `develop` como rama de integración, pero en GitHub solo existe `main`. ¿Se crea `develop` en GitHub o se simplifica el flujo a ramas `feature/*` que van directo a `main`? | Crear `develop`: el repo debe aplicarse la metodología que distribuye, y el workflow común ya dispara en `develop` y `main` |
| P2 | ¿Fijar por SHA también `quality-gates.yml` y los CI de los stacks (lo que se instala en otros proyectos), o solo el CI del repo? | Las dos cosas en esta tarea: es el mismo cambio, y actionlint lo valida en la misma corrida |
| P3 | ¿Modo estricto para ShellCheck y actionlint en CI? | Sí: en CI siempre están disponibles, así que un NO EJECUTADO ahí es un error real |
| P4 | Después de mergear, ¿activas en GitHub la protección de `main` exigiendo los checks `check` y `changelog`? Es gratis en repos públicos | Sí: sin eso el CI avisa, pero no impide mergear en rojo |

## 9. Decisiones del usuario (2026-12-01)

| # | Decisión |
|---|---|
| P1 | Se crea `develop` en GitHub desde `main` (hecho el 2026-12-01). Los PR van a `develop`; `develop` pasa a `main` con aprobación del usuario |
| P2 | SHA en el CI del repo y en lo distribuible, en esta misma tarea |
| P3 | Modo estricto en CI: ShellCheck y actionlint obligatorios ahí; opcionales en local |
| P4 | Pendiente: el usuario activa la protección de `main` después del merge |

## 10. Ajustes de implementación

- **ShellCheck con `-S warning`.** ShellCheck 0.11 agrega avisos de nivel info (SC2329) que la v0.1.0 no tenía. El estándar acordado en la liberación de v0.1.0 es «warning o mayor», así que `check.sh` lo pasa explícito. Prueba: `test_shellcheck_con_severidad_warning`, vista en rojo antes del cambio.
- **`tests/test_check_sh.py` aislado de `CHECK_STRICT`.** Al correr la suite con `CHECK_STRICT=1`, como hará el CI, tres de sus pruebas fallaban porque heredaban la variable. Ahora la quitan de su entorno.
- **Matriz de Python.** CA2 se cumple con `matrix.python: ['3.10', '3.x']` y `python-version: ${{ matrix.python }}`, no con la lista directa en `python-version`.
- **SHA usados** (tags oficiales, leídos con `git ls-remote` el 2026-12-01): `actions/checkout` v4.4.0 `11d5960a326750d5838078e36cf38b85af677262`, `actions/setup-python` v5.6.0 `a26af69be951a213d495a4c3e4e4022e16d87065`, `actions/setup-node` v4.4.0 `49933ea5288caeca8642d1e84afbd3f7d6820020`, `actions/upload-artifact` v4.6.2 `ea165f8d65b6e75b540449e92b4886f43607fa02`. actionlint 1.7.12, SHA-256 de `linux_amd64` del archivo oficial de checksums.
- **`persist-credentials: false`** en los `checkout` del CI del repo: ningún paso necesita escribir en el repo.
