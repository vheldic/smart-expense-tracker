"""Use Case „Kategorie ändern“ (US-03, architecture.md 8.5, ADR-022, ADR-030)."""
from __future__ import annotations

from dataclasses import replace
from uuid import UUID

from expense_tracker.application.errors import NotFound
from expense_tracker.application.ports import Clock, Repository
from expense_tracker.domain.categories import CATEGORY_LABELS, Category, CategorySource, is_assignable
from expense_tracker.domain.entities import Transaction
from expense_tracker.domain.errors import CategoryNotAssignable


class ChangeCategory:
    def __init__(self, repository: Repository, clock: Clock) -> None:
        self._repository = repository
        self._clock = clock

    def execute(self, transaction_id: UUID, category: Category) -> Transaction:
        """Setzt eine der 10 Ausgabenkategorien, Herkunft `manual` und `updated_at`. Erzeugt keine Regel (ADR-030)."""
        if not is_assignable(category):
            raise CategoryNotAssignable(
                f"Die Kategorie „{CATEGORY_LABELS[category]}“ kann nicht manuell zugewiesen werden. "
                "Bitte eine der Ausgabenkategorien wählen."
            )
        current = self._repository.get_transaction(transaction_id)
        if current is None:
            raise NotFound("TRANSACTION_NOT_FOUND", "Die Transaktion wurde nicht gefunden.")
        updated = replace(
            current, category=category, category_source=CategorySource.MANUAL, updated_at=self._clock.now()
        )
        self._repository.update_transaction(updated)
        return updated
