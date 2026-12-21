"""In-Memory-Fakes für die Ports der Anwendungsschicht (nur für Tests)."""
from __future__ import annotations

import hashlib
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from uuid import UUID

from expense_tracker.application.errors import ImportFailed, NotFound
from expense_tracker.domain.categories import Category
from expense_tracker.domain.entities import Account, ImportFormat, MerchantEntry, ParsedRow, Transaction


class InMemoryRepository:
    def __init__(self) -> None:
        self.accounts: dict[UUID, Account] = {}
        self.transactions: dict[UUID, Transaction] = {}
        self.fingerprints: dict[str, UUID] = {}
        self.add_calls = 0

    def add_account(self, account: Account) -> None:
        self.accounts[account.id] = account

    def get_account(self, account_id: UUID) -> Account | None:
        return self.accounts.get(account_id)

    def list_accounts(self) -> list[Account]:
        return list(self.accounts.values())

    def existing_fingerprints(self, fingerprints: Iterable[str]) -> set[str]:
        return {fp for fp in fingerprints if fp in self.fingerprints}

    def add_transactions(self, items: Sequence[tuple[Transaction, str]]) -> None:
        self.add_calls += 1
        fps = [fp for _, fp in items]
        if len(set(fps)) != len(fps) or any(fp in self.fingerprints for fp in fps):
            raise AssertionError("doppelter Fingerabdruck im Fake")
        for tx, fp in items:
            self.transactions[tx.id] = tx
            self.fingerprints[fp] = tx.id

    def list_transactions(self) -> list[Transaction]:
        return list(self.transactions.values())

    def get_transaction(self, transaction_id: UUID) -> Transaction | None:
        return self.transactions.get(transaction_id)

    def update_transaction(self, transaction: Transaction) -> None:
        if transaction.id not in self.transactions:
            raise NotFound("TRANSACTION_NOT_FOUND", "Die Transaktion wurde nicht gefunden.")
        self.transactions[transaction.id] = transaction


@dataclass
class FakeParser:
    rows: list[ParsedRow] = field(default_factory=list)
    error: ImportFailed | None = None
    calls: list[tuple[bytes, str, str | None]] = field(default_factory=list)

    def formats(self) -> list[ImportFormat]:
        return [ImportFormat(id="george-at", label="George (Erste Bank)", file_types=("csv", "xlsx"))]

    def parse(self, content: bytes, filename: str, format_id: str | None = None) -> list[ParsedRow]:
        self.calls.append((content, filename, format_id))
        if self.error is not None:
            raise self.error
        return list(self.rows)


class FakeCipher:
    """Fingerabdruck = SHA-256 über den kanonischen Text (für Tests ausreichend)."""

    def __init__(self) -> None:
        self.canonical_inputs: list[str] = []

    def encrypt(self, table: str, record_id: str, plaintext: bytes) -> tuple[bytes, bytes]:
        return b"n" * 12, plaintext

    def decrypt(self, table: str, record_id: str, nonce: bytes, ciphertext: bytes) -> bytes:
        return ciphertext

    def fingerprint(self, canonical: str) -> str:
        self.canonical_inputs.append(canonical)
        return hashlib.sha256(canonical.encode()).hexdigest()


class FakeMerchants:
    def entries(self) -> Sequence[MerchantEntry]:
        return (
            MerchantEntry("billa", Category.GROCERIES),
            MerchantEntry("spar", Category.GROCERIES),
            MerchantEntry("wiener linien", Category.TRANSPORT),
        )


class FakeClock:
    def __init__(self, start: datetime | None = None) -> None:
        self.current = start or datetime(2026, 11, 15, 9, 30, tzinfo=UTC)

    def now(self) -> datetime:
        return self.current

    def advance(self, seconds: int = 60) -> None:
        self.current += timedelta(seconds=seconds)


class SequentialIds:
    def __init__(self) -> None:
        self.counter = 0

    def new_id(self) -> UUID:
        self.counter += 1
        return UUID(int=self.counter)


def row(n: int, day: date, cents: int, counterparty: str | None, description: str) -> ParsedRow:
    return ParsedRow(
        row_number=n, booking_date=day, amount_cents=cents, counterparty=counterparty, description=description
    )
