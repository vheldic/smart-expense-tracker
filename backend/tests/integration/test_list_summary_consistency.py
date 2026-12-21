"""US-04: Liste, Seitenbildung und Summen passen für JEDE Filterkombination zusammen (Integration über HTTP).

Phase 4 (AI-generiert, eigenschaftsbasiert): Bisher prüfte der Demo-Test genau einen Filter (Oktober). Hier werden
60 zufällige, aber reproduzierbare (fester Seed) Kombinationen aus Kategorien, Konten, Zeitraum, Sortierung und
Seitengröße gegen ein unabhängiges Orakel geprüft: Das Orakel filtert die vollständige Liste im Test selbst.

Eigenschaften:
1. Die Seiten ergeben lückenlos und ohne Doppelte genau die gefilterten Transaktionen (stabile Sortierung).
2. Die Sortierung stimmt über Seitengrenzen hinweg.
3. Die Summenkarte entspricht der Liste: je Kategorie Summe und Anzahl, ohne INCOME, absteigend.
"""
from __future__ import annotations

import random
from datetime import date, timedelta
from typing import Any

from fastapi.testclient import TestClient

from .conftest import AppFactory, create_account, upload

SEED = 20261209
ROUNDS = 60
CATEGORY_IDS = [
    "GROCERIES", "RESTAURANTS_CAFES", "TRANSPORT", "HOUSING_UTILITIES", "INSURANCE", "SHOPPING",
    "ENTERTAINMENT_LEISURE", "HEALTH_PHARMACY", "SUBSCRIPTIONS_DIGITAL", "CASH_FINANCIAL", "INCOME", "UNKNOWN",
]
SORTS = {
    "-bookingDate": lambda t: (-date.fromisoformat(t["bookingDate"]).toordinal(),),
    "bookingDate": lambda t: (date.fromisoformat(t["bookingDate"]).toordinal(),),
    "amountCents": lambda t: (t["amountCents"],),
    "-amountCents": lambda t: (-t["amountCents"],),
}


def _fetch_pages(client: TestClient, params: dict[str, Any], page_size: int) -> tuple[list[dict], int]:
    items: list[dict] = []
    offset, total = 0, None
    while total is None or offset < total:
        response = client.get("/api/v1/transactions", params={**params, "limit": page_size, "offset": offset})
        assert response.status_code == 200, response.text
        body = response.json()
        assert total is None or body["total"] == total, "Gesamtzahl ändert sich zwischen Seiten"
        total = body["total"]
        items.extend(body["items"])
        offset += page_size
        if not body["items"]:
            break
    return items, total or 0


def _random_filter(rng: random.Random, accounts: list[str]) -> dict[str, Any]:
    params: dict[str, Any] = {}
    if rng.random() < 0.6:
        params["categories"] = rng.sample(CATEGORY_IDS, rng.randint(1, 3))
    if rng.random() < 0.4:
        params["accountIds"] = rng.sample(accounts, rng.randint(1, len(accounts)))
    start = date(2026, 9, 25)
    if rng.random() < 0.6:
        params["dateFrom"] = (start + timedelta(days=rng.randint(0, 60))).isoformat()
    if rng.random() < 0.6:
        lower = date.fromisoformat(params.get("dateFrom", start.isoformat()))
        params["dateTo"] = (lower + timedelta(days=rng.randint(0, 40))).isoformat()
    return params


def _oracle(everything: list[dict], params: dict[str, Any]) -> list[dict]:
    def keep(t: dict) -> bool:
        return (
            ("categories" not in params or t["category"] in params["categories"])
            and ("accountIds" not in params or t["accountId"] in params["accountIds"])
            and ("dateFrom" not in params or t["bookingDate"] >= params["dateFrom"])
            and ("dateTo" not in params or t["bookingDate"] <= params["dateTo"])
        )

    return [t for t in everything if keep(t)]


def test_list_pages_and_summary_agree_for_random_filters(make_client: AppFactory) -> None:
    client = make_client()
    giro = create_account(client, "Girokonto")
    card = create_account(client, "Kreditkarte")
    for account, sample in ((giro, "george-girokonto-2026-10.csv"), (giro, "george-girokonto-2026-11.csv"),
                            (card, "george-kreditkarte-2026-10.xlsx")):
        assert upload(client, account, sample).status_code == 200
    everything, total = _fetch_pages(client, {}, 500)
    assert total == len(everything) == 144

    rng = random.Random(SEED)
    for round_no in range(ROUNDS):
        params = _random_filter(rng, [giro, card])
        sort = rng.choice(list(SORTS))
        page_size = rng.randint(7, 60)
        context = f"Runde {round_no}: {params}, sort={sort}, limit={page_size}"

        items, total = _fetch_pages(client, {**params, "sort": sort}, page_size)
        ids = [t["id"] for t in items]
        assert len(ids) == len(set(ids)) == total, f"Doppelte oder fehlende Einträge über Seiten – {context}"
        assert set(ids) == {t["id"] for t in _oracle(everything, params)}, context
        keys = [SORTS[sort](t) for t in items]
        assert keys == sorted(keys), f"Sortierung über Seitengrenzen falsch – {context}"

        summary = client.get("/api/v1/summary/categories", params=params).json()
        expected: dict[str, list[int]] = {}
        for t in items:
            if t["category"] != "INCOME":
                entry = expected.setdefault(t["category"], [0, 0])
                entry[0] -= t["amountCents"]
                entry[1] += 1
        got = {i["category"]: [i["totalCents"], i["transactionCount"]] for i in summary["items"]}
        assert got == expected, context
        assert summary["totalCents"] == sum(v[0] for v in expected.values()), context
        totals = [i["totalCents"] for i in summary["items"]]
        assert totals == sorted(totals, reverse=True), context
