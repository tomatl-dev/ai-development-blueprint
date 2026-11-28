# 2026-11-27 · T2: estructura modular y nombres en inglés

- **Repo:** ai-development-blueprint (local, sin remoto)
- **Ramas:** `feature/t2-structure`, desde `develop` (`eacb0dc`), mergeada a `develop` con `--no-ff`. `main` sin cambios (`c0d0644`). La rama de respaldo `backup/t0-t1-identidad-corporativa` se conserva, solo en local.
- **Commits:**
  - `f3e854a` refactor: estructura modular con nombres en inglés (35 renombres R100, 0 líneas);
  - `20e5e65` refactor: rutas y enlaces de la estructura modular;
  - `456018f`: merge `--no-ff` a `develop`.
- **Docs:** [IMPLEMENTATION_PLAN §4, T2](../IMPLEMENTATION_PLAN.md#t2-estructura-modular-y-nombres-en-inglés--clase-m) (criterios y mapa de renombres), [ARCHITECTURE §2 y §3](../ARCHITECTURE.md), [ADR 0002](../adr/0002-modular-architecture.md), [handoff anterior](2026-11-27-consolidation-t0-t1.md)

## Validación del handoff

Primera validación entre sesiones independientes. El usuario la dio por **superada**.

- **Arranque:** solo con `AGENTS.md` y la entrada anterior, sin la memoria del asistente. No hubo preguntas repetidas.
- **Consultado fuera de esos dos archivos:**
  - `IMPLEMENTATION_PLAN.md`, para los criterios de T2; la entrada lo enlaza a propósito;
  - `PRD.md` y los ADR 0001 y 0002, para el objetivo y las decisiones vigentes;
  - `ARCHITECTURE.md` §2 y §3, para la estructura y la tabla de compatibilidad.

  El usuario confirmó que consultarlos es lo esperado: el handoff referencia la documentación, no la duplica.
- **Ambigüedades detectadas y cómo se resolvieron:**
  1. En qué commit van los tests de T2, si el commit 1 es solo de renombres. **Decisión:** se escriben y corren primero, y se commitean en el commit 2.
  2. Si el instalador falla con rutas con espacios, ¿se corrige en T2? **Decisión:** se documenta y se pide autorización. Resultó que no había problema.
  3. La entrada anterior decía que `develop` estaba en `1912c0b`, pero estaba en `eacb0dc`. Es el commit del propio handoff, así que es aceptable.

## Qué se hizo

1. **Tests primero:** `tests/test_links.py`, `tests/test_layout.py` y `tests/test_install_smoke.py`. Se corrieron antes de mover nada (rojo registrado en «Estado verificado»).
2. **Línea base del instalador:** se corrió `instalar.sh` en una ruta con espacios en tres variantes (normal, `--sin-api` y `python-fastapi`). Las tres terminaron en 0, así que no había un problema previo con espacios.
3. **Renombres:** 35 archivos movidos con `git mv`, según el mapa del plan, en un commit propio (`f3e854a`).
4. **Rutas y enlaces:**
   - se actualizaron `core/`, `adapters/`, `tools/`, `stacks/`, `check.sh`, `tests/test_check_sh.py` y `tools/tests/test_check_changelog.py`;
   - los `name:` de las skills pasan a `new-spec`, `new-adr` y `close-session`;
   - `check-contract.sh` usa por defecto `docs/contract/openapi.json`.
5. **`install.sh`** cambia solo en las rutas. Copia `core/` y los tres adaptadores, `tools/check-changelog.sh` a `.github/scripts/` (como antes) y, con API, el resto de `tools/` a `<destino>/tools/`.
6. **Documentación:**
   - `README.md` con la estructura nueva y la tabla de compatibilidad de ARCHITECTURE §3;
   - `AGENTS.md` sin la nota de transición;
   - entrada en el CHANGELOG;
   - criterios marcados en el plan.

## Estado verificado

| Componente | Estado | Evidencia |
|---|---|---|
| Base de la rama antes del merge | ✅ | `git merge-base develop feature/t2-structure` = `eacb0dc` = `develop`; 0 commits de `develop` fuera de la rama |
| Rojo de los tests nuevos | ✅ | Antes de mover: `tests` con 11 tests y 4 FAIL (`test_existen_los_modulos`, `test_no_quedan_las_rutas_del_borrador`, `test_instala_en_ruta_con_espacios` con 127 porque no había `install.sh`, y `test_enlaces_relativos…`) |
| Verde de los tests | ✅ | En la rama y otra vez en `develop` después del merge: `tests`, 11 OK; `tools/tests`, 18 OK |
| `./check.sh` | ✅ | `Resultado: APROBADO (opcionales no ejecutados: shellcheck)`, exit 0, en la rama y en `develop` después del merge. Ningún obligatorio en NO EJECUTADO |
| shellcheck | ⚠️ | NO EJECUTADO: no está instalado (opcional) |
| Commit 1, solo renombres | ✅ | `git show -M100% --stat f3e854a`: `35 files changed, 0 insertions(+), 0 deletions(-)`, todos R100 |
| Historial conservado | ✅ | `git log --follow core/AGENTS.md`: `20e5e65`, `f3e854a`, `85c851f`, `112f4ac`. De los 35 archivos movidos, 32 llegan a los commits originales y 3 a `2861bc7` (se crearon en T1). `112f4ac`…`c0d0644` son ancestros de `develop` |
| El instalador instala lo mismo | ✅ | Se instaló con `instalar.sh` de `eacb0dc` (en un worktree temporal) y con `install.sh` de `20e5e65`. Árboles iguales con el mapa de renombres: normal 34/34, `--sin-api` 27/27 y con stack 39/39 archivos, sin `__pycache__`. Contenido: tras aplicar las mismas sustituciones de rutas, 0 diferencias, salvo la ruta del script en `test_check_changelog.py`, que también es una ruta. `.gitignore` idéntico |
| `grep` de rutas viejas | ✅ | 0 coincidencias con las exclusiones aprobadas. Sin ellas quedan 30, todas en documentos de diseño y en `test_layout.py` |
| Datos privados en lo commiteado | ✅ | Líneas agregadas del commit 2: 0 correos (salvo `example.invalid`), 0 rutas personales, 0 URL con credenciales y 0 nombres de proyectos o clientes. Nada de `docs/research/` en el índice |
| Identidad de los commits | ✅ | Autor y committer: la identidad personal, desde `.git/config` (mismo dominio que T0 y T1) |
| `main` | ✅ | Sin cambios: `c0d0644`. Sin push |
| CI en GitHub | ❌ NO EJECUTADO | No hay remoto, por decisión del usuario |

## Decisiones

- `install.sh` conserva el resultado instalado. `check-changelog.sh` sigue en `.github/scripts/` (lo usan los CI de los stacks), y `tools/` se instala sin él para no duplicarlo. La carpeta `.blueprint/tools/` llega en T3.
- `test_links` tiene una excepción explícita, con su motivo: `core/docs/README.md → ../README.md` apunta al README del proyecto destino, que el blueprint no instala. Ya estaba roto antes de T2.
- La sección «Pilotos» del `README.md`, su título y los nombres de proyectos reales quedan para T6. El nombre `.plantilla-stack/` y las marcas `{{PROYECTO}}` y `<!-- si:api -->` quedan para T3.

## Excepciones aprobadas

- **`grep` de rutas viejas:** también se excluyen `docs/IMPLEMENTATION_PLAN.md`, `docs/ARCHITECTURE.md` §8, `docs/adr/` y `tests/test_layout.py`, porque describen el estado anterior a propósito. Queda anotado en el plan.
- **`test_links`:** la excepción del README del proyecto destino es temporal. Pasa a ser deuda de T3, con su criterio para quitarla.

## Incidencias y deuda técnica (pasan a T3)

Ya estaban antes de T2; T2 no las corrige. Los criterios para cerrarlas están en el [plan, T3, «Deuda de T2»](../IMPLEMENTATION_PLAN.md#t3-instalador--clase-l-spec-docsspecs0001-installermd):

1. **Enlace al README del destino:** `core/docs/README.md → ../README.md` apunta a un archivo que el blueprint no instala. Hoy pasa por la excepción `TEMPLATE_LINKS` de `test_links`. Se cierra cuando la excepción se quita y el test pasa sin ella.
2. **Artefactos temporales:** el instalador copia los `__pycache__/` y `.pyc` que haya en el blueprint. Se cierra con una prueba que los pone en el blueprint y no los encuentra en el destino.
3. **`check-changelog.sh` en proyectos instalados:** el test lo busca en `tools/`, pero el script se instala en `.github/scripts/`, así que el test falla dentro del destino. Se cierra cuando los tests de las herramientas pasan dentro de un destino instalado.
4. **Marcas y rutas heredadas:** `{{PROYECTO}}`, `{{DESCRIPCION}}`, `{{FECHA}}`, `<!-- si:api -->`, `.plantilla-stack/` y `.github/scripts/`. Se cierra con un `grep` que da 0 en `core adapters stacks install.sh` y en un destino instalado.

Las referencias privadas (sección «Pilotos» y título del `README.md`) siguen en **T6**.

## Lo que sigue

1. **Usuario:**
   - aprobar el commit de este handoff;
   - aprobar el arranque de T3.
2. **T3: instalador, clase L.** Antes de programar hace falta la spec `docs/specs/0001-installer.md` en estado **Aprobada** (DoR). Los criterios son los del plan, incluida la «Deuda de T2».

## Para no repetir

- Un criterio de búsqueda tiene que excluir los documentos que describen el estado anterior, o se encuentra a sí mismo. Revísalo al escribirlo.
- `git log --follow` no funciona sobre renombres sin commitear. Para verificarlo antes, usa `git commit-tree` sobre `git write-tree`: crea un commit sin rama que no toca nada.
- Al filtrar la salida de `grep -r .`, las rutas salen sin `./`. Un `grep -v "^\./…"` no excluye nada.
