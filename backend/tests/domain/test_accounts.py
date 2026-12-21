"""Kontonamen: 1..60 Zeichen nach Trimmen, eindeutig ohne Groß-/Kleinschreibung (architecture.md 7.1, 8.7)."""
from __future__ import annotations

import pytest

from expense_tracker.domain.accounts import MAX_ACCOUNT_NAME_LENGTH, account_name_key, validate_account_name
from expense_tracker.domain.errors import InvalidAccountName


def test_valid_name_is_trimmed() -> None:
    assert validate_account_name("  Girokonto Erste Bank  ") == "Girokonto Erste Bank"


def test_one_character_is_valid() -> None:
    assert validate_account_name("G") == "G"


def test_exactly_max_length_is_valid() -> None:
    name = "x" * MAX_ACCOUNT_NAME_LENGTH
    assert validate_account_name(name) == name


def test_max_length_counts_after_trimming() -> None:
    name = "x" * MAX_ACCOUNT_NAME_LENGTH
    assert validate_account_name(f"   {name}   ") == name


@pytest.mark.parametrize("name", ["", "   ", "\t\n"])
def test_empty_name_is_rejected_with_german_message(name: str) -> None:
    with pytest.raises(InvalidAccountName) as exc:
        validate_account_name(name)
    assert "leer" in exc.value.detail
    assert exc.value.code == "VALIDATION_ERROR"


def test_too_long_name_is_rejected() -> None:
    with pytest.raises(InvalidAccountName) as exc:
        validate_account_name("x" * (MAX_ACCOUNT_NAME_LENGTH + 1))
    assert "60" in exc.value.detail


def test_control_characters_are_rejected() -> None:
    with pytest.raises(InvalidAccountName):
        validate_account_name("Giro\nkonto")


def test_umlauts_are_allowed() -> None:
    assert validate_account_name("Sparbuch Österreich") == "Sparbuch Österreich"


def test_name_key_ignores_case_and_outer_whitespace() -> None:
    assert account_name_key("  Girokonto ") == account_name_key("GIROKONTO")


def test_name_key_uses_casefold() -> None:
    assert account_name_key("Straße") == account_name_key("STRASSE")


def test_different_names_have_different_keys() -> None:
    assert account_name_key("Girokonto") != account_name_key("Kreditkarte")
