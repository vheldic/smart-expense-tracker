"""Einzelwerte: Betrag in Cent, Datum, Text."""
from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

import pytest

from expense_tracker.adapters.outbound.parsing.values import cell_text, parse_amount_cents, parse_date

DATE_FORMATS = ("%d.%m.%Y", "%Y-%m-%d")


@pytest.mark.parametrize(
    ("raw", "cents"),
    [
        ("-1.234,56", -123456),
        ("1.234,56", 123456),
        ("+1.234,56", 123456),
        ("-1234,56", -123456),
        ("12,3", 1230),
        ("12", 1200),
        ("0,05", 5),
        ("-0,99", -99),
        (" - 12,30 ", -1230),
        ("1.000.000,00", 100000000),
        ("1 234,56", 123456),  # geschütztes Leerzeichen als Tausendertrenner
        ("−45,00", -4500),  # typografisches Minus
        ("12,300", 1230),  # Nullen hinter der zweiten Stelle sind harmlos
    ],
)
def test_amount_text_to_cents(raw: str, cents: int) -> None:
    assert parse_amount_cents(raw) == cents


@pytest.mark.parametrize("raw", ["12,3x", "abc", "1,2,3", "12.34", "1.23,45", "--5", "+", "12,", "=1+1", "1e5"])
def test_invalid_amount_text(raw: str) -> None:
    with pytest.raises(ValueError, match="kein gültiger Betrag"):
        parse_amount_cents(raw)


def test_invalid_amount_message_matches_architecture_example() -> None:
    with pytest.raises(ValueError) as exc:
        parse_amount_cents("12,3x")
    assert str(exc.value) == "„12,3x“ ist kein gültiger Betrag."


def test_more_than_two_decimals_is_error() -> None:
    with pytest.raises(ValueError, match="mehr als zwei Nachkommastellen"):
        parse_amount_cents("1,234")


def test_missing_amount() -> None:
    with pytest.raises(ValueError, match="Betrag fehlt"):
        parse_amount_cents("  ")


def test_absurdly_long_amount_is_rejected() -> None:
    with pytest.raises(ValueError, match="kein gültiger Betrag"):
        parse_amount_cents("1" * 30)


@pytest.mark.parametrize(
    ("value", "cents"),
    [(12.3, 1230), (-0.1, -10), (0.29, 29), (-1234.56, -123456), (1150.1, 115010), (42, 4200), (Decimal("-9.99"), -999)],
)
def test_numeric_cells_without_float_errors(value: object, cents: int) -> None:
    # 0.29 * 100 == 28.999999999999996 mit float – über Decimal(str()) bleibt es exakt 29.
    assert parse_amount_cents(value) == cents


@pytest.mark.parametrize("value", [0.001, float("nan"), float("inf"), True])
def test_invalid_numeric_cells(value: object) -> None:
    with pytest.raises(ValueError):
        parse_amount_cents(value)


def test_dates() -> None:
    assert parse_date("01.10.2026", DATE_FORMATS) == date(2026, 10, 1)
    assert parse_date(" 2026-10-01 ", DATE_FORMATS) == date(2026, 10, 1)
    assert parse_date(datetime(2026, 10, 1, 13, 5), DATE_FORMATS) == date(2026, 10, 1)
    assert parse_date(date(2026, 10, 1), DATE_FORMATS) == date(2026, 10, 1)


@pytest.mark.parametrize("value", ["31.02.2026", "2026/10/01", "1.10.26x", 46000, "heute"])
def test_invalid_dates(value: object) -> None:
    with pytest.raises(ValueError, match="kein gültiges Datum"):
        parse_date(value, DATE_FORMATS)


def test_missing_date() -> None:
    with pytest.raises(ValueError, match="Datum fehlt"):
        parse_date(None, DATE_FORMATS)


def test_cell_text_is_plain_text() -> None:
    assert cell_text("  BILLA\r\n DANKT\t6123 ") == "BILLA DANKT 6123"
    assert cell_text(None) == ""
    assert cell_text(4711) == "4711"
    assert cell_text("=HYPERLINK(\"x\")") == "=HYPERLINK(\"x\")"  # bleibt Text, wird nicht ausgewertet


# ------------------------------------------------------------------ Phase 4: AI-generierte Randfälle
# Aus US-01/ADR-029 abgeleitet und vor dem Lauf mit den Fällen oben abgeglichen: von 24 Vorschlägen waren
# 13 schon abgedeckt, 2 ohne Grundlage in den Anforderungen, 1 trivial; 8 übernommen
# (siehe docs/agent-log/J-testgenerierung.md).


@pytest.mark.parametrize("raw", ["12,30 EUR", ",50", "(12,50)", "12,50-"])
def test_amount_formats_george_does_not_use_are_rejected(raw: str) -> None:
    """Strenger Import (ADR-029): Währung steht in eigener Spalte, Vorzeichen nur vorne."""
    with pytest.raises(ValueError, match="kein gültiger Betrag"):
        parse_amount_cents(raw)


def test_excel_computed_amount_with_binary_noise_is_accepted() -> None:
    """Excel speichert berechnete Zellen mit voller double-Genauigkeit: =0,1+0,2 steht als 0.30000000000000004
    in der Datei und wird in Excel als 0,30 angezeigt. Die Datei ist gültig (US-01) und darf nicht wegen
    „mehr als zwei Nachkommastellen“ abgelehnt werden."""
    assert parse_amount_cents(0.1 + 0.2) == 30
    assert parse_amount_cents(-(0.1 + 0.7)) == -80


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("29.02.2028", date(2028, 2, 29)), ("1.10.2026", date(2026, 10, 1))],
)
def test_valid_dates_edge_cases(raw: str, expected: date) -> None:
    assert parse_date(raw, DATE_FORMATS) == expected


def test_two_digit_year_is_rejected() -> None:
    """„01.10.26“ ist mehrdeutig (Jahrhundert) und kein George-Format."""
    with pytest.raises(ValueError, match="kein gültiges Datum"):
        parse_date("01.10.26", DATE_FORMATS)
