"""Writes `web/openapi.json`, the schema the SPA's types come from (then
`npm run gen:api` in `web/`). A test fails while the file is out of date.

    uv run python -m luatgt.api.openapi
"""

import json
from pathlib import Path
from typing import Any

from luatgt.api.main import Settings, create_app

TARGET = Path(__file__).parents[3] / "web" / "openapi.json"


def app_schema() -> dict[str, Any]:
    return create_app(settings=Settings()).openapi()


if __name__ == "__main__":
    text = json.dumps(app_schema(), ensure_ascii=False, indent=1)
    TARGET.write_text(text + "\n", encoding="utf-8", newline="\n")
