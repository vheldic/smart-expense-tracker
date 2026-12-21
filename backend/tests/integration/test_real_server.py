"""Echter HTTP-Server (uvicorn) über ein echtes TCP-Socket – was TestClient nicht abdeckt (ADR-016, ADR-024).

Phase 4: Alle übrigen Integrationstests rufen die App im selben Prozess auf (TestClient, ohne Netzwerk). Hier läuft
derselbe Server wie bei `expense-tracker` auf 127.0.0.1 an einem freien Port; der Client ist httpx über TCP.

Geprüft wird u. a. eine Vermutung aus dem AI-Review (docs/code-review.md, R-V1): Lehnt der Server einen zu großen
Upload früh ab (413, ohne den Body zu lesen), könnte der Client statt der Meldung nur „Verbindung zurückgesetzt“
sehen – die Oberfläche zeigte dann „Backend nicht erreichbar“. Auf Windows und über Loopback widerlegt; der Test
sichert das Verhalten ab.

uvicorn programmatisch starten: https://www.uvicorn.org/deployment/#running-programmatically
"""
from __future__ import annotations

import socket
import threading
import time
from collections.abc import Iterator
from pathlib import Path

import httpx
import pytest
import uvicorn

from expense_tracker.adapters.inbound.http import create_app
from expense_tracker.bootstrap.container import build_container

from .conftest import TEST_KEY, make_settings, sample


@pytest.fixture
def server(tmp_path: Path) -> Iterator[str]:
    container = build_container(make_settings(tmp_path, max_upload_mb=1), {"SET_MASTER_KEY": TEST_KEY})
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.bind(("127.0.0.1", 0))  # freier Port, nur Loopback
    port = sock.getsockname()[1]
    instance = uvicorn.Server(uvicorn.Config(create_app(container.api), log_level="warning", lifespan="on"))
    thread = threading.Thread(target=instance.run, kwargs={"sockets": [sock]}, daemon=True)
    thread.start()
    deadline = time.monotonic() + 10
    while not instance.started:
        assert time.monotonic() < deadline, "Server ist nicht gestartet"
        time.sleep(0.02)
    try:
        yield f"http://127.0.0.1:{port}"
    finally:
        instance.should_exit = True
        thread.join(timeout=10)
        sock.close()


def test_import_over_real_http(server: str) -> None:
    with httpx.Client(base_url=server, timeout=30) as http:
        assert http.get("/health").json()["status"] == "ok"
        account = http.post("/api/v1/accounts", json={"name": "Girokonto"}).json()["id"]
        response = http.post(
            "/api/v1/imports",
            data={"accountId": account},
            files={"file": ("george-girokonto-2026-10.csv", sample("george-girokonto-2026-10.csv"), "text/csv")},
        )
        assert response.status_code == 200, response.text
        assert response.json()["imported"] == 60
        assert http.get("/api/v1/transactions", params={"limit": 5}).json()["total"] == 60


def test_foreign_host_header_is_rejected_over_the_network(server: str) -> None:
    """DNS-Rebinding (ADR-024): Der Browser schickt den Namen der fremden Seite im Host-Header."""
    with httpx.Client(base_url=server, timeout=10) as http:
        response = http.get("/api/v1/accounts", headers={"Host": "evil.example:8000"})
    assert response.status_code == 400
    assert response.json()["code"] == "HOST_NOT_ALLOWED"


@pytest.mark.parametrize("size_mb", [3, 25])
def test_oversized_upload_reaches_client_as_413_not_as_connection_reset(server: str, size_mb: int) -> None:
    with httpx.Client(base_url=server, timeout=30) as http:
        account = http.post("/api/v1/accounts", json={"name": f"Konto {size_mb}"}).json()["id"]
        response = http.post(
            "/api/v1/imports",
            data={"accountId": account},
            files={"file": ("gross.csv", b"A" * (size_mb * 1024 * 1024), "text/csv")},
        )
    assert response.status_code == 413
    assert response.json()["code"] == "FILE_TOO_LARGE"
    assert "1 MB" in response.json()["detail"]
