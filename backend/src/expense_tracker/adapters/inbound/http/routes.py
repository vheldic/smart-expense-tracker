"""Endpunkte unter /api/v1 und GET /health (architecture.md 8.2–8.7)."""
from __future__ import annotations

from datetime import date
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, Query, Request, UploadFile
from fastapi import Path as PathParam
from fastapi.concurrency import run_in_threadpool

from expense_tracker.adapters.inbound.http.dependencies import ApiDependencies
from expense_tracker.adapters.inbound.http.middleware import too_large_detail
from expense_tracker.adapters.inbound.http.schemas import (
    AccountIn,
    AccountOut,
    CategoryOut,
    CategorySummaryOut,
    CategoryUpdateIn,
    HealthOut,
    ImportFormatOut,
    ImportResultOut,
    ProblemOut,
    TransactionOut,
    TransactionPageOut,
)
from expense_tracker.application.errors import ImportFailed, NotFound
from expense_tracker.domain.categories import Category
from expense_tracker.domain.errors import DomainError
from expense_tracker.domain.query import DEFAULT_LIMIT, MAX_LIMIT, SortKey, TransactionFilter

UPLOAD_CHUNK_BYTES = 64 * 1024


def deps(request: Request) -> ApiDependencies:
    return request.app.state.deps


Deps = Annotated[ApiDependencies, Depends(deps)]


def _problem(*statuses: int) -> dict[int | str, dict[str, object]]:
    return {
        s: {"model": ProblemOut, "content": {"application/problem+json": {}}, "description": "Problem Details"}
        for s in statuses
    }


health_router = APIRouter()
api = APIRouter(prefix="/api/v1")


@health_router.get("/health", response_model=HealthOut, tags=["system"])
def health(d: Deps) -> HealthOut:
    return HealthOut(status="ok", schema_version=d.schema_version)


# --- Referenzdaten ---


@api.get("/categories", response_model=list[CategoryOut], tags=["reference"])
def list_categories(d: Deps) -> list[CategoryOut]:
    return [CategoryOut.of(c) for c in d.list_categories.execute()]


@api.get("/import-formats", response_model=list[ImportFormatOut], tags=["reference"])
def list_import_formats(d: Deps) -> list[ImportFormatOut]:
    return [ImportFormatOut.of(f) for f in d.list_import_formats.execute()]


# --- Konten ---


@api.get("/accounts", response_model=list[AccountOut], tags=["accounts"])
def list_accounts(d: Deps) -> list[AccountOut]:
    return [AccountOut.of(a) for a in d.list_accounts.execute()]


@api.post(
    "/accounts", response_model=AccountOut, status_code=201, tags=["accounts"], responses=_problem(409, 422)
)
def create_account(body: AccountIn, d: Deps) -> AccountOut:
    return AccountOut.of(d.create_account.execute(body.name))


# --- Import ---


def _parse_id(raw: str, code: str, detail: str) -> UUID:
    try:
        return UUID(raw)
    except ValueError:
        raise NotFound(code, detail) from None


async def _read_limited(file: UploadFile, max_bytes: int) -> bytes:
    """Liest die Datei in Chunks und bricht ab, sobald das Limit überschritten ist."""
    chunks: list[bytes] = []
    total = 0
    while chunk := await file.read(UPLOAD_CHUNK_BYTES):
        total += len(chunk)
        if total > max_bytes:
            raise ImportFailed("FILE_TOO_LARGE", too_large_detail(max_bytes))
        chunks.append(chunk)
    return b"".join(chunks)


@api.post(
    "/imports",
    response_model=ImportResultOut,
    tags=["imports"],
    responses=_problem(404, 409, 413, 415, 422),
)
async def import_file(
    d: Deps,
    account_id: Annotated[str, Form(alias="accountId")],
    file: Annotated[UploadFile, File(description="CSV oder XLSX")],
    format_id: Annotated[str | None, Form(alias="formatId")] = None,
) -> ImportResultOut:
    account_uuid = _parse_id(account_id, "ACCOUNT_NOT_FOUND", "Das gewählte Konto wurde nicht gefunden.")
    content = await _read_limited(file, d.max_upload_bytes)
    result = await run_in_threadpool(
        d.import_transactions.execute, account_uuid, content, file.filename or "", format_id or None
    )
    return ImportResultOut.of(result)


# --- Transaktionen und Summen ---


def transaction_filter(
    categories: Annotated[list[Category] | None, Query(description="wiederholbar")] = None,
    account_ids: Annotated[list[UUID] | None, Query(alias="accountIds", description="wiederholbar")] = None,
    date_from: Annotated[date | None, Query(alias="dateFrom")] = None,
    date_to: Annotated[date | None, Query(alias="dateTo")] = None,
) -> TransactionFilter:
    if date_from is not None and date_to is not None and date_from > date_to:
        raise DomainError("Das Startdatum (dateFrom) liegt nach dem Enddatum (dateTo).")
    # Fehlender Parameter -> None (= alle); eine leere Menge würde nichts treffen (Hinweis Agent A).
    return TransactionFilter(
        categories=frozenset(categories) if categories else None,
        account_ids=frozenset(account_ids) if account_ids else None,
        date_from=date_from,
        date_to=date_to,
    )


Filter = Annotated[TransactionFilter, Depends(transaction_filter)]


@api.get("/transactions", response_model=TransactionPageOut, tags=["transactions"], responses=_problem(422))
def list_transactions(
    d: Deps,
    flt: Filter,
    sort: SortKey = SortKey.BOOKING_DATE_DESC,
    limit: Annotated[int, Query(ge=1, le=MAX_LIMIT)] = DEFAULT_LIMIT,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> TransactionPageOut:
    return TransactionPageOut.of(d.list_transactions.execute(flt, sort, limit, offset))


@api.patch(
    "/transactions/{id}",
    response_model=TransactionOut,
    tags=["transactions"],
    responses=_problem(404, 422),
)
def change_category(
    transaction_id: Annotated[str, PathParam(alias="id")], body: CategoryUpdateIn, d: Deps
) -> TransactionOut:
    tx_id = _parse_id(transaction_id, "TRANSACTION_NOT_FOUND", "Die Transaktion wurde nicht gefunden.")
    return TransactionOut.of(d.change_category.execute(tx_id, body.category))


@api.get(
    "/summary/categories", response_model=CategorySummaryOut, tags=["summary"], responses=_problem(422)
)
def summary_by_category(d: Deps, flt: Filter) -> CategorySummaryOut:
    return CategorySummaryOut.of(d.summarize_by_category.execute(flt))
