# Schritt 0 – Gerüst und Verträge

**Ausgeführt von:** Claude (Orchestrator), sequenziell vor allen Agents
**Datum:** 2026-12-09

## Auftrag
„Wir machen einen Plan, visualisieren ihn und lassen dann Agents bauen, sodass man jeden Arbeitsschritt verfolgen kann.“
Dafür müssen vier Agents parallel arbeiten können. Voraussetzung: feste Schnittstellen, bevor jemand Code schreibt.

## Was angelegt wurde
- `CLAUDE.md` – Regeln für alle Agents: Architekturregeln aus Phase 2 als prüfbare Anweisungen, Zuständigkeiten je Agent, Pflicht zum Protokoll.
- `backend/pyproject.toml` – Abhängigkeiten laut ADR-010, ADR-014, ADR-019; `import-linter` mit drei Verträgen (ADR-017):
  Schichten nur nach innen · Adapter unabhängig voneinander · Domäne/Anwendung ohne FastAPI, Pydantic, sqlite3, cryptography, openpyxl.
- **Verträge:** `domain/categories.py`, `domain/entities.py`, `domain/errors.py`, `application/ports.py`, `application/errors.py`.
- **Stubs mit Signaturen** für Agent A: `domain/categorization.py`, `fingerprint.py`, `query.py`, `accounts.py`.
- `adapters/outbound/parsing/formats/george-at.json` – Importformat als Konfiguration (NFR „neue Formate ohne Codeänderung“).
- `.env.example` – Schlüssel und Pfade nur über Umgebungsvariablen (Kursvorgabe: keine Zugangsdaten im Code).

## Entscheidung: Bankformat George (Erste Bank/Sparkassen)
Die Bankwahl war seit Phase 2 offen (architecture.md 12). Gewählt: **George**, weil Erste Bank/Sparkassen in Österreich
weit verbreitet sind (ADR-020) und George sowohl CSV als auch XLSX exportiert.
Quelle für das Format: Firefly-III-Importkonfiguration für Erste Bank,
https://github.com/firefly-iii/import-configurations/tree/main/at/erstebank – daraus: Trennzeichen `;`, Datum `TT.MM.JJJJ`,
CSV in UTF-16LE, Spalten Buchungsdatum, Valutadatum, Betrag, Partnername, Partner-IBAN, Partner-BIC, …, Buchungstext.
Da Spalten im George-Dialog frei wählbar und sortierbar sind, ordnet der Parser **über Spaltennamen** zu, nicht über Positionen.

**Annahme, die zu prüfen ist:** Die genauen Spaltenüberschriften stammen aus der Firefly-Konfiguration, nicht aus einem eigenen Export.
Sobald jemand aus dem Team einen echten (anonymisierten) George-Export hat, wird das Mapping damit bestätigt.

**Testdaten:** Echte Transaktionen fremder Personen sind personenbezogene Daten (DSGVO) und werden nicht verwendet.
Stattdessen erzeugt Agent C synthetische Daten im echten George-Format mit realen österreichischen Händlernamen.

## Prüfung
- `lint-imports`: 3 Verträge eingehalten.
- Gegenprobe: Ein absichtlich eingefügtes `import sqlite3` bzw. `import fastapi` in `domain/` wird als Verstoß erkannt.
