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

Details: [Architektur](docs/architecture.md), [ADRs](docs/adr/README.md).

## Dokumentation
- [Anforderungen & User Stories](docs/requirements.md)
- [MVP-Scope](docs/mvp.md)
- [Architektur](docs/architecture.md)
- [Architekturentscheidungen (ADRs)](docs/adr/README.md)
- [Hosting-Optionen (Vergleich, nicht geplant)](docs/hosting.md)
- [AI-Einsatz & Reflexion](docs/ai-usage.md)

## Projektphasen
| Phase | Inhalt | Status |
|---|---|---|
| 1 | Project Definition & Requirements | ✅ |
| 2 | Architecture & Design | ✅ |
| 3 | AI-assisted Implementation | ⏳ |
| 4 | Quality Assurance & Testing | – |
| 5 | Evaluation & Reflection | – |