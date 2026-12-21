"""Demo-Szenario aus docs/mvp.md Ende-zu-Ende über HTTP (US-01 bis US-05)."""
from __future__ import annotations

from collections import Counter

from .conftest import AppFactory, create_account, upload

GIRO_OCT = "george-girokonto-2026-10.csv"
GIRO_NOV = "george-girokonto-2026-11.csv"
CARD_OCT = "george-kreditkarte-2026-10.xlsx"
OCTOBER = {"dateFrom": "2026-10-01", "dateTo": "2026-10-31"}


def _all(client, **params):
    response = client.get("/api/v1/transactions", params={"limit": 500, **params})
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["total"] == len(body["items"])
    return body["items"]


def test_demo_scenario_end_to_end(make_client: AppFactory) -> None:
    client = make_client()

    # 1. Zwei Konten anlegen, zwei Dateien (CSV + XLSX) importieren.
    giro = create_account(client, "Girokonto Erste Bank")
    card = create_account(client, "Kreditkarte")
    assert [a["name"] for a in client.get("/api/v1/accounts").json()] == ["Girokonto Erste Bank", "Kreditkarte"]

    r1 = upload(client, giro, GIRO_OCT, formatId="george-at")
    assert r1.status_code == 200, r1.text
    assert r1.json() == {"received": 60, "imported": 60, "skippedDuplicates": 0, "unknown": 4}
    r2 = upload(client, card, CARD_OCT)
    assert r2.status_code == 200, r2.text
    assert r2.json() == {"received": 25, "imported": 25, "skippedDuplicates": 0, "unknown": 0}

    # 2. Automatisch kategorisiert, Eingänge als INCOME.
    items = _all(client)
    assert len(items) == 85
    assert Counter(t["accountId"] for t in items) == {giro: 60, card: 25}
    assert all(t["category"] == "INCOME" for t in items if t["categorySource"] == "auto" and t["amountCents"] > 0)
    assert any(t["category"] == "INCOME" for t in items)
    assert all(t["importedAt"].endswith("Z") for t in items)

    # 3. Eine UNKNOWN-Transaktion manuell korrigieren (die vom 27.10. liegt auch im Novemberauszug).
    unknown = _all(client, categories="UNKNOWN")
    assert len(unknown) == 4
    coffee = next(t for t in unknown if "KAFFEEBOHNE" in (t["counterparty"] or ""))
    patched = client.patch(f"/api/v1/transactions/{coffee['id']}", json={"category": "RESTAURANTS_CAFES"})
    assert patched.status_code == 200, patched.text
    assert patched.json()["category"] == "RESTAURANTS_CAFES"
    assert patched.json()["categorySource"] == "manual"
    assert len(_all(client, categories="UNKNOWN")) == 3

    # 4. Auf Oktober filtern, Summen pro Kategorie prüfen (gegen die gefilterte Liste nachgerechnet).
    october = _all(client, **OCTOBER)
    summary = client.get("/api/v1/summary/categories", params=OCTOBER).json()
    expected: dict[str, list[int]] = {}
    for t in october:
        if t["category"] != "INCOME":
            entry = expected.setdefault(t["category"], [0, 0])
            entry[0] -= t["amountCents"]
            entry[1] += 1
    assert {i["category"]: [i["totalCents"], i["transactionCount"]] for i in summary["items"]} == expected
    assert summary["totalCents"] == sum(v[0] for v in expected.values())
    totals = [i["totalCents"] for i in summary["items"]]
    assert totals == sorted(totals, reverse=True)
    assert "INCOME" not in {i["category"] for i in summary["items"]}
    assert expected["UNKNOWN"][1] == 3
    # Konto-Filter: nur Kreditkarte
    card_summary = client.get("/api/v1/summary/categories", params={**OCTOBER, "accountIds": card}).json()
    assert sum(i["transactionCount"] for i in card_summary["items"]) == 25

    # 5. App schließen, neu starten, neuen Auszug importieren: alte Daten da, Überlappung nicht doppelt.
    client.__exit__(None, None, None)
    client = make_client()
    assert len(_all(client)) == 85
    r3 = upload(client, giro, GIRO_NOV)
    assert r3.status_code == 200, r3.text
    assert r3.json()["received"] == 68
    assert r3.json()["imported"] == 59
    assert r3.json()["skippedDuplicates"] == 9
    # Erneuter Import der Oktoberdatei -> nichts Neues.
    r4 = upload(client, giro, GIRO_OCT)
    assert r4.json() == {"received": 60, "imported": 0, "skippedDuplicates": 60, "unknown": 0}
    # Manuelle Kategorie bleibt (ADR-022).
    after = next(t for t in _all(client) if t["id"] == coffee["id"])
    assert (after["category"], after["categorySource"]) == ("RESTAURANTS_CAFES", "manual")
    assert len(_all(client)) == 85 + 59
