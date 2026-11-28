# 2026-11-27 · T5: contenido del core

- **Repo:** ai-development-blueprint (local, sin remoto)
- **Rama:** `feature/t5-core-content`, desde `develop` (`74ce8a4`, el cierre de T4). Mergeada a `develop` con `--no-ff`, con la autorización del usuario para cerrar el MVP sin aprobaciones intermedias; el hash está en el handoff de la v0.1.0. Sin push. `main` sin cambios.
- **Tarea y clase:** T5, **M**. Sin spec: su DoR son los criterios del [plan, T5](../IMPLEMENTATION_PLAN.md#t5-contenido-del-core--clase-m).
- **Antes:** cierre de T4. Merge `--no-ff` `5515834`, `./check.sh` APROBADO sobre `develop` y pendientes sin validar registrados en el plan y en el [handoff de T4](2026-11-27-t4-quality-gates.md) (`74ce8a4`).

## Qué se hizo

1. **Pruebas primero** (`c247f43`): `tests/test_core_content.py`, con ajustes en `test_install.py` y `test_layout.py`. Resultado: 18 RED, 102 GREEN y 0 ERROR. Un caso de caracterización: el `AGENTS.md` instalado ya tenía menos de 150 líneas.
2. **Plantillas del core**, reutilizando antes de crear:
   - `docs/prd.md` nuevo, de una página (39 líneas), enlazado desde el índice de `docs/` y desde `AGENTS.md`;
   - la spec suma «Plan y tareas»;
   - el PR suma «Clase» y «Test en rojo»;
   - la sesión (handoff) suma «Tarea y clase»;
   - el CHANGELOG ya no impone CalVer: el esquema lo anota el proyecto.
3. **DoR y DoD:** `CONTRIBUTING.md` del core es la única fuente en el proyecto instalado, con la tabla por clase del ADR 0001 del blueprint. Suma los PRs encadenados y qué hacer si la rama de producción no se puede proteger. `AGENTS.md` y el ADR 0001 instalado solo la enlazan. La «Definición de terminado» de `AGENTS.md`, que duplicaba la de CONTRIBUTING, quedó en dos líneas.
4. **Adaptadores** (ARCHITECTURE §3, con fuentes oficiales consultadas el 2026-11-27):
   - **Cursor**, nativo: «Cursor supports AGENTS.md in the project root and subdirectories» (cursor.com/docs/context/rules). Se quitó `adapters/cursor/`. `--adapters cursor` se acepta y, como `codex`, no copia nada. El adaptador por defecto pasa a `claude,copilot`;
   - **Copilot**, nativo parcial: según la matriz de docs.github.com, leen `AGENTS.md` el agente en la nube, el chat de VS Code y la CLI. El chat en GitHub.com, JetBrains, Visual Studio y Xcode, y la revisión de código en los IDE, solo leen `.github/copilot-instructions.md`. El adaptador se conserva *sin validar*. La propia documentación de GitHub se contradice en una página sobre el chat en GitHub.com; manda la matriz.

## Estado verificado

| Control | Estado | Evidencia |
|---|---|---|
| `./check.sh` | ✅ APROBADO | `tools/tests` 54 y `tests` 120, sintaxis, secretos |
| Criterios 1-6 de T5 | ✅ APROBADO | `test_core_content.py` (10 casos) y `test_install.py` (adaptadores, `AGENTS.md` con menos de 150 líneas) |
| Instalación manual | ✅ APROBADO | `--adapters claude,cursor,copilot`: `AGENTS.md` de 73 líneas, sin `.cursor/`, con el aviso «cursor: lee AGENTS.md de forma nativa», y el PR con «Clase» y «Test en rojo» |
| ShellCheck (warning o mayor) | ✅ APROBADO | Imagen fijada de T4, sobre los 7 scripts (cambió `install.sh`) |
| Cursor y Copilot en un proyecto real | ❌ NO EJECUTADO | Que la documentación diga *nativo* no es *validado*. Queda en el ROADMAP v0.2.0 |
| GitHub Actions, actionlint, otras plataformas de Gitleaks, acciones por SHA | ❌ NO EJECUTADO | Pendientes de T4; siguen sin validar |
| Push | ❌ NO EJECUTADO | Sin remoto; la publicación espera la aprobación final del usuario |

## Decisiones

- **T5 sin spec:** es clase M y el plan no la pide. Los criterios quedaron en el plan, sin crear un documento aparte.
- **Una sola fuente para la DoR y la DoD:** en el proyecto instalado, `CONTRIBUTING.md`; en el blueprint, su ADR 0001. Ninguna otra plantilla copia la tabla.
- **El ADR 0002 no se reescribe:** ya preveía quitar el adaptador cuando se confirmara el soporte nativo.

## Lo que sigue

1. **T6: neutralizar y generalizar** (clase M), que incluye las referencias privadas de los README.
2. **T7:** preparar la versión v0.1.0.

## Para no repetir

- Antes de quitar un adaptador «nativo», revisa **cada superficie** del proveedor en su matriz oficial: el soporte de Copilot depende de la superficie, y una sola frase de una página no basta.
