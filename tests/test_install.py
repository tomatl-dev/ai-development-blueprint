"""Pruebas de integración de install.sh (T3, spec docs/specs/0001-installer.md).

Se escribieron antes de la implementación (tarea 3.1) y se corrieron contra el
install.sh anterior a T3 para registrar el rojo. Cada clase nombra los criterios
de aceptación (CA) de la spec §8 que cubre; la matriz de la spec §15 las enlaza
con los requisitos.

Aislamiento:
- install.sh corre con el directorio de trabajo en una carpeta temporal vacía, un
  TMPDIR propio y rutas con espacios. Nunca escribe en el repo real.
- Los casos que cambian el blueprint (VERSION, artefactos, plantillas) usan una
  copia temporal. El VERSION del repo no se modifica.
- Un `date` falso, primero en PATH, fija la fecha de cada corrida (D1 o D2) y
  anota sus llamadas. Delega cualquier otro uso en el `date` real. install.sh no
  tiene variables ni ganchos de prueba.
- Los repos git usan la identidad de prueba y no leen la configuración global.

Caracterización: los casos que ya pasaban con el install.sh anterior a T3 llevan
«Caracterización (3.1)» en su docstring, con el motivo.
"""

import hashlib
import os
import re
import shutil
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASH = shutil.which("bash") or "/bin/bash"
REAL_DATE = shutil.which("date") or "/bin/date"
REAL_LN = shutil.which("ln") or "/bin/ln"

NAME = "Proyecto de prueba"
DESC = "Una frase de prueba"
D1 = "2001-02-03"
D2 = "2002-03-04"
ADR = "docs/adr/0001-adopt-this-methodology.md"
ADR_DATE_PREFIX = "- **Fecha:** "
VERSION_FILE = ".blueprint/version"
DEFAULT_ADAPTERS = ("claude", "copilot")
NATIVE_ADAPTERS = ("codex", "cursor")  # leen AGENTS.md; no se copia nada (T5)
API_TOOLS = ("check-contract.sh", "contract_diff.py")
ALWAYS_TOOLS = ("check-changelog.sh", "gate-lib.sh", "check-secrets.sh", "get-gitleaks.sh", "gitleaks.env")
WORKFLOW = ".github/workflows/quality-gates.yml"
BLUEPRINT_PARTS = ("core", "adapters", "tools", "quality-gates", "stacks")

GIT_ENV = {
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_AUTHOR_NAME": "Test",
    "GIT_AUTHOR_EMAIL": "test@example.invalid",
    "GIT_COMMITTER_NAME": "Test",
    "GIT_COMMITTER_EMAIL": "test@example.invalid",
}

# Expresión oficial de semver.org (spec §6).
SEMVER = re.compile(
    r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)"
    r"(-((0|[1-9][0-9]*|[0-9]*[A-Za-z-][0-9A-Za-z-]*)(\.(0|[1-9][0-9]*|[0-9]*[A-Za-z-][0-9A-Za-z-]*))*))?"
    r"(\+([0-9A-Za-z-]+(\.[0-9A-Za-z-]+)*))?$"
)
INVALID_VERSIONS = {
    "inexistente": None,
    "vacío": "",
    "solo espacios": "   \n",
    "prefijo v": "v0.1.0\n",
    "incompleta": "1.2\n",
    "espacio final": "0.1.0 \n",
    "espacio inicial": " 0.1.0\n",
    "tabulador": "0.1.0\t\n",
    "dos líneas": "0.1.0\n0.2.0\n",
    "CRLF": "0.1.0\r\n",
    "carácter de control": "0.1.0\x07\n",
    "cero a la izquierda en el núcleo": "01.2.3\n",
    "cero a la izquierda en el prerrelease": "1.2.3-01\n",
    "identificador vacío": "1.2.3-alpha..beta\n",
    "prerrelease vacío": "1.2.3-\n",
    "build vacío": "1.2.3+\n",
}
VALID_VERSIONS = ("0.1.0-dev", "1.0.0-alpha.1", "1.0.0-0.3.7", "1.0.0-x-y-z.--", "1.0.0+build.5", "1.0.0-rc.1+sha.5114f85")

SECTION = re.compile(r"^(Creados|Omitidos, idénticos|Pendientes de revisión|Modificados|Avisos) \((\d+)\):$")
# Marcas del blueprint sin reemplazar. Excluye las expresiones de GitHub Actions (${{ … }}).
UNREPLACED = re.compile(r"(?<!\$)\{\{\s*[A-Za-z_]+\s*\}\}")
API_MARKER = re.compile(r"<!--\s*(?:if|si):api\s*-->")
TEMP_DIRS = {"__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", "node_modules"}


def is_temp_artifact(rel: str) -> bool:
    parts = rel.split("/")
    name = parts[-1]
    return (
        any(p in TEMP_DIRS for p in parts)
        or name.endswith((".pyc", ".pyo", ".swp", "~"))
        or name in (".DS_Store", ".coverage")
    )


def source_files(folder: Path):
    """Rutas relativas de los archivos de una carpeta del blueprint, sin artefactos temporales."""
    for path in sorted(folder.rglob("*")):
        rel = path.relative_to(folder).as_posix()
        if path.is_file() and not is_temp_artifact(rel):
            yield rel


def expected_files(blueprint: Path = ROOT, adapters=DEFAULT_ADAPTERS, api=True, stack=None) -> set:
    """Archivos que debe dejar una instalación limpia según la spec §6."""
    files = {".gitignore", VERSION_FILE, WORKFLOW}
    for rel in source_files(blueprint / "core"):
        if rel == ".gitignore.blueprint" or (not api and rel.startswith("docs/contract/")):
            continue
        files.add(rel)
    for adapter in adapters:
        if adapter not in NATIVE_ADAPTERS:
            files.update(source_files(blueprint / "adapters" / adapter))
    files.update(f".blueprint/tools/{t}" for t in ALWAYS_TOOLS)
    if api:
        files.update(f".blueprint/tools/{t}" for t in API_TOOLS)
    if stack:
        files.update(f".blueprint/stack/{rel}" for rel in source_files(blueprint / "stacks" / stack))
    return files


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def snapshot(root: Path):
    """Instantánea del árbol sin seguir enlaces: ruta, tipo, tamaño, SHA-256, modo y mtime_ns."""
    if not os.path.lexists(root):
        return None

    def entry(path: Path):
        st = os.lstat(path)
        if stat.S_ISLNK(st.st_mode):
            return ("enlace", os.readlink(path))
        if stat.S_ISDIR(st.st_mode):
            return ("carpeta", stat.S_IMODE(st.st_mode), st.st_mtime_ns)
        return ("archivo", st.st_size, sha256(path), stat.S_IMODE(st.st_mode), st.st_mtime_ns, st.st_nlink)

    result = {".": entry(root)}
    for dirpath, dirnames, filenames in os.walk(root):
        for name in dirnames + filenames:
            path = Path(dirpath) / name
            result[path.relative_to(root).as_posix()] = entry(path)
    return result


def installed_files(dest: Path) -> set:
    """Archivos regulares y enlaces del destino, como rutas relativas."""
    return {k for k, v in (snapshot(dest) or {}).items() if v[0] in ("archivo", "enlace")}


def content_tree(dest: Path) -> dict:
    """Ruta → SHA-256 de cada archivo; sirve para comparar dos instalaciones en destinos distintos."""
    return {rel: sha256(dest / rel) for rel in installed_files(dest) if (dest / rel).is_file()}


def write(root: Path, rel: str, content: str):
    target = root / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")


def parse_summary(stdout: str) -> dict:
    """Secciones del resumen de la spec §5: nombre → (total, elementos)."""
    sections, current = {}, None
    for line in stdout.splitlines():
        match = SECTION.match(line)
        if match:
            current = match.group(1)
            sections[current] = (int(match.group(2)), [])
        elif current and line.startswith("  ") and line.strip():
            sections[current][1].append(line.strip())
        else:
            current = None
    return sections


class InstallCase(unittest.TestCase):
    """Base: carpetas temporales con espacios, cwd vacío, TMPDIR propio y `date` falso."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="install test ")
        self.base = Path(self._tmp.name)
        self.cwd = self.base / "cwd vacío"
        self.tmpdir = self.base / "tmp propio"
        self.cwd.mkdir()
        self.tmpdir.mkdir()
        self._runs = 0
        self.date_log = None

    def tearDown(self):
        # Devuelve los permisos de escritura que algún caso quitó, para poder borrar.
        for dirpath, dirnames, _ in os.walk(self.base):
            for name in dirnames:
                path = Path(dirpath) / name
                if not path.is_symlink():
                    path.chmod(0o755)
        self.base.chmod(0o755)
        self._tmp.cleanup()

    # --- Preparación -----------------------------------------------------

    def dest(self, name: str = "mi proyecto") -> Path:
        return self.base / name

    def blueprint_copy(self, name: str = "blue print") -> Path:
        """Copia temporal de core adapters tools stacks install.sh VERSION, en una ruta con espacios."""
        target = self.base / name
        target.mkdir()
        ignore = shutil.ignore_patterns("__pycache__", "*.pyc")
        for part in BLUEPRINT_PARTS:
            self.assertTrue((ROOT / part).is_dir(), f"Falta {part}/ en el blueprint")
            shutil.copytree(ROOT / part, target / part, ignore=ignore, symlinks=True)
        shutil.copy2(ROOT / "install.sh", target / "install.sh")
        if (ROOT / "VERSION").is_file():
            shutil.copy2(ROOT / "VERSION", target / "VERSION")
        return target

    def set_version(self, blueprint: Path, content):
        path = blueprint / "VERSION"
        if path.exists():
            path.unlink()
        if content is not None:
            path.write_bytes(content.encode("utf-8"))

    def fake_bin(self, name: str, script: str) -> Path:
        self._runs += 1
        folder = self.base / f"bin {name} {self._runs}"
        folder.mkdir()
        path = folder / name
        path.write_text("#!" + BASH + "\n" + script)
        path.chmod(0o755)
        return folder

    def failing_ln(self, call: int) -> Path:
        """`ln` falso que falla en la llamada número `call` y delega las demás en el real."""
        counter = self.base / "ln.count"
        return self.fake_bin("ln", (
            f'c=$(( $(cat "{counter}" 2>/dev/null || echo 0) + 1 )); echo "$c" > "{counter}"\n'
            f'if [ "$c" -eq {call} ]; then echo "ln: fallo simulado" >&2; exit 1; fi\n'
            f'exec "{REAL_LN}" "$@"\n'
        ))

    def filtered_path(self, exclude: str) -> str:
        """PATH equivalente al actual, sin los comandos cuyo nombre coincide con `exclude`."""
        folder = self.base / f"bin sin {exclude.strip('^$')}"
        folder.mkdir()
        pattern = re.compile(exclude)
        for directory in os.environ.get("PATH", "").split(os.pathsep):
            if not directory or not os.path.isdir(directory):
                continue
            for name in os.listdir(directory):
                source = Path(directory) / name
                link = folder / name
                if pattern.match(name) or os.path.lexists(link):
                    continue
                if source.is_file() and os.access(source, os.X_OK):
                    link.symlink_to(source)
        return str(folder)

    # --- Ejecución -------------------------------------------------------

    def run_install(self, *args, blueprint: Path = ROOT, day: str = D1, path: str | None = None,
                    extra_bins=(), env=None) -> subprocess.CompletedProcess:
        self.date_log = self.base / f"date {self._runs + 1}.log"
        date_bin = self.fake_bin("date", (
            f'if [ "$#" -eq 1 ] && [ "$1" = "+%F" ]; then echo "+%F" >> "{self.date_log}"; echo "{day}"; exit 0; fi\n'
            f'exec "{REAL_DATE}" "$@"\n'
        ))
        bins = [str(date_bin), *map(str, extra_bins)]
        full_env = {
            **os.environ, **GIT_ENV, **(env or {}),
            "TMPDIR": str(self.tmpdir),
            "PATH": os.pathsep.join(bins + [path or os.environ.get("PATH", "")]),
        }
        return subprocess.run(
            [BASH, str(blueprint / "install.sh"), *map(str, args)],
            cwd=self.cwd, env=full_env, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=180,
        )

    def install(self, dest: Path, *options, **kwargs) -> subprocess.CompletedProcess:
        return self.run_install(*options, dest, NAME, DESC, **kwargs)

    def date_calls(self) -> int:
        return len(self.date_log.read_text().splitlines()) if self.date_log and self.date_log.exists() else 0

    # --- Aserciones ------------------------------------------------------

    def assertExit(self, result, code: int):
        self.assertEqual(result.returncode, code, f"\nstdout:\n{result.stdout}\nstderr:\n{result.stderr}")

    def section(self, result, name: str):
        sections = parse_summary(result.stdout)
        if name not in sections:
            self.fail(f"Falta la sección «{name} (N):» en el resumen.\nstdout:\n{result.stdout}\nstderr:\n{result.stderr}")
        count, items = sections[name]
        self.assertEqual(count, len(items), f"El total de «{name}» no coincide con su lista:\n{result.stdout}")
        return count, items

    def assertSectionCount(self, result, name: str, expected: int):
        count, items = self.section(result, name)
        self.assertEqual(count, expected, f"«{name}»: {items}\n{result.stdout}")

    def assertNoModified(self, result, update_gitignore=False):
        """«Modificados (0)». La spec §5 solo la imprime con --update-gitignore; CA3 pide (0): se aceptan las dos."""
        sections = parse_summary(result.stdout)
        if "Modificados" in sections or update_gitignore:
            self.assertSectionCount(result, "Modificados", 0)

    def pending(self, result) -> list:
        return self.section(result, "Pendientes de revisión")[1]

    def assertPending(self, result, path: str, reason: str):
        items = self.pending(result)
        self.assertTrue(
            any(item.startswith(f"{path}:") and reason in item for item in items),
            f"Falta el pendiente «{path}: …{reason}…». Pendientes: {items}",
        )

    def assertWarning(self, result, text: str):
        items = self.section(result, "Avisos")[1]
        self.assertTrue(any(text in item for item in items), f"Falta el aviso «{text}». Avisos: {items}")

    def read_version(self, dest: Path) -> dict:
        path = dest / VERSION_FILE
        self.assertTrue(path.is_file() and not path.is_symlink(), f"No existe {VERSION_FILE} en el destino")
        lines = path.read_text(encoding="utf-8").splitlines()
        self.assertTrue(lines and lines[0].startswith("# "), f"{VERSION_FILE} no empieza con su comentario: {lines}")
        return dict(line.split("=", 1) for line in lines[1:] if line and not line.startswith("#"))

    def adr_date(self, dest: Path) -> str:
        path = dest / ADR
        self.assertTrue(path.is_file(), f"No existe {ADR}")
        lines = [l for l in path.read_text(encoding="utf-8").splitlines() if l.startswith(ADR_DATE_PREFIX)]
        self.assertEqual(len(lines), 1, f"El ADR debe tener una línea de fecha: {lines}")
        return lines[0][len(ADR_DATE_PREFIX):]

    def reset(self, *paths):
        """Borra lo que un subcaso haya dejado, para que no contamine al siguiente."""
        for path in paths:
            if path.is_symlink() or path.is_file():
                path.unlink()
            elif path.exists():
                shutil.rmtree(path)
        for name in os.listdir(self.cwd):
            target = self.cwd / name
            shutil.rmtree(target) if target.is_dir() and not target.is_symlink() else target.unlink()

    def assertCwdEmpty(self):
        self.assertEqual(os.listdir(self.cwd), [], "install.sh escribió en su directorio de trabajo")

    def repo_version(self) -> str:
        path = ROOT / "VERSION"
        self.assertTrue(path.is_file(), "No existe VERSION en la raíz del blueprint")
        return path.read_text(encoding="utf-8").strip()


class Help(InstallCase):
    """CA5: --help y -h."""

    def test_help_termina_en_0_sin_escribir(self):
        blueprint = self.blueprint_copy()
        self.set_version(blueprint, "v-no-valida\n")
        dest = self.dest()
        cases = {
            "--help solo": ["--help"],
            "-h solo": ["-h"],
            "--help con otros argumentos": ["--help", dest, NAME, DESC],
            "-h después de los posicionales": [dest, NAME, DESC, "-h"],
        }
        for label, args in cases.items():
            for bp_label, bp in (("blueprint del repo", ROOT), ("VERSION inválido", blueprint)):
                with self.subTest(label, blueprint=bp_label):
                    try:
                        result = self.run_install(*args, blueprint=bp)
                        self.assertExit(result, 0)
                        for option in ("--help", "--dry-run", "--no-api", "--sin-api", "--adapters", "--stack", "--update-gitignore"):
                            self.assertIn(option, result.stdout)
                        self.assertFalse(os.path.lexists(dest), "--help creó el destino")
                        self.assertCwdEmpty()
                    finally:
                        self.reset(dest)


class ArgumentValidation(InstallCase):
    """CA6, CA8 (adaptador desconocido), CA9 (stack desconocido) y el orden de las validaciones."""

    def invalid_cases(self, dest):
        cases = {
            "opción desconocida": ["--foo", dest, NAME, DESC],
            "--no-api repetida": ["--no-api", "--no-api", dest, NAME, DESC],
            "--dry-run repetida": ["--dry-run", "-n", dest, NAME, DESC],
            "--stack repetida": ["--stack", "python-fastapi", "--stack=node-vite", dest, NAME, DESC],
            "--stack sin valor": [dest, NAME, DESC, "--stack"],
            "--adapters sin valor": [dest, NAME, DESC, "--adapters"],
            "sin argumentos": [],
            "falta la descripción": [dest, NAME],
            "--adapters vacío": ["--adapters", "", dest, NAME, DESC],
            "--adapters= vacío": ["--adapters=", dest, NAME, DESC],
            "destino que empieza con guion, sin --": ["-destino", NAME, DESC],
        }
        for field, position in (("nombre", 1), ("descripción", 2)):
            for label, value in (("vacío", ""), ("solo espacios", "   "), ("salto de línea", "a\nb"),
                                 ("retorno de carro", "a\rb"), ("tabulador", "a\tb")):
                args = [dest, NAME, DESC]
                args[position] = value
                cases[f"{field} {label}"] = args
        return cases

    def test_argumentos_invalidos_codigo_2(self):
        dest = self.dest()
        for label, args in self.invalid_cases(dest).items():
            with self.subTest(label):
                try:
                    result = self.run_install(*args)
                    self.assertExit(result, 2)
                    self.assertTrue(result.stderr.strip(), "El error de uso debe ir a stderr")
                    self.assertFalse(os.path.lexists(dest), "Creó el destino con argumentos inválidos")
                    self.assertCwdEmpty()
                finally:
                    self.reset(dest)

    def test_stack_posicional_sugiere_la_opcion(self):
        dest = self.dest()
        result = self.run_install(dest, NAME, DESC, "python-fastapi")
        self.assertExit(result, 2)
        self.assertIn("--stack", result.stderr)
        self.assertFalse(os.path.lexists(dest))

    def test_adapters_desconocido_codigo_2(self):
        dest = self.dest()
        result = self.install(dest, "--adapters", "claude,inexistente")
        self.assertExit(result, 2)
        for adapter in ("claude", "cursor", "copilot", "codex"):
            self.assertIn(adapter, result.stderr, "El mensaje debe listar los adaptadores válidos")
        self.assertFalse(os.path.lexists(dest))

    def test_stack_inexistente_codigo_2(self):
        dest = self.dest()
        result = self.install(dest, "--stack", "inexistente")
        self.assertExit(result, 2)
        for stack in sorted(p.name for p in (ROOT / "stacks").iterdir() if p.is_dir()):
            self.assertIn(stack, result.stderr, "El mensaje debe listar los stacks de stacks/")
        self.assertFalse(os.path.lexists(dest), "Escribió en el destino antes de validar el stack")
        self.assertCwdEmpty()

    def test_opciones_despues_de_los_posicionales(self):
        dest = self.dest()
        result = self.run_install(dest, NAME, DESC, "--no-api", "--adapters=claude")
        self.assertExit(result, 0)
        self.assertEqual(self.read_version(dest).get("api"), "no")
        self.assertEqual(self.read_version(dest).get("adapters"), "claude")

    def test_doble_guion_permite_destino_con_guion(self):
        result = self.run_install("--", "-destino", NAME, DESC)
        self.assertExit(result, 0)
        self.assertTrue((self.cwd / "-destino" / "AGENTS.md").is_file())
        self.assertTrue((self.cwd / "-destino" / VERSION_FILE).is_file())

    def test_orden_de_validacion(self):
        blueprint = self.blueprint_copy()
        self.set_version(blueprint, "v-no-valida\n")
        a_file = self.base / "archivo"
        a_file.write_text("propio\n")
        with self.subTest("argumentos inválidos y VERSION inválido: gana 2"):
            self.assertExit(self.run_install("--foo", self.dest(), NAME, DESC, blueprint=blueprint), 2)
        with self.subTest("VERSION inválido y destino inválido: gana 1"):
            result = self.install(a_file, blueprint=blueprint)
            self.assertExit(result, 1)
            self.assertIn("VERSION", result.stderr, "El 1 debe venir de VERSION, no de otro fallo")
        self.assertEqual(a_file.read_text(), "propio\n")


class DestinationValidation(InstallCase):
    """CA7: destino inválido (código 3) sin escribir nada."""

    def test_destino_invalido_codigo_3(self):
        blueprint = self.blueprint_copy()
        a_file = self.base / "archivo"
        a_file.write_text("propio\n")
        link_to_file = self.base / "enlace a archivo"
        link_to_file.symlink_to(a_file)
        link_to_blueprint = self.base / "atajo al blueprint"
        link_to_blueprint.symlink_to(blueprint)
        cases = {
            "es un archivo": a_file,
            "es un enlace a un archivo": link_to_file,
            "es la carpeta del blueprint": blueprint,
            "es un enlace a la carpeta del blueprint": link_to_blueprint,
            "está dentro del blueprint (existe)": blueprint / "stacks",
            "está dentro del blueprint (no existe)": blueprint / "core" / "nuevo",
        }
        for label, dest in cases.items():
            with self.subTest(label):
                before_bp, before_file = snapshot(blueprint), snapshot(a_file)
                result = self.install(dest, blueprint=blueprint)
                self.assertExit(result, 3)
                self.assertTrue(result.stderr.strip())
                self.assertEqual(snapshot(blueprint), before_bp, "Modificó el blueprint")
                self.assertEqual(snapshot(a_file), before_file, "Modificó el archivo")
                self.assertCwdEmpty()

    def skip_if_root(self):
        if os.geteuid() == 0:
            self.skipTest("OMITIDO: corre como root y los permisos no limitan (spec §10, CA7)")

    def test_sin_permisos_codigo_3(self):
        self.skip_if_root()
        dest = self.dest()
        dest.mkdir()
        dest.chmod(0o555)
        before = snapshot(dest)
        result = self.install(dest)
        self.assertExit(result, 3)
        self.assertEqual(snapshot(dest), before)

    def test_ancestro_sin_permisos_codigo_3(self):
        self.skip_if_root()
        parent = self.base / "padre sin permisos"
        parent.mkdir()
        parent.chmod(0o555)
        result = self.install(parent / "nuevo")
        self.assertExit(result, 3)
        self.assertEqual(os.listdir(parent), [])

    def test_subcarpeta_sin_permisos_codigo_3(self):
        self.skip_if_root()
        dest = self.dest()
        (dest / "docs").mkdir(parents=True)
        (dest / "docs").chmod(0o555)
        before = snapshot(dest)
        result = self.install(dest)
        self.assertExit(result, 3)
        self.assertIn("docs", result.stderr, "El mensaje debe nombrar la carpeta sin permisos")
        self.assertEqual(snapshot(dest), before)

    def test_destino_enlace_a_carpeta_se_acepta(self):
        real = self.base / "carpeta real"
        real.mkdir()
        link = self.base / "enlace a carpeta"
        link.symlink_to(real)
        result = self.install(link)
        self.assertExit(result, 0)
        self.assertTrue((real / "AGENTS.md").is_file())
        self.assertTrue((real / VERSION_FILE).is_file())


class VersionFile(InstallCase):
    """CA20: VERSION es la única fuente de la versión, con SemVer 2.0.0 estricto."""

    def test_version_del_repo_es_valida(self):
        path = ROOT / "VERSION"
        self.assertTrue(path.is_file(), "No existe VERSION en la raíz del blueprint")
        raw = path.read_bytes().decode("utf-8")
        self.assertRegex(raw, r"^[^\n]+\n?$", "VERSION debe tener una sola línea")
        self.assertRegex(raw.rstrip("\n"), SEMVER)
        # R7 (spec 0001) y T7: VERSION coincide con la última versión publicada en CHANGELOG.md.
        released = re.findall(r"(?m)^## \[(\d+\.\d+\.\d+[^\]]*)\] - (\d{4}-\d{2}-\d{2})$",
                              (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"))
        self.assertTrue(released, "CHANGELOG.md no tiene ninguna versión publicada («## [X.Y.Z] - AAAA-MM-DD»)")
        self.assertEqual(raw.rstrip("\n"), released[0][0])
        self.assertIn("## [Sin publicar]", (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"))

    def test_install_sh_sin_version_literal(self):
        version = self.repo_version()
        self.assertNotIn(version, (ROOT / "install.sh").read_text(encoding="utf-8"),
                         "install.sh no debe duplicar la versión como constante")

    def test_version_invalida_codigo_1_sin_escribir(self):
        blueprint = self.blueprint_copy()
        existing = self.dest("proyecto existente")
        write(existing, "README.md", "# Propio\n")
        for label, content in INVALID_VERSIONS.items():
            with self.subTest(label):
                self.set_version(blueprint, content)
                new = self.dest("nuevo")
                try:
                    for options in ([], ["--dry-run"]):
                        result = self.install(new, *options, blueprint=blueprint)
                        self.assertExit(result, 1)
                        self.assertIn("VERSION", result.stderr, "El mensaje debe nombrar el problema")
                        self.assertFalse(os.path.lexists(new), f"Creó el destino ({options})")
                    before = snapshot(existing)
                    for options in ([], ["--dry-run"]):
                        self.assertExit(self.install(existing, *options, blueprint=blueprint), 1)
                    self.assertEqual(snapshot(existing), before)
                    self.assertCwdEmpty()
                finally:
                    self.reset(new, existing)
                    write(existing, "README.md", "# Propio\n")

    def test_version_valida_semver(self):
        blueprint = self.blueprint_copy()
        for index, version in enumerate(VALID_VERSIONS):
            for newline in ("\n", ""):
                with self.subTest(version, salto_final=bool(newline)):
                    self.set_version(blueprint, version + newline)
                    dest = self.dest(f"destino {index} {bool(newline)}")
                    result = self.install(dest, blueprint=blueprint)
                    self.assertExit(result, 0)
                    self.assertEqual(self.read_version(dest).get("version"), version)

    def test_version_sale_del_archivo_version(self):
        blueprint = self.blueprint_copy()
        self.set_version(blueprint, "9.9.9-test\n")
        dest = self.dest()
        result = self.install(dest, blueprint=blueprint)
        self.assertExit(result, 0)
        self.assertEqual(self.read_version(dest).get("version"), "9.9.9-test")
        self.assertIn("9.9.9-test", result.stdout)
        self.assertFalse((dest / "VERSION").exists(), "VERSION no se instala como archivo")


class FreshInstall(InstallCase):
    """CA1, CA13, CA14 y CA15: instalación en un destino nuevo."""

    def test_destino_inexistente_instala_todo(self):
        dest = self.dest()
        result = self.install(dest)
        self.assertExit(result, 0)
        expected = expected_files()
        self.assertEqual(installed_files(dest), expected)
        self.assertSectionCount(result, "Creados", len(expected))
        self.assertSectionCount(result, "Pendientes de revisión", 0)

    def test_destino_vacio_instala_todo(self):
        dest = self.dest()
        dest.mkdir()
        result = self.install(dest)
        self.assertExit(result, 0)
        self.assertEqual(installed_files(dest), expected_files())
        self.assertSectionCount(result, "Pendientes de revisión", 0)

    def test_resumen_con_encabezado_y_secciones(self):
        dest = self.dest()
        result = self.install(dest)
        self.assertExit(result, 0)
        self.assertIn(f"Destino: {dest}", result.stdout)
        self.assertRegex(result.stdout, r"Blueprint \S+ · Adaptadores: claude, copilot · Stack: ninguno · API: sí")
        for name in ("Creados", "Omitidos, idénticos", "Pendientes de revisión", "Avisos"):
            self.section(result, name)
        self.assertNotIn("SIMULACIÓN", result.stdout)

    def test_version_con_opciones(self):
        version = self.repo_version()
        cases = {
            "por defecto": ([], {"adapters": "claude,copilot", "stack": "none", "api": "yes"}),
            "con opciones": (["--adapters", "claude", "--stack", "python-fastapi", "--no-api"],
                             {"adapters": "claude", "stack": "python-fastapi", "api": "no"}),
        }
        for label, (options, values) in cases.items():
            with self.subTest(label):
                dest = self.dest(label)
                self.assertExit(self.install(dest, *options), 0)
                self.assertEqual(self.read_version(dest), {"version": version, "installed": D1, **values})
                self.assertEqual(self.adr_date(dest), D1, "La fecha del ADR coincide con installed")

    def test_sin_marcas_en_destino(self):
        dest = self.dest()
        self.assertExit(self.install(dest, "--stack", "python-fastapi"), 0)
        left = []
        for rel in sorted(installed_files(dest)):
            text = (dest / rel).read_text(encoding="utf-8", errors="replace")
            if UNREPLACED.search(text) or API_MARKER.search(text):
                left.append(rel)
        self.assertEqual(left, [], "Quedan marcas sin reemplazar")
        self.assertTrue((dest / VERSION_FILE).is_file())

    def test_nombre_con_caracteres_especiales(self):
        name = "A & B / C\\D | 'x' \"y\" $HOME `id`"
        description = "Desc & / \\ | fin"
        dest = self.dest()
        self.assertExit(self.run_install(dest, name, description), 0)
        agents = (dest / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn(f"# AGENTS.md: {name}\n", agents)
        self.assertIn(description, agents)
        self.assertTrue((dest / VERSION_FILE).is_file())

    def test_blueprint_y_destino_con_espacios(self):
        blueprint = self.blueprint_copy("blue print con espacios")
        dest = self.dest("destino con espacios")
        result = self.install(dest, blueprint=blueprint)
        self.assertExit(result, 0)
        self.assertEqual(installed_files(dest), expected_files(blueprint))

    def test_agents_instalado_menos_de_150_lineas(self):
        """T5: AGENTS.md corto. Caracterización (T5): ya pasa, el instalado tiene 76 líneas; vigila que siga así."""
        for label, options in (("con API", []), ("sin API", ["--no-api"])):
            with self.subTest(label):
                dest = self.dest(label)
                self.assertExit(self.install(dest, *options), 0)
                self.assertLess(len((dest / "AGENTS.md").read_text(encoding="utf-8").splitlines()), 150)

    def test_conserva_permisos_de_scripts(self):
        dest = self.dest()
        self.assertExit(self.install(dest), 0)
        script = dest / ".blueprint/tools/check-changelog.sh"
        self.assertTrue(script.is_file(), "No se instaló .blueprint/tools/check-changelog.sh")
        self.assertTrue(os.access(script, os.X_OK))

    def test_gitignore_se_crea_si_no_existe(self):
        dest = self.dest()
        self.assertExit(self.install(dest), 0)
        lines = [l for l in (ROOT / "core/.gitignore.blueprint").read_text().splitlines() if l and not l.startswith("#")]
        self.assertEqual((dest / ".gitignore").read_text(), "".join(f"{l}\n" for l in lines))
        self.assertTrue((dest / VERSION_FILE).is_file())

    def test_no_crea_readme_del_destino(self):
        dest = self.dest()
        self.assertExit(self.install(dest), 0)
        self.assertFalse((dest / "README.md").exists())
        self.assertTrue((dest / VERSION_FILE).is_file())


class Exclusions(InstallCase):
    """CA15 y deuda de T2: sin artefactos temporales, tests internos ni rutas heredadas."""

    ARTIFACTS = (
        "core/__pycache__/x.cpython-310.pyc", "core/docs/stray.pyc", "core/docs/old.pyo",
        "core/.DS_Store", "core/docs/.DS_Store", "adapters/claude/.DS_Store",
        "tools/__pycache__/contract_diff.cpython-310.pyc", "core/docs/notes.md.swp", "core/docs/notes.md~",
        "core/.coverage", "core/node_modules/pkg/index.js", "core/.pytest_cache/v/x",
        "core/.mypy_cache/x", "core/.ruff_cache/x", "stacks/python-fastapi/__pycache__/y.pyc",
    )

    def test_no_instala_artefactos_temporales(self):
        blueprint = self.blueprint_copy()
        for rel in self.ARTIFACTS:
            write(blueprint, rel, "artefacto\n")
        dest = self.dest()
        self.assertExit(self.install(dest, "--stack", "python-fastapi", blueprint=blueprint), 0)
        found = sorted(rel for rel in installed_files(dest) if is_temp_artifact(rel))
        self.assertEqual(found, [], "Se instalaron artefactos temporales")
        self.assertEqual(installed_files(dest), expected_files(blueprint, stack="python-fastapi"))

    def test_no_instala_tests_de_tools(self):
        dest = self.dest()
        self.assertExit(self.install(dest), 0)
        files = installed_files(dest)
        self.assertTrue(any(f.startswith(".blueprint/tools/") for f in files), "No se instaló .blueprint/tools/")
        unwanted = sorted(f for f in files if "/tests/" in f or f.endswith(("_gitrepo.py", "VERSION", ".gitignore.blueprint")))
        self.assertEqual(unwanted, [])

    def test_no_instala_rutas_heredadas(self):
        dest = self.dest()
        self.assertExit(self.install(dest, "--stack", "python-fastapi"), 0)
        for legacy in (".github/scripts", "tools", ".plantilla-stack"):
            self.assertFalse(os.path.lexists(dest / legacy), f"Se instaló la ruta heredada {legacy}")
        self.assertTrue((dest / ".blueprint/stack").is_dir())


class Adapters(InstallCase):
    """CA8: --adapters y Codex."""

    ADAPTER_FILES = {
        "claude": ("CLAUDE.md", ".claude"),
        "cursor": (".cursor",),
        "copilot": (".github/copilot-instructions.md",),
    }

    def test_adapters_codex_solo_core(self):
        dest = self.dest()
        result = self.install(dest, "--adapters", "codex")
        self.assertExit(result, 0)
        for paths in self.ADAPTER_FILES.values():
            for path in paths:
                self.assertFalse(os.path.lexists(dest / path), f"Con codex se instaló {path}")
        self.assertEqual(installed_files(dest), expected_files(adapters=("codex",)))
        self.assertIn("codex", result.stdout.lower())
        self.assertIn("AGENTS.md", result.stdout)
        self.assertEqual(self.read_version(dest).get("adapters"), "codex")

    def test_adapters_subconjunto(self):
        dest = self.dest()
        result = self.install(dest, "--adapters", "claude,cursor")
        self.assertExit(result, 0)
        self.assertFalse((dest / ".github/copilot-instructions.md").exists())
        self.assertTrue((dest / "CLAUDE.md").is_file())
        self.assertFalse(os.path.lexists(dest / ".cursor"), "Cursor lee AGENTS.md: no se instala adaptador (T5)")
        self.assertIn("cursor: lee AGENTS.md de forma nativa", result.stdout)
        self.assertEqual(installed_files(dest), expected_files(adapters=("claude", "cursor")))


class Stack(InstallCase):
    """CA9: --stack deja los ejemplos en .blueprint/stack/, tal cual."""

    def test_stack_en_blueprint_stack(self):
        for stack, options in (("python-fastapi", ["--stack", "python-fastapi"]), ("node-vite", ["--stack=node-vite"])):
            with self.subTest(stack):
                dest = self.dest(stack)
                self.assertExit(self.install(dest, *options), 0)
                for rel in source_files(ROOT / "stacks" / stack):
                    installed = dest / ".blueprint/stack" / rel
                    self.assertTrue(installed.is_file(), f"Falta .blueprint/stack/{rel}")
                    self.assertEqual(sha256(installed), sha256(ROOT / "stacks" / stack / rel))
                self.assertEqual(self.read_version(dest).get("stack"), stack)

    def test_stack_con_no_api(self):
        dest = self.dest()
        self.assertExit(self.install(dest, "--stack", "node-vite", "--no-api"), 0)
        self.assertEqual(installed_files(dest), expected_files(api=False, stack="node-vite"))


class NoApi(InstallCase):
    """CA10: --no-api y su alias --sin-api."""

    def test_no_api_sin_contrato(self):
        dest = self.dest()
        self.assertExit(self.install(dest, "--no-api"), 0)
        self.assertFalse((dest / "docs/contract").exists())
        for tool in API_TOOLS:
            self.assertFalse((dest / ".blueprint/tools" / tool).exists())
        self.assertTrue((dest / ".blueprint/tools/check-changelog.sh").is_file())
        with_marker = [rel for rel in installed_files(dest) if API_MARKER.search((dest / rel).read_text(errors="replace"))]
        self.assertEqual(with_marker, [])
        self.assertNotIn("Contrato de la API", (dest / "AGENTS.md").read_text())
        self.assertEqual(self.read_version(dest).get("api"), "no")

    def test_con_api_quita_solo_la_marca(self):
        dest = self.dest()
        self.assertExit(self.install(dest), 0)
        agents = (dest / "AGENTS.md").read_text()
        self.assertIn("| Contrato de la API | `docs/contract/` |\n", agents)
        self.assertIsNone(API_MARKER.search(agents))
        self.assertEqual(self.read_version(dest).get("api"), "yes")

    def test_sin_api_es_alias(self):
        a, b = self.dest("no api"), self.dest("sin api")
        self.assertExit(self.install(a, "--no-api"), 0)
        self.assertExit(self.install(b, "--sin-api"), 0)
        self.assertEqual(content_tree(a), content_tree(b))
        self.assertTrue((a / VERSION_FILE).is_file())


class ExistingProject(InstallCase):
    """CA2, CA11, CA12 y la acción por archivo de §7.3."""

    OWN = {
        "AGENTS.md": "# Mis reglas\n",
        "CLAUDE.md": "Instrucciones propias\n",
        "README.md": "# Mi proyecto\n",
        "src/app.py": "print('hola')\n",
        "docs/architecture.md": "# Mi arquitectura\n",
        ".gitignore": "node_modules/\n",
    }

    def own_project(self, name="proyecto existente", files=None) -> Path:
        dest = self.dest(name)
        for rel, content in (files or self.OWN).items():
            write(dest, rel, content)
        return dest

    def test_proyecto_existente_checksums_iguales(self):
        dest = self.own_project()
        before = {k: v for k, v in snapshot(dest).items() if v[0] == "archivo"}
        self.assertExit(self.install(dest), 0)
        after = snapshot(dest)
        changed = sorted(k for k, v in before.items() if after.get(k) != v)
        self.assertEqual(changed, [], "Se modificaron archivos del proyecto")

    def test_conflictos_listados_con_motivo(self):
        dest = self.own_project()
        result = self.install(dest)
        self.assertExit(result, 0)
        for path in ("AGENTS.md", "CLAUDE.md", "docs/architecture.md"):
            self.assertPending(result, path, "ya existe con contenido distinto")
        self.assertPending(result, ".gitignore", "--update-gitignore")
        self.assertTrue((dest / "docs/glossary.md").is_file(), "El resto se instala")

    def test_archivo_identico_es_omitido(self):
        dest = self.dest()
        write(dest, "docs/backlog.md", (ROOT / "core/docs/backlog.md").read_text(encoding="utf-8"))
        result = self.install(dest)
        self.assertExit(result, 0)
        self.assertIn("docs/backlog.md", self.section(result, "Omitidos, idénticos")[1])

    def test_enlace_simbolico_queda_pendiente(self):
        outside = self.base / "afuera"
        write(outside, "AGENTS.md", "# AGENTS.md: externo\n")
        dest = self.dest()
        dest.mkdir()
        (dest / "AGENTS.md").symlink_to(outside / "AGENTS.md")
        before = snapshot(outside)
        result = self.install(dest)
        self.assertExit(result, 0)
        self.assertPending(result, "AGENTS.md", "es un enlace simbólico")
        self.assertEqual(snapshot(outside), before)
        self.assertTrue((dest / "AGENTS.md").is_symlink())

    def test_componente_archivo_queda_pendiente(self):
        dest = self.own_project(files={"docs": "no soy una carpeta\n"})
        result = self.install(dest)
        self.assertExit(result, 0)
        self.assertPending(result, "docs/architecture.md", "`docs` es un archivo")
        self.assertEqual((dest / "docs").read_text(), "no soy una carpeta\n")
        self.assertTrue((dest / "AGENTS.md").is_file(), "El resto se instala")

    def test_carpeta_en_ruta_de_archivo_no_recibe_nada(self):
        dest = self.dest()
        (dest / "AGENTS.md").mkdir(parents=True)
        result = self.install(dest)
        self.assertExit(result, 0)
        self.assertPending(result, "AGENTS.md", "la ruta es una carpeta")
        self.assertEqual(os.listdir(dest / "AGENTS.md"), [], "ln creó algo dentro de la carpeta")

    def test_gitignore_sin_opcion_no_cambia(self):
        dest = self.own_project(files={".gitignore": "node_modules/\n"})
        before = sha256(dest / ".gitignore")
        result = self.install(dest)
        self.assertExit(result, 0)
        self.assertEqual(sha256(dest / ".gitignore"), before)
        self.assertPending(result, ".gitignore", "faltan")

    def test_update_gitignore_solo_agrega(self):
        dest = self.own_project(files={".gitignore": "node_modules/\n.env\n"})
        result = self.install(dest, "--update-gitignore")
        self.assertExit(result, 0)
        lines = (dest / ".gitignore").read_text().splitlines()
        self.assertEqual(lines[:2], ["node_modules/", ".env"], "Cambió las líneas existentes")
        wanted = [l for l in (ROOT / "core/.gitignore.blueprint").read_text().splitlines() if l and not l.startswith("#")]
        self.assertEqual(lines[2:], [l for l in wanted if l != ".env"])
        count, items = self.section(result, "Modificados")
        self.assertEqual(count, 1)
        self.assertTrue(items[0].startswith(".gitignore:"), items)
        again = self.install(dest, "--update-gitignore")
        self.assertExit(again, 0)
        self.assertSectionCount(again, "Modificados", 0)

    def test_claude_md_sin_import_pendiente(self):
        dest = self.own_project(files={"CLAUDE.md": "Reglas propias\n"})
        result = self.install(dest)
        self.assertExit(result, 0)
        self.assertPending(result, "CLAUDE.md", "no importa AGENTS.md")

    def test_ci_con_changelog_pendiente(self):
        dest = self.own_project(files={".github/workflows/ci.yml": "jobs:\n  c:\n    run: ./check-changelog.sh\n"})
        result = self.install(dest)
        self.assertExit(result, 0)
        self.assertTrue(any("posible gate duplicado: .github/workflows/ci.yml" in i for i in self.pending(result)),
                        self.pending(result))

    def test_remoto_con_credenciales_no_se_muestra(self):
        dest = self.dest()
        dest.mkdir()
        env = {**os.environ, **GIT_ENV}
        url = "https://usuario-secreto:token-de-prueba@example.invalid/r.git"
        subprocess.run(["git", "init", "-q"], cwd=dest, env=env, check=True)
        subprocess.run(["git", "remote", "add", "origin", url], cwd=dest, env=env, check=True)
        subprocess.run(["git", "remote", "add", "limpio", "https://example.invalid/limpio.git"], cwd=dest, env=env, check=True)
        result = self.install(dest)
        self.assertExit(result, 0)
        output = result.stdout + result.stderr
        for secret in ("usuario-secreto", "token-de-prueba", "example.invalid", url):
            self.assertNotIn(secret, output)
        self.assertTrue(any("origin" in i and "credenciales" in i for i in self.pending(result)), self.pending(result))

    def test_pushurl_con_credenciales_no_se_muestra(self):
        dest = self.dest()
        dest.mkdir()
        env = {**os.environ, **GIT_ENV}
        subprocess.run(["git", "init", "-q"], cwd=dest, env=env, check=True)
        subprocess.run(["git", "remote", "add", "origin", "https://example.invalid/r.git"], cwd=dest, env=env, check=True)
        subprocess.run(["git", "remote", "set-url", "--push", "origin", "https://usuario-secreto:token-de-prueba@example.invalid/r.git"],
                       cwd=dest, env=env, check=True)
        result = self.install(dest)
        self.assertExit(result, 0)
        for secret in ("usuario-secreto", "token-de-prueba", "example.invalid"):
            self.assertNotIn(secret, result.stdout + result.stderr)
        self.assertTrue(any("origin" in i and "credenciales" in i for i in self.pending(result)), self.pending(result))

    def test_blueprint_version_previo_distinto_pendiente(self):
        dest = self.dest()
        self.assertExit(self.install(dest, "--adapters", "claude"), 0)
        self.assertTrue((dest / VERSION_FILE).is_file(), f"No existe {VERSION_FILE}")
        before = sha256(dest / VERSION_FILE)
        result = self.install(dest)
        self.assertExit(result, 0)
        self.assertPending(result, VERSION_FILE, "contenido distinto")
        self.assertEqual(sha256(dest / VERSION_FILE), before)
        self.assertTrue((dest / ".github/copilot-instructions.md").is_file(), "Los archivos nuevos se crean")

    def test_sin_git_revision_no_ejecutada(self):
        dest = self.dest()
        result = self.install(dest, path=self.filtered_path(r"^git(-.*)?$"))
        self.assertExit(result, 0)
        self.assertWarning(result, "NO EJECUTADO")
        self.assertTrue(any("git" in i and "NO EJECUTADO" in i for i in self.section(result, "Avisos")[1]))

    def test_instala_sin_python_en_path(self):
        reference, without = self.dest("referencia"), self.dest("sin python")
        self.assertExit(self.install(reference), 0)
        result = self.install(without, path=self.filtered_path(r"^python[0-9.]*$"))
        self.assertExit(result, 0)
        self.assertEqual(content_tree(without), content_tree(reference))
        self.assertTrue((without / VERSION_FILE).is_file())


class DryRun(InstallCase):
    """CA4: --dry-run no escribe y da el mismo resumen."""

    def setups(self):
        def empty(path):
            path.mkdir()

        def with_files(path):
            for rel, content in ExistingProject.OWN.items():
                write(path, rel, content)
        return {"inexistente": lambda path: None, "vacío": empty, "con archivos": with_files}

    def test_dry_run_no_modifica_destino(self):
        for label, prepare in self.setups().items():
            with self.subTest(label):
                dest = self.dest(f"seco {label}")
                prepare(dest)
                before = snapshot(dest)
                result = self.install(dest, "--dry-run")
                self.assertExit(result, 0)
                self.assertTrue(result.stdout.startswith("SIMULACIÓN (--dry-run)"), result.stdout[:200])
                self.assertEqual(snapshot(dest), before)

    def test_dry_run_mismo_resumen_que_real(self):
        for label, prepare in self.setups().items():
            with self.subTest(label):
                dry, real = self.dest(f"seco {label}"), self.dest(f"real {label}")
                prepare(dry)
                prepare(real)
                dry_result = self.install(dry, "--dry-run", "--update-gitignore")
                real_result = self.install(real, "--update-gitignore")
                self.assertExit(dry_result, 0)
                self.assertExit(real_result, 0)
                self.section(real_result, "Creados")
                self.assertEqual(parse_summary(dry_result.stdout), parse_summary(real_result.stdout))


class Idempotency(InstallCase):
    """CA3, CA21 y CA24: repetir la instalación, también otro día."""

    def test_segunda_corrida_idempotente(self):
        dest = self.dest()
        self.assertExit(self.install(dest), 0)
        before = snapshot(dest)
        result = self.install(dest)
        self.assertExit(result, 0)
        self.assertSectionCount(result, "Creados", 0)
        self.assertNoModified(result)
        self.assertSectionCount(result, "Pendientes de revisión", 0)
        self.assertEqual(snapshot(dest), before)

    def test_avisos_no_cuentan_como_pendientes(self):
        dest = self.dest()
        self.assertExit(self.install(dest), 0)
        result = self.install(dest)
        self.assertExit(result, 0)
        self.assertWarning(result, "ya está instalado")
        self.assertSectionCount(result, "Pendientes de revisión", 0)

    def test_reinstalar_otro_dia_conserva_fecha(self):
        self.assertNotEqual(D1, D2)
        dest = self.dest()
        self.assertExit(self.install(dest, day=D1), 0)
        self.assertGreater(self.date_calls(), 0, "La primera instalación no usó el date falso")
        self.assertEqual(self.adr_date(dest), D1)
        self.assertEqual(self.read_version(dest).get("installed"), D1)
        adr_sum, version_sum, before = sha256(dest / ADR), sha256(dest / VERSION_FILE), snapshot(dest)

        result = self.install(dest, day=D2)
        self.assertExit(result, 0)
        self.assertEqual(self.adr_date(dest), D1)
        self.assertEqual(self.read_version(dest).get("installed"), D1)
        self.assertEqual((sha256(dest / ADR), sha256(dest / VERSION_FILE)), (adr_sum, version_sum))
        omitted = self.section(result, "Omitidos, idénticos")[1]
        self.assertIn(ADR, omitted)
        self.assertIn(VERSION_FILE, omitted)
        self.assertSectionCount(result, "Creados", 0)
        self.assertNoModified(result)
        self.assertSectionCount(result, "Pendientes de revisión", 0)
        self.assertEqual(snapshot(dest), before)

        control = self.dest("control D2")
        self.assertExit(self.install(control, day=D2), 0)
        self.assertGreater(self.date_calls(), 0, "La instalación de control no usó el date falso")
        self.assertEqual(self.adr_date(control), D2)
        self.assertEqual(self.read_version(control).get("installed"), D2)

    def test_reinstalar_con_conflictos_previos_mismos_pendientes(self):
        for label, second_day in (("mismo día", D1), ("otro día", D2)):
            with self.subTest(label):
                dest = self.dest(f"conflictos {label}")
                for rel, content in ExistingProject.OWN.items():
                    write(dest, rel, content)
                first = self.install(dest, day=D1)
                self.assertExit(first, 0)
                first_pending = self.pending(first)
                self.assertTrue(first_pending, "El caso necesita conflictos previos")
                before = snapshot(dest)
                second = self.install(dest, day=second_day)
                self.assertExit(second, 0)
                self.assertSectionCount(second, "Creados", 0)
                self.assertNoModified(second)
                self.assertEqual(sorted(self.pending(second)), sorted(first_pending))
                self.assertEqual(snapshot(dest), before)


class DateRecovery(InstallCase):
    """CA22: recuperación de la fecha desde el ADR 0001 sin .blueprint/version."""

    def partial_install(self, name: str) -> Path:
        """Instalación del día D1 sin .blueprint/version, como si se hubiera cortado."""
        dest = self.dest(name)
        self.assertExit(self.install(dest, day=D1), 0)
        self.assertEqual(self.adr_date(dest), D1)
        self.assertTrue((dest / VERSION_FILE).is_file(), f"No existe {VERSION_FILE}: no se puede simular la instalación parcial")
        (dest / VERSION_FILE).unlink()
        return dest

    def test_reanudar_parcial_otro_dia_recupera_fecha_del_adr(self):
        dest = self.partial_install("parcial")
        adr_sum = sha256(dest / ADR)
        result = self.install(dest, day=D2)
        self.assertExit(result, 0)
        self.assertEqual(sha256(dest / ADR), adr_sum)
        self.assertIn(ADR, self.section(result, "Omitidos, idénticos")[1])
        self.assertEqual(self.read_version(dest).get("installed"), D1)
        self.assertWarning(result, "recuperada del ADR 0001")
        self.assertSectionCount(result, "Pendientes de revisión", 0)

    @staticmethod
    def adr_variants(text: str) -> dict:
        lines = text.split("\n")
        index = next(i for i, l in enumerate(lines) if l.startswith(ADR_DATE_PREFIX))

        def replace(i, value):
            new = list(lines)
            new[i] = value
            return "\n".join(new)
        moved = list(lines)
        date_line = moved.pop(index)
        moved.insert(len(moved) - 1, date_line)
        return {
            "un carácter en otra línea": replace(0, lines[0] + "x"),
            "una línea de más": text + "extra\n",
            "una línea de menos": "\n".join(lines[:-2] + [""]),
            "fecha en otra línea": "\n".join(moved),
            "fecha con formato inválido": replace(index, ADR_DATE_PREFIX + "2001-13-40"),
            "fecha de calendario inválida": replace(index, ADR_DATE_PREFIX + "2001-02-30"),
            "texto extra en la línea de la fecha": replace(index, lines[index] + " (editada)"),
        }

    def test_adr_no_recuperable_usa_hoy_y_queda_pendiente(self):
        reference = self.partial_install("referencia")
        variants = self.adr_variants((reference / ADR).read_text(encoding="utf-8"))
        for number, (label, content) in enumerate(variants.items()):
            with self.subTest(label):
                dest = self.partial_install(f"variante {number}")
                (dest / ADR).write_text(content, encoding="utf-8")
                adr_sum = sha256(dest / ADR)
                result = self.install(dest, day=D2)
                self.assertExit(result, 0)
                self.assertEqual(sha256(dest / ADR), adr_sum, "Modificó el ADR")
                self.assertPending(result, ADR, "contenido distinto")
                self.assertWarning(result, "no se pudo recuperar")
                self.assertEqual(self.read_version(dest).get("installed"), D2)

    def test_fecha_fuera_de_su_campo_no_se_recupera(self):
        dest = self.partial_install("fecha movida")
        lines = (dest / ADR).read_text(encoding="utf-8").split("\n")
        lines = [l for l in lines if not l.startswith(ADR_DATE_PREFIX)]
        lines.insert(len(lines) - 1, f"Escrito el {D1}.")
        lines.insert(2, ADR_DATE_PREFIX)
        (dest / ADR).write_text("\n".join(lines), encoding="utf-8")
        result = self.install(dest, day=D2)
        self.assertExit(result, 0)
        self.assertEqual(self.read_version(dest).get("installed"), D2)
        self.assertPending(result, ADR, "contenido distinto")

    def test_otra_plantilla_con_date_no_aporta_fecha(self):
        blueprint = self.blueprint_copy()
        write(blueprint, "core/docs/otra-plantilla.md", "# Otra\n\n- **Fecha:** {{DATE}}\n")
        dest = self.dest()
        self.assertExit(self.install(dest, blueprint=blueprint, day=D1), 0)
        self.assertIn(D1, (dest / "docs/otra-plantilla.md").read_text(), "La plantilla de prueba no recibió la fecha")
        self.assertTrue((dest / VERSION_FILE).is_file(), f"No existe {VERSION_FILE}")
        (dest / VERSION_FILE).unlink()
        (dest / ADR).unlink()
        result = self.install(dest, blueprint=blueprint, day=D2)
        self.assertExit(result, 0)
        self.assertEqual(self.read_version(dest).get("installed"), D2)
        self.assertEqual(self.adr_date(dest), D2)
        self.assertPending(result, "docs/otra-plantilla.md", "contenido distinto")

    def test_version_y_adr_con_fechas_distintas_adr_pendiente(self):
        dest = self.dest()
        self.assertExit(self.install(dest, day=D1), 0)
        text = (dest / ADR).read_text(encoding="utf-8").replace(ADR_DATE_PREFIX + D1, ADR_DATE_PREFIX + "2000-01-01")
        (dest / ADR).write_text(text, encoding="utf-8")
        adr_sum = sha256(dest / ADR)
        result = self.install(dest, day=D2)
        self.assertExit(result, 0)
        self.assertEqual(self.read_version(dest).get("installed"), D1)
        self.assertPending(result, ADR, "contenido distinto")
        self.assertEqual(sha256(dest / ADR), adr_sum)

    def test_installed_invalido_queda_pendiente(self):
        dest = self.dest()
        self.assertExit(self.install(dest, day=D1), 0)
        path = dest / VERSION_FILE
        self.assertEqual(self.read_version(dest).get("installed"), D1)
        path.write_text(path.read_text().replace(f"installed={D1}", "installed=2026-13-40"))
        version_sum = sha256(path)
        result = self.install(dest, day=D2)
        self.assertExit(result, 0)
        self.assertPending(result, VERSION_FILE, "contenido distinto")
        self.assertEqual(sha256(path), version_sum)
        self.assertIn(ADR, self.section(result, "Omitidos, idénticos")[1], "Debió usar la fecha recuperada del ADR")


class PartialFailure(InstallCase):
    """CA17 y CA19: fallo a mitad de la escritura y carpeta temporal limpia."""

    def test_fallo_parcial_codigo_1_y_reanudable(self):
        dest = self.dest()
        result = self.install(dest, day=D1, extra_bins=[self.failing_ln(3)])
        self.assertExit(result, 1)
        self.assertFalse((dest / VERSION_FILE).exists(), "Registró una instalación incompleta")
        created = self.section(result, "Creados")[1]
        self.assertEqual(len(created), 2, "Debe listar lo creado antes del fallo")
        extra = sorted(installed_files(dest) - expected_files())
        self.assertEqual(extra, [], "Quedaron temporales en el destino")
        self.assertEqual(os.listdir(self.tmpdir), [])

        again = self.install(dest, day=D2)
        self.assertExit(again, 0)
        self.assertEqual(installed_files(dest), expected_files())
        self.assertEqual(self.read_version(dest).get("installed"), self.adr_date(dest),
                         "La fecha de .blueprint/version debe coincidir con la del ADR")
        self.assertSectionCount(again, "Pendientes de revisión", 0)

    def test_tmpdir_queda_limpio(self):
        """Caracterización (3.1): ya pasa porque el install.sh anterior a T3 no usa $TMPDIR."""
        blueprint = self.blueprint_copy()
        a_file = self.base / "archivo"
        a_file.write_text("x\n")
        runs = {
            "instalación correcta": lambda: self.install(self.dest("ok")),
            "--dry-run": lambda: self.install(self.dest("seco"), "--dry-run"),
            "argumentos inválidos": lambda: self.run_install("--foo"),
            "destino inválido": lambda: self.install(a_file),
        }
        for label, run in runs.items():
            with self.subTest(label):
                run()
                self.assertEqual(os.listdir(self.tmpdir), [])
        with self.subTest("VERSION inválido"):
            self.set_version(blueprint, "v1\n")
            self.install(self.dest("version"), blueprint=blueprint)
            self.assertEqual(os.listdir(self.tmpdir), [])


class PathSafety(InstallCase):
    """CA25: no se sigue ningún enlace simbólico dentro del destino."""

    def linked_project(self, suffix=""):
        outside = self.base / f"afuera{suffix}"
        for rel in ("docs/señuelo.md", "gh/señuelo.yml", "bp/señuelo.txt"):
            write(outside, rel, "no tocar\n")
        write(outside, "gitignore", "propio\n")
        dest = self.dest(f"mi proyecto{suffix}")
        dest.mkdir()
        (dest / "docs").symlink_to(outside / "docs")
        (dest / ".github").symlink_to(outside / "gh")
        (dest / ".blueprint").symlink_to(outside / "bp")
        (dest / ".gitignore").symlink_to(outside / "gitignore")
        return dest, outside

    def test_enlace_en_docs_github_blueprint_no_se_sigue(self):
        for number, options in enumerate(([], ["--update-gitignore"])):
            with self.subTest(opciones=options):
                dest, outside = self.linked_project(f" {number}")
                before = snapshot(outside)
                result = self.install(dest, *options)
                self.assertExit(result, 0)
                self.assertEqual(snapshot(outside), before, "Se escribió a través de un enlace")
                for path, link in (("docs/glossary.md", "docs"), (".github/pull_request_template.md", ".github"),
                                   (VERSION_FILE, ".blueprint")):
                    self.assertPending(result, path, f"la ruta pasa por un enlace simbólico (`{link}`)")
                self.assertPending(result, ".gitignore", "enlace simbólico")
                self.assertTrue((dest / "AGENTS.md").is_file(), "El resto se instala")

    def test_enlace_interno_tampoco_se_sigue(self):
        dest = self.dest()
        (dest / "docs reales").mkdir(parents=True)
        (dest / "docs").symlink_to(dest / "docs reales")
        result = self.install(dest)
        self.assertExit(result, 0)
        self.assertEqual(os.listdir(dest / "docs reales"), [])
        self.assertPending(result, "docs/glossary.md", "la ruta pasa por un enlace simbólico (`docs`)")

    def test_update_gitignore_no_sigue_enlace(self):
        outside = self.base / "afuera"
        write(outside, "gitignore", "propio\n")
        dest = self.dest()
        dest.mkdir()
        (dest / ".gitignore").symlink_to(outside / "gitignore")
        before = snapshot(outside)
        result = self.install(dest, "--update-gitignore")
        self.assertExit(result, 0)
        self.assertEqual(snapshot(outside), before)
        self.assertPending(result, ".gitignore", "enlace simbólico")

    def test_update_gitignore_con_enlace_duro_no_modifica(self):
        outside = self.base / "afuera"
        write(outside, "gitignore", "propio\n")
        dest = self.dest()
        dest.mkdir()
        os.link(outside / "gitignore", dest / ".gitignore")
        before = sha256(outside / "gitignore")
        result = self.install(dest, "--update-gitignore")
        self.assertExit(result, 0)
        self.assertEqual(sha256(outside / "gitignore"), before)
        self.assertPending(result, ".gitignore", "enlace")
        self.assertSectionCount(result, "Modificados", 0)


class QualityGatesInstall(InstallCase):
    """Spec 0002, CA9: el workflow común, con API y sin ella, y CODE_PATHS del stack."""

    def workflow(self, dest: Path) -> str:
        path = dest / WORKFLOW
        self.assertTrue(path.is_file(), f"No se instaló {WORKFLOW}")
        return path.read_text(encoding="utf-8")

    def test_con_api_tres_jobs_sin_marcas(self):
        dest = self.dest()
        self.assertExit(self.install(dest), 0)
        text = self.workflow(dest)
        for job in ("  secrets:", "  changelog:", "  contract:"):
            self.assertIn(job, text)
        self.assertNotIn("if:api", text)
        self.assertNotIn("{{", text.replace("${{", ""))
        self.assertIn("CODE_PATHS: ''", text)

    def test_sin_api_sin_job_contract(self):
        dest = self.dest()
        self.assertExit(self.install(dest, "--no-api"), 0)
        text = self.workflow(dest)
        self.assertIn("  secrets:", text)
        self.assertIn("  changelog:", text)
        self.assertNotIn("contract", text)
        self.assertNotIn("if:api", text)

    def test_code_paths_del_stack(self):
        for stack in ("python-fastapi", "node-vite"):
            with self.subTest(stack):
                dest = self.dest(stack)
                self.assertExit(self.install(dest, "--stack", stack), 0)
                self.assertTrue((ROOT / "stacks" / stack / "code-paths").is_file(), "El stack no trae code-paths")
                expected = (ROOT / "stacks" / stack / "code-paths").read_text().strip()
                self.assertIn(f"CODE_PATHS: '{expected}'", self.workflow(dest))

    def test_workflow_previo_queda_pendiente(self):
        dest = self.dest()
        write(dest, WORKFLOW, "name: propio\n")
        result = self.install(dest)
        self.assertExit(result, 0)
        self.assertPending(result, WORKFLOW, "ya existe con contenido distinto")
        self.assertEqual((dest / WORKFLOW).read_text(), "name: propio\n")

    def test_reinstalar_no_reporta_el_workflow_propio_como_gate_duplicado(self):
        """Caracterización (4.1): ya pasa porque el instalador todavía no instala el workflow."""
        dest = self.dest()
        self.assertExit(self.install(dest), 0)
        result = self.install(dest)
        self.assertExit(result, 0)
        self.assertSectionCount(result, "Pendientes de revisión", 0)

    def test_gitignore_del_proyecto_ignora_blueprint_bin(self):
        dest = self.dest()
        self.assertExit(self.install(dest), 0)
        self.assertIn(".blueprint/bin/\n", (dest / ".gitignore").read_text())


class GatesEndToEnd(InstallCase):
    """Spec 0002, CA10: los gates corren desde .blueprint/tools/ en un destino instalado."""

    def git(self, dest, *args):
        return subprocess.run(["git", *args], cwd=dest, env={**os.environ, **GIT_ENV},
                              check=True, capture_output=True, text=True).stdout.strip()

    def gate(self, dest, tool, *args, env=None):
        result = subprocess.run(["bash", str(dest / ".blueprint/tools" / tool), *args], cwd=dest,
                                env={**os.environ, **GIT_ENV, **(env or {})}, capture_output=True, text=True)
        lines = result.stdout.strip().splitlines()
        return result.returncode, (lines[-1] if lines else "")

    def test_gates_desde_el_destino(self):
        dest = self.dest()
        dest.mkdir()
        self.git(dest, "init", "-q", "-b", "main")
        self.assertExit(self.install(dest, "--stack", "python-fastapi"), 0)
        self.assertTrue((dest / ".blueprint/stack/code-paths").is_file(), "El stack no trae code-paths")
        code_paths = (dest / ".blueprint/stack/code-paths").read_text().strip()
        self.git(dest, "add", "-A")
        self.git(dest, "commit", "-q", "-m", "inicio")
        base = self.git(dest, "rev-parse", "HEAD")

        write(dest, "app/main.py", "x = 1\n")
        write(dest, "docs/contract/openapi.json", '{"openapi": "3.1.0", "paths": {}}')
        self.git(dest, "add", "-A")
        self.git(dest, "commit", "-q", "-m", "feat: app y contrato")
        self.assertEqual(self.gate(dest, "check-changelog.sh", base, "HEAD", code_paths), (1, "Resultado: FALLÓ"))
        self.assertEqual(self.gate(dest, "check-contract.sh", base, "HEAD"), (0, "Resultado: NO APLICA"))
        self.assertEqual(self.gate(dest, "check-changelog.sh", "", "HEAD", code_paths), (3, "Resultado: NO EJECUTADO"))

        with open(dest / "CHANGELOG.md", "a", encoding="utf-8") as changelog:
            changelog.write("- app\n")
        self.git(dest, "commit", "-qam", "docs: changelog")
        self.assertEqual(self.gate(dest, "check-changelog.sh", base, "HEAD", code_paths), (0, "Resultado: APROBADO"))

        fake = self.base / "gitleaks falso"
        version = [l.split("=", 1)[1] for l in (dest / ".blueprint/tools/gitleaks.env").read_text().splitlines()
                   if l.startswith("GITLEAKS_VERSION=")][0]
        fake.write_text(f'#!/usr/bin/env bash\n[ "$1" = version ] && {{ echo {version}; exit 0; }}\n'
                        'p=""; for a in "$@"; do [ "$p" = --report-path ] && echo "[]" > "$a"; p="$a"; done\nexit 0\n')
        fake.chmod(0o755)
        self.assertEqual(self.gate(dest, "check-secrets.sh", env={"GITLEAKS": str(fake)}), (0, "Resultado: APROBADO"))


class InstalledTools(InstallCase):
    """CA16: check-changelog.sh funciona desde .blueprint/tools/ en un destino instalado."""

    def git(self, dest, *args):
        return subprocess.run(["git", *args], cwd=dest, env={**os.environ, **GIT_ENV},
                              check=True, capture_output=True, text=True).stdout.strip()

    def test_check_changelog_funciona_instalado(self):
        dest = self.dest()
        dest.mkdir()
        self.git(dest, "init", "-q", "-b", "main")
        self.assertExit(self.install(dest), 0)
        script = dest / ".blueprint/tools/check-changelog.sh"
        self.assertTrue(script.is_file(), "No se instaló .blueprint/tools/check-changelog.sh")
        write(dest, "src/app.py", "x = 1\n")
        self.git(dest, "add", "-A")
        self.git(dest, "commit", "-q", "-m", "inicio")
        base = self.git(dest, "rev-parse", "HEAD")

        def check():
            return subprocess.run(["bash", str(script), base, "HEAD", "^src/"], cwd=dest,
                                  env={**os.environ, **GIT_ENV}, capture_output=True, text=True)
        write(dest, "src/app.py", "x = 2\n")
        self.git(dest, "commit", "-qam", "feat: cambio sin changelog")
        self.assertEqual(check().returncode, 1, "Debe fallar con código y sin CHANGELOG")
        with open(dest / "CHANGELOG.md", "a", encoding="utf-8") as changelog:
            changelog.write("- cambio\n")
        self.git(dest, "commit", "-qam", "docs: changelog")
        self.assertEqual(check().returncode, 0, "Debe pasar con CHANGELOG")


if __name__ == "__main__":
    unittest.main()
