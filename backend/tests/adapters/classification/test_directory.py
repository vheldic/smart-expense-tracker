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


class TestNamesThatAreAlsoSurnames:
    """Review F: Händlernamen, die zugleich Vor-/Familiennamen sind, dürfen Personen-Überweisungen nicht kategorisieren."""

    # Phase 4: als classmethod, sonst PytestRemovedIn10Warning (Klassen-Fixture als Instanzmethode):
    # https://docs.pytest.org/en/stable/deprecations.html#class-scoped-fixture-as-instance-method
    @pytest.fixture(scope="class")
    @classmethod
    def entries(cls):
        return JsonMerchantDirectory().entries()

    @pytest.mark.parametrize(
        ("counterparty", "description", "amount"),
        [
            ("Maria Hofer", "Rueckzahlung Konzertkarten", -4500),
            ("Maria Hofer", "Rueckzahlung Konzertkarten", 4500),  # Eingang: darf nicht als BILLA-artige Erstattung zählen
            ("Josef Felber", "Rueckzahlung Auslage", -5000),
            ("Anna Doppler", "Geschenk", -2000),
            ("Peter Anker", "Ueberweisung", -1000),
            ("Karl Leiner", "Ueberweisung", -1000),
            ("Eva Sacher", "Anteil Urlaub", -1000),
            ("Lisa Demel", "Nachhilfe", -1000),
            ("Penny Huber", "Danke", -1000),
            ("Aida Kovac", "Babysitting", -3000),
            ("Zara Ahmed", "Nachhilfe", -2000),
            ("Thalia Gruber", "Ueberweisung", -1000),
            ("Michael Douglas", "Anteil Urlaub", -1000),
            ("Conrad Steiner", "Ueberweisung", -1000),
            ("Hofer Maria", "Rueckzahlung", -1000),
        ],
    )
    def test_transfer_to_person_is_not_a_merchant_hit(
        self, entries, counterparty: str, description: str, amount: int
    ) -> None:
        _, source = categorize(counterparty, description, amount, entries)
        assert source is not CategorySource.RULE

    @pytest.mark.parametrize(
        ("counterparty", "description", "expected"),
        [
            ("HOFER DANKT 0123", "POS 27,63 AT K1 10.10. 16:20 HOFER DANKT 0123 1030 WIEN", Category.GROCERIES),
            ("HOFER DANKT 0123", "", Category.GROCERIES),
            ("HOFER FIL. 4711 WIEN", "", Category.GROCERIES),
            (None, "POS 12,00 AT K1 HOFER FIL. 4711 WIEN", Category.GROCERIES),
            (None, "K1 07.10. 14:22 HOFER 2201 1100 WIEN", Category.GROCERIES),
            ("HOFER KG", "Online-Bestellung 4711", Category.GROCERIES),
            ("Hofer Telekom", "Rechnung 10/2026", Category.HOUSING_UTILITIES),
            ("PENNY DANKT 3344", "POS 8,47 AT K1 12.10. 20:41 PENNY 3344 1160 WIEN", Category.GROCERIES),
            (None, "POS 6,90 AT K1 14.10. 07:12 FELBER 1070 WIEN", Category.GROCERIES),
            (None, "POS 61,02 AT K1 21.10. DOPPLER 4711 4020 LINZ", Category.TRANSPORT),
            ("Zara Oesterreich Clothing GmbH", "Bestellung 12345", Category.SHOPPING),
            (None, "ZARA.COM BESTELLUNG 998877", Category.SHOPPING),
            ("Thalia Buch & Medien GmbH", "Rechnung 4711", Category.SHOPPING),
            (None, "POS 19,90 AT K1 03.11. DOUGLAS 1010 WIEN", Category.SHOPPING),
            ("THALIA", "Thalia Wien Mitte", Category.SHOPPING),  # Kreditkarte: kein POS-Hinweis
            ("DOUGLAS", "Douglas Wien Mariahilf", Category.SHOPPING),
        ],
    )
    def test_real_store_purchase_is_still_recognised(
        self, entries, counterparty: str | None, description: str, expected: Category
    ) -> None:
        assert categorize(counterparty, description, -1000, entries) == (expected, CategorySource.RULE)

    def test_salary_from_person_named_like_merchant_stays_income(self, entries) -> None:
        assert categorize("Max Hofer", "Gehalt 10/2026", 100000, entries)[0] is Category.INCOME

    @pytest.mark.parametrize(
        "description",
        [
            "POS 4,20 AT K1 15.10. 07:55 BAECKEREI GRUBER 4820 BAD ISCHL",
            "POS 32,00 AT K1 18.10. 21:10 GASTHOF POST 8990 BAD AUSSEE",
        ],
    )
    def test_place_name_bad_is_not_a_leisure_hit(self, entries, description: str) -> None:
        assert categorize(None, description, -1000, entries)[0] is not Category.ENTERTAINMENT_LEISURE

    @pytest.mark.parametrize("description", ["POS 5,90 AT K1 HALLENBAD HIETZING", "POS 4,50 AT K1 STRANDBAD GAENSEHAEUFEL"])
    def test_public_baths_are_still_leisure(self, entries, description: str) -> None:
        assert categorize(None, description, -590, entries)[0] is Category.ENTERTAINMENT_LEISURE


class TestContextMarkerValidation:
    def test_context_marker_is_accepted(self, tmp_path: Path) -> None:
        path = write(tmp_path, [{"pattern": "~hofer", "category": "GROCERIES"}])
        assert JsonMerchantDirectory(path).entries() == (MerchantEntry("~hofer", Category.GROCERIES),)

    @pytest.mark.parametrize("pattern", ["~", "~*", " ~ "])
    def test_marker_alone_is_rejected(self, tmp_path: Path, pattern: str) -> None:
        path = write(tmp_path, [{"pattern": pattern, "category": "GROCERIES"}])
        with pytest.raises(InvalidMerchantDirectory):
            JsonMerchantDirectory(path).entries()

    def test_same_name_with_and_without_marker_is_a_duplicate(self, tmp_path: Path) -> None:
        path = write(tmp_path, [
            {"pattern": "hofer", "category": "GROCERIES"},
            {"pattern": "~hofer", "category": "GROCERIES"},
        ])
        with pytest.raises(InvalidMerchantDirectory, match="hofer"):
            JsonMerchantDirectory(path).entries()
