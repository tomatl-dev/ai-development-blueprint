"""La estructura del repo es la modular de ARCHITECTURE §2 (T2).

Existen core/, adapters/{claude,copilot}/, tools/ e install.sh (Cursor lee AGENTS.md
de forma nativa desde T5, así que no tiene adaptador), y no
quedan las rutas del borrador (plantilla/, herramientas/, instalar.sh).
"""

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIRED_DIRS = ("core", "adapters/claude", "adapters/copilot", "tools", "quality-gates", "stacks")
REQUIRED_FILES = ("install.sh",)
REMOVED = ("plantilla", "herramientas", "instalar.sh")


class Layout(unittest.TestCase):
    def test_existen_los_modulos(self):
        missing = [d for d in REQUIRED_DIRS if not (ROOT / d).is_dir()]
        missing += [f for f in REQUIRED_FILES if not (ROOT / f).is_file()]
        self.assertEqual(missing, [], f"Faltan: {missing}")

    def test_no_quedan_las_rutas_del_borrador(self):
        left = [p for p in REMOVED if (ROOT / p).exists()]
        self.assertEqual(left, [], f"Siguen existiendo: {left}")


if __name__ == "__main__":
    unittest.main()
