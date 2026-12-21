# Agent E – Use Cases, HTTP-API, Verdrahtung

**Ausgeführt von:** Claude (Subagent „Agent E“), nach bzw. parallel zu den Agents A–D
**Datum:** 2026-12-09

## Auftrag (gekürzt)
Use Cases in `application/use_cases/` (Konten, Import nach 9.2/9.3, Liste, Kategorie ändern, Summen, Referenzdaten) mit Ports
per Konstruktor; FastAPI-Adapter `adapters/inbound/http/` mit `create_app(…)`, Routen unter `/api/v1` und `GET /health`,
camelCase-Schemas nach architecture.md 8, zentrale Fehlerabbildung auf RFC-9457 (8.8), Upload-Limit ohne unbegrenztes Lesen,
Host-Prüfung, kein CORS, Auslieferung von `frontend/dist`; `bootstrap/` (Konfiguration inkl. `.env`, Verdrahtung, `run()`,
Abbruch bei fehlendem/falschem Schlüssel, `keygen`); Tests mit Fakes und Ende-zu-Ende (Demo-Szenario, alle Fehlercodes,
Sicherheit, Neustart, NFR1); OpenAPI-Export nach `docs/openapi.json`; Protokoll.

## Was gebaut wurde
| Datei | Inhalt |
|---|---|
| `application/use_cases/accounts.py` | `CreateAccount` (validiert über `validate_account_name`, Eindeutigkeit über `account_name_key` → `AccountNameTaken`), `ListAccounts` |
| `application/use_cases/import_transactions.py` | `ImportTransactions` + `ImportResult`: Konto prüfen → `parse` (ImportFailed wird durchgereicht) → Vorkommens-Nr. + Fingerabdrücke → vorhandene überspringen → `categorize` → `add_transactions` (atomar, nur wenn etwas neu ist) → received/imported/skippedDuplicates/unknown |
| `application/use_cases/categories.py` | `ChangeCategory`: nur zuweisbare Kategorien (`CategoryNotAssignable`), setzt `MANUAL` + `updated_at` |
| `application/use_cases/queries.py` | `ListTransactions` (Filter → Sortierung → Seiten aus der Domäne; `ValueError` von `paginate` → `DomainError`/VALIDATION_ERROR), `SummarizeByCategory` (gleicher Filter) |
| `application/use_cases/reference_data.py` | `ListCategories` (`CategoryInfo` mit label/kind/assignable), `ListImportFormats` (vom Parser) |
| `adapters/outbound/system/` | `SystemClock` (UTC, auf Sekunden gekürzt), `Uuid4Generator` – Ports `Clock`/`IdGenerator`. In `pyproject.toml` zur Unabhängigkeitsliste von import-linter ergänzt |
| `adapters/inbound/http/dependencies.py` | `ApiDependencies`: Use Cases, `schema_version`, `max_upload_bytes`, `frontend_dist`, `on_shutdown` |
| `adapters/inbound/http/schemas.py` | Pydantic-Modelle mit `alias_generator=to_camel`; Zeitstempel immer `…Z` |
| `adapters/inbound/http/problems.py` | Status-Mapping **über `code`** (nicht Klasse), Handler für `ApplicationError`, `DomainError`, `RequestValidationError` (deutsche Meldungen pro Pydantic-Fehlertyp, `errors[]` mit `field`), Starlette-404/405, unerwartete Exceptions (nur Server-Log) |
| `adapters/inbound/http/middleware.py` | `HostCheckMiddleware` (nur `127.0.0.1`/`localhost`, mit/ohne Port), `UploadLimitMiddleware` (Content-Length-Vorabprüfung, sonst Body in Chunks zählen und bei Überschreitung abbrechen) |
| `adapters/inbound/http/routes.py` | alle 9 Endpunkte aus 8.2; Datei wird im Endpunkt zusätzlich in 64-KB-Chunks mit exaktem Limit gelesen; Import läuft im Threadpool |
| `adapters/inbound/http/app.py` | `create_app(deps)`: Lifespan ruft `on_shutdown` (→ `SqliteRepository.close()`), keine CORS-Middleware, `/` → `index.html`, `/assets` statisch, OpenAPI unter `/api/v1/openapi.json` |
| `bootstrap/config.py` | `Settings`, eigener kleiner `.env`-Parser (keine neue Abhängigkeit), `load_environment`, `load_settings` (Host nur 127.0.0.1/localhost, Port/MB geprüft) |
| `bootstrap/container.py` | `build_container(settings, environ)`: Cipher, Repository, Händlerverzeichnis (einmal, beim Start geladen), Parser, Use Cases |
| `bootstrap/main.py` | `run()` (Einstiegspunkt `expense-tracker`), `build_app()`; Abbruch mit deutscher Meldung und Exit-Code 2 |
| `bootstrap/keygen.py` | `python -m expense_tracker.bootstrap.keygen` gibt einen Base64-Schlüssel (32 Byte, `secrets`) aus, speichert nichts |
| `backend/scripts/export_openapi.py` | schreibt `docs/openapi.json` (App mit Wegwerf-Schlüssel und temporärer DB) |
| `docs/openapi.json` | exportierter Vertrag |
| `tests/application/` | `fakes.py` (In-Memory-Ports), `test_use_cases.py` (25 Tests) |
| `tests/integration/` | `conftest.py`, `test_demo_scenario.py`, `test_api_errors.py`, `test_api_security_and_shell.py`, `test_bootstrap.py`, `test_nfr1_performance.py` (73 Tests) |

## Konfiguration (`.env`)
Gelesen wird ohne Zusatzbibliothek: `./.env` (Arbeitsverzeichnis), dann `backend/.env`, dann `<repo>/.env`. Echte Umgebungsvariablen
haben Vorrang, eine früher gefundene Datei vor einer späteren. Ein relativer `SET_DB_PATH` aus einer `.env` gilt relativ zu deren Ordner
(sonst zum Arbeitsverzeichnis) – so landet die DB nicht je nach Startordner woanders. Zusätzliche, optionale Variable
`SET_FRONTEND_DIST` (Standard `<repo>/frontend/dist`). Werte werden nicht in `os.environ` geschrieben, sondern als Mapping an
`EnvKeyProvider(environ=…)` übergeben.

## Entscheidungen
- **Status über `code`:** Eine Tabelle `code → (Status, Titel)` (8.8). Damit funktionieren auch `ImportFailed("VALIDATION_ERROR")`
  (unbekannte formatId) und `ImportFailed("FILE_TOO_LARGE")` (> 100 000 Zeilen) des Parsers (Hinweis Agent C / Orchestrator).
- **`INTERNAL_ERROR` ohne Interna:** Auch bei `ApplicationError`s mit Code `INTERNAL_ERROR` (z. B. `DecryptionError` zur Laufzeit,
  `DuplicateFingerprintError`) geht nur eine allgemeine deutsche Meldung hinaus; die eigentliche Meldung steht im Server-Log.
- **Upload-Limit in zwei Stufen:** FastAPI wandelt Ausnahmen beim Lesen des Formulars in ein pauschales HTTP 400 um
  (`fastapi/routing.py`, „There was an error parsing the body“). Eine Ausnahme aus einem gezählten `receive` hätte also kein 413
  ergeben. Deshalb liest die reine ASGI-Middleware den Body für `POST /api/v1/imports` selbst in Chunks (Limit + 64 KB Spielraum
  für Multipart-Rahmen), bricht beim Überschreiten mit 413 ab und spielt ihn sonst der App wieder zu. `Content-Length` über dem
  Limit wird sofort, ohne Lesen, abgelehnt. Der Endpunkt prüft die Datei selbst exakt. Der Speicher ist dadurch auf ≈ Limit begrenzt.
- **Ungültige UUID** in `PATCH /transactions/{id}` bzw. im Formularfeld `accountId` → 404 (`TRANSACTION_NOT_FOUND`/`ACCOUNT_NOT_FOUND`)
  statt 422: aus Sicht der Nutzer:innen ist das „gibt es nicht“. Ungültige IDs im Filter `accountIds` → 422 `VALIDATION_ERROR`.
- **`dateFrom > dateTo`** → 422 `VALIDATION_ERROR` („Das Startdatum … liegt nach dem Enddatum“), statt still leer zu liefern.
- **Fehlender `categories`-Parameter → `None`** (Hinweis Agent A); wiederholbare Parameter als `list[...] | None = Query(None)`.
- **Keine Swagger-UI/ReDoc:** Beide laden Skripte aus einem CDN. Das OpenAPI-JSON liegt unter `/api/v1/openapi.json` und in `docs/openapi.json`.
- **`/health`** = `{"status": "ok", "schemaVersion": "1"}` (Version aus `SCHEMA_VERSION` des Persistence-Adapters).
- **Zeitstempel** werden von `SystemClock` auf ganze Sekunden gekürzt, damit die API exakt das Format `2026-11-15T09:30:00Z` liefert.
- **Konten-Liste** nach `created_at` sortiert (stabil, entspricht der Anlagereihenfolge).
- **Händlerverzeichnis** wird in `build_container` sofort geladen, damit ein kaputtes `merchants.json` den Start verhindert statt den ersten Import.

## Was nicht auf Anhieb funktionierte und wie es behoben wurde
1. **`lint-imports: command not found`** beim ersten Prüflauf: Die venv war in diesem Shell-Aufruf nicht aktiviert (Shell-Zustand bleibt
   zwischen meinen Befehlen nicht erhalten). Mit `source …/venv/bin/activate` im selben Befehl erneut ausgeführt → 3 Verträge eingehalten.
2. **Ruff `I001`** in `use_cases/__init__.py` und `import_transactions.py` (zu lange Importzeilen, nicht umgebrochen) und **`UP012`**
   in einem Test (`"…".encode()` statt Bytes-Literal). Mit `ruff check --fix` behoben, Änderungen geprüft (rein formal).
3. **Selbsttest „alle Codes aus 8.8 kommen vor“ schlug fehl** (`IMPORT_MISSING_COLUMNS`): Er suchte nach dem Muster `"CODE")`, im Test
   stand der Code aber vor einem Zeilenumbruch. Der Test war zu spröde; jetzt zählt er nur, dass jeder Code mindestens zweimal
   (Liste + Erwartung) im Modul steht. Im selben Durchgang einen halbfertigen Test mit einem leeren, ungenutzten ZIP-Puffer ersetzt
   durch einen echten Test („XLSX-Inhalt mit Endung .csv wird importiert“).
4. **Pfadparameter hieß im OpenAPI-Dokument `{transaction_id}`** statt `{id}` wie in architecture.md 8.2 – erst beim Durchsehen des
   exportierten `openapi.json` bemerkt. Behoben mit `Path(alias="id")`; Test auf `/api/v1/transactions/{id}` angepasst.
5. **Grenze des Tests „Upload ohne Content-Length“:** Der Starlette-`TestClient` liest einen Generator-Body vorab komplett
   (`request.read()`) und schickt ihn in einer ASGI-Nachricht. Der Test prüft damit den Zweig „kein Content-Length → zählen und abbrechen“,
   aber nicht echtes Streaming in vielen Stücken. Das ist beim Testen aufgefallen und hier dokumentiert, nicht behoben.
   Die Zähllogik ist trotzdem stückweise geschrieben.

Der Demo-Szenario-Test lief beim ersten Lauf grün, ebenso die Use-Case-Tests.

## Abweichungen von der Architektur / Ergänzungen
- **Zusätzliche Fehlercodes außerhalb von 8.8:** `HOST_NOT_ALLOWED` (400, Host-Prüfung), `NOT_FOUND` (404, unbekannter Pfad),
  `METHOD_NOT_ALLOWED` (405). 8.8 regelt diese Fälle nicht; ohne sie kämen Starlette-Klartext-Antworten statt Problem Details.
  Das Frontend sieht sie im Normalbetrieb nicht.
- **422 bei `dateFrom > dateTo`** (siehe Entscheidungen) – in 8.4 nicht geregelt.
- **Neues Adapterpaket `adapters/outbound/system/`** für `Clock`/`IdGenerator` (9.4: „Weitere Hilfsschnittstellen ergeben sich bei der Umsetzung“),
  in der import-linter-Unabhängigkeitsliste ergänzt.
- **Neue optionale Variable `SET_FRONTEND_DIST`**; `.env.example` liegt nicht in meinem Bereich und wurde nicht geändert.
- **Verträge unverändert** (`domain/`, `application/ports.py`, `application/errors.py`). `ListTransactions` wirft bei ungültigem
  limit/offset die Basisklasse `DomainError` (Code `VALIDATION_ERROR`). Eine eigene Klasse wäre schöner, bräuchte aber eine Vertragsänderung.

## Hinweise / Funde in Code anderer Agents (nur gemeldet, nicht geändert)
- **B:** `DuplicateFingerprintError` hat Code `INTERNAL_ERROR` → bei einem echten Wettlauf zweier gleichzeitiger Importe bekommt der
  Nutzer 500 „unerwarteter Fehler“. Ein eigener Code (z. B. `IMPORT_CONFLICT`, 409) bräuchte eine Vertragsänderung (Wunsch von B bestätigt).
- **B:** Die Meldung von `MissingKeyError` empfiehlt `python -c "import os,base64…"`. Jetzt gibt es auch `python -m expense_tracker.bootstrap.keygen`;
  der Text könnte darauf verweisen.
- **Umgebung:** Starlette meldet `StarletteDeprecationWarning: Using httpx with starlette.testclient is deprecated; install httpx2`.
  Betrifft die Dev-Abhängigkeiten (pyproject), keine Funktion.
- **D:** `Health.schemaVersion` ist als `number | string` typisiert; das Backend liefert einen String (`"1"`). Passt.

## Testergebnis
- `pytest` (gesamte Suite): **376 Tests, alle grün** (davon 25 in `tests/application`, 73 in `tests/integration`).
- `lint-imports`: 3 Verträge eingehalten. `ruff check src tests scripts`: keine Funde.
- Echter Start: `SET_MASTER_KEY=$(python -m expense_tracker.bootstrap.keygen) SET_DB_PATH=/tmp/x.db expense-tracker` →
  `/health` 200 `{"status":"ok","schemaVersion":"1"}`, `/api/v1/categories` 200, `/` liefert das gebaute Frontend, `/assets/index-*.js` 200,
  fremder Host → 400 Problem Details, Konto anlegen + Import der Oktober-CSV per `curl` → `{"received":60,"imported":60,"skippedDuplicates":0,"unknown":4}`;
  Beenden sauber („Application shutdown complete“).
- Start ohne Schlüssel: „Start abgebrochen: Kein Schlüssel gefunden: …“, **Exit-Code 2**, keine DB-Datei angelegt.
  Falscher Schlüssel: „…passt nicht zu dieser Datenbank…“, Exit 2. `SET_HOST=0.0.0.0`: Abbruch, Exit 2.

## NFR1-Messung
`tests/integration/test_nfr1_performance.py`: Import von `samples/benchmark-1000.csv` über HTTP (Multipart, echter Parser, echte
Kategorisierung, AES-GCM, SQLite) + `GET /transactions?limit=500` + `GET /summary/categories`:
**gesamt 0,272 s** (Import 0,227 s, Liste 0,027 s, Summen 0,018 s) – Grenze 10 s. Ein Cache nach ADR-032 ist nicht nötig.
(Container, Python 3.13, FastAPI 0.166, ein Lauf; Wert wird bei jedem Testlauf ins Log geschrieben.)

## Startbefehl
```bash
cd backend && source .venv/bin/activate
python -m expense_tracker.bootstrap.keygen      # Schlüssel erzeugen, in .env als SET_MASTER_KEY eintragen
expense-tracker                                  # http://127.0.0.1:8000/
python scripts/export_openapi.py                 # docs/openapi.json neu erzeugen
```
