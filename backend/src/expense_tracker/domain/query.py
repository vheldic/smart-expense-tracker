"""Filter, Sortierung, Seitenbildung und Summen auf entschlüsselten Transaktionen (ADR-032, architecture.md 8.4, 8.6, 9.5).

STUB – wird von Agent A implementiert. Datentypen und Signaturen sind Vertrag.
"""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from enum import Enum
from uuid import UUID

from expense_tracker.domain.categories import Category
from expense_tracker.domain.entities import Transaction

DEFAULT_LIMIT = 100
MAX_LIMIT = 500


class SortKey(str, Enum):
    BOOKING_DATE_DESC = "-bookingDate"  # Standard
    BOOKING_DATE_ASC = "bookingDate"
    AMOUNT_ASC = "amountCents"
    AMOUNT_DESC = "-amountCents"


@dataclass(frozen=True, slots=True)
class TransactionFilter:
    categories: frozenset[Category] | None = None  # None = alle
    account_ids: frozenset[UUID] | None = None  # None = alle
    date_from: date | None = None  # inklusive
    date_to: date | None = None  # inklusive


@dataclass(frozen=True, slots=True)
class Page:
    items: list[Transaction]
    total: int  # Anzahl nach Filter, vor Seitenbildung


@dataclass(frozen=True, slots=True)
class CategoryTotal:
    category: Category
    total_cents: int  # ausgegebener Betrag positiv (negierte Summe)
    transaction_count: int


@dataclass(frozen=True, slots=True)
class CategorySummary:
    items: list[CategoryTotal]  # absteigend nach total_cents
    total_cents: int


def apply_filter(transactions: Sequence[Transaction], flt: TransactionFilter) -> list[Transaction]:
    raise NotImplementedError


def sort_transactions(transactions: Sequence[Transaction], key: SortKey) -> list[Transaction]:
    """Stabile Sortierung; bei Gleichstand nach booking_date absteigend, dann id."""
    raise NotImplementedError


def paginate(transactions: Sequence[Transaction], limit: int, offset: int) -> Page:
    """limit 1..MAX_LIMIT, offset >= 0; ungültige Werte -> ValueError."""
    raise NotImplementedError


def summarize_by_category(transactions: Sequence[Transaction]) -> CategorySummary:
    """Summe der Ausgaben pro Kategorie (architecture.md 8.6).

    INCOME wird nicht gezählt. UNKNOWN erscheint als eigene Zeile. total_cents = -(Summe amount_cents)
    je Kategorie; eine manuell zugewiesene Erstattung (positiver Betrag) mindert die Summe.
    Kategorien ohne Transaktionen erscheinen nicht. Sortierung absteigend nach total_cents.
    """
    raise NotImplementedError
