# Agent F – Unabhängiger Review (Korrektheit, Sicherheit, Refactoring)

**Ausgeführt von:** Claude (Subagent „Agent F – Review“), nach den Agents A–E
**Datum:** 2026-12-09

## Auftrag (gekürzt)
Den von den Agents A–E erzeugten Code kritisch prüfen, wie ein Reviewer, der für das Ergebnis geradesteht. Schwerpunkte:
(1) bekannte Fehlklassifikation „Maria Hofer“ → Groceries und dieselbe Fehlerklasse bei anderen Händlern,
(2) Sicherheit (Krypto, Fehlermeldungen, Host-Header, Upload-Limit, Pfad-Traversal, Geheimnisse, Swagger, Abhängigkeiten),
(3) Korrektheit gegen die Architektur, (4) Meldungen von Agent E (`DuplicateFingerprintError` → 500, `MissingKeyError`-Hinweis),
(5) 1–3 gezielte Refactorings, (6) kurzer Blick aufs Frontend. Für jeden echten Fund erst einen roten Test, dann den Fix.
Kein Commit, keine neuen Pakete, import-linter bleibt grün.

Vorgehen: Code gelesen (nicht nur Tests), Verdachtsfälle zuerst mit kleinen Probe-Skripten gegen den echten Code
bestätigt, dann Test → Fix → ganze Suite.

## Ergebnis in Zahlen
| | vorher | nachher |
|---|---|---|
| Tests (`pytest`) | 376 grün | **443 grün** (+67) |
| NFR3-Quote (`tests/domain/test_nfr3_accuracy.py`, Datensatz unverändert) | 70/77 = 90,9 % | **71/77 = 92,2 %** |
| `lint-imports` | 3 Verträge eingehalten | 3 Verträge eingehalten |
| `ruff check src tests scripts` | keine Funde | keine Funde |
| `npm run build` | – | grün |
| Kategorisierung 1000 Zeilen (Mikromessung) | ≈ 0,12–0,13 s | ≈ 0,12 s (unverändert) |

Der NFR3-Datensatz wurde **nicht** verändert, damit vorher/nachher vergleichbar bleibt. Die neuen Fälle (Personen, Ortsnamen)
stehen als eigene Tests in `tests/adapters/classification/test_directory.py`.

## Funde
| Nr. | Bereich | Befund | Schwere | Status |
|---|---|---|---|---|
| F1 | Kategorisierung | Händlernamen, die auch Personennamen sind, treffen Überweisungen an Personen: „Maria Hofer“ → Groceries; ebenso Felber, Anker (Groceries), Doppler (Transport), Sacher, Demel, Aida (Restaurants), Penny (Groceries), Zara, Thalia, Douglas, Conrad, Leiner (Shopping). Bei **Eingängen** zählte so eine Rückzahlung einer Person sogar als Erstattung und **minderte** die Ausgaben der Kategorie. | mittel (stille Fehlkategorisierung, verfälscht Summen) | behoben |
| F2 | Kategorisierung | Muster `*bad` (Freizeit) trifft österreichische Ortsnamen „Bad Ischl“, „Bad Aussee“ … → eine Bäckerei oder ein Gasthof dort wird „Entertainment & Leisure“. | niedrig–mittel | behoben |
| F3 | API / Import | Zwei gleichzeitige Importe derselben Buchungen: Prüfung (`existing_fingerprints`) und Speichern sind getrennte Schritte, der zweite scheitert am UNIQUE-Index → **500 INTERNAL_ERROR** „unerwarteter Fehler“, obwohl nichts kaputt ist (von Agent E/B gemeldet, hier nachgestellt). | niedrig (selten), aber irreführend | behoben: 409 `IMPORT_CONFLICT` |
| F4 | Sicherheit / Host-Prüfung | `host_name()` schnitt alles nach dem letzten „:“ ab, ohne den Port zu prüfen: `localhost:8000@evil.example`, `localhost:evil.example`, `127.0.0.1:` wurden **akzeptiert**. | niedrig (Browser senden solche Host-Header bei DNS-Rebinding nicht; trotzdem Prüfung lückenhaft) | behoben |
| F5 | Betrieb / Meldung | `MissingKeyError` empfahl einen Python-Einzeiler statt des mitgelieferten `python -m expense_tracker.bootstrap.keygen` (Meldung Agent E). Gleiches in `.env.example`. | kosmetisch/Usability | behoben |
| F6 | Codequalität | `_pattern_length` rechnete bei jedem Treffer die Vergleichsform des Musters neu; Musterparsing (Wildcard-Erkennung, Normalisierung) an zwei Stellen. | niedrig | Refactoring R1 |
| F7 | Codequalität | `ImportTransactions.execute` baute die `Transaction` inline in der Schleife (≈ 20 Zeilen), die fünf Schritte aus architecture.md 9.3 waren schwer zu erkennen. | niedrig | Refactoring R2 |
| F8 | Sicherheit / XLSX | Eine XLSX unter 10 MB kann entpackt sehr groß sein (ZIP-Bombe); openpyxl läuft read-only, `MAX_DATA_ROWS = 100 000` begrenzt nur Zeilen, nicht die Länge einzelner Zellen. | niedrig (lokale App, Nutzer:in lädt eigene Dateien) | bewusst belassen, siehe unten |
| F9 | Codequalität | `MappedFileParser._rows_from_records` und `readers.decode_text` haben eine zyklomatische Komplexität > 8 (`ruff C901`). | niedrig | bewusst belassen, siehe unten |
| F10 | Kategorisierung | Weitere Mehrdeutigkeiten: „Spital“ (Ortsname Spital am Pyhrn), „Nordsee“ (Urlaub), „der mann“ als Phrase. | niedrig | „der mann“ mit F1 abgedeckt, Rest belassen |

### Ohne Befund geprüft
- **Krypto (B):** AES-256-GCM über `cryptography`, 12-Byte-Nonce aus `os.urandom` pro Verschlüsselung (auch bei `update_transaction` neu),
  AAD = `"{tabelle}:{id}"`, HKDF-SHA256 mit getrennten, versionierten `info`-Werten (`set/enc/v1`, `set/dedupe/v1`), HMAC-SHA256 hex.
  Schlüssel: strikte Base64-Prüfung, genau 32 Bytes, nie selbst erzeugt. `key_check`: der Vergleich `plaintext != KEY_CHECK_PLAINTEXT`
  ist nicht konstantzeitig – unkritisch, weil der GCM-Tag (konstantzeitig in `cryptography`) schon geprüft ist und der Klartext öffentlich ist.
- **Fehlermeldungen:** `INTERNAL_ERROR` liefert nur die allgemeine Meldung; Details nur ins Server-Log (Test vorhanden). Host im Log mit `%r` (keine Log-Injection).
- **Upload-Limit:** `Content-Length` über dem Limit → sofort 413 ohne Lesen; sonst gezähltes Lesen mit Abbruch; Endpunkt prüft die Datei zusätzlich exakt. Speicher ≈ Limit + 64 KB.
- **Pfad-Traversal:** `/assets/../../secret.txt`, `%2e%2e`, `..%2f` gegen eine echte `dist` mit Datei daneben → 404 (Starlette `StaticFiles` prüft den Pfad); `/` liefert nur `index.html`.
- **CSV-/Formel-Injection:** Es gibt keinen Export. Der Parser liest XLSX mit `data_only=True`, Formeltext bleibt Text; das Frontend zeigt nur per Text-Interpolation an.
- **Geheimnisse:** keine Schlüssel im Repo (`git grep`), `.env`, `.env.*`, `*.db`, `data/` in `.gitignore`; Swagger UI/ReDoc aus (`docs_url=None`, `redoc_url=None`).
- **Abhängigkeiten:** 7 Laufzeitpakete, alle durch ADRs begründet; keine neuen hinzugefügt.
- **Architektur:** Import alles-oder-nichts (Parser sammelt alle Fehler, Speichern in einer Transaktion mit Rollback); Vorkommens-Nr. für zwei
  gleiche Buchungen am selben Tag (Beispieldatei SPAR 08.10.); manuelle Kategorie bleibt bei Re-Import (vorhandene Fingerabdrücke werden
  übersprungen, Test `test_manual_category_survives_reimport`); INCOME/UNKNOWN nicht manuell zuweisbar (`is_assignable`);
  Summen ohne INCOME, mit UNKNOWN, Erstattung mindert; Datumsgrenzen inklusive; Zeitstempel UTC-aware, API mit `Z`; Beträge durchgehend `int`, Parser über `Decimal`.
- **Frontend (D):** kein `v-html`, Fehler über `ProblemMessage` (nur Text), Beträge nur in `formatCents` für die Anzeige geteilt, keine Fachlogik.

## Details zu den wichtigsten Funden

### F1 – Personennamen als Händler („Maria Hofer“)
**Ursache.** `categorize` sucht jedes Muster als ganzes Wort im zusammengefügten Text „Partnername + Buchungstext“.
Für das Muster `hofer` ist „maria **hofer** rueckzahlung konzertkarten“ ein korrekter Wortgrenzen-Treffer – der Algorithmus
kann eine Person nicht von einer Filiale unterscheiden. Probe gegen das ausgelieferte Verzeichnis (Auszug):

```
Maria Hofer   | Rueckzahlung Konzertkarten  (-45,00) -> GROCERIES, rule
Maria Hofer   | Rueckzahlung                (+45,00) -> GROCERIES, rule   ← mindert die Groceries-Summe!
Anna Doppler  | Geschenk                             -> TRANSPORT, rule
Aida Kovac    | Babysitting                          -> RESTAURANTS_CAFES, rule
Michael Douglas | Anteil Urlaub                      -> SHOPPING, rule
```
(„Müller“ allein hatte Agent A schon bewusst weggelassen; SPAR, BILLA, BIPA, Shell, Post sind keine gängigen Personennamen in Österreich
und wurden nicht markiert.)

**Verworfene Alternativen.**
- *Muster präzisieren* (`hofer dankt`, `hofer fil`): verliert Kartenzahlungen wie „K1 … HOFER 2201 1100 WIEN“ und Kreditkartenzeilen „THALIA“.
- *Allgemeine Personennamen-Heuristik* („zwei Wörter ohne Ziffern“): hätte „Magenta Telekom“ oder „Wiener Linien“ ebenfalls ausgeschlossen.

**Lösung: Kontextpflicht für markierte Einträge.** Ein `~` vor dem Muster (analog zu Agent As `*`) kennzeichnet einen Händlernamen, der auch
Personenname ist. Er trifft nur, wenn der Text Händlerkontext zeigt – einer von vier gut erklärbaren Hinweisen:
1. Partnername ist **nur** der Name, ggf. mit Filialnummer („THALIA“, „HOFER 0123“) – eine Person hätte Vor- und Nachnamen.
2. Kartenzahlungs-Hinweis im Text: „POS“, „K1“…„K9“ (George-Kartennummer), „Kartenzahlung“.
3. Rechtsform im Text: „GmbH“, „GesmbH“, „AG“, „KG“.
4. Direkt nach dem Namen ein Filialzusatz oder eine Shop-Domain: „HOFER DANKT“, „HOFER FIL.“, „ZARA.COM“.

Markiert wurden 14 Einträge: `~hofer, ~felber, ~anker, ~doppler, ~leiner, ~sacher, ~demel, ~penny, ~aida, ~zara, ~thalia, ~douglas, ~conrad, ~der mann`.
Grundsatz: Im Zweifel lieber UNKNOWN (sichtbar markiert, US-03 korrigierbar) als eine falsche Kategorie, die niemand bemerkt.

Vorher (`domain/categorization.py`):
```python
found = regex.search(text)
if found is None:
    continue
rank = (-_pattern_length(entry), found.start(), entry.pattern)
```
Nachher:
```python
found = compiled.regex.search(text)
if found is None:
    continue
if compiled.needs_context and not _has_merchant_context(compiled, text, found.end(), counterparty):
    continue
rank = (-compiled.length, found.start(), entry.pattern)
```
Verzeichnis-Adapter: `~` wird beim Validieren akzeptiert, `~` allein ist ungültig, „hofer“ und „~hofer“ gelten als doppelt.

**Was nicht auf Anhieb funktionierte.**
- Erste Fassung kannte nur die Hinweise 2–4. Der **Demo-Szenario-Test von Agent E schlug fehl** (Kreditkarte: `unknown` 2 statt 0):
  Die Kreditkarten-XLSX hat Zeilen wie „THALIA | Thalia Wien Mitte“ und „DOUGLAS | Douglas Wien Mariahilf“ – ohne POS/K1, weil auf einer
  Kreditkartenabrechnung jede Zeile eine Kartenzahlung ist. Darauf kam Hinweis 1 („Partnername ist nur der Name“) dazu; er deckt auch
  „HOFER 0123“ ohne weiteren Text ab und erkennt „Hofer Maria“ (Nachname zuerst) weiterhin als Person.
- Einer meiner eigenen Testfälle war falsch: „Josef Felber | Miete Garage“ wird zu Recht über `miete` → Housing erkannt; der Test hatte
  nur „kein Verzeichnistreffer“ geprüft. Beschreibung auf „Rueckzahlung Auslage“ geändert.

**Bekannte Grenzen.** „Pos.“ als Rechnungsposition oder eine Rechtsform im Verwendungszweck einer Privatüberweisung erzeugen weiterhin
Kontext. Eine Händlerzahlung ohne jeden Hinweis (z. B. Partner „Zara Österreich“, Text „Bestellung“) bleibt UNKNOWN.

**NFR3:** 70/77 (90,9 %) → **71/77 (92,2 %)**; behoben ist genau die Zeile „Maria Hofer“. Die übrigen 6 Fehlschläge sind fehlende Händler
bzw. „YOUTUBEPREMIUM“ (siehe A-Log) – unverändert, keine Verschlechterung.

### F2 – Ortsname „Bad …“
`*bad` (links offen) trifft auch das alleinstehende Wort „bad“. Ersetzt durch `*hallenbad`, `*freibad`, `*strandbad`, `*familienbad`,
`amalienbad`, `stadionbad`, `dianabad`. Tests: „BAECKEREI GRUBER 4820 BAD ISCHL“ ist nicht mehr Freizeit, „HALLENBAD HIETZING“ und
„STRANDBAD GAENSEHAEUFEL“ schon.

### F3 – 500 bei gleichzeitigem Import → 409 `IMPORT_CONFLICT`
Nachgestellt: Datei importieren, dann `existing_fingerprints` „nichts vorhanden“ melden lassen (= Wettlauf) und erneut importieren:
vorher `500 INTERNAL_ERROR` „Im Server ist ein unerwarteter Fehler aufgetreten“. Der Zustand ist aber völlig in Ordnung (Rollback,
nichts doppelt), und ein erneuter Versuch löst das Problem. Ein 500 ist hier falsch und lässt Nutzer:innen an Datenverlust denken.

**Vertragsänderung (additiv, Begründung):** neue Klasse `ImportConflict(ApplicationError)` mit `code = "IMPORT_CONFLICT"` in
`application/errors.py`. Nur ergänzt, nichts geändert. Nötig, weil die Anwendungsschicht `sqlite3` nicht kennen darf und
die HTTP-Abbildung über den `code` läuft. `DuplicateFingerprintError` (Adapter) erbt jetzt von `ImportConflict`.
HTTP: `IMPORT_CONFLICT` → 409 „Import-Konflikt“; ergänzt in `problems.py`, `routes.py` (OpenAPI-Antwort 409), `docs/architecture.md` 8.8,
`docs/openapi.json` (neu exportiert) und `frontend/src/api/types.ts` (`ErrorCode`). Das Frontend zeigt `detail` ohnehin generisch an.

Vorher (`sqlite_repository.py`):
```python
class DuplicateFingerprintError(ApplicationError):
    code = "INTERNAL_ERROR"
...
raise DuplicateFingerprintError("Die Transaktionen konnten nicht gespeichert werden, weil mindestens eine bereits vorhanden ist. …")
```
Nachher:
```python
class DuplicateFingerprintError(ImportConflict):   # code = "IMPORT_CONFLICT" -> 409
...
raise DuplicateFingerprintError(
    "Ein anderer Import mit denselben Buchungen lief gleichzeitig. Es wurde nichts gespeichert. "
    "Bitte den Import erneut starten – bereits vorhandene Buchungen werden dann übersprungen.")
```
Test `test_concurrent_import_race_is_conflict_not_internal_error`: 409, nichts doppelt (60 Transaktionen), erneuter Import → 60 übersprungen.

### F4 – Host-Header-Prüfung
Vorher (`middleware.py`):
```python
return value.rsplit(":", 1)[0] if ":" in value else value
```
`"localhost:8000@evil.example".rsplit(":", 1)[0]` ergibt `"localhost"` → erlaubt. Nachher wird der Header nach RFC 9110 7.2 streng geparst
(Name ohne `:`/`@`/`/`, optional `:` + 1–5 Ziffern; IPv6 in Klammern); alles andere ergibt `""` und wird abgelehnt:
```python
_HOST_HEADER = re.compile(r"(?P<name>\[[0-9a-f:.]+\]|[^:@/\[\]\s]+)(?::(?P<port>\d{1,5}))?")
found = _HOST_HEADER.fullmatch(header_value.strip().lower())
return found["name"] if found else ""
```
Neue Ablehnungsfälle im Test: `localhost:8000@evil.example`, `localhost:evil.example`, `127.0.0.1:`, `localhost:99999999`, `[::1]:8000`
(Backend bindet nur IPv4), `localhost.:8000`, `127.0.0.1:8000:8000`. Groß-/Kleinschreibung bleibt egal (`LOCALHOST:8000` erlaubt).
`127.0.0.1:` (leerer Port) wäre laut RFC zulässig; wird bewusst strenger abgelehnt, Browser senden das nicht.

## Refactorings
**R1 – Muster einmal übersetzen (`domain/categorization.py`).** Vorher: `_compile` lieferte nur die Regex; `_pattern_length` normalisierte das
Muster bei jedem Treffer erneut, Wildcard-Handling stand an zwei Stellen. Nachher: `_compile` liefert ein `_CompiledPattern(regex, length,
needs_context)` (gecacht); Wortgrenzen als benannte Konstanten `_LEFT_BOUNDARY`/`_RIGHT_BOUNDARY`, die auch die Kontext-Regexe nutzen.
Grund: Die neue Kontextpflicht (F1) brauchte ohnehin eine dritte Eigenschaft pro Muster; ohne den Umbau wäre das Musterparsing an drei
Stellen verteilt gewesen. Laufzeit gemessen: unverändert (≈ 0,12 s für 1000 Zeilen) – ein Geschwindigkeitsgewinn wird **nicht** behauptet.

**R2 – `ImportTransactions.execute` lesbarer.** Vorher: 18-zeilige Schleife mit inline gebauter `Transaction`. Nachher:
```python
items = [(self._new_transaction(account_id, row, directory, now), fp) for row, fp in new_rows]
```
`execute` zeigt jetzt die fünf Schritte aus architecture.md 9.3 auf einen Blick; Schritt 4 nennt den möglichen `ImportConflict`. Verhalten
unverändert (25 Use-Case-Tests und Demo-Szenario grün).

Bewusst **kein** drittes Refactoring: Die übrigen Kandidaten (doppelter Tiebreak in `query._sort_key`, zweimal `_CODES.get(…)` in `problems.py`)
sind Kosmetik ohne Nutzen für Wartbarkeit oder Korrektheit.

## Bewusst NICHT geändert
- **F8 XLSX-ZIP-Bombe:** Ein Schutz bräuchte eine Prüfung der entpackten Größe vor openpyxl (z. B. Summe `ZipInfo.file_size`). Für eine
  lokale App, in die Nutzer:innen ihre eigenen Bankexporte laden, ist das Risiko gering; als Hinweis für Agent G/H notiert, nicht still eingebaut.
- **F9 Komplexität im Parser:** `_rows_from_records`/`decode_text` sind verzweigt, aber mit 94 Tests gut abgedeckt; ein Umbau kurz vor der
  Abgabe brächte mehr Risiko als Nutzen.
- **NFR3-Datensatz** unverändert (Vergleichbarkeit). Neue Fälle als eigene Tests.
- **Fingerabdruck-Text** (`normalize_text`) unverändert – eine Änderung würde vorhandene Datenbanken bei Re-Import doppelt befüllen.
- **„YOUTUBEPREMIUM“, „UBER *EATS“** (offene Punkte aus A-Log): andere Fehlerklasse (zusammengeschriebene Namen), nicht Teil dieses Auftrags.
- **Commits:** keine (Auftrag).

## Geänderte Dateien
`domain/categorization.py`, `adapters/outbound/classification/{directory.py, merchants.json}`, `application/errors.py` (additiv),
`application/use_cases/import_transactions.py`, `adapters/outbound/persistence/sqlite_repository.py`,
`adapters/outbound/crypto/key_provider.py`, `adapters/inbound/http/{middleware.py, problems.py, routes.py}`;
Tests: `tests/domain/test_categorization.py`, `tests/adapters/classification/test_directory.py`, `tests/adapters/crypto/test_crypto.py`,
`tests/adapters/persistence/test_sqlite_repository.py`, `tests/integration/{test_api_errors.py, test_api_security_and_shell.py}`;
außerdem `.env.example`, `docs/architecture.md` (8.8), `docs/openapi.json`, `frontend/src/api/types.ts`, dieses Protokoll.

## Testergebnis
- `cd backend && pytest`: **443 passed** (vorher 376). Rote Tests vor jedem Fix: F1/F2 16 Fehlschläge + 3 (Validierung des `~`), F4 4.
  F3/F5: Tests vor dem Fix geschrieben; der Lauf brach schon beim Sammeln ab (`ImportConflict` existierte noch nicht) – rot.
- `lint-imports`: 3 Verträge eingehalten. `ruff check src tests scripts`: All checks passed.
- `cd frontend && npm run build`: erfolgreich.
