"""Todo enlace relativo de los .md del repo apunta a un archivo existente.

Se revisan los enlaces Markdown `[texto](destino)` fuera de bloques de código y
de código en línea. Se ignoran las URL absolutas, los anclajes sueltos (`#…`) y
`docs/research/`, que es privado y está fuera de git.

No hay excepciones (T3, CA18): una plantilla no enlaza archivos que el blueprint
no instala, como el README del proyecto destino.
"""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXCLUDED = (ROOT / ".git", ROOT / "docs" / "research")
LINK = re.compile(r"(?<!\!)\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
INLINE_CODE = re.compile(r"`[^`]*`")
EXTERNAL = re.compile(r"^(?:[a-z][a-z0-9+.-]*:|//|#)", re.IGNORECASE)


def markdown_files():
    for path in sorted(ROOT.rglob("*.md")):
        if not any(path.is_relative_to(ex) for ex in EXCLUDED):
            yield path


def relative_links(path: Path):
    in_fence = False
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        for target in LINK.findall(INLINE_CODE.sub("", line)):
            if not EXTERNAL.match(target):
                yield number, target


class Links(unittest.TestCase):
    def test_hay_markdown_que_revisar(self):
        self.assertTrue(any(markdown_files()))

    def test_enlaces_relativos_apuntan_a_archivos_existentes(self):
        broken = []
        for path in markdown_files():
            for number, target in relative_links(path):
                file_part = target.split("#", 1)[0]
                if file_part and not (path.parent / file_part).exists():
                    broken.append(f"{path.relative_to(ROOT)}:{number} → {target}")
        self.assertEqual(broken, [], "Enlaces rotos:\n" + "\n".join(broken))


if __name__ == "__main__":
    unittest.main()
