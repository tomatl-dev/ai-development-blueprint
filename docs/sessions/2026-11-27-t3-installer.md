# 2026-11-27 · T3: instalador no destructivo e idempotente

- **Repo:** ai-development-blueprint (local, sin remoto)
- **Rama:** `feature/t3-installer`, desde `develop` (`7388a6d`). **Sin merge a `develop`** y sin push: esperan la autorización del usuario. `main` sin cambios.
- **Commits de T3** (en orden):
  - `3d24234` docs: spec del instalador en borrador y decisiones de T3 (sesión anterior);
  - `d92bd13` docs: spec aprobada con los ajustes de la revisión final;
  - `543aa98` test: pruebas en rojo (3.1);
  - `d8e6aa0` feat: contenido del blueprint (3.2);
  - `1c8ff97` feat: interfaz y validaciones (3.3);
  - `992fa3a` feat: plan y escritura segura (3.4);
  - `c2eb63b` feat: `.blueprint/`, fecha y revisiones (3.5);
  - `cbdc5ea` fix: credenciales en `pushurl`, hallazgo de la revisión del diff;
  - el commit de este handoff (3.6), con la documentación.
- **Docs:** [spec 0001](../specs/0001-installer.md) (Hecha), [plan, T3](../IMPLEMENTATION_PLAN.md#t3-instalador--clase-l-spec-docsspecs0001-installermd), [ARCHITECTURE §4](../ARCHITECTURE.md#4-proyecto-instalado), [handoff anterior](2026-11-27-t2-structure.md)

## Recuperación del contexto entre cuentas

La sesión anterior se cortó por el límite de uso. Esta sesión corrió en **otra cuenta de Claude Code**, sin acceso a esa conversación ni a la memoria del asistente.

- **Arranque:** solo desde el repo:
  - `AGENTS.md` y `CLAUDE.md`;
  - el handoff de T2;
  - el plan y la spec 0001;
  - `git log`, `git status` y `git diff`.

  No se usó la memoria global. El usuario **validó** el contexto recuperado antes de cualquier cambio.
- **Qué se reconstruyó:**
  - la spec estaba en **Aprobada** solo en disco: el último commit la dejaba en Borrador;
  - el plan tenía la DoR marcada como cumplida, también sin commit;
  - la tarea 3.1 **no había empezado**: no existían `tests/test_install.py`, `tests/test_legacy_markers.py` ni `VERSION`.

  Las fechas de modificación de los archivos confirmaron que nada era posterior a esas dos ediciones.
- **Inconsistencia detectada:** el CHANGELOG todavía decía «Borrador». Se corrigió en el commit de aprobación (`d92bd13`).
- **Resultado:** **superada**. No hubo preguntas repetidas ni trabajo perdido o duplicado. Lo único que se perdió fue el razonamiento de la sesión anterior, y la spec lo cubría.

## Qué se hizo

1. **3.1, pruebas primero:**
   - `tests/test_install.py` con 17 clases que cubren CA1-CA25;
   - `tests/test_legacy_markers.py`, con la excepción vigilada de D1;
   - un caso sin excepciones en `test_links`.

   Todo se corrió contra el `install.sh` anterior.
2. **3.2:** `VERSION` (`0.1.0-dev`), marcas en inglés (la plantilla del ADR conserva `{{DATE}}`), el enlace al README del destino como texto y fuera `TEMPLATE_LINKS`.
3. **3.3 a 3.5:** reescritura de `install.sh` según la spec, en tres commits:
   - interfaz y validación;
   - plan, seguridad de rutas y escritura con `ln -T`;
   - `.blueprint/`, fecha de la primera instalación y revisiones de RF5.
4. **Revisión del diff:** encontró que la revisión de remotos no miraba `remote.*.pushurl`. Se agregó la prueba (rojo) y después la corrección (`cbdc5ea`).
5. **3.6:**
   - README («Instalar en un proyecto»), ARCHITECTURE §4 y §9, y los README de los stacks (aviso de D1);
   - plan con T3 completo, spec en Hecha y CHANGELOG.

## Registro de pruebas por etapa

Corridas de `test_install`, `test_links`, `test_legacy_markers` y `test_install_smoke`, con un clasificador por caso. Un caso con subcasos cuenta como RED si falla cualquiera de ellos.

| Etapa | RED | GREEN | OMITIDO | ERROR | Notas |
|---|---|---|---|---|---|
| 3.1, primera corrida | 70 | 4 | 0 | 4 | Los 4 ERROR eran **defectos de las pruebas**: leían `.blueprint/version` sin comprobar que existía. Se cambiaron por aserciones. Un subcaso de `test_orden_de_validacion` pasaba por coincidencia (el `mkdir` anterior también salía con 1); ahora exige que el mensaje nombre `VERSION` |
| 3.1, registrada (`543aa98`) | 74 | 4 | 0 | 0 | GREEN: 2 casos previos de `test_links` y 2 de caracterización: `test_tmpdir_queda_limpio` (el instalador anterior no usaba `$TMPDIR`) y `test_excepcion_vigilada_de_los_workflows` |
| 3.2 (`d8e6aa0`) | — | — | — | — | No se corrió la suite completa: solo `test_links`, `test_legacy_markers`, `test_version_del_repo_es_valida` y `test_install_smoke`. Quedaron 2 en rojo, los dos por `install.sh` |
| 3.3 (`1c8ff97`) | 60 | 18 | 0 | 0 | Antes de la corrección hubo 1 ERROR, otra guarda faltante (`sha256` de `.blueprint/version`). Se corrigió en el mismo commit |
| 3.4 (`992fa3a`) | 43 | 35 | 0 | 0 | Los rojos de CA1, CA8-CA10, CA14 y CA15 dependen de `.blueprint/` (3.5): verifican el árbol completo |
| 3.5 (`c2eb63b`) | 0 | 78 | 0 | 0 | 93 subcasos. El mensaje del commit dice «86 subcasos» por error; el historial no se reescribió |
| Final (con `pushurl`) | 0 | 79 | 0 | 0 | Más `test_check_sh` y `test_layout`: 87 casos en `tests/` |

**`./check.sh` en los commits intermedios:** FALLÓ a propósito desde `543aa98` hasta `992fa3a`, por el rojo de TDD de una tarea clase L. Está en APROBADO desde `c2eb63b`.

## Estado verificado

| Control | Estado | Evidencia |
|---|---|---|
| `./check.sh` | ✅ APROBADO | `tools/tests` 18 tests, `tests` 87 tests y sintaxis bash de 4 scripts |
| Criterios CA1-CA25 | ✅ APROBADO | Cada uno con su prueba en `tests/test_install.py` (matriz de la spec §15) y en verde |
| Permisos (CA7) | ✅ APROBADO | Corrió como usuario sin privilegios, así que no hubo OMITIDO |
| Instalación manual (spec §10) | ✅ APROBADO | Instalación con `--no-api` en una carpeta temporal: `AGENTS.md` con nombre y descripción, sin marcas y sin las líneas de API |
| Revisión del diff | ✅ APROBADO | 1 hallazgo (`pushurl`), corregido con prueba |
| shellcheck | ❌ NO EJECUTADO | No está instalado; es opcional y no se instalan dependencias globales |
| macOS y Windows nativo | ❌ NO EJECUTADO | Fuera de alcance (spec §13, R1); el README los declara sin validar |
| Merge a `develop` y push | ❌ NO EJECUTADO | Esperan la autorización del usuario |

## Decisiones tomadas en la sesión

- **Commits por tarea con versiones intermedias derivadas.** El instalador se escribió completo en una carpeta temporal y se probó contra las pruebas de 3.1, ya commiteadas en rojo. Para respetar «cada tarea es un commit» (spec §9), las versiones de 3.3 y 3.4 se derivaron de la final, quitando lo que corresponde a las tareas siguientes, y se probaron en cada etapa.
- **«Modificados» solo con `--update-gitignore`** (spec §5). CA3 pide «Modificados (0)», así que la prueba acepta la sección ausente como 0 cuando no se pasa la opción. Si se prefiere imprimirla siempre, es un cambio de una línea.
- **Pendiente de una carrera:** si `ln -T` falla porque el archivo apareció a mitad de la corrida, queda como Pendiente (§7.8). Si falla por otra causa, es un fallo de escritura: código 1 (§7.7).

## Incidencias y deuda técnica

1. **Dependencias:** además de bash y coreutils, el instalador usa `find`, `grep`, `sed` y `cmp` (diffutils). El instalador anterior ya usaba los tres primeros. RNF5 solo nombra coreutils; el README lista todos.
2. **Nombres con `{{X}}`:** un nombre o una descripción que contenga una marca literal, como `{{FOO}}`, hace que el instalador termine con 1 («marca sin reemplazar»). Es un caso raro y no corrompe nada.
3. **Referencias privadas** en el `README.md` y en los README de los stacks: siguen en **T6**.
4. **Workflows de los stacks:** no son operativos hasta **T4** (D1). Lo vigila `test_legacy_markers`, que falló a propósito cuando una nota nueva nombró la ruta vieja.

## Lo que sigue

1. **Usuario:**
   - revisar T3;
   - autorizar el merge `--no-ff` de `feature/t3-installer` a `develop`.
2. **T4: quality gates y Gitleaks**, clase L. Necesita la spec `docs/specs/0002-quality-gates.md` en **Aprobada**. Incluye:
   - migrar los workflows de los stacks a `.blueprint/tools/`;
   - quitar la excepción de `test_legacy_markers`.

   No empieza sin autorización.

## Para no repetir

- Una prueba que lee un archivo sin comprobar antes que existe da ERROR en vez de RED, y el motivo se pierde. Pon una aserción antes de cada lectura de algo que crea el código bajo prueba.
- Un código de salida esperado puede salir por coincidencia de otro fallo: el `mkdir` anterior salía con 1, igual que un `VERSION` inválido. Comprueba también el mensaje.
- Una excepción vigilada también atrapa la documentación nueva. Al escribir sobre una ruta vieja, descríbela sin nombrarla.
