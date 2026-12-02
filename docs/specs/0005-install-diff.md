# 0005. `install.sh --diff`: actualizar un proyecto ya instalado

- **Estado:** Hecha (2026-12-02). Aprobada el mismo día con P1 = solo `--diff` y P2 = código 1 si hay algo que actualizar. Ajustes en §10
- **Fecha:** 2026-12-02
- **Tarea:** primera de v0.3.0 ([ROADMAP](../ROADMAP.md)), clase L: instalador
- **Rama:** `feature/install-diff`
- **Requisitos:** [PRD](../PRD.md) F1 y N3 (nunca sobrescribir) · **Depende de:** [spec 0001](0001-installer.md)

## 1. Problema

Al actualizar un proyecto real de 0.1.x a 0.2.1 con el flujo actual (volver a correr `install.sh`), salieron tres problemas:

1. **Duplicados por nombres anteriores.** El proyecto usa los nombres en español de instalaciones anteriores (`docs/sesiones/`, `docs/arquitectura.md`, `docs/adr/0000-plantilla.md`…). El instalador no los reconoce y propone crear 17 copias vacías con los nombres actuales (`docs/sessions/`, `docs/architecture.md`, `docs/adr/0000-template.md`…).
2. **Todo lo distinto sale igual.** Los 11 «Pendientes de revisión» mezclan archivos del blueprint que conviene actualizar (`.blueprint/version`, `quality-gates.yml`) con documentos del proyecto que nunca se deben tocar (`AGENTS.md`, `CHANGELOG.md`). Para saber qué hacer con cada uno, hay que comparar a mano.
3. **Las opciones se repiten de memoria.** Hay que volver a escribir `--stack`, `--adapters` y `--no-api`. Si se olvida una, el plan sale distinto: sin `--stack`, `.blueprint/version` apareció como pendiente aunque solo cambiaba esa línea.

## 2. Alcance

**Dentro:**
- `./install.sh --diff <destino>`: **solo lee**. Compara el destino con lo que instalaría la versión actual del blueprint y clasifica cada archivo.
- Las opciones (`stack`, `adapters`, `api`) se toman de `.blueprint/version` del destino. Una opción dada en la línea de comandos manda sobre la registrada, y el reporte lo dice.
- Una tabla de nombres anteriores (`install-aliases.tsv`): si el destino tiene el nombre anterior, el archivo cuenta como presente y no se propone crearlo.
- Cada archivo instalable se marca como **del blueprint** (se puede reemplazar) o **del proyecto** (lo llena el equipo y nunca se toca).
- Para cada archivo del blueprint que cambió, el diff unificado y el comando exacto para actualizarlo.

**Fuera (según P1):**
- Aplicar cambios. `--diff` no escribe nada; si P1 lo pide, `--update` llega en otra tarea.
- Renombrar los archivos del proyecto a los nombres actuales.
- Comparar el contenido de los documentos del proyecto con las plantillas nuevas: son del proyecto.

## 3. Diseño

### Clasificación

| Estado | Cuándo | Qué hacer |
|---|---|---|
| **Al día** | Idéntico a lo que se instalaría | Nada |
| **Nuevo** | No existe en el destino con ningún nombre | Correr `install.sh` sin `--diff` para crearlo |
| **Con otro nombre** | Existe con un nombre de `install-aliases.tsv` | Nada; no se crea el duplicado |
| **Actualizable** | Archivo del blueprint con contenido distinto | Diff y comando `cp` sugerido |
| **Del proyecto** | Documento del proyecto con contenido distinto | Nada: es normal que difiera |

### Archivos del blueprint

- `.blueprint/tools/**`, `.claude/hooks/**`, `.claude/skills/**`, `.github/workflows/quality-gates.yml` y `.blueprint/version`.
- `quality-gates.yml` lleva el `CODE_PATHS` del proyecto. El diff se calcula con el `CODE_PATHS` que ya tiene el destino, así que solo muestra lo que cambió en el blueprint (por ejemplo, las líneas `uses:`).
- `.blueprint/version`: compara la versión registrada con la nueva y conserva la fecha de instalación.
- `.claude/settings.json` cuenta como del blueprint, pero si difiere se marca «revisar»: el proyecto puede haberle agregado permisos propios.

### `install-aliases.tsv`

Dos columnas por línea: `<nombre actual>` y `<nombre anterior>`. Las líneas con `#` son comentarios. Empieza con los nombres que se vieron en el proyecto real: `docs/sessions` ↔ `docs/sesiones`, `docs/architecture.md` ↔ `docs/arquitectura.md`, `docs/glossary.md` ↔ `docs/glosario.md`, `docs/modules.md` ↔ `docs/modulos.md`, `docs/backlog.md` ↔ `docs/pendientes.md`, `docs/contract` ↔ `docs/contrato`, `docs/integrations` ↔ `docs/integraciones`, `docs/operations` ↔ `docs/operacion`, `0000-template.md` ↔ `0000-plantilla.md` y el ADR de adopción ↔ `NNNN-adoptar-…`.

### Salida

El mismo formato de secciones del resumen actual, en el orden de la tabla. Al final, la versión registrada contra la nueva. Código 0 si todo está al día o con otro nombre; 1 si hay algo nuevo o actualizable (sirve en CI para avisar que hay una versión nueva); 2 uso; 3 destino inválido o sin `.blueprint/version`.

## 4. Criterios de aceptación

- [x] **CA1.** `--diff` no escribe nada en el destino: mismos archivos, contenidos y fechas antes y después.
- [x] **CA2.** Sin opciones en la línea de comandos, toma `stack`, `adapters` y `api` de `.blueprint/version`. Una opción explícita manda, y el reporte lo dice.
- [x] **CA3.** Un destino con los nombres anteriores de `install-aliases.tsv` no recibe propuestas de duplicados: esos archivos salen «Con otro nombre».
- [x] **CA4.** Un archivo del blueprint que cambió sale «Actualizable», con su diff y el comando para copiarlo. Un documento del proyecto distinto sale «Del proyecto», sin diff.
- [x] **CA5.** En `quality-gates.yml`, el diff ignora el `CODE_PATHS` del proyecto y solo muestra lo que cambió en el blueprint.
- [x] **CA6.** Códigos de salida de §3. Sin `.blueprint/version` en el destino: código 3, con la sugerencia de instalar primero.
- [x] **CA7.** Una prueba reproduce el caso real: una instalación con nombres anteriores, actualizada a la versión actual, no propone ningún duplicado.
- [x] **CA8.** README, ARCHITECTURE y la ayuda de `install.sh` documentan el flujo de actualización.

## 5. Plan y tareas

| # | Tarea | Criterios |
|---|---|---|
| 1 | Pruebas en rojo, incluida la del caso real | Todos |
| 2 | Leer las opciones de `.blueprint/version` | CA2, CA6 |
| 3 | `install-aliases.tsv` y su uso en el plan | CA3, CA7 |
| 4 | Clasificación, diff y reporte | CA1, CA4, CA5, CA6 |
| 5 | Documentación | CA8 |

## 6. Riesgos

| # | Riesgo | Mitigación |
|---|---|---|
| R1 | Un archivo del proyecto clasificado como del blueprint invita a reemplazarlo | Lista corta y explícita en §3; `--diff` solo sugiere, nunca copia |
| R2 | La tabla de nombres anteriores se queda incompleta | Cada nombre nuevo que aparezca en un proyecto real se agrega con su prueba |
| R3 | `install.sh` crece y se vuelve difícil de mantener | La clasificación vive en funciones separadas y reutiliza el plan del modo normal |

## 7. Plan de pruebas

Pruebas en `tests/test_install.py` con destinos temporales: una instalación de la versión actual (todo al día), una con archivos del blueprint modificados, una con los nombres anteriores y una con opciones distintas a las registradas. Cada prueba se ve en rojo antes del cambio.

## 8. Preguntas para el usuario

| # | Pregunta | Recomendación |
|---|---|---|
| P1 | ¿Solo `--diff`, que muestra, o también `--update`, que reemplaza los archivos del blueprint con respaldo? | Solo `--diff` en esta tarea: es lo que faltó en el caso real y no tiene riesgo. `--update` después, cuando `--diff` se haya usado en un proyecto |
| P2 | ¿`--diff` sale con 1 si hay algo actualizable, para poder usarlo en CI? | Sí |

## 9. Decisiones del usuario (2026-12-02)

- P1: solo `--diff`. `--update` queda en el ROADMAP de v0.3.0, para cuando `--diff` se haya usado en un proyecto.
- P2: código 1 si hay algo nuevo o actualizable.

## 10. Ajustes de implementación y evidencia

- **Nombre y descripción desde `AGENTS.md`.** Con `--diff <destino>` solo, las plantillas se llenaban con un nombre genérico y todos los documentos sin tocar salían «Del proyecto». Ahora el nombre se toma de la primera línea de `AGENTS.md` (`# AGENTS.md: <nombre>`) y la descripción de la línea donde la deja la plantilla; el reporte lo dice. Prueba agregada a `test_ca6_recien_instalado_todo_al_dia`, vista en rojo antes del cambio.
- **`.blueprint/stack/` también es del blueprint:** son los ejemplos del stack, que se revisan a mano.
- **Rojo antes del código:** `tests/test_install_diff.py`, 9 pruebas, 9 fallas.
- **`CHECK_STRICT=1 ./check.sh`:** APROBADO (`tools/tests` 76 y `tests` 164, ShellCheck, actionlint).
- **Caso real simulado:** una instalación con `docs/sesiones/`, `docs/arquitectura.md`, `docs/contrato/` y `0000-plantilla.md`, más una herramienta vieja y un `AGENTS.md` editado: «Nuevos (0)», 5 «Con otro nombre», 1 «Actualizable» con su `cp` y su diff, y solo `AGENTS.md` en «Del proyecto». Código 1.
- **Sin validar:** `--diff` sobre el proyecto real; se corre ahí después del merge.

## 11. Ajustes tras el primer uso real (2026-12-02)

`--diff` sobre el proyecto real: madurez 4,0, 13 archivos «Con otro nombre» y ningún duplicado. Salieron dos falsos avisos:

- **Ejemplos del stack borrados.** Los 7 archivos de `.blueprint/stack/` salían «Nuevos», pero el README pide revisarlos y borrarlos. Si la carpeta no existe, ahora se anotan en una línea y no cuentan para el código de salida.
- **Ruta del contrato del proyecto.** El workflow salía «Actualizable» solo porque el proyecto apunta el gate a `docs/contrato/openapi.json`; aplicar el diff habría roto el gate. Como con `CODE_PATHS`, se conserva la línea del proyecto.

Pruebas `test_ejemplos_del_stack_borrados_no_son_nuevos` y `test_workflow_conserva_la_ruta_del_contrato`, vistas en rojo antes del cambio. Con la estructura del proyecto real simulada, solo quedan como «Nuevos» las skills y el PRD, que el proyecto no tiene.

## 12. El instalador normal también respeta los nombres anteriores (2026-12-02)

Siguiendo una indicación nuestra, el usuario corrió `install.sh` directo, sin `--diff`, para crear las skills y el PRD, y el instalador creó 13 duplicados en inglés de documentos que el proyecto ya tenía en español; hubo que borrarlos a mano. Además, las skills nombran rutas actuales (`docs/sessions/template.md`, `docs/specs/0000-template.md`…) que en ese proyecto no existen, y al reinstalar sin `--stack` quedó `stack=ninguno` sin aviso.

- **Instalar respeta `install-aliases.tsv`:** lo que existe con un nombre anterior no se crea y sale en «Con otro nombre (no se crea)».
- **Skills con los nombres del proyecto:** al preparar `.claude/skills/`, cada ruta actual se cambia por el nombre anterior que exista en el destino, en el orden de la tabla (los archivos antes que sus carpetas). Vale igual para `--diff`, así que unas skills instaladas antes de renombrar se proponen ya adaptadas.
- **Aviso si las opciones difieren** de las de `.blueprint/version`.
- `install-aliases.tsv` agrega `docs/sessions/template.md` ↔ `docs/sesiones/plantilla.md` y se ordena con los archivos primero.

Pruebas `test_instalar_respeta_los_nombres_anteriores`, `test_skills_usan_los_nombres_del_proyecto` y `test_aviso_si_las_opciones_difieren_de_las_registradas`, vistas en rojo antes del cambio. Con las skills editadas a mano como en el proyecto real, `--diff` solo propone una ruta que la edición manual no había cambiado (`docs/operations/runbook.md`).
