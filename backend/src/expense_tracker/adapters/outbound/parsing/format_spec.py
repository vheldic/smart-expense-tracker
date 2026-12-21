"""Format-Mapping aus `formats/*.json` (ADR-008: neue Bankformate ohne Codeänderung).

Eine JSON-Datei beschreibt ein Bankformat: erlaubte Dateitypen, Kodierungen, Trennzeichen,
Datums- und Zahlenformat sowie die Spaltennamen (Aliase) für die logischen Felder.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from importlib import resources
from typing import Any

from expense_tracker.domain.entities import ImportFormat

# Logische Felder, die der Parser kennt. Die Reihenfolge bestimmt die Reihenfolge in Fehlermeldungen.
FIELD_BOOKING_DATE = "bookingDate"
FIELD_AMOUNT = "amount"
FIELD_COUNTERPARTY = "counterparty"
FIELD_DESCRIPTION = "description"
KNOWN_FIELDS = (FIELD_BOOKING_DATE, FIELD_AMOUNT, FIELD_COUNTERPARTY, FIELD_DESCRIPTION)


def normalize_header(name: str) -> str:
    """Spaltennamen vergleichbar machen: BOM weg, getrimmt, Leerraum zusammengefasst, casefold."""
    return " ".join(name.replace("﻿", "").split()).casefold()


@dataclass(frozen=True, slots=True)
class FormatSpec:
    id: str
    label: str
    file_types: tuple[str, ...]
    delimiters: tuple[str, ...]
    encodings: tuple[str, ...]
    date_formats: tuple[str, ...]
    decimal_separator: str
    thousands_separator: str
    columns: dict[str, tuple[str, ...]]  # logisches Feld -> Aliase (Originalschreibweise)
    required: tuple[str, ...]
    require_one_of: tuple[str, ...]
    currency_columns: tuple[str, ...]
    allowed_currencies: frozenset[str]

    def to_import_format(self) -> ImportFormat:
        return ImportFormat(id=self.id, label=self.label, file_types=self.file_types)

    def display_name(self, field: str) -> str:
        """Deutscher Anzeigename eines logischen Felds = erster Alias aus der Konfiguration."""
        return self.columns[field][0]


def _str_tuple(data: dict[str, Any], key: str) -> tuple[str, ...]:
    value = data.get(key, [])
    if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
        raise ValueError(f"Formatdatei: '{key}' muss eine Liste von Texten sein")
    return tuple(value)


def spec_from_dict(data: dict[str, Any]) -> FormatSpec:
    """Prüft eine Formatbeschreibung grob und baut daraus eine FormatSpec (Fehler = Programmierfehler)."""
    raw_columns = data["columns"]
    columns: dict[str, tuple[str, ...]] = {}
    for field in KNOWN_FIELDS:
        aliases = _str_tuple(raw_columns, field)
        if aliases:
            columns[field] = aliases
    required = _str_tuple(data, "requiredColumns")
    one_of = _str_tuple(data, "requireOneOf")
    for field in (*required, *one_of):
        if field not in columns:
            raise ValueError(f"Formatdatei {data.get('id')}: Pflichtfeld '{field}' ohne Spaltennamen")
    csv_cfg = data.get("csv", {})
    currency = data.get("currency") or {}
    return FormatSpec(
        id=str(data["id"]),
        label=str(data["label"]),
        file_types=tuple(t.lower() for t in _str_tuple(data, "fileTypes")),
        delimiters=_str_tuple(csv_cfg, "delimiters") or (";",),
        encodings=_str_tuple(csv_cfg, "encodings") or ("utf-8",),
        date_formats=_str_tuple(data, "dateFormats"),
        decimal_separator=str(data.get("decimalSeparator", ",")),
        thousands_separator=str(data.get("thousandsSeparator", ".")),
        columns=columns,
        required=required,
        require_one_of=one_of,
        currency_columns=_str_tuple(currency, "column"),
        allowed_currencies=frozenset(_str_tuple(currency, "allowed")),
    )


def load_bundled_specs() -> list[FormatSpec]:
    """Lädt alle `formats/*.json` aus dem Paket (importlib.resources), sortiert nach Dateiname."""
    folder = resources.files(__package__).joinpath("formats")
    entries = sorted(
        (entry for entry in folder.iterdir() if entry.name.endswith(".json")),
        key=lambda entry: entry.name,
    )
    return [spec_from_dict(json.loads(entry.read_text(encoding="utf-8"))) for entry in entries]
