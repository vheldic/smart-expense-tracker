"""UploadLimitMiddleware direkt als ASGI-Baustein (architecture.md 8.3, docs/implementation.md 11 Punkt 5).

Phase 4 (Mutationsanalyse, Mutante M31): Die Integrationstests prüften nur den Status 413. Den liefert auch der
Endpunkt, nachdem er die ganze Datei gelesen hat – dass die Middleware einen zu großen Upload ablehnt, BEVOR sie
den Body liest (Schutz des Arbeitsspeichers), hat kein Test festgestellt. Diese Tests zählen deshalb, wie oft der
Body gelesen und ob die App überhaupt aufgerufen wird.

ASGI-Nachrichten: https://asgi.readthedocs.io/en/latest/specs/www.html
"""
from __future__ import annotations

import asyncio
import json
from typing import Any

from expense_tracker.adapters.inbound.http.middleware import UploadLimitMiddleware

PATH = "/api/v1/imports"
LIMIT = 1024  # Bytes für die Datei; die Middleware erlaubt zusätzlich 64 KB für Formularrahmen


class Recorder:
    """Zählt gelesene Body-Teile, Aufrufe der App und sammelt die Antwort."""

    def __init__(self, chunks: list[bytes]) -> None:
        self.chunks = list(chunks)
        self.reads = 0
        self.app_calls = 0
        self.app_body = b""
        self.sent: list[dict[str, Any]] = []

    async def receive(self) -> dict[str, Any]:
        self.reads += 1
        if not self.chunks:
            return {"type": "http.disconnect"}
        chunk = self.chunks.pop(0)
        return {"type": "http.request", "body": chunk, "more_body": bool(self.chunks)}

    async def send(self, message: dict[str, Any]) -> None:
        self.sent.append(message)

    async def app(self, scope: dict[str, Any], receive: Any, send: Any) -> None:
        self.app_calls += 1
        while True:
            message = await receive()
            self.app_body += message.get("body", b"")
            if not message.get("more_body"):
                break

    @property
    def status(self) -> int | None:
        start = next((m for m in self.sent if m["type"] == "http.response.start"), None)
        return start["status"] if start else None

    @property
    def problem(self) -> dict[str, Any]:
        return json.loads(b"".join(m.get("body", b"") for m in self.sent if m["type"] == "http.response.body"))


def run(recorder: Recorder, headers: list[tuple[bytes, bytes]], method: str = "POST", path: str = PATH) -> None:
    middleware = UploadLimitMiddleware(recorder.app, max_file_bytes=LIMIT, paths=[PATH])
    scope = {"type": "http", "method": method, "path": path, "headers": headers}
    asyncio.run(middleware(scope, recorder.receive, recorder.send))


def test_content_length_over_limit_is_rejected_without_reading_the_body() -> None:
    recorder = Recorder([b"x" * 65536] * 200)
    run(recorder, [(b"content-length", str(200 * 65536).encode())])
    assert recorder.status == 413
    assert recorder.problem["code"] == "FILE_TOO_LARGE"
    assert recorder.reads == 0, "Body wurde gelesen, obwohl Content-Length schon zu groß war"
    assert recorder.app_calls == 0


def test_without_content_length_reading_stops_at_the_limit() -> None:
    chunk = b"x" * 16384
    recorder = Recorder([chunk] * 100)  # 1,6 MB, deutlich über Limit + 64 KB Spielraum
    run(recorder, [])
    assert recorder.status == 413
    assert recorder.app_calls == 0
    # Höchstens bis knapp über Limit + Spielraum gelesen, nicht die ganzen 100 Teile.
    assert recorder.reads * len(chunk) <= LIMIT + 64 * 1024 + len(chunk)


def test_body_within_limit_reaches_the_app_unchanged() -> None:
    parts = [b"a" * 500, b"b" * 400]
    recorder = Recorder(parts)
    run(recorder, [(b"content-length", b"900")])
    assert recorder.app_calls == 1
    assert recorder.app_body == b"".join(parts)
    assert recorder.sent == []  # die Test-App selbst antwortet nicht


def test_other_paths_and_methods_are_not_limited() -> None:
    for method, path in (("POST", "/api/v1/accounts"), ("GET", PATH)):
        recorder = Recorder([b"x" * 200_000])
        run(recorder, [(b"content-length", b"200000")], method=method, path=path)
        assert recorder.app_calls == 1
        assert recorder.status is None


def test_invalid_content_length_falls_back_to_counting() -> None:
    recorder = Recorder([b"x" * 100])
    run(recorder, [(b"content-length", b"abc")])
    assert recorder.app_calls == 1
    assert recorder.app_body == b"x" * 100
