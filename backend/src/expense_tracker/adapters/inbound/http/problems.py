"""Zentrale Fehlerabbildung auf RFC-9457 Problem Details (architecture.md 8.8, ADR-028).

Der HTTP-Status ergibt sich aus dem stabilen `code`, nicht aus der Exception-Klasse – so funktionieren auch
`ImportFailed("VALIDATION_ERROR")` oder `ImportFailed("FILE_TOO_LARGE")` aus dem Parser.
RFC 9457: https://www.rfc-editor.org/rfc/rfc9457.html
FastAPI-Exception-Handler: https://fastapi.tiangolo.com/tutorial/handling-errors/#install-custom-exception-handlers
"""
from __future__ import annotations

import logging
from collections.abc import Sequence
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from expense_tracker.application.errors import ApplicationError, ImportFailed
from expense_tracker.domain.errors import DomainError

logger = logging.getLogger("expense_tracker.http")

PROBLEM_MEDIA_TYPE = "application/problem+json"

# code -> (HTTP-Status, Titel)
_CODES: dict[str, tuple[int, str]] = {
    "IMPORT_UNSUPPORTED_FILE_TYPE": (415, "Dateityp nicht unterstützt"),
    "FILE_TOO_LARGE": (413, "Datei zu groß"),
    "IMPORT_FILE_UNREADABLE": (422, "Import fehlgeschlagen"),
    "IMPORT_EMPTY_FILE": (422, "Import fehlgeschlagen"),
    "IMPORT_MISSING_COLUMNS": (422, "Import fehlgeschlagen"),
    "IMPORT_INVALID_ROWS": (422, "Import fehlgeschlagen"),
    "ACCOUNT_NOT_FOUND": (404, "Konto nicht gefunden"),
    "ACCOUNT_NAME_TAKEN": (409, "Kontoname bereits vergeben"),
    "IMPORT_CONFLICT": (409, "Import-Konflikt"),  # Ergänzung Review F (docs/agent-log/F-review.md)
    "TRANSACTION_NOT_FOUND": (404, "Transaktion nicht gefunden"),
    "CATEGORY_NOT_ASSIGNABLE": (422, "Kategorie nicht zuweisbar"),
    "VALIDATION_ERROR": (422, "Ungültige Eingabe"),
    "INTERNAL_ERROR": (500, "Interner Fehler"),
    # Ergänzungen außerhalb von 8.8 (siehe docs/agent-log/E-api.md):
    "HOST_NOT_ALLOWED": (400, "Host nicht erlaubt"),
    "NOT_FOUND": (404, "Nicht gefunden"),
    "METHOD_NOT_ALLOWED": (405, "Methode nicht erlaubt"),
}

INTERNAL_DETAIL = "Im Server ist ein unerwarteter Fehler aufgetreten. Bitte später erneut versuchen."


def status_for(code: str) -> int:
    return _CODES.get(code, _CODES["INTERNAL_ERROR"])[0]


def problem_body(code: str, detail: str, errors: Sequence[dict[str, Any]] | None = None) -> dict[str, Any]:
    status, title = _CODES.get(code, _CODES["INTERNAL_ERROR"])
    body: dict[str, Any] = {"type": "about:blank", "title": title, "status": status, "code": code, "detail": detail}
    if errors:
        body["errors"] = list(errors)
    return body


def problem_response(
    code: str, detail: str, errors: Sequence[dict[str, Any]] | None = None, headers: dict[str, str] | None = None
) -> JSONResponse:
    body = problem_body(code, detail, errors)
    return JSONResponse(body, status_code=body["status"], media_type=PROBLEM_MEDIA_TYPE, headers=headers)


# --- Handler ---


async def _application_error(_request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, ApplicationError)
    code = exc.code if exc.code in _CODES else "INTERNAL_ERROR"
    if code == "INTERNAL_ERROR":
        # Meldungen der Anwendung sind für Nutzer:innen formuliert, enthalten aber evtl. Betriebsdetails
        # (Schlüssel, Pfade). Nach außen daher nur die allgemeine Meldung.
        logger.error("Anwendungsfehler %s: %s", type(exc).__name__, exc.detail)
        return problem_response("INTERNAL_ERROR", INTERNAL_DETAIL)
    errors = None
    if isinstance(exc, ImportFailed) and exc.errors:
        errors = [{"row": e.row, "field": e.field, "message": e.message} for e in exc.errors]
    return problem_response(code, exc.detail, errors)


async def _domain_error(_request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, DomainError)
    code = exc.code if exc.code in _CODES else "VALIDATION_ERROR"
    return problem_response(code, exc.detail)


async def _validation_error(_request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, RequestValidationError)
    errors = [_translate(err) for err in exc.errors()]
    if len(errors) == 1:
        detail = f"Die Anfrage ist ungültig: {errors[0]['message']}"
    else:
        detail = f"Die Anfrage enthält {len(errors)} ungültige Angaben: " + " ".join(e["message"] for e in errors)
    return problem_response("VALIDATION_ERROR", detail, errors)


async def _http_error(_request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, StarletteHTTPException)
    if exc.status_code == 404:
        return problem_response("NOT_FOUND", "Die angeforderte Adresse gibt es nicht.")
    if exc.status_code == 405:
        return problem_response(
            "METHOD_NOT_ALLOWED", "Diese Methode ist für die Adresse nicht erlaubt.", headers=exc.headers
        )
    if exc.status_code == 400:
        return problem_response("VALIDATION_ERROR", "Die Anfrage konnte nicht gelesen werden.")
    logger.error("HTTP-Fehler %s: %s", exc.status_code, exc.detail)
    return problem_response("INTERNAL_ERROR", INTERNAL_DETAIL)


async def _unexpected(_request: Request, exc: Exception) -> JSONResponse:
    # Stacktrace nur ins Server-Log, nie in die Antwort (CLAUDE.md Regel 8).
    logger.exception("Unerwarteter Fehler", exc_info=exc)
    return problem_response("INTERNAL_ERROR", INTERNAL_DETAIL)


def install_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(ApplicationError, _application_error)
    app.add_exception_handler(DomainError, _domain_error)
    app.add_exception_handler(RequestValidationError, _validation_error)
    app.add_exception_handler(StarletteHTTPException, _http_error)
    app.add_exception_handler(Exception, _unexpected)


# --- Deutsche Meldungen für Validierungsfehler -------------------------------------------------------------
# Fehlertypen von Pydantic: https://docs.pydantic.dev/latest/errors/validation_errors/

_LOCATIONS = {"query": "Parameter", "path": "Pfadangabe", "body": "Feld", "header": "Kopfzeile", "cookie": "Cookie"}


def _field_name(loc: Sequence[Any]) -> str:
    parts = [str(p) for p in loc[1:] if not isinstance(p, int)] if len(loc) > 1 else [str(p) for p in loc]
    return ".".join(parts) or "Anfrage"


def _message(err: dict[str, Any]) -> str:
    kind = err.get("type", "")
    ctx = err.get("ctx") or {}
    raw = err.get("input")
    shown = f"„{str(raw)[:40]}“" if isinstance(raw, str | int | float) else "Der Wert"
    match kind:
        case "missing":
            return "fehlt."
        case "int_parsing" | "int_type" | "int_from_float":
            return f"{shown} ist keine ganze Zahl."
        case "greater_than_equal":
            return f"muss mindestens {ctx.get('ge')} sein."
        case "less_than_equal":
            return f"darf höchstens {ctx.get('le')} sein."
        case "greater_than":
            return f"muss größer als {ctx.get('gt')} sein."
        case "less_than":
            return f"muss kleiner als {ctx.get('lt')} sein."
        case "enum" | "literal_error":
            expected = str(ctx.get("expected", "")).replace("'", "")
            return f"{shown} ist kein erlaubter Wert. Erlaubt: {expected}."
        case "uuid_parsing" | "uuid_type":
            return f"{shown} ist keine gültige ID."
        case "date_parsing" | "date_from_datetime_parsing" | "date_type" | "date_from_datetime_inexact":
            return f"{shown} ist kein gültiges Datum (Format JJJJ-MM-TT)."
        case "string_type":
            return "muss ein Text sein."
        case "json_invalid":
            return "Der Inhalt ist kein gültiges JSON."
        case "model_attributes_type" | "dict_type":
            return "Es wird ein JSON-Objekt erwartet."
        case _:
            return "hat einen ungültigen Wert."


def _translate(err: dict[str, Any]) -> dict[str, Any]:
    loc = list(err.get("loc", ()))
    where = _LOCATIONS.get(str(loc[0]), "Angabe") if loc else "Angabe"
    name = _field_name(loc)
    text = _message(err)
    if err.get("type") in ("json_invalid", "model_attributes_type", "dict_type") and len(loc) <= 1:
        message = text
    else:
        message = f"{where} „{name}“: {text}"
    return {"row": None, "field": name, "message": message}
