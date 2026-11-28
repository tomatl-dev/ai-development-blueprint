"""No quedan marcas ni rutas heredadas en el blueprint ni en un destino instalado (T3, CA18).

Marcas heredadas: {{PROYECTO}}, {{DESCRIPCION}}, {{FECHA}}, <!-- si:api -->,
.plantilla-stack/ y .github/scripts/. Pasan a {{PROJECT}}, {{DESCRIPTION}},
{{DATE}}, <!-- if:api -->, .blueprint/stack/ y .blueprint/tools/.

Sin excepciones desde T4 (spec 0002, CA11): los workflows de los stacks ya no
llaman a las rutas anteriores.
"""

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCANNED = ("core", "adapters", "stacks", "quality-gates", "install.sh")
LEGACY = ("{{PROYECTO}}", "{{DESCRIPCION}}", "{{FECHA}}", "<!-- si:api -->", ".plantilla-stack/", ".github/scripts/")
TEMP_PARTS = {"__pycache__"}


def text_files(root: Path, entries):
    for entry in entries:
        path = root / entry
        candidates = [path] if path.is_file() else sorted(p for p in path.rglob("*") if p.is_file())
        for candidate in candidates:
            if candidate.is_symlink() or TEMP_PARTS & set(candidate.parts) or candidate.suffix == ".pyc":
                continue
            yield candidate


def findings(root: Path, entries):
    found = []
    for path in text_files(root, entries):
        rel = path.relative_to(root).as_posix()
        text = path.read_text(encoding="utf-8", errors="replace")
        found += [f"{rel}: {marker}" for marker in LEGACY if marker in text]
    return found


class LegacyMarkers(unittest.TestCase):
    def test_blueprint_sin_marcas_heredadas(self):
        found = findings(ROOT, SCANNED)
        self.assertEqual(found, [], "Quedan marcas o rutas heredadas:\n" + "\n".join(found))

    def test_plantillas_con_marcas_nuevas(self):
        agents = (ROOT / "core/AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("{{PROJECT}}", agents)
        self.assertIn("{{DESCRIPTION}}", agents)
        self.assertIn("<!-- if:api -->", agents)
        adr = (ROOT / "core/docs/adr/0001-adopt-this-methodology.md").read_text(encoding="utf-8")
        self.assertIn("- **Fecha:** {{DATE}}\n", adr, "La plantilla del ADR conserva su fecha (P3)")

    def test_destino_instalado_sin_marcas_heredadas(self):
        for stack in ("python-fastapi", "node-vite"):
            with self.subTest(stack), tempfile.TemporaryDirectory(prefix="legacy markers ") as tmp:
                work = Path(tmp)
                cwd = work / "cwd"
                cwd.mkdir()
                dest = work / "mi proyecto"
                result = subprocess.run(
                    ["bash", str(ROOT / "install.sh"), "--stack", stack, str(dest), "Proyecto de prueba", "Una frase"],
                    cwd=cwd, capture_output=True, text=True, env={**os.environ, "TMPDIR": tmp},
                )
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                found = findings(dest, ["."])
                self.assertEqual(found, [], "Quedan marcas o rutas heredadas en el destino:\n" + "\n".join(found))
                shutil.rmtree(dest, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
