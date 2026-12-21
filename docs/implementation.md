# Implementierung – Smart Expense Tracker (Phase 3)

Dieses Dokument beschreibt, wie das MVP umgesetzt ist, welche technischen Entscheidungen bei der Implementierung getroffen wurden und wo sie von der Architektur aus Phase 2 abweichen. Grundlage sind [`architecture.md`](architecture.md), die [ADRs](adr/README.md) und die Protokolle der AI-Agents in [`agent-log/`](agent-log/README.md). Wie AI eingesetzt wurde, steht in [`ai-usage.md`](ai-usage.md#phase-3--ai-assisted-implementation).

Umfang: US-01 bis US-05 und NFR1 bis NFR4 (siehe [`mvp.md`](mvp.md)). Stand: Commit `c374189` (Agent G).

## 1. Projektstruktur

```
backend/
  pyproject.toml                      Abhängigkeiten, pytest, ruff, import-linter-Verträge
  scripts/export_openapi.py           erzeugt docs/openapi.json
  src/expense_tracker/
    domain/                           reines Python: Entitäten, Kategorien, Fachregeln
    application/                      Ports (ports.py), Fehler (errors.py), use_cases/
    adapters/inbound/http/            FastAPI: app, routes, schemas, problems, middleware
    adapters/outbound/persistence/    SQLite-Repository (verschlüsselte Datensätze)
    adapters/outbound/crypto/         AES-256-GCM, HKDF, HMAC, Schlüsselquelle
    adapters/outbound/parsing/        CSV/XLSX nach Format-Mapping (formats/george-at.json)
    adapters/outbound/classification/ Händlerverzeichnis (merchants.json, 307 Einträge)
    adapters/outbound/system/         Uhr und ID-Erzeugung
    bootstrap/                        Konfiguration (.env), Verdrahtung, Start, keygen
  tests/                              spiegelt die Paketstruktur, plus integration/
frontend/src/                         Vue 3 + TypeScript: App.vue, components/, api/, composables/
samples/                              synthetische George-Dateien + Generator
docs/agent-log/                       ein Protokoll pro Agent-Lauf
```

Größe: ca. 3 250 Zeilen Python in `backend/src`, 457 Tests.

## 2. Schichten und Abhängigkeitsregel

Die vier Schichten aus architecture.md 9.1 (`domain` ← `application` ← `adapters` ← `bootstrap`) sind als Python-Pakete umgesetzt. Die Regel „Abhängigkeiten nur nach innen“ wird nicht nur per Konvention eingehalten, sondern mit `import-linter` geprüft (ADR-017). In [`backend/pyproject.toml`](../backend/pyproject.toml) stehen drei Verträge:

| Vertrag | Typ | Prüft |
|---|---|---|
| Clean Architecture: Abhängigkeiten nur nach innen | `layers` | `bootstrap` → `adapters` → `application` → `domain`, nie umgekehrt |
| Adapter kennen sich nicht gegenseitig | `independence` | `http`, `persistence`, `crypto`, `parsing`, `classification`, `system` importieren einander nicht |
| Domäne und Anwendung ohne Frameworks und Treiber | `forbidden` | `domain`/`application` importieren weder `fastapi`, `pydantic`, `starlette`, `sqlite3`, `cryptography`, `openpyxl` noch `charset_normalizer` |

Prüfung: `cd backend && lint-imports` → „Contracts: 3 kept, 0 broken“. Die Gegenprobe (ein eingefügtes `import sqlite3` in `domain/`) wurde in Schritt 0 als Verstoß erkannt ([`0-geruest.md`](agent-log/0-geruest.md)).

Folgen im Code:
- Der Persistence-Adapter bekommt die Verschlüsselung über den Port `Cipher`, nicht per Import des Crypto-Adapters.
- Die Anwendungsschicht kennt `sqlite3.IntegrityError` nicht. Der Adapter übersetzt ihn deshalb in einen eigenen Fehler (`DuplicateFingerprintError` → `ImportConflict`, siehe 7).
- Zusammengesetzt wird alles nur in [`bootstrap/container.py`](../backend/src/expense_tracker/bootstrap/container.py).

Ports ([`application/ports.py`](../backend/src/expense_tracker/application/ports.py)): `Repository`, `FileParser`, `Cipher`, `KeyProvider`, `MerchantDirectory` sowie die Hilfsports `Clock` und `IdGenerator`.

## 3. Ablauf eines Imports

`POST /api/v1/imports` (Multipart: `accountId`, `formatId`, `file`) durchläuft folgende Module:

1. **`adapters/inbound/http/middleware.py`** – `HostCheckMiddleware` lässt nur `Host: 127.0.0.1`/`localhost` (mit optionalem Port) durch. `UploadLimitMiddleware` lehnt einen zu großen Body mit 413 ab, bevor FastAPI das Formular liest.
2. **`adapters/inbound/http/routes.py`** – liest die Datei in 64-KB-Stücken mit exaktem Limit und ruft den Use Case im Threadpool auf.
3. **`application/use_cases/import_transactions.py`** – `ImportTransactions.execute` mit den fünf Schritten aus architecture.md 9.3:
   1. Konto prüfen (`ACCOUNT_NOT_FOUND`), Datei über den Port `FileParser` lesen.
   2. Vorkommens-Nummern (`domain/fingerprint.py`: `occurrence_numbers`) und Fingerabdrücke berechnen (`Cipher.fingerprint`), bereits vorhandene über `Repository.existing_fingerprints` überspringen.
   3. Neue Zeilen kategorisieren (`domain/categorization.py`: `categorize`).
   4. Alle neuen Transaktionen mit `Repository.add_transactions` in einer DB-Transaktion speichern.
   5. Ergebnis `received` / `imported` / `skippedDuplicates` / `unknown` zurückgeben.
4. **`adapters/outbound/parsing/`** – `readers.py` erkennt Dateityp (Endung + Magic Bytes), Kodierung (BOM, UTF-16, Liste aus der Format-JSON, `charset_normalizer`) und Trennzeichen; `mapped_file_parser.py` ordnet Spalten **über ihre Namen** zu und sammelt **alle** Zeilenfehler; `values.py` wandelt Beträge über `Decimal` in ganze Cent und Datumswerte um. Ein Fehler in einer Zeile → `ImportFailed("IMPORT_INVALID_ROWS")` mit allen Zeilen, nichts wird gespeichert (ADR-029).
5. **`adapters/outbound/persistence/sqlite_repository.py`** – verschlüsselt jeden Datensatz und schreibt mit `BEGIN IMMEDIATE` … `COMMIT`, bei Fehler `ROLLBACK`.

Der Use Case fasst vorhandene Transaktionen nicht an. Deshalb bleibt eine manuell korrigierte Kategorie bei einem Re-Import erhalten (ADR-022).

## 4. Verschlüsselung

Datei: [`adapters/outbound/crypto/aes_gcm.py`](../backend/src/expense_tracker/adapters/outbound/crypto/aes_gcm.py), Schlüsselquelle in `key_provider.py`.

- **Hauptschlüssel** aus `SET_MASTER_KEY`: strikt Base64-dekodiert, genau 32 Byte. Fehlt er oder ist er ungültig → `MissingKeyError`. Die App erzeugt nie selbst einen Schlüssel (ADR-018).
- **HKDF-SHA256** leitet daraus zwei unabhängige Teilschlüssel ab: `info=b"set/enc/v1"` (Verschlüsselung) und `b"set/dedupe/v1"` (Fingerabdruck). Die Version im `info` erlaubt später neue Schlüssel, z. B. bei einer Passphrase (US-09).
- **AES-256-GCM** pro Datensatz, 12-Byte-Nonce aus `os.urandom` bei **jeder** Verschlüsselung (auch bei Änderungen), **AAD = `"{tabelle}:{id}"`**. Dadurch fällt auf, wenn ein Chiffrat in eine andere Zeile kopiert wird (Test `test_swapped_ciphertext_between_records_is_detected`).
- **Fingerabdruck** = HMAC-SHA256 (hex) über `konto|datum|cent|normalisierter text|vorkommens-nr.` (ADR-021, ADR-027). Er steht unverschlüsselt in der Spalte `dedupe_key` mit UNIQUE-Index, verrät aber ohne Schlüssel nichts über den Inhalt.
- **`key_check`** ([`sqlite_repository.py`](../backend/src/expense_tracker/adapters/outbound/persistence/sqlite_repository.py)): Beim ersten Start wird ein bekannter Klartext verschlüsselt in `meta` gespeichert; bei jedem weiteren Start entschlüsselt. Ein falscher Schlüssel bricht den Start sofort ab, statt erst beim Lesen der ersten Transaktion.
- Gespeichert werden nur `id`, `dedupe_key`, `nonce`, `ciphertext`. Ein Test prüft, dass kein Klartext in `expenses.db*` steht (inkl. WAL-Datei).

## 5. Kategorisierung

Dateien: [`domain/categorization.py`](../backend/src/expense_tracker/domain/categorization.py), Verzeichnis [`adapters/outbound/classification/merchants.json`](../backend/src/expense_tracker/adapters/outbound/classification/merchants.json).

Reihenfolge der Regeln:
1. Betrag > 0 **und** Gehalts-Stichwort (Gehalt, Lohn, Pension, Familienbeihilfe …) → `INCOME` (sonst würde das Gehalt von SPAR als Groceries zählen).
2. Treffer im Händlerverzeichnis → Kategorie des Händlers, Herkunft `rule` – auch bei positivem Betrag (Rückerstattung mindert die Ausgaben).
3. Kein Treffer: Betrag > 0 → `INCOME`, sonst `UNKNOWN`.

Matching:
- Text = Partnername + Buchungstext, normalisiert (NFKC, casefold, ä/ö/ü → ae/oe/ue nur für den Vergleich).
- **Wortgrenzen** per Lookaround `(?<![^\W_])…(?![^\W_])`: „spar“ trifft nicht „Sparkasse“ oder „Interspar“. `*` am Rand eines Musters hebt die Grenze auf (deutsche Komposita: `*apotheke`).
- Mehrere Treffer: längstes Muster gewinnt, dann früheste Fundstelle, dann alphabetisch – unabhängig von der Reihenfolge in der JSON.
- **`~`-Kontextregel** (Review F, Fund F1): 14 Händlernamen, die auch Familiennamen sind (`~hofer`, `~penny`, `~zara`, `~thalia` …), treffen nur mit Händlerkontext: Partnername ist nur der Name (ggf. mit Filialnummer), Kartenzahlungs-Hinweis (`POS`, `K1`–`K9`, „Kartenzahlung“), Rechtsform (`GmbH`, `AG`, `KG` …) oder ein Zusatz direkt nach dem Namen („DANKT“, „FIL.“, „.com“). Sonst wird die Überweisung an „Maria Hofer“ nicht mehr zu Groceries.

Ergebnis NFR3: **71/77 = 92,2 %** auf dem gelabelten Datensatz `backend/tests/domain/data/nfr3_labeled.csv` (Anforderung ≥ 80 %). Die 6 Fehlschläge sind 5 Händler, die nicht im Verzeichnis stehen, und „GOOGLE *YOUTUBEPREMIUM“.

## 6. Fehlerbehandlung

Datei: [`adapters/inbound/http/problems.py`](../backend/src/expense_tracker/adapters/inbound/http/problems.py).

- Alle Fehler als **RFC 9457 Problem Details** (`application/problem+json`) mit stabilem `code`, deutschem `detail` und bei Importfehlern `errors[]` mit `row`, `field`, `message`.
- Der HTTP-Status wird **über den `code`** bestimmt, nicht über die Exception-Klasse (Tabelle architecture.md 8.8). So kann der Parser denselben Fehlertyp `ImportFailed` mit `VALIDATION_ERROR` (422) oder `FILE_TOO_LARGE` (413) werfen.
- `INTERNAL_ERROR` (500) liefert nur eine allgemeine Meldung; Details stehen nur im Server-Log.
- Ergänzte Codes gegenüber 8.8: `IMPORT_CONFLICT` (409), `HOST_NOT_ALLOWED` (400), `NOT_FOUND` (404), `METHOD_NOT_ALLOWED` (405).
- Pydantic-Validierungsfehler werden in deutsche Meldungen mit `VALIDATION_ERROR` übersetzt.
- Konfigurationsfehler beim Start (fehlender/falscher Schlüssel, `SET_HOST=0.0.0.0`, unlesbare `.env`) → „Start abgebrochen: …“ auf stderr, Exit-Code 2, kein Traceback ([`bootstrap/main.py`](../backend/src/expense_tracker/bootstrap/main.py)).

## 7. Frontend

Einseitige Vue-3-App ([`frontend/src/`](../frontend/src/)), wird nach `npm run build` vom Backend unter `/` ausgeliefert.

| Datei | Aufgabe |
|---|---|
| `App.vue` | Seitenaufbau, Statuszeile, lädt Liste und Summen mit **demselben** Filterobjekt, PATCH-Ablauf, Toasts, leerer Zustand |
| `components/ImportPanel.vue` | Konto wählen/anlegen, Datei wählen, Importieren, Ergebniszeile |
| `components/CreateAccountDialog.vue` | Konto anlegen, 409 → „Name bereits vergeben.“ |
| `components/FilterBar.vue` | Kategorien, Konten, Zeitraum, „Nur nicht erkannte“, Zurücksetzen |
| `components/CategorySummary.vue` | Summen aus `GET /summary/categories` (keine eigene Rechnung) |
| `components/TransactionTable.vue` | Serverseitig paginierte Tabelle, Kategorie-Korrektur pro Zeile, UNKNOWN hervorgehoben |
| `components/ProblemMessage.vue` | Anzeige von Problem Details inkl. Zeilenfehlern |
| `api/client.ts`, `api/types.ts` | Handgeschriebener, typisierter `fetch`-Client nach architecture.md 8 |
| `composables/useReferenceData.ts` | Kategorien, Konten, Formate, Backend-Status als gemeinsamer Zustand |
| `format.ts`, `locale-de.ts` | Formatierung (Cent → €, Datum ohne UTC-Verschiebung), deutsche Beschriftungen |

Das Frontend enthält keine Fachlogik und kein `v-html`; Serverdaten werden nur per Text-Interpolation angezeigt.

## 8. Tests und Messwerte

`cd backend && pytest` → **457 passed** (Stand Commit `c374189`, Python 3.13; im frischen Klon mit Python 3.11 ebenfalls 457).

| Bereich | Ordner | Tests |
|---|---|---|
| Domäne (Kategorisierung, Fingerabdruck, Filter/Summen, Konten, NFR3) | `tests/domain` | 122 |
| Händlerverzeichnis | `tests/adapters/classification` | 83 |
| Verschlüsselung | `tests/adapters/crypto` | 21 |
| Speicher | `tests/adapters/persistence` | 17 |
| Import-Parser | `tests/adapters/parsing` | 94 |
| Use Cases (mit In-Memory-Fakes) | `tests/application` | 25 |
| Integration (API-Fehler 36, Sicherheit/Auslieferung 30, Bootstrap 18, Repository-Hygiene 9, Demo-Szenario 1, NFR1 1) | `tests/integration` | 95 |
| **Summe** | | **457** |

Gezählt mit `pytest --collect-only` je Ordner.

| NFR | Messung | Ergebnis |
|---|---|---|
| NFR1 (1000 Transaktionen < 10 s) | Test über HTTP (`test_nfr1_performance.py`): 0,19–0,27 s. Im Browser (Agent G, 3 Läufe): Klick auf „Importieren“ bis Tabelle und Summen gerendert 1,22–1,46 s | erfüllt |
| NFR2 (verschlüsselt) | Klartext-Test über alle DB-Dateien, AAD-Tausch-Test, falscher Schlüssel → Abbruch | erfüllt |
| NFR3 (≥ 80 %) | `test_nfr3_accuracy.py`: 71/77 = 92,2 % | erfüllt |
| NFR4 (≤ 3 Klicks, verständliche Fehler) | Browser-Test Agent G | teilweise: 3 Klicks nur bei bereits gewähltem Konto |

Weitere Prüfungen: `lint-imports` (3 Verträge eingehalten), `ruff check src tests scripts` (keine Funde), `npm run build` inkl. `vue-tsc` (grün). Frontend-Unit-Tests gibt es noch nicht (Phase 4; inzwischen vorhanden, siehe [`testing.md`](testing.md)).

## 9. Wesentliche technische Entscheidungen der Implementierung

| Entscheidung | Begründung | Quelle |
|---|---|---|
| **Bankformat George** (Erste Bank/Sparkassen) | In Österreich weit verbreitet (ADR-020), exportiert CSV und XLSX. Formatquelle: Firefly-III-Importkonfiguration für die Erste Bank (kein eigener Export verfügbar). | [0-geruest](agent-log/0-geruest.md), [C-import](agent-log/C-import.md) |
| **Importformat als JSON-Mapping** (`formats/george-at.json`) | Neue Bankformate ohne Codeänderung; Spalten werden über Namen und Aliase zugeordnet, weil George Spalten frei wählbar und sortierbar macht. | [0-geruest](agent-log/0-geruest.md) |
| **Synthetische Testdaten** mit festem Seed | Echte Transaktionen fremder Personen sind personenbezogene Daten (DSGVO); Generator erzeugt byte-gleiche Dateien. | [C-import](agent-log/C-import.md) |
| **PrimeVue 4.5.5 statt 5.x** | PrimeVue 5 und primeicons 8 stehen unter einer eigenen Lizenz mit Lizenz-Manager; 4.x ist MIT-lizenziert. Ebenso TypeScript 5.9 statt 7 (Kompatibilität mit `vue-tsc`). | [D-frontend](agent-log/D-frontend.md) |
| **Handgeschriebener API-Client** | Das OpenAPI-Dokument entstand erst parallel mit dem Backend; Typen bilden architecture.md 8 ab. | [D-frontend](agent-log/D-frontend.md) |
| **Eigener kleiner `.env`-Parser** | Keine zusätzliche Abhängigkeit (`python-dotenv`); liest auch UTF-16 und UTF-8 mit BOM aus Windows PowerShell (Fix G2). | [E-api](agent-log/E-api.md), [G-integration](agent-log/G-integration.md) |
| **Swagger UI/ReDoc abgeschaltet** | Beide laden Skripte aus einem CDN; das widerspricht dem rein lokalen Betrieb. OpenAPI-JSON unter `/api/v1/openapi.json` und in [`openapi.json`](openapi.json). | [E-api](agent-log/E-api.md) |
| **Uhr und ID-Erzeugung als Ports** (`Clock`, `IdGenerator`) | Use Cases bleiben deterministisch testbar; Adapter in `adapters/outbound/system/`. | [E-api](agent-log/E-api.md) |
| **`IMPORT_CONFLICT` (409)** | Ein gleichzeitiger Import derselben Buchungen ergab vorher 500 „unerwarteter Fehler“, obwohl nichts kaputt war. | [F-review](agent-log/F-review.md) |
| **Status über `code`** statt über Exception-Klasse | Eine Tabelle für alle Codes; Parser kann `ImportFailed` mit verschiedenen Codes werfen. | [E-api](agent-log/E-api.md) |
| **Upload-Limit als ASGI-Middleware** | FastAPI wandelt Fehler beim Lesen des Formulars in ein pauschales 400 um; nur vorgelagert ist ein korrektes 413 ohne unbegrenztes Lesen möglich. | [E-api](agent-log/E-api.md) |
| **Explizites `BEGIN IMMEDIATE`/`COMMIT`/`ROLLBACK`** | „Alles oder nichts“ ist im Code sichtbar und hängt nicht vom impliziten Verhalten des `sqlite3`-Moduls ab. | [B-speicher](agent-log/B-speicher.md) |
| **DB-Standardort `<Repository>/data/expenses.db`** | Vorher hing der Ort vom Startordner ab („Daten weg“ nach Start aus anderem Ordner, Fix G1). | [G-integration](agent-log/G-integration.md) |
| **Zeilenlimit 100 000** im Parser | Schutz vor Dateien unter dem Größenlimit mit extrem vielen Zeilen; Überschreitung → `FILE_TOO_LARGE`. | [C-import](agent-log/C-import.md) |

## 10. Abweichungen von der Architektur aus Phase 2

| Abweichung / Ergänzung | Grund | Wo dokumentiert |
|---|---|---|
| Handgeschriebener statt generierter API-Client (ADR-012) | OpenAPI-Dokument existierte bei der Frontend-Entwicklung noch nicht; Generierung kann nachgezogen werden | [D-frontend](agent-log/D-frontend.md) |
| Neuer Fehlercode `IMPORT_CONFLICT` (409), Klasse `ImportConflict` in `application/errors.py` (additive Vertragsänderung) | 500 bei gleichzeitigem Import war irreführend; Anwendungsschicht darf `sqlite3` nicht kennen | [F-review](agent-log/F-review.md), architecture.md 8.8 (ergänzt) |
| Zusätzliche Codes `HOST_NOT_ALLOWED`, `NOT_FOUND`, `METHOD_NOT_ALLOWED` | 8.8 regelt diese Fälle nicht; sonst kämen Klartext-Antworten statt Problem Details | [E-api](agent-log/E-api.md) |
| 422 bei `dateFrom > dateTo` | In 8.4 nicht geregelt; leere Liste wäre still falsch | [E-api](agent-log/E-api.md) |
| Ungültige UUID in Pfad/Formular → 404 statt 422 | Aus Sicht der Nutzer:innen „gibt es nicht“ | [E-api](agent-log/E-api.md) |
| Neues Adapterpaket `adapters/outbound/system/` (Ports `Clock`, `IdGenerator`) | architecture.md 9.4 sieht weitere Hilfsports ausdrücklich vor; in import-linter ergänzt | [E-api](agent-log/E-api.md) |
| Neue optionale Variable `SET_FRONTEND_DIST` | Ort des Frontend-Builds konfigurierbar | [E-api](agent-log/E-api.md) |
| Musterschreibweise im Händlerverzeichnis um `*` (Wortgrenze aufheben) und `~` (Kontextpflicht) erweitert | Deutsche Komposita; Händlernamen, die auch Personennamen sind | [A-domaene](agent-log/A-domaene.md), [F-review](agent-log/F-review.md) |
| Händlertreffer bei positivem Betrag → Händlerkategorie (nicht `INCOME`) | Rückerstattung mindert die Ausgaben der Kategorie (8.6); `INCOME` entsteht weiterhin nur bei Betrag > 0 | [A-domaene](agent-log/A-domaene.md) |
| Bank für das Importformat festgelegt (George) | War in architecture.md 12 offen | [0-geruest](agent-log/0-geruest.md); architecture.md 12 und ein eigener ADR sind **noch nicht nachgezogen** |

Verträge (`domain/entities.py`, `domain/categories.py`, `application/ports.py`) blieben unverändert; die einzige Vertragsänderung ist die additive Klasse `ImportConflict`.

## 11. Neuralgische Punkte für das Code-Review

Diese Stellen muss das Team erklären können. Sie sind sicherheits- oder datenkritisch, und Fehler dort fallen in der Oberfläche nicht sofort auf.

| # | Datei | Was dort passiert | Warum kritisch |
|---|---|---|---|
| 1 | `adapters/outbound/crypto/aes_gcm.py` | Neue Zufallsnonce pro `encrypt`, AAD = `"{tabelle}:{id}"`, zwei HKDF-Teilschlüssel | Eine wiederverwendete Nonce bricht bei GCM Vertraulichkeit und Integrität. Ohne AAD könnte man verschlüsselte Datensätze unbemerkt zwischen Zeilen tauschen. |
| 2 | `domain/fingerprint.py` + `application/use_cases/import_transactions.py` (`_fingerprints`) | Kanonische Zeichenfolge `konto\|datum\|cent\|text\|vorkommens-nr.`, HMAC mit eigenem Teilschlüssel | Die Vorkommens-Nr. unterscheidet zwei echte, gleiche Buchungen am selben Tag (zweimal SPAR am 08.10.). Jede Änderung an `normalize_text` ändert alle Fingerabdrücke → ein Re-Import würde Duplikate anlegen. |
| 3 | `use_cases/import_transactions.py` + `persistence/sqlite_repository.py` (`add_transactions`, `_transaction`) | Parser sammelt alle Fehler, gespeichert wird in **einer** DB-Transaktion; `IntegrityError` → Rollback → `ImportConflict` | ADR-029 „alles oder nichts“. Ein Teilimport würde Summen verfälschen und beim nächsten Import schwer erkennbar sein. |
| 4 | `adapters/inbound/http/middleware.py` (`host_name`, `HostCheckMiddleware`) | Host-Header streng nach RFC 9110 parsen, nur `127.0.0.1`/`localhost` | Schutz gegen DNS-Rebinding (ADR-024). Die erste Fassung akzeptierte `localhost:8000@evil.example` (Fund F4). |
| 5 | `middleware.py` (`UploadLimitMiddleware`) + `routes.py` (`_read_limited`) | `Content-Length` vorab prüfen, sonst gezählt lesen und abbrechen; Endpunkt prüft exakt | Ohne Limit kann eine große Datei den Speicher füllen. FastAPI selbst würde den Fehler als 400 verschleiern. |
| 6 | `domain/categorization.py` (`_has_merchant_context`, `_best_hit`) | `~`-Muster treffen nur mit Händlerkontext; längstes Muster gewinnt | Falsche Kategorien fallen nicht auf, wenn alle Tests grün sind („Maria Hofer“ → Groceries). Die Regel hat bekannte Grenzen (siehe F-Log). |
| 7 | `domain/query.py` (`summarize_by_category`) + `domain/categorization.py` (Regel 1–3) | `INCOME` wird nicht summiert; positive Beträge in Ausgabenkategorien mindern die Summe | Eine Rückzahlung einer Person, die fälschlich einem Händler zugeordnet ist, senkt die Ausgaben – genau das passierte vor Fix F1. |
| 8 | `bootstrap/main.py` (`build_app`), `bootstrap/config.py`, `crypto/key_provider.py`, `sqlite_repository.py` (`_verify_key_check`) | Fehlender, ungültiger oder falscher Schlüssel → Abbruch mit Exit 2; nie wird ein Schlüssel erzeugt | Würde die App bei fehlendem Schlüssel einen neuen erzeugen, wäre eine bestehende Datenbank danach unlesbar. |

## 12. Offene Punkte

Aus den Agent-Protokollen, für Phase 4:
- George-Spaltennamen und Kodierung mit einem echten, anonymisierten Export bestätigen (Girokonto **und** Kreditkarte) – [C-import](agent-log/C-import.md).
- NFR4 bei mehreren Konten: zuletzt verwendetes Konto merken oder Drag & Drop; alternativ NFR4 präzisieren – [G-integration](agent-log/G-integration.md).
- Frontend-Tests (Vitest, ggf. E2E mit Playwright).
- Befehlsfolge der README auf echtem macOS und Windows durchspielen.
- XLSX-ZIP-Bombe (F8) und Komplexität im Parser (F9) bewusst belassen – [F-review](agent-log/F-review.md).
- architecture.md 12 (Bankwahl) und einen ADR zur Bankwahl nachziehen.

**Stand nach Phase 4** (Details in [`testing.md`](testing.md) und [`code-review.md`](code-review.md)):
- Frontend-Tests: erledigt (Vitest, 68 Tests).
- XLSX-ZIP-Bombe (F8): mit Zahlen belegt und behoben (R2); dazu Längengrenze für Texte (R3). Komplexität im Parser (F9): weiterhin belassen (R23).
- Befehlsfolge: auf macOS (Nachtest Phase 3) und Windows 10 (Phase 4: Installation, Tests, Build, App-Start) geprüft.
- Bankwahl: mit ADR-034 nachgezogen (Phase 3).
- Weiterhin offen: Bestätigung mit echtem George-Export; NFR4 bei mehreren Konten (R18, Teamentscheidung).
