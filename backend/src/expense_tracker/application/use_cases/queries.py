"""Use Cases „Transaktionen auflisten“ und „Summe pro Kategorie“ (US-04, architecture.md 8.4, 8.6, ADR-032).

Der Speicher liefert alle Transaktionen entschlüsselt; Filter, Sortierung, Seitenbildung und Summen
kommen aus der Domäne.
"""
from __future__ import annotations

from expense_tracker.application.ports import Repository
from expense_tracker.domain.errors import DomainError
from expense_tracker.domain.query import (
    DEFAULT_LIMIT,
    CategorySummary,
    Page,
    SortKey,
    TransactionFilter,
    apply_filter,
    paginate,
    sort_transactions,
    summarize_by_category,
)


class ListTransactions:
    def __init__(self, repository: Repository) -> None:
        self._repository = repository

    def execute(
        self,
        flt: TransactionFilter,
        sort: SortKey = SortKey.BOOKING_DATE_DESC,
        limit: int = DEFAULT_LIMIT,
        offset: int = 0,
    ) -> Page:
        filtered = apply_filter(self._repository.list_transactions(), flt)
        ordered = sort_transactions(filtered, sort)
        try:
            return paginate(ordered, limit, offset)
        except ValueError as exc:  # ungültiges limit/offset -> VALIDATION_ERROR
            raise DomainError(str(exc)) from None


class SummarizeByCategory:
    def __init__(self, repository: Repository) -> None:
        self._repository = repository

    def execute(self, flt: TransactionFilter) -> CategorySummary:
        return summarize_by_category(apply_filter(self._repository.list_transactions(), flt))
