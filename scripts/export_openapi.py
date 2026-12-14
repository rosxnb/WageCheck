"""Writes the API description that the web app's types are generated from."""

import json
from pathlib import Path

from wagecheck.api import app

OUTPUT = Path(__file__).parent.parent / "web" / "openapi.json"


def describe_api() -> str:
    return json.dumps(app.openapi(), indent=2, sort_keys=True, ensure_ascii=False) + "\n"


if __name__ == "__main__":
    OUTPUT.write_text(describe_api(), encoding="utf-8")
