import json
from pathlib import Path

from ariadna.api import app

CONTRACT = Path(__file__).resolve().parents[2] / "openapi.json"


def render() -> str:
    return json.dumps(app.openapi(), indent=2, ensure_ascii=False) + "\n"


if __name__ == "__main__":
    CONTRACT.write_text(render(), encoding="utf-8")
