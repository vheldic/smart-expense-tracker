"""Automatische Kategorisierung mit Regeln und Händlerverzeichnis (ADR-015, ADR-022, ADR-030).

STUB – wird von Agent A implementiert. Signatur ist Vertrag.
"""
from __future__ import annotations

from collections.abc import Sequence

from expense_tracker.domain.categories import Category, CategorySource
from expense_tracker.domain.entities import MerchantEntry


def categorize(
    counterparty: str | None,
    description: str,
    amount_cents: int,
    directory: Sequence[MerchantEntry],
) -> tuple[Category, CategorySource]:
    """Bestimmt Kategorie und Herkunft einer neuen Transaktion.

    - Treffer im Händlerverzeichnis -> (Kategorie des Eintrags, RULE)
    - kein Treffer, Betrag > 0 -> (INCOME, AUTO)
    - sonst -> (UNKNOWN, AUTO)
    INCOME wird nie über das Verzeichnis für Ausgaben (Betrag < 0) vergeben.
    """
    raise NotImplementedError
