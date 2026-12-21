# Teststrategie und Qualitätssicherung – Smart Expense Tracker (Phase 4)

Dieses Dokument beschreibt, wie die Software geprüft wird, was die Messungen ergeben haben und welche Probleme dabei gefunden und behoben wurden. Die Ergebnisse des systematischen Code-Reviews stehen in [`code-review.md`](code-review.md), der AI-Einsatz in [`ai-usage.md`](ai-usage.md#phase-4--quality-assurance--testing), die einzelnen Arbeitsschritte in den Protokollen [I](agent-log/I-teststrategie.md), [J](agent-log/J-testgenerierung.md), [K](agent-log/K-frontend-tests.md) und [L](agent-log/L-code-review.md).

Stand: 2026-12-21, Branch `feature/phase-4-qa-testing`. Gemessen unter Windows 10 mit Python 3.12.2 und Node 22.24.

## 1. Grundsätze

1. **Tests kommen aus den Anforderungen**, nicht aus dem Code: Jedes Akzeptanzkriterium von US-01 bis US-05 und jede NFR hat mindestens einen Test, der sie direkt prüft (Abschnitt 4).
2. **Gemessen wird die Wirksamkeit, nicht die Anzahl.** Testabdeckung zeigt nur, dass Code ausgeführt wurde. Ob ein Test einen Fehler bemerkt, zeigt die Mutationsanalyse (Abschnitt 5.2): Gezielt eingebaute Fehler müssen einen Test rot machen.
3. **AI-generierte Tests werden objektiv geprüft**, nicht nur gelesen: durch die Mutationsanalyse, durch einen unabhängig erstellten Datensatz für NFR3 und durch die Regel, vor dem ersten Lauf eine Erwartung aus den Anforderungen festzulegen.
4. **Jeder Fund wird zuerst mit einem roten Test belegt**, dann behoben (Abweichung bei R2/R3 in `code-review.md` begründet).
5. **Grenzen werden genannt** (Abschnitt 8) statt verschwiegen.

## 2. Teststufen

| Stufe | Prüft | Werkzeug | Ort | Tests |
|---|---|---|---|---|
| Unit – Domäne | Kategorisierung, Fingerabdruck, Filter, Summen, Konten, NFR3 (zwei Datensätze) | pytest | `backend/tests/domain` | 124 |
| Unit – Adapter | Parser, Verschlüsselung, Speicher, Händlerverzeichnis, Upload-Middleware | pytest | `backend/tests/adapters` | 233 |
| Use Cases | Abläufe mit In-Memory-Fakes statt Datenbank | pytest | `backend/tests/application` | 25 |
| Integration | HTTP-API mit echter SQLite-Datei, echter Verschlüsselung, echtem Parser (TestClient) | pytest | `backend/tests/integration` | 110 |
| Integration mit echtem Server | uvicorn auf freiem Port, httpx über TCP | pytest | `backend/tests/integration/test_real_server.py` | 4 |
| Frontend | Anzeige-Hilfen, API-Client, Komponenten, Seite als Ganzes | Vitest, Vue Test Utils, happy-dom | `frontend/tests` | 68 |
| Ende-zu-Ende im Browser | Demo-Szenario, NFR1/NFR4 im echten Browser | manuell bzw. Skript (Agent G, Phase 3) | nicht im Repository | – |
| Statische Prüfungen | Schichtenregeln (3 Verträge), Stil, Typen (inkl. Tests) | `lint-imports`, `ruff`, `vue-tsc` | – | – |

**Summe automatisiert: 497 Backend + 68 Frontend = 565 Tests** (Phase 3: 457 Backend, kein Frontend).

**Warum keine automatisierten Browsertests?** Playwright bräuchte zusätzliche Abhängigkeiten und Browser-Downloads. Den Ablauf im echten Browser hat Agent G in Phase 3 geprüft (Screenshots). Die Nahtstellen, an denen Browsertests sonst Fehler finden, decken jetzt zwei Ebenen ab: `App.test.ts` (Seite mit allen Komponenten, Backend ersetzt) und `test_real_server.py` (echter Server, echtes Netzwerk). Für die Zukunft empfohlen: ein Playwright-Test für das Demo-Szenario.

## 3. Werkzeuge und neue Abhängigkeiten

Alle neuen Pakete sind reine Entwicklungsabhängigkeiten und nicht Teil der ausgelieferten App.

| Paket | Version | Lizenz | Zweck | Begründung der Wahl |
|---|---|---|---|---|
| `pytest-cov` | ≥ 5 (7.1) | MIT | Zeilen- und Zweigabdeckung im Backend | Standard-Plugin zu coverage.py |
| `vitest` | 4.1 | MIT | Testlauf im Frontend | Nutzt die Vite-Konfiguration; Vitest 5 verlangt Node ≥ 22.12, das Projekt nennt Node ^20.19 als Minimum |
| `@vitest/coverage-v8` | 4.1 | MIT | Abdeckung im Frontend | passend zu Vitest |
| `@vue/test-utils` | 2.6 | MIT | Vue-Komponenten im Test einhängen | offizielles Werkzeug von Vue |
| `happy-dom` | 21 | MIT | DOM im Test | jsdom 31 verlangt Node ≥ 22.22 |

**`npm audit`:** 5 Hinweise „moderate“ in der Kette `@vue/test-utils` → `js-beautify` → `minimatch`/`glob`. Akzeptiert, weil nur Entwicklungswerkzeug ohne fremde Eingaben; der von npm vorgeschlagene „Fix“ hilft nicht (Details: `code-review.md` R24).

**Mutationsanalyse:** eigenes Skript [`backend/scripts/mutation_check.py`](../backend/scripts/mutation_check.py) (Abschnitt 5.2), keine weitere Abhängigkeit.

## 4. Rückverfolgbarkeit: Anforderungen → Tests

Pfade relativ zu `backend/tests/` bzw. `frontend/tests/` (FE). *Neu* = in Phase 4 ergänzt.

| Anforderung | Akzeptanzkriterium | Tests | Status |
|---|---|---|---|
| **US-01** Import | Gültige CSV/XLSX → alle Transaktionen mit Datum, Betrag, Text | `integration/test_demo_scenario.py`, `adapters/parsing/test_mapped_file_parser.py` (Beispieldateien), `integration/test_real_server.py::test_import_over_real_http` *(neu)*, `test_xlsx_formula_cells_use_computed_value` *(neu)* | ✅ |
| | Falsches Format / fehlende Spalten → verständliche Meldung, nichts übernommen | `integration/test_api_errors.py` (alle Codes aus 8.8), `test_import_invalid_rows_lists_all_errors_and_saves_nothing`, FE `components/ProblemMessage.test.ts` *(neu)*, `test_overlong_text_is_a_row_error` *(neu)*, `test_xlsx_zip_bomb_is_rejected_before_unpacking` *(neu)* | ✅ |
| | 1000 Transaktionen < 10 s | `integration/test_nfr1_performance.py` | ✅ |
| | Datei wird einem Konto zugeordnet, Konten gemeinsam angezeigt | `test_demo_scenario.py`, FE `components/ImportPanel.test.ts` *(neu)* | ✅ |
| **US-02** Kategorisierung | Genau eine der 12 Kategorien | Enum im Vertrag; `domain/test_categorization.py` | ✅ |
| | ≥ 80 % korrekt (NFR3) | `domain/test_nfr3_accuracy.py`, `domain/test_nfr3_holdout.py` *(neu, unabhängiger Datensatz)* | ✅ 92,2 % / 87,1 % |
| | Eingänge als INCOME, nicht in Ausgaben | `domain/test_query.py`, `integration/test_list_summary_consistency.py` *(neu)* | ✅ |
| **US-03** Korrektur | Jede der 10 Kategorien zuweisbar | `integration/test_category_correction.py` *(neu, alle 10 per API)*, `application/test_use_cases.py` | ✅ |
| | Sofort in Übersicht und Summen sichtbar | `test_category_correction.py` *(neu)*, FE `App.test.ts` (Summen werden neu geladen) *(neu)* | ✅ |
| | Bleibt nach Neustart erhalten | `test_demo_scenario.py` (Neustart, erneuter Import) | ✅ |
| **US-04** Filtern/Gruppieren | Filter Kategorie(n), Zeitraum, Konto | `domain/test_query.py`, `test_list_summary_consistency.py` *(neu, 60 Kombinationen)*, FE `components/FilterBar.test.ts`, `api/client.test.ts` *(neu)* | ✅ |
| | Summe pro Kategorie passt zur gefilterten Liste | `test_list_summary_consistency.py` *(neu)*, FE `App.test.ts` (gleicher Filter für beide Abrufe) *(neu)* | ✅ |
| **US-05** Speicherung | Nach Neustart alles vorhanden | `test_demo_scenario.py`, `integration/test_api_security_and_shell.py::test_restart_keeps_data` | ✅ |
| | Erneuter Import ergänzt, keine Duplikate | `test_demo_scenario.py`, `integration/test_reimport_overlaps.py` *(neu, zufällige Überlappungen)* | ✅ (Grenze R17) |
| | Daten verschlüsselt (NFR2) | `test_db_file_contains_no_plaintext`, `adapters/persistence/test_sqlite_repository.py` | ✅ |
| **NFR2** Sicherheit | Verschlüsselt gespeichert, Integrität, lokale Kommunikation | `adapters/crypto/test_crypto.py` (verschärft), `integration/test_tampered_database.py` *(neu)*, Host-Prüfung (TestClient und echter Server *(neu)*), `integration/test_csrf.py` *(neu)* | ✅ |
| **NFR4** Bedienbarkeit | Import in ≤ 3 Klicks | FE `ImportPanel.test.ts` *(neu)*: ✅ bei einem Konto, ❌ bei mehreren (5 Klicks) | ⚠️ teilweise (R18) |
| | Fehler verständlich | `test_api_errors.py`, FE `ProblemMessage.test.ts`, `client.test.ts` *(neu)* | ✅ |
| ADR-012 Vertrag | Backend, OpenAPI und Frontend-Typen stimmen überein | `integration/test_contract.py` *(neu)* | ✅ |

## 5. Qualitätsmetriken

### 5.1 Testabdeckung

| | Phase 3 (Ausgangsstand) | Phase 4 (Endstand) |
|---|---|---|
| Backend, Zeilen | 95,6 % (1 656 / 1 732) | **96,2 %** (1 689 / 1 755) |
| Backend, Zeilen + Zweige (coverage.py) | 94 % | **94,9 %** |
| Frontend, Zeilen | – (keine Tests) | **90,6 %** |
| Frontend, Zweige | – | **81,6 %** |

Messung: `cd backend && pytest --cov` (Schranke `fail_under = 94` in `pyproject.toml`) und `cd frontend && npm run coverage`.

**Nicht abgedeckt und bewusst so belassen:** seltene Rückfallpfade der Zeichenkodierung (`readers.decode_text`), Übersetzungen seltener Pydantic-Fehlertypen (`problems._message`), der Prozessstart `bootstrap.main.run` (startet uvicorn; über `build_app` getestet) und im Frontend Darstellungszweige von `App.vue` (Ladeanzeigen). Ziel war nicht 100 %, sondern dass jede Anforderung und jede kritische Stelle geprüft ist – das misst die Mutationsanalyse besser.

### 5.2 Mutationsanalyse

**Methode:** [`backend/scripts/mutation_check.py`](../backend/scripts/mutation_check.py) baut nacheinander je einen typischen Programmierfehler an einer kritischen Stelle ein (z. B. feste Nonce, Startdatum exklusiv, Erstattung erhöht Ausgaben, Host-Prüfung nur am Anfang, `v-html` in der Fehlermeldung) und lässt die Tests laufen. Ein Fehler gilt als *erkannt*, wenn mindestens ein Test rot wird. Das Skript arbeitet in einer temporären Kopie; der Arbeitsbereich wird nie verändert. Jede Mutante nennt die verletzte Anforderung.

| | Mutanten | erkannt | Mutationswert |
|---|---|---|---|
| Backend, Ausgangsstand (Tests aus Phase 3) | 40 | 36 | **90 %** |
| Backend, Endstand | 43 | 43 | **100 %** |
| Frontend (neue Tests) | 16 | 16 | 100 % (Obergrenze, siehe unten) |

**Die vier Überlebenden des Ausgangsstands** zeigen, wo AI-generierte Tests trotz hoher Abdeckung nichts prüften:

| Mutante | Fehler | Ursache der Lücke | Behebung |
|---|---|---|---|
| M03 | Verschlüsselung und Fingerabdruck mit demselben Teilschlüssel | Test mit passendem Namen prüfte etwas anderes (nur Hauptschlüssel) | Test verschärft (R9) |
| M31 | Upload-Limit liest erst alles, lehnt dann ab | Test prüfte nur den Status 413, nicht ob gelesen wurde | Unit-Test der Middleware (R10) |
| M34 | Interne Fehler geben Details nach außen | Pfad nie ausgeführt | Integrationstest mit manipulierter DB (R11) |
| M40 | XLSX-Formeln statt Werte | Keine Testdatei mit Formel | Test mit Formelzelle (R12) |

M41–M43 kamen nach den Funden R1–R3 dazu und belegen, dass die neuen Tests ohne die Behebung rot wären.

**Neue Integrationstests einzeln geprüft** (nur dieser Test läuft): Der Konsistenztest erkennt allein 8/8 Filter-/Summenfehler, der Re-Import-Test 2/4, der Korrekturtest 1/2, der Echtserver-Test 1/4. Jeder Test ist stark für seine Eigenschaft und blind daneben; erst zusammen mit den vorhandenen Tests sind alle Mutanten abgedeckt (Details: J-Log).

**Einschränkungen:** Die Mutanten sind von Hand ausgewählt; sie finden nur Fehlerarten, an die beim Auswählen gedacht wurde. Die Backend-Mutanten wurden **vor** dem Schreiben neuer Tests festgelegt und zielen überwiegend auf Tests aus Phase 3. Frontend-Mutanten und -Tests stammen aus derselben Sitzung – deren 100 % ist eine Obergrenze, kein unabhängiger Nachweis.

### 5.3 Nichtfunktionale Anforderungen

| NFR | Messung | Ergebnis |
|---|---|---|
| NFR1 (1000 Transaktionen < 10 s) | `test_nfr1_performance.py` über HTTP: **0,86 s** (Windows; Phase 3 unter Linux 0,19–0,27 s). Browser (Phase 3, Agent G): 1,2–1,5 s | ✅ |
| NFR1 – Reserve (ADR-032: bei jeder Abfrage alles entschlüsseln) | Filterwechsel (Liste + Summen) bei 1 000 / 5 000 / 10 000 / 20 000 Transaktionen: 0,07–0,10 / 0,28–0,30 / 0,43–0,56 / 0,78–0,94 s | linear, < 1 s auch nach vielen Jahren |
| NFR2 | Kein Klartext in DB-Dateien, AAD-Tausch erkannt, manipulierte Bytes → keine verfälschten Daten, getrennte Teilschlüssel, Host-Prüfung über echtes Netzwerk, CSRF-Versuche ohne Wirkung | ✅ |
| NFR3 (≥ 80 %) | Datensatz aus Phase 3: **71/77 = 92,2 %**. Unabhängiger Datensatz (Phase 4, ohne Kenntnis des Verzeichnisses erstellt): **74/85 = 87,1 %**, ohne 4 mehrdeutige Zeilen 90,1 % | ✅, Phase-3-Wert war etwas optimistisch |
| NFR4 | 3 Klicks nur mit einem bzw. bereits gewähltem Konto; Fehlermeldungen deutsch und mit Zeilennummer | ⚠️ teilweise (R18) |

### 5.4 Komplexität und Stil

- `ruff check --select C901` (Grenze 8): 3 Funktionen darüber – `problems._message` 13 (eine `match`-Tabelle, die Kennzahl überzeichnet), `readers.decode_text` 11, `mapped_file_parser._rows_from_records` 10. Unverändert seit Phase 3 (F9); die Phase-4-Änderung an `_parse_record` wurde ausgelagert, damit sie nicht über 8 steigt.
- `lint-imports`: 3 Verträge eingehalten. `ruff check src tests scripts`: keine Funde. `vue-tsc` über `src/` und `tests/`: keine Fehler.

### 5.5 Laufzeit der Tests

Backend 24 s (Phase 3: 13 s; dazu kommen vor allem der Echtserver-Test und die 60 Konsistenzrunden), mit Abdeckung 41 s. Frontend 6 s. Mutationsanalyse Backend ca. 6 Minuten, Frontend ca. 1,5 Minuten.

## 6. AI bei der Testfallgenerierung – Ergebnisse

| Bereich | Vorschläge | übernommen | verworfen | Ergebnis |
|---|---|---|---|---|
| Randfälle Betrag/Datum | 24 | 8 | 13 schon abgedeckt, 2 ohne Grundlage, 1 trivial | 7 grün, **1 echter Fehler** (R1) |
| Integrationstests aus Akzeptanzkriterien | 7 Dateien | 7 | – | keine Fehler im Code; ein Grenzfall als „nicht entscheidbar“ erkannt (R17) |
| Vertragstest Backend ↔ Frontend | 5 | 5 | – | **1 echter Fehler** (R4) |
| Unabhängiger NFR3-Datensatz | 85 Buchungen | 85 | – | 87,1 %; Kategoriedefinitionen fehlen (R14) |
| Frontend-Tests | 68 | 68 | – | **1 echter Fehler** (R6); 2 Tests mit falscher Erwartung bzw. unsauberem Aufbau korrigiert |

Falsche oder unvollständige AI-Ergebnisse, die erkannt und korrigiert wurden (Details: [`ai-usage.md`](ai-usage.md#phase-4--quality-assurance--testing)):
- Erwartung U+202F für die Tausendergruppe aus einem Protokoll übernommen – tatsächlich hängt das Zeichen von der ICU-Version ab.
- Test „Backend nicht erreichbar“ mit einem Fehlerobjekt, das es in der App nicht gibt.
- Grenzfall der Duplikaterkennung zuerst als Fehler eingeordnet (V4).
- Vermutung „413 kommt als Verbindungsabbruch an“ (V1) – widerlegt.
- Die bestehenden Phase-3-Tests: ein irreführend benannter Test (R9) und drei Lücken trotz Abdeckung (R10–R12).

## 7. Gefundene Probleme und Behebung

Vollständige Liste mit Belegen: [`code-review.md`](code-review.md) Abschnitt 4.

| ID | Problem | Schwere | Status |
|---|---|---|---|
| R1 | Von Excel berechneter Betrag lässt den ganzen Import scheitern | niedrig | behoben |
| R2 | XLSX-ZIP-Bombe (154 KB → 150 MB, 300 MB Speicher) | mittel | behoben |
| R3 | Keine Längengrenze für Partnername/Buchungstext | niedrig | behoben |
| R4 | Frontend-Typ `ErrorCode` unvollständig | niedrig | behoben + Vertragstest |
| R5 | `export_openapi.py --help` legte Datei an | niedrig | behoben |
| R6 | Kontoreihenfolge springt nach dem Neuladen | niedrig | behoben |
| R7 | Toter Code `status_for` | Hinweis | entfernt |
| R9–R12 | Testlücken laut Mutationsanalyse | mittel/niedrig | geschlossen |
| R13 | pytest-Deprecation in einer Fixture | Hinweis | behoben |
| R8, R14–R25 | CSRF geprüft, Kategoriedefinitionen, NFR4 bei mehreren Konten u. a. | – | dokumentiert, teils Teamentscheidung |

## 8. Grenzen der Tests

- **Kein echter George-Export.** Alle Tests verwenden synthetische Dateien im angenommenen Format (ADR-034). Ob echte Exporte dieselben Spaltennamen und Kodierungen haben, kann kein Test hier zeigen – das muss das Team mit einem anonymisierten Export prüfen.
- **Kein automatisierter Browsertest**, nicht auf macOS geprüft (nur Windows; Linux in Phase 3). V1 wurde nur mit httpx, nicht in einem Browser widerlegt.
- **NFR3-Datensätze sind beide von AI erstellt** – der neue unabhängig vom Händlerverzeichnis, aber nicht aus echten Buchungen.
- **Mutationsanalyse findet nur ausgewählte Fehlerarten**; das Frontend-Ergebnis ist eine Obergrenze (5.2).
- **Annahme zu Excel:** Dass Excel berechnete Werte mit voller double-Genauigkeit speichert (R1), ist nicht mit einer echten Excel-Datei geprüft.
- **`StarletteDeprecationWarning`:** Der `TestClient` der API-Tests wird mit einer späteren Starlette-Version nicht mehr mit `httpx` laufen (R22).

## 9. Tests ausführen

Voraussetzungen wie in der [README](../README.md#schnellstart). Für die Frontend-Tests und den Build ist **Node ^20.19 oder ≥ 22.12** nötig.

```bash
cd backend
pytest                                  # 497 Tests
pytest --cov                            # mit Zeilen- und Zweigabdeckung (Schranke 94 %)
lint-imports                            # Schichtenregeln
ruff check src tests scripts            # Stil
python scripts/mutation_check.py        # Mutationsanalyse Backend (ca. 6 min)
python scripts/mutation_check.py --frontend   # Mutationsanalyse Frontend (Node nötig)

cd ../frontend
npm test                                # 68 Tests
npm run coverage                        # mit Abdeckung (Bericht in frontend/coverage/)
npm run build                           # Typprüfung inkl. Tests + Build
```

## 10. Definition of Done – Phase 4

| Aufgabe | Nachweis |
|---|---|
| Teststrategie definieren | dieses Dokument, Abschnitte 1–4 |
| Unit-Tests erstellen | 124 Domäne + 233 Adapter + 25 Use Cases (Backend), 68 Frontend (neu) |
| Mindestens zwei Integrationstests | 7 neue Dateien in `backend/tests/integration` (Konsistenz, Re-Import, Korrektur, echter Server, Vertrag, manipulierte DB, CSRF) |
| AI zur Testfallgenerierung | Abschnitt 6, J-Log, `ai-usage.md` |
| Fehlerhafte oder unvollständige AI-Ergebnisse identifizieren | Abschnitt 6, `code-review.md` 5, K-Log |
| Systematischer AI-Code-Review | [`code-review.md`](code-review.md) |
| Testabdeckung bzw. Qualitätsmetriken auswerten | Abschnitt 5 (Abdeckung, Mutationswert, NFR-Messungen, Komplexität) |
| Gefundene Probleme dokumentieren und beheben | Abschnitt 7, `code-review.md` 4 |
