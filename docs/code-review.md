# Systematischer Code-Review – Smart Expense Tracker (Phase 4)

Dieses Dokument enthält die Ergebnisse des systematischen, AI-gestützten Code-Reviews in Phase 4. Die Teststrategie und die Messwerte stehen in [`testing.md`](testing.md), das Vorgehen im Detail in [`agent-log/L-code-review.md`](agent-log/L-code-review.md). Der unabhängige Review aus Phase 3 (Agent F, Funde F1–F10) steht in [`agent-log/F-review.md`](agent-log/F-review.md).

Stand: 2026-12-21, Branch `feature/phase-4-qa-testing`.

## 1. Vorgehen

**Prüfer:** Claude (Opus 5.5). Der geprüfte Code stammt aus Phase 3 (Agents A–H); der Prüfer hat ihn nicht geschrieben. Unabhängig von den Autor:innen ist der Review damit, unabhängig von AI nicht.

**Umfang:** Backend `backend/src` (ca. 3 250 Zeilen), Frontend `frontend/src` (ca. 1 650 Zeilen), die Tests selbst als Prüfgegenstand, Konfiguration und Skripte.

**Systematik:** Jede Datei wurde gegen dieselbe Prüfliste (Abschnitt 2) gelesen, nicht nur Stichproben. Zusätzlich lieferten zwei Messungen Prüfaufträge: die Mutationsanalyse (welche Fehler bemerken die Tests nicht?) und die Abdeckung (welcher Code wird nie ausgeführt?).

**Regel für Funde:** Ein Fund zählt erst, wenn er mit einem Test oder einer reproduzierbaren Probe belegt ist. Vermutungen, die sich nicht bestätigt haben, stehen getrennt in Abschnitt 5. Jede Behebung beginnt mit einem Test, der ohne die Behebung rot ist (eine Ausnahme ist in Abschnitt 4 vermerkt).

**Schweregrade:** *hoch* – Datenverlust, Sicherheitslücke oder Anforderung verfehlt · *mittel* – falsches Ergebnis oder Schutz lückenhaft · *niedrig* – Randfall, Robustheit, Wartbarkeit · *Hinweis* – keine Abweichung, aber Empfehlung oder Teamentscheidung.

## 2. Prüfliste

| Nr. | Prüfpunkt | Grundlage | Geprüft u. a. |
|---|---|---|---|
| K1 | Korrektheit gegenüber Anforderungen und ADRs | requirements.md, ADRs | Akzeptanzkriterien US-01–US-05, Summenregeln, Duplikatregel |
| K2 | Fehlerbehandlung und Meldungen | NFR4, CLAUDE.md Regel 8 | deutsche Meldungen, keine Interna nach außen, passende Codes |
| K3 | Eingabevalidierung und Grenzen | ADR-029, architecture.md 8.3 | Beträge, Datum, Textlänge, Dateigröße, Zeilenzahl |
| K4 | Sicherheit | NFR2, ADR-014/018/024, OWASP-Grundsätze | Krypto, Schlüssel, Host-Header, CSRF, XSS, ZIP-Bombe |
| K5 | Datenintegrität und Nebenläufigkeit | ADR-022, ADR-029 | alles oder nichts, gleichzeitige Zugriffe, manuelle Korrekturen |
| K6 | Architekturregeln | ADR-004, ADR-031 | Abhängigkeitsrichtung (`lint-imports`), Ports |
| K7 | Wartbarkeit | – | Komplexität, toter Code, Duplikate, Benennung |
| K8 | Testqualität | – | prüfen Tests, was ihr Name verspricht? Lücken laut Mutationsanalyse |
| K9 | Performance und Ressourcen | NFR1, ADR-032 | Laufzeit, Speicher, Skalierung |
| K10 | Konsistenz zwischen Code, Frontend und Dokumentation | ADR-012, architecture.md | Vertrag Backend–Frontend, veraltete Angaben |

## 3. Abdeckung der Prüfung

✓ = geprüft ohne Fund, Rn = Fund, Vn = widerlegte Vermutung, – = nicht anwendbar.

| Bereich | K1 | K2 | K3 | K4 | K5 | K6 | K7 | K8 | K9 | K10 |
|---|---|---|---|---|---|---|---|---|---|---|
| `domain/` (Kategorisierung, Fingerabdruck, Filter, Summen) | R14, R15, R17 | – | ✓ | – | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| `application/use_cases/` | ✓ | ✓ | ✓ | – | R20 | ✓ | ✓ | ✓ | ✓ | ✓ |
| `adapters/outbound/parsing/` | R1 | ✓ | R2, R3 | R2 | ✓ | ✓ | R23 | R12 | ✓ | ✓ |
| `adapters/outbound/persistence/` | ✓ | ✓ | – | ✓ | ✓, V2 | ✓ | ✓ | ✓ | ✓ (Abschnitt 6) | ✓ |
| `adapters/outbound/crypto/` | ✓ | ✓ | ✓ | ✓ | – | ✓ | ✓ | R9 | ✓ | ✓ |
| `adapters/outbound/classification/` | R16 | ✓ | ✓ | – | – | ✓ | ✓ | ✓ | ✓ | ✓ |
| `adapters/inbound/http/` | ✓ | R11, R19 | ✓ | R8, R21, V1 | ✓ | ✓ | R7, R23 | R10 | ✓ | R4 |
| `bootstrap/` | ✓ | ✓ | ✓ | ✓ | – | ✓ | ✓ | ✓ | – | ✓ |
| `frontend/src/` | R18 | ✓ | ✓ | ✓ (kein `v-html`) | ✓ | – | ✓ | – (neu, siehe K-Log) | ✓ | R4, R6 |
| Tests, Skripte, Konfiguration | – | – | – | R24 | – | ✓ | R5, R13 | R9–R12 | – | R22, R25 |

## 4. Funde

### 4.1 Behoben

| ID | Prüfpunkt | Ort | Befund | Schwere | Beleg (Test) |
|---|---|---|---|---|---|
| R1 | K1, K3 | `parsing/values.py` | Ein von Excel berechneter Betrag steht mit voller double-Genauigkeit in der Datei (=0,1+0,2 → `0.30000000000000004`, angezeigt 0,30). Der Parser meldete „mehr als zwei Nachkommastellen“ und lehnte den **ganzen Import** ab. Jetzt wird Rechenrauschen auf den Cent gerundet; echte dritte Nachkommastellen (0,001) bleiben ein Fehler. Gefunden durch AI-generierte Randfälle (J). | niedrig | `test_values.py::test_excel_computed_amount_with_binary_noise_is_accepted`, Mutante M43 |
| R2 | K3, K4 | `parsing/readers.py` | **ZIP-Bombe (Fund F8 aus Phase 3, damals bewusst belassen).** Gemessen: Eine 154-KB-XLSX ergab entpackt 150 MB Text in einer Zelle, 5,9 s und 300 MB Arbeitsspeicher; der Text wäre verschlüsselt gespeichert und bei jedem Abruf an den Browser geschickt worden. Jetzt wird die entpackte Größe vor openpyxl geprüft (höchstens 100 MB → `FILE_TOO_LARGE`). Eine im ZIP-Verzeichnis gefälschte, zu kleine Angabe führt zu „unlesbar“ (geprüft). | mittel | `test_xlsx_zip_bomb_is_rejected_before_unpacking`, `test_xlsx_with_forged_small_uncompressed_size_cannot_bypass_the_limit`, M41 |
| R3 | K3 | `parsing/mapped_file_parser.py` | Partnername und Buchungstext hatten **keine Längengrenze**. CSV war nur indirekt über `csv.field_size_limit` (128 K Zeichen) begrenzt, mit irreführender Meldung „Datei beschädigt“; XLSX gar nicht. Jetzt höchstens 1 000 Zeichen, sonst Zeilenfehler mit Zeilennummer (SEPA erlaubt 70 bzw. 140). | niedrig | `test_overlong_text_is_a_row_error[a.csv/a.xlsx]`, M42 |
| R4 | K10 | `frontend/src/api/types.ts` | Im Frontend-Typ `ErrorCode` fehlten drei Codes, die das Backend seit Phase 3 liefert (`HOST_NOT_ALLOWED`, `NOT_FOUND`, `METHOD_NOT_ALLOWED`). Risiko des handgeschriebenen Clients (Abweichung von ADR-012). Neuer Vertragstest vergleicht künftig automatisch. | niedrig | `test_contract.py::test_frontend_knows_every_backend_error_code` |
| R5 | K7 | `scripts/export_openapi.py` | `--help` wurde als Zielpfad verstanden und legte eine Datei `--help` an. | niedrig | manuell geprüft |
| R6 | K10 | `frontend/src/composables/useReferenceData.ts` | Nach dem Anlegen wurden Konten alphabetisch sortiert, nach dem Neuladen kamen sie in Anlagereihenfolge vom Backend – die Reihenfolge im Auswahlfeld sprang. Jetzt überall Anlagereihenfolge. | niedrig | `useReferenceData.test.ts` (vor dem Fix rot) |
| R7 | K7 | `http/problems.py` | Funktion `status_for` wurde nirgends verwendet (toter Code). Entfernt. | Hinweis | `grep`, alle Tests grün |
| R9 | K8 | `tests/adapters/crypto/test_crypto.py` | **Irreführender Test:** `test_fingerprint_key_differs_from_encryption_key` prüfte nur den Unterschied zum Hauptschlüssel. Dass Verschlüsselung und Fingerabdruck denselben Teilschlüssel nutzen, hätte er nicht bemerkt (Mutante M03 überlebte). | mittel (für die Aussagekraft der Tests) | Test verschärft, M03 erkannt |
| R10 | K8 | `http/middleware.py` | Dass zu große Uploads **vor** dem Lesen abgelehnt werden (Schutz des Speichers), prüfte kein Test: Status 413 kam auch ohne die Prüfung, weil der Endpunkt nachgelagert ablehnt (M31 überlebte). | niedrig | `tests/adapters/http/test_middleware.py`, M31 |
| R11 | K2, K8 | `http/problems.py` | Der Pfad „interner Anwendungsfehler → allgemeine Meldung“ (z. B. `DecryptionError` bei manipulierter Datenbank) wurde nie ausgeführt; ob die interne Meldung nach außen dringt, war ungeprüft (M34 überlebte). | niedrig | `test_tampered_database.py`, M34 |
| R12 | K8 | `parsing/readers.py` | Dass XLSX-Formeln nicht ausgewertet werden und der berechnete Wert zählt (`data_only=True`, im F-Review als geprüft genannt), belegte kein Test (M40 überlebte). | niedrig | `test_xlsx_formula_cells_use_computed_value`, M40 |
| R13 | K7 | `tests/adapters/classification/test_directory.py` | Klassen-Fixture als Instanzmethode → `PytestRemovedIn10Warning`; ab pytest 10 ein Fehler. | Hinweis | Warnung weg |

**Abweichung vom Vorgehen bei R2/R3:** Die Probe (Abschnitt 1) belegte den Fehler, danach wurde zuerst behoben und dann getestet. Dass die neuen Tests ohne Behebung rot wären, zeigen die Mutanten M41 und M42 (Behebung entfernt → Tests rot).

### 4.2 Belassen, dokumentiert oder Teamentscheidung

| ID | Prüfpunkt | Ort | Befund | Schwere | Empfehlung / Status |
|---|---|---|---|---|---|
| R8 | K4 | HTTP-API | **CSRF über einfache Cross-Origin-Anfragen geprüft – kein Fehler.** Formular- und `text/plain`-Anfragen legen kein Konto an (FastAPI liest JSON nur mit JSON-Content-Type), ein Import braucht eine nicht erratbare UUID4. PATCH und JSON lösen einen Preflight aus, der ohne CORS scheitert. | Hinweis | Belegt durch `test_csrf.py`. **Empfehlung:** zusätzlich den `Origin`-Header bei ändernden Anfragen prüfen (zweite Absicherung; ändert ADR-024 → Teamentscheidung). |
| R14 | K1 | requirements.md FR3 | Die Kategorien sind nur als Namen festgelegt. Ob Drogerie (dm, BIPA) zu *Health & Pharmacy* oder *Shopping* gehört, ein Handyvertrag zu *Subscriptions* oder *Housing & Utilities*, ist nicht definiert. Im unabhängigen NFR3-Datensatz entschied das Verzeichnis 3 von 4 solchen Fällen anders als der Datensatz. | Hinweis | **Teamentscheidung:** Kategorien mit Beispielen in requirements.md beschreiben, dann Verzeichnis angleichen. |
| R15 | K1 | `domain/categorization.py` | Positiver Betrag mit Verzeichnistreffer gilt als Erstattung. „Gutschrift Zinsen“ (+0,12 €) wird dadurch *Cash & Financial* und mindert diese Summe, statt *Income* zu sein. | niedrig | Belassen (Beträge klein); bei Bedarf „Habenzinsen/Zinsgutschrift“ als Einkommens-Stichwort. |
| R16 | K1 | `classification/merchants.json` | Für die Zielgruppe relevante Empfänger fehlen: Studentenwohnheim („Heimplatz“), Gemeindegebühren (MA 6), lokale Geschäfte. Werden UNKNOWN und sind manuell korrigierbar (US-03). | Hinweis | Verzeichnis ergänzen – **nicht** anhand des unabhängigen Datensatzes, sonst misst er nichts mehr. |
| R17 | K1 | `domain/fingerprint.py` (ADR-021) | Zwei identische Buchungen eines Tages in **zwei** Dateien: Die zweite gilt als Duplikat. Nicht entscheidbar – für die App ist das ein erneuter Import derselben Buchung. Mit George nicht relevant, weil ein Export ganze Tage enthält. | Hinweis | Als Grenze festgehalten: `test_identical_booking_split_across_two_files_counts_as_reimport`. |
| R18 | K1 | `ImportPanel.vue` (NFR4) | Weiterhin offen aus Phase 3: Mit mehreren Konten braucht der Import 5 statt 3 Klicks (Konto wählen); die Auswahl wird nach dem Neuladen nicht gemerkt. | mittel (NFR4 teilweise verfehlt) | **Teamentscheidung** (G-Log): zuletzt verwendetes Konto merken oder NFR4 präzisieren. Der Ist-Zustand ist im Komponententest festgehalten. |
| R19 | K2 | `http/problems.py` | Bei beschädigter oder manipulierter Datenbank lautet die Meldung „… Bitte später erneut versuchen.“ – später hilft nicht. | Hinweis | Eigene Meldung erwägen (ohne Interna, Regel 8). |
| R20 | K5 | `use_cases/accounts.py` | Eindeutigkeit des Kontonamens nur im Use Case geprüft (Namen sind verschlüsselt, die DB kann keinen UNIQUE-Index bilden). Zwei gleichzeitige Anfragen könnten denselben Namen anlegen. Die Oberfläche sperrt den Button während des Speicherns. | niedrig | Belassen (lokale Einzelnutzer-App). Bei Bedarf Lock im Use Case oder blinder Index wie beim Fingerabdruck. |
| R21 | K4 | `http/app.py` | Keine Sicherheits-Header (`X-Content-Type-Options: nosniff`, `frame-ancestors`/`X-Frame-Options`). Risiko gering (Clickjacking einer lokalen Seite). | Hinweis | Empfehlung; CSP braucht wegen PrimeVue (Inline-Styles) einen Browsertest. |
| R22 | K10 | Testumgebung | `StarletteDeprecationWarning`: `TestClient` über `httpx` ist veraltet, empfohlen wird `httpx2`. Die API-Tests laufen noch, brechen aber mit einer späteren Starlette-Version. | Hinweis | Bei der nächsten Abhängigkeitsaktualisierung umstellen. |
| R23 | K7 | `problems._message` (13), `readers.decode_text` (11), `mapped_file_parser._rows_from_records` (10) | Zyklomatische Komplexität über 8 (Fund F9 aus Phase 3). `_message` ist eine `match`-Tabelle – die Kennzahl überzeichnet hier. | niedrig | Belassen, gut getestet. Die Phase-4-Änderung an `_parse_record` wurde in eine Hilfsfunktion ausgelagert, damit sie nicht über 8 steigt. |
| R24 | K4 | `frontend/package-lock.json` | `npm audit`: 5 Hinweise „moderate“ in `@vue/test-utils` → `js-beautify` → `editorconfig`/`glob` → `minimatch` (DoS über präparierte Glob-Muster). Nur Entwicklungswerkzeug, nicht im ausgelieferten Frontend, verarbeitet keine fremden Muster. Der von npm vorgeschlagene „Fix“ (`@vue/test-utils@2.4.11`) hängt selbst von einer betroffenen `js-beautify`-Version ab. | Hinweis | Akzeptiert; bei neuer `@vue/test-utils`-Version erneut prüfen. |
| R25 | K10 | Entwicklungsumgebung | Auf dem Testrechner war Node 20.14 installiert; Vite 8 verlangt ^20.19 oder ≥ 22.12. `npm run build` bricht dann mit einem schwer lesbaren `rolldown`-Fehler ab. Die README nennt die Vorgabe, der Fehler ist aber nicht selbsterklärend. | Hinweis | In der README ergänzt. |

## 5. Widerlegte Vermutungen (mögliche Fehlalarme des AI-Reviews)

Ein AI-Review meldet auch Dinge, die plausibel klingen, aber nicht stimmen. Jede Vermutung wurde geprüft, bevor sie als Fund gezählt wurde.

| ID | Vermutung | Prüfung | Ergebnis |
|---|---|---|---|
| V1 | Lehnt der Server einen zu großen Upload früh ab (413, Body ungelesen), sieht der Client statt der Meldung „Verbindung zurückgesetzt“ – die Oberfläche zeigte dann „Backend nicht erreichbar“. | Echter uvicorn-Server, httpx über TCP, 3, 12, 25 und 30 MB, mehrfach | Widerlegt (Windows, Loopback): Die 413-Meldung kam in allen Läufen an. Als Regressionstest behalten (`test_real_server.py`). Im echten Browser nicht geprüft. |
| V2 | Die SQLite-Verbindung wird von mehreren Threads benutzt (`check_same_thread=False`) – Wettlauf zwischen Import und gleichzeitiger Korrektur könnte einen Teilimport festschreiben. | Code gelesen | Widerlegt: Ein `threading.Lock` umschließt jede Transaktion von `BEGIN IMMEDIATE` bis `COMMIT`; Test `test_concurrent_access_from_threads` vorhanden. |
| V3 | Die gefälschte Größenangabe im ZIP-Verzeichnis umgeht die neue Prüfung aus R2. | Probe und Test mit manipulierten Headern | Widerlegt: `zipfile` liest nur die angegebene Größe, danach „Bad CRC-32“ → `IMPORT_FILE_UNREADABLE`. |
| V4 | Zwei identische Buchungen eines Tages in zwei Dateien sind ein Fehler der Duplikaterkennung. | Durchdacht beim Schreiben des Tests | Kein Fehler, sondern nicht entscheidbar → als Grenze R17 dokumentiert. |

## 6. Ohne Befund geprüft (Auswahl)

- **Krypto:** neue Zufallsnonce pro Verschlüsselung, AAD `"{tabelle}:{id}"`, zwei HKDF-Teilschlüssel mit versioniertem `info` (jetzt auch durch Test belegt, R9), Schlüssel streng Base64 mit 32 Byte, nie selbst erzeugt.
- **Alles oder nichts:** Parser sammelt alle Zeilenfehler; Speichern in einer DB-Transaktion mit Rollback (Mutanten M06, M25, M26 erkannt).
- **Manuelle Korrekturen bleiben** bei Re-Import (ADR-022): vorhandene Fingerabdrücke werden übersprungen, nie überschrieben.
- **XSS:** kein `v-html` im Frontend; Serverdaten nur per Text-Interpolation (Test mit `<img onerror>` in Meldung, Mutante F14).
- **Skalierung der Zugriffsstrategie (ADR-032):** Alles wird bei jeder Abfrage entschlüsselt. Gemessen (Windows, Python 3.12): Filterwechsel (Liste + Summen) bei 1 000 / 5 000 / 10 000 / 20 000 Transaktionen 0,07–0,10 / 0,28–0,30 / 0,43–0,56 / 0,78–0,94 s – linear, auch nach vielen Jahren unter 1 s.
- **Architekturregeln:** `lint-imports` 3 Verträge eingehalten, auch nach den Phase-4-Änderungen.
- **Vertrag:** `docs/openapi.json` entspricht der App (neuer Test).

## 7. Bewertung des AI-Reviews

- **Wirksam war die Kombination aus Lesen und Messen.** Beim Lesen fiel R3 (keine Längengrenze) erst über die Probe zu R2 auf; R9–R12 fand das Lesen gar nicht – sie kamen aus der Mutationsanalyse. Ein Review, der nur den Code liest, hätte die Testlücken übersehen, weil die betroffenen Tests von ihren Namen her richtig aussahen.
- **Fehlalarme:** 4 von 29 geprüften Punkten waren widerlegte Vermutungen (Abschnitt 5). Ohne die Regel „erst belegen, dann zählen“ wären V1 und V4 als Fehler gemeldet und womöglich „behoben“ worden – V1 mit unnötigem Code, V4 mit einer Änderung, die echte Re-Importe doppelt anlegt.
- **Probe, die still nicht greift:** Die erste ZIP-Bomben-Probe ersetzte den Platzhalter in der falschen XML-Datei; der Parser bekam die harmlose Datei und das Ergebnis sah unauffällig aus. Erst die Kontrolle „ist der Text wirklich lang?“ zeigte das. Ohne diese Kontrolle wäre F8 fälschlich als unkritisch bestätigt worden.
- **Was der Review nicht leistet:** Er prüft nicht mit echten George-Exporten, nicht im Browser und nicht auf macOS. Fachliche Entscheidungen (R14, R18) kann er nur vorbereiten.
