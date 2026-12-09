"""Fachregeln für Konten (architecture.md 7.1, 8.7).

STUB – wird von Agent A implementiert. Signatur ist Vertrag.
"""
from __future__ import annotations

MAX_ACCOUNT_NAME_LENGTH = 60


def validate_account_name(name: str) -> str:
    """Trimmt den Namen und prüft 1..60 Zeichen. Gibt den bereinigten Namen zurück.

    Ungültig -> InvalidAccountName mit deutscher Meldung.
    """
    raise NotImplementedError


def account_name_key(name: str) -> str:
    """Vergleichsschlüssel für die Eindeutigkeit (ohne Groß-/Kleinschreibung, getrimmt, casefold)."""
    raise NotImplementedError
