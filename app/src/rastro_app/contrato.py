"""Grava o OpenAPI do app em contratos/openapi.json (o contrato versionado).

uv run python -m rastro_app.contrato
"""

import json
from pathlib import Path

from rastro_app.main import app

DESTINO = Path("contratos/openapi.json")


def main() -> None:
    DESTINO.write_text(
        json.dumps(app.openapi(), ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    )
    print(f"gravado {DESTINO}")


if __name__ == "__main__":
    main()
