---
name: close-session
description: Escribe la entrada de la bitácora de sesiones del proyecto (docs/sessions/) al cerrar una sesión de trabajo. Usar cuando el usuario diga "cierra la sesión", "genera el handoff", "deja el handoff", "anota dónde nos quedamos", o al terminar una entrega grande.
---

# Cerrar la sesión

Sigue `docs/sessions/README.md`. Resumen:

1. **Junta los hechos, no los recuerdes.** En cada repo tocado:
   - `git log --oneline` de la sesión, `git status --short` (¿quedó algo sin commitear?) y `git branch --show-current`.
   - PRs abiertos y su CI: `gh pr list` y `gh pr checks <n>` (corre `gh` dentro del repo).
   - El resultado de la última corrida de tests que hiciste en la sesión. Si no corriste tests, dilo; no inventes un número.
2. **Escribe** `docs/sessions/AAAA-MM-DD-tema-corto.md` (fecha de hoy) con `docs/sessions/template.md`:
   - **Estado verificado** con evidencia real: `✅` solo si lo probaste; lo demás, `⚠️` o `❌`.
   - **Lo que sigue:** primero lo que solo puede hacer el usuario (aprobar, mergear, desplegar, configurar secretos), después el siguiente paso propuesto.
   - **Para no repetir:** tropiezos de la sesión. Si valen para siempre, agrégalos también a `docs/operations/runbook.md` («No repetir»).
   - Enlaza los PRs, specs y ADR; no copies diffs.
   - **Nunca** escribas secretos, tokens, contraseñas ni datos de clientes.
3. Si alguna regla o comando cambió en la sesión, revisa que `AGENTS.md` lo diga.
4. Commitea la entrada en la rama de trabajo actual (`docs: bitácora de la sesión AAAA-MM-DD`), **sin push ni merge** salvo que el usuario lo pida.
5. Muéstrale al usuario la sección «Lo que sigue».
