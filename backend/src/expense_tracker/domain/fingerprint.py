"""Text-Normalisierung und kanonische Eingabe für den Duplikat-Fingerabdruck (ADR-021, ADR-027, architecture.md 7.5).

STUB – wird von Agent A implementiert. Signaturen sind Vertrag.
Der eigentliche HMAC wird im Crypto-Adapter gebildet (Port `Cipher.fingerprint`).
"""
from __future__ import annotations

from collections.abc import Sequence
from datetime import date
from uuid import UUID

from expense_tracker.domain.entities import ParsedRow


def normalize_text(counterparty: str | None, description: str) -> str:
    """Empfänger + Beschreibung zusammenfügen, Unicode NFKC, casefold, Leerraum zusammenfassen, trimmen."""
    raise NotImplementedError


def canonical_fingerprint_input(
    account_id: UUID,
    booking_date: date,
    amount_cents: int,
    normalized_text: str,
    occurrence: int,
) -> str:
    """`{account_id}|{YYYY-MM-DD}|{amount_cents}|{normalized_text}|{occurrence}`"""
    raise NotImplementedError


def occurrence_numbers(rows: Sequence[ParsedRow]) -> list[int]:
    """Vorkommens-Nr. je Zeile: zählt gleiche (Datum, Betrag, normalisierter Text) innerhalb einer Datei ab 1."""
    raise NotImplementedError
