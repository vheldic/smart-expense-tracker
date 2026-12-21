"""`MappedFileParser`: setzt den Port `FileParser` um (ADR-008, ADR-019, ADR-029, architecture.md 6.1, 8.3, 8.8).

Ablauf: Dateityp prüfen -> Datensätze lesen -> Kopfzeile über Spaltennamen zuordnen -> jede Zeile prüfen.
Ungültige Zeilen werden nicht übersprungen, sondern ALLE gesammelt und gemeinsam gemeldet (alles oder nichts).

Formatquelle George (Erste Bank/Sparkassen):
https://github.com/firefly-iii/import-configurations/tree/main/at/erstebank
"""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from expense_tracker.adapters.outbound.parsing.format_spec import (
    FIELD_AMOUNT,
    FIELD_BOOKING_DATE,
    FIELD_COUNTERPARTY,
    FIELD_DESCRIPTION,
    FormatSpec,
    load_bundled_specs,
    normalize_header,
)
from expense_tracker.adapters.outbound.parsing.readers import (
    MAX_XLSX_UNCOMPRESSED_BYTES,
    Record,
    TooManyRows,
    UncompressedTooLarge,
    UnreadableFile,
    UnsupportedFileType,
    choose_delimiter,
    decode_text,
    detect_file_type,
    read_csv_records,
    read_xlsx_records,
)
from expense_tracker.adapters.outbound.parsing.values import cell_text, parse_amount_cents, parse_date
from expense_tracker.application.errors import ImportFailed, RowError
from expense_tracker.domain.entities import ImportFormat, ParsedRow

# Obergrenze für Datenzeilen pro Datei. Ein Monatsauszug hat ~50–500 Buchungen, NFR1 verlangt 1000;
# 100 000 lässt viel Reserve (mehrere Jahre), schützt aber vor Speicher-/Zeitfresser-Dateien,
# die zwar unter dem Größenlimit der API liegen, aber extrem viele (fast leere) Zeilen haben.
MAX_DATA_ROWS = 100_000
# Höchstlänge für Partnername und Buchungstext (Phase 4, Review R3). SEPA erlaubt 70 bzw. 140 Zeichen; George fügt
# mehrere Felder zusammen, bleibt aber weit darunter. Ohne Grenze landete Text beliebiger Länge verschlüsselt in der
# Datenbank und bei jedem Abruf im Browser (CSV war nur indirekt über csv.field_size_limit begrenzt).
MAX_TEXT_LENGTH = 1000


@dataclass(frozen=True, slots=True)
class _ColumnMap:
    fields: dict[str, int]  # logisches Feld -> Spaltenindex
    currency_index: int | None
    currency_header: str


class MappedFileParser:
    """Liest CSV/XLSX nach einem Format-Mapping aus `formats/*.json`."""

    def __init__(
        self,
        specs: Sequence[FormatSpec] | None = None,
        max_data_rows: int = MAX_DATA_ROWS,
        max_xlsx_uncompressed_bytes: int = MAX_XLSX_UNCOMPRESSED_BYTES,
    ) -> None:
        self._specs = list(specs) if specs is not None else load_bundled_specs()
        ids = [spec.id for spec in self._specs]
        if not ids or len(ids) != len(set(ids)):
            raise ValueError("Formatdateien fehlen oder haben doppelte ids")
        self._max_data_rows = max_data_rows
        self._max_xlsx_uncompressed_bytes = max_xlsx_uncompressed_bytes

    def formats(self) -> list[ImportFormat]:
        return [spec.to_import_format() for spec in self._specs]

    def parse(self, content: bytes, filename: str, format_id: str | None = None) -> list[ParsedRow]:
        candidates = self._candidates(format_id)
        try:
            file_type = detect_file_type(content, filename)
        except UnsupportedFileType as exc:
            raise ImportFailed("IMPORT_UNSUPPORTED_FILE_TYPE", str(exc)) from None
        except UnreadableFile as exc:
            raise ImportFailed("IMPORT_FILE_UNREADABLE", str(exc)) from None
        if not content.strip(b" \t\r\n\x00\xef\xbb\xbf\xff\xfe"):
            raise ImportFailed("IMPORT_EMPTY_FILE", "Die Datei ist leer. Es wurden keine Daten übernommen.")

        candidates = [spec for spec in candidates if file_type in spec.file_types] or candidates
        first_error: ImportFailed | None = None
        for spec in candidates:
            try:
                return self._parse_with(spec, content, file_type)
            except ImportFailed as exc:
                # Ohne format_id: das nächste Format probieren, wenn die Spalten nicht passen.
                if exc.code != "IMPORT_MISSING_COLUMNS" or len(candidates) == 1:
                    raise
                first_error = first_error or exc
        assert first_error is not None
        raise first_error

    # ------------------------------------------------------------------ intern

    def _candidates(self, format_id: str | None) -> list[FormatSpec]:
        if format_id is None:
            return self._specs
        for spec in self._specs:
            if spec.id == format_id:
                return [spec]
        known = ", ".join(spec.id for spec in self._specs)
        # VALIDATION_ERROR (422, „ungültige Parameter“): formatId ist ein Request-Parameter; die IMPORT_*-Codes
        # beschreiben Probleme mit dem Dateiinhalt und würden Nutzer:innen auf die falsche Fährte führen.
        raise ImportFailed("VALIDATION_ERROR", f"Unbekanntes Importformat „{format_id}“. Verfügbar: {known}.")

    def _parse_with(self, spec: FormatSpec, content: bytes, file_type: str) -> list[ParsedRow]:
        if file_type not in spec.file_types:
            raise ImportFailed(
                "IMPORT_UNSUPPORTED_FILE_TYPE",
                f"Das Format „{spec.label}“ unterstützt keine {file_type.upper()}-Dateien.",
            )
        max_records = self._max_data_rows * 2 + 1  # Leerzeilen zählen nicht, aber begrenzen auch sie grob
        try:
            if file_type == "xlsx":
                records = read_xlsx_records(content, max_records, self._max_xlsx_uncompressed_bytes)
            else:
                text = decode_text(content, spec.encodings)
                delimiter = choose_delimiter(text, spec.delimiters, lambda h: not _missing_columns(spec, h))
                records = read_csv_records(text, delimiter, max_records)
        except UnreadableFile as exc:
            raise ImportFailed("IMPORT_FILE_UNREADABLE", str(exc)) from None
        except TooManyRows:
            raise self._too_many_rows() from None
        except UncompressedTooLarge as exc:
            raise ImportFailed("FILE_TOO_LARGE", str(exc)) from None
        return self._rows_from_records(spec, records)

    def _too_many_rows(self) -> ImportFailed:
        limit = f"{self._max_data_rows:,}".replace(",", ".")
        return ImportFailed(
            "FILE_TOO_LARGE",
            f"Die Datei enthält mehr als {limit} Zeilen. Bitte in kleinere Zeiträume aufteilen.",
        )

    def _rows_from_records(self, spec: FormatSpec, records: list[Record]) -> list[ParsedRow]:
        header_index = next((i for i, record in enumerate(records) if not _is_empty(record)), None)
        if header_index is None:
            raise ImportFailed("IMPORT_EMPTY_FILE", "Die Datei ist leer. Es wurden keine Daten übernommen.")
        header = records[header_index]
        missing = _missing_columns(spec, header)
        if missing:
            raise ImportFailed("IMPORT_MISSING_COLUMNS", _missing_detail(missing))
        columns = _map_columns(spec, header)

        rows: list[ParsedRow] = []
        errors: list[RowError] = []
        data_rows = 0
        for index in range(header_index + 1, len(records)):
            record = records[index]
            if _is_empty(record):
                continue
            data_rows += 1
            if data_rows > self._max_data_rows:
                raise self._too_many_rows()
            row_errors, parsed = _parse_record(spec, columns, record, row_number=index + 1)
            if row_errors:
                errors.extend(row_errors)
            elif parsed is not None:
                rows.append(parsed)

        if data_rows == 0:
            raise ImportFailed(
                "IMPORT_EMPTY_FILE",
                "Die Datei enthält keine Buchungen (nur die Kopfzeile). Es wurden keine Daten übernommen.",
            )
        if errors:
            bad_rows = len({error.row for error in errors})
            noun = "fehlerhafte Zeile" if bad_rows == 1 else "fehlerhafte Zeilen"
            raise ImportFailed(
                "IMPORT_INVALID_ROWS",
                f"Die Datei enthält {bad_rows} {noun}. Es wurden keine Daten übernommen.",
                errors=errors,
            )
        return rows


# ---------------------------------------------------------------------- reine Hilfsfunktionen

def _is_empty(record: Record) -> bool:
    return all(cell_text(value) == "" for value in record)


def _find_column(header: Record, aliases: Sequence[str]) -> int | None:
    normalized = [normalize_header(value) if isinstance(value, str) else "" for value in header]
    for alias in aliases:
        wanted = normalize_header(alias)
        if wanted in normalized:
            return normalized.index(wanted)
    return None


def _missing_columns(spec: FormatSpec, header: Record) -> list[str]:
    """Deutsche Anzeigenamen der fehlenden Pflichtspalten (leer = alles da)."""
    missing = [spec.display_name(f) for f in spec.required if _find_column(header, spec.columns[f]) is None]
    if spec.require_one_of and all(_find_column(header, spec.columns[f]) is None for f in spec.require_one_of):
        missing.append(" oder ".join(spec.display_name(f) for f in spec.require_one_of))
    return missing


def _missing_detail(missing: list[str]) -> str:
    quoted = ", ".join(f"„{name}“" for name in missing)
    if len(missing) == 1:
        head = f"In der Datei fehlt die Pflichtspalte {quoted}."
    else:
        head = f"In der Datei fehlen die Pflichtspalten {quoted}."
    return f"{head} Bitte beim Export in George diese Spalten auswählen. Es wurden keine Daten übernommen."


def _map_columns(spec: FormatSpec, header: Record) -> _ColumnMap:
    fields: dict[str, int] = {}
    for field, aliases in spec.columns.items():
        index = _find_column(header, aliases)
        if index is not None:
            fields[field] = index
    currency_index = _find_column(header, spec.currency_columns) if spec.currency_columns else None
    currency_header = cell_text(header[currency_index]) if currency_index is not None else ""
    return _ColumnMap(fields=fields, currency_index=currency_index, currency_header=currency_header)


def _text_length_errors(row_number: int, counterparty: str | None, description: str) -> list[RowError]:
    """Zeilenfehler für Partnername/Buchungstext über MAX_TEXT_LENGTH (Phase 4, Review R3)."""
    errors: list[RowError] = []
    for field, text in ((FIELD_COUNTERPARTY, counterparty or ""), (FIELD_DESCRIPTION, description)):
        if len(text) > MAX_TEXT_LENGTH:
            shown, allowed = f"{len(text):,}".replace(",", "."), f"{MAX_TEXT_LENGTH:,}".replace(",", ".")
            errors.append(RowError(row_number, field,
                                   f"Der Text ist zu lang ({shown} Zeichen, erlaubt sind höchstens {allowed})."))
    return errors


def _cell(record: Record, index: int | None) -> object:
    if index is None or index >= len(record):
        return None
    return record[index]


def _parse_record(
    spec: FormatSpec, columns: _ColumnMap, record: Record, row_number: int
) -> tuple[list[RowError], ParsedRow | None]:
    errors: list[RowError] = []
    booking_date = None
    amount_cents = None
    try:
        booking_date = parse_date(_cell(record, columns.fields.get(FIELD_BOOKING_DATE)), spec.date_formats)
    except ValueError as exc:
        errors.append(RowError(row_number, "date", str(exc)))
    try:
        amount_cents = parse_amount_cents(
            _cell(record, columns.fields.get(FIELD_AMOUNT)), spec.decimal_separator, spec.thousands_separator
        )
    except ValueError as exc:
        errors.append(RowError(row_number, "amount", str(exc)))

    counterparty = cell_text(_cell(record, columns.fields.get(FIELD_COUNTERPARTY))) or None
    description = cell_text(_cell(record, columns.fields.get(FIELD_DESCRIPTION)))
    errors.extend(_text_length_errors(row_number, counterparty, description))
    if counterparty is None and not description:
        labels = " noch ".join(spec.display_name(f) for f in spec.require_one_of) or "Text"
        errors.append(RowError(row_number, "text", f"Weder {labels} ist ausgefüllt."))

    if columns.currency_index is not None:
        currency = cell_text(_cell(record, columns.currency_index))
        if currency and currency.upper() not in spec.allowed_currencies:
            allowed = ", ".join(sorted(spec.allowed_currencies))
            errors.append(
                RowError(row_number, columns.currency_header,
                         f"Die Währung „{currency}“ wird nicht unterstützt (nur {allowed}).")
            )

    if errors or booking_date is None or amount_cents is None:
        return errors, None
    return [], ParsedRow(
        row_number=row_number,
        booking_date=booking_date,
        amount_cents=amount_cents,
        counterparty=counterparty,
        description=description,
    )
