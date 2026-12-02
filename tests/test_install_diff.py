"""install.sh --diff: actualizar un proyecto ya instalado (spec 0005: CA1-CA8).

Cada prueba instala la versión actual en un destino temporal, lo modifica como lo haría
un proyecto real y compara la salida de --diff.
"""

import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INSTALL = ROOT / "install.sh"
VERSION = (ROOT / "VERSION").read_text().strip()
GIT_ENV = {"GIT_AUTHOR_NAME": "Test", "GIT_AUTHOR_EMAIL": "test@example.invalid",
           "GIT_COMMITTER_NAME": "Test", "GIT_COMMITTER_EMAIL": "test@example.invalid"}
# Nombres de instalaciones anteriores vistos en un proyecto real (spec 0005 §3).
OLD_NAMES = {
    "docs/sessions/template.md": "docs/sesiones/plantilla.md",
    "docs/sessions": "docs/sesiones",
    "docs/architecture.md": "docs/arquitectura.md",
    "docs/glossary.md": "docs/glosario.md",
    "docs/modules.md": "docs/modulos.md",
    "docs/backlog.md": "docs/pendientes.md",
    "docs/contract": "docs/contrato",
    "docs/integrations": "docs/integraciones",
    "docs/operations": "docs/operacion",
    "docs/adr/0000-template.md": "docs/adr/0000-plantilla.md",
    "docs/specs/0000-template.md": "docs/specs/0000-plantilla.md",
    "docs/adr/0001-adopt-this-methodology.md": "docs/adr/0010-adoptar-ai-development-blueprint.md",
}


def move_to_old_names(dest: Path) -> None:
    """Renombra a los nombres anteriores; si la carpeta anterior ya existe, mueve su contenido."""
    for current, old in OLD_NAMES.items():
        src, dst = dest / current, dest / old
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.is_dir() and dst.is_dir():
            for child in src.iterdir():
                shutil.move(str(child), str(dst / child.name))
            src.rmdir()
        else:
            shutil.move(str(src), str(dst))


def section(output: str, title: str) -> list[str]:
    """Elementos de una sección «Título (N):» del reporte."""
    match = re.search(rf"^{re.escape(title)} \((\d+)\):\n((?:  .*\n)*)", output, re.M)
    if not match:
        raise AssertionError(f"No está la sección «{title}» en:\n{output}")
    return [line.strip() for line in match.group(2).splitlines()]


class DiffBase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="install diff ")
        self.base = Path(self._tmp.name)
        self.dest = self.base / "proyecto"

    def tearDown(self):
        self._tmp.cleanup()

    def run_install(self, *args):
        return subprocess.run(["bash", str(INSTALL), *args], capture_output=True, text=True,
                              env={**os.environ, **GIT_ENV}, timeout=120)

    def install(self, *options):
        result = self.run_install(*options, str(self.dest), "Demo", "Proyecto de prueba")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def diff(self, *options):
        return self.run_install("--diff", *options, str(self.dest))

    def snapshot(self):
        return sorted((p.relative_to(self.dest).as_posix(), p.stat().st_mtime_ns, p.read_bytes())
                      for p in self.dest.rglob("*") if p.is_file())


class Diff(DiffBase):
    def test_ca6_recien_instalado_todo_al_dia(self):
        self.install()
        result = self.diff()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("no se escribió nada", result.stdout)
        self.assertEqual(section(result.stdout, "Nuevos"), [])
        self.assertEqual(section(result.stdout, "Actualizables"), [])
        self.assertEqual(section(result.stdout, "Del proyecto"), [],
                         "Sin <nombre>, se recupera de AGENTS.md: las plantillas sin tocar no son diferencias")
        self.assertIn("Nombre y descripción: tomados de AGENTS.md", result.stdout)
        self.assertIn(f"Versión instalada: {VERSION} · disponible: {VERSION}", result.stdout)

    def test_ca6_sin_instalacion_previa_y_uso_incorrecto(self):
        self.dest.mkdir()
        result = self.diff()
        self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
        self.assertIn("instala primero", result.stderr)
        self.install()
        for extra in (["--dry-run"], ["--update-gitignore"]):
            with self.subTest(extra):
                self.assertEqual(self.diff(*extra).returncode, 2)

    def test_ca1_solo_lee(self):
        self.install("--stack", "python-fastapi")
        (self.dest / ".blueprint/tools/gate-lib.sh").write_text("# cambiado\n")
        (self.dest / "AGENTS.md").write_text("# Reglas propias\n")
        before = self.snapshot()
        result = self.diff()
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertEqual(self.snapshot(), before)

    def test_ca2_opciones_de_la_instalacion_registrada(self):
        self.install("--stack", "python-fastapi", "--no-api", "--adapters", "claude")
        result = self.diff()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("Adaptadores: claude · Stack: python-fastapi · API: no", result.stdout)
        self.assertIn("tomadas de .blueprint/version", result.stdout)
        result = self.diff("--stack", "node-vite")
        self.assertIn("Stack: node-vite", result.stdout)
        self.assertIn("--stack node-vite (registrada: python-fastapi)", result.stdout)
        self.assertTrue(any(item.startswith(".blueprint/stack/") for item in section(result.stdout, "Nuevos")))

    def test_ca3_ca7_nombres_anteriores_sin_duplicados(self):
        """El caso real: una instalación con los nombres en español no recibe duplicados."""
        self.install("--stack", "python-fastapi")
        move_to_old_names(self.dest)
        result = self.diff()
        self.assertEqual(section(result.stdout, "Nuevos"), [])
        # Las skills se instalaron antes del cambio de nombres: se proponen ya adaptadas (spec 0005 §12).
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertEqual(sorted(section(result.stdout, "Actualizables")),
                         [".claude/skills/close-session/SKILL.md", ".claude/skills/new-adr/SKILL.md", ".claude/skills/new-spec/SKILL.md"])
        self.assertIn("+2. **Escribe** `docs/sesiones/", result.stdout)
        renamed = section(result.stdout, "Con otro nombre")
        self.assertIn("docs/sessions/README.md → docs/sesiones/", renamed)
        self.assertIn("docs/architecture.md → docs/arquitectura.md", renamed)
        self.assertIn("docs/adr/0001-adopt-this-methodology.md → docs/adr/0010-adoptar-ai-development-blueprint.md", renamed)

    def test_ca4_actualizable_y_del_proyecto(self):
        self.install()
        tool = self.dest / ".blueprint/tools/gate-lib.sh"
        tool.write_text(tool.read_text() + "# versión vieja\n")
        (self.dest / "AGENTS.md").write_text("# Reglas propias del proyecto\n")
        result = self.diff()
        self.assertEqual(result.returncode, 1)
        self.assertIn(".blueprint/tools/gate-lib.sh", section(result.stdout, "Actualizables"))
        self.assertIn("AGENTS.md", section(result.stdout, "Del proyecto"))
        self.assertIn("--- a/.blueprint/tools/gate-lib.sh", result.stdout)
        self.assertIn("-# versión vieja", result.stdout)
        self.assertIn(f'cp "{ROOT}/tools/gate-lib.sh" ".blueprint/tools/gate-lib.sh"', result.stdout)
        self.assertNotIn("--- a/AGENTS.md", result.stdout, "Los documentos del proyecto no se comparan")

    def test_ca5_workflow_ignora_code_paths_del_proyecto(self):
        self.install("--stack", "python-fastapi")
        workflow = self.dest / ".github/workflows/quality-gates.yml"
        text = workflow.read_text()
        text = re.sub(r"(?m)^  CODE_PATHS: '.*'$", "  CODE_PATHS: '^(mi_codigo/)'", text)
        text = re.sub(r"actions/checkout@[0-9a-f]{40} # v[\d.]+", "actions/checkout@" + "a" * 40 + " # v4.4.0", text, count=1)
        workflow.write_text(text)
        result = self.diff()
        self.assertEqual(result.returncode, 1)
        self.assertIn(".github/workflows/quality-gates.yml", section(result.stdout, "Actualizables"))
        diff_text = result.stdout.split("--- a/.github/workflows/quality-gates.yml", 1)[1]
        self.assertIn("-      - uses: actions/checkout@" + "a" * 40, diff_text)
        self.assertNotIn("CODE_PATHS", diff_text, "El CODE_PATHS del proyecto no es una diferencia")

    def test_ejemplos_del_stack_borrados_no_son_nuevos(self):
        """Uso real: los ejemplos de .blueprint/stack/ se revisan y se borran (README)."""
        self.install("--stack", "python-fastapi")
        shutil.rmtree(self.dest / ".blueprint/stack")
        result = self.diff()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(section(result.stdout, "Nuevos"), [])
        self.assertIn("Ejemplos del stack: no están en el proyecto", result.stdout)

    def test_workflow_conserva_la_ruta_del_contrato(self):
        """Uso real: el proyecto apunta el gate de contrato a su propia ruta."""
        self.install("--stack", "python-fastapi")
        workflow = self.dest / ".github/workflows/quality-gates.yml"
        text = workflow.read_text()
        new_text = re.sub(r'(check-contract\.sh "\$BASE" "\$HEAD")$', r"\1 docs/contrato/openapi.json", text, flags=re.M)
        self.assertNotEqual(new_text, text)
        workflow.write_text(new_text)
        result = self.diff()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(section(result.stdout, "Actualizables"), [])

    def spanish_project(self):
        """Una instalación con los nombres anteriores, sin skills ni PRD (como el proyecto real)."""
        self.install("--stack", "python-fastapi")
        move_to_old_names(self.dest)
        shutil.rmtree(self.dest / ".claude/skills")
        (self.dest / "docs/prd.md").unlink()

    def test_instalar_respeta_los_nombres_anteriores(self):
        """Uso real: correr install.sh directo creó 13 duplicados en inglés."""
        self.spanish_project()
        result = self.run_install(str(self.dest), "Demo", "Proyecto de prueba")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        created = section(result.stdout, "Creados")
        self.assertEqual(sorted(created), [".claude/skills/close-session/SKILL.md", ".claude/skills/new-adr/SKILL.md",
                                           ".claude/skills/new-spec/SKILL.md", "docs/prd.md"])
        self.assertIn("docs/sessions/README.md → docs/sesiones/", section(result.stdout, "Con otro nombre (no se crea)"))
        for current in OLD_NAMES:
            self.assertFalse((self.dest / current).exists(), f"Se creó el duplicado {current}")

    def test_skills_usan_los_nombres_del_proyecto(self):
        self.spanish_project()
        self.run_install(str(self.dest), "Demo", "Proyecto de prueba")
        skill = (self.dest / ".claude/skills/close-session/SKILL.md").read_text()
        self.assertIn("docs/sesiones/plantilla.md", skill)
        self.assertNotIn("docs/sessions", skill)
        spec = (self.dest / ".claude/skills/new-spec/SKILL.md").read_text()
        for old in ("docs/specs/0000-plantilla.md", "docs/contrato", "docs/modulos.md", "docs/pendientes.md"):
            self.assertIn(old, spec)
        result = self.diff()
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertEqual(section(result.stdout, "Nuevos"), [])
        self.assertEqual(section(result.stdout, "Actualizables"), [])

    def test_aviso_si_las_opciones_difieren_de_las_registradas(self):
        """Uso real: reinstalar sin --stack registró stack=ninguno sin decir nada."""
        self.install("--stack", "python-fastapi")
        result = self.run_install(str(self.dest), "Demo", "Proyecto de prueba")
        self.assertIn("opciones distintas a las registradas", " ".join(section(result.stdout, "Avisos")))
        self.assertIn("--stack python-fastapi", result.stdout)

    def test_version_registrada_vieja(self):
        self.install()
        version_file = self.dest / ".blueprint/version"
        version_file.write_text(re.sub(r"(?m)^version=.*$", "version=0.1.0", version_file.read_text()))
        result = self.diff()
        self.assertEqual(result.returncode, 1)
        self.assertIn(f"Versión instalada: 0.1.0 · disponible: {VERSION}", result.stdout)
        self.assertIn(".blueprint/version", section(result.stdout, "Actualizables"))

    def test_ca8_documentado(self):
        help_text = self.run_install("--help").stdout
        self.assertIn("--diff", help_text)
        for doc in ("README.md", "docs/ARCHITECTURE.md"):
            with self.subTest(doc):
                self.assertIn("install.sh --diff", (ROOT / doc).read_text())
        self.assertTrue((ROOT / "install-aliases.tsv").is_file())


if __name__ == "__main__":
    unittest.main()
