# 2026-12-01 · Repo público y CI del propio repo (spec 0003)

- **Repo:** `tomatl-dev/ai-development-blueprint`, **público** desde hoy por decisión del usuario.
- **Ramas y PRs:**
  - PR #1 `feature/prepare-publication` → `main`, mergeado: `LICENSE` (MIT) y `AGENTS.md` sin «privado y local».
  - PR #2 `feature/sync-public-docs` → `develop` (abierto): CHANGELOG, PRD y ROADMAP alineados con el repo público. Se abrió hacia `main` y se cambió a `develop` al crearla.
  - PR #3 `feature/repo-ci` → `develop` (abierto): spec 0003. Sale de `feature/sync-public-docs` para no chocar en el CHANGELOG; trae su commit hasta que se mergee el #2.
  - PR #4 `test/changelog-rojo` → `feature/repo-ci`: prueba de CA9, **cerrado sin mergear**.
- **Tarea y clase:** spec [0003](../specs/0003-repo-ci.md), **L** (gates y lo que se instala). Primera tarea de v0.2.0.
- **Antes:** liberación local de v0.1.0 ([handoff](2026-11-27-release-0.1.0.md)). En GitHub había un solo commit (`71c3022`) y el tag `v0.1.0`.

## Objetivo

Dejar el repo listo para ser público y que se aplique a sí mismo, en GitHub, los gates que distribuye.

## Qué se hizo

1. **Revisión previa a publicar:** 0 referencias privadas en el árbol, Gitleaks APROBADO e historial de un solo commit (el historial local con los nombres del piloto no se subió). El correo del autor del commit sí queda visible; quitarlo exige reescribir historial y el usuario no lo pidió.
2. **PR #1 y #2:** licencia y documentos alineados con el repo público.
3. **`develop` creada en GitHub** desde `main` (P1 de la spec).
4. **Spec 0003** escrita, aprobada por el usuario con P1-P3 e implementada:
   - pruebas en rojo: `tests/test_repo_ci.py`, 9 pruebas con 13 fallas y 1 error; una de caracterización en verde (sin `CHECK_STRICT`, los linters siguen opcionales);
   - `check.sh` con `CHECK_STRICT`, ShellCheck `-S warning` (prueba vista en rojo) y actionlint sobre `.github/workflows/`;
   - `.github/workflows/ci.yml` con los jobs `check` y `changelog`;
   - acciones por SHA en el CI del repo, `quality-gates.yml` y los CI de los stacks;
   - commit `7d94ce6`.

## Estado verificado

| Control | Estado | Evidencia |
|---|---|---|
| `./check.sh` local | ✅ APROBADO | `tools/tests` 54 y `tests` 136, sintaxis, secretos. ShellCheck y actionlint: NO EJECUTADO, opcionales |
| `CHECK_STRICT=1 ./check.sh` local | ✅ APROBADO | Además, ShellCheck 0.11.0 (entorno aislado en /tmp) y actionlint 1.7.12 (`.blueprint/bin/`, checksum verificado) sobre 4 workflows |
| CI en GitHub, PR #3 (CA9, verde) | ✅ APROBADO | [check 3.10](https://github.com/tomatl-dev/ai-development-blueprint/actions/runs/46792812404/job/143159260129) (Python 3.10.22), [check 3.x](https://github.com/tomatl-dev/ai-development-blueprint/actions/runs/46792812404/job/143159260151) (Python 3.15.2), [changelog](https://github.com/tomatl-dev/ai-development-blueprint/actions/runs/46792812404/job/143159259723). Los seis controles de `check.sh` en APROBADO **obligatorio** |
| CI en GitHub, PR #4 (CA9, rojo a propósito) | ✅ APROBADO (falló como debía) | [changelog: FALLÓ](https://github.com/tomatl-dev/ai-development-blueprint/actions/runs/46792821714/job/143159293727), «Cambió código pero CHANGELOG.md no agrega ninguna línea» |
| CA1-CA8 | ✅ APROBADO | `tests/test_repo_ci.py` (10 casos) en local y en CI |
| actionlint | ✅ APROBADO | Era NO EJECUTADO en v0.1.0; ahora obligatorio en CI |
| Acciones por SHA | ✅ APROBADO | Riesgo R4 de la spec 0002 cerrado; SHA en la spec 0003 §10 |
| Protección de `main` | ❌ NO EJECUTADO | La activa el usuario (P4) |
| Gitleaks fuera de Linux x86-64 | ❌ NO EJECUTADO | Sigue en el ROADMAP v0.2.0 |

## Decisiones

- P1: `develop` en GitHub; los PR van a `develop` y `develop` pasa a `main` con aprobación del usuario.
- P2: SHA también en lo que se instala.
- P3: modo estricto solo en CI.

## Lo que sigue

1. **Usuario:**
   - mergear el PR #2 y después el #3 a `develop`, y `develop` a `main` cuando quiera;
   - activar la protección de `main` (y de `develop`) exigiendo `check (Python 3.10)`, `check (Python 3.x)` y `changelog`;
   - borrar la rama `test/changelog-rojo` si ya no la quiere.
2. **Siguiente sesión:** v0.2.0: hooks de Claude Code, lista de madurez, revisión de términos privados como herramienta y validar la metodología en un proyecto activo.

## Para no repetir

- Las pruebas que corren `check.sh` deben quitar del entorno las variables que cambian su modo (`CHECK_STRICT`); si no, pasan en local y fallan en CI.
- En este entorno, `rm` pasa por un wrapper que deja de funcionar cuando una prueba filtra el PATH (`test_instala_sin_python_en_path`). No es un defecto del repo: sin ese wrapper la prueba pasa.
