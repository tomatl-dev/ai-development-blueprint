#!/usr/bin/env python3
"""Revisión de términos privados (AI Development Blueprint, ROADMAP v0.2.0).

Uso: python3 check-private-terms.py [--staged] [--terms ARCHIVO]

Busca en los archivos versionados (o, con --staged, en lo preparado para el commit) los
términos de una lista privada: nombres de clientes, proyectos o personas que no deben
llegar a un repo público. La lista vive FUERA del repo:
    --terms ARCHIVO, o $BLUEPRINT_PRIVATE_TERMS, o
    ${XDG_CONFIG_HOME:-~/.config}/blueprint/private-terms.txt
Un término por línea, sin distinguir mayúsculas; las líneas vacías o con # se ignoran.

Nunca imprime el término ni la línea donde aparece, solo el archivo, la línea y el
número del término en la lista, para no filtrarlos en un log.

Estados (spec 0002 §3): APROBADO 0 · FALLÓ 1 · uso incorrecto 2 · NO EJECUTADO 3.
Solo biblioteca estándar.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path


def result(state: str, code: int, lines=()) -> int:
    for line in lines:
        print(line)
    print(f"Resultado: {state}")
    return code


def default_list() -> Path | None:
    env = os.environ.get("BLUEPRINT_PRIVATE_TERMS")
    if env:
        return Path(env).expanduser()
    base = os.environ.get("XDG_CONFIG_HOME") or (Path.home() / ".config")
    return Path(base) / "blueprint" / "private-terms.txt"


def load_terms(path: Path) -> list[str]:
    terms = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            terms.append(line.lower())
    return terms


def git(*args: str, binary: bool = False):
    out = subprocess.run(["git", *args], capture_output=True, text=not binary)
    if out.returncode != 0:
        raise RuntimeError(f"git {' '.join(args[:2])} falló")
    return out.stdout


def candidates(staged: bool) -> list[str]:
    if staged:
        names = git("diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z")
    else:
        names = git("ls-files", "-z")
    return [n for n in names.split("\0") if n]


def content(name: str, staged: bool) -> bytes | None:
    if staged:
        return git("show", f":{name}", binary=True)
    path = Path(name)
    return path.read_bytes() if path.is_file() and not path.is_symlink() else None


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Revisión de términos privados con una lista fuera del repo.")
    parser.add_argument("--staged", action="store_true", help="revisa lo preparado para el commit")
    parser.add_argument("--terms", help="archivo con la lista de términos")
    args = parser.parse_args(argv)

    terms_path = Path(args.terms).expanduser() if args.terms else default_list()
    if terms_path is None or not terms_path.is_file():
        return result("NO EJECUTADO", 3, ["::error::No hay lista de términos privados. Usa --terms, BLUEPRINT_PRIVATE_TERMS "
                                           "o ~/.config/blueprint/private-terms.txt (fuera del repo)."])
    terms = load_terms(terms_path)
    if not terms:
        return result("NO EJECUTADO", 3, ["::error::La lista de términos privados está vacía."])

    try:
        root = Path(git("rev-parse", "--show-toplevel").strip())
        os.chdir(root)
        names = candidates(args.staged)
    except (RuntimeError, OSError):
        return result("NO EJECUTADO", 3, ["::error::No es un repo git."])

    problems = []
    try:
        relative_list = terms_path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        relative_list = None
    if relative_list and relative_list in git("ls-files", "-z").split("\0"):
        problems.append(f"::error::La lista de términos está versionada en el repo ({relative_list}): así deja de ser privada.")

    for name in names:
        if name == relative_list:
            continue
        data = content(name, args.staged)
        if not data or b"\0" in data[:8192]:
            continue  # vacío o binario
        text = data.decode("utf-8", errors="replace").lower()
        for number, line in enumerate(text.splitlines(), start=1):
            for index, term in enumerate(terms, start=1):
                if term in line:
                    problems.append(f"::error file={name},line={number}::{name}:{number} contiene el término {index} de la lista")
    if problems:
        return result("FALLÓ", 1, problems)
    scope = "lo preparado para el commit" if args.staged else "los archivos versionados"
    return result("APROBADO", 0, [f"Sin términos privados en {scope} ({len(names)} archivos, {len(terms)} términos)."])


if __name__ == "__main__":
    sys.exit(main())
