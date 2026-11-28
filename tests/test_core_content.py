"""Contenido del core (T5, clase M): plantillas, DoR y DoD, y adaptadores.

Criterios en docs/IMPLEMENTATION_PLAN.md, T5. El AGENTS.md instalado (< 150 líneas)
y el adaptador de Cursor en una instalación real se prueban en test_install.py.
"""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "core"


def text(rel: str) -> str:
    path = CORE / rel
    if not path.is_file():
        raise AssertionError(f"Falta core/{rel}")
    return path.read_text(encoding="utf-8")


class Prd(unittest.TestCase):
    """Criterio 1: PRD de una página, enlazado desde el índice y AGENTS.md."""

    def test_plantilla_de_una_pagina(self):
        prd = text("docs/prd.md")
        self.assertLess(len(prd.splitlines()), 60)
        for section in ("## Problema", "## Usuarios", "## Objetivos y métricas", "## Alcance", "## Requisitos", "## Riesgos"):
            self.assertIn(section, prd)
        self.assertIn("{{PROJECT}}", prd)

    def test_enlazado_desde_indice_y_agents(self):
        self.assertIn("(prd.md)", text("docs/README.md"))
        self.assertIn("docs/prd.md", text("AGENTS.md"))


class SpecAndPr(unittest.TestCase):
    """Criterio 2: spec con plan y tareas; PR con clase y test en rojo."""

    def test_spec_con_plan_y_tareas(self):
        spec = text("docs/specs/0000-template.md")
        self.assertIn("## Plan y tareas", spec)
        self.assertRegex(spec, r"\| *# *\| *Tarea *\|")

    def test_pr_con_clase_y_test_en_rojo(self):
        pr = text(".github/pull_request_template.md")
        self.assertIn("**Clase:**", pr)
        self.assertIn("**Test en rojo:**", pr)


class DorDod(unittest.TestCase):
    """Criterio 3: CONTRIBUTING es la única fuente de DoR y DoD por clase."""

    def test_tabla_por_clase(self):
        contributing = text("CONTRIBUTING.md")
        self.assertIn("Definition of Ready", contributing)
        self.assertIn("Definition of Done", contributing)
        for cls in ("**S", "**M", "**L"):
            self.assertRegex(contributing, rf"(?m)^\| {re.escape(cls)}")

    def test_prs_encadenados_y_rama_sin_proteccion(self):
        contributing = text("CONTRIBUTING.md").lower()
        self.assertIn("prs encadenados", contributing)
        self.assertIn("no se puede proteger", contributing)

    def test_agents_enlaza_sin_copiar(self):
        agents = text("AGENTS.md")
        self.assertIn("CONTRIBUTING.md", agents)
        self.assertNotIn("Definition of Ready", agents, "La DoR vive en CONTRIBUTING; AGENTS.md solo la enlaza")
        self.assertNotRegex(agents, r"(?m)^\| \*\*[SML]")


class Changelog(unittest.TestCase):
    """Criterio 4: Keep a Changelog sin CalVer impuesto."""

    def test_sin_calver_impuesto(self):
        for rel in ("CHANGELOG.md", "CONTRIBUTING.md"):
            with self.subTest(rel):
                self.assertNotIn("CalVer", text(rel))
                self.assertNotIn("AAAA.MM.DD", text(rel))
        self.assertIn("Keep a Changelog", text("CHANGELOG.md"))


class Adapters(unittest.TestCase):
    """Criterio 5: Cursor nativo (sin adaptador); Copilot con adaptador sin validar."""

    def test_sin_adaptador_de_cursor(self):
        self.assertFalse((ROOT / "adapters/cursor").exists())
        self.assertTrue((ROOT / "adapters/copilot/.github/copilot-instructions.md").is_file())

    def test_tabla_de_compatibilidad(self):
        for path in (ROOT / "README.md", ROOT / "docs/ARCHITECTURE.md"):
            with self.subTest(path.name):
                rows = {m.group(1): m.group(0) for m in re.finditer(r"(?m)^\| \*\*([^*]+)\*\* \|.*$", path.read_text(encoding="utf-8"))}
                self.assertIn("Nativo", rows.get("Cursor", ""))
                self.assertIn("Sin validar", rows.get("Cursor", ""))
                self.assertIn("Adaptador", rows.get("GitHub Copilot", ""))
                self.assertIn("parcial", rows.get("GitHub Copilot", ""))


if __name__ == "__main__":
    unittest.main()
