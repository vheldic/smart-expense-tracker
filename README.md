# Smart Expense Tracker

Semesterprojekt „Principles of AI-based Software Engineering“ – FH Technikum Wien, WS 2026
Team (Gruppe 7): Armin Dervisefendic, Velid Heldic, Aliz Jakus, Aaron Vracar

## Problemstellung
In Mobile-Banking-Apps gibt es keine gemeinsame Übersicht über alle Bankkarten und Konten. Die Darstellung ist von der Bank vorgegeben und nicht anpassbar. Nutzer:innen müssen ihre Transaktionen daher manuell kategorisieren oder gruppieren, um zu verstehen, wofür sie Geld ausgeben.

## Mehrwert
Alle Transaktionen aus verschiedenen Konten und Karten werden an einem Ort zusammengeführt, automatisch kategorisiert und übersichtlich ausgewertet. Nutzer:innen sehen auf einen Blick, wofür sie Geld ausgeben, ohne Transaktionen manuell sortieren zu müssen, und erhalten Hinweise, wo sie sparen können (geplante Erweiterung).

## Zielgruppe
Studierende sowie Personen, die Online-Banking am Smartphone nutzen und mehrere Konten oder Karten haben.

## Projektziel
Eine App als lokale Web-Anwendung, mit der Nutzer:innen Kontoauszüge (CSV/XLSX) mehrerer Konten importieren, automatisch kategorisieren lassen und ihre Ausgaben nach Kategorie, Zeitraum und Konto auswerten können – mit lokal und verschlüsselt gespeicherten Daten.

## Architektur im Überblick
Lokale Anwendung aus Frontend und Backend nach Clean Architecture. Alle Daten bleiben verschlüsselt auf dem eigenen Rechner.

| Bereich | Technologie |
|---|---|
| Backend | Python, FastAPI |
| Frontend | Vue 3, TypeScript, Vite, PrimeVue |
| Schnittstelle | REST/JSON mit OpenAPI |
| Speicher | SQLite, verschlüsselte Datensätze (`cryptography`) |
| Kategorisierung | Regeln und Händlerverzeichnis, lokal |

Details: [Architektur](docs/architecture.md), [ADRs](docs/adr/README.md), [Implementierung](docs/implementation.md).

![Übersicht nach dem Import von Girokonto und Kreditkarte](docs/screenshots/02-import-ergebnis.png)

## Schnellstart

Unterstütztes Importformat: Exporte aus **George** (Erste Bank/Sparkassen), CSV oder XLSX.

### Voraussetzungen
- **Python ≥ 3.11** (geprüft mit 3.11 und 3.13). Mit `python3 --version` prüfen. Ist es älter (z. B. 3.8 über pyenv), ein neueres Python **nur für das venv** verwenden – das System-Python bleibt unverändert:
  - Homebrew: `brew install python@3.13`, dann im ersten Befehl unten `/opt/homebrew/bin/python3.13` statt `python3` (Intel-Mac: `/usr/local/bin/python3.13`).
  - Alternativ der Installer von [python.org](https://www.python.org/downloads/).
  - Ältere Versionen scheitern spätestens bei `pip install` mit dem Hinweis auf `requires-python >=3.11`.
- **Node.js ^20.19 oder ≥ 22.12** mit npm (Vorgabe von Vite 8; geprüft mit Node 22.23 und 22.24). Mit älterem Node (z. B. 20.14) bricht `npm run build` mit einem schwer lesbaren Fehler aus `rolldown` ab – dann Node aktualisieren.

Die folgenden Befehle wurden in einem frischen Klon geprüft (Linux mit Python 3.11, macOS mit Python 3.13; siehe [`docs/agent-log/G-integration.md`](docs/agent-log/G-integration.md)); unter Windows 10 mit Python 3.12 liefen in Phase 4 Installation, Tests, Build und App-Start. Ausführen im Repository-Ordner.

### macOS / Linux
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e "backend[dev]"
cd frontend && npm ci && npm run build && cd ..
[ -f .env ] || echo "SET_MASTER_KEY=$(python -m expense_tracker.bootstrap.keygen)" > .env   # legt .env nur an, wenn sie fehlt
expense-tracker                      # → http://127.0.0.1:8000/  (Beenden: Strg+C)
```

### Windows (PowerShell)
```powershell
py -3 -m venv .venv                  # oder: python -m venv .venv
.\.venv\Scripts\Activate.ps1         # falls gesperrt: Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
pip install -e "backend[dev]"
cd frontend; npm ci; npm run build; cd ..
if (-not (Test-Path .env)) { "SET_MASTER_KEY=$(python -m expense_tracker.bootstrap.keygen)" | Set-Content -Encoding ascii .env }
expense-tracker                      # → http://127.0.0.1:8000/  (Beenden: Strg+C)
```

### Später erneut starten
```bash
source .venv/bin/activate            # Windows: .\.venv\Scripts\Activate.ps1
expense-tracker
```

Fehlt `frontend/dist` (Build vergessen), zeigt `http://127.0.0.1:8000/` eine Hinweisseite mit den nötigen Befehlen.

## Konfiguration

Die Einstellungen kommen aus Umgebungsvariablen oder einer `.env`-Datei (Vorlage: [`.env.example`](.env.example)). Gesucht wird in `./.env`, `backend/.env` und `<Repository>/.env`; echte Umgebungsvariablen haben Vorrang.

| Variable | Standard | Bedeutung |
|---|---|---|
| `SET_MASTER_KEY` | – (Pflicht) | Hauptschlüssel, 32 zufällige Bytes Base64-kodiert. Erzeugen mit `python -m expense_tracker.bootstrap.keygen`. |
| `SET_DB_PATH` | `<Repository>/data/expenses.db` | SQLite-Datei. Relativ angegeben: relativ zum Ordner der `.env`. |
| `SET_HOST` | `127.0.0.1` | Nur `127.0.0.1` oder `localhost` erlaubt (ADR-024), sonst bricht der Start ab. |
| `SET_PORT` | `8000` | Port des Backends. |
| `SET_MAX_UPLOAD_MB` | `10` | Maximale Größe einer Importdatei. |
| `SET_FRONTEND_DIST` | `<Repository>/frontend/dist` | Ordner des gebauten Frontends (optional). |

**Wichtig zum Schlüssel:**
- Die `.env` und der Schlüssel werden **nie committet** (`.env` steht in `.gitignore`).
- Fehlt der Schlüssel, bricht das Backend mit einer deutschen Meldung ab (Exit-Code 2) und erzeugt **keinen** neuen.
- **Geht der Schlüssel verloren, sind die gespeicherten Daten nicht mehr lesbar.** Ein falscher Schlüssel wird beim Start erkannt („Der Schlüssel passt nicht zu dieser Datenbank“).
- Den Schlüssel **nur einmal** erzeugen. Wurde die `.env` doch überschrieben und es sind nur Testdaten vorhanden: `data/expenses.db*` löschen und neu starten.

## Demo in 2 Minuten

Die Dateien in [`samples/`](samples/) sind synthetisch (keine echten Personendaten), aber im George-Format.

1. App starten und `http://127.0.0.1:8000/` öffnen. Über **„Neues Konto“** die Konten **Girokonto** und **Kreditkarte** anlegen.
2. Konto *Girokonto* wählen → `george-girokonto-2026-10.csv` importieren → „60 empfangen · 60 importiert · 0 Duplikate übersprungen · 4 unbekannt“.
3. Konto *Kreditkarte* wählen → `george-kreditkarte-2026-10.xlsx` importieren → „25 importiert · 0 unbekannt“. Die Übersicht zeigt 85 Transaktionen, Summe „Gesamt“ € 2.490,05; Eingänge (Income) zählen nicht mit.
4. **„Nur nicht erkannte“** klicken → 4 Zeilen mit UNKNOWN (gelb). Bei einer Zeile (z. B. FIGLMUELLER) über „Korrigieren“ eine Kategorie wählen → Herkunft „manuell“, die Summen ändern sich sofort.
5. Filter Von/Bis auf 01.10.–31.10.2026 und Kategorie *Groceries* setzen → Tabelle und Summenkarte passen zusammen.
6. App beenden (Strg+C), neu starten → Daten und Korrektur sind noch da.
7. Konto *Girokonto* → `george-girokonto-2026-11.csv` importieren → „68 empfangen · 59 importiert · 9 Duplikate übersprungen“ (die Datei überlappt mit Oktober).
8. `fehlerhaft-george.csv` importieren → „Die Datei enthält 3 fehlerhafte Zeilen. Es wurden keine Daten übernommen.“ mit Zeilennummern.

Für NFR1 (1000 Transaktionen < 10 s) gibt es `samples/benchmark-1000.csv`.

![Fehlermeldung beim Import einer fehlerhaften Datei](docs/screenshots/03-fehlermeldung.png)

Weitere Screenshots: [`docs/screenshots/`](docs/screenshots/).

## Entwicklung

```bash
source .venv/bin/activate
cd backend
pytest                       # 497 Tests
pytest --cov                 # mit Zeilen- und Zweigabdeckung (Schranke 94 %)
lint-imports                 # Schichtenregeln (3 Verträge, ADR-017)
ruff check src tests scripts # Stil
python scripts/export_openapi.py   # docs/openapi.json neu erzeugen
python scripts/mutation_check.py   # Mutationsanalyse: erkennen die Tests eingebaute Fehler? (ca. 6 min)
```

Frontend-Tests (Vitest):
```bash
cd frontend
npm test                     # 68 Tests
npm run coverage             # mit Abdeckung
```

Teststrategie, Messwerte und Review-Ergebnisse: [`docs/testing.md`](docs/testing.md), [`docs/code-review.md`](docs/code-review.md).

Frontend mit Hot Reload: Backend wie oben starten (`expense-tracker`, Port 8000), dann in einem zweiten Terminal
```bash
cd frontend
npm run dev                  # http://127.0.0.1:5173/ – /api und /health werden an 127.0.0.1:8000 weitergeleitet
npm run build                # Typprüfung (vue-tsc) + Build nach frontend/dist
```

Regeln für die Arbeit mit AI-Agents: [`CLAUDE.md`](CLAUDE.md).

## Bekannte Einschränkungen
- **Schlüssel aus Umgebungsvariable**, keine Passphrase oder App-Sperre – schwacher Schutz, bewusst für das MVP (ADR-018).
- **Nur ein Importformat** (George, EUR). Die Spaltennamen stammen aus einer öffentlichen Importkonfiguration, nicht aus einem eigenen Export – **mit einem echten (anonymisierten) George-Export zu bestätigen** (Girokonto und Kreditkarte). Abweichungen lassen sich meist über einen Alias in `formats/george-at.json` lösen.
- **Umbuchungen zwischen eigenen Konten und Rückerstattungen** werden nicht eigens erkannt; Summen können dadurch verzerrt sein (ADR-023).
- **NFR4 (≤ 3 Klicks)** ist nur erfüllt, wenn das Konto schon gewählt ist. Bei Kontowechsel sind es 5 Klicks; die Kontoauswahl wird nach dem Neuladen nicht gemerkt.
- Händler, die nicht im Verzeichnis stehen, oder zusammengeschriebene Texte („YOUTUBEPREMIUM“) werden UNKNOWN und müssen manuell korrigiert werden. Händlernamen, die auch Personennamen sind (z. B. Hofer), werden nur mit Händlerkontext erkannt.
- Keine Optimierung für Mobilgeräte (ADR-025). Kein automatisierter Test im echten Browser (siehe [`docs/testing.md`](docs/testing.md) 8).
- Nur mit `pip install -e` getestet.
- Kategorien sind nur als Namen festgelegt; ob z. B. eine Drogerie *Health & Pharmacy* oder *Shopping* ist, entscheidet das Händlerverzeichnis (offene Teamentscheidung, [`docs/code-review.md`](docs/code-review.md) R14).

## Dokumentation
- [Anforderungen & User Stories](docs/requirements.md)
- [MVP-Scope](docs/mvp.md)
- [Architektur](docs/architecture.md)
- [Architekturentscheidungen (ADRs)](docs/adr/README.md)
- [Implementierung (Phase 3)](docs/implementation.md)
- [Teststrategie und Qualitätssicherung (Phase 4)](docs/testing.md)
- [Code-Review (Phase 4)](docs/code-review.md)
- [API-Vertrag (OpenAPI)](docs/openapi.json)
- [Agent-Protokolle der Implementierung](docs/agent-log/README.md)
- [Hosting-Optionen (Vergleich, nicht geplant)](docs/hosting.md)
- [AI-Einsatz & Reflexion](docs/ai-usage.md)

## Projektphasen
| Phase | Inhalt | Status |
|---|---|---|
| 1 | Project Definition & Requirements | ✅ |
| 2 | Architecture & Design | ✅ |
| 3 | AI-assisted Implementation | ✅ |
| 4 | Quality Assurance & Testing | ✅ (Durchsicht durch das Team offen) |
| 5 | Evaluation & Reflection | – |
