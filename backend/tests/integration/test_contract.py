"""Vertrag zwischen Backend, OpenAPI-Dokument und Frontend-Typen (ADR-012, architecture.md 8).

Phase 4: Der TypeScript-Client ist handgeschrieben statt generiert (bewusste Abweichung von ADR-012,
docs/implementation.md 10). Damit fehlt der Mechanismus, der Abweichungen zwischen Backend und Frontend sonst
verhindert. Diese Tests übernehmen das: Sie schlagen fehl, sobald eine Seite einen Wert ergänzt, die andere nicht.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from fastapi.testclient import TestClient

from expense_tracker.adapters.inbound.http import problems
from expense_tracker.domain.categories import Category, CategorySource
from expense_tracker.domain.query import SortKey

REPO_ROOT = Path(__file__).resolve().parents[3]
OPENAPI_DOC = REPO_ROOT / "docs" / "openapi.json"
FRONTEND_TYPES = REPO_ROOT / "frontend" / "src" / "api" / "types.ts"


def _ts_union(name: str) -> set[str]:
    """Liest die String-Literale eines `export type Name = | 'A' | 'B'` aus types.ts (Kommentarzeilen ignoriert)."""
    source = FRONTEND_TYPES.read_text(encoding="utf-8")
    block = re.search(rf"export type {name} =(.*?)(?:\n\n|\nexport )", source, re.DOTALL)
    assert block, f"Typ {name} nicht in {FRONTEND_TYPES} gefunden"
    code = "\n".join(line.split("//", 1)[0] for line in block.group(1).splitlines())
    return set(re.findall(r"'([^']+)'", code))


def test_committed_openapi_document_matches_the_app(client: TestClient) -> None:
    """docs/openapi.json ist der veröffentlichte Vertrag; neu erzeugen mit `python scripts/export_openapi.py`."""
    committed = json.loads(OPENAPI_DOC.read_text(encoding="utf-8"))
    assert client.app.openapi() == committed, "docs/openapi.json ist veraltet – scripts/export_openapi.py ausführen"


def test_frontend_category_ids_match_backend() -> None:
    assert _ts_union("CategoryId") == {c.value for c in Category}


def test_frontend_category_sources_match_backend() -> None:
    assert _ts_union("CategorySource") == {s.value for s in CategorySource}


def test_frontend_sort_keys_match_backend() -> None:
    assert _ts_union("TransactionSort") == {s.value for s in SortKey}


def test_frontend_knows_every_backend_error_code() -> None:
    """Fehlercodes aus problems.py (architecture.md 8.8 und Ergänzungen) müssen im Frontend-Typ ErrorCode stehen."""
    frontend = _ts_union("ErrorCode")
    client_only = {"NETWORK_ERROR", "UNEXPECTED_RESPONSE"}
    backend = set(problems._CODES)
    assert backend - frontend == set(), "Im Frontend fehlen Codes"
    assert frontend - backend - client_only == set(), "Im Frontend stehen Codes, die das Backend nicht kennt"
