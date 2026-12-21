"""Fehler der Anwendungsschicht mit stabilen Codes (architecture.md 8.8).

VERTRAG – nicht ändern ohne Abstimmung (siehe CLAUDE.md).
Der HTTP-Adapter bildet `code` auf den HTTP-Status ab; `detail` ist eine deutsche Meldung für Nutzer:innen.
"""
from __future__ import annotations

from dataclasses import dataclass


class ApplicationError(Exception):
    code: str = "INTERNAL_ERROR"

    def __init__(self, detail: str) -> None:
        super().__init__(detail)
        self.detail = detail


class NotFound(ApplicationError):
    """code: ACCOUNT_NOT_FOUND oder TRANSACTION_NOT_FOUND"""

    def __init__(self, code: str, detail: str) -> None:
        super().__init__(detail)
        self.code = code


class AccountNameTaken(ApplicationError):
    code = "ACCOUNT_NAME_TAKEN"


@dataclass(frozen=True, slots=True)
class RowError:
    row: int  # Zeilennummer in der Datei
    field: str  # "date" | "amount" | "text" | Spaltenname
    message: str  # deutsch, z. B. „„12,3x“ ist kein gültiger Betrag.“


class ImportFailed(ApplicationError):
    """Import abgelehnt, nichts gespeichert (ADR-029).

    code: IMPORT_UNSUPPORTED_FILE_TYPE | FILE_TOO_LARGE | IMPORT_FILE_UNREADABLE | IMPORT_EMPTY_FILE |
          IMPORT_MISSING_COLUMNS | IMPORT_INVALID_ROWS
    """

    def __init__(self, code: str, detail: str, errors: list[RowError] | None = None) -> None:
        super().__init__(detail)
        self.code = code
        self.errors: list[RowError] = errors or []


class ImportConflict(ApplicationError):
    """Ein gleichzeitiger Import hat dieselben Buchungen schon gespeichert; nichts wurde gespeichert.

    Ergänzung Review F (additiv, docs/agent-log/F-review.md): Prüfung auf vorhandene Fingerabdrücke und
    Speichern sind getrennte Schritte. Ein erneuter Versuch überspringt die Buchungen als Duplikate.
    """

    code = "IMPORT_CONFLICT"


class MissingKeyError(ApplicationError):
    """Kein Schlüssel konfiguriert – Start abbrechen (ADR-018)."""

    code = "INTERNAL_ERROR"


class DecryptionError(ApplicationError):
    """Falscher Schlüssel oder manipulierte Daten."""

    code = "INTERNAL_ERROR"

