"""Fachregeln für Konten (architecture.md 7.1, 8.7)."""
from __future__ import annotations

import unicodedata

from expense_tracker.domain.errors import InvalidAccountName

MAX_ACCOUNT_NAME_LENGTH = 60


def validate_account_name(name: str) -> str:
    """Trimmt den Namen und prüft 1..60 Zeichen. Gibt den bereinigten Namen zurück.

    Ungültig -> InvalidAccountName mit deutscher Meldung.
    """
    cleaned = name.strip()
    if not cleaned:
        raise InvalidAccountName("Der Kontoname darf nicht leer sein.")
    if len(cleaned) > MAX_ACCOUNT_NAME_LENGTH:
        raise InvalidAccountName(
            f"Der Kontoname darf höchstens {MAX_ACCOUNT_NAME_LENGTH} Zeichen lang sein "
            f"(eingegeben: {len(cleaned)})."
        )
    # Kategorie "Cc" = Steuerzeichen, z. B. Zeilenumbruch oder Tabulator:
    # https://www.unicode.org/reports/tr44/#General_Category_Values
    if any(unicodedata.category(ch) == "Cc" for ch in cleaned):
        raise InvalidAccountName("Der Kontoname darf keine Steuerzeichen wie Zeilenumbrüche enthalten.")
    return cleaned


def account_name_key(name: str) -> str:
    """Vergleichsschlüssel für die Eindeutigkeit (ohne Groß-/Kleinschreibung, getrimmt, casefold)."""
    return unicodedata.normalize("NFKC", name).strip().casefold()
