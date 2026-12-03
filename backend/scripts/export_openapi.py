"""Write the API specification to docs/openapi.json.

Run from the backend folder:  uv run python -m scripts.export_openapi
Run it again whenever endpoints change, so the committed file matches the code.
"""

import json
from pathlib import Path

from app.main import app

OUTPUT = Path(__file__).resolve().parents[2] / "docs" / "openapi.json"


def main() -> None:
    """Save FastAPI's OpenAPI document, which is built from the endpoint code itself."""
    OUTPUT.write_text(json.dumps(app.openapi(), indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {OUTPUT}")


if __name__ == "__main__":
    main()
