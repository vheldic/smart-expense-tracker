"""Use Case „Transaktionen importieren“ (US-01, US-02, US-05; architecture.md 9.2, 9.3; ADR-021, ADR-029)."""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from expense_tracker.application.errors import NotFound
from expense_tracker.application.ports import (
    Cipher,
    Clock,
    FileParser,
    IdGenerator,
    MerchantDirectory,
    Repository,
)
from expense_tracker.domain.categories import Category
from expense_tracker.domain.categorization import categorize
from expense_tracker.domain.entities import MerchantEntry, ParsedRow, Transaction
from expense_tracker.domain.fingerprint import canonical_fingerprint_input, normalize_text, occurrence_numbers


@dataclass(frozen=True, slots=True)
class ImportResult:
    received: int  # gültige Zeilen in der Datei
    imported: int  # neu gespeichert
    skipped_duplicates: int  # schon vorhanden (gleicher Fingerabdruck)
    unknown: int  # neu gespeichert mit Kategorie UNKNOWN


class ImportTransactions:
    def __init__(
        self,
        repository: Repository,
        parser: FileParser,
        cipher: Cipher,
        merchants: MerchantDirectory,
        clock: Clock,
        ids: IdGenerator,
    ) -> None:
        self._repository = repository
        self._parser = parser
        self._cipher = cipher
        self._merchants = merchants
        self._clock = clock
        self._ids = ids

    def execute(
        self, account_id: UUID, content: bytes, filename: str, format_id: str | None = None
    ) -> ImportResult:
        # 1. Konto laden, Datei einlesen. ImportFailed des Parsers wird unverändert durchgereicht (ADR-029).
        if self._repository.get_account(account_id) is None:
            raise NotFound("ACCOUNT_NOT_FOUND", "Das gewählte Konto wurde nicht gefunden.")
        rows = self._parser.parse(content, filename, format_id)

        # 2. Fingerabdrücke berechnen, vorhandene überspringen (ADR-021, ADR-027).
        fingerprints = self._fingerprints(account_id, rows)
        known = self._repository.existing_fingerprints(fingerprints)
        new_rows = [(row, fp) for row, fp in zip(rows, fingerprints, strict=True) if fp not in known]

        # 3. Neue Zeilen kategorisieren (ADR-015). Vorhandene Transaktionen – auch manuell korrigierte –
        #    werden nicht angefasst (ADR-022).
        now = self._clock.now()
        directory = self._merchants.entries()
        items = [(self._new_transaction(account_id, row, directory, now), fp) for row, fp in new_rows]

        # 4. Alles auf einmal speichern (ganz oder gar nicht). Hat ein gleichzeitiger Import dieselben Buchungen
        #    inzwischen gespeichert, wirft der Speicher ImportConflict (409, Review F).
        if items:
            self._repository.add_transactions(items)

        # 5. Ergebnis.
        return ImportResult(
            received=len(rows),
            imported=len(items),
            skipped_duplicates=len(rows) - len(items),
            unknown=sum(1 for tx, _ in items if tx.category is Category.UNKNOWN),
        )

    def _new_transaction(
        self, account_id: UUID, row: ParsedRow, directory: Sequence[MerchantEntry], now: datetime
    ) -> Transaction:
        category, source = categorize(row.counterparty, row.description, row.amount_cents, directory)
        return Transaction(
            id=self._ids.new_id(),
            account_id=account_id,
            booking_date=row.booking_date,
            amount_cents=row.amount_cents,
            counterparty=row.counterparty,
            description=row.description,
            category=category,
            category_source=source,
            imported_at=now,
            updated_at=now,
        )

    def _fingerprints(self, account_id: UUID, rows: Sequence[ParsedRow]) -> list[str]:
        occurrences = occurrence_numbers(rows)
        return [
            self._cipher.fingerprint(
                canonical_fingerprint_input(
                    account_id,
                    row.booking_date,
                    row.amount_cents,
                    normalize_text(row.counterparty, row.description),
                    occurrence,
                )
            )
            for row, occurrence in zip(rows, occurrences, strict=True)
        ]
