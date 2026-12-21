"""Exportiert das OpenAPI-Dokument der API nach docs/openapi.json (Vertrag, ADR-012).

Aufruf (aus backend/):  python scripts/export_openapi.py [Zieldatei]

Die App wird mit einem Wegwerf-Schlüssel und einer temporären Datenbank gebaut; es werden keine Daten gelesen.
"""
from __future__ import annotations

import base64
import json
import secrets
import sys
import tempfile
from pathlib import Path

from expense_tracker.adapters.inbound.http import create_app
from expense_tracker.bootstrap.config import Settings
from expense_tracker.bootstrap.container import build_container

DEFAULT_TARGET = Path(__file__).resolve().parents[2] / "docs" / "openapi.json"


def export(target: Path) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        settings = Settings(
            db_path=Path(tmp) / "openapi.db",
            host="127.0.0.1",
            port=8000,
            max_upload_mb=10,
            frontend_dist=Path(tmp) / "kein-frontend",
        )
        key = base64.b64encode(secrets.token_bytes(32)).decode()
        container = build_container(settings, {"SET_MASTER_KEY": key})
        try:
            document = create_app(container.api).openapi()
        finally:
            container.close()
    target.write_text(json.dumps(document, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"OpenAPI-Dokument geschrieben: {target}")


if __name__ == "__main__":
    export(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_TARGET)
