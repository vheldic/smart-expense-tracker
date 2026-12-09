"""Gemeinsame Fixtures: echte App mit SqliteRepository in tmp_path, echter Cipher mit Testschlüssel, echter Parser."""
from __future__ import annotations

import base64
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from expense_tracker.adapters.inbound.http import create_app
from expense_tracker.bootstrap.config import Settings
from expense_tracker.bootstrap.container import Container, build_container

SAMPLES = Path(__file__).resolve().parents[3] / "samples"
TEST_KEY = base64.b64encode(bytes(range(32))).decode()
BASE_URL = "http://127.0.0.1:8000"


def make_settings(tmp_path: Path, *, max_upload_mb: int = 10, frontend_dist: Path | None = None) -> Settings:
    return Settings(
        db_path=tmp_path / "data" / "expenses.db",
        host="127.0.0.1",
        port=8000,
        max_upload_mb=max_upload_mb,
        frontend_dist=frontend_dist or tmp_path / "no-frontend",
    )


AppFactory = Callable[..., TestClient]


@pytest.fixture
def make_client(tmp_path: Path) -> Iterator[AppFactory]:
    """Erzeugt (mehrere) Clients auf derselben Datenbank in tmp_path; alle werden am Ende geschlossen."""
    opened: list[tuple[TestClient, Container]] = []

    def factory(*, key: str = TEST_KEY, raise_server_exceptions: bool = True, **settings_kw: object) -> TestClient:
        container = build_container(make_settings(tmp_path, **settings_kw), {"SET_MASTER_KEY": key})
        client = TestClient(
            create_app(container.api), base_url=BASE_URL, raise_server_exceptions=raise_server_exceptions
        )
        client.__enter__()  # Lifespan starten
        opened.append((client, container))
        return client

    yield factory
    for client, _ in reversed(opened):
        client.__exit__(None, None, None)  # Lifespan beenden -> Repository.close()


@pytest.fixture
def client(make_client: AppFactory) -> TestClient:
    return make_client()


def sample(name: str) -> bytes:
    return (SAMPLES / name).read_bytes()


def create_account(client: TestClient, name: str) -> str:
    response = client.post("/api/v1/accounts", json={"name": name})
    assert response.status_code == 201, response.text
    return response.json()["id"]


def upload(client: TestClient, account_id: str, filename: str, content: bytes | None = None, **form: str):
    data = {"accountId": account_id, **form}
    files = {"file": (filename, sample(filename) if content is None else content)}
    return client.post("/api/v1/imports", data=data, files=files)
