from __future__ import annotations

import base64
import os
import sqlite3
import time
from datetime import UTC, date, datetime, timedelta, timezone
from pathlib import Path
from uuid import UUID, uuid4

import pytest

from expense_tracker.adapters.outbound.crypto import AesGcmCipher, EnvKeyProvider
from expense_tracker.adapters.outbound.persistence import DuplicateFingerprintError, SqliteRepository
from expense_tracker.application.errors import ApplicationError, DecryptionError, ImportConflict, NotFound
from expense_tracker.domain.categories import Category, CategorySource
from expense_tracker.domain.entities import Account, Transaction

NOW = datetime(2026, 12, 9, 10, 30, 15, 123456, tzinfo=UTC)
MERCHANT = "HOFER DANKT FILIALE 4711"


def _cipher(key: bytes) -> AesGcmCipher:
    return AesGcmCipher(EnvKeyProvider(environ={"SET_MASTER_KEY": base64.b64encode(key).decode()}))


@pytest.fixture
def key() -> bytes:
    return os.urandom(32)


@pytest.fixture
def db_path(tmp_path: Path) -> Path:
    return tmp_path / "sub" / "dir" / "expenses.db"


@pytest.fixture
def repo(db_path: Path, key: bytes):
    r = SqliteRepository(db_path, _cipher(key))
    yield r
    r.close()


def _account(name: str = "Girokonto") -> Account:
    return Account(id=uuid4(), name=name, created_at=NOW)


def _tx(account_id: UUID, i: int = 0, **overrides) -> Transaction:
    fields = {
        "id": uuid4(),
        "account_id": account_id,
        "booking_date": date(2026, 11, 1) + timedelta(days=i % 30),
        "amount_cents": -1234 - i,
        "counterparty": MERCHANT,
        "description": f"Einkauf Nr. {i}",
        "category": Category.GROCERIES,
        "category_source": CategorySource.RULE,
        "imported_at": NOW,
        "updated_at": NOW,
    }
    fields.update(overrides)
    return Transaction(**fields)


def _all_db_bytes(db_path: Path) -> bytes:
    return b"".join(p.read_bytes() for p in db_path.parent.glob(db_path.name + "*"))


# --- Schema und Start ---


def test_creates_directory_and_schema(repo: SqliteRepository, db_path: Path) -> None:
    assert db_path.exists()
    conn = sqlite3.connect(db_path)
    try:
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        assert {"meta", "accounts", "transactions"} <= tables
        cols = [r[1] for r in conn.execute("PRAGMA table_info(transactions)")]
        assert cols == ["id", "dedupe_key", "nonce", "ciphertext"]
        meta = dict(conn.execute("SELECT key, value FROM meta"))
        assert meta["schema_version"] == "1"
        assert "key_check" in meta
    finally:
        conn.close()


def test_wrong_key_for_existing_db_raises(db_path: Path, key: bytes) -> None:
    SqliteRepository(db_path, _cipher(key)).close()
    with pytest.raises(DecryptionError) as info:
        SqliteRepository(db_path, _cipher(os.urandom(32)))
    assert "Der Schlüssel passt nicht zu dieser Datenbank" in info.value.detail


def test_same_key_reopens_existing_db(db_path: Path, key: bytes) -> None:
    SqliteRepository(db_path, _cipher(key)).close()
    SqliteRepository(db_path, _cipher(key)).close()


# --- Konten ---


def test_add_get_list_accounts(repo: SqliteRepository) -> None:
    a, b = _account("Girokonto"), _account("Kreditkarte")
    repo.add_account(a)
    repo.add_account(b)
    assert repo.get_account(a.id) == a
    assert repo.get_account(uuid4()) is None
    assert repo.list_accounts() == [a, b]


# --- Transaktionen ---


def test_store_and_load_transactions_fields_identical(repo: SqliteRepository) -> None:
    acc = _account()
    repo.add_account(acc)
    t1 = _tx(acc.id, 1)
    t2 = _tx(
        acc.id,
        2,
        counterparty=None,
        amount_cents=250000,
        category=Category.INCOME,
        category_source=CategorySource.AUTO,
        description="Gehalt Dezember – Ümlaut ß €",
    )
    repo.add_transactions([(t1, "fp1"), (t2, "fp2")])
    loaded = repo.list_transactions()
    assert loaded == [t1, t2]
    assert loaded[1].counterparty is None
    assert isinstance(loaded[0].category, Category)
    assert loaded[0].category_source is CategorySource.RULE
    assert loaded[0].imported_at.tzinfo is not None
    assert repo.get_transaction(t2.id) == t2
    assert repo.get_transaction(uuid4()) is None


def test_non_utc_datetime_is_normalised_to_utc(repo: SqliteRepository) -> None:
    acc = _account()
    vienna = datetime(2026, 12, 9, 11, 0, tzinfo=timezone(timedelta(hours=1)))
    tx = _tx(acc.id, imported_at=vienna, updated_at=vienna)
    repo.add_transactions([(tx, "fp")])
    loaded = repo.get_transaction(tx.id)
    assert loaded is not None
    assert loaded.imported_at == vienna  # gleicher Zeitpunkt
    assert loaded.imported_at.utcoffset() == timedelta(0)


def test_duplicate_fingerprint_rolls_back_everything(repo: SqliteRepository) -> None:
    acc = _account()
    existing = _tx(acc.id, 0)
    repo.add_transactions([(existing, "fp-existing")])
    batch = [(_tx(acc.id, 1), "fp-new-1"), (_tx(acc.id, 2), "fp-existing"), (_tx(acc.id, 3), "fp-new-3")]
    with pytest.raises(DuplicateFingerprintError) as info:
        repo.add_transactions(batch)
    assert isinstance(info.value, ApplicationError)
    assert isinstance(info.value, ImportConflict)  # Review F: eigener Code statt INTERNAL_ERROR
    assert info.value.code == "IMPORT_CONFLICT"
    assert repo.list_transactions() == [existing]
    assert repo.existing_fingerprints(["fp-new-1", "fp-new-3"]) == set()


def test_duplicate_fingerprint_within_batch_rolls_back(repo: SqliteRepository) -> None:
    acc = _account()
    with pytest.raises(DuplicateFingerprintError):
        repo.add_transactions([(_tx(acc.id, 1), "same"), (_tx(acc.id, 2), "same")])
    assert repo.list_transactions() == []


def test_add_empty_batch_is_noop(repo: SqliteRepository) -> None:
    repo.add_transactions([])
    assert repo.list_transactions() == []


def test_existing_fingerprints(repo: SqliteRepository) -> None:
    acc = _account()
    stored = [(_tx(acc.id, i), f"fp-{i}") for i in range(1200)]
    repo.add_transactions(stored)
    query = [f"fp-{i}" for i in range(0, 1200, 3)] + [f"missing-{i}" for i in range(700)] + ["fp-0"]
    assert repo.existing_fingerprints(query) == {f"fp-{i}" for i in range(0, 1200, 3)}
    assert repo.existing_fingerprints([]) == set()
    assert repo.existing_fingerprints(iter(["fp-5"])) == {"fp-5"}


def test_update_transaction_renews_nonce(repo: SqliteRepository, db_path: Path) -> None:
    acc = _account()
    tx = _tx(acc.id)
    repo.add_transactions([(tx, "fp")])

    def stored_row() -> tuple[bytes, bytes, str]:
        conn = sqlite3.connect(db_path)
        try:
            return conn.execute("SELECT nonce, ciphertext, dedupe_key FROM transactions").fetchone()
        finally:
            conn.close()

    before = stored_row()
    changed = _tx(
        acc.id,
        id=tx.id,
        category=Category.SHOPPING,
        category_source=CategorySource.MANUAL,
        updated_at=NOW + timedelta(hours=1),
    )
    repo.update_transaction(changed)
    after = stored_row()
    assert repo.get_transaction(tx.id) == changed
    assert after[0] != before[0]  # neue Nonce
    assert after[2] == "fp"  # Fingerabdruck unverändert


def test_update_unknown_transaction_raises_not_found(repo: SqliteRepository) -> None:
    with pytest.raises(NotFound) as info:
        repo.update_transaction(_tx(uuid4()))
    assert info.value.code == "TRANSACTION_NOT_FOUND"


def test_data_persists_across_restart(db_path: Path, key: bytes) -> None:
    repo = SqliteRepository(db_path, _cipher(key))
    acc = _account()
    tx = _tx(acc.id)
    repo.add_account(acc)
    repo.add_transactions([(tx, "fp")])
    repo.close()

    reopened = SqliteRepository(db_path, _cipher(key))
    try:
        assert reopened.list_accounts() == [acc]
        assert reopened.list_transactions() == [tx]
        assert reopened.existing_fingerprints(["fp"]) == {"fp"}
    finally:
        reopened.close()


def test_plaintext_not_in_database_file(db_path: Path, key: bytes) -> None:
    repo = SqliteRepository(db_path, _cipher(key))
    acc = _account("MeinGeheimesGirokonto")
    repo.add_account(acc)
    repo.add_transactions([(_tx(acc.id, i), f"fp-{i}") for i in range(20)])
    raw_open = _all_db_bytes(db_path)  # inkl. -wal, solange die Verbindung offen ist
    repo.close()
    raw_closed = _all_db_bytes(db_path)
    for raw in (raw_open, raw_closed):
        assert MERCHANT.encode() not in raw
        assert MERCHANT.encode("utf-16-le") not in raw
        assert b"MeinGeheimesGirokonto" not in raw
        assert b"Einkauf Nr." not in raw
        assert b"GROCERIES" not in raw


def test_swapped_ciphertext_between_records_is_detected(repo: SqliteRepository, db_path: Path) -> None:
    acc = _account()
    t1, t2 = _tx(acc.id, 1), _tx(acc.id, 2)
    repo.add_transactions([(t1, "fp1"), (t2, "fp2")])
    conn = sqlite3.connect(db_path)
    try:
        n1, c1 = conn.execute("SELECT nonce, ciphertext FROM transactions WHERE id=?", (str(t1.id),)).fetchone()
        conn.execute("UPDATE transactions SET nonce=?, ciphertext=? WHERE id=?", (n1, c1, str(t2.id)))
        conn.commit()
    finally:
        conn.close()
    with pytest.raises(DecryptionError):
        repo.get_transaction(t2.id)


def test_performance_1000_transactions(repo: SqliteRepository) -> None:
    acc = _account()
    repo.add_account(acc)
    items = [(_tx(acc.id, i), f"fp-{i:05d}") for i in range(1000)]
    start = time.perf_counter()
    assert repo.existing_fingerprints(fp for _, fp in items) == set()
    repo.add_transactions(items)
    loaded = repo.list_transactions()
    elapsed = time.perf_counter() - start
    assert len(loaded) == 1000
    assert elapsed < 3.0, f"1000 Transaktionen speichern+laden dauerte {elapsed:.3f} s"
    print(f"\n[NFR1] 1000 Transaktionen pruefen+speichern+laden: {elapsed * 1000:.1f} ms")


def test_concurrent_access_from_threads(repo: SqliteRepository) -> None:
    """FastAPI ruft synchrone Endpunkte aus einem Thread-Pool auf; der Lock serialisiert den Zugriff."""
    from concurrent.futures import ThreadPoolExecutor

    acc = _account()
    repo.add_account(acc)

    def work(n: int) -> int:
        repo.add_transactions([(_tx(acc.id, n), f"thread-{n}")])
        return len(repo.list_transactions())

    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(work, range(40)))
    assert len(repo.list_transactions()) == 40
