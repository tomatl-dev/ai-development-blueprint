"""tools/maturity.py: autoauditoría de madurez 0-5 de un proyecto (ROADMAP v0.2.0, clase M).

Criterios de aceptación:
- CA1. Evalúa las 8 categorías de la lista rápida del README, cada una con puntaje y evidencia.
- CA2. Escala honesta: 0 no existe; 1 existe solo la plantilla o el esqueleto; 3 se usa (hay
  contenido propio); 5 además el CI lo hace cumplir. Nunca da 5 sin evidencia en un workflow.
  El 2 y el 4 quedan para el criterio de una persona.
- CA3. Un `.env` versionado en git deja Seguridad en 0, aunque haya escaneo de secretos.
- CA4. Lo que no se puede ver desde el repo (rama protegida, configuración global del
  asistente, vulnerabilidades actuales) sale en «Revisar a mano», nunca como aprobado.
- CA5. Salida en Markdown por defecto y en JSON con --json. Sin un directorio válido: código 2.
- CA6. Solo lee: no modifica nada del proyecto auditado. Solo biblioteca estándar.
- CA7. Reconoce la estructura en español de instalaciones anteriores: docs/sesiones/,
  docs/contrato/, plantillas «plantilla» y el ADR de adopción «NNNN-adoptar-…».
"""

import json
import subprocess
import sys
import unittest

from _gitrepo import TOOLS, GitRepo

TOOL = TOOLS / "maturity.py"
CATEGORIES = ("agents", "adr", "specs", "contract", "tests", "ci", "security", "sessions")
ENV_NAME = ".env"


class Maturity(unittest.TestCase):
    def setUp(self):
        self.repo = GitRepo()

    def tearDown(self):
        self.repo.close()

    def audit(self, *extra):
        return subprocess.run([sys.executable, str(TOOL), *extra, str(self.repo.path)], capture_output=True, text=True, timeout=60)

    def scores(self):
        result = self.audit("--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        return {c["id"]: c for c in data["categories"]}, data

    def full_project(self):
        w = self.repo.write
        w("AGENTS.md", "# Reglas\n\nUsa pytest. Nunca leas secretos.\n")
        w("CLAUDE.md", "@AGENTS.md\n")
        w("docs/adr/0000-template.md", "plantilla\n")
        w("docs/adr/0001-adopt-this-methodology.md", "adopción\n")
        w("docs/adr/0002-usar-postgres.md", "decisión propia\n")
        w("docs/specs/0000-template.md", "plantilla\n")
        w("docs/specs/0001-login.md", "spec propia\n")
        w("docs/contract/openapi.json", "{}\n")
        w("tests/test_app.py", "def test_x():\n    assert True\n")
        w("docs/sessions/README.md", "cómo\n")
        w("docs/sessions/template.md", "plantilla\n")
        w("docs/sessions/2026-12-01-algo.md", "sesión real\n")
        w(".gitignore", f"{ENV_NAME}\n{ENV_NAME}.*\n")
        w(".github/workflows/ci.yml", "jobs:\n  t:\n    steps:\n      - run: ruff check .\n      - run: pytest\n      - run: pip-audit\n")
        w(".github/workflows/quality-gates.yml", "jobs:\n  s:\n    steps:\n      - run: .blueprint/tools/check-secrets.sh\n"
          "      - run: .blueprint/tools/check-changelog.sh a b\n      - run: .blueprint/tools/check-contract.sh a b\n")
        w("CHANGELOG.md", "# Changelog\n")

    def test_ca1_ocho_categorias_con_evidencia(self):
        cats, _ = self.scores()
        self.assertEqual(tuple(cats), CATEGORIES)
        for cat in cats.values():
            self.assertIn(cat["score"], (0, 1, 3, 5))
            self.assertTrue(cat["evidence"], cat["id"])

    def test_ca2_proyecto_vacio_todo_en_0(self):
        cats, data = self.scores()
        self.assertEqual({c["score"] for c in cats.values()}, {0})
        self.assertEqual(data["average"], 0)

    def test_ca2_plantillas_dan_1(self):
        w = self.repo.write
        w("AGENTS.md", "# Reglas\n\n<!-- stack, comandos -->\n")
        w("docs/adr/0000-template.md", "plantilla\n")
        w("docs/adr/0001-adopt-this-methodology.md", "adopción\n")
        w("docs/specs/0000-template.md", "plantilla\n")
        w("docs/sessions/template.md", "plantilla\n")
        cats, _ = self.scores()
        for cid in ("agents", "adr", "specs", "sessions"):
            self.assertEqual(cats[cid]["score"], 1, cats[cid])

    def test_ca2_contenido_propio_da_3_y_ci_da_5(self):
        self.full_project()
        cats, data = self.scores()
        for cid in ("contract", "tests", "ci", "security"):
            self.assertEqual(cats[cid]["score"], 5, cats[cid])
        for cid in ("agents", "adr", "specs", "sessions"):
            self.assertEqual(cats[cid]["score"], 3, cats[cid])
        self.assertGreater(data["average"], 3)

    def test_ca2_sin_ci_no_hay_5(self):
        self.full_project()
        for wf in (".github/workflows/ci.yml", ".github/workflows/quality-gates.yml"):
            (self.repo.path / wf).unlink()
        cats, _ = self.scores()
        self.assertNotIn(5, {c["score"] for c in cats.values()})
        self.assertEqual(cats["ci"]["score"], 0)

    def test_ca3_env_versionado_deja_seguridad_en_0(self):
        self.full_project()
        self.repo.write(ENV_NAME, "TOKEN=valor-de-prueba\n")
        self.repo.git("add", "-f", ENV_NAME)
        self.repo.git("commit", "-q", "-m", "x")
        cats, _ = self.scores()
        self.assertEqual(cats["security"]["score"], 0)
        self.assertIn(ENV_NAME, " ".join(cats["security"]["evidence"]))
        self.assertNotIn("valor-de-prueba", self.audit().stdout + self.audit("--json").stdout)

    def test_ca4_revisar_a_mano(self):
        _, data = self.scores()
        manual = " ".join(data["manual"]).lower()
        for term in ("protegida", "configuración global", "vulnerabilidades"):
            self.assertIn(term, manual)
        md = self.audit().stdout
        self.assertIn("Revisar a mano", md)

    def test_ca5_markdown_json_y_errores(self):
        md = self.audit()
        self.assertEqual(md.returncode, 0)
        self.assertIn("| Categoría | Puntaje | Evidencia |", md.stdout)
        result = subprocess.run([sys.executable, str(TOOL), str(self.repo.path / "no existe")], capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertTrue(result.stderr)
        result = subprocess.run([sys.executable, str(TOOL)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)

    def test_ca7_reconoce_la_estructura_en_espanol(self):
        """CA7: proyectos instalados con versiones que usaban nombres en español (sesiones/,
        contrato/, plantilla, ADR «adoptar-…»). Hallazgo al actualizar un proyecto real."""
        w = self.repo.write
        w("docs/sesiones/2026-11-20-primera.md", "sesión real\n")
        w("docs/sesiones/plantilla.md", "plantilla\n")
        w("docs/adr/0000-plantilla.md", "plantilla\n")
        w("docs/adr/0010-adoptar-ai-development-blueprint.md", "adopción\n")
        w("docs/contrato/README.md", "cómo\n")
        cats, _ = self.scores()
        self.assertEqual(cats["sessions"]["score"], 3, cats["sessions"])
        self.assertIn("docs/sesiones/", " ".join(cats["sessions"]["evidence"]))
        self.assertEqual(cats["adr"]["score"], 1, "El ADR de adopción no cuenta como propio")
        self.assertEqual(cats["contract"]["score"], 1, cats["contract"])
        w("docs/adr/0002-usar-postgres.md", "decisión propia\n")
        cats, _ = self.scores()
        self.assertEqual(cats["adr"]["score"], 3)

    def test_ca6_solo_lee(self):
        self.full_project()
        before = sorted((p.relative_to(self.repo.path).as_posix(), p.stat().st_mtime_ns)
                        for p in self.repo.path.rglob("*") if ".git" not in p.parts)
        self.audit()
        self.audit("--json")
        after = sorted((p.relative_to(self.repo.path).as_posix(), p.stat().st_mtime_ns)
                       for p in self.repo.path.rglob("*") if ".git" not in p.parts)
        self.assertEqual(before, after)
        imports = [line for line in TOOL.read_text().splitlines() if line.startswith(("import ", "from "))]
        allowed = {"argparse", "json", "re", "subprocess", "sys", "pathlib", "__future__"}
        for line in imports:
            self.assertIn(line.split()[1].split(".")[0], allowed, line)


if __name__ == "__main__":
    unittest.main()
