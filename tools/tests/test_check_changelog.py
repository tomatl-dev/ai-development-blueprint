"""Pruebas de check-changelog.sh (spec 0002 §3: estados, códigos y marcas).

Estados: APROBADO y NO APLICA (0), OMITIDO (0, con ::warning::), FALLÓ (1),
uso incorrecto (2) y NO EJECUTADO (3). La última línea es «Resultado: <ESTADO>».
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _gitrepo import TOOLS, GitRepo  # noqa: E402

SCRIPT = TOOLS / "check-changelog.sh"
CODE = r"^src/"


def last_line(result) -> str:
    lines = result.stdout.strip().splitlines()
    return lines[-1] if lines else ""


class CheckChangelog(unittest.TestCase):
    def setUp(self):
        self.repo = GitRepo()
        self.base = self.repo.commit("inicio", {"src/app.py": "x = 1\n", "CHANGELOG.md": "# Changelog\n\n- inicio\n"})

    def tearDown(self):
        self.repo.close()

    def check(self, *args):
        return self.repo.run(SCRIPT, *args)

    def assertState(self, result, code: int, state: str):
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        self.assertEqual(last_line(result), f"Resultado: {state}", result.stdout)

    # --- APROBADO y FALLÓ -------------------------------------------------

    def test_codigo_con_changelog_aprobado(self):
        self.repo.commit("feat: cambio", {"src/app.py": "x = 2\n", "CHANGELOG.md": "# Changelog\n\n- inicio\n- cambio\n"})
        self.assertState(self.check(self.base, "HEAD", CODE), 0, "APROBADO")

    def test_codigo_sin_changelog_falla(self):
        self.repo.commit("feat: cambio", {"src/app.py": "x = 2\n"})
        result = self.check(self.base, "HEAD", CODE)
        self.assertState(result, 1, "FALLÓ")
        self.assertIn("::error::", result.stdout)
        self.assertIn("src/app.py", result.stdout)

    def test_changelog_que_solo_borra_lineas_falla(self):
        self.repo.commit("feat: cambio", {"src/app.py": "x = 2\n", "CHANGELOG.md": "# Changelog\n"})
        self.assertState(self.check(self.base, "HEAD", CODE), 1, "FALLÓ")

    # --- NO APLICA ----------------------------------------------------------

    def test_sin_cambios_de_codigo_no_aplica(self):
        self.repo.commit("docs: texto", {"README.md": "hola\n"})
        result = self.check(self.base, "HEAD", CODE)
        self.assertState(result, 0, "NO APLICA")
        self.assertIn("::notice::", result.stdout)

    # --- NO EJECUTADO y uso -------------------------------------------------

    def test_sin_commit_base_no_ejecutado(self):
        self.repo.commit("feat: cambio", {"src/app.py": "x = 2\n"})
        for base in ("", "0" * 40, "f" * 40):
            with self.subTest(base=base):
                result = self.check(base, "HEAD", CODE)
                self.assertState(result, 3, "NO EJECUTADO")
                self.assertIn("::error::", result.stdout)

    def test_head_inexistente_no_ejecutado(self):
        self.assertState(self.check(self.base, "e" * 40, CODE), 3, "NO EJECUTADO")

    def test_uso_incorrecto_codigo_2(self):
        for args in ((), ("solo-base",), (self.base, "HEAD", CODE, "sobra")):
            with self.subTest(args=args):
                self.assertEqual(self.check(*args).returncode, 2)

    # --- Marcas -------------------------------------------------------------

    def test_marca_con_motivo_omite_con_aviso(self):
        sha = self.repo.commit("refactor: mueve código [skip-changelog: refactor interno]", {"src/app.py": "x = 2\n"})
        result = self.check(self.base, "HEAD", CODE)
        self.assertState(result, 0, "OMITIDO")
        warning = [l for l in result.stdout.splitlines() if l.startswith("::warning::")]
        self.assertTrue(warning, result.stdout)
        self.assertIn("refactor interno", warning[0])
        self.assertIn(sha[:7], warning[0])

    def test_marca_sin_motivo_no_omite(self):
        for message in ("refactor [skip-changelog]", "refactor [skip-changelog:]", "refactor [skip-changelog:   ]"):
            with self.subTest(message=message):
                repo = GitRepo()
                try:
                    base = repo.commit("inicio", {"src/app.py": "x = 1\n", "CHANGELOG.md": "# C\n"})
                    repo.commit(message, {"src/app.py": "x = 2\n"})
                    result = repo.run(SCRIPT, base, "HEAD", CODE)
                    self.assertState(result, 1, "FALLÓ")
                    self.assertIn("sin motivo", result.stdout)
                finally:
                    repo.close()

    def test_marca_anterior_ya_no_omite_y_sugiere_la_nueva(self):
        self.repo.commit("refactor: interno [sin changelog]", {"src/app.py": "x = 2\n"})
        result = self.check(self.base, "HEAD", CODE)
        self.assertState(result, 1, "FALLÓ")
        self.assertIn("[skip-changelog: <motivo>]", result.stdout)

    # --- Base que avanzó después de crear la rama (merge-base) ----------------

    def branch_from_base(self, base_commits: list[tuple[str, dict[str, str]]], branch_files: dict[str, str]) -> str:
        """Crea la rama en self.base, avanza main con base_commits y deja la rama con branch_files.

        Devuelve la punta de main, que es lo que GitHub da como `pull_request.base.sha`.
        """
        self.repo.git("switch", "-q", "-c", "feature")
        self.repo.commit("cambio de la rama", branch_files)
        self.repo.git("switch", "-q", "main")
        for message, files in base_commits:
            self.repo.commit(message, files)
        tip = self.repo.git("rev-parse", "HEAD")
        self.repo.git("switch", "-q", "feature")
        return tip

    def test_base_que_avanzo_no_da_aprobado_falso(self):
        # La base liberó una versión y quitó una línea del CHANGELOG; la rama cambia código sin CHANGELOG.
        # Contra la punta de la base, esa línea parece agregada por la rama.
        tip = self.branch_from_base(
            [("chore(release): v1", {"CHANGELOG.md": "# Changelog\n\n## [1.0.0] - inicio\n"})],
            {"src/app.py": "x = 2\n"},
        )
        result = self.check(tip, "HEAD", CODE)
        self.assertState(result, 1, "FALLÓ")
        self.assertIn("punto donde nace la rama", result.stdout)

    def test_base_que_avanzo_no_da_fallo_falso(self):
        # La base cambió código con su CHANGELOG; la rama solo cambia documentación.
        tip = self.branch_from_base(
            [("feat: otro", {"src/otro.py": "y = 1\n", "CHANGELOG.md": "# Changelog\n\n- inicio\n- otro\n"})],
            {"docs/a.md": "texto\n"},
        )
        self.assertState(self.check(tip, "HEAD", CODE), 0, "NO APLICA")

    def test_base_que_avanzo_aprueba_el_changelog_de_la_rama(self):
        tip = self.branch_from_base(
            [("feat: otro", {"src/otro.py": "y = 1\n", "CHANGELOG.md": "# Changelog\n\n- inicio\n- otro\n"})],
            {"src/app.py": "x = 2\n", "CHANGELOG.md": "# Changelog\n\n- inicio\n- cambio\n"},
        )
        self.assertState(self.check(tip, "HEAD", CODE), 0, "APROBADO")

    def test_base_ancestro_de_head_no_avisa(self):
        self.repo.commit("feat: cambio", {"src/app.py": "x = 2\n"})
        result = self.check(self.base, "HEAD", CODE)
        self.assertNotIn("punto donde nace la rama", result.stdout)

    def test_sin_ancestro_comun_no_ejecutado(self):
        self.repo.git("switch", "-q", "--orphan", "otra")
        other = self.repo.commit("otra historia", {"src/otra.py": "z = 1\n"})
        self.repo.git("switch", "-q", "-f", "main")
        result = self.check(other, "HEAD", CODE)
        self.assertState(result, 3, "NO EJECUTADO")
        self.assertIn("ancestro común", result.stdout)

    # --- Rutas de código sin stack (P3) -------------------------------------

    def test_sin_expresion_cuenta_como_codigo_todo_salvo_docs(self):
        cases = {
            "script sin CHANGELOG": ({"scripts/x.sh": "echo\n"}, 1, "FALLÓ"),
            "solo docs": ({"docs/a.md": "texto\n"}, 0, "NO APLICA"),
            "solo un .md en la raíz": ({"NOTAS.md": "texto\n"}, 0, "NO APLICA"),
            "solo el CHANGELOG": ({"CHANGELOG.md": "# Changelog\n\n- inicio\n- otra\n"}, 0, "NO APLICA"),
        }
        for label, (files, code, state) in cases.items():
            for args in ((), ("",)):
                with self.subTest(label, expresion=args):
                    repo = GitRepo()
                    try:
                        base = repo.commit("inicio", {"src/app.py": "x = 1\n", "CHANGELOG.md": "# Changelog\n\n- inicio\n"})
                        repo.commit("cambio", files)
                        self.assertState(repo.run(SCRIPT, base, "HEAD", *args), code, state)
                    finally:
                        repo.close()


if __name__ == "__main__":
    unittest.main()
