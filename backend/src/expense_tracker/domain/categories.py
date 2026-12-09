"""Kategorien und Herkunft einer Kategorie (ADR-007, ADR-022, ADR-030, architecture.md 7.2).

VERTRAG – nicht ändern ohne Abstimmung (siehe CLAUDE.md).
"""
from __future__ import annotations

from enum import Enum


class Category(str, Enum):
    GROCERIES = "GROCERIES"
    RESTAURANTS_CAFES = "RESTAURANTS_CAFES"
    TRANSPORT = "TRANSPORT"
    HOUSING_UTILITIES = "HOUSING_UTILITIES"
    INSURANCE = "INSURANCE"
    SHOPPING = "SHOPPING"
    ENTERTAINMENT_LEISURE = "ENTERTAINMENT_LEISURE"
    HEALTH_PHARMACY = "HEALTH_PHARMACY"
    SUBSCRIPTIONS_DIGITAL = "SUBSCRIPTIONS_DIGITAL"
    CASH_FINANCIAL = "CASH_FINANCIAL"
    INCOME = "INCOME"
    UNKNOWN = "UNKNOWN"


class CategoryKind(str, Enum):
    EXPENSE = "expense"
    INCOME = "income"
    UNKNOWN = "unknown"


class CategorySource(str, Enum):
    """auto = übrige automatische Ergebnisse, rule = Treffer im Händlerverzeichnis, manual = Nutzer."""

    AUTO = "auto"
    RULE = "rule"
    MANUAL = "manual"


CATEGORY_LABELS: dict[Category, str] = {
    Category.GROCERIES: "Groceries",
    Category.RESTAURANTS_CAFES: "Restaurants & Cafés",
    Category.TRANSPORT: "Transport",
    Category.HOUSING_UTILITIES: "Housing & Utilities",
    Category.INSURANCE: "Insurance",
    Category.SHOPPING: "Shopping",
    Category.ENTERTAINMENT_LEISURE: "Entertainment & Leisure",
    Category.HEALTH_PHARMACY: "Health & Pharmacy",
    Category.SUBSCRIPTIONS_DIGITAL: "Subscriptions & Digital Services",
    Category.CASH_FINANCIAL: "Cash & Financial Services",
    Category.INCOME: "Income",
    Category.UNKNOWN: "UNKNOWN",
}

EXPENSE_CATEGORIES: tuple[Category, ...] = tuple(
    c for c in Category if c not in (Category.INCOME, Category.UNKNOWN)
)


def kind_of(category: Category) -> CategoryKind:
    if category is Category.INCOME:
        return CategoryKind.INCOME
    if category is Category.UNKNOWN:
        return CategoryKind.UNKNOWN
    return CategoryKind.EXPENSE


def is_assignable(category: Category) -> bool:
    """Manuell zuweisbar sind nur die 10 Ausgabenkategorien (architecture.md 7.3)."""
    return category in EXPENSE_CATEGORIES
