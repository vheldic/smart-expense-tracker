"""Rohes Einlesen von CSV und XLSX zu Datensätzen (Liste von Zellwerten). Keine Fachlogik.

- CSV: Kodierung über BOM, dann die im Format erlaubten Kodierungen, dann `charset_normalizer` (ADR-019).
- XLSX: `openpyxl` im Nur-Lese-Modus, nur berechnete Werte (keine Formeln ausführen), erste Tabelle.
"""
from __future__ import annotations

import codecs
import csv
import io
import zipfile
from collections.abc import Callable, Sequence
from pathlib import PurePath

import openpyxl
from charset_normalizer import from_bytes

Record = list[object]

ZIP_MAGIC = b"PK\x03\x04"  # XLSX ist ein ZIP-Container
# Obergrenze für den entpackten Inhalt einer XLSX (Phase 4, Review R2 / Fund F8 aus Phase 3): Eine 154-KB-Datei
# ergab entpackt 150 MB Text in einer Zelle (300 MB Arbeitsspeicher). Ein Jahresauszug hat entpackt ~1 MB.
MAX_XLSX_UNCOMPRESSED_BYTES = 100 * 1024 * 1024
_OLE_MAGIC = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"  # altes Excel (.xls), Word (.doc)
_OTHER_BINARY_MAGIC = (b"%PDF", b"\x89PNG", b"\xff\xd8\xff", b"\x1f\x8b", b"GIF8", b"Rar!", b"7z\xbc\xaf")


class UnsupportedFileType(Exception):
    """Weder CSV noch XLSX. Die Nachricht ist deutsch und für Nutzer:innen gedacht."""


class UnreadableFile(Exception):
    """Datei beschädigt oder Kodierung nicht lesbar. Die Nachricht ist deutsch und für Nutzer:innen gedacht."""


class TooManyRows(Exception):
    """Mehr Datensätze als erlaubt."""


class UncompressedTooLarge(Exception):
    """XLSX ist entpackt größer als erlaubt (ZIP-Bombe). Die Nachricht ist deutsch und für Nutzer:innen gedacht."""


def detect_file_type(content: bytes, filename: str) -> str:
    """'csv' oder 'xlsx' anhand von Endung und Magic Bytes."""
    extension = PurePath(filename or "").suffix.lower().lstrip(".")
    is_zip = content.startswith(ZIP_MAGIC)
    if content.startswith(_OLE_MAGIC):
        raise UnsupportedFileType(
            "Das alte Excel-Format (.xls) wird nicht unterstützt. Bitte in George als CSV oder XLSX exportieren."
        )
    if extension == "xlsx":
        if not is_zip:
            raise UnreadableFile("Die Datei hat die Endung .xlsx, ist aber keine gültige Excel-Datei.")
        return "xlsx"
    if extension == "csv":
        if is_zip:  # umbenannte Excel-Datei: Inhalt zählt mehr als die Endung
            return "xlsx"
        if content.startswith(_OTHER_BINARY_MAGIC):
            raise UnsupportedFileType("Die Datei hat die Endung .csv, enthält aber keine Textdaten.")
        return "csv"
    shown = f"„.{extension}“" if extension else "ohne Endung"
    raise UnsupportedFileType(
        f"Der Dateityp {shown} wird nicht unterstützt. Bitte eine CSV- oder XLSX-Datei hochladen."
    )


# ---------------------------------------------------------------- CSV: Kodierung

def _is_plausible_text(text: str) -> bool:
    """Grobe Plausibilitätsprüfung: kein NUL, kaum Steuerzeichen (sonst falsche Kodierung oder Binärdaten)."""
    if "\x00" in text:
        return False
    controls = sum(1 for ch in text if ch < " " and ch not in "\t\r\n\x0c")
    return controls <= len(text) // 100


def _utf16_without_bom(content: bytes) -> str | None:
    """UTF-16 ohne BOM erkennen: bei ASCII-lastigem Text ist jedes zweite Byte 0."""
    head = content[:400]
    if len(head) < 4 or len(content) % 2:
        return None
    zeros_odd = head[1::2].count(0)
    zeros_even = head[0::2].count(0)
    half = len(head) // 2
    if zeros_odd > half * 0.6 and zeros_even == 0:
        return "utf-16-le"
    if zeros_even > half * 0.6 and zeros_odd == 0:
        return "utf-16-be"
    return None


def decode_text(content: bytes, encodings: Sequence[str]) -> str:
    """Bytes -> Text. Reihenfolge: BOM, erlaubte Kodierungen des Formats, charset_normalizer."""
    try:
        if content.startswith(codecs.BOM_UTF8):
            return content[len(codecs.BOM_UTF8):].decode("utf-8")
        if content.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
            return content.decode("utf-16")  # wertet das BOM aus und entfernt es
    except UnicodeDecodeError as exc:
        raise UnreadableFile("Die Datei ist beschädigt oder hat eine unbekannte Zeichenkodierung.") from exc

    for encoding in encodings:
        name = codecs.lookup(encoding).name
        if name.startswith("utf-16"):
            # UTF-16 ohne BOM nur, wenn das Byte-Muster dazu passt; sonst "gelingt" es auch bei Unsinn.
            encoding = _utf16_without_bom(content) or ""
            if not encoding:
                continue
        try:
            text = content.decode(encoding)
        except (UnicodeDecodeError, LookupError):
            continue
        if _is_plausible_text(text):
            return text.removeprefix("﻿")

    best = from_bytes(content).best()
    if best is not None:
        text = str(best)
        if _is_plausible_text(text):
            return text.removeprefix("﻿")
    raise UnreadableFile("Die Datei ist beschädigt oder hat eine unbekannte Zeichenkodierung.")


# ---------------------------------------------------------------- CSV: Trennzeichen und Datensätze

def _first_nonempty_lines(text: str, count: int) -> list[str]:
    lines: list[str] = []
    for line in text.splitlines():
        if line.strip():
            lines.append(line)
            if len(lines) == count:
                break
    return lines


def choose_delimiter(text: str, allowed: Sequence[str], header_ok: Callable[[list[str]], bool]) -> str:
    """Trennzeichen wählen: zuerst das von csv.Sniffer erkannte, dann die erlaubten in ihrer Reihenfolge;
    genommen wird das erste, mit dem die Kopfzeile alle Pflichtspalten ergibt. Sonst das wahrscheinlichste,
    damit die Fehlermeldung zu fehlenden Spalten sinnvoll ist."""
    lines = _first_nonempty_lines(text, 5)
    if not lines:
        return allowed[0]
    candidates: list[str] = []
    try:
        sniffed = csv.Sniffer().sniff("\n".join(lines), delimiters="".join(allowed)).delimiter
        candidates.append(sniffed)
    except csv.Error:
        pass
    candidates += [d for d in allowed if d not in candidates]
    for delimiter in candidates:
        header = next(csv.reader([lines[0]], delimiter=delimiter), [])
        if header_ok(header):
            return delimiter
    return candidates[0]


def read_csv_records(text: str, delimiter: str, max_records: int) -> list[Record]:
    """Alle Datensätze; ein Datensatz = eine logische CSV-Zeile (auch mit Zeilenumbruch in Anführungszeichen)."""
    records: list[Record] = []
    try:
        for record in csv.reader(io.StringIO(text, newline=""), delimiter=delimiter):
            records.append(list(record))
            if len(records) > max_records:
                raise TooManyRows()
    except csv.Error as exc:  # z. B. Feld größer als csv.field_size_limit()
        raise UnreadableFile("Die CSV-Datei ist beschädigt und kann nicht gelesen werden.") from exc
    return records


# ---------------------------------------------------------------- XLSX

def check_xlsx_uncompressed_size(content: bytes, limit: int) -> None:
    """Summe der entpackten Größen laut ZIP-Verzeichnis prüfen, BEVOR openpyxl entpackt.

    Die Angabe im Verzeichnis kann gefälscht sein; `zipfile` liest aber nie mehr als die angegebene Größe, danach
    stimmt die CRC-32-Prüfsumme nicht („Bad CRC-32“) und die Datei gilt als unlesbar statt als Speicherfresser
    (geprüft in Phase 4, Test test_xlsx_with_forged_small_uncompressed_size_cannot_bypass_the_limit).
    https://docs.python.org/3/library/zipfile.html#zipfile.ZipInfo.file_size
    """
    try:
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            total = sum(info.file_size for info in archive.infolist())
    except (zipfile.BadZipFile, ValueError) as exc:
        raise UnreadableFile("Die Excel-Datei ist beschädigt und kann nicht gelesen werden.") from exc
    if total > limit:
        raise UncompressedTooLarge(
            f"Die Excel-Datei ist entpackt zu groß (mehr als {limit // (1024 * 1024)} MB). "
            "Bitte einen kürzeren Zeitraum exportieren. Es wurden keine Daten übernommen."
        )


def read_xlsx_records(
    content: bytes, max_records: int, max_uncompressed: int = MAX_XLSX_UNCOMPRESSED_BYTES
) -> list[Record]:
    """Datensätze der ersten Tabelle. Index in der Liste + 1 = Zeilennummer in Excel."""
    check_xlsx_uncompressed_size(content, max_uncompressed)
    try:
        workbook = openpyxl.load_workbook(io.BytesIO(content), read_only=True, data_only=True)
    except Exception as exc:  # openpyxl wirft je nach Defekt BadZipFile, KeyError, InvalidFileException, …
        raise UnreadableFile("Die Excel-Datei ist beschädigt und kann nicht gelesen werden.") from exc
    try:
        if not workbook.worksheets:
            return []
        records: list[Record] = []
        for row in workbook.worksheets[0].iter_rows(values_only=True):
            records.append(list(row))
            if len(records) > max_records:
                raise TooManyRows()
        return records
    except TooManyRows:
        raise
    except Exception as exc:
        raise UnreadableFile("Die Excel-Datei ist beschädigt und kann nicht gelesen werden.") from exc
    finally:
        workbook.close()
