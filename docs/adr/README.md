# Architecture Decision Records – Smart Expense Tracker

Alle Architekturentscheidungen des Projekts, fortlaufend nummeriert, je eine Datei pro ADR (siehe [ADR-033](ADR-033-adrs-als-einzeldateien-im-ordner-docs-adr.md)). Die Zusammenfassung des aktuellen Stands steht in [`architecture.md`](../architecture.md).

**Regeln**

- Jede Entscheidung hat eine Nummer, einen Status und eine Begründung.
- Eine Entscheidung wird nie stillschweigend geändert: Soll sie sich ändern, wird ein neuer ADR angelegt, und der alte erhält den Status „Ersetzt durch ADR-xxx“.
- Statuswerte: **Akzeptiert**, **Ersetzt**, **Verworfen**.
- „Quelle“ nennt, woher die Entscheidung stammt (Projektdokument oder Architekturdiskussion).

## Übersicht

| ADR | Titel | Status | Datum / Quelle |
|---|---|---|---|
| [ADR-001](ADR-001-architekturentscheidungen-als-adrs-dokumentieren.md) | Architekturentscheidungen als ADRs dokumentieren | Ersetzt durch [ADR-033](ADR-033-adrs-als-einzeldateien-im-ordner-docs-adr.md) | 2026-11-14 |
| [ADR-002](ADR-002-projektkontext-lokale-demo-kein-hosting-fokus-mvp.md) | Projektkontext: lokale Demo, kein Hosting, Fokus MVP | Akzeptiert | 2026-11-14 |
| [ADR-003](ADR-003-architekturvariante-lokales-frontend-und-lokales-backend.md) | Architekturvariante: lokales Frontend und lokales Backend | Akzeptiert | 2026-11-14 |
| [ADR-004](ADR-004-clean-architecture-als-architekturstil.md) | Clean Architecture als Architekturstil | Akzeptiert | 2026-11-14 |
| [ADR-005](ADR-005-mvp-umfang.md) | MVP-Umfang | Akzeptiert | Quelle: `mvp.md` |
| [ADR-006](ADR-006-lokale-verschluesselte-datenhaltung-ohne-cloud-und-benutzerk.md) | Lokale, verschlüsselte Datenhaltung ohne Cloud und Benutzerkonten | Akzeptiert | Quelle: `mvp.md`, `requirements.md` (NFR2) |
| [ADR-007](ADR-007-kategoriemodell-und-manuelle-korrektur.md) | Kategoriemodell und manuelle Korrektur | Akzeptiert | Quelle: `requirements.md` (FR3, US-02, US-03) |
| [ADR-008](ADR-008-importkonzept-im-mvp.md) | Importkonzept im MVP | Akzeptiert | Quelle: `requirements.md` (FR1, US-01), `mvp.md` |
| [ADR-009](ADR-009-mindestregel-fuer-die-erkennung-doppelter-transaktionen.md) | Mindestregel für die Erkennung doppelter Transaktionen | Akzeptiert (ergänzt durch [ADR-021](ADR-021-duplikaterkennung-mit-konto-und-vorkommens-nummer.md)) | Quelle: `requirements.md` (US-05) |
| [ADR-010](ADR-010-backend-mit-python-und-fastapi.md) | Backend mit Python und FastAPI | Akzeptiert | 2026-11-15 |
| [ADR-011](ADR-011-frontend-mit-vue-3-typescript-vite-und-primevue.md) | Frontend mit Vue 3, TypeScript, Vite und PrimeVue | Akzeptiert | 2026-11-15 |
| [ADR-012](ADR-012-rest-json-mit-openapi-als-schnittstelle.md) | REST/JSON mit OpenAPI als Schnittstelle | Akzeptiert | 2026-11-15 |
| [ADR-013](ADR-013-sqlite-mit-verschluesselung-im-anwendungscode.md) | SQLite mit Verschlüsselung im Anwendungscode | Akzeptiert | 2026-11-15 |
| [ADR-014](ADR-014-verschluesselung-mit-cryptography.md) | Verschlüsselung mit `cryptography` | Akzeptiert | 2026-11-15 |
| [ADR-015](ADR-015-kategorisierung-mit-regeln-und-haendlerverzeichnis-lokal.md) | Kategorisierung mit Regeln und Händlerverzeichnis, lokal | Akzeptiert | 2026-11-15 |
| [ADR-016](ADR-016-betrieb-als-ein-lokaler-prozess.md) | Betrieb als ein lokaler Prozess | Akzeptiert | 2026-11-15 |
| [ADR-017](ADR-017-pruefung-der-schichtenregeln-mit-import-linter.md) | Prüfung der Schichtenregeln mit `import-linter` | Akzeptiert | 2026-11-15 |
| [ADR-018](ADR-018-schluesselquelle-im-mvp-umgebungsvariable-oder-konfiguration.md) | Schlüsselquelle im MVP: Umgebungsvariable oder Konfiguration, keine Passphrase | Akzeptiert | 2026-11-15 |
| [ADR-019](ADR-019-import-bibliotheken.md) | Import-Bibliotheken | Akzeptiert | 2026-11-15 |
| [ADR-020](ADR-020-zielmarkt-oesterreich.md) | Zielmarkt Österreich | Akzeptiert | 2026-11-15 |
| [ADR-021](ADR-021-duplikaterkennung-mit-konto-und-vorkommens-nummer.md) | Duplikaterkennung mit Konto und Vorkommens-Nummer | Akzeptiert (konkretisiert durch [ADR-027](ADR-027-verschluesseltes-speicherschema-und-duplikat-fingerabdruck.md)) | 2026-11-15 |
| [ADR-022](ADR-022-manuelle-korrekturen-werden-nie-ueberschrieben.md) | Manuelle Korrekturen werden nie überschrieben | Akzeptiert | 2026-11-15 |
| [ADR-023](ADR-023-umbuchungen-und-rueckerstattungen-im-mvp-nicht-behandelt.md) | Umbuchungen und Rückerstattungen im MVP nicht behandelt | Akzeptiert | 2026-11-15 |
| [ADR-024](ADR-024-absicherung-der-lokalen-kommunikation-im-mvp.md) | Absicherung der lokalen Kommunikation im MVP | Akzeptiert | 2026-11-15 |
| [ADR-025](ADR-025-smartphone-nutzung-kein-ziel-von-mvp-und-demo.md) | Smartphone-Nutzung kein Ziel von MVP und Demo | Akzeptiert | 2026-11-15 |
| [ADR-026](ADR-026-datenmodell-konto-transaktion-kategorien.md) | Datenmodell: Konto, Transaktion, Kategorien | Akzeptiert | 2026-11-15 |
| [ADR-027](ADR-027-verschluesseltes-speicherschema-und-duplikat-fingerabdruck.md) | Verschlüsseltes Speicherschema und Duplikat-Fingerabdruck | Akzeptiert | 2026-11-15 |
| [ADR-028](ADR-028-api-design-rest-unter-api-v1.md) | API-Design: REST unter `/api/v1` | Akzeptiert | 2026-11-15 |
| [ADR-029](ADR-029-strenge-validierung-beim-import.md) | Strenge Validierung beim Import | Akzeptiert | 2026-11-15 |
| [ADR-030](ADR-030-keine-benutzerregeln-im-mvp-bedeutung-der-kategorie-herkunft.md) | Keine Benutzerregeln im MVP, Bedeutung der Kategorie-Herkunft | Akzeptiert | 2026-11-15 |
| [ADR-031](ADR-031-backend-architektur-schichten-module-und-ports.md) | Backend-Architektur: Schichten, Module und Ports | Akzeptiert | 2026-11-15 |
| [ADR-032](ADR-032-zugriffsstrategie-auf-entschluesselte-daten.md) | Zugriffsstrategie auf entschlüsselte Daten | Akzeptiert | 2026-11-15 |
| [ADR-033](ADR-033-adrs-als-einzeldateien-im-ordner-docs-adr.md) | ADRs als Einzeldateien im Ordner `docs/adr/` | Akzeptiert | 2026-11-23 |

---

## Offene Entscheidungen (ADR-Kandidaten)

Für diese Punkte liegt noch keine Entscheidung vor.

| Thema | Betroffen |
|---|---|
| Konkrete Bank für das MVP-Importformat samt Aufbau der Export-Dateien (Girokonto, Kreditkarte) | [ADR-008](ADR-008-importkonzept-im-mvp.md), [ADR-020](ADR-020-zielmarkt-oesterreich.md) |

---

## Vorlage für neue ADRs

Neue ADRs als eigene Datei `ADR-xxx-kurzer-titel.md` in diesem Ordner anlegen und in der Übersicht oben eintragen.

```
# ADR-0xx: Titel

**Status:** Akzeptiert | Ersetzt durch ADR-xxx | Verworfen (Datum)

**Kontext:** Ausgangslage und Rahmenbedingungen, die die Entscheidung erfordern.

**Entscheidung:** Was wird entschieden (eindeutig und überprüfbar).

**Begründung:** Warum diese Entscheidung.

**Betrachtete Alternativen:** Was wurde erwogen und warum nicht gewählt.

**Konsequenzen:** Folgen, neue Pflichten, entstehende offene Punkte.
```
