"""Alle Fehlercodes aus architecture.md 8.8 mindestens einmal, als RFC-9457 Problem Details."""
from __future__ import annotations

from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from expense_tracker.adapters.inbound.http.routes import api
from expense_tracker.application.errors import ImportFailed

from .conftest import SAMPLES, AppFactory, create_account, upload

PROBLEM = "application/problem+json"


def assert_problem(response, status: int, code: str) -> dict:
    assert response.status_code == status, response.text
    assert response.headers["content-type"].startswith(PROBLEM)
    body = response.json()
    assert body["type"] == "about:blank"
    assert body["status"] == status
    assert body["code"] == code
    assert body["title"]
    assert body["detail"]
    return body


def test_account_name_taken(client: TestClient) -> None:
    create_account(client, "Girokonto")
    body = assert_problem(client.post("/api/v1/accounts", json={"name": "girokonto "}), 409, "ACCOUNT_NAME_TAKEN")
    assert "Girokonto" in body["detail"] or "girokonto" in body["detail"]


@pytest.mark.parametrize("payload", [{"name": ""}, {"name": "x" * 61}, {}, {"name": 5}])
def test_account_validation_error(client: TestClient, payload: dict) -> None:
    assert_problem(client.post("/api/v1/accounts", json=payload), 422, "VALIDATION_ERROR")


def test_invalid_json_body(client: TestClient) -> None:
    response = client.post(
        "/api/v1/accounts", content=b"{nicht json", headers={"content-type": "application/json"}
    )
    body = assert_problem(response, 422, "VALIDATION_ERROR")
    assert "JSON" in body["detail"]


def test_import_unknown_account(client: TestClient) -> None:
    assert_problem(upload(client, str(uuid4()), "george-girokonto-2026-10.csv"), 404, "ACCOUNT_NOT_FOUND")
    assert_problem(upload(client, "kein-uuid", "george-girokonto-2026-10.csv"), 404, "ACCOUNT_NOT_FOUND")


def test_import_invalid_rows_lists_all_errors_and_saves_nothing(client: TestClient) -> None:
    acc = create_account(client, "Giro")
    body = assert_problem(upload(client, acc, "fehlerhaft-george.csv"), 422, "IMPORT_INVALID_ROWS")
    assert body["title"] == "Import fehlgeschlagen"
    assert body["detail"] == "Die Datei enthält 3 fehlerhafte Zeilen. Es wurden keine Daten übernommen."
    assert [(e["row"], e["field"]) for e in body["errors"]] == [(4, "amount"), (6, "date"), (8, "text")]
    assert body["errors"][0]["message"] == "„12,3x“ ist kein gültiger Betrag."
    assert client.get("/api/v1/transactions").json()["total"] == 0


def test_import_unsupported_file_type(client: TestClient) -> None:
    acc = create_account(client, "Giro")
    assert_problem(upload(client, acc, "auszug.pdf", b"%PDF-1.7 ..."), 415, "IMPORT_UNSUPPORTED_FILE_TYPE")


def test_import_unreadable_file(client: TestClient) -> None:
    acc = create_account(client, "Giro")
    assert_problem(upload(client, acc, "kaputt.xlsx", b"PK\x03\x04kaputt"), 422, "IMPORT_FILE_UNREADABLE")


def test_import_empty_file(client: TestClient) -> None:
    acc = create_account(client, "Giro")
    assert_problem(upload(client, acc, "leer.csv", b""), 422, "IMPORT_EMPTY_FILE")


def test_import_missing_columns(client: TestClient) -> None:
    acc = create_account(client, "Giro")
    body = assert_problem(
        upload(client, acc, "falsch.csv", b"Datum;Text\n01.10.2026;BILLA\n"), 422, "IMPORT_MISSING_COLUMNS"
    )
    assert "Betrag" in body["detail"]


def test_import_unknown_format_id_is_validation_error(client: TestClient) -> None:
    acc = create_account(client, "Giro")
    assert_problem(
        upload(client, acc, "george-girokonto-2026-10.csv", formatId="gibt-es-nicht"), 422, "VALIDATION_ERROR"
    )


def test_import_missing_file_field(client: TestClient) -> None:
    acc = create_account(client, "Giro")
    body = assert_problem(client.post("/api/v1/imports", data={"accountId": acc}), 422, "VALIDATION_ERROR")
    assert any(e["field"] == "file" for e in body["errors"])


def test_file_too_large_by_content_length(make_client: AppFactory) -> None:
    client = make_client(max_upload_mb=1)
    acc = create_account(client, "Giro")
    big = b"A" * (2 * 1024 * 1024)
    body = assert_problem(upload(client, acc, "gross.csv", big), 413, "FILE_TOO_LARGE")
    assert "1 MB" in body["detail"]


def test_file_too_large_chunked_without_content_length(make_client: AppFactory) -> None:
    """Ohne Content-Length (chunked) wird beim Lesen gezählt und abgebrochen."""
    client = make_client(max_upload_mb=1)
    acc = create_account(client, "Giro")
    boundary = "grenze"
    head = (
        f'--{boundary}\r\nContent-Disposition: form-data; name="accountId"\r\n\r\n{acc}\r\n'
        f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="g.csv"\r\n'
        "Content-Type: text/csv\r\n\r\n"
    ).encode()
    produced = {"bytes": 0}

    def body():
        yield head
        for _ in range(64):  # bis zu 4 MB, in 64-KB-Stücken
            produced["bytes"] += 65536
            yield b"A" * 65536
        yield f"\r\n--{boundary}--\r\n".encode()

    response = client.post(
        "/api/v1/imports", content=body(), headers={"content-type": f"multipart/form-data; boundary={boundary}"}
    )
    assert_problem(response, 413, "FILE_TOO_LARGE")


def test_file_part_exactly_over_limit_checked_in_endpoint(make_client: AppFactory) -> None:
    """Body liegt im Spielraum der Middleware, die Datei selbst aber 1 Byte über dem Limit."""
    client = make_client(max_upload_mb=1)
    acc = create_account(client, "Giro")
    assert_problem(upload(client, acc, "g.csv", b"A" * (1024 * 1024 + 1)), 413, "FILE_TOO_LARGE")


def test_parser_file_too_large_maps_to_413(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    """Status kommt aus dem code, nicht aus der Klasse (auch FILE_TOO_LARGE vom Parser bei > 100 000 Zeilen)."""
    acc = create_account(client, "Giro")
    deps = client.app.state.deps

    def too_many(*_a, **_k):
        raise ImportFailed("FILE_TOO_LARGE", "Die Datei hat zu viele Zeilen.")

    monkeypatch.setattr(deps.import_transactions, "execute", too_many)
    assert_problem(upload(client, acc, "george-girokonto-2026-10.csv"), 413, "FILE_TOO_LARGE")


def test_transaction_not_found(client: TestClient) -> None:
    assert_problem(
        client.patch(f"/api/v1/transactions/{uuid4()}", json={"category": "SHOPPING"}), 404, "TRANSACTION_NOT_FOUND"
    )
    assert_problem(
        client.patch("/api/v1/transactions/xyz", json={"category": "SHOPPING"}), 404, "TRANSACTION_NOT_FOUND"
    )


@pytest.mark.parametrize("category", ["INCOME", "UNKNOWN"])
def test_category_not_assignable(client: TestClient, category: str) -> None:
    acc = create_account(client, "Giro")
    upload(client, acc, "george-girokonto-2026-10.csv")
    tx = client.get("/api/v1/transactions", params={"limit": 1}).json()["items"][0]
    assert_problem(
        client.patch(f"/api/v1/transactions/{tx['id']}", json={"category": category}), 422, "CATEGORY_NOT_ASSIGNABLE"
    )
    unchanged = client.get("/api/v1/transactions", params={"limit": 1}).json()["items"][0]
    assert unchanged == tx


def test_patch_with_unknown_category_value(client: TestClient) -> None:
    body = assert_problem(
        client.patch(f"/api/v1/transactions/{uuid4()}", json={"category": "FOOD"}), 422, "VALIDATION_ERROR"
    )
    assert "„FOOD“ ist kein erlaubter Wert" in body["detail"]


@pytest.mark.parametrize(
    ("params", "fragment"),
    [
        ({"limit": 501}, "Parameter „limit“: darf höchstens 500 sein."),
        ({"limit": 0}, "Parameter „limit“: muss mindestens 1 sein."),
        ({"offset": -1}, "Parameter „offset“: muss mindestens 0 sein."),
        ({"limit": "viele"}, "„viele“ ist keine ganze Zahl."),
        ({"sort": "name"}, "Parameter „sort“"),
        ({"categories": "FOOD"}, "Parameter „categories“"),
        ({"accountIds": "abc"}, "keine gültige ID"),
        ({"dateFrom": "14.10.2026"}, "kein gültiges Datum"),
        ({"dateFrom": "2026-10-31", "dateTo": "2026-10-01"}, "Startdatum"),
    ],
)
def test_list_validation_errors(client: TestClient, params: dict, fragment: str) -> None:
    for path in ("/api/v1/transactions", "/api/v1/summary/categories"):
        if path.endswith("categories") and set(params) & {"limit", "offset", "sort"}:
            continue
        body = assert_problem(client.get(path, params=params), 422, "VALIDATION_ERROR")
        assert fragment in body["detail"], body["detail"]


def test_internal_error_hides_details(make_client: AppFactory, monkeypatch: pytest.MonkeyPatch, caplog) -> None:
    client = make_client(raise_server_exceptions=False)

    def boom() -> None:
        raise RuntimeError("geheimer Pfad /home/x/secret.db")

    monkeypatch.setattr(client.app.state.deps.list_categories, "execute", boom)
    body = assert_problem(client.get("/api/v1/categories"), 500, "INTERNAL_ERROR")
    assert "geheim" not in str(body) and "RuntimeError" not in str(body)
    assert "geheimer Pfad" in caplog.text  # serverseitig geloggt


def test_concurrent_import_race_is_conflict_not_internal_error(client: TestClient) -> None:
    """Review F: Zwei gleichzeitige Importe derselben Datei. Beide sehen die Fingerabdrücke noch nicht
    (Prüfung und Speichern sind getrennte Schritte), der zweite scheitert am UNIQUE-Index.
    Simuliert, indem die Vorabprüfung „nichts vorhanden“ meldet."""
    giro = create_account(client, "Girokonto")
    assert upload(client, giro, "george-girokonto-2026-10.csv").status_code == 200
    repository = client.app.state.deps.import_transactions._repository
    original = repository.existing_fingerprints
    repository.existing_fingerprints = lambda fingerprints: set()
    try:
        body = assert_problem(upload(client, giro, "george-girokonto-2026-10.csv"), 409, "IMPORT_CONFLICT")
    finally:
        repository.existing_fingerprints = original
    assert "erneut" in body["detail"]
    assert client.get("/api/v1/transactions", params={"limit": 500}).json()["total"] == 60  # nichts doppelt
    # Wiederholen löst den Konflikt: alles wird als Duplikat übersprungen.
    assert upload(client, giro, "george-girokonto-2026-10.csv").json()["skippedDuplicates"] == 60


def test_unknown_route_and_method_are_problems(client: TestClient) -> None:
    assert_problem(client.get("/api/v1/gibt-es-nicht"), 404, "NOT_FOUND")
    assert_problem(client.delete("/api/v1/accounts"), 405, "METHOD_NOT_ALLOWED")


def test_all_codes_of_8_8_are_covered_by_this_module() -> None:
    """Merkhilfe: jeder Code aus 8.8 wird in diesem Modul in mindestens einem Test erwartet."""
    codes = [
        "IMPORT_UNSUPPORTED_FILE_TYPE", "FILE_TOO_LARGE", "IMPORT_FILE_UNREADABLE", "IMPORT_EMPTY_FILE",
        "IMPORT_MISSING_COLUMNS", "IMPORT_INVALID_ROWS", "ACCOUNT_NOT_FOUND", "ACCOUNT_NAME_TAKEN",
        "TRANSACTION_NOT_FOUND", "CATEGORY_NOT_ASSIGNABLE", "VALIDATION_ERROR", "INTERNAL_ERROR",
        "IMPORT_CONFLICT",  # Ergänzung Review F
    ]  # fmt: skip
    with open(__file__, encoding="utf-8") as handle:
        source = handle.read()
    for code in codes:
        assert source.count(f'"{code}"') >= 2, code  # Liste hier + mindestens eine Erwartung
    assert api.prefix == "/api/v1"


def test_xlsx_content_with_csv_extension_is_read_as_xlsx(client: TestClient) -> None:
    """Rauchprobe Parser-Verdrahtung: der Inhalt zählt, nicht die Endung (Entscheidung Agent C)."""
    acc = create_account(client, "Karte")
    content = (SAMPLES / "george-kreditkarte-2026-10.xlsx").read_bytes()
    response = upload(client, acc, "umbenannt.csv", content)
    assert response.status_code == 200, response.text
    assert response.json()["imported"] == 25
