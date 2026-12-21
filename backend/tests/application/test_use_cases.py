"""Use Cases mit In-Memory-Fakes (architecture.md 9.2, 9.3; ADR-021, ADR-022, ADR-029)."""
from __future__ import annotations

from dataclasses import replace
from datetime import date
from uuid import UUID, uuid4

import pytest

from expense_tracker.application.errors import AccountNameTaken, ImportFailed, NotFound, RowError
from expense_tracker.application.use_cases import (
    ChangeCategory,
    CreateAccount,
    ImportTransactions,
    ListAccounts,
    ListCategories,
    ListImportFormats,
    ListTransactions,
    SummarizeByCategory,
)
from expense_tracker.domain.categories import Category, CategoryKind, CategorySource
from expense_tracker.domain.errors import CategoryNotAssignable, DomainError, InvalidAccountName
from expense_tracker.domain.query import SortKey, TransactionFilter

from .fakes import FakeCipher, FakeClock, FakeMerchants, FakeParser, InMemoryRepository, SequentialIds, row

OCT = [
    row(2, date(2026, 10, 1), -1299, "BILLA DANKT 1234", "Bezahlung Karte"),
    row(3, date(2026, 10, 2), 250000, "Firma GmbH", "Gehalt Oktober"),
    row(4, date(2026, 10, 3), -4500, "Max Mustermann", "Danke fürs Essen"),
    row(5, date(2026, 10, 8), -350, "SPAR DANKT", "Bezahlung Karte"),
    row(6, date(2026, 10, 8), -350, "SPAR DANKT", "Bezahlung Karte"),  # gleiche Buchung, 2. Vorkommen
    row(7, date(2026, 11, 2), -240, "WIENER LINIEN", "Fahrschein"),
]


class World:
    def __init__(self) -> None:
        self.repo = InMemoryRepository()
        self.parser = FakeParser(rows=list(OCT))
        self.cipher = FakeCipher()
        self.clock = FakeClock()
        self.ids = SequentialIds()
        self.create_account = CreateAccount(self.repo, self.clock, self.ids)
        self.list_accounts = ListAccounts(self.repo)
        self.importer = ImportTransactions(
            self.repo, self.parser, self.cipher, FakeMerchants(), self.clock, self.ids
        )
        self.list_tx = ListTransactions(self.repo)
        self.change = ChangeCategory(self.repo, self.clock)
        self.summary = SummarizeByCategory(self.repo)


@pytest.fixture
def w() -> World:
    return World()


# --- Konten -------------------------------------------------------------------------------------------


def test_create_account_trims_and_lists(w: World) -> None:
    acc = w.create_account.execute("  Girokonto Erste Bank ")
    assert acc.name == "Girokonto Erste Bank"
    assert acc.created_at == w.clock.now()
    assert w.list_accounts.execute() == [acc]


def test_create_account_name_taken_case_insensitive(w: World) -> None:
    w.create_account.execute("Girokonto")
    with pytest.raises(AccountNameTaken) as exc:
        w.create_account.execute(" GIROKONTO ")
    assert exc.value.code == "ACCOUNT_NAME_TAKEN"
    assert len(w.repo.accounts) == 1


@pytest.mark.parametrize("name", ["", "   ", "x" * 61, "a\nb"])
def test_create_account_invalid_name(w: World, name: str) -> None:
    with pytest.raises(InvalidAccountName):
        w.create_account.execute(name)
    assert w.repo.accounts == {}


def test_list_accounts_in_creation_order(w: World) -> None:
    a = w.create_account.execute("B-Konto")
    w.clock.advance()
    b = w.create_account.execute("A-Konto")
    assert w.list_accounts.execute() == [a, b]


# --- Import -------------------------------------------------------------------------------------------


def test_import_unknown_account_does_not_parse(w: World) -> None:
    with pytest.raises(NotFound) as exc:
        w.importer.execute(uuid4(), b"x", "a.csv")
    assert exc.value.code == "ACCOUNT_NOT_FOUND"
    assert w.parser.calls == []


def test_import_categorizes_and_counts(w: World) -> None:
    acc = w.create_account.execute("Giro")
    result = w.importer.execute(acc.id, b"content", "okt.csv", "george-at")
    assert w.parser.calls == [(b"content", "okt.csv", "george-at")]
    assert (result.received, result.imported, result.skipped_duplicates, result.unknown) == (6, 6, 0, 1)
    by_desc = {(t.counterparty, t.booking_date): t for t in w.repo.list_transactions()}
    billa = by_desc[("BILLA DANKT 1234", date(2026, 10, 1))]
    assert (billa.category, billa.category_source) == (Category.GROCERIES, CategorySource.RULE)
    salary = by_desc[("Firma GmbH", date(2026, 10, 2))]
    assert (salary.category, salary.category_source) == (Category.INCOME, CategorySource.AUTO)
    private = by_desc[("Max Mustermann", date(2026, 10, 3))]
    assert (private.category, private.category_source) == (Category.UNKNOWN, CategorySource.AUTO)
    assert all(t.account_id == acc.id for t in w.repo.list_transactions())
    assert all(t.imported_at == t.updated_at == w.clock.now() for t in w.repo.list_transactions())


def test_import_fingerprint_uses_account_and_occurrence(w: World) -> None:
    acc = w.create_account.execute("Giro")
    w.importer.execute(acc.id, b"c", "f.csv")
    spar = [c for c in w.cipher.canonical_inputs if "spar dankt" in c]
    assert spar == [
        f"{acc.id}|2026-10-08|-350|spar dankt bezahlung karte|1",
        f"{acc.id}|2026-10-08|-350|spar dankt bezahlung karte|2",
    ]
    assert len(w.repo.fingerprints) == 6  # beide SPAR-Buchungen gespeichert


def test_reimport_same_file_imports_nothing(w: World) -> None:
    acc = w.create_account.execute("Giro")
    w.importer.execute(acc.id, b"c", "f.csv")
    result = w.importer.execute(acc.id, b"c", "f.csv")
    assert (result.received, result.imported, result.skipped_duplicates, result.unknown) == (6, 0, 6, 0)
    assert len(w.repo.transactions) == 6
    assert w.repo.add_calls == 1  # leerer Stapel wird gar nicht gespeichert


def test_same_rows_on_other_account_are_not_duplicates(w: World) -> None:
    a = w.create_account.execute("Giro")
    b = w.create_account.execute("Kreditkarte")
    w.importer.execute(a.id, b"c", "f.csv")
    result = w.importer.execute(b.id, b"c", "f.csv")
    assert result.imported == 6


def test_overlapping_file_imports_only_new_rows(w: World) -> None:
    acc = w.create_account.execute("Giro")
    w.importer.execute(acc.id, b"c", "okt.csv")
    w.parser.rows = [*OCT[4:], row(8, date(2026, 11, 5), -999, "Unbekannt KG", "Irgendwas")]
    # Achtung: In der neuen Datei ist die 2. SPAR-Buchung jetzt das 1. Vorkommen -> gilt als vorhanden.
    result = w.importer.execute(acc.id, b"c2", "nov.csv")
    assert (result.received, result.imported, result.skipped_duplicates, result.unknown) == (3, 1, 2, 1)


def test_import_failed_is_passed_through_and_nothing_saved(w: World) -> None:
    acc = w.create_account.execute("Giro")
    w.parser.error = ImportFailed(
        "IMPORT_INVALID_ROWS",
        "Die Datei enthält 1 fehlerhafte Zeile. Es wurden keine Daten übernommen.",
        [RowError(14, "amount", "„12,3x“ ist kein gültiger Betrag.")],
    )
    with pytest.raises(ImportFailed) as exc:
        w.importer.execute(acc.id, b"c", "f.csv")
    assert exc.value.code == "IMPORT_INVALID_ROWS"
    assert exc.value.errors[0].row == 14
    assert w.repo.transactions == {}
    assert w.repo.add_calls == 0


def test_manual_category_survives_reimport(w: World) -> None:
    """ADR-022: manuelle Kategorie wird bei erneutem Import nie überschrieben."""
    acc = w.create_account.execute("Giro")
    w.importer.execute(acc.id, b"c", "f.csv")
    unknown = next(t for t in w.repo.list_transactions() if t.category is Category.UNKNOWN)
    w.change.execute(unknown.id, Category.RESTAURANTS_CAFES)
    w.importer.execute(acc.id, b"c", "f.csv")
    after = w.repo.get_transaction(unknown.id)
    assert after is not None
    assert (after.category, after.category_source) == (Category.RESTAURANTS_CAFES, CategorySource.MANUAL)
    assert len(w.repo.transactions) == 6


# --- Kategorie ändern ----------------------------------------------------------------------------------


def test_change_category_sets_manual_and_updated_at(w: World) -> None:
    acc = w.create_account.execute("Giro")
    w.importer.execute(acc.id, b"c", "f.csv")
    tx = w.repo.list_transactions()[0]
    w.clock.advance(3600)
    updated = w.change.execute(tx.id, Category.SHOPPING)
    assert updated == replace(
        tx, category=Category.SHOPPING, category_source=CategorySource.MANUAL, updated_at=w.clock.now()
    )
    assert w.repo.get_transaction(tx.id) == updated
    assert updated.imported_at == tx.imported_at


@pytest.mark.parametrize("category", [Category.INCOME, Category.UNKNOWN])
def test_change_category_rejects_non_assignable(w: World, category: Category) -> None:
    acc = w.create_account.execute("Giro")
    w.importer.execute(acc.id, b"c", "f.csv")
    tx = w.repo.list_transactions()[0]
    with pytest.raises(CategoryNotAssignable) as exc:
        w.change.execute(tx.id, category)
    assert exc.value.code == "CATEGORY_NOT_ASSIGNABLE"
    assert w.repo.get_transaction(tx.id) == tx


def test_change_category_unknown_transaction(w: World) -> None:
    with pytest.raises(NotFound) as exc:
        w.change.execute(UUID(int=999), Category.SHOPPING)
    assert exc.value.code == "TRANSACTION_NOT_FOUND"


# --- Liste und Summen ---------------------------------------------------------------------------------


def test_list_filters_sorts_and_paginates(w: World) -> None:
    acc = w.create_account.execute("Giro")
    w.importer.execute(acc.id, b"c", "f.csv")
    october = TransactionFilter(date_from=date(2026, 10, 1), date_to=date(2026, 10, 31))
    page = w.list_tx.execute(october, SortKey.AMOUNT_ASC, limit=2, offset=0)
    assert page.total == 5
    assert [t.amount_cents for t in page.items] == [-4500, -1299]
    page2 = w.list_tx.execute(october, SortKey.AMOUNT_ASC, limit=2, offset=4)
    assert [t.amount_cents for t in page2.items] == [250000]


def test_list_default_sort_is_booking_date_desc(w: World) -> None:
    acc = w.create_account.execute("Giro")
    w.importer.execute(acc.id, b"c", "f.csv")
    page = w.list_tx.execute(TransactionFilter())
    dates = [t.booking_date for t in page.items]
    assert dates == sorted(dates, reverse=True)


def test_list_invalid_limit_is_domain_validation_error(w: World) -> None:
    with pytest.raises(DomainError) as exc:
        w.list_tx.execute(TransactionFilter(), limit=501)
    assert exc.value.code == "VALIDATION_ERROR"


def test_summary_uses_same_filter(w: World) -> None:
    acc = w.create_account.execute("Giro")
    w.importer.execute(acc.id, b"c", "f.csv")
    october = TransactionFilter(date_from=date(2026, 10, 1), date_to=date(2026, 10, 31))
    summary = w.summary.execute(october)
    assert [(i.category, i.total_cents, i.transaction_count) for i in summary.items] == [
        (Category.UNKNOWN, 4500, 1),
        (Category.GROCERIES, 1999, 3),
    ]
    assert summary.total_cents == 6499  # INCOME nicht gezählt, November-Fahrschein ausgefiltert


# --- Referenzdaten ------------------------------------------------------------------------------------


def test_categories_reference_data() -> None:
    cats = ListCategories().execute()
    assert len(cats) == 12
    assert cats[0].id is Category.GROCERIES and cats[0].label == "Groceries"
    assert cats[0].kind is CategoryKind.EXPENSE and cats[0].assignable
    by_id = {c.id: c for c in cats}
    assert by_id[Category.INCOME].kind is CategoryKind.INCOME and not by_id[Category.INCOME].assignable
    assert by_id[Category.UNKNOWN].kind is CategoryKind.UNKNOWN and not by_id[Category.UNKNOWN].assignable
    assert sum(c.assignable for c in cats) == 10


def test_import_formats_from_parser() -> None:
    formats = ListImportFormats(FakeParser()).execute()
    assert [f.id for f in formats] == ["george-at"]
