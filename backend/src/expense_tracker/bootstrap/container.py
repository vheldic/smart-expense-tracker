"""Verdrahtung: Adapter erzeugen und an die Use Cases übergeben (ADR-031, architecture.md 9)."""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from expense_tracker.adapters.inbound.http import ApiDependencies
from expense_tracker.adapters.outbound.classification import JsonMerchantDirectory
from expense_tracker.adapters.outbound.crypto import AesGcmCipher, EnvKeyProvider
from expense_tracker.adapters.outbound.parsing import MappedFileParser
from expense_tracker.adapters.outbound.persistence import SqliteRepository
from expense_tracker.adapters.outbound.persistence.sqlite_repository import SCHEMA_VERSION
from expense_tracker.adapters.outbound.system import SystemClock, Uuid4Generator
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
from expense_tracker.bootstrap.config import Settings


@dataclass(frozen=True)
class Container:
    repository: SqliteRepository
    api: ApiDependencies

    def close(self) -> None:
        self.repository.close()


def build_container(settings: Settings, environ: Mapping[str, str]) -> Container:
    """Baut alle Adapter. Wirft MissingKeyError (kein/ungültiger Schlüssel) oder DecryptionError
    (Schlüssel passt nicht zur Datenbank) – der Aufrufer bricht den Start dann ab (ADR-018)."""
    cipher = AesGcmCipher(EnvKeyProvider(environ=environ))
    repository = SqliteRepository(settings.db_path, cipher)
    try:
        merchants = JsonMerchantDirectory()
        merchants.entries()  # Verzeichnis beim Start laden und prüfen, nicht erst beim ersten Import
        parser = MappedFileParser()
    except Exception:
        repository.close()
        raise
    clock = SystemClock()
    ids = Uuid4Generator()
    api = ApiDependencies(
        create_account=CreateAccount(repository, clock, ids),
        list_accounts=ListAccounts(repository),
        import_transactions=ImportTransactions(repository, parser, cipher, merchants, clock, ids),
        list_transactions=ListTransactions(repository),
        change_category=ChangeCategory(repository, clock),
        summarize_by_category=SummarizeByCategory(repository),
        list_categories=ListCategories(),
        list_import_formats=ListImportFormats(parser),
        schema_version=SCHEMA_VERSION,
        max_upload_bytes=settings.max_upload_bytes,
        frontend_dist=settings.frontend_dist,
        on_shutdown=repository.close,
    )
    return Container(repository=repository, api=api)
