"""Filter, Sortierung, Seitenbildung und Summen auf entschlüsselten Transaktionen (ADR-032, architecture.md 8.4, 8.6, 9.5).

Datentypen und Signaturen sind Vertrag.
"""
from __future__ import annotations

from collections.abc import Callable, Sequence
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


def _matches(tx: Transaction, flt: TransactionFilter) -> bool:
    return (
        (flt.categories is None or tx.category in flt.categories)
        and (flt.account_ids is None or tx.account_id in flt.account_ids)
        and (flt.date_from is None or tx.booking_date >= flt.date_from)
        and (flt.date_to is None or tx.booking_date <= flt.date_to)
    )


def apply_filter(transactions: Sequence[Transaction], flt: TransactionFilter) -> list[Transaction]:
    """Behält die Reihenfolge bei. Eine leere Menge (statt None) passt auf nichts."""
    return [tx for tx in transactions if _matches(tx, flt)]


def _tiebreak(tx: Transaction) -> tuple[int | str, ...]:
    """Gleichstand: booking_date absteigend, dann id aufsteigend."""
    return (-tx.booking_date.toordinal(), str(tx.id))


def _sort_key(key: SortKey) -> Callable[[Transaction], tuple[int | str, ...]]:
    if key is SortKey.BOOKING_DATE_DESC:
        return lambda tx: (-tx.booking_date.toordinal(), str(tx.id))
    if key is SortKey.BOOKING_DATE_ASC:
        return lambda tx: (tx.booking_date.toordinal(), str(tx.id))
    if key is SortKey.AMOUNT_ASC:
        return lambda tx: (tx.amount_cents, *_tiebreak(tx))
    return lambda tx: (-tx.amount_cents, *_tiebreak(tx))


def sort_transactions(transactions: Sequence[Transaction], key: SortKey) -> list[Transaction]:
    """Stabile Sortierung; bei Gleichstand nach booking_date absteigend, dann id."""
    # sorted() ist stabil: https://docs.python.org/3/howto/sorting.html#sort-stability-and-complex-sorts
    return sorted(transactions, key=_sort_key(key))


def paginate(transactions: Sequence[Transaction], limit: int, offset: int) -> Page:
    """limit 1..MAX_LIMIT, offset >= 0; ungültige Werte -> ValueError."""
    if not 1 <= limit <= MAX_LIMIT:
        raise ValueError(f"limit muss zwischen 1 und {MAX_LIMIT} liegen (erhalten: {limit}).")
    if offset < 0:
        raise ValueError(f"offset darf nicht negativ sein (erhalten: {offset}).")
    return Page(items=list(transactions[offset : offset + limit]), total=len(transactions))


_CATEGORY_ORDER = {category: index for index, category in enumerate(Category)}


def summarize_by_category(transactions: Sequence[Transaction]) -> CategorySummary:
    """Summe der Ausgaben pro Kategorie (architecture.md 8.6).

    INCOME wird nicht gezählt. UNKNOWN erscheint als eigene Zeile. total_cents = -(Summe amount_cents)
    je Kategorie; eine manuell zugewiesene Erstattung (positiver Betrag) mindert die Summe.
    Kategorien ohne Transaktionen erscheinen nicht. Sortierung absteigend nach total_cents.
    """
    sums: dict[Category, int] = {}
    counts: dict[Category, int] = {}
    for tx in transactions:
        if tx.category is Category.INCOME:
            continue
        sums[tx.category] = sums.get(tx.category, 0) - tx.amount_cents
        counts[tx.category] = counts.get(tx.category, 0) + 1
    items = [CategoryTotal(category=c, total_cents=sums[c], transaction_count=counts[c]) for c in sums]
    # Gleichstand deterministisch nach der Reihenfolge der Kategorien (architecture.md 7.2).
    items.sort(key=lambda item: (-item.total_cents, _CATEGORY_ORDER[item.category]))
    return CategorySummary(items=items, total_cents=sum(item.total_cents for item in items))
