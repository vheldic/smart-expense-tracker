"""Text-Normalisierung und kanonische Eingabe für den Duplikat-Fingerabdruck (ADR-021, ADR-027, architecture.md 7.5).

Der eigentliche HMAC wird im Crypto-Adapter gebildet (Port `Cipher.fingerprint`).
"""
from __future__ import annotations

import unicodedata
from collections.abc import Sequence
from datetime import date
from uuid import UUID

from expense_tracker.domain.entities import ParsedRow


def normalize_text(counterparty: str | None, description: str) -> str:
    """Empfänger + Beschreibung zusammenfügen, Unicode NFKC, casefold, Leerraum zusammenfassen, trimmen."""
    # NFKC: https://docs.python.org/3/library/unicodedata.html#unicodedata.normalize
    # casefold: https://docs.python.org/3/library/stdtypes.html#str.casefold
    joined = f"{counterparty or ''} {description or ''}"
    text = unicodedata.normalize("NFKC", joined).casefold()
    # str.split() ohne Argument trennt an beliebigem Leerraum und verwirft leere Teile.
    return " ".join(text.split())


def canonical_fingerprint_input(
    account_id: UUID,
    booking_date: date,
    amount_cents: int,
    normalized_text: str,
    occurrence: int,
) -> str:
    """`{account_id}|{YYYY-MM-DD}|{amount_cents}|{normalized_text}|{occurrence}`"""
    # Der Text ist das einzige frei formulierte Feld; davor stehen nur Felder mit festem Format,
    # danach nur eine Ganzzahl. Ein "|" im Text macht die Zeichenfolge daher nicht mehrdeutig.
    return f"{account_id}|{booking_date.isoformat()}|{amount_cents}|{normalized_text}|{occurrence}"


def occurrence_numbers(rows: Sequence[ParsedRow]) -> list[int]:
    """Vorkommens-Nr. je Zeile: zählt gleiche (Datum, Betrag, normalisierter Text) innerhalb einer Datei ab 1."""
    seen: dict[tuple[date, int, str], int] = {}
    result: list[int] = []
    for row in rows:
        key = (row.booking_date, row.amount_cents, normalize_text(row.counterparty, row.description))
        seen[key] = seen.get(key, 0) + 1
        result.append(seen[key])
    return result
