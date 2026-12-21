"""Filter, Sortierung, Seitenbildung, Summen (US-04, architecture.md 8.4, 8.6)."""
from __future__ import annotations

from datetime import UTC, date, datetime
from uuid import UUID, uuid4

import pytest

from expense_tracker.domain.categories import Category, CategorySource
from expense_tracker.domain.entities import Transaction
from expense_tracker.domain.query import (
    DEFAULT_LIMIT,
    MAX_LIMIT,
    SortKey,
    TransactionFilter,
    apply_filter,
    paginate,
    sort_transactions,
    summarize_by_category,
)

NOW = datetime(2026, 11, 15, 9, 30, tzinfo=UTC)


def make_tx(
    *,
    booking_date: date = date(2026, 10, 14),
    amount_cents: int = -1299,
    category: Category = Category.GROCERIES,
    account_id: UUID | None = None,
    tx_id: UUID | None = None,
    counterparty: str | None = "BILLA DANKT 1234",
    description: str = "Bezahlung Karte",
    source: CategorySource = CategorySource.RULE,
) -> Transaction:
    return Transaction(
        id=tx_id or uuid4(),
        account_id=account_id or uuid4(),
        booking_date=booking_date,
        amount_cents=amount_cents,
        counterparty=counterparty,
        description=description,
        category=category,
        category_source=source,
        imported_at=NOW,
        updated_at=NOW,
    )


ACC_GIRO = UUID(int=1)
ACC_CARD = UUID(int=2)


@pytest.fixture
def txs():
    return [
        make_tx(tx_id=UUID(int=11), booking_date=date(2026, 10, 1), amount_cents=-1000,
                category=Category.GROCERIES, account_id=ACC_GIRO),
        make_tx(tx_id=UUID(int=12), booking_date=date(2026, 10, 15), amount_cents=-2500,
                category=Category.TRANSPORT, account_id=ACC_GIRO),
        make_tx(tx_id=UUID(int=13), booking_date=date(2026, 10, 31), amount_cents=250000,
                category=Category.INCOME, account_id=ACC_GIRO, source=CategorySource.AUTO),
        make_tx(tx_id=UUID(int=14), booking_date=date(2026, 11, 1), amount_cents=-499,
                category=Category.UNKNOWN, account_id=ACC_CARD, source=CategorySource.AUTO),
        make_tx(tx_id=UUID(int=15), booking_date=date(2026, 9, 30), amount_cents=-700,
                category=Category.GROCERIES, account_id=ACC_CARD),
    ]


def ids(items) -> list[int]:
    return [t.id.int for t in items]


class TestFilter:
    def test_no_filter_returns_all(self, txs) -> None:
        assert ids(apply_filter(txs, TransactionFilter())) == [11, 12, 13, 14, 15]

    def test_single_category(self, txs) -> None:
        result = apply_filter(txs, TransactionFilter(categories=frozenset({Category.GROCERIES})))
        assert ids(result) == [11, 15]

    def test_multiple_categories(self, txs) -> None:
        flt = TransactionFilter(categories=frozenset({Category.TRANSPORT, Category.UNKNOWN}))
        assert ids(apply_filter(txs, flt)) == [12, 14]

    def test_income_and_unknown_can_be_filtered(self, txs) -> None:
        flt = TransactionFilter(categories=frozenset({Category.INCOME}))
        assert ids(apply_filter(txs, flt)) == [13]

    def test_empty_category_set_matches_nothing(self, txs) -> None:
        assert apply_filter(txs, TransactionFilter(categories=frozenset())) == []

    def test_account(self, txs) -> None:
        assert ids(apply_filter(txs, TransactionFilter(account_ids=frozenset({ACC_CARD})))) == [14, 15]

    def test_date_range_bounds_are_inclusive(self, txs) -> None:
        flt = TransactionFilter(date_from=date(2026, 10, 1), date_to=date(2026, 10, 31))
        assert ids(apply_filter(txs, flt)) == [11, 12, 13]

    def test_only_date_from(self, txs) -> None:
        assert ids(apply_filter(txs, TransactionFilter(date_from=date(2026, 10, 31)))) == [13, 14]

    def test_only_date_to(self, txs) -> None:
        assert ids(apply_filter(txs, TransactionFilter(date_to=date(2026, 10, 1)))) == [11, 15]

    def test_single_day(self, txs) -> None:
        flt = TransactionFilter(date_from=date(2026, 10, 15), date_to=date(2026, 10, 15))
        assert ids(apply_filter(txs, flt)) == [12]

    def test_reversed_range_is_empty(self, txs) -> None:
        flt = TransactionFilter(date_from=date(2026, 11, 1), date_to=date(2026, 10, 1))
        assert apply_filter(txs, flt) == []

    def test_combined_filters(self, txs) -> None:
        flt = TransactionFilter(
            categories=frozenset({Category.GROCERIES}),
            account_ids=frozenset({ACC_GIRO}),
            date_from=date(2026, 10, 1),
        )
        assert ids(apply_filter(txs, flt)) == [11]

    def test_input_is_not_modified(self, txs) -> None:
        before = list(txs)
        apply_filter(txs, TransactionFilter(categories=frozenset({Category.GROCERIES})))
        assert txs == before


class TestSort:
    def test_default_is_booking_date_desc(self, txs) -> None:
        assert ids(sort_transactions(txs, SortKey.BOOKING_DATE_DESC)) == [14, 13, 12, 11, 15]

    def test_booking_date_asc(self, txs) -> None:
        assert ids(sort_transactions(txs, SortKey.BOOKING_DATE_ASC)) == [15, 11, 12, 13, 14]

    def test_amount_asc(self, txs) -> None:
        assert ids(sort_transactions(txs, SortKey.AMOUNT_ASC)) == [12, 11, 15, 14, 13]

    def test_amount_desc(self, txs) -> None:
        assert ids(sort_transactions(txs, SortKey.AMOUNT_DESC)) == [13, 14, 15, 11, 12]

    def test_tie_on_amount_uses_booking_date_desc_then_id(self) -> None:
        a = make_tx(tx_id=UUID(int=3), booking_date=date(2026, 1, 1), amount_cents=-100)
        b = make_tx(tx_id=UUID(int=2), booking_date=date(2026, 1, 2), amount_cents=-100)
        c = make_tx(tx_id=UUID(int=1), booking_date=date(2026, 1, 1), amount_cents=-100)
        assert ids(sort_transactions([a, b, c], SortKey.AMOUNT_ASC)) == [2, 1, 3]

    def test_tie_on_date_uses_id(self) -> None:
        a = make_tx(tx_id=UUID(int=9), booking_date=date(2026, 1, 1))
        b = make_tx(tx_id=UUID(int=4), booking_date=date(2026, 1, 1))
        assert ids(sort_transactions([a, b], SortKey.BOOKING_DATE_DESC)) == [4, 9]
        assert ids(sort_transactions([a, b], SortKey.BOOKING_DATE_ASC)) == [4, 9]

    def test_sort_is_deterministic_for_any_input_order(self, txs) -> None:
        assert sort_transactions(txs, SortKey.AMOUNT_DESC) == sort_transactions(
            list(reversed(txs)), SortKey.AMOUNT_DESC
        )


class TestPaginate:
    def test_defaults(self) -> None:
        assert DEFAULT_LIMIT == 100
        assert MAX_LIMIT == 500

    def test_first_page(self, txs) -> None:
        page = paginate(txs, limit=2, offset=0)
        assert ids(page.items) == [11, 12]
        assert page.total == 5

    def test_last_partial_page(self, txs) -> None:
        page = paginate(txs, limit=2, offset=4)
        assert ids(page.items) == [15]
        assert page.total == 5

    def test_offset_beyond_end_is_empty(self, txs) -> None:
        page = paginate(txs, limit=10, offset=5)
        assert page.items == []
        assert page.total == 5

    def test_max_limit_allowed(self, txs) -> None:
        assert len(paginate(txs, limit=MAX_LIMIT, offset=0).items) == 5

    def test_limit_one_allowed(self, txs) -> None:
        assert ids(paginate(txs, limit=1, offset=1).items) == [12]

    @pytest.mark.parametrize("limit", [0, -1, MAX_LIMIT + 1])
    def test_invalid_limit(self, txs, limit: int) -> None:
        with pytest.raises(ValueError):
            paginate(txs, limit=limit, offset=0)

    def test_negative_offset(self, txs) -> None:
        with pytest.raises(ValueError):
            paginate(txs, limit=10, offset=-1)

    def test_empty_input(self) -> None:
        page = paginate([], limit=10, offset=0)
        assert page.items == [] and page.total == 0


class TestSummary:
    def test_income_is_excluded(self, txs) -> None:
        summary = summarize_by_category(txs)
        assert Category.INCOME not in [i.category for i in summary.items]

    def test_totals_and_counts(self, txs) -> None:
        summary = summarize_by_category(txs)
        by_cat = {i.category: (i.total_cents, i.transaction_count) for i in summary.items}
        assert by_cat == {
            Category.TRANSPORT: (2500, 1),
            Category.GROCERIES: (1700, 2),
            Category.UNKNOWN: (499, 1),
        }
        assert summary.total_cents == 2500 + 1700 + 499

    def test_sorted_descending_by_total(self, txs) -> None:
        summary = summarize_by_category(txs)
        assert [i.category for i in summary.items] == [
            Category.TRANSPORT, Category.GROCERIES, Category.UNKNOWN,
        ]

    def test_unknown_is_own_row(self) -> None:
        summary = summarize_by_category([make_tx(amount_cents=-4500, category=Category.UNKNOWN)])
        assert [(i.category, i.total_cents) for i in summary.items] == [(Category.UNKNOWN, 4500)]

    def test_refund_reduces_category_total(self) -> None:
        summary = summarize_by_category([
            make_tx(amount_cents=-8000, category=Category.SHOPPING),
            make_tx(amount_cents=3000, category=Category.SHOPPING, source=CategorySource.MANUAL),
        ])
        assert summary.items[0].total_cents == 5000
        assert summary.items[0].transaction_count == 2
        assert summary.total_cents == 5000

    def test_categories_without_transactions_do_not_appear(self) -> None:
        summary = summarize_by_category([make_tx(amount_cents=-100, category=Category.INSURANCE)])
        assert [i.category for i in summary.items] == [Category.INSURANCE]

    def test_empty_input(self) -> None:
        summary = summarize_by_category([])
        assert summary.items == [] and summary.total_cents == 0

    def test_only_income(self) -> None:
        summary = summarize_by_category([make_tx(amount_cents=250000, category=Category.INCOME)])
        assert summary.items == [] and summary.total_cents == 0

    def test_tie_is_ordered_by_category_order(self) -> None:
        summary = summarize_by_category([
            make_tx(amount_cents=-100, category=Category.SHOPPING),
            make_tx(amount_cents=-100, category=Category.GROCERIES),
        ])
        assert [i.category for i in summary.items] == [Category.GROCERIES, Category.SHOPPING]

    def test_summary_matches_filtered_list(self, txs) -> None:
        flt = TransactionFilter(account_ids=frozenset({ACC_CARD}))
        summary = summarize_by_category(apply_filter(txs, flt))
        assert summary.total_cents == 499 + 700
