"""CSRF über „einfache“ Cross-Origin-Anfragen (Phase 4, Review R8; ADR-024).

Eine fremde Webseite kann den Browser Anfragen an http://127.0.0.1:8000 schicken lassen. Der Host-Header ist dann
127.0.0.1 – die Host-Prüfung greift also nicht. Fehlendes CORS verhindert nur das LESEN der Antwort. Ohne Preflight
gesendet werden aber „einfache“ Anfragen: GET/POST mit `application/x-www-form-urlencoded`, `multipart/form-data` oder
`text/plain` (https://developer.mozilla.org/en-US/docs/Web/HTTP/CORS#simple_requests). PATCH und JSON lösen immer
einen Preflight aus, der ohne CORS scheitert.

Diese Tests belegen, dass einfache Anfragen keine Daten ändern können:
- JSON-Endpunkte lesen den Body nur mit JSON-Content-Type (FastAPI seit 0.65.2).
- Der Import (multipart, also „einfach“) braucht eine Konto-ID; die ist eine zufällige UUID4 und für die fremde Seite
  nicht lesbar (Antworten auf GET sind cross-origin gesperrt).
"""
from __future__ import annotations

import json
import uuid

from fastapi.testclient import TestClient

from .conftest import create_account, upload

EVIL_ORIGIN = {"Origin": "https://evil.example"}


def test_account_cannot_be_created_with_form_or_text_plain(client: TestClient) -> None:
    form = client.post("/api/v1/accounts", data={"name": "Fremd"}, headers=EVIL_ORIGIN)
    text = client.post(
        "/api/v1/accounts",
        content=json.dumps({"name": "Fremd"}),
        headers={**EVIL_ORIGIN, "Content-Type": "text/plain"},
    )
    assert form.status_code == 422 and text.status_code == 422
    assert client.get("/api/v1/accounts").json() == []


def test_import_without_known_account_id_stores_nothing(client: TestClient) -> None:
    create_account(client, "Girokonto")  # existiert, ihre ID kennt die fremde Seite aber nicht
    guessed = str(uuid.uuid4())
    response = client.post(
        "/api/v1/imports",
        data={"accountId": guessed},
        files={"file": ("x.csv", b"Buchungsdatum;Betrag;Partnername\n01.10.2026;-1,00;FAKE\n")},
        headers=EVIL_ORIGIN,
    )
    assert response.status_code == 404
    assert client.get("/api/v1/transactions").json()["total"] == 0


def test_account_ids_are_random_uuid4(client: TestClient) -> None:
    ids = {create_account(client, f"Konto {i}") for i in range(3)}
    assert all(uuid.UUID(i).version == 4 for i in ids)
    assert len(ids) == 3


def test_same_origin_import_still_works(client: TestClient) -> None:
    """Gegenprobe: Die eigene Oberfläche (gleicher Ursprung) ist nicht betroffen."""
    account = create_account(client, "Girokonto")
    response = upload(client, account, "george-girokonto-2026-10.csv")
    assert response.status_code == 200
