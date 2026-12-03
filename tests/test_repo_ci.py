"""CI del propio repo en GitHub Actions (spec 0003: CA1-CA8).

El workflow se revisa como texto (la biblioteca estándar no lee YAML); actionlint lo
revisa además en CI. El modo estricto de check.sh se prueba con una copia de check.sh
en una carpeta temporal, como en test_check_sh.py. CA9 se verifica en GitHub y queda
como evidencia en la bitácora, no como prueba automática.
"""

import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CI = ROOT / ".github/workflows/ci.yml"
CHECK = ROOT / "check.sh"
DISTRIBUTED = [ROOT / "quality-gates/github/quality-gates.yml", *sorted(ROOT.glob("stacks/*/.github/workflows/*.yml"))]
OK_TEST = "import unittest\n\nclass T(unittest.TestCase):\n    def test_ok(self):\n        pass\n"
SECRETS_OK = "#!/usr/bin/env bash\necho 'Resultado: APROBADO'\n"
PINNED = re.compile(r"^\s*-?\s*uses:\s*[\w.-]+/[\w./-]+@[0-9a-f]{40}\s+#\s*v\d+(\.\d+)*\s*$")


def ci_text() -> str:
    return CI.read_text() if CI.is_file() else ""


def job(text: str, name: str) -> str:
    """Bloque de texto del job `name` (jobs con dos espacios de sangría)."""
    match = re.search(rf"^  {re.escape(name)}:\s*\n(.*?)(?=^  [a-z][a-z0-9_-]*:\s*$|\Z)", text, re.M | re.S)
    return match.group(1) if match else ""


def code_paths(text: str) -> str:
    match = re.search(r"^\s*CODE_PATHS:\s*'([^']*)'\s*$", text, re.M)
    return match.group(1) if match else ""


class Workflow(unittest.TestCase):
    def test_ca1_jobs_disparadores_y_permisos(self):
        text = ci_text()
        self.assertTrue(CI.is_file(), "Falta .github/workflows/ci.yml")
        self.assertTrue(job(text, "check"), "Falta el job check")
        self.assertTrue(job(text, "changelog"), "Falta el job changelog")
        self.assertRegex(text, r"(?m)^  pull_request:")
        self.assertRegex(text, r"(?m)^  push:\n\s+branches:\s*\[develop, main\]")
        self.assertRegex(text, r"(?m)^permissions:\n  contents: read\s*$")
        self.assertNotRegex(text, r"\$\{\{\s*secrets\.", "El CI no debe usar secretos del repo")

    def test_ca2_check_estricto_en_dos_versiones_de_python(self):
        block = job(ci_text(), "check")
        self.assertRegex(block, r"python:\s*\[\s*'3\.10',\s*'3\.x'\s*\]")
        self.assertIn("python-version: ${{ matrix.python }}", block)
        self.assertRegex(block, r"CHECK_STRICT:\s*'1'")
        self.assertRegex(block, r"run:\s*\./check\.sh\s*$|run:\s*\./check\.sh\n", "El job debe correr ./check.sh")
        self.assertIn("tools/get-gitleaks.sh", block)
        self.assertIn("fetch-depth: 0", block)

    def test_ca6_acciones_fijadas_por_sha(self):
        for path in [CI, *DISTRIBUTED]:
            with self.subTest(path.relative_to(ROOT).as_posix()):
                self.assertTrue(path.is_file(), f"No existe {path}")
                uses = [line for line in path.read_text().splitlines() if re.search(r"\buses:", line)]
                self.assertTrue(uses, "Sin acciones que revisar")
                for line in uses:
                    self.assertRegex(line, PINNED, "Cada uses: va con un SHA de 40 caracteres y la etiqueta en un comentario")

    def test_ca7_actionlint_con_version_y_checksum(self):
        block = job(ci_text(), "check")
        self.assertRegex(block, r"ACTIONLINT_VERSION:\s*'?\d+\.\d+\.\d+'?")
        self.assertRegex(block, r"ACTIONLINT_SHA256:\s*'?[0-9a-f]{64}'?")
        self.assertIn("sha256sum -c", block, "El checksum se verifica antes de usar actionlint")

    def test_ca8_changelog_con_las_rutas_del_repo(self):
        text = ci_text()
        block = job(text, "changelog")
        self.assertIn('tools/check-changelog.sh "$BASE" "$HEAD" "$CODE_PATHS"', block)
        self.assertIn("fetch-depth: 0", block)
        regex = code_paths(text)
        self.assertTrue(regex, "Falta CODE_PATHS en el workflow")
        pattern = re.compile(regex)
        for path in ("install.sh", "check.sh", "tools/check-secrets.sh", "core/AGENTS.md", "adapters/claude/CLAUDE.md",
                     "quality-gates/README.md", "stacks/node-vite/code-paths", "tests/test_layout.py", ".github/workflows/ci.yml"):
            self.assertTrue(pattern.search(path), f"{path} debe contar como código")
        for path in ("docs/PRD.md", "README.md", "CHANGELOG.md", "LICENSE"):
            self.assertFalse(pattern.search(path), f"{path} no debe contar como código")


class GitleaksPlatforms(unittest.TestCase):
    """ROADMAP v0.2.0: Gitleaks validado en runners reales de macOS y Linux arm64."""

    def test_job_en_macos_y_linux_arm64(self):
        block = job(ci_text(), "gitleaks-platforms")
        self.assertTrue(block, "Falta el job gitleaks-platforms")
        self.assertIn('''"ubuntu-24.04-arm", "macos-latest"''', block, "macOS corre en los push")
        self.assertIn('''|| \'["ubuntu-24.04-arm"]\'''', block, "En los PR, solo arm")
        self.assertIn("/bin/bash install.sh --help", block, "Valida el aviso de bash 3.2 en macOS")
        self.assertIn("runs-on: ${{ matrix.runner }}", block)
        for step in ("tools/get-gitleaks.sh", ".blueprint/bin/gitleaks version", "tools/check-secrets.sh"):
            self.assertIn(step, block)
        self.assertIn("fetch-depth: 0", block)


class StrictMode(unittest.TestCase):
    """CA3-CA5: modo estricto de check.sh."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="check estricto ")
        self.root = Path(self._tmp.name)
        shutil.copy(CHECK, self.root / "check.sh")
        for suite in ("tools/tests", "tests"):
            (self.root / suite).mkdir(parents=True)
            (self.root / suite / "test_ok.py").write_text(OK_TEST)
        (self.root / "tools/check-secrets.sh").write_text(SECRETS_OK)
        self.env = {**os.environ, "SHELLCHECK": "/nonexistent/shellcheck", "ACTIONLINT": "/nonexistent/actionlint"}
        self.env.pop("CHECK_STRICT", None)

    def tearDown(self):
        self._tmp.cleanup()

    def run_check(self, **env):
        return subprocess.run(["bash", str(self.root / "check.sh")], cwd=self.root, env={**self.env, **env},
                              capture_output=True, text=True)

    def test_ca3_estricto_vuelve_obligatorios_a_shellcheck_y_actionlint(self):
        result = self.run_check(CHECK_STRICT="1")
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertRegex(result.stdout, r"NO EJECUTADO\s+obligatorio\s+shellcheck")
        self.assertRegex(result.stdout, r"NO EJECUTADO\s+obligatorio\s+actionlint")
        self.assertNotIn("Resultado: APROBADO", result.stdout)

    def test_ca3_sin_estricto_siguen_opcionales(self):
        for value in (None, "", "0"):
            with self.subTest(CHECK_STRICT=value):
                env = {} if value is None else {"CHECK_STRICT": value}
                result = self.run_check(**env)
                self.assertEqual(result.returncode, 0, result.stdout)
                self.assertRegex(result.stdout, r"NO EJECUTADO\s+opcional\s+shellcheck")
                self.assertRegex(result.stdout, r"NO EJECUTADO\s+opcional\s+actionlint")

    def test_ca4_valor_invalido_es_uso_incorrecto(self):
        for value in ("true", "yes", "2", " 1"):
            with self.subTest(CHECK_STRICT=value):
                result = self.run_check(CHECK_STRICT=value)
                self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
                self.assertIn("CHECK_STRICT", result.stderr)
                self.assertNotIn("tests tools/tests", result.stdout, "No debe correr los controles")

    def test_shellcheck_con_severidad_warning(self):
        """Ajuste de implementación (§10): el estándar de v0.1.0 es «warning o mayor»."""
        args = self.root / "shellcheck-args.txt"
        fake = self.root / "fake shellcheck"
        fake.write_text(f"#!/usr/bin/env bash\nprintf '%s\\n' \"$@\" > '{args}'\n")
        fake.chmod(0o755)
        result = self.run_check(SHELLCHECK=str(fake))
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(args.read_text().splitlines()[:2], ["-S", "warning"])

    def test_ca5_actionlint_revisa_los_workflows_del_repo(self):
        (self.root / ".github/workflows").mkdir(parents=True)
        (self.root / ".github/workflows/ci.yml").write_text("name: ci\n")
        args = self.root / "actionlint-args.txt"
        fake = self.root / "fake actionlint"
        fake.write_text(f"#!/usr/bin/env bash\nprintf '%s\\n' \"$@\" > '{args}'\n")
        fake.chmod(0o755)
        result = self.run_check(ACTIONLINT=str(fake))
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn(".github/workflows/ci.yml", args.read_text())


if __name__ == "__main__":
    unittest.main()
