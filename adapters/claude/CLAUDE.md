@AGENTS.md

## Solo para Claude Code

- La memoria de Claude guarda lo que no está en el repo (contexto del usuario, trabajo en curso). Las reglas y decisiones van en `AGENTS.md`, `docs/` o un ADR, no solo en la memoria.
- Si la memoria contradice a `AGENTS.md`, gana `AGENTS.md`; corrige la memoria.
- Skills del proyecto en `.claude/skills/`: `new-spec`, `new-adr`, `close-session`.
- Hooks en `.claude/settings.json`: `protect-env.py` bloquea `.env` y `.env.*` (salvo `.env.example`); `lint-on-edit.py` corre el linter de `.blueprint/lint-on-edit` al editar. Si un hook te bloquea, no lo rodees: avisa al usuario.
