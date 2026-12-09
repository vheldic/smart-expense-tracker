"""Automatische Kategorisierung mit Regeln und Händlerverzeichnis (ADR-015, ADR-022, ADR-030).

Signatur ist Vertrag.

Matching-Regeln (Entscheidungen von Agent A, siehe docs/agent-log/A-domaene.md):
- Text und Muster werden mit `fingerprint.normalize_text` normalisiert und zusätzlich für den Vergleich
  vereinheitlicht: ä/ö/ü -> ae/oe/ue (ß wird durch casefold schon zu ss), Apostrophe entfallen.
  So trifft „ÖBB“ auch „OEBB“ und „mcdonalds“ auch „McDonald's“.
- Ein Muster trifft nur als ganzes Wort: davor und danach darf kein Buchstabe/keine Ziffer stehen
  („spar“ trifft nicht „sparkasse“). Ein `*` am Anfang bzw. Ende eines Musters hebt die Wortgrenze
  auf dieser Seite auf („*apotheke“ trifft „marienapotheke“).
- Mehrere Treffer: das längste Muster gewinnt; Gleichstand -> früheste Fundstelle, dann Musterzeichenfolge.
- Positiver Betrag mit Gehalts-Stichwort (Gehalt, Lohn, Pension, ...) -> INCOME, auch wenn der
  Auftraggeber im Händlerverzeichnis steht (z. B. Gehalt von SPAR als Arbeitgeber).
- Positiver Betrag mit Verzeichnistreffer -> Kategorie des Händlers (Erstattung/Retoure mindert die Ausgaben
  dieser Kategorie statt als Einkommen zu zählen).
- INCOME-Einträge im Verzeichnis werden bei Beträgen <= 0 ignoriert.
"""
from __future__ import annotations

import re
from collections.abc import Sequence
from functools import lru_cache

from expense_tracker.domain.categories import Category, CategorySource
from expense_tracker.domain.entities import MerchantEntry
from expense_tracker.domain.fingerprint import normalize_text

WILDCARD = "*"

# Stichwörter, die einen Eingang eindeutig als Einkommen ausweisen (nur bei Betrag > 0 ausgewertet).
INCOME_KEYWORDS: tuple[str, ...] = (
    "gehalt",
    "lohn",
    "pension",
    "bezug",
    "bezuege",
    "familienbeihilfe",
    "arbeitslosengeld",
    "kinderbetreuungsgeld",
)

_UMLAUT_FOLD = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "'": "", "’": "", "`": ""})


def _match_key(text: str) -> str:
    """Vergleichsform: normalisiert, Umlaute ausgeschrieben, ohne Apostrophe."""
    return normalize_text(None, text).translate(_UMLAUT_FOLD)


@lru_cache(maxsize=4096)
def _compile(pattern: str) -> re.Pattern[str] | None:
    """Regex für ein Muster mit Wortgrenzen. Leeres Muster -> None (trifft nie)."""
    left_open = pattern.startswith(WILDCARD)
    right_open = pattern.endswith(WILDCARD) and len(pattern) > 1
    core = _match_key(pattern.strip(WILDCARD))
    if not core:
        return None
    # Wortgrenze per Lookaround statt \b, damit auch Muster wie "disney+" oder "apple.com/bill"
    # funktionieren, die mit einem Nicht-Wortzeichen enden:
    # https://docs.python.org/3/library/re.html#regular-expression-syntax  ((?<!...) und (?!...))
    left = "" if left_open else r"(?<![^\W_])"
    right = "" if right_open else r"(?![^\W_])"
    return re.compile(left + re.escape(core) + right)


def _pattern_length(entry: MerchantEntry) -> int:
    return len(_match_key(entry.pattern.strip(WILDCARD)))


def _best_hit(text: str, directory: Sequence[MerchantEntry], allow_income: bool) -> MerchantEntry | None:
    best: tuple[int, int, str] | None = None
    best_entry: MerchantEntry | None = None
    for entry in directory:
        if entry.category is Category.INCOME and not allow_income:
            continue
        regex = _compile(entry.pattern)
        if regex is None:
            continue
        found = regex.search(text)
        if found is None:
            continue
        # Sortierschlüssel: längstes Muster, dann früheste Fundstelle, dann Muster alphabetisch.
        rank = (-_pattern_length(entry), found.start(), entry.pattern)
        if best is None or rank < best:
            best, best_entry = rank, entry
    return best_entry


def _has_income_keyword(text: str) -> bool:
    return any(regex.search(text) for keyword in INCOME_KEYWORDS if (regex := _compile(keyword)) is not None)


def categorize(
    counterparty: str | None,
    description: str,
    amount_cents: int,
    directory: Sequence[MerchantEntry],
) -> tuple[Category, CategorySource]:
    """Bestimmt Kategorie und Herkunft einer neuen Transaktion.

    - Treffer im Händlerverzeichnis -> (Kategorie des Eintrags, RULE)
    - kein Treffer, Betrag > 0 -> (INCOME, AUTO)
    - sonst -> (UNKNOWN, AUTO)
    INCOME wird nie über das Verzeichnis für Ausgaben (Betrag < 0) vergeben.
    """
    text = _match_key(normalize_text(counterparty, description))
    is_inflow = amount_cents > 0
    if is_inflow and _has_income_keyword(text):
        return Category.INCOME, CategorySource.AUTO
    hit = _best_hit(text, directory, allow_income=is_inflow)
    if hit is not None:
        return hit.category, CategorySource.RULE
    if is_inflow:
        return Category.INCOME, CategorySource.AUTO
    return Category.UNKNOWN, CategorySource.AUTO
