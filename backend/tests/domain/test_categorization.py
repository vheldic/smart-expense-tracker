"""Automatische Kategorisierung (US-02, ADR-015, ADR-030, architecture.md 7.3)."""
from __future__ import annotations

import pytest

from expense_tracker.domain.categories import Category, CategorySource
from expense_tracker.domain.categorization import categorize
from expense_tracker.domain.entities import MerchantEntry

G = Category.GROCERIES
DIRECTORY = (
    MerchantEntry("BILLA", G),
    MerchantEntry("billa plus", G),
    MerchantEntry("spar", G),
    MerchantEntry("interspar", G),
    MerchantEntry("Sparkasse", Category.CASH_FINANCIAL),
    MerchantEntry("ÖBB", Category.TRANSPORT),
    MerchantEntry("omv", Category.TRANSPORT),
    MerchantEntry("mcdonalds", Category.RESTAURANTS_CAFES),
    MerchantEntry("apple.com/bill", Category.SUBSCRIPTIONS_DIGITAL),
    MerchantEntry("disney+", Category.SUBSCRIPTIONS_DIGITAL),
    MerchantEntry("*apotheke", Category.HEALTH_PHARMACY),
    MerchantEntry("amazon", Category.SHOPPING),
    MerchantEntry("amazon prime", Category.SUBSCRIPTIONS_DIGITAL),
)


def cat(cp: str | None, desc: str, amount: int = -1000) -> tuple[Category, CategorySource]:
    return categorize(cp, desc, amount, DIRECTORY)


class TestDirectoryHits:
    def test_hit_in_counterparty(self) -> None:
        assert cat("BILLA DANKT 1234", "Bezahlung Karte") == (G, CategorySource.RULE)

    def test_hit_in_description(self) -> None:
        assert cat(None, "POS 12,99 AT K1 BILLA DANKT 1234 WIEN") == (G, CategorySource.RULE)

    def test_case_insensitive(self) -> None:
        assert cat("Billa Dankt", "") == (G, CategorySource.RULE)

    def test_multiple_spaces_in_text(self) -> None:
        assert cat("BILLA    PLUS   DANKT", "") == (G, CategorySource.RULE)

    def test_pattern_with_punctuation(self) -> None:
        assert cat(None, "APPLE.COM/BILL ITUNES.COM IE") == (Category.SUBSCRIPTIONS_DIGITAL, CategorySource.RULE)

    def test_pattern_ending_with_plus(self) -> None:
        assert cat("DISNEY+", "Abo") == (Category.SUBSCRIPTIONS_DIGITAL, CategorySource.RULE)

    def test_hit_after_digits_and_symbols(self) -> None:
        assert cat(None, "4711*OMV 1234 GRAZ") == (Category.TRANSPORT, CategorySource.RULE)


class TestWordBoundaries:
    def test_spar_does_not_match_sparkasse(self) -> None:
        assert cat("STEIERMÄRKISCHE SPARKASSE", "Kontoführung") == (
            Category.CASH_FINANCIAL, CategorySource.RULE,
        )

    def test_spar_does_not_match_inside_word(self) -> None:
        assert cat(None, "Sparbuch Einzahlung") == (Category.UNKNOWN, CategorySource.AUTO)

    def test_interspar_hits_its_own_entry(self) -> None:
        assert cat("INTERSPAR DANKT", "")[0] is G

    def test_spar_with_digits_attached_is_not_a_word(self) -> None:
        assert cat(None, "XSPAR1") == (Category.UNKNOWN, CategorySource.AUTO)

    def test_spar_followed_by_punctuation(self) -> None:
        assert cat(None, "SPAR-DANKT") == (G, CategorySource.RULE)

    def test_wildcard_allows_compound_word(self) -> None:
        assert cat("MARIENAPOTHEKE", "")[0] is Category.HEALTH_PHARMACY

    def test_wildcard_still_needs_right_boundary(self) -> None:
        assert cat(None, "Apothekerkammer Beitrag")[0] is Category.UNKNOWN


class TestUmlautsAndApostrophes:
    def test_oe_spelling_matches_umlaut_pattern(self) -> None:
        assert cat("OEBB PERSONENVERKEHR", "")[0] is Category.TRANSPORT

    def test_umlaut_matches(self) -> None:
        assert cat("ÖBB-PERSONENVERKEHR AG", "")[0] is Category.TRANSPORT

    def test_decomposed_umlaut_matches(self) -> None:
        assert cat("ÖBB", "")[0] is Category.TRANSPORT

    def test_apostrophe_is_ignored(self) -> None:
        assert cat("MCDONALD'S 123", "")[0] is Category.RESTAURANTS_CAFES


class TestLongestPatternWins:
    def test_longer_pattern_wins(self) -> None:
        assert cat(None, "AMAZON PRIME*AB12CD") == (Category.SUBSCRIPTIONS_DIGITAL, CategorySource.RULE)

    def test_shorter_pattern_when_longer_does_not_match(self) -> None:
        assert cat(None, "AMAZON.DE MARKETPLACE")[0] is Category.SHOPPING

    def test_order_of_directory_does_not_matter(self) -> None:
        reversed_dir = tuple(reversed(DIRECTORY))
        text = "AMAZON PRIME*AB12CD"
        assert categorize(None, text, -499, reversed_dir) == categorize(None, text, -499, DIRECTORY)

    def test_tie_is_deterministic(self) -> None:
        d1 = (MerchantEntry("aaa", Category.SHOPPING), MerchantEntry("bbb", Category.TRANSPORT))
        d2 = tuple(reversed(d1))
        assert categorize(None, "bbb aaa", -1, d1) == categorize(None, "bbb aaa", -1, d2)


class TestWithoutHit:
    def test_positive_amount_is_income(self) -> None:
        assert cat("ARBEITGEBER GMBH", "Gehalt 11/2026", 250000) == (Category.INCOME, CategorySource.AUTO)

    def test_negative_amount_is_unknown(self) -> None:
        assert cat("Max Mustermann", "Rückzahlung", -5000) == (Category.UNKNOWN, CategorySource.AUTO)

    def test_zero_amount_is_unknown(self) -> None:
        assert cat("Irgendwer", "", 0) == (Category.UNKNOWN, CategorySource.AUTO)

    def test_empty_directory(self) -> None:
        assert categorize("BILLA", "", -100, ()) == (Category.UNKNOWN, CategorySource.AUTO)


class TestPositiveAmountWithHit:
    def test_refund_from_merchant_keeps_merchant_category(self) -> None:
        # Erstattung von BILLA ist kein Einkommen, sondern mindert die Groceries-Ausgaben.
        assert cat("BILLA DANKT 1234", "Gutschrift Retour", 499) == (G, CategorySource.RULE)

    @pytest.mark.parametrize("desc", ["Gehalt 11/2026", "LOHN/GEHALT", "Pension 12/2026", "Bezug November"])
    def test_salary_from_merchant_employer_is_income(self, desc: str) -> None:
        assert cat("SPAR Österreichische Warenhandels-AG", desc, 210000) == (
            Category.INCOME, CategorySource.AUTO,
        )

    def test_salary_keyword_does_not_make_expense_income(self) -> None:
        assert cat("BILLA", "Gehalt", -100)[0] is G


class TestNeverIncomeForExpenses:
    def test_income_entry_in_directory_is_ignored_for_expenses(self) -> None:
        directory = (MerchantEntry("arbeitgeber", Category.INCOME),)
        result = categorize("ARBEITGEBER", "", -100, directory)
        assert result[0] is not Category.INCOME


class TestNeedsMerchantContext:
    """Review F: `~` vor einem Muster = Name, der auch ein Personenname ist; trifft nur mit Händlerkontext."""

    AMBIGUOUS = (MerchantEntry("~hofer", G), MerchantEntry("~zara", Category.SHOPPING))

    def cat(self, cp: str | None, desc: str, amount: int = -1000) -> tuple[Category, CategorySource]:
        return categorize(cp, desc, amount, self.AMBIGUOUS)

    def test_person_transfer_is_not_a_hit(self) -> None:
        assert self.cat("Maria Hofer", "Rueckzahlung Konzertkarten") == (Category.UNKNOWN, CategorySource.AUTO)

    def test_person_transfer_inflow_is_income_not_refund(self) -> None:
        assert self.cat("Maria Hofer", "Rueckzahlung", 4500) == (Category.INCOME, CategorySource.AUTO)

    @pytest.mark.parametrize("cp", ["HOFER DANKT 0123", "HOFER FIL. 4711 WIEN", "Hofer Filiale 12", "HOFER KG"])
    def test_merchant_suffix_after_name_is_context(self, cp: str) -> None:
        assert self.cat(cp, "") == (G, CategorySource.RULE)

    @pytest.mark.parametrize("desc", ["POS 12,00 AT K1 HOFER 4711 WIEN", "K2 07.10. 14:22 HOFER 2201 1100 WIEN",
                                      "Kartenzahlung HOFER 0815"])
    def test_card_payment_marker_is_context(self, desc: str) -> None:
        assert self.cat(None, desc) == (G, CategorySource.RULE)

    @pytest.mark.parametrize("cp", ["HOFER", "HOFER 0123", "Hofer #12"])
    def test_counterparty_that_is_only_the_name_is_context(self, cp: str) -> None:
        assert self.cat(cp, "Einkauf") == (G, CategorySource.RULE)

    def test_surname_first_person_is_not_a_hit(self) -> None:
        assert self.cat("Hofer Maria", "Rueckzahlung") == (Category.UNKNOWN, CategorySource.AUTO)

    def test_web_shop_domain_is_context(self) -> None:
        assert self.cat(None, "ZARA.COM BESTELLUNG 998877") == (Category.SHOPPING, CategorySource.RULE)

    def test_legal_form_in_counterparty_is_context(self) -> None:
        assert self.cat("Zara Oesterreich Clothing GmbH", "Bestellung") == (Category.SHOPPING, CategorySource.RULE)

    def test_marker_does_not_change_word_boundaries(self) -> None:
        assert self.cat("HOFERS BIOLADEN KG", "") == (Category.UNKNOWN, CategorySource.AUTO)

    def test_pos_inside_a_word_is_no_context(self) -> None:
        assert self.cat("Maria Hofer", "Position 3 Rueckzahlung") == (Category.UNKNOWN, CategorySource.AUTO)

    def test_marker_is_ignored_for_length_ranking(self) -> None:
        directory = (MerchantEntry("~hofer", G), MerchantEntry("hofer telekom", Category.HOUSING_UTILITIES))
        assert categorize("HOFER TELEKOM GMBH", "", -1000, directory) == (
            Category.HOUSING_UTILITIES, CategorySource.RULE)
