"""Erzeugt synthetische Beispieldateien im George-Exportformat (Erste Bank & Sparkassen, Österreich).

Formatquelle (Spaltennamen, Trennzeichen, Kodierung, Datums- und Zahlenformat):
https://github.com/firefly-iii/import-configurations/tree/main/at/erstebank

Alle Personen, Vermieter, Arbeitgeber und IBANs sind erfunden (keine echten Personendaten, DSGVO).
Händlernamen (BILLA, SPAR, Wiener Linien, …) sind reale österreichische Unternehmen, damit die
Kategorisierung realistisch getestet werden kann. Die IBANs haben gültiges AT-Format inkl. Prüfziffer,
verwenden aber die erfundene Bankleitzahl 19999.

Reproduzierbar: fester Seed je Datei. Aufruf (im Backend-venv, wegen openpyxl):
    python samples/generate_samples.py
"""
from __future__ import annotations

import csv
import io
import random
import re
import zipfile
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path

import openpyxl

OUT = Path(__file__).resolve().parent
HEADER = ["Buchungsdatum", "Valutadatum", "Betrag", "Partnername", "Partner IBAN", "Buchungstext", "Währung"]
FAKE_BLZ = "19999"


@dataclass(frozen=True)
class Booking:
    booking_date: date
    value_date: date
    cents: int
    partner: str
    iban: str
    text: str


# ------------------------------------------------------------------ Formatierung wie George

def at_iban(account: int) -> str:
    """Erfundene, aber formal gültige österreichische IBAN (ISO 13616, Prüfziffer mod 97)."""
    bban = FAKE_BLZ + f"{account:011d}"
    check = 98 - int(bban + "102900") % 97  # A=10, T=29, "00" als Platzhalter
    return f"AT{check:02d}{bban}"


def fmt_amount(cents: int) -> str:
    """-123456 -> "-1.234,56" (Dezimalkomma, Tausenderpunkt, Minus für Ausgaben)."""
    sign = "-" if cents < 0 else ""
    euros, rest = divmod(abs(cents), 100)
    return f"{sign}{euros:,}".replace(",", ".") + f",{rest:02d}"


def fmt_date(d: date) -> str:
    return d.strftime("%d.%m.%Y")


def to_row(b: Booking) -> list[str]:
    return [fmt_date(b.booking_date), fmt_date(b.value_date), fmt_amount(b.cents), b.partner, b.iban, b.text, "EUR"]


def write_george_csv(path: Path, rows: list[list[str]], header: list[str] = HEADER) -> None:
    """George-CSV: UTF-16LE mit BOM, Trennzeichen ';', Windows-Zeilenenden."""
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer, delimiter=";", lineterminator="\r\n")
    writer.writerow(header)
    writer.writerows(rows)
    path.write_bytes(b"\xff\xfe" + buffer.getvalue().encode("utf-16-le"))


def sort_like_george(bookings: list[Booking]) -> list[Booking]:
    """George listet die neuesten Buchungen zuerst; stabil, damit gleiche Buchungen nebeneinander bleiben."""
    return sorted(bookings, key=lambda b: b.booking_date, reverse=True)


# ------------------------------------------------------------------ Girokonto einer Studentin in Wien

GROCERIES = [
    ("BILLA DANKT", 6123, "1100 WIEN"),
    ("BILLA PLUS DANKT", 6410, "1050 WIEN"),
    ("SPAR DANKT", 5432, "1040 WIEN"),
    ("INTERSPAR", 4711, "1100 WIEN"),
    ("HOFER DANKT", 2201, "1100 WIEN"),
    ("LIDL DANKT", 1702, "1050 WIEN"),
    ("PENNY DANKT", 3318, "1100 WIEN"),
]


def card_text(merchant: str, store: int | None, place: str, when: date, rng: random.Random) -> str:
    """Buchungstext einer Kartenzahlung, angelehnt an George („K1“ = Debitkarte 1, Datum und Uhrzeit)."""
    time = f"{rng.randint(7, 21):02d}:{rng.randint(0, 59):02d}"
    store_part = f" {store}" if store is not None else ""
    return f"K1 {when:%d.%m.} {time} {merchant}{store_part} {place}"


def card(when: date, cents: int, merchant: str, store: int | None, place: str, rng: random.Random) -> Booking:
    # Kartenzahlungen werden oft 1–2 Tage nach dem Kauf gebucht; Valuta = Kaufdatum.
    booked = when + timedelta(days=rng.choice([0, 1, 1, 2]))
    return Booking(booked, when, cents, f"{merchant}{' ' + str(store) if store else ''}", "",
                   card_text(merchant, store, place, when, rng))


def transfer(when: date, cents: int, partner: str, account: int, text: str) -> Booking:
    return Booking(when, when, cents, partner, at_iban(account), text)


def girokonto_month(year: int, month: int, seed: int) -> list[Booking]:
    rng = random.Random(seed)
    d = lambda day: date(year, month, day)
    mm = f"{month:02d}/{year}"
    b: list[Booking] = [
        transfer(d(1), -48000, "Hausverwaltung Lederergasse GmbH", 40001, f"Miete {mm} Top 7"),
        transfer(d(2), 14150, "Finanzamt Österreich", 50001, f"Familienbeihilfe {mm}"),
        transfer(d(5), -5400, "Wien Energie GmbH", 40002, "Teilbetrag Strom Vertragskonto 7781234"),
        transfer(d(12), -1500, "Magenta Telekom", 40003, f"Rechnung Mobilfunk {mm}"),
        transfer(d(15), -980, "UNIQA Österreich Versicherungen AG", 40004, "Haushaltsversicherung Polizze 1234567"),
        transfer(d(28), 68540, "Café Weidinger KG", 50002, f"Gehalt {mm} Nebenjob"),
        Booking(d(10), d(10), -699, "Spotify AB", "", "Spotify Premium Student P2E8F3A1"),
        Booking(d(17), d(17), -1399, "NETFLIX.COM", "", "NETFLIX.COM 866-579-7172 NL"),
        Booking(d(7), d(7), -5000, "", "", f"Auszahlung Bankomat K1 07.{month:02d}. 14:22 BANKOMAT 1060 WIEN"),
        Booking(d(21), d(21), -10000, "", "", f"Auszahlung Bankomat K1 21.{month:02d}. 19:03 BANKOMAT 1100 WIEN"),
        card(d(3), -1890, "MJAM GMBH", None, "1020 WIEN", rng),
        card(d(14), -2340, "MJAM GMBH", None, "1020 WIEN", rng),
        card(d(26), -1620, "MJAM GMBH", None, "1020 WIEN", rng),
        card(d(9), -1240, "MARIEN APOTHEKE", None, "1060 WIEN", rng),
        card(d(11), -785, "DM DROGERIE MARKT", 1234, "1100 WIEN", rng),
        card(d(19), -1260, "BIPA", 2207, "1050 WIEN", rng),
        card(d(13), -1080, "CAFE PRUECKEL", None, "1010 WIEN", rng),
        card(d(23), -2450, "FIGLMUELLER", None, "1010 WIEN", rng),
        # UNKNOWN-Fälle: private Überweisungen, Verein, unbekannter Kleinhändler
        transfer(d(4), 2500, "Lisa Berger", 60001, "Konzertkarte danke!"),
        transfer(d(16), -4000, "M. Novak", 60002, "Anteil Geburtstagsgeschenk Jana"),
        transfer(d(20), -1500, "Verein Kulturraum Margareten", 60003, "Mitgliedsbeitrag 2026"),
        card(d(25), -650, "SQ *KAFFEEBOHNE", None, "1070 WIEN", rng),
        # Rückerstattung (Eingang von einem Händler)
        Booking(d(22), d(22), 4999, "MediaMarkt Wien Mitte", "", "Gutschrift Retoure Kopfhoerer Bon 8812"),
    ]
    if month == 10:
        b.append(card(d(2), -7500, "WIENER LINIEN", None, "TICKETSHOP 1030 WIEN", rng))  # Semesterticket
    else:
        b.append(card(d(6), -240, "WIENER LINIEN", None, "TICKETAUTOMAT 1100 WIEN", rng))
        b.append(card(d(18), -240, "WIENER LINIEN", None, "TICKETAUTOMAT 1100 WIEN", rng))

    # Zwei identische Buchungen am selben Tag (zwei Kaffee to go) – für die Duplikatlogik (ADR-021)
    coffee = Booking(d(8), d(8), -349, "SPAR DANKT 5432", "", f"K1 08.{month:02d}. 07:48 SPAR DANKT 5432 1040 WIEN")
    b += [coffee, coffee]

    # Lebensmittel auffüllen bis ~60 Buchungen; der letzte Einkauf liegt sicher im Überlappungszeitraum.
    last_day = (date(year + month // 12, month % 12 + 1, 1) - timedelta(days=1)).day
    b.append(card(d(last_day - 1), -3412, "BILLA DANKT", 6123, "1100 WIEN", rng))
    while len(b) < 60:
        merchant, store, place = rng.choice(GROCERIES)
        when = d(rng.randint(1, last_day - 2))
        b.append(card(when, -rng.randint(180, 6500), merchant, store, place, rng))
    # Kartenbuchungen können ins Folgemonat rutschen – im Auszug des Monats bleiben nur Buchungen des Monats.
    return [x for x in b if x.booking_date.month == month]


# ------------------------------------------------------------------ Kreditkarte (XLSX)

CREDIT_CARD = [
    ("AMAZON EU SARL", "Amazon.de Bestellung 302-1234567", -2399),
    ("AMAZON EU SARL", "Amazon.de Bestellung 302-7654321", -1290),
    ("AMZN Mktp DE", "Amazon Marketplace 028-5550001", -849),
    ("ZALANDO SE", "Zalando Bestellung 10100234", -5995),
    ("ZALANDO SE", "Zalando Gutschrift Retoure 10100234", 2999),
    ("OEBB PERSONENVERKEHR AG", "OEBB Ticket Wien Hbf - Graz Hbf", -1990),
    ("OEBB PERSONENVERKEHR AG", "OEBB Ticket Graz Hbf - Wien Hbf", -1990),
    ("STEAM PURCHASE", "STEAMGAMES.COM 4259522985", -1230),
    ("STEAM PURCHASE", "STEAMGAMES.COM 4259522985", -499),
    ("CINEPLEXX", "Cineplexx Donauplex Wien", -1350),
    ("CINEPLEXX", "Cineplexx Apollo Wien", -2700),
    ("APPLE.COM/BILL", "Apple iCloud+ 50 GB", -99),
    ("GOOGLE *YouTube Premium", "YouTube Premium Studenten", -799),
    ("H&M ONLINE", "H&M Online Bestellung 44120", -3497),
    ("THALIA", "Thalia Wien Mitte", -1849),
    ("IKEA", "IKEA Wien Westbahnhof", -6490),
    ("BOLT.EU", "Bolt Fahrt Wien", -1130),
    ("UBER *TRIP", "Uber Fahrt Wien", -1480),
    ("LIEFERANDO.AT", "Lieferando Bestellung", -2160),
    ("BOOKING.COM", "Booking.com Hotel Salzburg", -11800),
    ("MUSEUMSQUARTIER WIEN", "MQ Ticket Leopold Museum", -1000),
    ("WIENER STAATSOPER", "Stehplatz Staatsoper", -1300),
    ("SATURN", "Saturn Wien Mitte USB-C Kabel", -1999),
    ("NINTENDO ESHOP", "Nintendo eShop AT", -5999),
    ("DOUGLAS", "Douglas Wien Mariahilf", -2995),
]


def kreditkarte(year: int, month: int, seed: int) -> list[Booking]:
    rng = random.Random(seed)
    bookings = []
    for partner, text, cents in CREDIT_CARD:
        bought = date(year, month, rng.randint(1, 28))
        booked = bought + timedelta(days=rng.choice([1, 2, 3]))
        bookings.append(Booking(booked, bought, cents, partner, "", text))
    return sort_like_george(bookings)


def write_xlsx(path: Path, bookings: list[Booking]) -> None:
    """XLSX mit echten Datums- und Zahlenzellen (so wie Excel sie speichert)."""
    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.title = "Umsätze"
    sheet.append(HEADER)
    for b in bookings:
        sheet.append([datetime.combine(b.booking_date, datetime.min.time()),
                      datetime.combine(b.value_date, datetime.min.time()),
                      b.cents / 100,  # Excel speichert Beträge als Gleitkommazahl
                      b.partner, b.iban or None, b.text, "EUR"])
    for row in sheet.iter_rows(min_row=2):
        row[0].number_format = row[1].number_format = "DD.MM.YYYY"
        row[2].number_format = "#,##0.00"
    fixed = datetime(2026, 11, 1)
    workbook.properties.created = workbook.properties.modified = fixed
    raw = io.BytesIO()
    workbook.save(raw)
    # ZIP-Zeitstempel und das Änderungsdatum fixieren (openpyxl setzt es beim Speichern auf „jetzt“),
    # damit die Datei bei jedem Lauf byte-gleich ist.
    out = io.BytesIO()
    with zipfile.ZipFile(raw) as src, zipfile.ZipFile(out, "w") as dst:
        for info in src.infolist():
            data = src.read(info)
            if info.filename == "docProps/core.xml":
                data = re.sub(rb"(<dcterms:modified[^>]*>)[^<]*", rb"\g<1>2026-11-01T00:00:00Z", data)
            target = zipfile.ZipInfo(info.filename, date_time=(2026, 11, 1, 0, 0, 0))
            target.compress_type = zipfile.ZIP_DEFLATED
            dst.writestr(target, data)
    path.write_bytes(out.getvalue())


# ------------------------------------------------------------------ fehlerhafte Datei und Benchmark

def fehlerhaft_rows() -> list[list[str]]:
    """8 Datenzeilen (Dateizeilen 2–9); kaputt sind die Zeilen 4, 6 und 8."""
    return [
        ["03.10.2026", "03.10.2026", "-23,45", "BILLA DANKT 6123", "", "K1 03.10. 18:12 BILLA DANKT 6123 1100 WIEN",
         "EUR"],
        ["02.10.2026", "02.10.2026", "-75,00", "WIENER LINIEN", "", "K1 02.10. 09:30 WIENER LINIEN TICKETSHOP",
         "EUR"],
        ["02.10.2026", "02.10.2026", "12,3x", "SPAR DANKT 5432", "", "K1 02.10. 07:48 SPAR DANKT 5432 1040 WIEN",
         "EUR"],  # Zeile 4: Betrag
        ["01.10.2026", "01.10.2026", "-480,00", "Hausverwaltung Lederergasse GmbH", at_iban(40001),
         "Miete 10/2026 Top 7", "EUR"],
        ["31.02.2026", "31.02.2026", "-9,80", "UNIQA Österreich Versicherungen AG", at_iban(40004),
         "Haushaltsversicherung", "EUR"],  # Zeile 6: Datum
        ["01.10.2026", "01.10.2026", "141,50", "Finanzamt Österreich", at_iban(50001), "Familienbeihilfe",
         "EUR"],
        ["30.09.2026", "30.09.2026", "-5,00", "", "", "", "EUR"],  # Zeile 8: weder Partner noch Text
        ["29.09.2026", "29.09.2026", "-6,99", "Spotify AB", "", "Spotify Premium Student", "EUR"],
    ]


BENCH_MERCHANTS = [
    *((f"{m} {s}", f"{m} {s} {p}") for m, s, p in GROCERIES),
    ("WIENER LINIEN", "WIENER LINIEN TICKETAUTOMAT"), ("MJAM GMBH", "MJAM GMBH 1020 WIEN"),
    ("DM DROGERIE MARKT 1234", "DM DROGERIE MARKT 1100 WIEN"), ("AMAZON EU SARL", "Amazon.de Bestellung"),
    ("OEBB PERSONENVERKEHR AG", "OEBB Ticket"), ("CINEPLEXX", "Cineplexx Wien"), ("", "Auszahlung Bankomat"),
    ("Café Weidinger KG", "Gehalt Nebenjob"), ("Unbekannter Händler e.U.", "Rechnung 2026"),
]


def benchmark_rows(count: int, seed: int) -> list[list[str]]:
    rng = random.Random(seed)
    start = date(2026, 1, 1)
    bookings = []
    for _ in range(count):
        partner, text = rng.choice(BENCH_MERCHANTS)
        when = start + timedelta(days=rng.randint(0, 333))
        cents = rng.randint(60000, 90000) if partner.startswith("Café") else -rng.randint(100, 250000)
        bookings.append(Booking(when, when, cents, partner, "", f"{text} {when:%d.%m.}"))
    return [to_row(b) for b in sort_like_george(bookings)]


def main() -> None:
    october = sort_like_george(girokonto_month(2026, 10, seed=202610))
    november = girokonto_month(2026, 11, seed=202611)
    overlap = [b for b in october if b.booking_date >= date(2026, 10, 27)]  # gleiche Buchungen wie im Oktober
    write_george_csv(OUT / "george-girokonto-2026-10.csv", [to_row(b) for b in october])
    write_george_csv(OUT / "george-girokonto-2026-11.csv",
                     [to_row(b) for b in sort_like_george(november + overlap)])
    write_xlsx(OUT / "george-kreditkarte-2026-10.xlsx", kreditkarte(2026, 10, seed=4242))
    write_george_csv(OUT / "fehlerhaft-george.csv", fehlerhaft_rows())
    write_george_csv(OUT / "benchmark-1000.csv", benchmark_rows(1000, seed=1000))
    print(f"Oktober: {len(october)} · November: {len(november)} + {len(overlap)} überlappend")


if __name__ == "__main__":
    main()
