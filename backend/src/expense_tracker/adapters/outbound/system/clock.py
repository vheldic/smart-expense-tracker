"""Einfache Implementierungen der Hilfsports `Clock` und `IdGenerator`."""
from __future__ import annotations

import uuid
from datetime import UTC, datetime
from uuid import UUID


class SystemClock:
    """Aktuelle Zeit in UTC, auf ganze Sekunden gekürzt (passt zum API-Format `2026-11-15T09:30:00Z`)."""

    def now(self) -> datetime:
        return datetime.now(UTC).replace(microsecond=0)


class Uuid4Generator:
    """Zufällige UUIDs (Version 4): https://docs.python.org/3/library/uuid.html#uuid.uuid4"""

    def new_id(self) -> UUID:
        return uuid.uuid4()
