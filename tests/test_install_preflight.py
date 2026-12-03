"""install.sh revisa el entorno antes de empezar (preparación para probadores externos).

macOS trae bash 3.2 y utilidades BSD; install.sh necesita bash >= 4 y GNU coreutils.
Antes fallaba con errores confusos a mitad del camino; ahora se detiene al inicio y dice
qué instalar. La rama de bash 3.2 se valida en el runner de macOS del CI.
"""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INSTALL = ROOT / "install.sh"


class Preflight(unittest.TestCase):
    def test_revisa_bash_antes_de_usar_nada_de_bash_4(self):
        text = INSTALL.read_text()
        guard = text.find("BASH_VERSINFO")
        self.assertGreater(guard, 0, "Falta la revisión de la versión de bash")
        self.assertLess(guard, text.find("declare -A"), "La revisión debe ir antes de cualquier sintaxis de bash 4")
        self.assertIn("brew install bash coreutils", text)

    def test_sin_gnu_coreutils_se_detiene_y_explica(self):
        with tempfile.TemporaryDirectory(prefix="preflight ") as tmp:
            fake = Path(tmp) / "bin"
            fake.mkdir()
            (fake / "stat").write_text("#!/usr/bin/env bash\necho 'stat: illegal option -- c' >&2\nexit 1\n")
            (fake / "stat").chmod(0o755)
            env = {**os.environ, "PATH": f"{fake}:{os.environ['PATH']}"}
            result = subprocess.run(["bash", str(INSTALL), "--dry-run", str(Path(tmp) / "p"), "Demo", "Prueba"],
                                    capture_output=True, text=True, env=env, timeout=60)
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertIn("GNU coreutils", result.stderr)
            self.assertIn("gnubin", result.stderr)
            self.assertEqual(result.stdout, "", "No debe empezar a instalar")

    def test_con_gnu_coreutils_sigue_normal(self):
        result = subprocess.run(["bash", str(INSTALL), "--help"], capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
