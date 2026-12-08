#!/usr/bin/env python3
"""Hook PostToolUse de Claude Code: corre el linter sobre el archivo recién editado (AI Development Blueprint).

Configuración por proyecto en `.blueprint/lint-on-edit`, una regla por línea:
    <patrón> <comando con {file}>
Las líneas vacías o que empiezan con # se ignoran. Aplica la primera regla cuyo patrón
coincide con el nombre del archivo o con su ruta relativa. El comando corre sin shell,
en la raíz del proyecto.

Códigos: 0 sin nada que decir (pasó, o no hay regla); 2 el linter encontró errores y
Claude Code se los muestra al agente; 1 el linter no se pudo ejecutar (aviso, NO EJECUTADO).
Solo biblioteca estándar.
"""

import fnmatch
import json
import os
import shlex
import subprocess
import sys
from pathlib import Path

CONFIG = Path(".blueprint/lint-on-edit")
TIMEOUT = 120
TAIL = 40


def rules(project: Path):
    config = project / CONFIG
    if not config.is_file():
        return []
    found = []
    for line in config.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        pattern, _, command = line.partition(" ")
        if command.strip():
            found.append((pattern, command.strip()))
    return found


def first_rule(project: Path, name: str, relative: str):
    """La primera regla cuyo patrón coincide con el nombre o con la ruta relativa, o None."""
    for pattern, command in rules(project):
        if fnmatch.fnmatch(name, pattern) or fnmatch.fnmatch(relative, pattern):
            return pattern, command
    return None


def main() -> int:
    try:
        event = json.load(sys.stdin)
        file_path = (event.get("tool_input") or {}).get("file_path")
    except (ValueError, AttributeError):
        return 0
    if not isinstance(file_path, str) or not file_path:
        return 0
    project = Path(os.environ.get("CLAUDE_PROJECT_DIR") or event.get("cwd") or ".").resolve()
    target = (project / file_path).resolve()
    try:
        relative = target.relative_to(project).as_posix()
    except ValueError:
        return 0  # fuera del proyecto
    rule = first_rule(project, target.name, relative)
    if rule is None:
        return 0
    pattern, command = rule
    try:
        args = [part.replace("{file}", relative) for part in shlex.split(command)]
        result = subprocess.run(args, cwd=project, capture_output=True, text=True, timeout=TIMEOUT)
    except (OSError, ValueError, subprocess.TimeoutExpired) as error:
        print(f"lint-on-edit: NO EJECUTADO para {relative} ({type(error).__name__}). "
              f"Revisa la regla «{pattern}» de {CONFIG}.", file=sys.stderr)
        return 1
    if result.returncode == 0:
        return 0
    output = (result.stdout + result.stderr).strip().splitlines()[-TAIL:]
    print(f"lint-on-edit: FALLÓ en {relative} (regla «{pattern}»). Corrige antes de seguir:", file=sys.stderr)
    print("\n".join(output), file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
