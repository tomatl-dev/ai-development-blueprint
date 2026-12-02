#!/usr/bin/env python3
"""Autoauditoría de madurez 0-5 de un proyecto (AI Development Blueprint, ROADMAP v0.2.0).

Uso: python3 maturity.py [--json] <carpeta del proyecto>

Evalúa las 8 categorías de la lista rápida del README con evidencia del repo:
    0 no existe · 1 existe solo la plantilla o el esqueleto · 3 se usa (contenido propio)
    5 además un workflow de CI lo hace cumplir
El 2 y el 4 quedan para el criterio de una persona. Lo que no se ve desde el repo sale en
«Revisar a mano», nunca como aprobado. Solo lee: no modifica nada. Nunca muestra el
contenido de un archivo, solo su nombre. Códigos: 0 auditó; 2 uso incorrecto.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

SKIP_DIRS = {".git", "node_modules", ".venv", "venv", ".blueprint", "__pycache__", "dist", "build", ".tox"}
TEMPLATE = re.compile(r"(^|[-_])(template|plantilla)([-_.]|$)|^0000-|^readme\.md$", re.I)
ADOPTION = re.compile(r"^\d{4}-(adopt-this-methodology|adoptar-)", re.I)
TEST_FILE = re.compile(r"(^test_.*\.py$|_test\.(py|go)$|\.(test|spec)\.[cm]?[jt]sx?$)")
CONTRACT_FILE = re.compile(r"(openapi|swagger|asyncapi).*\.(json|ya?ml)$|\.graphql$|schema\.json$", re.I)
GATES = {
    "CHANGELOG": re.compile(r"check-changelog|changelog", re.I),
    "lint": re.compile(r"\b(ruff|eslint|oxlint|flake8|pylint|golangci-lint|shellcheck|actionlint|npm run lint|lint)\b", re.I),
    "tests": re.compile(r"\b(pytest|unittest|vitest|jest|npm (run )?test|go test|playwright)\b", re.I),
    "dependencias": re.compile(r"pip-audit|npm audit|safety check|osv-scanner|govulncheck", re.I),
    "contrato": re.compile(r"check-contract|oasdiff|export_openapi|openapi-diff", re.I),
}
SECRET_SCAN = re.compile(r"gitleaks|check-secrets|trufflehog|detect-secrets", re.I)
MANUAL = [
    "Rama de producción protegida (exige el CI antes de mergear): se ve en la configuración del repo, no en sus archivos.",
    "Configuración global del asistente (memoria, instrucciones de usuario, modo automático) sin contradicciones con AGENTS.md.",
    "Vulnerabilidades actuales en dependencias: corre el audit del stack; este reporte solo ve si el CI lo corre.",
    "Secretos fuera del build del front y de la URL del remoto de git.",
    "Validación de la configuración al arrancar en producción.",
    "Si un puntaje merece 2 o 4, ajústalo a mano: la herramienta solo da 0, 1, 3 o 5.",
]
TITLES = {
    "agents": "AGENTS.md como fuente única", "adr": "ADR", "specs": "Specs antes de lo grande",
    "contract": "Contrato de la API", "tests": "Tests", "ci": "CI",
    "security": "Seguridad", "sessions": "Bitácora de sesiones",
}


def files(root: Path):
    for path in root.rglob("*"):
        if path.is_file() and not SKIP_DIRS.intersection(path.relative_to(root).parts[:-1]):
            yield path


def own_docs(folder: Path, skip_adoption: bool = False) -> list[str]:
    if not folder.is_dir():
        return []
    return sorted(p.name for p in folder.glob("*.md")
                  if not TEMPLATE.search(p.name) and not (skip_adoption and ADOPTION.match(p.name)))


def workflows_text(root: Path) -> str:
    folder = root / ".github/workflows"
    if not folder.is_dir():
        return ""
    return "\n".join(p.read_text(encoding="utf-8", errors="replace") for p in sorted(folder.glob("*.y*ml")))


def tracked_secret_files(root: Path):
    """Archivos .env versionados; None si no es un repo git."""
    try:
        out = subprocess.run(["git", "-C", str(root), "ls-files", "-z"], capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if out.returncode != 0:
        return None
    names = [n for n in out.stdout.split("\0") if n]
    return [n for n in names if (b := n.rsplit("/", 1)[-1]) == ".env" or (b.startswith(".env.") and b != ".env.example")]


def check_agents(root: Path, ci: str):
    agents = root / "AGENTS.md"
    if not agents.is_file():
        return 0, ["No existe AGENTS.md."]
    text = agents.read_text(encoding="utf-8", errors="replace")
    if "<!--" in text:
        return 1, ["AGENTS.md tiene comentarios <!-- --> sin llenar."]
    claude = root / "CLAUDE.md"
    if claude.is_file() and not re.search(r"(?m)^@AGENTS\.md\s*$", claude.read_text(encoding="utf-8", errors="replace")):
        return 1, ["CLAUDE.md no importa @AGENTS.md: puede haber dos fuentes de reglas."]
    return 3, ["AGENTS.md lleno.", "El CI no puede hacer cumplir esta categoría: el máximo automático es 3."]


def first_folder(root: Path, names: tuple) -> str | None:
    """Primera carpeta que existe; las instalaciones anteriores usaban nombres en español."""
    return next((name for name in names if (root / name).is_dir()), None)


def check_docs(folder_names: tuple, label: str, skip_adoption: bool = False):
    def check(root: Path, ci: str):
        folder_rel = first_folder(root, folder_names)
        if folder_rel is None:
            return 0, [f"No existe {folder_names[0]}/."]
        folder = root / folder_rel
        own = own_docs(folder, skip_adoption)
        if not own:
            return 1, [f"{folder_rel}/ solo tiene plantillas."]
        shown = ", ".join(own[:3]) + ("…" if len(own) > 3 else "")
        return 3, [f"Contenido propio en {folder_rel}/: {len(own)} ({shown}).",
                   "El CI no puede hacer cumplir esta categoría: el máximo automático es 3."]
    return check


def check_contract(root: Path, ci: str):
    folder_rel = first_folder(root, ("docs/contract", "docs/contrato"))
    found = sorted(p.relative_to(root).as_posix() for p in files(root) if CONTRACT_FILE.search(p.name))
    if not found:
        if folder_rel:
            return 1, [f"{folder_rel}/ existe, pero no hay un contrato (OpenAPI, GraphQL o JSON Schema)."]
        return 0, ["No se encontró un contrato de API. Si el proyecto no tiene API propia, la categoría no aplica."]
    if GATES["contrato"].search(ci):
        return 5, [f"Contrato: {found[0]}.", "Un workflow revisa el contrato."]
    return 3, [f"Contrato: {found[0]}.", "No se detectó un workflow que lo revise."]


def check_tests(root: Path, ci: str):
    found = [p for p in files(root) if TEST_FILE.search(p.name)]
    if not found:
        return 0, ["No se encontraron archivos de prueba."]
    evidence = [f"Archivos de prueba: {len(found)}."]
    if GATES["tests"].search(ci):
        return 5, evidence + ["Un workflow corre las pruebas."]
    return 3, evidence + ["No se detectó un workflow que corra las pruebas (si las corre un script propio, ajusta a mano)."]


def check_ci(root: Path, ci: str):
    if not ci:
        return 0, ["No hay workflows en .github/workflows/."]
    present = [name for name, rx in GATES.items() if rx.search(ci)]
    if (root / ".github/dependabot.yml").is_file() and "dependencias" not in present:
        present.append("dependencias")
    missing = [name for name in GATES if name not in present]
    evidence = [f"Gates en CI: {', '.join(present) or 'ninguno'}.", f"No detectados: {', '.join(missing) or 'ninguno'}."]
    if len(present) >= 4:
        return 5, evidence
    return (3 if len(present) >= 2 else 1), evidence


def check_security(root: Path, ci: str):
    tracked = tracked_secret_files(root)
    if tracked:
        return 0, [f"Archivo de secretos versionado en git: {', '.join(tracked)}. Sácalo del historial y rota sus valores."]
    evidence = [] if tracked is not None else ["No es un repo git: no se revisó qué está versionado."]
    gitignore = root / ".gitignore"
    ignored = gitignore.is_file() and re.search(r"(?m)^/?\.env(\*|\.\*)?\s*$", gitignore.read_text(encoding="utf-8", errors="replace"))
    if SECRET_SCAN.search(ci):
        return (5 if ignored else 3), evidence + ["Un workflow busca secretos."] + ([] if ignored else [".gitignore no excluye .env."])
    local_scan = any((root / n).is_file() for n in (".gitleaks.toml", ".pre-commit-config.yaml")) and any(
        SECRET_SCAN.search((root / n).read_text(encoding="utf-8", errors="replace")) or "detect-private-key" in (root / n).read_text(encoding="utf-8", errors="replace")
        for n in (".gitleaks.toml", ".pre-commit-config.yaml") if (root / n).is_file())
    if ignored and local_scan:
        return 3, evidence + [".gitignore excluye .env y hay revisión local de secretos.", "No se detectó un workflow que busque secretos."]
    if ignored:
        return 1, evidence + [".gitignore excluye .env.", "No se detectó un workflow ni un gancho local que busque secretos."]
    return 0, evidence + [".gitignore no excluye .env y nada busca secretos."]


CHECKS = {
    "agents": check_agents,
    "adr": check_docs(("docs/adr",), "ADR", skip_adoption=True),
    "specs": check_docs(("docs/specs",), "specs"),
    "contract": check_contract,
    "tests": check_tests,
    "ci": check_ci,
    "security": check_security,
    "sessions": check_docs(("docs/sessions", "docs/sesiones"), "entradas"),
}


def audit(root: Path) -> dict:
    ci = workflows_text(root)
    categories = []
    for cid, check in CHECKS.items():
        score, evidence = check(root, ci)
        categories.append({"id": cid, "title": TITLES[cid], "score": score, "evidence": evidence})
    average = round(sum(c["score"] for c in categories) / len(categories), 1)
    return {"project": root.name, "categories": categories, "average": average, "manual": MANUAL}


def markdown(report: dict) -> str:
    lines = [f"# Madurez: {report['project']}", "",
             "Escala: 0 no existe · 1 solo plantilla · 3 se usa · 5 además el CI lo hace cumplir.", "",
             "| Categoría | Puntaje | Evidencia |", "|---|---|---|"]
    for c in report["categories"]:
        lines.append(f"| {c['title']} | {c['score']} | {' '.join(c['evidence'])} |")
    lines += ["", f"**Promedio:** {report['average']} / 5", "", "## Revisar a mano", ""]
    lines += [f"- {item}" for item in report["manual"]]
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Autoauditoría de madurez 0-5 de un proyecto.")
    parser.add_argument("--json", action="store_true", help="salida en JSON")
    parser.add_argument("project", help="carpeta del proyecto")
    args = parser.parse_args(argv)
    root = Path(args.project)
    if not root.is_dir():
        print(f"maturity.py: no es una carpeta: {args.project}", file=sys.stderr)
        return 2
    report = audit(root.resolve())
    print(json.dumps(report, ensure_ascii=False, indent=2) if args.json else markdown(report), end="" if not args.json else "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
