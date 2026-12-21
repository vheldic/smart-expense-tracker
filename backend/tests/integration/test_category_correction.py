"""US-03 über HTTP: jede Ausgabenkategorie zuweisbar, nur die Kategorie ändert sich, Summen sofort aktuell.

Phase 4 (AI-generiert aus den Akzeptanzkriterien von US-03): Die vorhandenen Tests weisen jeweils EINE Kategorie zu.
Akzeptanzkriterium 1 lautet aber „jeder Transaktion eine der 10 Kategorien“ – also alle 10, auch für einen Eingang.
"""
from __future__ import annotations

from fastapi.testclient import TestClient

from .conftest import create_account, upload

UNCHANGED = ("id", "accountId", "bookingDate", "amountCents", "counterparty", "description", "importedAt")


def _all(client: TestClient) -> list[dict]:
    return client.get("/api/v1/transactions", params={"limit": 500}).json()["items"]


def _totals(client: TestClient) -> dict[str, int]:
    return {i["category"]: i["totalCents"] for i in client.get("/api/v1/summary/categories").json()["items"]}


def test_every_expense_category_can_be_assigned_and_only_the_category_changes(client: TestClient) -> None:
    giro = create_account(client, "Girokonto")
    assert upload(client, giro, "george-girokonto-2026-10.csv").status_code == 200
    before = next(t for t in _all(client) if t["category"] == "UNKNOWN")
    assignable = [c["id"] for c in client.get("/api/v1/categories").json() if c["assignable"]]
    assert len(assignable) == 10

    for category in assignable:
        response = client.patch(f"/api/v1/transactions/{before['id']}", json={"category": category})
        assert response.status_code == 200, response.text
        after = response.json()
        assert (after["category"], after["categorySource"]) == (category, "manual")
        assert {k: after[k] for k in UNCHANGED} == {k: before[k] for k in UNCHANGED}
        assert after["updatedAt"] >= before["importedAt"]
        # „sofort sichtbar“: Liste und Summen zeigen die neue Kategorie ohne weiteren Schritt.
        listed = next(t for t in _all(client) if t["id"] == before["id"])
        assert listed["category"] == category
        assert category in _totals(client)


def test_income_can_be_corrected_into_an_expense_category(client: TestClient) -> None:
    """Ein Eingang, der eigentlich eine Erstattung ist, wird einer Ausgabenkategorie zugeordnet und mindert sie."""
    giro = create_account(client, "Girokonto")
    assert upload(client, giro, "george-girokonto-2026-10.csv").status_code == 200
    income = next(t for t in _all(client) if t["category"] == "INCOME")
    shopping_before = _totals(client).get("SHOPPING", 0)

    response = client.patch(f"/api/v1/transactions/{income['id']}", json={"category": "SHOPPING"})
    assert response.status_code == 200, response.text
    assert _totals(client).get("SHOPPING", 0) == shopping_before - income["amountCents"]
