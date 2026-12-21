# Agent G – Integration: Ende-zu-Ende testen, Fehler analysieren und beheben

**Ausgeführt von:** Claude (Subagent „Agent G – Integration“), nach den Agents A–F
**Datum:** 2026-12-09

## Auftrag (gekürzt)
Die fertige App aus Sicht einer echten Nutzerin und einer Entwicklerin prüfen, die das Repository frisch klont:
(1) frischer Setup-Test nur mit Standardbefehlen, geprüfte Befehlsfolge für die README (macOS/Linux + Windows),
(2) Demo-Szenario aus `docs/mvp.md` Ende-zu-Ende im Browser inkl. Screenshots, (3) NFR1 Ende-zu-Ende,
(4) jeden Fehler nach dem Kursmuster **Symptom → Ursachenanalyse → Fix → Test** beheben (Ursache statt Symptom),
(5) alle Prüfungen grün, keine Laufzeitdaten im Repo. Kein Commit, keine neuen Abhängigkeiten.

## Vorgehen und Werkzeuge
- `git clone /home/claude/set /tmp/fresh`, dort **Python 3.11.18** (Mindestversion laut `pyproject.toml`) in einem neuen venv,
  Node 22.23 / npm 10.9. Die Entwicklungs-venv (Python 3.13) wurde nur für die Abschlussprüfung im Original-Repo benutzt.
- Browser: vorhandenes `/usr/bin/google-chrome` (headless), gesteuert mit der bereits global vorhandenen Playwright-Bibliothek.
  Testskripte lagen nur in `/tmp/e2e`, nichts installiert, nichts davon im Repo.
- Die Klicks im Browser sind echte UI-Aktionen (Dialog „Neues Konto“, Select-Felder, Datei-Input, „Importieren“, Kategorie-Dropdown,
  Filter-Felder). Die einzige Ausnahme ist der Betriebssystem-Dateidialog: Playwright setzt die Datei direkt in das `<input type="file">`.
- Unabhängige Gegenprobe der Summen: Beispieldateien separat mit `csv`/`openpyxl` + `Decimal` aufsummiert (nicht mit dem App-Code).
- Nicht möglich: echter Test auf macOS oder Windows (nur Linux-Container). Die Windows-Fälle (Kodierung der `.env`) wurden
  mit den exakten Bytes nachgestellt, die Windows PowerShell 5.1 schreibt.

## Setup – geprüfte Befehlsfolge

Voraussetzungen: **Python ≥ 3.11** (`requires-python = ">=3.11"`; mit 3.11.18 frisch installiert und alle Tests grün, mit 3.13 ebenfalls),
**Node.js ^20.19 oder ≥ 22.12** (Vorgabe von `vite` 8 und `@vitejs/plugin-vue` 6 in `engines`; geprüft mit 22.23), npm (bei Node dabei).
Die `package-lock.json` enthält die nativen Pakete für macOS (x64/arm64) und Windows (x64/arm64), `npm ci` funktioniert also plattformübergreifend.
Hinweis macOS: Das vorinstallierte `python3` ist je nach Version älter als 3.11 – dann Python von python.org oder Homebrew verwenden.

### macOS / Linux (Terminal, im Repository-Ordner)
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e "backend[dev]"
cd frontend && npm ci && npm run build && cd ..
echo "SET_MASTER_KEY=$(python -m expense_tracker.bootstrap.keygen)" > .env
expense-tracker                      # → http://127.0.0.1:8000/  (Beenden: Strg+C)
```

### Windows (PowerShell, im Repository-Ordner)
```powershell
py -3 -m venv .venv                  # oder: python -m venv .venv
.\.venv\Scripts\Activate.ps1         # falls gesperrt: Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
pip install -e "backend[dev]"
cd frontend; npm ci; npm run build; cd ..
"SET_MASTER_KEY=$(python -m expense_tracker.bootstrap.keygen)" | Set-Content -Encoding ascii .env
expense-tracker                      # → http://127.0.0.1:8000/  (Beenden: Strg+C)
```
`keygen` schreibt den Schlüssel auf stdout und den Hinweis auf stderr; deshalb landet in `.env` nur die Zeile `SET_MASTER_KEY=…`.
Seit Fix G2 funktioniert auch `… > .env` bzw. `Out-File` in Windows PowerShell 5.1 (UTF-16 bzw. UTF-8 mit BOM).

### Später erneut starten
```bash
source .venv/bin/activate            # Windows: .\.venv\Scripts\Activate.ps1
expense-tracker
```

### Geprüftes Verhalten je Startordner (nach den Fixes)
| Start aus | gefundene `.env` | Datenbank | Frontend |
|---|---|---|---|
| Repository-Wurzel | `./.env` | `<repo>/data/expenses.db` | `<repo>/frontend/dist` |
| `backend/` | `<repo>/.env` (Fallback) | `<repo>/data/expenses.db` | `<repo>/frontend/dist` |
| beliebiger anderer Ordner (`/tmp`) | `<repo>/.env` (Fallback) | `<repo>/data/expenses.db` | `<repo>/frontend/dist` |

Das gilt für die editierbare Installation (`pip install -e`), die die README verwenden soll. Bei einer nicht-editierbaren Installation
zeigen Repository-Pfade nicht ins Repo (siehe offene Punkte).

Ebenfalls geprüft: `pip install -e ".[dev]"` aus `backend/` (Variante aus CLAUDE.md) und `pip install -e "backend[dev]"` aus der Wurzel
liefern beide `expense-tracker`, `lint-imports` usw. Die Tests (`cd backend && pytest`) laufen im frischen Klon nach Fix G3 grün.

## Demo-Szenario Ende-zu-Ende (Browser, frische Datenbank)

| # | Schritt | Ergebnis |
|---|---|---|
| 1 | App starten, Seite öffnen | ✅ „Verbunden · 0 Konten · 0 Transaktionen · Daten lokal verschlüsselt“, leerer Zustand mit Anleitung |
| 2 | Konten „Girokonto“ und „Kreditkarte“ über „Neues Konto“ anlegen | ✅ 2 Konten; das zuletzt angelegte ist vorausgewählt |
| 3 | `george-girokonto-2026-10.csv` → Girokonto | ✅ „60 empfangen · 60 importiert · 0 Duplikate übersprungen · 4 unbekannt“ |
| 4 | `george-kreditkarte-2026-10.xlsx` → Kreditkarte | ✅ „25 empfangen · 25 importiert · 0 Duplikate übersprungen · 0 unbekannt“ |
| 5 | Ergebnis plausibel? | ✅ 85 Transaktionen, 3 × Income. Summe „Gesamt“ € 2.490,05. Gegenprobe aus den Rohdateien: Ausgaben −2.570,03 €, davon zwei Erstattungen (+49,99 MediaMarkt-Retoure, +29,99) mindern die Ausgaben = 2.490,05 € ✅. 4 UNKNOWN: Kaffeebohne, Figlmüller, Verein Kulturraum, M. Novak – nachvollziehbar (fehlender Händler bzw. Privatperson). |
| 6 | UNKNOWN „FIGLMUELLER“ (−24,50) → „Restaurants & Cafés“ | ✅ Zeile zeigt „Restaurants & Cafés · manuell“, Toast „Kategorie geändert“ |
| 7 | Summen ändern sich sofort | ✅ ohne Neuladen nach ≈ 0,6 s: Restaurants 90,90 € (5) → 115,40 € (6), UNKNOWN 86,00 € (4) → 61,50 € (3), Gesamt unverändert |
| 8 | Filter 01.10.–31.10.2026 + Kategorie Groceries | ✅ 36 Zeilen, Datum 01.10.–31.10.; Summe der Zeilen im Browser −948,21 € = Summenkarte „Groceries € 948,21 (36)“. Liste und Summen bekommen exakt dieselben Filterparameter. |
| 9 | App beenden (Strg+C) und neu starten | ✅ 85 Transaktionen da, FIGLMUELLER weiterhin „Restaurants & Cafés · manuell“ |
| 10 | Vorher „SQ *KAFFEEBOHNE“ vom 27.10. (liegt in der Überlappung) manuell korrigiert, dann `george-girokonto-2026-11.csv` → Girokonto | ✅ „68 empfangen · 59 importiert · 9 Duplikate übersprungen · 4 unbekannt“, 144 Transaktionen |
| 11 | Korrigierte Kategorie unverändert? | ✅ Kaffeebohne 27.10. bleibt `RESTAURANTS_CAFES/manual`; die neue Buchung vom 27.11. ist eine eigene Transaktion (UNKNOWN, auto) |
| 12 | `fehlerhaft-george.csv` | ✅ „Die Datei enthält 3 fehlerhafte Zeilen. Es wurden keine Daten übernommen.“ + Zeile 4 Betrag „12,3x“, Zeile 6 Datum „31.02.2026“, Zeile 8 fehlender Text; Zeilennummern = Zeilen der Datei inkl. Kopfzeile; danach weiter 144 Transaktionen. (Vor Fix G4 stand bei Zeile 8 das interne Feld „text“.) |
| 13 | Falsches Format (`kontoauszug.pdf`) | ✅ „Der Dateityp „.pdf“ wird nicht unterstützt. Bitte eine CSV- oder XLSX-Datei hochladen.“ Der Dateidialog bietet ohnehin nur `.csv,.xlsx` an (`accept`). |
| 14 | NFR4: Import in ≤ 3 Klicks | ⚠️ teilweise, siehe unten |

Browser-Konsole: außer den erwarteten 422/415-Antworten bei Schritt 12/13 keine Fehler, keine Vue-Warnungen.

### NFR4 – Klickzahl
- **Konto ist schon gewählt** (nur ein Konto vorhanden, direkt nach „Neues Konto“, oder dasselbe Konto wie beim vorigen Import):
  „Datei wählen“ (1) → Datei im Dateidialog öffnen (2) → „Importieren“ (3) = **3 Klicks ✅**.
- **Mehrere Konten und Kontowechsel** (im Demo-Szenario beim Girokonto-Import, weil nach dem Anlegen „Kreditkarte“ vorausgewählt ist;
  ebenso nach jedem Neuladen der Seite, weil die Kontoauswahl nicht gespeichert wird): + Dropdown öffnen + Konto wählen = **5 Klicks ❌**
  bei strenger Zählung.
- Verständliche Fehlermeldungen (zweiter Teil von NFR4): ✅ (Schritte 12, 13).
- Nicht als Fehler behoben, weil es eine Designfrage ist (Kontozuordnung ist Pflicht laut US-01). Vorschlag für Phase 4 siehe unten.

## NFR1 – Messung Ende-zu-Ende
`samples/benchmark-1000.csv` über die laufende App (uvicorn, echte DB-Datei) im Headless-Chrome importiert; gemessen vom Klick auf
„Importieren“ bis Statuszeile „1 000 Transaktionen“, 50 Tabellenzeilen gerendert, Summenkarte mit „Gesamt“ sichtbar und kein Ladeindikator:

| Lauf | Import-Antwort im UI | Tabelle + Summen gerendert | 200 Zeilen/Seite umschalten |
|---|---|---|---|
| 1 | 1,42 s | **1,46 s** | 1,66 s |
| 2 | 1,16 s | **1,22 s** | 1,71 s |
| 3 | 1,06 s | **1,39 s** | 2,10 s |

Grenze 10 s → **✅ NFR1 erfüllt** (≈ 1,2–1,5 s). Zum Vergleich nur HTTP mit `curl` (ohne Browser): Import 0,50 s, Liste 0,02 s, Summen 0,02 s.
Der Unterschied zu Agent E (0,27 s, TestClient) erklärt sich durch echten HTTP-Upload, Datei-DB und dass Chrome und Server sich
2 CPU-Kerne teilten. Ergebnis: „1 000 importiert · 61 unbekannt“.

## Gefundene Fehler

### G1 – Datenbank-Ort hängt vom Startordner ab („Daten weg“ nach Neustart aus anderem Ordner)
**Symptom.** Im frischen Klon mit minimaler `.env` (nur `SET_MASTER_KEY`, so wie es die naheliegende Befehlsfolge erzeugt) meldete die App
je nach Startordner eine andere Datenbank:
```
Start aus <repo>      → Datenbank: /tmp/fresh/data/expenses.db
Start aus <repo>/backend → Datenbank: /tmp/fresh/backend/data/expenses.db
Start aus /tmp        → Datenbank: /tmp/data/expenses.db
```
Wer die App einmal aus `backend/` (wie in CLAUDE.md) und später aus der Wurzel startet, sieht eine leere App – für US-05
(„Daten bleiben gespeichert“) und Schritt 5 des Demo-Szenarios sieht das wie Datenverlust aus. Dazu wird still eine neue,
leere Datenbank angelegt (mit demselben Schlüssel gibt es keine Fehlermeldung).

**Ursachenanalyse.** `load_settings` (`bootstrap/config.py`) verwendete als Standard `"./data/expenses.db"` und löste relative Pfade über
`env.origin.get("SET_DB_PATH", Path.cwd())` auf. Steht `SET_DB_PATH` in der `.env`, ist der Ordner der `.env` die Basis (stabil);
fehlt er, greift `Path.cwd()`. Die `.env` selbst wird dagegen aus drei Orten inkl. Repo-Wurzel gefunden – Schlüssel stabil, DB-Ort nicht.
Der bestehende Test `test_defaults_without_anything` hatte genau dieses Verhalten (DB im Arbeitsverzeichnis) festgeschrieben.

**Fix.** Ohne `SET_DB_PATH` gilt jetzt fest `DEFAULT_DB_PATH = <Repository>/data/expenses.db` (gleiche Basis wie die Suche nach
`.env` und `frontend/dist`). Explizite Werte bleiben unverändert (aus `.env` relativ zu deren Ordner, aus der echten Umgebung relativ zum
Arbeitsverzeichnis – übliches Verhalten). Kommentar in `.env.example` ergänzt.

**Test.** `test_default_db_path_does_not_depend_on_working_directory` (drei Startordner → ein Pfad); `test_defaults_without_anything`
an das neue, gewollte Verhalten angepasst. Manuell nachgeprüft: alle drei Startordner → `/tmp/fresh/data/expenses.db`.

### G2 – `.env` aus Windows PowerShell wird nicht oder mit Traceback gelesen
**Symptom.** Nachgestellt mit den Bytes, die Windows PowerShell 5.1 (Standard auf Windows 10/11) schreibt:
- `"SET_MASTER_KEY=…" > .env` bzw. `Out-File` ohne Angabe → **UTF-16 LE mit BOM** → Start bricht mit
  `UnicodeDecodeError: 'utf-8' codec can't decode byte 0xff in position 0` und vollem Python-Traceback ab.
- `Out-File -Encoding utf8` → **UTF-8 mit BOM** → der erste Name wird `"﻿SET_MASTER_KEY"`; die App meldet „Kein Schlüssel gefunden“,
  obwohl er in der Datei steht. (Im Container fiel das zuerst nicht auf, weil zufällig eine zweite `.env` in der Repo-Wurzel lag – geprüft
  wurde es danach isoliert über `load_environment({}, [datei])`.)

**Ursachenanalyse.** `load_environment` las mit `path.read_text(encoding="utf-8")`: weder BOM-Entfernung noch UTF-16. Außerdem lag der Aufruf
`load_environment()` in `bootstrap/main.build_app` **vor** dem `try`, der `ConfigError` in eine deutsche Meldung mit Exit-Code 2 übersetzt –
deshalb kam ein Traceback statt einer Meldung.

**Fix.** Neue Funktion `read_dotenv_file`: liest Bytes, UTF-16 bei UTF-16-BOM, sonst `utf-8-sig` (entfernt eine UTF-8-BOM);
nicht dekodierbar → `ConfigError` „Die Datei … ist keine gültige Textdatei (erwartet UTF-8) …“. `load_environment()` steht jetzt im `try`.
Keine neue Abhängigkeit (Standardbibliothek `codecs`, Quelle im Code zitiert).

**Test.** `test_dotenv_written_on_windows_is_read` (UTF-8 mit CRLF, UTF-8 mit BOM, UTF-16 LE) und `test_unreadable_dotenv_aborts_with_message`
(Meldung + Exit-Code 2 statt Traceback). Manuell: UTF-16-`.env` → App startet; kaputte Bytes → „Start abgebrochen: … keine gültige Textdatei …“, Exit 2.

### G3 – NFR3-Testdatensatz fehlt im Repository (frischer Klon: 2 Tests rot)
**Symptom.** `pytest` im frischen Klon: `446 passed, 2 errors` –
`FileNotFoundError: …/backend/tests/domain/data/nfr3_labeled.csv` in `test_nfr3_accuracy.py`. Im Original-Repo war alles grün.

**Ursachenanalyse.** `git check-ignore -v backend/tests/domain/data/nfr3_labeled.csv` → `.gitignore:34:data/`. Das Muster für die
Laufzeit-DB (`data/`) ist nicht verankert und trifft **jeden** Ordner namens `data` – auch die Testdaten von Agent A. Die Datei war
deshalb nie committet; der zentrale Nachweis für NFR3 (≥ 80 %) fehlte damit für alle, die das Repo klonen. Keine weiteren Dateien betroffen
(`git status --ignored` ohne Caches/Builds zeigte nur diesen Ordner).

**Fix.** `.gitignore`: `data/` → `/data/` und `/backend/data/` (die zwei Orte, an denen die App eine DB anlegt) sowie zusätzlich
`*.db-wal`, `*.db-shm`, `*.db-journal` (SQLite-Begleitdateien, die `*.db` nicht abdeckte). **Die Datei
`backend/tests/domain/data/nfr3_labeled.csv` erscheint jetzt als untracked und muss beim Commit mit `git add` aufgenommen werden**
(Agent G committet nicht).

**Test.** Neu `tests/integration/test_repository_hygiene.py` (9 Fälle, mit `git check-ignore --no-index`; ohne Git übersprungen):
Testdaten, Samples und `.env.example` nicht ignoriert; `data/*.db`, `-wal`/`-shm`, `.env`, `backend/.env` ignoriert. Mit altem `.gitignore`
rot (nfr3_labeled.csv), mit neuem grün. Im frischen Klon mit Python 3.11 danach: **457 passed**.

### G4 – Fehlermeldung zeigt internes Feld „text“ (UX, Demo-Schritt 12)
**Symptom.** „Zeile 8 – **text**: Weder Partnername noch Buchungstext ist ausgefüllt.“ – die anderen Zeilen zeigen „Betrag“/„Datum“.
**Ursachenanalyse.** Der Parser meldet für „weder Partner noch Text“ das Feld `"text"` (`mapped_file_parser.py`), die Übersetzungstabelle
`FIELD_LABELS` im Frontend (`format.ts`) kannte nur `amount`, `date`, `description` … – unbekannte Felder werden roh angezeigt.
Die Anzeige ist die richtige Stelle (das Backend liefert stabile technische Feldnamen, das Frontend die Beschriftung).
**Fix.** `text: 'Partner/Buchungstext'` in `FIELD_LABELS`. **Test.** Im Browser erneut geprüft (Screenshot `03-fehlermeldung.png`);
das Frontend hat noch keine Testinfrastruktur (Phase 4), `npm run build` inkl. `vue-tsc` grün.

### G5 – Fehlendes Frontend-Build: Browser zeigt nur JSON-404 (UX beim Setup)
**Symptom.** Wer `npm run build` vergisst (oder vor dem Build startet), bekommt unter `http://127.0.0.1:8000/` nur
`{"code":"NOT_FOUND","detail":"Die angeforderte Adresse gibt es nicht."}`. Der richtige Hinweis steht nur im Server-Log.
**Ursachenanalyse.** `_mount_frontend` (`adapters/inbound/http/app.py`) registrierte bei fehlendem `dist` gar keine Route für `/`.
**Fix.** In diesem Fall liefert `/` eine kurze deutsche HTML-Seite (Status 503) mit den Befehlen `npm ci` / `npm run build` und dem Hinweis,
das Backend neu zu starten. API, `/health` und 404 für unbekannte Pfade unverändert; nicht im OpenAPI-Dokument (`include_in_schema=False`).
**Test.** `test_api_runs_without_frontend` angepasst (503, HTML, enthält „npm run build“; `/api/v1/nichts` weiterhin Problem Details 404).

### Ohne Befund geprüft
Konten anlegen/Vorauswahl, Import CSV (UTF-16) und XLSX, Duplikaterkennung über Dateigrenzen, manuelle Kategorie bleibt bei Re-Import,
alles-oder-nichts bei fehlerhafter Datei, Typprüfung `.pdf`, Filter (Datum inklusive, Kategorie) – Liste und Summen konsistent,
Neustart/Persistenz, sauberes Beenden („Application shutdown complete“), Start ohne Schlüssel (deutsche Meldung, Exit 2).

## Geänderte Dateien
- `.gitignore` (G3), `.env.example` (Kommentar zu G1)
- `backend/src/expense_tracker/bootstrap/config.py` (G1, G2), `bootstrap/main.py` (G2)
- `backend/src/expense_tracker/adapters/inbound/http/app.py` (G5)
- `frontend/src/format.ts` (G4)
- Tests: `tests/integration/test_bootstrap.py` (+5 Tests, 1 angepasst), `tests/integration/test_api_security_and_shell.py` (1 angepasst),
  neu `tests/integration/test_repository_hygiene.py` (9 Tests)
- Neu `docs/screenshots/01-uebersicht.png`, `02-import-ergebnis.png`, `03-fehlermeldung.png`, `04-kategorie-korrigiert.png`
- **Beim Commit zusätzlich aufnehmen:** `backend/tests/domain/data/nfr3_labeled.csv` (bisher von `.gitignore` versteckt)

Architekturregeln: Änderungen nur in `bootstrap/`, im HTTP-Adapter und im Frontend; keine Vertragsdatei geändert; `lint-imports` grün.

## Was nicht auf Anhieb funktionierte
- Eigene Testskripte: Klick auf das verborgene Input des PrimeVue-MultiSelect wurde abgefangen (Selektor auf die Komponente umgestellt);
  die Statuszeile formatiert „1 000“ mit schmalem Leerzeichen (de-AT), die Warte-Bedingung suchte „1.000“. Beides Testskript, nicht App.
- Der UTF-8-BOM-Fall (G2) startete im ersten Versuch scheinbar fehlerfrei – nur weil die `.env` der Repo-Wurzel als Fallback den Schlüssel
  lieferte. Erst der isolierte Test zeigte den Fehler. Lehre: Konfigurationsfälle isoliert (explizite Dateiliste) testen.
- Beim NFR1-Lauf hat ein `pkill` im Messskript auch den Demo-Server beendet; neu gestartet, keine Auswirkung auf die Daten.

## Testergebnis
- `cd backend && pytest`: **457 passed** (vorher 443; +14). Im frischen Klon mit Python 3.11.18 ebenfalls 457 passed
  (nach Übernahme der Änderungen und der Datensatz-Datei).
- `lint-imports`: 3 Verträge eingehalten. `ruff check src tests scripts`: keine Funde.
- `cd frontend && npm run build` (inkl. `vue-tsc`): grün.
- Alle gestarteten Server- und Browserprozesse beendet. Im Repo keine `data/`, `*.db` oder `.env` (Laufzeitdaten nur in `/tmp/fresh`).

## Offene Punkte für Phase 4
1. **NFR4 bei mehreren Konten:** zuletzt verwendetes Konto merken (z. B. `localStorage`) und/oder Datei per Drag & Drop auf das Importfeld
   – dann auch bei Kontowechsel ≤ 3 Aktionen. Alternativ NFR4 im Team präzisieren („Konto gewählt“ als Ausgangszustand).
2. **Frontend-Tests** (Vitest + Vue Test Utils, ggf. Playwright-E2E nach dem Muster dieses Laufs) – G4 hätte ein Komponententest gefunden.
3. **Nicht-editierbare Installation** (`pip install .`): `_REPO_ROOT` zeigt dann nicht ins Repo (DB-Standardort, `frontend/dist`).
   Für das MVP reicht `pip install -e`; für eine Verteilung bräuchte es einen Datenordner pro Benutzer (z. B. `platformdirs` – neue Abhängigkeit).
4. **Kein Test auf echtem macOS/Windows** – vor der Abgabe einmal die README-Befehlsfolge auf beiden Systemen durchspielen.
5. 200 Zeilen pro Seite rendern ≈ 1,7–2 s (200 PrimeVue-Select-Felder). Unkritisch für NFR1; bei Bedarf Dropdown erst beim Klick rendern.
6. Aus F übernommen, weiterhin offen: XLSX-ZIP-Bombe (F8), Parser-Komplexität (F9).

## Nachtest auf macOS (manuell, Aliz, 2026-12-09)
- Rechner: macOS 26, Node 22.14. Das Standard-`python3` war **3.8.20** (pyenv) – zu alt.
- `pyenv install 3.12` scheiterte beim Kompilieren (`_curses`-Modul; Mischung aus MacPorts-`ginstall` und Homebrew-Bibliotheken, sehr altes `python-build`). Nicht weiter verfolgt.
- Lösung: vorhandenes Homebrew-Python verwendet, `/opt/homebrew/bin/python3.13 -m venv .venv`; danach liefen alle README-Befehle durch und die App startete.
- Gefundener Bedienfehler: Der Befehl zum Erzeugen der `.env` wurde zweimal ausgeführt und hat den Schlüssel überschrieben. Der nächste Start brach korrekt mit „Der Schlüssel passt nicht zu dieser Datenbank“ ab (Schutzfunktion wirkt). Behoben in der README: Der Befehl legt `.env` nur noch an, wenn sie fehlt; Hinweis auf Python-Version und Homebrew ergänzt.
