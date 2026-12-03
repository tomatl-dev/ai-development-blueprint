"""Archivos de comunidad del repo público (perfil de comunidad de GitHub).

Son del blueprint, no se instalan: el CONTRIBUTING y la plantilla de PR que reciben los
proyectos están en core/.
"""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class Community(unittest.TestCase):
    def test_archivos_de_comunidad(self):
        for rel in ("README.md", "LICENSE", "CONTRIBUTING.md", "SECURITY.md", "CODE_OF_CONDUCT.md", ".github/pull_request_template.md",
                    ".github/ISSUE_TEMPLATE/error.yml", ".github/ISSUE_TEMPLATE/propuesta.yml", ".github/ISSUE_TEMPLATE/config.yml", ".github/ISSUE_TEMPLATE/probe.yml"):
            with self.subTest(rel):
                self.assertTrue((ROOT / rel).is_file(), f"Falta {rel}")

    def test_security_reporte_privado_sin_correos(self):
        text = (ROOT / "SECURITY.md").read_text()
        self.assertIn("Report a vulnerability", text)
        self.assertIn("No abras un issue público", text)
        self.assertNotRegex(text, r"[\w.+-]+@[\w-]+\.[\w.]+", "Sin correos en la documentación (AGENTS.md, Privacidad)")

    def test_codigo_de_conducta_sin_correos(self):
        text = (ROOT / "CODE_OF_CONDUCT.md").read_text()
        self.assertIn("Contributor Covenant", text)
        self.assertNotRegex(text, r"[\w.+-]+@[\w-]+\.[\w.]+", "Sin correos en la documentación (AGENTS.md, Privacidad)")

    def test_issues_sin_plantilla_en_blanco_y_vulnerabilidades_en_privado(self):
        config = (ROOT / ".github/ISSUE_TEMPLATE/config.yml").read_text()
        self.assertRegex(config, r"(?m)^blank_issues_enabled: false$")
        self.assertIn("/security/advisories/new", config)

    def test_readme_presenta_el_proyecto(self):
        readme = (ROOT / "README.md").read_text()
        self.assertTrue(readme.startswith("# AI Development Blueprint\n"))
        self.assertIn("git clone", readme.split("## Principios")[0], "El inicio rápido empieza con git clone")
        self.assertIn("In English", readme)
        self.assertRegex(readme, r"actions/workflows/ci\.yml/badge\.svg")
        self.assertIn("## Limitaciones conocidas", readme)
        self.assertIn("template=probe.yml", readme)
        for link in ("CONTRIBUTING.md", "SECURITY.md", "CODE_OF_CONDUCT.md"):
            self.assertIn(f"]({link})", readme)


if __name__ == "__main__":
    unittest.main()
