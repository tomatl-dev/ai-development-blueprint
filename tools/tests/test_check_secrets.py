"""Pruebas de check-secrets.sh (spec 0002 §3 y CA6).

- Con un Gitleaks falso: estados, códigos y qué campos del reporte se imprimen.
- Con el Gitleaks real (variable GITLEAKS, .blueprint/bin/gitleaks del blueprint
  o PATH): detecta un secreto de prueba generado al correr la prueba, que nunca
  se commitea al blueprint. Si no está, el caso queda OMITIDO y T4 no se cierra.
"""

import json
import os
import secrets
import shutil
import string
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _gitrepo import TOOLS, GitRepo  # noqa: E402

SCRIPT = TOOLS / "check-secrets.sh"
ENV_FILE = TOOLS / "gitleaks.env"
ROOT = TOOLS.parent


def pinned_version() -> str:
    for line in ENV_FILE.read_text().splitlines() if ENV_FILE.is_file() else []:
        if line.startswith("GITLEAKS_VERSION="):
            return line.split("=", 1)[1].strip()
    return ""


def real_gitleaks() -> str | None:
    for candidate in (os.environ.get("GITLEAKS"), str(ROOT / ".blueprint/bin/gitleaks"), shutil.which("gitleaks")):
        if candidate and os.access(candidate, os.X_OK):
            return candidate
    return None


def last_line(result) -> str:
    lines = result.stdout.strip().splitlines()
    return lines[-1] if lines else ""


SECRET_VALUE = "valor-secreto-que-no-debe-salir"
FAKE_FINDING = {
    "RuleID": "github-pat", "Description": "GitHub PAT", "File": "config/app.env", "StartLine": 3,
    "Commit": "0123456789abcdef0123456789abcdef01234567", "Secret": SECRET_VALUE, "Match": f"TOKEN={SECRET_VALUE}",
    "Author": "Test", "Email": "test@example.invalid", "Fingerprint": "0123456789abcdef0123456789abcdef01234567:config/app.env:github-pat:3",
}


class FakeGitleaks(unittest.TestCase):
    """Estados con un Gitleaks falso: responde a `version` y escribe el reporte pedido."""

    def setUp(self):
        self.repo = GitRepo()
        self.repo.commit("inicio", {"README.md": "hola\n"})
        self.bin = self.repo.path / ".fake bin"
        self.bin.mkdir()
        self.fake = self.bin / "gitleaks"

    def tearDown(self):
        self.repo.close()

    def make_fake(self, version=None, findings=None, exit_code=None, args_log=None):
        version = version or pinned_version() or "0.0.0"
        report = json.dumps(findings or [])
        log = f'printf "%s\\n" "$*" >> "{args_log}"' if args_log else ":"
        leak_code = "9" if findings else "0"
        code = exit_code if exit_code is not None else None
        self.fake.write_text(f"""#!/usr/bin/env bash
{log}
if [ "$1" = version ]; then echo "{version}"; exit 0; fi
out=""; prev=""; leak="{leak_code}"
for a in "$@"; do
  [ "$prev" = --report-path ] && out="$a"
  case "$a" in --exit-code=*) leak="${{a#--exit-code=}}" ;; esac
  [ "$prev" = --exit-code ] && leak="$a"
  prev="$a"
done
echo "INF fake gitleaks; email test@example.invalid; secreto {SECRET_VALUE}" >&2
[ -n "$out" ] && printf '%s' '{report}' > "$out"
{f"exit {code}" if code is not None else '[ "' + leak_code + '" = 9 ] && exit "$leak"; exit 0'}
""")
        self.fake.chmod(0o755)

    def run_secrets(self, *args, gitleaks=None, extra_env=None):
        env = {**self.repo.env, **(extra_env or {})}
        if gitleaks is not None:
            env["GITLEAKS"] = str(gitleaks)
        return subprocess.run(["bash", str(SCRIPT), *args], cwd=self.repo.path, env=env, capture_output=True, text=True)

    def assertState(self, result, code: int, state: str):
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        self.assertEqual(last_line(result), f"Resultado: {state}", result.stdout)

    def test_version_fijada_en_gitleaks_env(self):
        self.assertTrue(ENV_FILE.is_file(), "Falta tools/gitleaks.env")
        text = ENV_FILE.read_text()
        self.assertRegex(text, r"(?m)^GITLEAKS_VERSION=\d+\.\d+\.\d+$")
        self.assertRegex(text, r"(?m)^GITLEAKS_SHA256_LINUX_X64=[0-9a-f]{64}$")

    def test_sin_secretos_aprobado(self):
        self.make_fake()
        self.assertState(self.run_secrets(gitleaks=self.fake), 0, "APROBADO")

    def test_con_secreto_falla_sin_mostrar_valor_ni_correo(self):
        self.make_fake(findings=[FAKE_FINDING])
        result = self.run_secrets(gitleaks=self.fake)
        self.assertState(result, 1, "FALLÓ")
        output = result.stdout + result.stderr
        for text in ("github-pat", "config/app.env", "3", "0123456789ab", FAKE_FINDING["Fingerprint"]):
            self.assertIn(text, output)
        for text in (SECRET_VALUE, "test@example.invalid"):
            self.assertNotIn(text, output)
        self.assertIn("::error", result.stdout)

    def test_usa_redact_y_reporte_json(self):
        log = self.repo.path / ".args.log"
        self.make_fake(args_log=log)
        self.run_secrets(gitleaks=self.fake)
        self.assertTrue(log.is_file(), "check-secrets.sh no llamó a Gitleaks")
        calls = log.read_text()
        self.assertIn("--redact", calls)
        self.assertIn("--report-format json", calls)

    def test_con_base_revisa_solo_el_rango(self):
        log = self.repo.path / ".args.log"
        base = self.repo.git("rev-parse", "HEAD")
        self.repo.commit("otro", {"b.txt": "b\n"})
        self.make_fake(args_log=log)
        self.assertState(self.run_secrets(base, gitleaks=self.fake), 0, "APROBADO")
        self.assertTrue(log.is_file())
        self.assertIn(f"{base}..HEAD", log.read_text())

    def test_base_vacia_o_ceros_revisa_todo_el_historial(self):
        for base in ("", "0" * 40):
            with self.subTest(base=base):
                log = self.repo.path / f".args {len(base)}.log"
                self.make_fake(args_log=log)
                self.assertState(self.run_secrets(base, gitleaks=self.fake), 0, "APROBADO")
                self.assertTrue(log.is_file())
                self.assertNotIn("..HEAD", log.read_text())

    def test_base_inexistente_no_ejecutado(self):
        self.make_fake()
        self.assertState(self.run_secrets("f" * 40, gitleaks=self.fake), 3, "NO EJECUTADO")

    def test_sin_gitleaks_no_ejecutado(self):
        env = {"PATH": "/usr/bin:/bin"}
        result = self.run_secrets(gitleaks="/nonexistent/gitleaks", extra_env=env)
        self.assertState(result, 3, "NO EJECUTADO")
        self.assertIn("get-gitleaks.sh", result.stdout)

    def test_otra_version_no_ejecutado(self):
        self.make_fake(version="1.0.0")
        result = self.run_secrets(gitleaks=self.fake)
        self.assertState(result, 3, "NO EJECUTADO")
        self.assertIn("versión", result.stdout)

    def test_error_de_gitleaks_no_ejecutado(self):
        self.make_fake(exit_code=1)
        self.assertState(self.run_secrets(gitleaks=self.fake), 3, "NO EJECUTADO")

    def test_busca_gitleaks_en_blueprint_bin(self):
        self.make_fake()
        target = self.repo.path / ".blueprint/bin"
        target.mkdir(parents=True)
        shutil.copy2(self.fake, target / "gitleaks")
        env = {"PATH": "/usr/bin:/bin"}
        self.assertState(self.run_secrets(extra_env=env), 0, "APROBADO")

    def test_fuera_de_un_repo_no_ejecutado(self):
        self.make_fake()
        outside = self.repo.path.parent / "fuera de repo"
        outside.mkdir(exist_ok=True)
        try:
            env = {**self.repo.env, "GITLEAKS": str(self.fake), "GIT_CEILING_DIRECTORIES": str(self.repo.path.parent)}
            result = subprocess.run(["bash", str(SCRIPT)], cwd=outside, env=env, capture_output=True, text=True)
            self.assertState(result, 3, "NO EJECUTADO")
        finally:
            shutil.rmtree(outside)


@unittest.skipUnless(real_gitleaks(), "OMITIDO: Gitleaks no está disponible (corre tools/get-gitleaks.sh); CA6 queda sin verificar")
class RealGitleaks(unittest.TestCase):
    """CA6 con el Gitleaks real y un secreto generado al correr la prueba."""

    def setUp(self):
        self.repo = GitRepo()
        self.env = {**self.repo.env, "GITLEAKS": real_gitleaks()}

    def tearDown(self):
        self.repo.close()

    def run_secrets(self):
        return subprocess.run(["bash", str(SCRIPT)], cwd=self.repo.path, env=self.env, capture_output=True, text=True)

    def test_detecta_secreto_sin_mostrarlo(self):
        token = "ghp_" + "".join(secrets.choice(string.ascii_letters + string.digits) for _ in range(36))
        self.repo.commit("inicio", {"README.md": "hola\n"})
        self.repo.commit("config", {"config/app.env": f"# credenciales\nAPP=demo\nGITHUB_TOKEN={token}\n"})
        result = self.run_secrets()
        output = result.stdout + result.stderr
        self.assertEqual(result.returncode, 1, output)
        self.assertEqual(last_line(result), "Resultado: FALLÓ")
        self.assertIn("config/app.env", output)
        self.assertIn(":3", output)
        self.assertNotIn(token, output)
        self.assertNotIn(token[4:], output)
        self.assertNotIn("test@example.invalid", output)

        fingerprints = [l.split("huella: ", 1)[1].strip() for l in output.splitlines() if "huella: " in l]
        self.assertTrue(fingerprints, "La salida debe dar la huella para .gitleaksignore")
        self.repo.write(".gitleaksignore", "\n".join(fingerprints) + "\n")
        again = self.run_secrets()
        self.assertEqual(again.returncode, 0, again.stdout + again.stderr)
        self.assertEqual(last_line(again), "Resultado: APROBADO")

    def test_sin_secretos_aprobado(self):
        self.repo.commit("inicio", {"README.md": "hola\n", "src/app.py": "print('hola')\n"})
        result = self.run_secrets()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(last_line(result), "Resultado: APROBADO")


if __name__ == "__main__":
    unittest.main()
