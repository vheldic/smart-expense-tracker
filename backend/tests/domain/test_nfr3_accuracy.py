"""NFR3: Mindestens 80 % eines gelabelten Testdatensatzes werden automatisch korrekt kategorisiert.

Der Datensatz (data/nfr3_labeled.csv) ist synthetisch, aber mit realistischen George-Buchungstexten.
Er enthält bewusst Händler, die nicht im Verzeichnis stehen, damit die Quote ehrlich misst.
Der Test nutzt das ausgelieferte Händlerverzeichnis (classification-Adapter).
"""
from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

import pytest

from expense_tracker.adapters.outbound.classification.directory import JsonMerchantDirectory
from expense_tracker.domain.categories import Category
from expense_tracker.domain.categorization import categorize

DATASET = Path(__file__).parent / "data" / "nfr3_labeled.csv"
REQUIRED_ACCURACY = 0.80


@dataclass(frozen=True)
class LabeledRow:
    counterparty: str | None
    description: str
    amount_cents: int
    expected: Category


def load_dataset(path: Path = DATASET) -> list[LabeledRow]:
    with path.open(encoding="utf-8", newline="") as handle:
        return [
            LabeledRow(
                counterparty=row["counterparty"] or None,
                description=row["description"],
                amount_cents=int(row["amount_cents"]),
                expected=Category(row["expected_category"]),
            )
            for row in csv.DictReader(handle, delimiter=";")
        ]


@pytest.fixture(scope="module")
def rows() -> list[LabeledRow]:
    return load_dataset()


def test_dataset_is_large_enough_and_covers_all_categories(rows) -> None:
    assert len(rows) >= 60
    assert {r.expected for r in rows} == set(Category)


def test_nfr3_accuracy_at_least_80_percent(rows, capsys) -> None:
    directory = JsonMerchantDirectory().entries()
    misses = []
    for r in rows:
        actual, _ = categorize(r.counterparty, r.description, r.amount_cents, directory)
        if actual is not r.expected:
            misses.append(f"  {r.counterparty or ''} | {r.description}: erwartet {r.expected.value}, "
                          f"erhalten {actual.value}")
    accuracy = (len(rows) - len(misses)) / len(rows)
    report = f"NFR3-Genauigkeit: {len(rows) - len(misses)}/{len(rows)} = {accuracy:.1%}"
    with capsys.disabled():
        print("\n" + report + ("\nFehlklassifiziert:\n" + "\n".join(misses) if misses else ""))
    assert accuracy >= REQUIRED_ACCURACY, report
