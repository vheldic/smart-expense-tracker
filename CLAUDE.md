# CLAUDE.md – Regeln für AI-Agents im Smart Expense Tracker

Diese Datei ist der verbindliche Rahmen für jede AI-gestützte Implementierung (ab Phase 3) und Qualitätssicherung (Phase 4).
Quelle der Wahrheit sind `docs/architecture.md` und `docs/adr/`. Bei Widerspruch gilt die Architektur –
Abweichungen nur mit Begründung im eigenen Agent-Log (`docs/agent-log/`).

## Projekt in einem Satz
Lokale Web-App: Kontoauszüge (George-Format CSV/XLSX) importieren, automatisch kategorisieren,
manuell korrigieren, gefiltert auswerten. Daten bleiben verschlüsselt auf dem Rechner.
MVP = US-01 bis US-05 (`docs/mvp.md`), NFR1–NFR4.

## Aufbau
```
backend/
  pyproject.toml                  Abhängigkeiten, pytest, import-linter-Verträge
  src/expense_tracker/
    domain/                       reines Python, keine Fremdbibliotheken
    application/                  Use Cases + Ports (Protocols) + Fehler
    adapters/inbound/http/        FastAPI-Router, Pydantic-Schemas, Fehlerabbildung
    adapters/outbound/persistence SQLite
    adapters/outbound/crypto      AES-256-GCM, HKDF, HMAC, KeyProvider
    adapters/outbound/parsing     CSV/XLSX nach Format-Mapping (formats/*.json)
    adapters/outbound/classification  Händlerverzeichnis (merchants.json)
    bootstrap/                    Konfiguration, Verdrahtung, Start
  tests/                          spiegeln die Paketstruktur
frontend/                         Vue 3 + TypeScript + Vite + PrimeVue
  tests/                          Vitest-Tests, spiegeln src/ (Phase 4)
samples/                          synthetische Beispieldateien im George-Format
docs/agent-log/                   ein Protokoll pro Agent-Lauf
```

## Harte Regeln
1. **Abhängigkeitsregel (ADR-004, ADR-031):** Abhängigkeiten zeigen nur nach innen
   (bootstrap → adapters → application → domain). Adapter importieren sich nicht gegenseitig.
   `domain` und `application` importieren weder FastAPI, Pydantic, sqlite3, cryptography noch openpyxl.
   Prüfung: `cd backend && lint-imports`.
2. **Verträge nicht ändern:** `domain/entities.py`, `domain/categories.py`, `domain/errors.py`,
   `application/ports.py`, `application/errors.py` und die Signaturen in den Stub-Modulen sind
   die Schnittstelle zwischen den Agents. Nur der zuständige Agent füllt die Funktionsrümpfe.
   Braucht ein Agent eine Vertragsänderung, beschreibt er sie im Log statt sie still einzubauen.
3. **Nur im eigenen Bereich arbeiten** (siehe Zuständigkeiten unten). Keine Dateien anderer Agents ändern.
4. **Beträge immer als ganze Cent (`int`)**, negativ = Ausgabe. Nie `float` für Geld.
5. **Keine Geheimnisse im Code.** Schlüssel nur über Umgebungsvariablen (`.env`, siehe `.env.example`).
   Fehlt der Schlüssel, bricht das Backend mit klarer Meldung ab und erzeugt keinen neuen (ADR-018).
6. **Krypto nur über `cryptography`**, keine Eigenbauten: AES-256-GCM, 12-Byte-Zufallsnonce pro Datensatz,
   AAD = `"{tabelle}:{id}"`, HKDF-SHA256 leitet zwei Teilschlüssel ab (enc, dedupe), Fingerabdruck = HMAC-SHA256 hex.
7. **Import ist alles oder nichts (ADR-029):** alle Zeilenfehler sammeln, bei einem Fehler nichts speichern.
8. **Fehler** als RFC-9457 Problem Details mit stabilem `code` aus `docs/architecture.md` 8.8,
   `detail` verständlich auf Deutsch, keine Interna/Stacktraces nach außen.
9. **Netzwerk:** Backend bindet nur an `127.0.0.1`, prüft den Host-Header, kein CORS (ADR-024).
10. **Keine zusätzlichen Bibliotheken** über die in `pyproject.toml` / `frontend/package.json` hinaus,
    außer mit Begründung im Log. Kein pandas.
11. **Online-Quellen** im Code als Kommentar mit exakter URL zitieren (Kursvorgabe).
12. **Kleine Schritte:** erst Tests aus den Akzeptanzkriterien, dann Code, Tests grün halten.
    Python-Stil: Typannotationen, kleine reine Funktionen, deutschsprachige Fehlermeldungen, englische Bezeichner.

## Zuständigkeiten (Phase 3)
| Agent | Bereich (darf ändern) |
|---|---|
| A – Domäne | `domain/categorization.py`, `domain/fingerprint.py`, `domain/query.py`, `domain/accounts.py`, `adapters/outbound/classification/`, `tests/domain/`, `tests/adapters/classification/` |
| B – Speicher | `adapters/outbound/crypto/`, `adapters/outbound/persistence/`, zugehörige Tests |
| C – Import | `adapters/outbound/parsing/`, `samples/`, zugehörige Tests |
| D – Frontend | `frontend/` |
| E – API | `application/use_cases/`, `adapters/inbound/http/`, `bootstrap/`, `tests/application/`, `tests/integration/` |
| F – Review | darf überall Korrekturen machen, jede mit Begründung im Log |
| G – Integration | Fehlerbehebung überall, mit Ursachenanalyse im Log |
| H – Doku | `README.md`, `docs/implementation.md`, `docs/ai-usage.md` |

## Zuständigkeiten (Phase 4)
| Schritt | Bereich (darf ändern) |
|---|---|
| I – Teststrategie und Messung | Testwerkzeuge in `pyproject.toml`, `backend/scripts/mutation_check.py`, Tests überall |
| J – Testgenerierung | `backend/tests/`, Testdaten; Fehlerbehebung im Code mit Begründung im Log |
| K – Frontend-Tests | `frontend/tests/`, `frontend/vitest.config.ts`; Fehlerbehebung im Frontend mit Begründung |
| L – Code-Review | Korrekturen überall, jede mit Fund-Nr. in `docs/code-review.md` |

## Testregeln (Phase 4, siehe `docs/testing.md`)
1. **Tests aus Akzeptanzkriterien und ADRs ableiten.** Erwartung vor dem ersten Lauf festlegen; wird ein Test rot, entscheiden:
   Fehler im Code oder falsche Erwartung – nie die Erwartung still an das Ergebnis anpassen.
2. **Erst roter Test, dann Fix.** Ein Fund zählt erst mit Beleg (Test oder reproduzierbare Probe).
3. **Wirksamkeit prüfen:** neue Tests gegen passende Mutanten laufen lassen
   (`python scripts/mutation_check.py --only M11,M12 --tests tests/…`). Neue kritische Stellen bekommen eine Mutante.
4. **Vor dem Abgleich mit vorhandenen Tests keine neuen schreiben** – keine Masse, nur echte Lücken.
5. **`tests/domain/data/nfr3_holdout.csv` nie zum Anpassen des Händlerverzeichnisses verwenden** (sonst misst er nichts mehr).
6. Abdeckungsschranke (`fail_under`) nur mit Begründung senken. Frontend-Tests laufen in der Zeitzone America/New_York.

## Befehle
```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest                 # Tests
pytest --cov           # mit Abdeckung (Schranke 94 %)
lint-imports           # Schichtenregeln
ruff check src tests   # Stil
python scripts/mutation_check.py [--frontend]   # Mutationsanalyse

cd ../frontend
npm test               # Vitest
npm run build          # vue-tsc (inkl. tests/) + Build
```

## Git-Konventionen
- **Commit-Nachrichten auf Englisch**, kurz, im Imperativ, ohne Präfix wie `feat:` – wie die bisherigen Team-Commits
  (z. B. „Add …“, „Fix …“, „Split …“). Agent-Schritte tragen das Kürzel `[Agent X]` am Ende der ersten Zeile.
- Nicht direkt auf `main` arbeiten: neue Arbeit auf einem Branch (`feature/…`, `fix/…`), Merge über Pull Request.
- Dokumentation (`docs/`, `README.md`) bleibt auf Deutsch.

## Agent-Log (Pflicht)
Jeder Agent legt `docs/agent-log/<Buchstabe>-<thema>.md` an mit:
Auftrag (Prompt, gekürzt) · Was gebaut wurde · Entscheidungen · **Was nicht auf Anhieb funktionierte und wie es behoben wurde** ·
Abweichungen von der Architektur · Testergebnis (Anzahl Tests, grün/rot).
