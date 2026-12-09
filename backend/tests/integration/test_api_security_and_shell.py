"""Host-Prüfung, kein CORS (ADR-024), Auslieferung des Frontends (ADR-016), Health, Neustart (US-05)."""
from __future__ import annotations

import base64
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from expense_tracker.application.errors import DecryptionError

from .conftest import AppFactory, create_account, upload


def test_health(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "schemaVersion": "1"}


@pytest.mark.parametrize("host", ["127.0.0.1", "127.0.0.1:8000", "localhost", "localhost:5173", "LOCALHOST:8000"])
def test_allowed_hosts(client: TestClient, host: str) -> None:
    assert client.get("/health", headers={"host": host}).status_code == 200


@pytest.mark.parametrize(
    "host",
    [
        "evil.example", "evil.example:8000", "127.0.0.1.evil.example", "0.0.0.0:8000", "",
        # Review F: Port-Teil wurde nicht geprüft – alles nach dem letzten „:“ wurde abgeschnitten.
        "localhost:8000@evil.example", "localhost:evil.example", "127.0.0.1:", "localhost:99999999",
        "[::1]:8000", "localhost.:8000", "127.0.0.1:8000:8000",
    ],
)  # fmt: skip
def test_foreign_host_rejected(client: TestClient, host: str) -> None:
    response = client.get("/api/v1/accounts", headers={"host": host})
    assert response.status_code == 400
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.json()["code"] == "HOST_NOT_ALLOWED"


def test_foreign_host_rejected_before_upload_is_read(client: TestClient) -> None:
    response = client.post(
        "/api/v1/imports", headers={"host": "evil.example"}, data={"accountId": "x"}, files={"file": ("a.csv", b"x")}
    )
    assert response.status_code == 400


def test_no_cors_headers(client: TestClient) -> None:
    origin = {"origin": "http://evil.example"}
    response = client.get("/api/v1/categories", headers=origin)
    assert response.status_code == 200
    assert not any(h.lower().startswith("access-control-") for h in response.headers)
    preflight = client.options(
        "/api/v1/accounts", headers={**origin, "access-control-request-method": "POST"}
    )
    assert preflight.status_code == 405
    assert "access-control-allow-origin" not in preflight.headers


def test_reference_data(client: TestClient) -> None:
    categories = client.get("/api/v1/categories").json()
    assert len(categories) == 12
    assert categories[0] == {"id": "GROCERIES", "label": "Groceries", "kind": "expense", "assignable": True}
    assert {"id": "UNKNOWN", "label": "UNKNOWN", "kind": "unknown", "assignable": False} in categories
    assert {"id": "INCOME", "label": "Income", "kind": "income", "assignable": False} in categories
    formats = client.get("/api/v1/import-formats").json()
    assert formats == [
        {"id": "george-at", "label": "George (Erste Bank & Sparkassen, Österreich)", "fileTypes": ["csv", "xlsx"]}
    ]


def test_account_shape(client: TestClient) -> None:
    response = client.post("/api/v1/accounts", json={"name": "  Girokonto Erste Bank  "})
    body = response.json()
    assert set(body) == {"id", "name", "createdAt"}
    assert body["name"] == "Girokonto Erste Bank"
    assert body["createdAt"].endswith("Z") and "." not in body["createdAt"]


def test_transaction_shape_matches_contract(client: TestClient) -> None:
    acc = create_account(client, "Giro")
    upload(client, acc, "george-girokonto-2026-10.csv")
    body = client.get("/api/v1/transactions", params={"limit": 2, "sort": "amountCents"}).json()
    assert set(body) == {"items", "total"}
    assert body["total"] == 60
    item = body["items"][0]
    assert set(item) == {
        "id", "accountId", "bookingDate", "amountCents", "counterparty", "description",
        "category", "categorySource", "importedAt", "updatedAt",
    }  # fmt: skip
    assert isinstance(item["amountCents"], int)
    assert len(item["bookingDate"]) == 10
    assert body["items"][0]["amountCents"] <= body["items"][1]["amountCents"]


def test_repeated_query_params(client: TestClient) -> None:
    acc = create_account(client, "Giro")
    upload(client, acc, "george-girokonto-2026-10.csv")
    both = client.get("/api/v1/transactions?categories=INCOME&categories=UNKNOWN&limit=500").json()
    assert {t["category"] for t in both["items"]} == {"INCOME", "UNKNOWN"}
    assert both["total"] == 7
    other = create_account(client, "Leer")
    assert client.get(f"/api/v1/transactions?accountIds={other}").json()["total"] == 0
    assert client.get(f"/api/v1/transactions?accountIds={other}&accountIds={acc}").json()["total"] == 60


def test_restart_keeps_data(make_client: AppFactory) -> None:
    first = make_client()
    acc = create_account(first, "Giro")
    upload(first, acc, "george-girokonto-2026-10.csv")
    tx = first.get("/api/v1/transactions", params={"limit": 1}).json()["items"][0]
    first.patch(f"/api/v1/transactions/{tx['id']}", json={"category": "SHOPPING"})
    first.__exit__(None, None, None)

    second = make_client()
    assert second.get("/api/v1/accounts").json()[0]["name"] == "Giro"
    assert second.get("/api/v1/transactions").json()["total"] == 60
    again = next(t for t in second.get("/api/v1/transactions", params={"limit": 500}).json()["items"] if t["id"] == tx["id"])
    assert (again["category"], again["categorySource"]) == ("SHOPPING", "manual")


def test_restart_with_wrong_key_fails(make_client: AppFactory) -> None:
    make_client().__exit__(None, None, None)
    with pytest.raises(DecryptionError):
        make_client(key=base64.b64encode(b"\x01" * 32).decode())


def test_db_file_contains_no_plaintext(make_client: AppFactory, tmp_path: Path) -> None:
    client = make_client()
    acc = create_account(client, "Girokonto Geheim")
    upload(client, acc, "george-girokonto-2026-10.csv")
    client.__exit__(None, None, None)
    raw = b"".join(p.read_bytes() for p in (tmp_path / "data").glob("expenses.db*"))
    assert b"Girokonto Geheim" not in raw
    assert b"BILLA" not in raw and b"KAFFEEBOHNE" not in raw


# --- Frontend-Auslieferung ---


@pytest.fixture
def dist(tmp_path: Path) -> Path:
    folder = tmp_path / "dist"
    (folder / "assets").mkdir(parents=True)
    (folder / "index.html").write_text('<!doctype html><script src="/assets/app.js"></script>', encoding="utf-8")
    (folder / "assets" / "app.js").write_text("console.log('hi')", encoding="utf-8")
    return folder


def test_serves_frontend_without_hiding_api(make_client: AppFactory, dist: Path) -> None:
    client = make_client(frontend_dist=dist)
    index = client.get("/")
    assert index.status_code == 200 and index.headers["content-type"].startswith("text/html")
    assert "/assets/app.js" in index.text
    asset = client.get("/assets/app.js")
    assert asset.status_code == 200 and "console.log" in asset.text
    assert client.get("/health").json()["status"] == "ok"
    assert client.get("/api/v1/categories").status_code == 200
    assert client.get("/api/v1/nichts").json()["code"] == "NOT_FOUND"
    assert client.get("/assets/fehlt.js").status_code == 404


def test_api_runs_without_frontend(client: TestClient) -> None:
    # Agent G: statt JSON-404 eine verständliche Hinweisseite mit den Build-Befehlen.
    index = client.get("/")
    assert index.status_code == 503 and index.headers["content-type"].startswith("text/html")
    assert "npm run build" in index.text
    assert client.get("/api/v1/categories").status_code == 200
    assert client.get("/api/v1/nichts").json()["code"] == "NOT_FOUND"


def test_openapi_document_is_served(client: TestClient) -> None:
    doc = client.get("/api/v1/openapi.json").json()
    paths = set(doc["paths"])
    assert {
        "/health", "/api/v1/categories", "/api/v1/import-formats", "/api/v1/accounts", "/api/v1/imports",
        "/api/v1/transactions", "/api/v1/transactions/{id}", "/api/v1/summary/categories",
    } <= paths  # fmt: skip
    tx_schema = doc["components"]["schemas"]["TransactionOut"]["properties"]
    assert "amountCents" in tx_schema and "categorySource" in tx_schema
