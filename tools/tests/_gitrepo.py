"""Repo git temporal y aislado para probar los scripts de CI.

Usa una identidad ficticia y no lee la configuración global ni la del sistema,
así que los tests no dependen de la máquina ni exponen datos de quien los corre.
"""

import os
import subprocess
import tempfile
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]

GIT_ENV = {
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_AUTHOR_NAME": "Test",
    "GIT_AUTHOR_EMAIL": "test@example.invalid",
    "GIT_COMMITTER_NAME": "Test",
    "GIT_COMMITTER_EMAIL": "test@example.invalid",
}


class GitRepo:
    def __init__(self):
        self._tmp = tempfile.TemporaryDirectory(prefix="blueprint test ")  # con espacio a propósito
        self.path = Path(self._tmp.name)
        self.env = {**os.environ, **GIT_ENV}
        self.git("init", "-q", "-b", "main")

    def close(self):
        self._tmp.cleanup()

    def git(self, *args) -> str:
        return subprocess.run(["git", *args], cwd=self.path, env=self.env, check=True, capture_output=True, text=True).stdout.strip()

    def write(self, rel: str, content: str):
        target = self.path / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")

    def commit(self, message: str, files: dict[str, str] | None = None) -> str:
        """Escribe files (ruta relativa → contenido) y hace un commit; devuelve su hash."""
        for rel, content in (files or {}).items():
            self.write(rel, content)
        self.git("add", "-A")
        self.git("commit", "-q", "--allow-empty", "-m", message)
        return self.git("rev-parse", "HEAD")

    def run(self, script: Path, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(["bash", str(script), *args], cwd=self.path, env=self.env, capture_output=True, text=True)
