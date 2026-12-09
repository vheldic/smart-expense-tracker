"""Entitäten und Wertobjekte der Domäne (ADR-026, architecture.md 7.1).

VERTRAG – nicht ändern ohne Abstimmung (siehe CLAUDE.md).
Reines Python: keine Frameworks, keine Datenbank.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from uuid import UUID

from expense_tracker.domain.categories import Category, CategorySource


@dataclass(frozen=True, slots=True)
class Account:
    id: UUID
    name: str  # 1–60 Zeichen, eindeutig ohne Beachtung der Groß-/Kleinschreibung
    created_at: datetime  # UTC


@dataclass(frozen=True, slots=True)
class Transaction:
    id: UUID
    account_id: UUID
    booking_date: date
    amount_cents: int  # negativ = Ausgabe, positiv = Eingang, immer EUR
    counterparty: str | None
    description: str
    category: Category
    category_source: CategorySource
    imported_at: datetime  # UTC
    updated_at: datetime  # UTC


@dataclass(frozen=True, slots=True)
class ParsedRow:
    """Eine gültige Zeile aus einer Importdatei, unabhängig vom Bankformat."""

    row_number: int  # Zeilennummer in der Datei (1 = Kopfzeile, Daten ab 2)
    booking_date: date
    amount_cents: int
    counterparty: str | None
    description: str


@dataclass(frozen=True, slots=True)
class MerchantEntry:
    """Eintrag im Händlerverzeichnis (ADR-015).

    `pattern` wird gegen den normalisierten Text (siehe fingerprint.normalize_text) gesucht.
    """

    pattern: str
    category: Category


@dataclass(frozen=True, slots=True)
class ImportFormat:
    id: str
    label: str
    file_types: tuple[str, ...]  # z. B. ("csv", "xlsx")
