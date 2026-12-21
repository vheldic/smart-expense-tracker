"""Was der HTTP-Adapter von außen braucht. `bootstrap` baut dieses Objekt und übergibt es an `create_app`.

Der Adapter darf `bootstrap` nicht importieren (Schichtenregel), daher steht der Behälter hier.
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from expense_tracker.application.use_cases import (
    ChangeCategory,
    CreateAccount,
    ImportTransactions,
    ListAccounts,
    ListCategories,
    ListImportFormats,
    ListTransactions,
    SummarizeByCategory,
)

DEFAULT_MAX_UPLOAD_BYTES = 10 * 1024 * 1024


@dataclass(frozen=True)
class ApiDependencies:
    create_account: CreateAccount
    list_accounts: ListAccounts
    import_transactions: ImportTransactions
    list_transactions: ListTransactions
    change_category: ChangeCategory
    summarize_by_category: SummarizeByCategory
    list_categories: ListCategories
    list_import_formats: ListImportFormats
    schema_version: str
    max_upload_bytes: int = DEFAULT_MAX_UPLOAD_BYTES
    frontend_dist: Path | None = None
    # Wird beim Herunterfahren aufgerufen (z. B. Datenbank schließen).
    on_shutdown: Callable[[], None] | None = field(default=None)
