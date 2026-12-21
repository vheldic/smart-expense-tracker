"""NFR3 auf einem unabhängigen Datensatz (Phase 4, Kreuzprüfung der 92,2 % aus Phase 3).

Den ersten Datensatz (`nfr3_labeled.csv`) hat dieselbe AI erstellt, die auch das Händlerverzeichnis geschrieben hat
(ai-usage.md, Phase 3, Abschnitt 15) – die Quote ist daher eher optimistisch. `nfr3_holdout.csv` wurde in Phase 4
erstellt, OHNE `merchants.json` oder den ersten Datensatz einzusehen: typische österreichische Buchungen einer
Studentin (Ketten, lokale Geschäfte, Lastschriften, Eingänge, Überweisungen an Personen).

Regel: Das Händlerverzeichnis wird NICHT an diesen Datensatz angepasst, sonst misst er nichts mehr. Neue Händler
gehören ins Verzeichnis, wenn sie fachlich fehlen – gemessen wird danach mit neuen Daten.
Zeilen mit „mehrdeutig“ in `note` haben keine eindeutige Kategorie laut requirements.md (z. B. Drogerie, Handyvertrag).
"""
from __future__ import annotations

import csv
from pathlib import Path

import pytest

from expense_tracker.adapters.outbound.classification.directory import JsonMerchantDirectory
from expense_tracker.domain.categories import Category
from expense_tracker.domain.categorization import categorize

from .test_nfr3_accuracy import REQUIRED_ACCURACY, LabeledRow, load_dataset

HOLDOUT = Path(__file__).parent / "data" / "nfr3_holdout.csv"


def _ambiguous_rows() -> set[int]:
    with HOLDOUT.open(encoding="utf-8", newline="") as handle:
        return {i for i, row in enumerate(csv.DictReader(handle, delimiter=";")) if "mehrdeutig" in row["note"]}


@pytest.fixture(scope="module")
def rows() -> list[LabeledRow]:
    return load_dataset(HOLDOUT)


def test_holdout_is_large_enough_and_covers_all_categories(rows: list[LabeledRow]) -> None:
    assert len(rows) >= 80
    assert {r.expected for r in rows} == set(Category)


def test_nfr3_holds_on_independent_data(rows: list[LabeledRow], capsys: pytest.CaptureFixture[str]) -> None:
    directory = JsonMerchantDirectory().entries()
    ambiguous = _ambiguous_rows()
    misses: list[str] = []
    clear_hits = clear_total = 0
    for index, r in enumerate(rows):
        actual, _ = categorize(r.counterparty, r.description, r.amount_cents, directory)
        hit = actual is r.expected
        if index not in ambiguous:
            clear_total += 1
            clear_hits += hit
        if not hit:
            tag = " (mehrdeutig)" if index in ambiguous else ""
            misses.append(f"  {r.counterparty or ''} | {r.description}: erwartet {r.expected.value}, "
                          f"erhalten {actual.value}{tag}")
    hits = len(rows) - len(misses)
    accuracy = hits / len(rows)
    report = (f"NFR3 unabhängiger Datensatz: {hits}/{len(rows)} = {accuracy:.1%} "
              f"(ohne mehrdeutige Zeilen: {clear_hits}/{clear_total} = {clear_hits / clear_total:.1%})")
    with capsys.disabled():
        print("\n" + report + ("\nFehlklassifiziert:\n" + "\n".join(misses) if misses else ""))
    assert accuracy >= REQUIRED_ACCURACY, report
