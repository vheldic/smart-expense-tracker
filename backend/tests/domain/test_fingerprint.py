"""Normalisierung, kanonische Eingabe und Vorkommens-Nr. (ADR-021, ADR-027, architecture.md 7.5)."""
from __future__ import annotations

from datetime import date
from uuid import UUID

from expense_tracker.domain.entities import ParsedRow
from expense_tracker.domain.fingerprint import canonical_fingerprint_input, normalize_text, occurrence_numbers


def row(n: int, d: date, amount: int, cp: str | None, desc: str) -> ParsedRow:
    return ParsedRow(row_number=n, booking_date=d, amount_cents=amount, counterparty=cp, description=desc)


class TestNormalizeText:
    def test_joins_counterparty_and_description(self) -> None:
        assert normalize_text("BILLA DANKT", "Bezahlung Karte") == "billa dankt bezahlung karte"

    def test_lowercase(self) -> None:
        assert normalize_text("SPAR", "MIT KARTE") == "spar mit karte"

    def test_collapses_multiple_whitespace_and_trims(self) -> None:
        assert normalize_text("  OMV   1234 ", "  Tankstelle\t\tGraz \n") == "omv 1234 tankstelle graz"

    def test_none_counterparty(self) -> None:
        assert normalize_text(None, "Kontoführung") == "kontoführung"

    def test_empty_counterparty_does_not_add_space(self) -> None:
        assert normalize_text("", "Spesen") == "spesen"

    def test_umlauts_composed_and_decomposed_are_equal(self) -> None:
        composed = "ÖBB Ticket"  # Ö als ein Zeichen
        decomposed = "ÖBB Ticket"  # O + kombinierendes Trema
        assert normalize_text(None, composed) == normalize_text(None, decomposed) == "öbb ticket"

    def test_casefold_eszett(self) -> None:
        assert normalize_text(None, "STRASSE") == normalize_text(None, "Straße")

    def test_nfkc_compatibility_characters(self) -> None:
        # geschütztes Leerzeichen und Vollbreiten-Buchstaben
        assert normalize_text("BILLA PLUS", "Ａ") == "billa plus a"


class TestCanonicalInput:
    def test_format(self) -> None:
        acc = UUID("a3f2c1d0-0000-4000-8000-000000000001")
        result = canonical_fingerprint_input(acc, date(2026, 1, 5), -1299, "billa dankt", 2)
        assert result == "a3f2c1d0-0000-4000-8000-000000000001|2026-01-05|-1299|billa dankt|2"

    def test_different_occurrence_gives_different_input(self) -> None:
        acc = UUID(int=1)
        a = canonical_fingerprint_input(acc, date(2026, 1, 5), -100, "x", 1)
        b = canonical_fingerprint_input(acc, date(2026, 1, 5), -100, "x", 2)
        assert a != b


class TestOccurrenceNumbers:
    def test_unique_rows_all_one(self) -> None:
        rows = [
            row(2, date(2026, 1, 1), -100, "A", "x"),
            row(3, date(2026, 1, 1), -200, "A", "x"),
            row(4, date(2026, 1, 2), -100, "A", "x"),
        ]
        assert occurrence_numbers(rows) == [1, 1, 1]

    def test_identical_rows_are_counted_from_one(self) -> None:
        rows = [
            row(2, date(2026, 1, 1), -350, "WIENER LINIEN", "Fahrschein"),
            row(3, date(2026, 1, 1), -350, "WIENER LINIEN", "Fahrschein"),
            row(4, date(2026, 1, 1), -999, "SPAR", "Karte"),
            row(5, date(2026, 1, 1), -350, "WIENER LINIEN", "Fahrschein"),
        ]
        assert occurrence_numbers(rows) == [1, 2, 1, 3]

    def test_comparison_uses_normalized_text(self) -> None:
        rows = [
            row(2, date(2026, 1, 1), -350, "Wiener  Linien", "FAHRSCHEIN"),
            row(3, date(2026, 1, 1), -350, "WIENER LINIEN", "fahrschein "),
        ]
        assert occurrence_numbers(rows) == [1, 2]

    def test_empty(self) -> None:
        assert occurrence_numbers([]) == []

    def test_same_file_twice_gives_same_numbers(self) -> None:
        rows = [row(i, date(2026, 1, 1), -100, "A", "x") for i in range(2, 6)]
        assert occurrence_numbers(rows) == occurrence_numbers(list(rows)) == [1, 2, 3, 4]
