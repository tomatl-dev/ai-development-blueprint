# Roadmap

- **Estado:** Aprobado (2026-11-27)

Cada versión termina con evidencia verificable. Ningún módulo nuevo entra sin un caso real. La v0.1.0 se detalla en [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md).

## v0.1.0: consolidación (MVP)

**Objetivo:** un framework modular, instalable y sin datos privados, que se aplica a sí mismo desde la primera tarea.

- **Fundamentos del propio repo** (primero): `AGENTS.md`, `CLAUDE.md`, `CHANGELOG.md`, `./check.sh` con estados honestos y la bitácora de sesiones.
- **Estructura** `core/`, `adapters/`, `tools/`, `quality-gates/`, `stacks/` y `install.sh`, con nombres en inglés.
- **Compatibilidad** documentada con Claude Code, Codex (nativo, sin adaptador), Cursor y Copilot, con su nivel de validación.
- **Instalador:** `--help`, `--dry-run`, validación, conflictos, resumen, revisión de configuraciones existentes y sin sobrescribir nunca. Lo cubren pruebas de idempotencia, de proyectos existentes y de rutas con espacios.
- **Quality gates:** secretos con Gitleaks, CHANGELOG y contrato. Diferencian obligatorios de opcionales y solo permiten omitir con motivo y revisión humana.
- **Core:** PRD, spec con plan y tareas, DoR y DoD por clase de cambio, y versionado libre en los proyectos destino.
- **Contenido distribuible** sin referencias privadas.
- **SDD y TDD aplicados** en las tareas grandes (specs 0001 y 0002) y al menos un handoff real entre sesiones.

**Queda fuera:** hooks, métricas, la lista de madurez, stacks nuevos, actualizar proyectos instalados, la traducción y la publicación.

## v0.2.0: guardas del agente y autoauditoría

**Publicada el 2026-12-01.** Las dos líneas sin tachar pasan a v0.3.0.

- ~~Hooks por adaptador, empezando por Claude Code~~: [spec 0004](specs/0004-claude-hooks.md), `.env` protegido y lint al editar, con su equivalente para las IAs sin hooks.
- Instalar los hooks también en el propio repo del blueprint (hoy bloquearían las búsquedas de `.env` de sus pruebas y herramientas).
- ~~Lista de madurez con la escala 0-5~~: `tools/maturity.py`, con las 8 categorías de la lista rápida del README. Las 18 categorías de la auditoría de origen son privadas y no se copian; si alguna hace falta, se agrega con su propia redacción.
- ~~Revisión de términos privados como herramienta~~: `tools/check-private-terms.py`, con la lista fuera del repo, gancho de pre-commit opcional y control en `check.sh`. Instalarla en los proyectos queda para cuando haya un caso real.
- Validación real de Codex, Cursor y Copilot en un proyecto instalado.
- ~~**Acciones de GitHub fijadas por SHA**~~ en `quality-gates.yml` y en los CI de los stacks. Hecho en la [spec 0003](specs/0003-repo-ci.md), junto con el CI del propio repo (workflow validado en GitHub y actionlint obligatorio en CI).
- ~~Dependabot para mantener al día los SHA de las acciones~~: `.github/dependabot.yml`, semanal hacia `develop`.
- ~~**Gitleaks en otras plataformas**~~: checksums de Linux arm64, macOS arm64 y macOS x86-64 en `gitleaks.env`, validados en runners reales del CI (salvo macOS x86-64, sin runner).

## v0.3.0: actualizar proyectos instalados

**Publicada el 2026-12-02.**

- ~~`install.sh --diff`~~: [spec 0005](specs/0005-install-diff.md), con la tabla de nombres anteriores `install-aliases.tsv`. Sale de actualizar un proyecto real, que también dejó: el instalador normal sin duplicados, las skills adaptadas a los nombres de cada proyecto y `maturity.py` con la estructura en español.
- ~~`actions/checkout` al día~~: v7.0.1 desde v0.2.1.

## v0.4.0: métricas y `--update`

- `install.sh --update`: aplicar los «Actualizables» con respaldo, cuando `--diff` se haya usado en más proyectos.
- Métricas leídas de la API de GitHub: % de PRs con spec, CI en verde a la primera y tiempo PR → `main`.
- **Pendiente de v0.2.0:** validación real de Codex, Cursor y Copilot en un proyecto instalado, y los hooks en el propio repo del blueprint.
- Evaluar el formato de *delta* de OpenSpec solo si las specs crecen.

## v1.0.0: validado

1. La metodología completa al menos un ciclo real en un proyecto activo: spec → test en rojo → PR → producción → bitácora. Ese trabajo se hace en ese proyecto, fuera de este repo.
2. Un segundo proyecto activo completa al menos una función con el flujo entero y sus lecciones vuelven al blueprint.
3. Cada componente de `core/` queda *validado* o se quita.
4. ~~Publicación~~: el repo es público desde el 2026-12-01, con licencia MIT (`LICENSE`).

## Ideas sin compromiso

Solo con un caso real: stacks nuevos (Go, Django, Next.js), un adaptador para Gemini y CI distintos de GitHub Actions.
