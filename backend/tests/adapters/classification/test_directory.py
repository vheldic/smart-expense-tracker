"""Händlerverzeichnis aus merchants.json (ADR-015, ADR-020)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from expense_tracker.adapters.outbound.classification.directory import (
    InvalidMerchantDirectory,
    JsonMerchantDirectory,
)
from expense_tracker.domain.categories import EXPENSE_CATEGORIES, Category, CategorySource
from expense_tracker.domain.categorization import categorize
from expense_tracker.domain.entities import MerchantEntry


@pytest.fixture(scope="module")
def entries() -> tuple[MerchantEntry, ...]:
    return tuple(JsonMerchantDirectory().entries())


def write(tmp_path: Path, data: object) -> Path:
    path = tmp_path / "merchants.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


class TestBundledDirectory:
    def test_loads_package_data(self, entries) -> None:
        assert len(entries) >= 80
        assert all(isinstance(e, MerchantEntry) for e in entries)

    def test_covers_all_ten_expense_categories(self, entries) -> None:
        assert {e.category for e in entries} == set(EXPENSE_CATEGORIES)

    def test_no_income_or_unknown_entries(self, entries) -> None:
        assert not {e.category for e in entries} & {Category.INCOME, Category.UNKNOWN}

    def test_entries_are_cached(self) -> None:
        directory = JsonMerchantDirectory()
        assert directory.entries() is directory.entries()

    @pytest.mark.parametrize(
        ("text", "expected"),
        [
            ("BILLA DANKT 1234 WIEN", Category.GROCERIES),
            ("BILLA PLUS DANKT", Category.GROCERIES),
            ("SPAR DANKT 5432", Category.GROCERIES),
            ("INTERSPAR DANKT 0815", Category.GROCERIES),
            ("HOFER DANKT 0123", Category.GROCERIES),
            ("MCDONALD'S 0312 WIEN", Category.RESTAURANTS_CAFES),
            ("UBER EATS WIEN", Category.RESTAURANTS_CAFES),
            ("OEBB TICKETSHOP", Category.TRANSPORT),
            ("OMV 1234 GRAZ", Category.TRANSPORT),
            ("WIEN ENERGIE GMBH", Category.HOUSING_UTILITIES),
            ("A1 TELEKOM AUSTRIA AG", Category.HOUSING_UTILITIES),
            ("UNIQA Österreich Versicherungen AG", Category.INSURANCE),
            ("Haushaltsversicherung Polizze 123", Category.INSURANCE),
            ("AMZN Mktp DE", Category.SHOPPING),
            ("Amazon Prime*AB12", Category.SUBSCRIPTIONS_DIGITAL),
            ("NETFLIX.COM", Category.SUBSCRIPTIONS_DIGITAL),
            ("MARIEN-APOTHEKE", Category.HEALTH_PHARMACY),
            ("STADTAPOTHEKE GRAZ", Category.HEALTH_PHARMACY),
            ("CINEPLEXX DONAUPLEX", Category.ENTERTAINMENT_LEISURE),
            ("FITINN 1100 WIEN", Category.ENTERTAINMENT_LEISURE),
            ("Bargeldbehebung Bankomat", Category.CASH_FINANCIAL),
            ("Kontoführungsentgelt", Category.CASH_FINANCIAL),
        ],
    )
    def test_typical_texts(self, entries, text: str, expected: Category) -> None:
        assert categorize(None, text, -1000, entries) == (expected, CategorySource.RULE)

    def test_sparkasse_is_not_groceries(self, entries) -> None:
        category, _ = categorize("Erste Bank der oesterreichischen Sparkassen", "Überweisung", -1000, entries)
        assert category is not Category.GROCERIES


class TestValidation:
    def test_custom_file(self, tmp_path: Path) -> None:
        path = write(tmp_path, [{"pattern": "testmarkt", "category": "GROCERIES"}])
        assert JsonMerchantDirectory(path).entries() == (MerchantEntry("testmarkt", Category.GROCERIES),)

    def test_unknown_category_is_rejected(self, tmp_path: Path) -> None:
        path = write(tmp_path, [{"pattern": "x", "category": "FOOD"}])
        with pytest.raises(InvalidMerchantDirectory, match="FOOD"):
            JsonMerchantDirectory(path).entries()

    @pytest.mark.parametrize("category", ["INCOME", "UNKNOWN"])
    def test_non_expense_category_is_rejected(self, tmp_path: Path, category: str) -> None:
        path = write(tmp_path, [{"pattern": "x", "category": category}])
        with pytest.raises(InvalidMerchantDirectory):
            JsonMerchantDirectory(path).entries()

    @pytest.mark.parametrize("pattern", ["", "   ", "*", None, 5])
    def test_invalid_pattern_is_rejected(self, tmp_path: Path, pattern: object) -> None:
        path = write(tmp_path, [{"pattern": pattern, "category": "GROCERIES"}])
        with pytest.raises(InvalidMerchantDirectory):
            JsonMerchantDirectory(path).entries()

    def test_duplicate_pattern_is_rejected(self, tmp_path: Path) -> None:
        path = write(tmp_path, [
            {"pattern": "BILLA", "category": "GROCERIES"},
            {"pattern": "billa", "category": "SHOPPING"},
        ])
        with pytest.raises(InvalidMerchantDirectory, match="billa"):
            JsonMerchantDirectory(path).entries()

    @pytest.mark.parametrize("data", [{}, "x", [1], [{"pattern": "x"}]])
    def test_wrong_structure_is_rejected(self, tmp_path: Path, data: object) -> None:
        with pytest.raises(InvalidMerchantDirectory):
            JsonMerchantDirectory(write(tmp_path, data)).entries()

    def test_broken_json_is_rejected(self, tmp_path: Path) -> None:
        path = tmp_path / "merchants.json"
        path.write_text("[{", encoding="utf-8")
        with pytest.raises(InvalidMerchantDirectory):
            JsonMerchantDirectory(path).entries()
