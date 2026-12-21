"""US-05: Überlappende Auszüge in beliebiger Reihenfolge ergeben jede Buchung genau einmal (Integration über HTTP).

Phase 4 (AI-generiert): Der Demo-Test prüft genau eine Überlappung (Oktober/November). Hier wird ein Auszug mit
absichtlich gleichen Buchungen am selben Tag (zweimal Kaffee, zweimal SPAR) in zufällige, tagesgenaue, überlappende
Teile zerlegt und in zufälliger Reihenfolge importiert (fester Seed). Erwartet: genau die Buchungen des Gesamtauszugs.

Ein Teil endet immer an einer Tagesgrenze, weil George nach Buchungsdatum exportiert (Zeitraum von–bis). Was bei
einem Schnitt INNERHALB eines Tages passiert, zeigt der letzte Test (bekannte Grenze von ADR-021).
"""
from __future__ import annotations

import random
from collections import Counter
from datetime import date, timedelta

from fastapi.testclient import TestClient

from .conftest import AppFactory, create_account, upload

SEED = 4711
HEADER = "Buchungsdatum;Betrag;Partnername;Buchungstext;Währung"
START = date(2026, 11, 1)


def _statement() -> list[tuple[date, str, str, str]]:
    """40 Tage, an einigen Tagen identische Buchungen (gleicher Tag, Betrag, Text)."""
    rows: list[tuple[date, str, str, str]] = []
    for day in range(40):
        d = START + timedelta(days=day)
        rows.append((d, f"-{3 + day % 7},{day % 10}0", "BILLA DANKT 0815", "POS Einkauf"))
        if day % 3 == 0:
            rows += [(d, "-3,20", "CAFE CENTRAL", "Kaffee")] * 2  # zweimal derselbe Kaffee
        if day % 5 == 0:
            rows += [(d, "-12,50", "SPAR DANKT 4711", "POS Einkauf"), (d, "-12,50", "SPAR DANKT 4711", "POS Einkauf")]
        if day == 14:
            rows.append((d, "2.450,00", "ARBEITGEBER GMBH", "Gehalt November"))
    return rows


def _csv(rows: list[tuple[date, str, str, str]]) -> bytes:
    lines = [HEADER] + [f"{d:%d.%m.%Y};{amount};{partner};{text};EUR" for d, amount, partner, text in rows]
    return b"\xff\xfe" + "\r\n".join([*lines, ""]).encode("utf-16-le")  # wie George: UTF-16LE mit BOM


def _stored(client: TestClient) -> Counter[tuple[str, int, str, str]]:
    items = client.get("/api/v1/transactions", params={"limit": 500}).json()["items"]
    return Counter((t["bookingDate"], t["amountCents"], t["counterparty"], t["description"]) for t in items)


def _expected(rows: list[tuple[date, str, str, str]]) -> Counter[tuple[str, int, str, str]]:
    def cents(text: str) -> int:
        return int(text.replace(".", "").replace(",", ""))
    return Counter((d.isoformat(), cents(amount), partner, text) for d, amount, partner, text in rows)


def test_overlapping_day_aligned_parts_in_random_order_import_each_booking_once(make_client: AppFactory) -> None:
    client = make_client()
    account = create_account(client, "Girokonto")
    rows = _statement()
    rng = random.Random(SEED)
    for _round in range(5):
        # Zufällige Fenster [von, bis] in Tagen, die zusammen alle 40 Tage abdecken und sich überlappen.
        cuts = sorted(rng.sample(range(5, 35), 3))
        windows = [(0, cuts[0] + 3), (cuts[0], cuts[1] + 4), (cuts[1] - 2, cuts[2] + 1), (cuts[2], 39)]
        rng.shuffle(windows)
        for first, last in windows:
            part = [r for r in rows if first <= (r[0] - START).days <= last]
            response = upload(client, account, "teil.csv", _csv(part))
            assert response.status_code == 200, response.text
        assert _stored(client) == _expected(rows)
    # Gesamtauszug am Ende noch einmal: nichts Neues.
    final = upload(client, account, "gesamt.csv", _csv(rows)).json()
    assert final["imported"] == 0 and final["skippedDuplicates"] == len(rows)


def test_identical_booking_split_across_two_files_counts_as_reimport(make_client: AppFactory) -> None:
    """Grenze von ADR-021 (docs/testing.md): Die Vorkommens-Nr. zählt innerhalb EINER Datei.

    Liegen zwei identische Buchungen eines Tages in zwei verschiedenen Dateien, bekommen beide die Nr. 1 – die zweite
    gilt als Duplikat. Das ist kein Fehler, sondern nicht entscheidbar: b.csv ist für die App nicht von einem erneuten
    Import von a.csv zu unterscheiden, und der muss übersprungen werden (US-05). Mit George tritt der Fall nicht auf,
    weil ein Export immer ganze Tage enthält. Der Test hält das Verhalten fest, damit eine Änderung bewusst geschieht.
    """
    client = make_client()
    account = create_account(client, "Girokonto")
    coffee = (START, "-3,20", "CAFE CENTRAL", "Kaffee")
    upload(client, account, "a.csv", _csv([coffee]))
    second = upload(client, account, "b.csv", _csv([coffee])).json()
    assert second["skippedDuplicates"] == 1  # zweiter, echter Kaffee wird übersprungen
    assert sum(_stored(client).values()) == 1
