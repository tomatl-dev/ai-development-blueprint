"""Write the API contract (OpenAPI) to docs/contract/openapi.json.

    python -m app.scripts.export_openapi          # rewrite the file
    python -m app.scripts.export_openapi --check  # fail if the file is stale (CI)

The file is versioned so every change to the API shows up in the diff of the
PR, and the CI can tell a compatible change from one that breaks the front.
"""

import argparse
import json
import sys
from pathlib import Path

from app.main import app

CONTRACT = Path(__file__).resolve().parents[2] / "docs" / "contrato" / "openapi.json"


def render() -> str:
    return json.dumps(app.openapi(), indent=2, ensure_ascii=False, sort_keys=True) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="only check that the file is up to date")
    args = parser.parse_args()

    current = render()
    if args.check:
        if not CONTRACT.exists() or CONTRACT.read_text(encoding="utf-8") != current:
            print(
                f"{CONTRACT.relative_to(Path.cwd()) if CONTRACT.is_relative_to(Path.cwd()) else CONTRACT} está desactualizado. "
                "Corre: python -m app.scripts.export_openapi",
                file=sys.stderr,
            )
            return 1
        print("El contrato está al día.")
        return 0

    CONTRACT.parent.mkdir(parents=True, exist_ok=True)
    CONTRACT.write_text(current, encoding="utf-8")
    print(f"Escrito {CONTRACT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
