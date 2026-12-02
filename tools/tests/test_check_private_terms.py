"""tools/check-private-terms.py: revisión de términos privados (ROADMAP v0.2.0, clase M).

Criterios de aceptación:
- CA1. Lee la lista de un archivo fuera del repo (--terms, o BLUEPRINT_PRIVATE_TERMS): un
  término por línea, sin distinguir mayúsculas; ignora líneas vacías y las que empiezan con #.
- CA2. Revisa los archivos versionados (por defecto) o lo preparado para el commit (--staged).
  Con una coincidencia: FALLÓ, código 1, con archivo, línea y el NÚMERO del término. Nunca
  imprime el término ni la línea, para no filtrarlos en un log.
- CA3. Sin coincidencias: APROBADO, código 0.
- CA4. Sin lista (no existe o está vacía): NO EJECUTADO, código 3. Uso incorrecto: código 2.
- CA5. Si la lista está versionada dentro del repo: FALLÓ, porque así deja de ser privada.
- CA6. Salta los archivos binarios. La última línea siempre es «Resultado: <ESTADO>».
- CA7. check.sh lo corre: con lista es obligatorio (APROBADO o FALLÓ, que bloquea); sin lista
  es NO EJECUTADO opcional, porque la lista privada no existe en el CI público.
"""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from _gitrepo import TOOLS, GitRepo

TOOL = TOOLS / "check-private-terms.py"
TERM = "ClienteSecretoSA"


class PrivateTerms(unittest.TestCase):
    def setUp(self):
        self.repo = GitRepo()
        self._lists = tempfile.TemporaryDirectory(prefix="lista privada ")
        self.terms = Path(self._lists.name) / "terms.txt"
        self.terms.write_text(f"# nombres reales\n\notro-termino\n{TERM.lower()}\n")

    def tearDown(self):
        self.repo.close()
        self._lists.cleanup()

    def run_tool(self, *args, env=None):
        return subprocess.run([sys.executable, str(TOOL), *args], cwd=self.repo.path, capture_output=True, text=True,
                              env={**self.repo.env, **(env or {})}, timeout=60)

    def assertState(self, result, code, state):
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        self.assertEqual(result.stdout.strip().splitlines()[-1], f"Resultado: {state}")

    def test_ca2_coincidencia_falla_sin_mostrar_el_termino(self):
        self.repo.commit("x", {"docs/notas.md": f"línea uno\nTrabajo para {TERM} desde 2024\n"})
        result = self.run_tool("--terms", str(self.terms))
        self.assertState(result, 1, "FALLÓ")
        self.assertIn("docs/notas.md:2", result.stdout)
        self.assertIn("término 2", result.stdout)
        out = (result.stdout + result.stderr).lower()
        self.assertNotIn(TERM.lower(), out)
        self.assertNotIn("trabajo para", out)

    def test_ca1_variable_de_entorno_y_comentarios(self):
        self.repo.commit("x", {"a.txt": "# nombres reales\nnada privado\n"})
        result = self.run_tool(env={"BLUEPRINT_PRIVATE_TERMS": str(self.terms)})
        self.assertState(result, 0, "APROBADO")

    def test_ca2_staged(self):
        self.repo.commit("base", {"a.txt": "limpio\n"})
        self.repo.write("b.txt", f"{TERM}\n")
        self.repo.git("add", "b.txt")
        self.assertState(self.run_tool("--staged", "--terms", str(self.terms)), 1, "FALLÓ")
        self.repo.git("reset", "-q", "b.txt")
        self.assertState(self.run_tool("--staged", "--terms", str(self.terms)), 0, "APROBADO")

    def test_ca3_sin_coincidencias(self):
        self.repo.commit("x", {"README.md": "Proyecto de ejemplo\n"})
        self.assertState(self.run_tool("--terms", str(self.terms)), 0, "APROBADO")

    def test_ca4_sin_lista_y_uso_incorrecto(self):
        self.repo.commit("x", {"a.txt": "x\n"})
        env = {"BLUEPRINT_PRIVATE_TERMS": ""}
        self.assertState(self.run_tool("--terms", str(self.terms) + ".no", env=env), 3, "NO EJECUTADO")
        empty = Path(self._lists.name) / "vacia.txt"
        empty.write_text("# solo comentarios\n\n")
        self.assertState(self.run_tool("--terms", str(empty), env=env), 3, "NO EJECUTADO")
        self.assertState(self.run_tool(env={"BLUEPRINT_PRIVATE_TERMS": "", "HOME": self._lists.name, "XDG_CONFIG_HOME": ""}), 3, "NO EJECUTADO")
        self.assertEqual(self.run_tool("--opcion-que-no-existe").returncode, 2)

    def test_ca5_lista_versionada_falla(self):
        self.repo.commit("x", {"private-terms.txt": "otro-termino\n", "a.txt": "x\n"})
        result = self.run_tool("--terms", str(self.repo.path / "private-terms.txt"))
        self.assertState(result, 1, "FALLÓ")
        self.assertIn("versionada", result.stdout)

    def test_ca6_salta_binarios(self):
        self.repo.write("logo.bin", "x")
        (self.repo.path / "logo.bin").write_bytes(b"\x00\x01" + TERM.encode() + b"\x00")
        self.repo.commit("x", {"a.txt": "x\n"})
        self.assertState(self.run_tool("--terms", str(self.terms)), 0, "APROBADO")


CHECK = TOOLS.parent / "check.sh"
OK_TEST = "import unittest\n\nclass T(unittest.TestCase):\n    def test_ok(self):\n        pass\n"


class CheckShControl(unittest.TestCase):
    """CA7: control opcional en check.sh."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="check terminos ")
        self.root = Path(self._tmp.name)
        (self.root / "check.sh").write_bytes(CHECK.read_bytes())
        for suite in ("tools/tests", "tests"):
            (self.root / suite).mkdir(parents=True)
            (self.root / suite / "test_ok.py").write_text(OK_TEST)
        (self.root / "tools/check-secrets.sh").write_text("#!/usr/bin/env bash\necho 'Resultado: APROBADO'\n")
        self.env = {**os.environ, "SHELLCHECK": "/nonexistent", "ACTIONLINT": "/nonexistent"}
        self.env.pop("CHECK_STRICT", None)

    def tearDown(self):
        self._tmp.cleanup()

    def run_check(self, script: str):
        (self.root / "tools/check-private-terms.py").write_text(script)
        return subprocess.run(["bash", str(self.root / "check.sh")], cwd=self.root, env=self.env, capture_output=True, text=True)

    def test_ca7_estados(self):
        cases = ((0, "APROBADO", "obligatorio", 0), (1, "FALLÓ", "obligatorio", 1), (3, "NO EJECUTADO", "opcional", 0))
        for code, state, kind, exit_code in cases:
            with self.subTest(state):
                result = self.run_check(f"import sys\nprint('Resultado: {state}')\nsys.exit({code})\n")
                self.assertEqual(result.returncode, exit_code, result.stdout)
                self.assertRegex(result.stdout, rf"{state}\s+{kind}\s+términos privados")


if __name__ == "__main__":
    unittest.main()
