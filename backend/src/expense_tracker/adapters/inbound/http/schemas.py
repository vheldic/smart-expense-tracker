"""Pydantic-Schemas der API in camelCase (architecture.md 8). Nur im HTTP-Adapter."""
from __future__ import annotations

from datetime import UTC, date, datetime
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, PlainSerializer
from pydantic.alias_generators import to_camel

from expense_tracker.application.use_cases import CategoryInfo, ImportResult
from expense_tracker.domain.categories import Category, CategoryKind, CategorySource
from expense_tracker.domain.entities import Account, ImportFormat, Transaction
from expense_tracker.domain.query import CategorySummary, Page


def _utc_z(value: datetime) -> str:
    """Zeitstempel in UTC mit „Z“, z. B. `2026-11-15T09:30:00Z` (architecture.md 8.1)."""
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


UtcDateTime = Annotated[datetime, PlainSerializer(_utc_z, return_type=str, when_used="json")]


class ApiModel(BaseModel):
    # alias_generator: https://docs.pydantic.dev/latest/api/config/#pydantic.config.ConfigDict.alias_generator
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, extra="ignore")


# --- Referenzdaten ---


class HealthOut(ApiModel):
    status: str = "ok"
    schema_version: str


class CategoryOut(ApiModel):
    id: Category
    label: str
    kind: CategoryKind
    assignable: bool

    @classmethod
    def of(cls, info: CategoryInfo) -> CategoryOut:
        return cls(id=info.id, label=info.label, kind=info.kind, assignable=info.assignable)


class ImportFormatOut(ApiModel):
    id: str
    label: str
    file_types: list[str]

    @classmethod
    def of(cls, fmt: ImportFormat) -> ImportFormatOut:
        return cls(id=fmt.id, label=fmt.label, file_types=list(fmt.file_types))


# --- Konten ---


class AccountIn(ApiModel):
    name: str = Field(examples=["Girokonto Erste Bank"])


class AccountOut(ApiModel):
    id: UUID
    name: str
    created_at: UtcDateTime

    @classmethod
    def of(cls, account: Account) -> AccountOut:
        return cls(id=account.id, name=account.name, created_at=account.created_at)


# --- Import ---


class ImportResultOut(ApiModel):
    received: int
    imported: int
    skipped_duplicates: int
    unknown: int

    @classmethod
    def of(cls, result: ImportResult) -> ImportResultOut:
        return cls(
            received=result.received,
            imported=result.imported,
            skipped_duplicates=result.skipped_duplicates,
            unknown=result.unknown,
        )


# --- Transaktionen ---


class TransactionOut(ApiModel):
    id: UUID
    account_id: UUID
    booking_date: date
    amount_cents: int
    counterparty: str | None
    description: str
    category: Category
    category_source: CategorySource
    imported_at: UtcDateTime
    updated_at: UtcDateTime

    @classmethod
    def of(cls, tx: Transaction) -> TransactionOut:
        return cls(
            id=tx.id,
            account_id=tx.account_id,
            booking_date=tx.booking_date,
            amount_cents=tx.amount_cents,
            counterparty=tx.counterparty,
            description=tx.description,
            category=tx.category,
            category_source=tx.category_source,
            imported_at=tx.imported_at,
            updated_at=tx.updated_at,
        )


class TransactionPageOut(ApiModel):
    items: list[TransactionOut]
    total: int

    @classmethod
    def of(cls, page: Page) -> TransactionPageOut:
        return cls(items=[TransactionOut.of(tx) for tx in page.items], total=page.total)


class CategoryUpdateIn(ApiModel):
    category: Category = Field(examples=["SHOPPING"])


# --- Summen ---


class CategoryTotalOut(ApiModel):
    category: Category
    total_cents: int
    transaction_count: int


class CategorySummaryOut(ApiModel):
    items: list[CategoryTotalOut]
    total_cents: int

    @classmethod
    def of(cls, summary: CategorySummary) -> CategorySummaryOut:
        return cls(
            items=[
                CategoryTotalOut(
                    category=i.category, total_cents=i.total_cents, transaction_count=i.transaction_count
                )
                for i in summary.items
            ],
            total_cents=summary.total_cents,
        )


# --- Fehler (nur für das OpenAPI-Dokument; erzeugt werden sie in problems.py) ---


class ProblemFieldErrorOut(ApiModel):
    row: int | None = None
    field: str | None = None
    message: str


class ProblemOut(ApiModel):
    """RFC 9457 Problem Details mit den Erweiterungen `code` und `errors`."""

    type: str = "about:blank"
    title: str
    status: int
    code: str
    detail: str
    errors: list[ProblemFieldErrorOut] | None = None
