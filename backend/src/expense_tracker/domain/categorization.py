"""Automatische Kategorisierung mit Regeln und Händlerverzeichnis (ADR-015, ADR-022, ADR-030).

Signatur ist Vertrag.

Matching-Regeln (Entscheidungen von Agent A, siehe docs/agent-log/A-domaene.md):
- Text und Muster werden mit `fingerprint.normalize_text` normalisiert und zusätzlich für den Vergleich
  vereinheitlicht: ä/ö/ü -> ae/oe/ue (ß wird durch casefold schon zu ss), Apostrophe entfallen.
  So trifft „ÖBB“ auch „OEBB“ und „mcdonalds“ auch „McDonald's“.
- Ein Muster trifft nur als ganzes Wort: davor und danach darf kein Buchstabe/keine Ziffer stehen
  („spar“ trifft nicht „sparkasse“). Ein `*` am Anfang bzw. Ende eines Musters hebt die Wortgrenze
  auf dieser Seite auf („*apotheke“ trifft „marienapotheke“).
- Ein `~` vor dem Muster markiert einen Händlernamen, der auch ein Vor-/Familienname ist („~hofer“).
  Er trifft nur mit Händlerkontext (Review F, docs/agent-log/F-review.md): Partnername ist nur der Name,
  ggf. mit Filialnummer („THALIA“, „HOFER 0123“), Kartenzahlungs-Hinweis im Text („POS“, „K1“…„K9“,
  „Kartenzahlung“), Rechtsform im Text („GmbH“, „AG“, „KG“) oder ein Filialzusatz bzw. eine Shop-Domain
  direkt nach dem Namen („HOFER DANKT“, „HOFER FIL.“, „ZARA.COM“).
  So bleibt „HOFER DANKT 0123“ Groceries, eine Überweisung an „Maria Hofer“ aber nicht.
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
from dataclasses import dataclass
from functools import lru_cache

from expense_tracker.domain.categories import Category, CategorySource
from expense_tracker.domain.entities import MerchantEntry
from expense_tracker.domain.fingerprint import normalize_text

WILDCARD = "*"
NEEDS_CONTEXT = "~"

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

# Wortgrenze per Lookaround statt \b, damit auch Muster wie "disney+" oder "apple.com/bill"
# funktionieren, die mit einem Nicht-Wortzeichen enden:
# https://docs.python.org/3/library/re.html#regular-expression-syntax  ((?<!...) und (?!...))
_LEFT_BOUNDARY = r"(?<![^\W_])"
_RIGHT_BOUNDARY = r"(?![^\W_])"

# Händlerkontext für `~`-Muster (Vergleichsform, also klein und ohne Umlaute).
# Irgendwo im Text: Kartenzahlung (George: „POS …“, Kartennummer „K1“) oder eine Rechtsform.
_CONTEXT_ANYWHERE = re.compile(
    _LEFT_BOUNDARY + r"(?:pos|k[1-9]|kartenzahlung|gmbh|gesmbh|ag|kg)" + _RIGHT_BOUNDARY
)
# Direkt nach dem Namen: Filialzusatz („HOFER DANKT“, „HOFER FIL.“) oder Shop-Domain („ZARA.COM“).
_CONTEXT_AFTER = re.compile(r"(?:\s*(?:dankt|fil|filiale)|\.(?:com|at|de|eu))" + _RIGHT_BOUNDARY)
# Rest eines Partnernamens, der nur aus dem Händlernamen besteht: höchstens eine Filialnummer.
_COUNTERPARTY_REST = re.compile(r"[\s.,#-]*\d*")


@dataclass(frozen=True, slots=True)
class _CompiledPattern:
    regex: re.Pattern[str]
    length: int  # Länge des Musters ohne `~`/`*` in Vergleichsform – für „längstes Muster gewinnt“
    needs_context: bool


def _match_key(text: str) -> str:
    """Vergleichsform: normalisiert, Umlaute ausgeschrieben, ohne Apostrophe."""
    return normalize_text(None, text).translate(_UMLAUT_FOLD)


@lru_cache(maxsize=4096)
def _compile(pattern: str) -> _CompiledPattern | None:
    """Übersetzt ein Muster einmalig in Regex, Länge und Kontextpflicht. Leeres Muster -> None (trifft nie)."""
    needs_context = pattern.startswith(NEEDS_CONTEXT)
    body = pattern.removeprefix(NEEDS_CONTEXT).strip()
    left_open = body.startswith(WILDCARD)
    right_open = body.endswith(WILDCARD) and len(body) > 1
    core = _match_key(body.strip(WILDCARD))
    if not core:
        return None
    left = "" if left_open else _LEFT_BOUNDARY
    right = "" if right_open else _RIGHT_BOUNDARY
    return _CompiledPattern(re.compile(left + re.escape(core) + right), len(core), needs_context)


def _is_bare_name(regex: re.Pattern[str], counterparty: str) -> bool:
    """Partnername ist genau der Händlername (ggf. mit Filialnummer) – eine Person hätte Vor- und Nachnamen."""
    found = regex.match(counterparty)
    return found is not None and _COUNTERPARTY_REST.fullmatch(counterparty, found.end()) is not None


def _has_merchant_context(compiled: _CompiledPattern, text: str, match_end: int, counterparty: str) -> bool:
    return (
        _is_bare_name(compiled.regex, counterparty)
        or _CONTEXT_AFTER.match(text, match_end) is not None
        or _CONTEXT_ANYWHERE.search(text) is not None
    )


def _best_hit(
    text: str, counterparty: str, directory: Sequence[MerchantEntry], allow_income: bool
) -> MerchantEntry | None:
    best: tuple[int, int, str] | None = None
    best_entry: MerchantEntry | None = None
    for entry in directory:
        if entry.category is Category.INCOME and not allow_income:
            continue
        compiled = _compile(entry.pattern)
        if compiled is None:
            continue
        found = compiled.regex.search(text)
        if found is None:
            continue
        if compiled.needs_context and not _has_merchant_context(compiled, text, found.end(), counterparty):
            continue
        # Sortierschlüssel: längstes Muster, dann früheste Fundstelle, dann Muster alphabetisch.
        rank = (-compiled.length, found.start(), entry.pattern)
        if best is None or rank < best:
            best, best_entry = rank, entry
    return best_entry


def _has_income_keyword(text: str) -> bool:
    return any(
        compiled.regex.search(text) for keyword in INCOME_KEYWORDS if (compiled := _compile(keyword)) is not None
    )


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
    hit = _best_hit(text, _match_key(counterparty or ""), directory, allow_income=is_inflow)
    if hit is not None:
        return hit.category, CategorySource.RULE
    if is_inflow:
        return Category.INCOME, CategorySource.AUTO
    return Category.UNKNOWN, CategorySource.AUTO
