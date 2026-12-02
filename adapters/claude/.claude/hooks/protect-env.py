#!/usr/bin/env python3
"""Hook PreToolUse de Claude Code: no leer, editar ni usar archivos .env (AI Development Blueprint).

Hace cumplir la regla de AGENTS.md «Nunca leas, muestres ni commitees secretos».
Protege `.env` y `.env.*`, salvo `.env.example`: el mismo criterio que el .gitignore.

Códigos: 0 deja pasar; 2 bloquea y Claude Code muestra stderr como motivo.
Una entrada ilegible también bloquea: un hook de seguridad no deja pasar lo que no entiende.
Solo biblioteca estándar.
"""

import fnmatch
import json
import re
import sys

ALLOWED = {".env.example"}
PATH_KEYS = ("file_path", "path", "notebook_path")
# Un nombre .env o .env.algo como palabra suelta de un comando: no forma parte de
# otra palabra (dotenv, .venv) ni sigue con letras (.envrc).
BASH_NAME = re.compile(r"(?<![\w.-])((?:[\w.~-]*/)*\.env(?:\.[\w.-]+)?)(?![\w-])")
SAMPLES = (".env", ".env.local", ".env.production")


def protected(path: str) -> bool:
    name = path.replace("\\", "/").rstrip("/").rsplit("/", 1)[-1].strip("'\"")
    return (name == ".env" or name.startswith(".env.")) and name not in ALLOWED


def offending(tool: str, data: dict) -> list:
    found = [str(data[k]) for k in PATH_KEYS if isinstance(data.get(k), str) and protected(data[k])]
    glob = data.get("glob")
    if tool == "Grep" and isinstance(glob, str) and any(fnmatch.fnmatch(s, glob) for s in SAMPLES):
        found.append(glob)
    command = data.get("command")
    if tool == "Bash" and isinstance(command, str):
        found += [m for m in BASH_NAME.findall(command) if protected(m)]
    return found


def block(reason: str) -> None:
    print(
        f"Bloqueado por el hook del blueprint (.claude/hooks/protect-env.py): {reason}. "
        "Regla de AGENTS.md: nunca leas, muestres ni commitees secretos (.env y similares). "
        "Si necesitas una variable, pide al usuario su nombre o usa .env.example.",
        file=sys.stderr,
    )
    sys.exit(2)


def main() -> None:
    try:
        event = json.load(sys.stdin)
        tool = event.get("tool_name", "")
        data = event.get("tool_input") or {}
        if not isinstance(data, dict):
            raise ValueError("tool_input no es un objeto")
    except (ValueError, AttributeError):
        block("no se pudo leer la entrada del hook, así que no se deja pasar la acción")
        return
    names = offending(tool, data)
    if names:
        shown = ", ".join(sorted({n.rsplit("/", 1)[-1] for n in names}))
        block(f"{tool} sobre {shown} puede exponer secretos")


if __name__ == "__main__":
    main()
