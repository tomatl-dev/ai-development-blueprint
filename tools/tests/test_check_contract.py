"""Pruebas de check-contract.sh (spec 0002 §3: estados, códigos y marcas).

Compara el contrato del commit base con el del commit head (no con el árbol de
trabajo). Estados: APROBADO, NO APLICA y OMITIDO (0), FALLÓ (1), uso (2) y
NO EJECUTADO (3).
"""

import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _gitrepo import TOOLS, GitRepo  # noqa: E402

SCRIPT = TOOLS / "check-contract.sh"
CONTRACT = "docs/contract/openapi.json"


def openapi(fields: list[str]) -> str:
    schema = {"type": "object", "properties": {f: {"type": "string"} for f in fields}, "required": fields}
    ok = {"200": {"content": {"application/json": {"schema": schema}}}}
    return json.dumps({"openapi": "3.1.0", "paths": {"/items": {"get": {"responses": ok}}}})


def last_line(result) -> str:
    lines = result.stdout.strip().splitlines()
    return lines[-1] if lines else ""


class CheckContract(unittest.TestCase):
    def setUp(self):
        self.repo = GitRepo()

    def tearDown(self):
        self.repo.close()

    def check(self, base, *args):
        return self.repo.run(SCRIPT, base, "HEAD", *args)

    def assertState(self, result, code: int, state: str):
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        self.assertEqual(last_line(result), f"Resultado: {state}", result.stdout)

    def test_cambio_compatible_aprobado(self):
        base = self.repo.commit("inicio", {CONTRACT: openapi(["id"])})
        self.repo.commit("feat: agrega name", {CONTRACT: openapi(["id", "name"])})
        self.assertState(self.check(base), 0, "APROBADO")

    def test_cambio_que_rompe_falla(self):
        base = self.repo.commit("inicio", {CONTRACT: openapi(["id", "name"])})
        self.repo.commit("feat: quita name", {CONTRACT: openapi(["id"])})
        result = self.check(base)
        self.assertState(result, 1, "FALLÓ")
        self.assertIn("name", result.stdout)
        self.assertIn("::error::", result.stdout)

    def test_compara_head_y_no_el_arbol_de_trabajo(self):
        base = self.repo.commit("inicio", {CONTRACT: openapi(["id", "name"])})
        self.repo.commit("feat: agrega", {CONTRACT: openapi(["id", "name", "extra"])})
        self.repo.write(CONTRACT, openapi(["id"]))  # cambio sin commitear que rompería
        self.assertState(self.check(base), 0, "APROBADO")

    def test_marca_con_motivo_omite_con_aviso(self):
        base = self.repo.commit("inicio", {CONTRACT: openapi(["id", "name"])})
        sha = self.repo.commit("feat: quita name [breaking-contract: cliente migrado]", {CONTRACT: openapi(["id"])})
        result = self.check(base)
        self.assertState(result, 0, "OMITIDO")
        warning = [l for l in result.stdout.splitlines() if l.startswith("::warning::")]
        self.assertTrue(warning, result.stdout)
        self.assertIn("cliente migrado", warning[0])
        self.assertIn(sha[:7], warning[0])

    def test_marca_sin_motivo_no_omite(self):
        base = self.repo.commit("inicio", {CONTRACT: openapi(["id", "name"])})
        self.repo.commit("feat: quita name [breaking-contract]", {CONTRACT: openapi(["id"])})
        result = self.check(base)
        self.assertState(result, 1, "FALLÓ")
        self.assertIn("sin motivo", result.stdout)

    def test_marca_anterior_ya_no_omite_y_sugiere_la_nueva(self):
        base = self.repo.commit("inicio", {CONTRACT: openapi(["id", "name"])})
        self.repo.commit("feat: quita name [rompe contrato]", {CONTRACT: openapi(["id"])})
        result = self.check(base)
        self.assertState(result, 1, "FALLÓ")
        self.assertIn("[breaking-contract: <motivo>]", result.stdout)

    def test_base_sin_contrato_no_aplica(self):
        base = self.repo.commit("inicio", {"README.md": "hola\n"})
        self.repo.commit("feat: contrato", {CONTRACT: openapi(["id"])})
        result = self.check(base)
        self.assertState(result, 0, "NO APLICA")
        self.assertIn("::notice::", result.stdout)

    def test_sin_commit_base_no_ejecutado(self):
        self.repo.commit("inicio", {CONTRACT: openapi(["id"])})
        for base in ("", "0" * 40, "f" * 40):
            with self.subTest(base=base):
                result = self.check(base)
                self.assertState(result, 3, "NO EJECUTADO")
                self.assertIn("::error::", result.stdout)

    def test_head_sin_contrato_no_ejecutado(self):
        base = self.repo.commit("inicio", {CONTRACT: openapi(["id"])})
        self.repo.git("rm", "-q", CONTRACT)
        self.repo.commit("quita el contrato")
        self.assertState(self.check(base), 3, "NO EJECUTADO")

    def test_json_invalido_no_ejecutado(self):
        base = self.repo.commit("inicio", {CONTRACT: openapi(["id"])})
        self.repo.commit("rompe el json", {CONTRACT: "{no es json"})
        result = self.check(base)
        self.assertState(result, 3, "NO EJECUTADO")
        self.assertNotIn("Traceback", result.stdout + result.stderr)

    def test_sin_python_no_ejecutado(self):
        base = self.repo.commit("inicio", {CONTRACT: openapi(["id", "name"])})
        self.repo.commit("feat: quita name", {CONTRACT: openapi(["id"])})
        bin_dir = self.repo.path / ".bin sin python"
        bin_dir.mkdir()
        for name in ("git", "mktemp", "rm", "cat", "dirname", "grep", "sed", "head", "cut", "tr"):
            found = shutil.which(name)
            if found:
                (bin_dir / name).symlink_to(found)
        env = {**self.repo.env, "PATH": str(bin_dir)}
        result = subprocess.run([shutil.which("bash"), str(SCRIPT), base, "HEAD"], cwd=self.repo.path, env=env, capture_output=True, text=True)
        self.assertState(result, 3, "NO EJECUTADO")
        self.assertIn("python3", result.stdout)

    def test_uso_incorrecto_codigo_2(self):
        self.assertEqual(self.repo.run(SCRIPT).returncode, 2)
        self.assertEqual(self.repo.run(SCRIPT, "a", "b", "c", "d").returncode, 2)


if __name__ == "__main__":
    unittest.main()
