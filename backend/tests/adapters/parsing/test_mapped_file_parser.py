"""MappedFileParser: Beispieldateien, Kodierungen, Spaltenzuordnung, Fehlerfälle (US-01, ADR-029, NFR1)."""
from __future__ import annotations

import io
import time
from datetime import date, datetime
from pathlib import Path

import openpyxl
import pytest

from expense_tracker.adapters.outbound.parsing import MappedFileParser
from expense_tracker.application.errors import ImportFailed
from expense_tracker.application.ports import FileParser
from expense_tracker.domain.entities import ImportFormat, ParsedRow

SAMPLES = Path(__file__).resolve().parents[4] / "samples"
HEADER = "Buchungsdatum;Valutadatum;Betrag;Partnername;Partner IBAN;Buchungstext;Währung"


@pytest.fixture(scope="module")
def parser() -> MappedFileParser:
    return MappedFileParser()


def george_csv(*lines: str, header: str = HEADER) -> bytes:
    """Wie George: UTF-16LE mit BOM, CRLF."""
    return b"\xff\xfe" + "\r\n".join([header, *lines, ""]).encode("utf-16-le")


def parse_error(parser: MappedFileParser, content: bytes, filename: str = "umsaetze.csv") -> ImportFailed:
    with pytest.raises(ImportFailed) as exc:
        parser.parse(content, filename)
    return exc.value


def xlsx_bytes(rows: list[list[object]], start_row: int = 1) -> bytes:
    workbook = openpyxl.Workbook()
    sheet = workbook.active
    for offset, row in enumerate(rows):
        for col, value in enumerate(row, start=1):
            sheet.cell(row=start_row + offset, column=col, value=value)
    buffer = io.BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


# ------------------------------------------------------------------ Port und Formate

def test_implements_port_and_lists_george_format(parser: MappedFileParser) -> None:
    port: FileParser = parser
    assert port.formats() == [
        ImportFormat(id="george-at", label="George (Erste Bank & Sparkassen, Österreich)", file_types=("csv", "xlsx"))
    ]


def test_explicit_format_id(parser: MappedFileParser) -> None:
    rows = parser.parse(george_csv("01.10.2026;01.10.2026;-1,00;BILLA;;x;EUR"), "a.csv", "george-at")
    assert len(rows) == 1


def test_unknown_format_id(parser: MappedFileParser) -> None:
    with pytest.raises(ImportFailed) as exc:
        parser.parse(george_csv("01.10.2026;01.10.2026;-1,00;BILLA;;x;EUR"), "a.csv", "raiffeisen")
    assert exc.value.code == "VALIDATION_ERROR"
    assert "raiffeisen" in exc.value.detail and "george-at" in exc.value.detail


# ------------------------------------------------------------------ Beispieldateien

def test_sample_girokonto_october(parser: MappedFileParser) -> None:
    content = (SAMPLES / "george-girokonto-2026-10.csv").read_bytes()
    assert content.startswith(b"\xff\xfe")  # wirklich UTF-16LE mit BOM wie George
    rows = parser.parse(content, "george-girokonto-2026-10.csv")
    assert len(rows) == 60
    assert all(r.booking_date.year == 2026 and r.booking_date.month == 10 for r in rows)
    assert [r.row_number for r in rows] == list(range(2, 62))
    rent = next(r for r in rows if r.description == "Miete 10/2026 Top 7")
    assert rent == ParsedRow(rent.row_number, date(2026, 10, 1), -48000, "Hausverwaltung Lederergasse GmbH",
                             "Miete 10/2026 Top 7")
    salary = next(r for r in rows if r.counterparty == "Café Weidinger KG")
    assert (salary.booking_date, salary.amount_cents) == (date(2026, 10, 28), 68540)
    atm = [r for r in rows if r.description.startswith("Auszahlung Bankomat")]
    assert len(atm) == 2 and all(r.counterparty is None for r in atm)
    refund = next(r for r in rows if r.counterparty == "MediaMarkt Wien Mitte")
    assert refund.amount_cents == 4999
    # zwei identische Buchungen am selben Tag (für die Duplikatlogik)
    coffees = [r for r in rows if r.amount_cents == -349 and r.booking_date == date(2026, 10, 8)]
    assert len(coffees) == 2
    assert (coffees[0].counterparty, coffees[0].description) == (coffees[1].counterparty, coffees[1].description)


def test_sample_november_overlaps_october(parser: MappedFileParser) -> None:
    october = parser.parse((SAMPLES / "george-girokonto-2026-10.csv").read_bytes(), "okt.csv")
    november = parser.parse((SAMPLES / "george-girokonto-2026-11.csv").read_bytes(), "nov.csv")

    def key(r: ParsedRow) -> tuple[object, ...]:
        return (r.booking_date, r.amount_cents, r.counterparty, r.description)

    overlap = [key(r) for r in november if r.booking_date.month == 10]
    assert len(overlap) >= 5
    assert set(overlap) <= {key(r) for r in october}
    assert any(r.booking_date.month == 11 for r in november)


def test_sample_kreditkarte_xlsx(parser: MappedFileParser) -> None:
    rows = parser.parse((SAMPLES / "george-kreditkarte-2026-10.xlsx").read_bytes(), "george-kreditkarte-2026-10.xlsx")
    assert len(rows) == 25
    ikea = next(r for r in rows if r.counterparty == "IKEA")
    assert (ikea.amount_cents, ikea.description) == (-6490, "IKEA Wien Westbahnhof")
    assert isinstance(ikea.booking_date, date) and ikea.booking_date.month == 10
    assert next(r for r in rows if r.description == "Apple iCloud+ 50 GB").amount_cents == -99
    assert next(r for r in rows if "Retoure" in r.description).amount_cents == 2999


def test_sample_fehlerhaft_reports_all_errors(parser: MappedFileParser) -> None:
    error = parse_error(parser, (SAMPLES / "fehlerhaft-george.csv").read_bytes())
    assert error.code == "IMPORT_INVALID_ROWS"
    assert error.detail == "Die Datei enthält 3 fehlerhafte Zeilen. Es wurden keine Daten übernommen."
    assert [(e.row, e.field) for e in error.errors] == [(4, "amount"), (6, "date"), (8, "text")]
    assert error.errors[0].message == "„12,3x“ ist kein gültiger Betrag."
    assert error.errors[1].message == "„31.02.2026“ ist kein gültiges Datum."


def test_benchmark_1000_rows_under_one_second(parser: MappedFileParser) -> None:
    content = (SAMPLES / "benchmark-1000.csv").read_bytes()
    start = time.perf_counter()
    rows = parser.parse(content, "benchmark-1000.csv")
    elapsed = time.perf_counter() - start
    assert len(rows) == 1000
    assert elapsed < 1.0, f"1000 Zeilen brauchten {elapsed:.3f} s"


# ------------------------------------------------------------------ Kodierungen und Trennzeichen

LINE = "01.10.2026;01.10.2026;-1.234,56;Café Weidinger KG;;Gebühr für Größe;EUR"


@pytest.mark.parametrize(
    "content",
    [
        pytest.param(george_csv(LINE), id="utf-16le-bom"),
        pytest.param(b"\xfe\xff" + f"{HEADER}\r\n{LINE}\r\n".encode("utf-16-be"), id="utf-16be-bom"),
        pytest.param(f"{HEADER}\r\n{LINE}\r\n".encode("utf-16-le"), id="utf-16le-ohne-bom"),
        pytest.param(f"{HEADER}\n{LINE}\n".encode(), id="utf-8"),
        pytest.param(f"{HEADER}\n{LINE}\n".encode("utf-8-sig"), id="utf-8-bom"),
        pytest.param(f"{HEADER}\r\n{LINE}\r\n".encode("cp1252"), id="cp1252"),
    ],
)
def test_encodings(parser: MappedFileParser, content: bytes) -> None:
    [row] = parser.parse(content, "umsaetze.csv")
    assert row.counterparty == "Café Weidinger KG"
    assert row.description == "Gebühr für Größe"
    assert row.amount_cents == -123456


@pytest.mark.parametrize("delimiter", [",", "\t", ";"])
def test_other_delimiters_with_quotes(parser: MappedFileParser, delimiter: str) -> None:
    header = delimiter.join(["Buchungsdatum", "Betrag", "Partnername", "Buchungstext"])
    line = delimiter.join(['"02.10.2026"', '"-1.234,56"', '"BILLA, DANKT"', '"Einkauf; Wocheneinkauf"'])
    [row] = parser.parse(f"{header}\n{line}\n".encode(), "a.csv")
    assert (row.amount_cents, row.counterparty, row.description) == (-123456, "BILLA, DANKT", "Einkauf; Wocheneinkauf")


def test_columns_in_other_order_and_header_variants(parser: MappedFileParser) -> None:
    content = george_csv(
        "SPAR;  -3,49 ;Kaffee;EUR;08.10.2026",
        header="  partnername ;BETRAG;Buchungstext;währung;﻿Buchungsdatum",
    )
    [row] = parser.parse(content, "a.csv")
    assert row == ParsedRow(2, date(2026, 10, 8), -349, "SPAR", "Kaffee")


def test_alias_columns(parser: MappedFileParser) -> None:
    content = b"Buchungsdatum;Betrag;Partner Name;Verwendungszweck\n01.10.2026;5,00;Lisa Berger;Danke\n"
    [row] = parser.parse(content, "a.csv")
    assert (row.counterparty, row.description) == ("Lisa Berger", "Danke")


def test_only_counterparty_or_only_description_is_enough(parser: MappedFileParser) -> None:
    rows = parser.parse(george_csv("01.10.2026;;-50,00;;;Auszahlung Bankomat;EUR",
                                   "01.10.2026;;-5,00;BILLA;;;EUR"), "a.csv")
    assert [(r.counterparty, r.description) for r in rows] == [(None, "Auszahlung Bankomat"), ("BILLA", "")]


def test_empty_lines_are_skipped_but_row_numbers_stay_file_lines(parser: MappedFileParser) -> None:
    rows = parser.parse(george_csv("", "01.10.2026;;-1,00;A;;;EUR", ";;;;;;", "02.10.2026;;-2,00;B;;;EUR"), "a.csv")
    assert [r.row_number for r in rows] == [3, 5]


def test_multiline_quoted_text_is_flattened(parser: MappedFileParser) -> None:
    content = b'Buchungsdatum;Betrag;Buchungstext\n01.10.2026;-1,00;"Zeile 1\nZeile 2"\n'
    [row] = parser.parse(content, "a.csv")
    assert row.description == "Zeile 1 Zeile 2"


# ------------------------------------------------------------------ Fehlerfälle Datei

def test_missing_required_column_names_it(parser: MappedFileParser) -> None:
    content = george_csv("01.10.2026;BILLA;x", header="Buchungsdatum;Partnername;Buchungstext")
    error = parse_error(parser, content)
    assert error.code == "IMPORT_MISSING_COLUMNS"
    assert "„Betrag“" in error.detail
    assert "Buchungsdatum" not in error.detail


def test_missing_several_columns(parser: MappedFileParser) -> None:
    error = parse_error(parser, b"Datum;Wert;Info\n01.10.2026;1,00;x\n")
    assert error.code == "IMPORT_MISSING_COLUMNS"
    assert "Pflichtspalten „Buchungsdatum“, „Betrag“, „Partnername oder Buchungstext“" in error.detail


@pytest.mark.parametrize(
    "content",
    [b"", b"\xff\xfe", b"   \r\n", george_csv(), george_csv("", ";;;;;;")],
    ids=["0-bytes", "nur-bom", "nur-leerraum", "nur-kopfzeile", "nur-leerzeilen"],
)
def test_empty_file(parser: MappedFileParser, content: bytes) -> None:
    assert parse_error(parser, content).code == "IMPORT_EMPTY_FILE"


@pytest.mark.parametrize(
    ("content", "filename"),
    [
        (b"%PDF-1.7 ...", "auszug.pdf"),
        (b"Buchungsdatum;Betrag", "auszug.txt"),
        (b"Buchungsdatum;Betrag", "auszug"),
        (b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\x00" * 100, "auszug.xls"),
        (b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\x00" * 100, "auszug.csv"),
        (b"%PDF-1.7 ...", "auszug.csv"),
    ],
)
def test_unsupported_file_type(parser: MappedFileParser, content: bytes, filename: str) -> None:
    assert parse_error(parser, content, filename).code == "IMPORT_UNSUPPORTED_FILE_TYPE"


def test_xlsx_extension_but_not_zip_is_unreadable(parser: MappedFileParser) -> None:
    error = parse_error(parser, b"Buchungsdatum;Betrag\n", "auszug.xlsx")
    assert error.code == "IMPORT_FILE_UNREADABLE"


def test_broken_zip_is_unreadable(parser: MappedFileParser) -> None:
    error = parse_error(parser, b"PK\x03\x04" + b"kaputt" * 50, "auszug.xlsx")
    assert error.code == "IMPORT_FILE_UNREADABLE"
    assert "Traceback" not in error.detail


def test_binary_garbage_csv_is_unreadable(parser: MappedFileParser) -> None:
    garbage = bytes(range(256)) * 20
    assert parse_error(parser, garbage, "a.csv").code == "IMPORT_FILE_UNREADABLE"


def test_renamed_xlsx_with_csv_extension_is_read_as_xlsx(parser: MappedFileParser) -> None:
    content = xlsx_bytes([["Buchungsdatum", "Betrag", "Partnername"], [datetime(2026, 10, 1), -5.5, "BILLA"]])
    [row] = parser.parse(content, "umsaetze.csv")
    assert row.amount_cents == -550


def test_row_limit() -> None:
    small = MappedFileParser(max_data_rows=3)
    content = george_csv(*["01.10.2026;;-1,00;A;;;EUR"] * 4)
    with pytest.raises(ImportFailed) as exc:
        small.parse(content, "a.csv")
    assert exc.value.code == "FILE_TOO_LARGE"
    assert len(small.parse(george_csv(*["01.10.2026;;-1,00;A;;;EUR"] * 3), "a.csv")) == 3


# ------------------------------------------------------------------ Fehlerfälle Zeilen (ADR-029)

def test_all_row_errors_are_collected_with_row_numbers(parser: MappedFileParser) -> None:
    content = george_csv(
        "01.10.2026;;-1,00;OK;;;EUR",  # Zeile 2 ok
        "31.02.2026;;-1,00;A;;;EUR",  # Zeile 3 Datum
        "01.10.2026;;12,3x;B;;;EUR",  # Zeile 4 Betrag
        "01.10.2026;;-1,00;;;;EUR",  # Zeile 5 Text
        ";;;C;;;EUR",  # Zeile 6 Datum + Betrag fehlen
        "01.10.2026;;-1,00;D;;;USD",  # Zeile 7 Währung
        "01.10.2026;;1,234;E;;;EUR",  # Zeile 8 zu viele Nachkommastellen
    )
    error = parse_error(parser, content)
    assert error.code == "IMPORT_INVALID_ROWS"
    assert error.detail == "Die Datei enthält 6 fehlerhafte Zeilen. Es wurden keine Daten übernommen."
    assert [(e.row, e.field) for e in error.errors] == [
        (3, "date"), (4, "amount"), (5, "text"), (6, "date"), (6, "amount"), (7, "Währung"), (8, "amount"),
    ]
    assert error.errors[1].message == "„12,3x“ ist kein gültiger Betrag."
    assert "USD" in error.errors[5].message


def test_single_row_error_detail_singular(parser: MappedFileParser) -> None:
    error = parse_error(parser, george_csv("01.10.2026;;12,3x;B;;;EUR"))
    assert error.detail == "Die Datei enthält 1 fehlerhafte Zeile. Es wurden keine Daten übernommen."


def test_currency_column_is_optional_and_eur_case_insensitive(parser: MappedFileParser) -> None:
    rows = parser.parse(george_csv("01.10.2026;;-1,00;A;;;eur", "01.10.2026;;-1,00;A;;;"), "a.csv")
    assert len(rows) == 2
    content = b"Buchungsdatum;Betrag;Partnername\n01.10.2026;-1,00;A\n"
    assert len(parser.parse(content, "a.csv")) == 1


def test_formula_like_text_stays_text(parser: MappedFileParser) -> None:
    [row] = parser.parse(george_csv('01.10.2026;;-1,00;=cmd|"/c calc"!A1;;@SUM(1);EUR'), "a.csv")
    assert row.counterparty == '=cmd|"/c calc"!A1'
    assert row.description == "@SUM(1)"


# ------------------------------------------------------------------ XLSX

def test_xlsx_with_date_cells_numbers_and_text(parser: MappedFileParser) -> None:
    content = xlsx_bytes([
        ["Buchungsdatum", "Valutadatum", "Betrag", "Partnername", "Buchungstext", "Währung"],
        [datetime(2026, 10, 1), datetime(2026, 9, 30), -1234.56, "BILLA DANKT", "Einkauf", "EUR"],
        [datetime(2026, 10, 2, 14, 30), None, 0.29, "Lisa Berger", None, "EUR"],
        ["03.10.2026", None, "-1.234,56", 4711, "Text als Zahl im Partner", "EUR"],
        [datetime(2026, 10, 4), None, 12, "Ganzzahl", None, None],
    ])
    rows = parser.parse(content, "kreditkarte.xlsx")
    assert [(r.booking_date, r.amount_cents, r.counterparty) for r in rows] == [
        (date(2026, 10, 1), -123456, "BILLA DANKT"),
        (date(2026, 10, 2), 29, "Lisa Berger"),
        (date(2026, 10, 3), -123456, "4711"),
        (date(2026, 10, 4), 1200, "Ganzzahl"),
    ]


def test_xlsx_row_errors_use_excel_row_numbers(parser: MappedFileParser) -> None:
    content = xlsx_bytes([
        ["Buchungsdatum", "Betrag", "Partnername"],
        [datetime(2026, 10, 1), -1.5, "OK"],
        [None, None, None],
        ["31.02.2026", "12,3x", "kaputt"],
        [datetime(2026, 10, 1), 0.001, "drei Nachkommastellen"],
    ])
    error = parse_error(parser, content, "a.xlsx")
    assert [(e.row, e.field) for e in error.errors] == [(4, "date"), (4, "amount"), (5, "amount")]


def test_xlsx_header_not_in_first_row(parser: MappedFileParser) -> None:
    content = xlsx_bytes([["Buchungsdatum", "Betrag", "Partnername"], [datetime(2026, 10, 1), -1, "A"]], start_row=3)
    [row] = parser.parse(content, "a.xlsx")
    assert row.row_number == 4


def test_xlsx_missing_columns_and_empty(parser: MappedFileParser) -> None:
    error = parse_error(parser, xlsx_bytes([["Datum", "Betrag", "Partnername"], [datetime(2026, 10, 1), 1, "A"]]),
                        "a.xlsx")
    assert error.code == "IMPORT_MISSING_COLUMNS" and "„Buchungsdatum“" in error.detail
    assert parse_error(parser, xlsx_bytes([]), "a.xlsx").code == "IMPORT_EMPTY_FILE"
    assert parse_error(parser, xlsx_bytes([["Buchungsdatum", "Betrag", "Partnername"]]), "a.xlsx").code == \
        "IMPORT_EMPTY_FILE"
