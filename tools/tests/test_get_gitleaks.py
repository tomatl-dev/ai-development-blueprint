"""Pruebas de get-gitleaks.sh (spec 0002 §5 y CA7) con un `curl` falso: no descarga nada.

El script lee la versión y el SHA-256 de gitleaks.env (junto a él), verifica el
checksum antes de extraer y deja el binario en <destino>/gitleaks.
"""

import hashlib
import io
import os
import shutil
import subprocess
import tarfile
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
SCRIPT = TOOLS / "get-gitleaks.sh"
VERSION = "9.9.9"


def fake_tarball(version: str) -> bytes:
    """Tarball como el del release, con un `gitleaks` que responde a `version`."""
    script = f"#!/usr/bin/env bash\n[ \"$1\" = version ] && echo {version}\n".encode()
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as tar:
        for name, data in (("LICENSE", b"MIT\n"), ("README.md", b"gitleaks\n"), ("gitleaks", script)):
            info = tarfile.TarInfo(name)
            info.size = len(data)
            info.mode = 0o755 if name == "gitleaks" else 0o644
            tar.addfile(info, io.BytesIO(data))
    return buffer.getvalue()


class GetGitleaks(unittest.TestCase):
    def setUp(self):
        self.assertTrue(SCRIPT.is_file(), "Falta tools/get-gitleaks.sh")
        self._tmp = tempfile.TemporaryDirectory(prefix="get gitleaks ")
        self.base = Path(self._tmp.name)
        self.tools = self.base / "tools"
        self.tools.mkdir()
        shutil.copy2(SCRIPT, self.tools / "get-gitleaks.sh")
        self.tarball = self.base / "release.tar.gz"
        self.tarball.write_bytes(fake_tarball(VERSION))
        self.sha = hashlib.sha256(self.tarball.read_bytes()).hexdigest()
        self.bin = self.base / "bin falso"
        self.bin.mkdir()
        self.curl_log = self.base / "curl.log"
        (self.bin / "curl").write_text(
            "#!/usr/bin/env bash\n"
            f'echo "$*" >> "{self.curl_log}"\n'
            'out=""; prev=""; for a in "$@"; do [ "$prev" = -o ] && out="$a"; prev="$a"; done\n'
            f'cp "{self.tarball}" "$out"\n'
        )
        (self.bin / "curl").chmod(0o755)
        self.dest = self.base / "destino con espacios"
        self.tmpdir = self.base / "tmp"
        self.tmpdir.mkdir()

    def tearDown(self):
        self._tmp.cleanup()

    def write_env(self, sha: str, version: str = VERSION):
        (self.tools / "gitleaks.env").write_text(
            f"# Versión fija de Gitleaks\nGITLEAKS_VERSION={version}\nGITLEAKS_SHA256_LINUX_X64={sha}\n")

    def run_get(self, *args, path=None):
        env = {**os.environ, "TMPDIR": str(self.tmpdir), "PATH": path or f"{self.bin}:{os.environ['PATH']}"}
        return subprocess.run([shutil.which("bash"), str(self.tools / "get-gitleaks.sh"), *args], cwd=self.base,
                              env=env, capture_output=True, text=True)

    def last(self, result):
        lines = result.stdout.strip().splitlines()
        return lines[-1] if lines else ""

    def test_checksum_correcto_instala(self):
        self.write_env(self.sha)
        result = self.run_get(str(self.dest))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(self.last(result), "Resultado: APROBADO")
        binary = self.dest / "gitleaks"
        self.assertTrue(binary.is_file() and os.access(binary, os.X_OK))
        self.assertEqual(subprocess.run([str(binary), "version"], capture_output=True, text=True).stdout.strip(), VERSION)
        self.assertIn(f"/v{VERSION}/gitleaks_{VERSION}_linux_x64.tar.gz", self.curl_log.read_text())
        self.assertEqual(sorted(p.name for p in self.dest.iterdir()), ["gitleaks"])
        self.assertEqual(os.listdir(self.tmpdir), [])

    def test_checksum_distinto_no_instala(self):
        self.write_env("0" * 64)
        result = self.run_get(str(self.dest))
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertEqual(self.last(result), "Resultado: FALLÓ")
        self.assertIn("checksum", result.stdout.lower())
        self.assertFalse((self.dest / "gitleaks").exists())
        self.assertEqual(os.listdir(self.tmpdir), [])

    def test_ya_instalado_no_descarga(self):
        self.write_env(self.sha)
        self.assertEqual(self.run_get(str(self.dest)).returncode, 0)
        self.curl_log.unlink()
        result = self.run_get(str(self.dest))
        self.assertEqual(result.returncode, 0)
        self.assertFalse(self.curl_log.exists(), "Descargó otra vez una versión ya instalada")

    def test_otra_version_instalada_se_reemplaza(self):
        self.write_env(self.sha)
        self.dest.mkdir()
        (self.dest / "gitleaks").write_text("#!/usr/bin/env bash\necho 1.0.0\n")
        (self.dest / "gitleaks").chmod(0o755)
        self.assertEqual(self.run_get(str(self.dest)).returncode, 0)
        self.assertEqual(subprocess.run([str(self.dest / "gitleaks"), "version"], capture_output=True, text=True).stdout.strip(), VERSION)

    def test_destino_por_defecto_es_blueprint_bin_del_repo(self):
        self.write_env(self.sha)
        repo = self.base / "repo"
        repo.mkdir()
        subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
        env = {**os.environ, "TMPDIR": str(self.tmpdir), "PATH": f"{self.bin}:{os.environ['PATH']}"}
        result = subprocess.run(["bash", str(self.tools / "get-gitleaks.sh")], cwd=repo, env=env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue((repo / ".blueprint/bin/gitleaks").is_file())

    def test_sin_curl_no_ejecutado(self):
        self.write_env(self.sha)
        folder = self.base / "bin sin curl"
        folder.mkdir()
        for name in ("uname", "mktemp", "rm", "sha256sum", "tar", "mkdir", "mv", "chmod", "cut", "git", "dirname", "grep"):
            found = shutil.which(name)
            if found:
                (folder / name).symlink_to(found)
        result = self.run_get(str(self.dest), path=str(folder))
        self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
        self.assertEqual(self.last(result), "Resultado: NO EJECUTADO")

    def test_otra_plataforma_no_ejecutado(self):
        self.write_env(self.sha)
        (self.bin / "uname").write_text('#!/usr/bin/env bash\n[ "$1" = -m ] && echo aarch64 || echo Darwin\n')
        (self.bin / "uname").chmod(0o755)
        result = self.run_get(str(self.dest))
        self.assertEqual(result.returncode, 3, result.stdout + result.stderr)
        self.assertEqual(self.last(result), "Resultado: NO EJECUTADO")
        self.assertFalse(self.dest.exists())

    def test_sin_gitleaks_env_no_ejecutado(self):
        result = self.run_get(str(self.dest))
        self.assertEqual(result.returncode, 3)
        self.assertEqual(self.last(result), "Resultado: NO EJECUTADO")


if __name__ == "__main__":
    unittest.main()
