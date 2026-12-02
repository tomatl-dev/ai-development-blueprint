"""Dependabot para las acciones de GitHub (ROADMAP v0.2.0; spec 0003, R1).

Se revisa como texto: la biblioteca estándar no lee YAML.
"""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / ".github/dependabot.yml"


class Dependabot(unittest.TestCase):
    def test_actualiza_las_acciones_cada_semana_hacia_develop(self):
        self.assertTrue(CONFIG.is_file(), "Falta .github/dependabot.yml")
        text = CONFIG.read_text()
        self.assertRegex(text, r"(?m)^version: 2\s*$")
        self.assertRegex(text, r"package-ecosystem:\s*github-actions")
        self.assertRegex(text, r"directory:\s*/\s*$|directory:\s*/\n")
        self.assertRegex(text, r"interval:\s*weekly")
        self.assertRegex(text, r"target-branch:\s*develop", "Los PR de Dependabot siguen el flujo del repo")

    def test_los_gates_documentan_como_seguir_a_dependabot(self):
        readme = (ROOT / "quality-gates/README.md").read_text()
        self.assertIn("dependabot", readme.lower())


if __name__ == "__main__":
    unittest.main()
