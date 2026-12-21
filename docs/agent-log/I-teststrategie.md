# Agent I – Teststrategie, Messung und Mutationsanalyse

**Ausgeführt von:** Claude (Opus 5.5), sequenziell in einer Sitzung mit J, K und L (kein eigener Sub-Agent)
**Datum:** 2026-12-20/21

## Auftrag (gekürzt)
Phase 4 vorbereiten und messen: Repository und bisherige Arbeitsweise lernen, Teststrategie festlegen, Werkzeuge für
Testabdeckung einrichten, den Ausgangsstand messen und prüfen, ob die in Phase 3 von AI geschriebenen Tests relevante
Fehler überhaupt erkennen. Gefundene Lücken mit Tests schließen. Kein Commit (Review durch das Team vorher).

## Ausgangslage
- Phase 3: 457 Tests, alle grün, aber noch nie auf Windows ausgeführt; keine Frontend-Tests; Abdeckung nie gemessen.
- Rechner: Windows 10, Python 3.12.2, Node 20.14. Node 20.14 liegt **unter** der Vorgabe von Vite 8 (^20.19 oder ≥ 22.12):
  `npm run build` bricht mit einem Ladefehler in `rolldown` ab. Die README nennt die Vorgabe bereits; für Phase 4 wurde
  ein portables Node 22.24 (Prüfsumme gegen `SHASUMS256.txt` geprüft) nur für diese Sitzung verwendet, das System-Node blieb unverändert.
- Erster Lauf auf Windows: **457 passed**, `lint-imports` 3 Verträge eingehalten, `ruff` ohne Funde, 2 Warnungen
  (Deprecation in einer Klassen-Fixture, `httpx` in `starlette.testclient`).

## Was gebaut wurde
| Datei | Inhalt |
|---|---|
| `backend/pyproject.toml` | `pytest-cov` (dev), `[tool.coverage]` mit Zweigabdeckung und Schranke `fail_under = 94` |
| `backend/scripts/mutation_check.py` | Gezielte Mutationsanalyse: 43 Backend- und 16 Frontend-Mutanten, arbeitet in einer temporären Kopie |
| `.gitignore` | Abdeckungsberichte und Arbeitskopie der Mutationsanalyse |
| `backend/tests/adapters/crypto/test_crypto.py` | Test zu getrennten HKDF-Teilschlüsseln verschärft (Mutante M03) |
| `backend/tests/adapters/http/test_middleware.py` | neu: Upload-Limit liest den Body nicht (Mutante M31) |
| `backend/tests/integration/test_tampered_database.py` | neu: manipulierte Datenbank → allgemeine Meldung (Mutante M34) |
| `backend/tests/adapters/parsing/test_mapped_file_parser.py` | XLSX-Formelzelle (Mutante M40) |
| `backend/tests/adapters/classification/test_directory.py` | Klassen-Fixture als `classmethod` (Deprecation-Warnung) |

## Entscheidungen
- **Mutationsanalyse statt nur Abdeckung.** Die Abdeckung lag schon bei 94 %. Sie zeigt nur, dass Code *ausgeführt* wurde,
  nicht, dass ein Test einen Fehler darin bemerkt. Deshalb 40 (später 43) gezielte Mutanten an den neuralgischen Stellen aus
  `implementation.md` 11 – je ein typischer Programmierfehler mit der verletzten Anforderung.
- **Eigenes kleines Skript statt `mutmut`.** `mutmut` 3 läuft unter Windows nicht direkt und erzeugt Tausende zufälliger
  Mutanten, die einzeln bewertet werden müssten. Die gezielte Auswahl ist nachvollziehbar und in 6 Minuten durchgelaufen;
  Nachteil: Sie findet nur, woran man beim Auswählen denkt (siehe Grenzen in `testing.md`).
- **Arbeitskopie statt Arbeitsbereich.** Das Skript kopiert `backend/` und `samples/` in einen Temp-Ordner, setzt einen
  frischen Bytecode-Cache pro Lauf (`PYTHONPYCACHEPREFIX`) und prüft vorher, dass wirklich die Kopie importiert wird.
  So kann eine abgebrochene Analyse den Code nie verändert zurücklassen.
- **Abdeckungsschranke 94 %** (knapp unter dem Messwert): Ein Rückgang fällt auf; kein Anreiz, Tests nur für die Zahl zu schreiben.

## Ergebnis der Mutationsanalyse (Ausgangsstand, vor neuen Tests)
**36 von 40 Mutanten erkannt (90 %).** Die vier Überlebenden:

| Mutante | Eingebauter Fehler | Warum kein Test rot wurde | Behebung |
|---|---|---|---|
| M03 | Gleicher Teilschlüssel für Verschlüsselung und Fingerabdruck | Der Test `test_fingerprint_key_differs_from_encryption_key` verglich nur mit einem HMAC über den **Hauptschlüssel** – sein Name versprach mehr, als er prüfte | Test vergleicht jetzt mit beiden HKDF-Teilschlüsseln |
| M31 | Upload-Limit-Middleware abgeschaltet | Der Integrationstest prüfte nur Status 413 – den liefert auch der Endpunkt, nachdem er die ganze Datei gelesen hat | Unit-Test der Middleware zählt gelesene Body-Teile und App-Aufrufe |
| M34 | Interne Anwendungsfehler geben Details nach außen | Der Pfad (z. B. `DecryptionError` zur Laufzeit) wurde nie über die API ausgelöst (Coverage: Zeilen nie ausgeführt) | Integrationstest mit manipulierter DB-Datei |
| M40 | XLSX: Formeln statt berechneter Werte | Keine Testdatei enthielt eine Formelzelle | Test mit Formel + zwischengespeichertem Wert |

Danach: 40/40. Nach den Funden aus J und L kamen M41–M43 dazu (Rot-Nachweis der neuen Tests); Endstand siehe `testing.md`.

## Was nicht auf Anhieb funktionierte
- **Zusammenfassung von pytest fehlte:** `addopts` enthält schon `-q`, ein zweites `-q` unterdrückt die Zeile „457 passed“.
  Für Messläufe `-o addopts=…` verwendet.
- **Skript meldete eine Logzeile als roten Test:** Die Suche nach „ERROR “ traf mitgeschnittene Logzeilen
  („ERROR    expense_tracker.http…“). Jetzt nur noch Zeilen der pytest-Zusammenfassung („FAILED tests/…“).
- **Baseline in der Kopie rot:** Der neue Vertragstest (J) liest `docs/openapi.json` und `frontend/src/api/types.ts`; die fehlten
  in der Arbeitskopie. Beide werden jetzt mitkopiert.
- **Umlaute in der Windows-Konsole:** `sys.stdout.reconfigure(encoding="utf-8")` im Skript.
- **npm-Fehler „Cannot read properties of null (reading 'edgesOut')“** beim Installieren von Vitest (Fehler in npm 10.9,
  Auflösung optionaler Peer-Abhängigkeiten). Mit `npx npm@11` installiert; die entstandene `package-lock.json` (nur
  Ergänzungen) lässt sich mit npm 10 per `npm ci` installieren – geprüft.

## Abweichungen von der Architektur
Keine. Neue Werkzeuge nur als Entwicklungsabhängigkeiten (`pytest-cov`; Frontend siehe K-Log).

## Testergebnis
- Ausgangsstand: 457 passed, Abdeckung 94 % (Zeilen 95,6 %), Mutationswert 36/40.
- Nach diesem Schritt: alle vier Überlebenden erkannt; `lint-imports` 3/3, `ruff` ohne Funde.
