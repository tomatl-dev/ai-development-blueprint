# 2026-11-27 · Consolidación v0.1.0: diseño (T0) y fundamentos (T1)

- **Repo:** ai-development-blueprint (local, sin remoto)
- **Ramas:** `develop` (T0 y merge de T1); `feature/t1-foundations` (T1). Respaldo: `backup/t0-t1-identidad-corporativa` (ver «Para no repetir»).
- **Commits:** `b17f888` docs: diseño de la v0.1.0 · `2861bc7` feat: fundamentos del blueprint · `1912c0b` merge `--no-ff` a `develop`.
- **Docs:** [PRD](../PRD.md), [ARCHITECTURE](../ARCHITECTURE.md), [ROADMAP](../ROADMAP.md), [IMPLEMENTATION_PLAN](../IMPLEMENTATION_PLAN.md), [ADR 0001](../adr/0001-adopt-own-methodology.md), [ADR 0002](../adr/0002-modular-architecture.md)

## Objetivo

Consolidar el borrador como un framework reutilizable. En esta sesión: diseñarlo (T0), aprobarlo con ajustes y ejecutar solo la primera tarea (T1, los fundamentos del propio repo).

## Qué se hizo

- **T0:** propuesta de los seis documentos. El usuario la aprobó con ajustes, que ya están incorporados: compatibilidad con cuatro agentes y Codex nativo, instalador con `--help` y `--dry-run` que nunca sobrescribe, Gitleaks en el MVP, estados honestos, omisiones con motivo y revisión humana, DoR y DoD por clase, y versionado libre en los proyectos destino. ADR 0001 y 0002 en **Aceptada**.
- **T1:** se crearon `AGENTS.md`, `CLAUDE.md`, `CHANGELOG.md` y `check.sh`.
  - Pruebas de `check.sh`, escritas antes (rojo: 6 errores, porque `check.sh` no existía).
  - Pruebas de caracterización de `check-changelog.sh` y `check-contract.sh`.
  - `.gitignore` excluye `/docs/research/`.

## Estado verificado

Estado final, después del merge (`develop` en `1912c0b`, árbol limpio):

| Componente | Estado | Evidencia |
|---|---|---|
| Tests de herramientas | ✅ | `herramientas/tests`: 18 tests OK (8 previos + 10 nuevos) |
| Tests del repo | ✅ | `tests`: 6 tests OK; antes del código, 6 errores (rojo registrado) |
| `./check.sh` | ✅ | `Resultado: APROBADO (opcionales no ejecutados: shellcheck)`, exit 0 |
| shellcheck | ⚠️ | NO EJECUTADO: no está instalado (opcional) |
| `docs/research/` fuera de git | ✅ | `git check-ignore -v` → `.gitignore:3:/docs/research/`; 0 archivos de esa carpeta en el historial |
| Datos privados en lo commiteado | ✅ | Búsqueda de términos privados en `git diff c0d0644 develop`: 0 coincidencias |
| Identidad de los commits nuevos | ✅ | Autor y committer = identidad personal (configurada solo en `.git/config` del repo) |
| 4 commits originales y `main` | ✅ | `112f4ac`…`c0d0644` intactos; `main` sigue en `c0d0644` |
| Handoff real entre sesiones | ⚠️ | Pendiente: lo valida la próxima sesión |
| CI en GitHub | ❌ NO EJECUTADO | No hay remoto, por decisión del usuario |

## Decisiones

- El orden de tareas se reorganizó: los fundamentos del repo van primero (T1) y la estructura después (T2). Ver el plan, §4.
- `check.sh`: los controles opcionales nunca bloquean; un obligatorio NO EJECUTADO sí bloquea.
- Las pruebas de caracterización fijan el comportamiento **actual**, incluido el `exit 0` sin commit base. Los casos `T4_` se invierten primero en T4.

## Lo que sigue

1. **Usuario:**
   - Abrir una **sesión nueva** para validar Context Engineering y el handoff.
   - Autorizar el inicio de T2 en esa sesión.
   - Decidir cuándo borrar la rama `backup/t0-t1-identidad-corporativa` (`git branch -D …`). Conserva commits con el correo corporativo.
   - Opcional: el `~/.gitconfig` global sigue con el correo corporativo; este repo usa su propia identidad en `.git/config`.
2. **Próxima sesión, al arrancar:** leer solo `AGENTS.md` y esta entrada, sin la memoria del asistente como fuente. Su entrada debe registrar:
   - si pudo arrancar sin preguntas repetidas;
   - qué tuvo que buscar fuera de estos dos archivos;
   - qué faltó aquí.
3. **T2:** estructura modular y nombres en inglés. Sus criterios, el mapa de renombres y lo que queda fuera están en [IMPLEMENTATION_PLAN §4, T2](../IMPLEMENTATION_PLAN.md#t2-estructura-modular-y-nombres-en-inglés--clase-m). Empieza por los tests (`test_links`, `test_layout`, `test_install_smoke`) y registra su rojo.

## Para no repetir

- Las referencias al nombre anterior están solo fuera del repo: en la memoria de otro proyecto, en la bitácora de otro repo y en la auditoría privada. No se tocan desde aquí.
- **Revisar la identidad de git antes del primer commit en un repo** (`git config user.email` y su origen con `--show-origin`). Los primeros commits de T0 y T1 salieron con el correo corporativo del `~/.gitconfig` global. Con autorización del usuario, se rehicieron con la misma estructura y el mismo árbol (`git diff` vacío contra los anteriores). Los originales quedan en la rama de respaldo.
