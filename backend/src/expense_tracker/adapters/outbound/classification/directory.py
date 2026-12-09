"""Händlerverzeichnis aus `merchants.json` (ADR-015, ADR-020). Implementiert den Port `MerchantDirectory`.

Format: Liste von {"pattern": "...", "category": "<Ausgabenkategorie>"}.
Muster werden in der Domäne als ganze Wörter gesucht; `*` am Anfang/Ende hebt die Wortgrenze auf,
`~` am Anfang verlangt Händlerkontext (Name ist auch ein Personenname, siehe domain/categorization.py).
"""
from __future__ import annotations

import json
from collections.abc import Sequence
from importlib import resources
from importlib.resources.abc import Traversable
from pathlib import Path

from expense_tracker.domain.categories import EXPENSE_CATEGORIES, Category
from expense_tracker.domain.entities import MerchantEntry
from expense_tracker.domain.fingerprint import normalize_text

DEFAULT_RESOURCE = "merchants.json"


class InvalidMerchantDirectory(ValueError):
    """Das Händlerverzeichnis ist fehlerhaft (Programmier-/Konfigurationsfehler, kein Nutzerfehler)."""


class JsonMerchantDirectory:
    """Lädt das Verzeichnis beim ersten Zugriff und hält es danach im Speicher."""

    def __init__(self, source: Path | Traversable | None = None) -> None:
        # Paketdaten über importlib.resources:
        # https://docs.python.org/3/library/importlib.resources.html#importlib.resources.files
        self._source: Path | Traversable = source or resources.files(__package__).joinpath(DEFAULT_RESOURCE)
        self._entries: tuple[MerchantEntry, ...] | None = None

    def entries(self) -> Sequence[MerchantEntry]:
        if self._entries is None:
            self._entries = _parse(self._read())
        return self._entries

    def _read(self) -> object:
        try:
            return json.loads(self._source.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise InvalidMerchantDirectory(f"Händlerverzeichnis {self._source} nicht lesbar: {exc}") from exc


def _parse(data: object) -> tuple[MerchantEntry, ...]:
    if not isinstance(data, list):
        raise InvalidMerchantDirectory("Händlerverzeichnis muss eine Liste von Einträgen sein.")
    entries: list[MerchantEntry] = []
    seen: dict[str, int] = {}
    for index, item in enumerate(data):
        entry = _parse_entry(index, item)
        # `~` ändert nur die Trefferbedingung, nicht den Namen: „hofer“ und „~hofer“ sind doppelt.
        key = normalize_text(None, entry.pattern.removeprefix("~"))
        if key in seen:
            raise InvalidMerchantDirectory(
                f"Eintrag {index}: Muster „{key}“ ist doppelt (schon in Eintrag {seen[key]})."
            )
        seen[key] = index
        entries.append(entry)
    return tuple(entries)


def _parse_entry(index: int, item: object) -> MerchantEntry:
    if not isinstance(item, dict):
        raise InvalidMerchantDirectory(f"Eintrag {index}: Objekt mit pattern und category erwartet.")
    pattern = item.get("pattern")
    raw_category = item.get("category")
    if not isinstance(pattern, str) or not pattern.strip().removeprefix("~").strip().strip("*").strip():
        raise InvalidMerchantDirectory(f"Eintrag {index}: pattern fehlt oder ist leer.")
    try:
        category = Category(raw_category)
    except ValueError as exc:
        raise InvalidMerchantDirectory(f"Eintrag {index}: unbekannte Kategorie „{raw_category}“.") from exc
    if category not in EXPENSE_CATEGORIES:
        raise InvalidMerchantDirectory(
            f"Eintrag {index}: Kategorie „{category.value}“ ist keine Ausgabenkategorie."
        )
    return MerchantEntry(pattern=pattern.strip(), category=category)
