"""Hooks de Claude Code del adaptador (spec 0004: CA1-CA8).

Los hooks se prueban con la entrada JSON que documenta Claude Code, sin una sesión real.
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ADAPTER = ROOT / "adapters/claude/.claude"
SETTINGS = ADAPTER / "settings.json"
PROTECT = ADAPTER / "hooks/protect-env.py"
LINT = ADAPTER / "hooks/lint-on-edit.py"
ENV_NAME = ".env"


def run_hook(script: Path, payload, env=None, raw=False):
    data = payload if raw else json.dumps(payload)
    return subprocess.run([sys.executable, str(script)], input=data, capture_output=True, text=True,
                          env={**os.environ, **(env or {})}, timeout=60)


def tool(name, **tool_input):
    return {"hook_event_name": "PreToolUse", "tool_name": name, "tool_input": tool_input, "cwd": "/proyecto"}


class Settings(unittest.TestCase):
    def test_ca1_settings(self):
        self.assertTrue(SETTINGS.is_file(), "Falta adapters/claude/.claude/settings.json")
        data = json.loads(SETTINGS.read_text())
        deny = data["permissions"]["deny"]
        for rule in (f"Read(./{ENV_NAME})", f"Edit(./{ENV_NAME})"):
            self.assertIn(rule, deny)
        pre = data["hooks"]["PreToolUse"]
        matchers = " ".join(group["matcher"] for group in pre)
        for name in ("Read", "Edit", "Write", "MultiEdit", "NotebookEdit", "Grep", "Bash"):
            self.assertIn(name, matchers.split("|"), f"PreToolUse no cubre {name}")
        post = " ".join(group["matcher"] for group in data["hooks"]["PostToolUse"]).split("|")
        for name in ("Edit", "Write", "MultiEdit"):
            self.assertIn(name, post)
        commands = [h["command"] for event in ("PreToolUse", "PostToolUse") for g in data["hooks"][event] for h in g["hooks"]]
        self.assertTrue(any("protect-env.py" in c for c in commands))
        self.assertTrue(any("lint-on-edit.py" in c for c in commands))
        for c in commands:
            self.assertIn('"${CLAUDE_PROJECT_DIR}/.claude/hooks/', c, "Ruta entre comillas desde la raíz del proyecto")
        self.assertTrue(PROTECT.is_file() and LINT.is_file())


class ProtectEnv(unittest.TestCase):
    def assertBlocked(self, payload):
        result = run_hook(PROTECT, payload)
        self.assertEqual(result.returncode, 2, f"{payload}: {result.stderr}")
        self.assertIn("AGENTS.md", result.stderr)
        return result

    def assertAllowed(self, payload):
        result = run_hook(PROTECT, payload)
        self.assertEqual(result.returncode, 0, f"{payload}: {result.stderr}")

    def test_ca2_bloquea(self):
        for path in (ENV_NAME, f"/proyecto/{ENV_NAME}.local", f"config/{ENV_NAME}.production"):
            for name, key in (("Read", "file_path"), ("Edit", "file_path"), ("Write", "file_path"), ("MultiEdit", "file_path"),
                              ("NotebookEdit", "notebook_path")):
                with self.subTest(tool=name, path=path):
                    result = self.assertBlocked(tool(name, **{key: path}))
                    self.assertIn(Path(path).name, result.stderr)
        with self.subTest("Grep path"):
            self.assertBlocked(tool("Grep", pattern="KEY", path=ENV_NAME))
        with self.subTest("Grep glob"):
            self.assertBlocked(tool("Grep", pattern="KEY", glob=f"{ENV_NAME}*"))
        for command in (f"cat {ENV_NAME}", f"source config/{ENV_NAME}.local && run", f"export X=$(<{ENV_NAME})",
                        f"grep SECRET '{ENV_NAME}.production'"):
            with self.subTest(command=command):
                self.assertBlocked(tool("Bash", command=command))

    def test_ca3_deja_pasar(self):
        for path in (f"{ENV_NAME}.example", "README.md", f"{ENV_NAME}rc", "src/settings.py"):
            with self.subTest(path=path):
                self.assertAllowed(tool("Read", file_path=path))
        for command in (f"cat {ENV_NAME}.example", ".venv/bin/python -m pytest", "pip install python-dotenv",
                        f"direnv allow {ENV_NAME}rc", "ls -la"):
            with self.subTest(command=command):
                self.assertAllowed(tool("Bash", command=command))
        self.assertAllowed(tool("Glob", pattern=f"**/{ENV_NAME}*"))
        self.assertAllowed(tool("Grep", pattern="dotenv", path="src"))

    def test_ca4_entrada_ilegible_bloquea(self):
        result = run_hook(PROTECT, "no es json", raw=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn("AGENTS.md", result.stderr)


class LintOnEdit(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="lint on edit ")
        self.project = Path(self._tmp.name)
        (self.project / ".blueprint").mkdir()
        (self.project / "src").mkdir()
        self.file = self.project / "src/app.py"
        self.file.write_text("x = 1\n")
        self.marker = self.project / "ran.txt"

    def tearDown(self):
        self._tmp.cleanup()

    def linter(self, code: int, name="fake lint"):
        script = self.project / name
        script.write_text(f"#!/usr/bin/env bash\necho \"$1\" >> '{self.marker}'\necho 'E1 error en la línea 1'\nexit {code}\n")
        script.chmod(0o755)
        return script

    def configure(self, line: str):
        (self.project / ".blueprint/lint-on-edit").write_text(f"# comentario\n\n{line}\n")

    def run_lint(self, file_path=None):
        payload = {"hook_event_name": "PostToolUse", "tool_name": "Edit", "cwd": str(self.project),
                   "tool_input": {"file_path": str(file_path or self.file)}}
        return run_hook(LINT, payload, env={"CLAUDE_PROJECT_DIR": str(self.project)})

    def test_ca5_linter_que_pasa(self):
        self.configure(f'*.py "{self.linter(0)}" {{file}}')
        result = self.run_lint()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("src/app.py", self.marker.read_text())

    def test_ca5_linter_que_falla(self):
        self.configure(f'*.py "{self.linter(1)}" {{file}}')
        result = self.run_lint()
        self.assertEqual(result.returncode, 2)
        self.assertIn("E1 error", result.stderr)

    def test_ca5_sin_configuracion_sin_regla_o_fuera_no_corre(self):
        with self.subTest("sin configuración"):
            self.assertEqual(self.run_lint().returncode, 0)
        self.configure(f'*.js "{self.linter(1)}" {{file}}')
        with self.subTest("sin regla"):
            self.assertEqual(self.run_lint().returncode, 0)
        self.configure(f'*.py "{self.linter(1)}" {{file}}')
        with self.subTest("fuera del proyecto"):
            outside = Path(tempfile.gettempdir()) / "fuera.py"
            self.assertEqual(self.run_lint(outside).returncode, 0)
        self.assertFalse(self.marker.exists(), "No debe correr el linter")

    def test_ca5_aplica_la_primera_regla_que_coincide(self):
        first, second = self.linter(1, "first lint"), self.linter(0, "second lint")
        (self.project / ".blueprint/lint-on-edit").write_text(
            f'*.js "{second}" {{file}}\nsrc/*.py "{first}" {{file}}\n*.py "{second}" {{file}}\n')
        result = self.run_lint()
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("src/*.py", result.stderr)

    def test_ca5_linter_inexistente_no_ejecutado(self):
        self.configure("*.py /nonexistent/linter {file}")
        result = self.run_lint()
        self.assertEqual(result.returncode, 1)
        self.assertIn("NO EJECUTADO", result.stderr)


class Install(unittest.TestCase):
    """CA6: el instalador deja los hooks y no pisa un settings.json existente."""

    def install(self, dest: Path):
        return subprocess.run(["bash", str(ROOT / "install.sh"), "--adapters", "claude", str(dest), "Demo", "Proyecto de prueba"],
                              capture_output=True, text=True, timeout=120)

    def test_ca6_instala_y_respeta_lo_existente(self):
        with tempfile.TemporaryDirectory(prefix="hooks install ") as tmp:
            dest = Path(tmp) / "nuevo"
            result = self.install(dest)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            for rel in (".claude/settings.json", ".claude/hooks/protect-env.py", ".claude/hooks/lint-on-edit.py"):
                self.assertEqual((dest / rel).read_bytes(), (ROOT / "adapters/claude" / rel).read_bytes(), rel)
            existing = Path(tmp) / "existente"
            (existing / ".claude").mkdir(parents=True)
            own = '{"permissions": {"allow": []}}\n'
            (existing / ".claude/settings.json").write_text(own)
            result = self.install(existing)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertEqual((existing / ".claude/settings.json").read_text(), own)
            pending = result.stdout.split("Pendientes de revisión", 1)[1].split("Avisos", 1)[0]
            self.assertIn(".claude/settings.json", pending)


class Distribution(unittest.TestCase):
    def test_ca7_stacks_traen_ejemplo(self):
        for stack in ("python-fastapi", "node-vite"):
            with self.subTest(stack):
                path = ROOT / "stacks" / stack / "lint-on-edit"
                self.assertTrue(path.is_file(), f"Falta {path}")
                rules = [line for line in path.read_text().splitlines() if line.strip() and not line.startswith("#")]
                self.assertTrue(rules and all("{file}" in r for r in rules))

    def test_ca8_documentado(self):
        for doc in ("docs/ARCHITECTURE.md", "README.md"):
            with self.subTest(doc):
                text = (ROOT / doc).read_text()
                self.assertIn("protect-env.py", text)
                self.assertIn("lint-on-edit", text)


if __name__ == "__main__":
    unittest.main()
