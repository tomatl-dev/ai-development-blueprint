"""Pruebas de ./check.sh: los estados son honestos.

Solo APROBADO cuenta como aprobado. Un control obligatorio que falla o que no se
pudo ejecutar hace que check.sh termine distinto de 0. Un opcional que no se
ejecutó se informa, pero no bloquea.

Cada caso corre una copia de check.sh en una carpeta temporal (con espacios en la
ruta) y con tests falsos, así que no depende del estado del repo real.
"""

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

CHECK = Path(__file__).resolve().parents[1] / "check.sh"
OK_TEST = "import unittest\n\nclass T(unittest.TestCase):\n    def test_ok(self):\n        pass\n"
SECRETS_OK = "#!/usr/bin/env bash\necho 'Resultado: APROBADO'\n"
SECRETS_NOT_RUN = "#!/usr/bin/env bash\necho '::error::Gitleaks no está disponible; corre tools/get-gitleaks.sh'\necho 'Resultado: NO EJECUTADO'\nexit 3\n"
SECRETS_LEAK = "#!/usr/bin/env bash\necho 'Resultado: FALLÓ'\nexit 1\n"
BAD_TEST = "import unittest\n\nclass T(unittest.TestCase):\n    def test_bad(self):\n        self.fail('roto a propósito')\n"


class CheckSh(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="check sh ")
        self.root = Path(self._tmp.name)
        shutil.copy(CHECK, self.root / "check.sh")
        for suite in ("tools/tests", "tests"):
            (self.root / suite).mkdir(parents=True)
            (self.root / suite / "test_ok.py").write_text(OK_TEST)
        # Gate de secretos falso (T4): el real necesita Gitleaks y un repo git.
        (self.root / "tools/check-secrets.sh").write_text(SECRETS_OK)
        self.env = {**os.environ, "SHELLCHECK": "/nonexistent/shellcheck", "ACTIONLINT": "/nonexistent/actionlint"}
        # El CI corre con CHECK_STRICT=1 (spec 0003); estas pruebas describen el modo normal.
        self.env.pop("CHECK_STRICT", None)

    def tearDown(self):
        self._tmp.cleanup()

    def run_check(self, **env):
        return subprocess.run(["bash", str(self.root / "check.sh")], cwd=self.root, env={**self.env, **env}, capture_output=True, text=True)

    def test_todo_en_verde_termina_en_0(self):
        result = self.run_check()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("APROBADO", result.stdout)
        self.assertIn("Resultado: APROBADO", result.stdout)

    def test_un_test_que_falla_termina_distinto_de_0(self):
        (self.root / "tools/tests/test_bad.py").write_text(BAD_TEST)
        result = self.run_check()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("FALLÓ", result.stdout)
        self.assertNotIn("Resultado: APROBADO", result.stdout)

    def test_obligatorio_sin_interprete_es_no_ejecutado_y_falla(self):
        result = self.run_check(PYTHON="/nonexistent/python3")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("NO EJECUTADO", result.stdout)
        self.assertNotIn("Resultado: APROBADO", result.stdout)

    def test_carpeta_de_tests_faltante_es_no_ejecutado_y_falla(self):
        shutil.rmtree(self.root / "tests")
        result = self.run_check()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("NO EJECUTADO", result.stdout)

    def test_script_con_error_de_sintaxis_falla(self):
        (self.root / "roto.sh").write_text("if then fi\n")
        result = self.run_check()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("roto.sh", result.stdout)

    def test_opcional_no_disponible_no_bloquea(self):
        result = self.run_check()
        self.assertEqual(result.returncode, 0)
        self.assertRegex(result.stdout, r"NO EJECUTADO\s+opcional\s+shellcheck")


    def test_secretos_es_obligatorio(self):
        result = self.run_check()
        self.assertRegex(result.stdout, r"APROBADO\s+obligatorio\s+secretos")
        for label, script, state in (("sin Gitleaks", SECRETS_NOT_RUN, "NO EJECUTADO"), ("con un secreto", SECRETS_LEAK, "FALLÓ")):
            with self.subTest(label):
                (self.root / "tools/check-secrets.sh").write_text(script)
                result = self.run_check()
                self.assertNotEqual(result.returncode, 0)
                self.assertRegex(result.stdout, rf"{state}\s+obligatorio\s+secretos")
                self.assertNotIn("Resultado: APROBADO", result.stdout)
                if state == "NO EJECUTADO":
                    self.assertIn("get-gitleaks.sh", result.stdout, "El detalle debe decir cómo obtener Gitleaks")

    def test_actionlint_opcional_no_bloquea(self):
        result = self.run_check()
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertRegex(result.stdout, r"NO EJECUTADO\s+opcional\s+actionlint")

if __name__ == "__main__":
    unittest.main()
