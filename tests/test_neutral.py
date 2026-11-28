"""Blueprint neutral y general (T6, clase M).

Los nombres privados se buscan con una lista local fuera del repo (no se escriben
aquí). Esta prueba cubre los restos genéricos del piloto, el script de contrato
configurable y las notas de seguridad de los stacks.
"""

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DISTRIBUTABLE = ("core", "adapters", "tools", "quality-gates", "stacks", "install.sh", "README.md")
LEFTOVERS = ("record_fixtures", "wa.me", "al front", "desde el catálogo", "## Pilotos")
SCRIPT = ROOT / "stacks/node-vite/scripts/check-api-contract.mjs"
NODE = shutil.which("node")


def distributable_files():
    for entry in DISTRIBUTABLE:
        path = ROOT / entry
        for file in ([path] if path.is_file() else sorted(path.rglob("*"))):
            if file.is_file() and "tests" not in file.relative_to(ROOT).parts and file.suffix != ".pyc":
                yield file


class Leftovers(unittest.TestCase):
    def test_sin_restos_del_piloto(self):
        found = [f"{f.relative_to(ROOT)}: {t}" for f in distributable_files()
                 for t in LEFTOVERS if t in f.read_text(encoding="utf-8", errors="replace")]
        self.assertEqual(found, [])


class StackNotes(unittest.TestCase):
    def test_python_valida_secretos_al_arrancar(self):
        self.assertIn("al arrancar", (ROOT / "stacks/python-fastapi/README.md").read_text(encoding="utf-8"))

    def test_node_sin_tokens_en_localstorage(self):
        self.assertIn("localStorage", (ROOT / "stacks/node-vite/README.md").read_text(encoding="utf-8"))


@unittest.skipUnless(NODE, "OMITIDO: node no está instalado")
class CheckApiContract(unittest.TestCase):
    """El archivo de llamadas y la expresión del cliente HTTP se configuran por argumento o variable."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="check api ")
        self.base = Path(self._tmp.name)
        contract = {"paths": {"/items": {"get": {}}, "/items/{id}": {"delete": {}}}}
        (self.base / "openapi.json").write_text(json.dumps(contract))
        (self.base / "client.ts").write_text('http.get("/items");\nhttp.delete(`/items/${id}`);\nhttp.post("/missing");\n')

    def tearDown(self):
        self._tmp.cleanup()

    def run_script(self, *args, env=None):
        return subprocess.run([NODE, str(SCRIPT), *args], cwd=self.base, capture_output=True, text=True,
                              env={**os.environ, **(env or {})})

    def test_por_argumentos(self):
        result = self.run_script(str(self.base / "openapi.json"), "--resources", str(self.base / "client.ts"),
                                 "--call-re", r"\bhttp\.(get|post|put|patch|delete)\(\s*([\"`])((?:\\.|(?!\2).)*)\2")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("POST /missing", result.stderr)
        self.assertNotIn("/items", result.stderr)

    def test_por_variables_de_entorno(self):
        env = {"CONTRACT": str(self.base / "openapi.json"), "API_RESOURCES": str(self.base / "client.ts"),
               "API_CALL_RE": r"\bhttp\.(get|post|put|patch|delete)\(\s*([\"`])((?:\\.|(?!\2).)*)\2"}
        result = self.run_script(env=env)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("POST /missing", result.stderr)

    def test_archivo_de_llamadas_inexistente_termina_con_2(self):
        result = self.run_script(str(self.base / "openapi.json"), "--resources", str(self.base / "no-existe.js"))
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
