"""ASGI-Middleware: Host-Prüfung (ADR-024) und Größenlimit für Uploads (architecture.md 8.3, 8.8).

Reine ASGI-Middleware statt `BaseHTTPMiddleware`, damit der Request-Body gestreamt gezählt werden kann:
https://www.starlette.io/middleware/#pure-asgi-middleware
"""
from __future__ import annotations

import logging
import re
from collections.abc import Iterable

from starlette.types import ASGIApp, Message, Receive, Scope, Send

from expense_tracker.adapters.inbound.http.problems import problem_response

logger = logging.getLogger("expense_tracker.http")

ALLOWED_HOSTS: frozenset[str] = frozenset({"127.0.0.1", "localhost"})


# Host-Header = uri-host [ ":" port ], port = *DIGIT (RFC 9110, 7.2 und RFC 3986, 3.2.3):
# https://www.rfc-editor.org/rfc/rfc9110.html#section-7.2
# Streng: Name ohne „:“, „@“, „/“; Port 1–5 Ziffern. Alles andere ergibt "" und wird abgelehnt.
_HOST_HEADER = re.compile(r"(?P<name>\[[0-9a-f:.]+\]|[^:@/\[\]\s]+)(?::(?P<port>\d{1,5}))?")


def host_name(header_value: str) -> str:
    """`127.0.0.1:8000` -> `127.0.0.1`; `localhost` -> `localhost`; `[::1]:8000` -> `[::1]`.

    Ungültige Werte (z. B. `localhost:8000@evil.example`, `localhost:abc`) -> "" (nie erlaubt).
    """
    found = _HOST_HEADER.fullmatch(header_value.strip().lower())
    return found["name"] if found else ""


class HostCheckMiddleware:
    """Lehnt Anfragen ab, deren `Host`-Header nicht 127.0.0.1/localhost ist (Schutz vor DNS-Rebinding, ADR-024)."""

    def __init__(self, app: ASGIApp, allowed: Iterable[str] = ALLOWED_HOSTS) -> None:
        self.app = app
        self.allowed = frozenset(h.lower() for h in allowed)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        headers = dict(scope.get("headers") or [])
        raw = headers.get(b"host", b"").decode("latin-1")
        if host_name(raw) not in self.allowed:
            logger.warning("Anfrage mit unerlaubtem Host-Header abgelehnt: %r", raw[:100])
            response = problem_response(
                "HOST_NOT_ALLOWED",
                "Die Anfrage wurde abgelehnt, weil sie nicht an 127.0.0.1 oder localhost gerichtet ist.",
            )
            await response(scope, receive, send)
            return
        await self.app(scope, receive, send)


class _BodyTooLarge(Exception):
    pass


def too_large_detail(max_bytes: int) -> str:
    return (
        f"Die Datei ist zu groß. Erlaubt sind höchstens {max_bytes // (1024 * 1024)} MB. "
        "Es wurden keine Daten übernommen."
    )


class UploadLimitMiddleware:
    """Begrenzt den Request-Body für Upload-Pfade, bevor der Multipart-Parser ihn auf die Platte schreibt.

    1. `Content-Length` über dem Limit -> sofort 413, ohne den Body zu lesen.
    2. Sonst wird der Body in Chunks gelesen und gezählt; beim Überschreiten wird abgebrochen (413).
    3. Erst danach bekommt die App den (begrenzten) Body.
    Das exakte Limit für die Datei selbst prüft zusätzlich der Endpunkt; hier gilt Limit + Spielraum
    für Multipart-Rahmen und weitere Formularfelder.
    """

    def __init__(self, app: ASGIApp, max_file_bytes: int, paths: Iterable[str], overhead_bytes: int = 64 * 1024):
        self.app = app
        self.max_file_bytes = max_file_bytes
        self.max_body_bytes = max_file_bytes + overhead_bytes
        self.paths = frozenset(paths)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope["method"] != "POST" or scope["path"] not in self.paths:
            await self.app(scope, receive, send)
            return
        headers = dict(scope.get("headers") or [])
        length = headers.get(b"content-length")
        if length is not None and length.isdigit() and int(length) > self.max_body_bytes:
            await self._reject(scope, receive, send)
            return
        try:
            messages = await self._read_limited(receive)
        except _BodyTooLarge:
            await self._reject(scope, receive, send)
            return

        replay = iter(messages)

        async def replay_receive() -> Message:
            try:
                return next(replay)
            except StopIteration:
                return await receive()  # z. B. http.disconnect

        await self.app(scope, replay_receive, send)

    async def _read_limited(self, receive: Receive) -> list[Message]:
        messages: list[Message] = []
        total = 0
        while True:
            message = await receive()
            messages.append(message)
            if message["type"] != "http.request":
                return messages
            total += len(message.get("body", b""))
            if total > self.max_body_bytes:
                raise _BodyTooLarge
            if not message.get("more_body", False):
                return messages

    async def _reject(self, scope: Scope, receive: Receive, send: Send) -> None:
        response = problem_response("FILE_TOO_LARGE", too_large_detail(self.max_file_bytes))
        await response(scope, receive, send)
