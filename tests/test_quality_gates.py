"""Módulo quality-gates/, stacks y documentación de proceso (spec 0002: CA8, CA11 y CA12).

El workflow se revisa como texto (la biblioteca estándar no lee YAML). actionlint,
si está instalado, lo revisa además desde check.sh.
"""

import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / "quality-gates/github/quality-gates.yml"
STACKS = sorted(p for p in (ROOT / "stacks").iterdir() if p.is_dir())
OLD_MARKERS = ("[sin changelog]", "[rompe contrato]")
# Únicos archivos que pueden nombrar las marcas anteriores: las detectan para sugerir la nueva.
OLD_MARKER_DETECTORS = ("tools/check-changelog.sh", "tools/check-contract.sh")


def jobs(text: str) -> dict:
    """Nombre del job → su bloque de texto (jobs con dos espacios de sangría)."""
    body = text.split("\njobs:\n", 1)[1] if "\njobs:\n" in text else ""
    found, current = {}, None
    for line in body.splitlines():
        match = re.match(r"^  ([a-z][a-z0-9_-]*):\s*$", line)
        if match:
            current = match.group(1)
            found[current] = []
        elif current:
            found[current].append(line)
    return {name: "\n".join(lines) for name, lines in found.items()}


class Workflow(unittest.TestCase):
    def setUp(self):
        self.assertTrue(WORKFLOW.is_file(), f"Falta {WORKFLOW.relative_to(ROOT)}")
        self.text = WORKFLOW.read_text(encoding="utf-8")
        self.jobs = jobs(self.text)

    def test_jobs_comunes(self):
        self.assertEqual(sorted(self.jobs), ["changelog", "contract", "secrets"])

    def test_permisos_de_solo_lectura_y_disparadores(self):
        self.assertRegex(self.text, r"(?m)^permissions:\n  contents: read$")
        self.assertRegex(self.text, r"(?m)^  pull_request:")
        self.assertRegex(self.text, r"(?m)^  push:\n    branches: \[develop, main\]$")

    def test_historial_completo_en_cada_job(self):
        for name, block in self.jobs.items():
            with self.subTest(name):
                self.assertIn("fetch-depth: 0", block)

    def test_solo_llama_a_blueprint_tools(self):
        runs = re.findall(r"run: *>?\s*\n?\s*([^\n]+)", self.text)
        commands = [r.strip() for r in runs]
        self.assertTrue(commands)
        for command in commands:
            with self.subTest(command):
                self.assertTrue(command.startswith(".blueprint/tools/"), command)

    def test_cada_gate_llama_a_su_herramienta(self):
        self.assertIn(".blueprint/tools/get-gitleaks.sh", self.jobs["secrets"])
        self.assertIn(".blueprint/tools/check-secrets.sh", self.jobs["secrets"])
        self.assertIn('.blueprint/tools/check-changelog.sh "$BASE" "$HEAD" "$CODE_PATHS"', self.jobs["changelog"])
        self.assertIn('.blueprint/tools/check-contract.sh "$BASE" "$HEAD"', self.jobs["contract"])

    def test_contract_entre_marcas_de_api(self):
        start, end = self.text.index("# >>> if:api"), self.text.index("# <<< if:api")
        self.assertLess(start, self.text.index("  contract:"))
        self.assertLess(self.text.index("  contract:"), end)
        self.assertNotIn("secrets:", self.text[start:end])
        self.assertNotIn("changelog:", self.text[start:end])

    def test_base_y_code_paths(self):
        self.assertIn("github.event.pull_request.base.sha || github.event.before", self.text)
        self.assertIn("CODE_PATHS: '{{CODE_PATHS}}'", self.text)

    def test_sin_secretos_ni_tokens(self):
        self.assertIsNone(re.search(r"\$\{\{\s*secrets\.", self.text), "El workflow no necesita secretos del repositorio")


class Catalog(unittest.TestCase):
    def test_readme_del_modulo(self):
        readme = ROOT / "quality-gates/README.md"
        self.assertTrue(readme.is_file())
        text = readme.read_text(encoding="utf-8")
        for needed in ("Secretos", "CHANGELOG", "Contrato", "NO EJECUTADO", "NO APLICA", "OMITIDO",
                       "[skip-changelog: <motivo>]", "[breaking-contract: <motivo>]", ".gitleaksignore", "ShellCheck"):
            self.assertIn(needed, text)


class Stacks(unittest.TestCase):
    def test_code_paths_por_stack(self):
        for stack in STACKS:
            with self.subTest(stack.name):
                path = stack / "code-paths"
                self.assertTrue(path.is_file(), f"Falta {path.relative_to(ROOT)}")
                lines = [l for l in path.read_text().splitlines() if l.strip()]
                self.assertEqual(len(lines), 1, "Una sola línea con la expresión")
                check = subprocess.run(["grep", "-E", lines[0]], input="", capture_output=True, text=True)
                self.assertIn(check.returncode, (0, 1), f"Expresión inválida para grep -E: {check.stderr}")

    def test_ci_de_stack_sin_jobs_comunes(self):
        for stack in STACKS:
            with self.subTest(stack.name):
                text = (stack / ".github/workflows/ci.yml").read_text(encoding="utf-8")
                self.assertNotIn("changelog", jobs(text))
                for old in ("check-changelog", "check-contract", ".github/scripts/", "tools/"):
                    self.assertNotIn(old, text)


class ProcessDocs(unittest.TestCase):
    def test_plantilla_de_pr_con_gates_omitidos(self):
        text = (ROOT / "core/.github/pull_request_template.md").read_text(encoding="utf-8")
        self.assertIn("## Gates omitidos", text)

    def test_regla_de_agentes_sobre_omisiones(self):
        for path in (ROOT / "core/AGENTS.md", ROOT / "AGENTS.md"):
            with self.subTest(path.relative_to(ROOT)):
                text = path.read_text(encoding="utf-8")
                self.assertIn("[skip-changelog: <motivo>]", text)
                self.assertIn(".gitleaksignore", text)

    def test_sin_marcas_anteriores(self):
        files = [p for p in (ROOT / "core").rglob("*") if p.is_file()]
        files += [p for p in (ROOT / "tools").rglob("*") if p.is_file() and "tests" not in p.parts and p.suffix != ".pyc"]
        files += [ROOT / "AGENTS.md", ROOT / "README.md"]
        found = []
        for path in files:
            rel = path.relative_to(ROOT).as_posix()
            text = path.read_text(encoding="utf-8", errors="replace")
            for marker in OLD_MARKERS:
                if marker in text and rel not in OLD_MARKER_DETECTORS:
                    found.append(f"{rel}: {marker}")
        self.assertEqual(found, [])


if __name__ == "__main__":
    unittest.main()
