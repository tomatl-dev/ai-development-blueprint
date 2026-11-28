"""Prueba de humo de install.sh: instala en una ruta con espacios y termina en 0.

No cubre el comportamiento completo del instalador (eso es T3); solo confirma
que, después de mover los archivos, sigue instalando lo esencial.
"""

import subprocess
import tempfile
import unittest
from pathlib import Path

INSTALL = Path(__file__).resolve().parents[1] / "install.sh"
EXPECTED = ("AGENTS.md", "CLAUDE.md", "docs/sessions/template.md")


class InstallSmoke(unittest.TestCase):
    def test_instala_en_ruta_con_espacios(self):
        with tempfile.TemporaryDirectory(prefix="install smoke ") as tmp:
            dest = Path(tmp) / "mi proyecto"
            result = subprocess.run(
                ["bash", str(INSTALL), str(dest), "Proyecto de prueba", "Una frase de prueba"],
                capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            missing = [f for f in EXPECTED if not (dest / f).is_file()]
            self.assertEqual(missing, [], f"Faltan en el destino: {missing}\n{result.stdout}")


if __name__ == "__main__":
    unittest.main()
