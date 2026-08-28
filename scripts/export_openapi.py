"""Regenerates openapi.yaml at the repo root from the live FastAPI schema.

    python -m scripts.export_openapi
"""

from __future__ import annotations

from pathlib import Path

import yaml

from app.main import app

OUTPUT_PATH = Path(__file__).resolve().parent.parent / "openapi.yaml"


def export() -> None:
    schema = app.openapi()
    OUTPUT_PATH.write_text(yaml.safe_dump(schema, sort_keys=False, allow_unicode=True))
    print(f"Wrote {OUTPUT_PATH}")


if __name__ == "__main__":
    export()
