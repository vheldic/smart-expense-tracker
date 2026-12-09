"""SQLite-Speicher mit datensatzweiser Verschlüsselung (ADR-013, ADR-027, architecture.md 7.4).

Der Adapter kennt nur den Port `Cipher` – er importiert den Crypto-Adapter NICHT (import-linter, ADR-031).

Quellen:
- sqlite3-Modul: https://docs.python.org/3/library/sqlite3.html
- executemany:   https://docs.python.org/3/library/sqlite3.html#sqlite3.Cursor.executemany
- Transaktionssteuerung (isolation_level=None, explizites BEGIN):
  https://docs.python.org/3/library/sqlite3.html#sqlite3-transaction-control-isolation-level
- WAL-Modus:     https://www.sqlite.org/wal.html
- Parameter-Limit (SQLITE_MAX_VARIABLE_NUMBER): https://www.sqlite.org/limits.html#max_variable_number
"""
from __future__ import annotations

import json
import sqlite3
import threading
from collections.abc import Iterable, Iterator, Sequence
from contextlib import contextmanager
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any, Self
from uuid import UUID

from expense_tracker.application.errors import ApplicationError, DecryptionError, ImportConflict, NotFound
from expense_tracker.application.ports import Cipher
from expense_tracker.domain.categories import Category, CategorySource
from expense_tracker.domain.entities import Account, Transaction

SCHEMA_VERSION = "1"
KEY_CHECK_PLAINTEXT = b"smart-expense-tracker/key-check/v1"
FINGERPRINT_CHUNK_SIZE = 500  # unter dem SQLite-Standardlimit von 999 bzw. 32766 Parametern

TABLE_META = "meta"
TABLE_ACCOUNTS = "accounts"
TABLE_TRANSACTIONS = "transactions"

_SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS accounts (
    id         TEXT PRIMARY KEY,
    nonce      BLOB NOT NULL,
    ciphertext BLOB NOT NULL
);
CREATE TABLE IF NOT EXISTS transactions (
    id         TEXT PRIMARY KEY,
    dedupe_key TEXT UNIQUE NOT NULL,
    nonce      BLOB NOT NULL,
    ciphertext BLOB NOT NULL
);
"""


class DuplicateFingerprintError(ImportConflict):
    """Ein Fingerabdruck ist bereits gespeichert (oder doppelt im Stapel); nichts wurde gespeichert.

    Praktisch nur bei zwei gleichzeitigen Importen derselben Buchungen -> 409 IMPORT_CONFLICT (Review F).
    """


class SchemaVersionError(ApplicationError):
    code = "INTERNAL_ERROR"


# --- Serialisierung -------------------------------------------------------------------------------------


def _dt_to_str(value: datetime) -> str:
    """UTC-ISO-String; naive Zeitpunkte gelten als UTC (Port `Clock` liefert UTC)."""
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value.astimezone(UTC).isoformat()


def _dt_from_str(value: str) -> datetime:
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


def _dumps(payload: dict[str, Any]) -> bytes:
    return json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode()


def account_to_payload(account: Account) -> dict[str, Any]:
    return {"name": account.name, "created_at": _dt_to_str(account.created_at)}


def account_from_payload(account_id: str, payload: dict[str, Any]) -> Account:
    return Account(id=UUID(account_id), name=payload["name"], created_at=_dt_from_str(payload["created_at"]))


def transaction_to_payload(tx: Transaction) -> dict[str, Any]:
    return {
        "account_id": str(tx.account_id),
        "booking_date": tx.booking_date.isoformat(),
        "amount_cents": tx.amount_cents,
        "counterparty": tx.counterparty,
        "description": tx.description,
        "category": tx.category.value,
        "category_source": tx.category_source.value,
        "imported_at": _dt_to_str(tx.imported_at),
        "updated_at": _dt_to_str(tx.updated_at),
    }


def transaction_from_payload(tx_id: str, payload: dict[str, Any]) -> Transaction:
    return Transaction(
        id=UUID(tx_id),
        account_id=UUID(payload["account_id"]),
        booking_date=date.fromisoformat(payload["booking_date"]),
        amount_cents=int(payload["amount_cents"]),
        counterparty=payload["counterparty"],
        description=payload["description"],
        category=Category(payload["category"]),
        category_source=CategorySource(payload["category_source"]),
        imported_at=_dt_from_str(payload["imported_at"]),
        updated_at=_dt_from_str(payload["updated_at"]),
    )


def _chunks(items: Sequence[str], size: int) -> Iterator[Sequence[str]]:
    for start in range(0, len(items), size):
        yield items[start : start + size]


# --- Repository -----------------------------------------------------------------------------------------


class SqliteRepository:
    """Implementiert den Port `Repository`."""

    def __init__(self, db_path: str | Path, cipher: Cipher) -> None:
        self._cipher = cipher
        self._lock = threading.Lock()
        path = Path(db_path)
        if str(db_path) != ":memory:":
            path.parent.mkdir(parents=True, exist_ok=True)
        # isolation_level=None: autocommit, Transaktionen werden explizit mit BEGIN/COMMIT gesteuert.
        # check_same_thread=False: FastAPI ruft synchrone Endpunkte aus einem Thread-Pool auf; der Lock serialisiert.
        self._conn = sqlite3.connect(str(path), check_same_thread=False, isolation_level=None)
        try:
            self._conn.execute("PRAGMA journal_mode=WAL")
            self._conn.executescript(_SCHEMA)
            self._init_meta()
        except Exception:
            self._conn.close()
            raise

    # -- Lebenszyklus --

    def close(self) -> None:
        with self._lock:
            self._conn.close()

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_exc: object) -> None:
        self.close()

    @contextmanager
    def _transaction(self) -> Iterator[sqlite3.Connection]:
        """Eine atomare Schreibtransaktion unter dem Lock: alles oder nichts."""
        with self._lock:
            self._conn.execute("BEGIN IMMEDIATE")
            try:
                yield self._conn
            except BaseException:
                self._conn.execute("ROLLBACK")
                raise
            else:
                self._conn.execute("COMMIT")

    def _init_meta(self) -> None:
        with self._transaction() as conn:
            rows = dict(conn.execute("SELECT key, value FROM meta").fetchall())
            version = rows.get("schema_version")
            if version is None:
                conn.execute("INSERT INTO meta(key, value) VALUES ('schema_version', ?)", (SCHEMA_VERSION,))
            elif version != SCHEMA_VERSION:
                raise SchemaVersionError(
                    f"Die Datenbank hat die Schema-Version {version}, unterstützt wird {SCHEMA_VERSION}."
                )
            key_check = rows.get("key_check")
            if key_check is None:
                nonce, ciphertext = self._cipher.encrypt(TABLE_META, "key_check", KEY_CHECK_PLAINTEXT)
                conn.execute(
                    "INSERT INTO meta(key, value) VALUES ('key_check', ?)", (f"{nonce.hex()}:{ciphertext.hex()}",)
                )
            else:
                self._verify_key_check(key_check)

    def _verify_key_check(self, stored: str) -> None:
        wrong_key = DecryptionError(
            "Der Schlüssel passt nicht zu dieser Datenbank. Bitte den ursprünglichen Schlüssel in "
            "SET_MASTER_KEY setzen (oder für einen Neustart ohne Altdaten einen anderen SET_DB_PATH wählen)."
        )
        try:
            nonce_hex, ct_hex = stored.split(":", 1)
            plaintext = self._cipher.decrypt(
                TABLE_META, "key_check", bytes.fromhex(nonce_hex), bytes.fromhex(ct_hex)
            )
        except (DecryptionError, ValueError):
            raise wrong_key from None
        if plaintext != KEY_CHECK_PLAINTEXT:
            raise wrong_key

    # -- Hilfsfunktionen --

    def _seal(self, table: str, record_id: str, payload: dict[str, Any]) -> tuple[bytes, bytes]:
        return self._cipher.encrypt(table, record_id, _dumps(payload))

    def _open(self, table: str, record_id: str, nonce: bytes, ciphertext: bytes) -> dict[str, Any]:
        return json.loads(self._cipher.decrypt(table, record_id, nonce, ciphertext))

    def _fetchall(self, sql: str, params: Sequence[Any] = ()) -> list[tuple[Any, ...]]:
        with self._lock:
            return self._conn.execute(sql, params).fetchall()

    # -- Konten --

    def add_account(self, account: Account) -> None:
        record_id = str(account.id)
        nonce, ciphertext = self._seal(TABLE_ACCOUNTS, record_id, account_to_payload(account))
        with self._transaction() as conn:
            conn.execute(
                "INSERT INTO accounts(id, nonce, ciphertext) VALUES (?, ?, ?)", (record_id, nonce, ciphertext)
            )

    def get_account(self, account_id: UUID) -> Account | None:
        record_id = str(account_id)
        rows = self._fetchall("SELECT nonce, ciphertext FROM accounts WHERE id = ?", (record_id,))
        if not rows:
            return None
        nonce, ciphertext = rows[0]
        return account_from_payload(record_id, self._open(TABLE_ACCOUNTS, record_id, nonce, ciphertext))

    def list_accounts(self) -> list[Account]:
        rows = self._fetchall("SELECT id, nonce, ciphertext FROM accounts ORDER BY rowid")
        return [account_from_payload(rid, self._open(TABLE_ACCOUNTS, rid, n, c)) for rid, n, c in rows]

    # -- Transaktionen --

    def existing_fingerprints(self, fingerprints: Iterable[str]) -> set[str]:
        wanted = list(dict.fromkeys(fingerprints))
        found: set[str] = set()
        for chunk in _chunks(wanted, FINGERPRINT_CHUNK_SIZE):
            placeholders = ",".join("?" * len(chunk))
            rows = self._fetchall(
                f"SELECT dedupe_key FROM transactions WHERE dedupe_key IN ({placeholders})", chunk
            )
            found.update(row[0] for row in rows)
        return found

    def add_transactions(self, items: Sequence[tuple[Transaction, str]]) -> None:
        if not items:
            return
        # Verschlüsseln außerhalb des Locks, schreiben in EINER Transaktion mit executemany.
        rows = []
        for tx, fingerprint in items:
            record_id = str(tx.id)
            nonce, ciphertext = self._seal(TABLE_TRANSACTIONS, record_id, transaction_to_payload(tx))
            rows.append((record_id, fingerprint, nonce, ciphertext))
        try:
            with self._transaction() as conn:
                conn.executemany(
                    "INSERT INTO transactions(id, dedupe_key, nonce, ciphertext) VALUES (?, ?, ?, ?)", rows
                )
        except sqlite3.IntegrityError as exc:
            raise DuplicateFingerprintError(
                "Ein anderer Import mit denselben Buchungen lief gleichzeitig. Es wurde nichts gespeichert. "
                "Bitte den Import erneut starten – bereits vorhandene Buchungen werden dann übersprungen."
            ) from exc

    def list_transactions(self) -> list[Transaction]:
        rows = self._fetchall("SELECT id, nonce, ciphertext FROM transactions ORDER BY rowid")
        return [
            transaction_from_payload(rid, self._open(TABLE_TRANSACTIONS, rid, n, c)) for rid, n, c in rows
        ]

    def get_transaction(self, transaction_id: UUID) -> Transaction | None:
        record_id = str(transaction_id)
        rows = self._fetchall("SELECT nonce, ciphertext FROM transactions WHERE id = ?", (record_id,))
        if not rows:
            return None
        nonce, ciphertext = rows[0]
        return transaction_from_payload(record_id, self._open(TABLE_TRANSACTIONS, record_id, nonce, ciphertext))

    def update_transaction(self, transaction: Transaction) -> None:
        record_id = str(transaction.id)
        # Neue Nonce bei jeder Verschlüsselung (Nonce-Wiederverwendung bricht GCM).
        nonce, ciphertext = self._seal(TABLE_TRANSACTIONS, record_id, transaction_to_payload(transaction))
        with self._transaction() as conn:
            cursor = conn.execute(
                "UPDATE transactions SET nonce = ?, ciphertext = ? WHERE id = ?", (nonce, ciphertext, record_id)
            )
            updated = cursor.rowcount
        if updated == 0:
            raise NotFound("TRANSACTION_NOT_FOUND", "Die Transaktion wurde nicht gefunden.")
