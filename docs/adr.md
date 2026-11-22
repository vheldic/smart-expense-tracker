# Architecture Decision Records – Smart Expense Tracker

Alle Architekturentscheidungen des Projekts, fortlaufend nummeriert. Die Zusammenfassung des aktuellen Stands steht in `architecture.md`.

**Regeln**

- Jede Entscheidung hat eine Nummer, einen Status und eine Begründung.
- Eine Entscheidung wird nie stillschweigend geändert: Soll sie sich ändern, wird ein neuer ADR angelegt, und der alte erhält den Status „Ersetzt durch ADR-xxx“.
- Statuswerte: **Akzeptiert**, **Ersetzt**, **Verworfen**.
- „Quelle“ nennt, woher die Entscheidung stammt (Projektdokument oder Architekturdiskussion).

## Übersicht

| ADR | Titel | Status | Datum / Quelle |
|---|---|---|---|
| ADR-001 | Architekturentscheidungen als ADRs dokumentieren | Akzeptiert | 2026-11-14 |
| ADR-002 | Projektkontext: lokale Demo, kein Hosting, Fokus MVP | Akzeptiert | 2026-11-14 |
| ADR-003 | Architekturvariante: lokales Frontend und lokales Backend | Akzeptiert | 2026-11-14 |
| ADR-004 | Clean Architecture als Architekturstil | Akzeptiert | 2026-11-14 |
| ADR-005 | MVP-Umfang | Akzeptiert | Quelle: `mvp.md` |
| ADR-006 | Lokale, verschlüsselte Datenhaltung ohne Cloud und Benutzerkonten | Akzeptiert | Quelle: `mvp.md`, `requirements.md` (NFR2) |
| ADR-007 | Kategoriemodell und manuelle Korrektur | Akzeptiert | Quelle: `requirements.md` (FR3, US-02, US-03) |
| ADR-008 | Importkonzept im MVP | Akzeptiert | Quelle: `requirements.md` (FR1, US-01), `mvp.md` |
| ADR-009 | Mindestregel für die Erkennung doppelter Transaktionen | Akzeptiert (ergänzt durch ADR-021) | Quelle: `requirements.md` (US-05) |
| ADR-010 | Backend mit Python und FastAPI | Akzeptiert | 2026-11-15 |
| ADR-011 | Frontend mit Vue 3, TypeScript, Vite und PrimeVue | Akzeptiert | 2026-11-15 |
| ADR-012 | REST/JSON mit OpenAPI als Schnittstelle | Akzeptiert | 2026-11-15 |
| ADR-013 | SQLite mit Verschlüsselung im Anwendungscode | Akzeptiert | 2026-11-15 |
| ADR-014 | Verschlüsselung mit `cryptography` | Akzeptiert | 2026-11-15 |
| ADR-015 | Kategorisierung mit Regeln und Händlerverzeichnis, lokal | Akzeptiert | 2026-11-15 |
| ADR-016 | Betrieb als ein lokaler Prozess | Akzeptiert | 2026-11-15 |
| ADR-017 | Prüfung der Schichtenregeln mit `import-linter` | Akzeptiert | 2026-11-15 |
| ADR-018 | Schlüsselquelle im MVP: Umgebungsvariable oder Konfiguration, keine Passphrase | Akzeptiert | 2026-11-15 |
| ADR-019 | Import-Bibliotheken | Akzeptiert | 2026-11-15 |
| ADR-020 | Zielmarkt Österreich | Akzeptiert | 2026-11-15 |
| ADR-021 | Duplikaterkennung mit Konto und Vorkommens-Nummer | Akzeptiert (konkretisiert durch ADR-027) | 2026-11-15 |
| ADR-022 | Manuelle Korrekturen werden nie überschrieben | Akzeptiert | 2026-11-15 |
| ADR-023 | Umbuchungen und Rückerstattungen im MVP nicht behandelt | Akzeptiert | 2026-11-15 |
| ADR-024 | Absicherung der lokalen Kommunikation im MVP | Akzeptiert | 2026-11-15 |
| ADR-025 | Smartphone-Nutzung kein Ziel von MVP und Demo | Akzeptiert | 2026-11-15 |
| ADR-026 | Datenmodell: Konto, Transaktion, Kategorien | Akzeptiert | 2026-11-15 |
| ADR-027 | Verschlüsseltes Speicherschema und Duplikat-Fingerabdruck | Akzeptiert | 2026-11-15 |
| ADR-028 | API-Design: REST unter `/api/v1` | Akzeptiert | 2026-11-15 |
| ADR-029 | Strenge Validierung beim Import | Akzeptiert | 2026-11-15 |
| ADR-030 | Keine Benutzerregeln im MVP, Bedeutung der Kategorie-Herkunft | Akzeptiert | 2026-11-15 |
| ADR-031 | Backend-Architektur: Schichten, Module und Ports | Akzeptiert | 2026-11-15 |
| ADR-032 | Zugriffsstrategie auf entschlüsselte Daten | Akzeptiert | 2026-11-15 |

---

## ADR-001: Architekturentscheidungen als ADRs dokumentieren

**Status:** Akzeptiert (2026-11-14)

**Kontext:** Entscheidungen entstehen in Gesprächen und Dokumenten und gehen sonst verloren. Das Team benötigt für die Projektdokumentation nachvollziehbare Begründungen.

**Entscheidung:** Alle Architekturentscheidungen werden als ADR in dieser einen Datei (`adr.md`) festgehalten, mit Kontext, Entscheidung, Alternativen und Konsequenzen. Der aktuelle Stand wird zusätzlich in `architecture.md` zusammengefasst; noch nicht getroffene Entscheidungen werden dort und am Ende dieser Datei als offen geführt.

**Konsequenzen:**
- Eine einzelne Datei ist für ein kleines Team übersichtlich. Bei vielen ADRs kann sie später in Einzeldateien aufgeteilt werden.
- `architecture.md` und `adr.md` müssen bei jeder neuen Entscheidung gemeinsam aktualisiert werden.

---

## ADR-002: Projektkontext – lokale Demo, kein Hosting, Fokus MVP

**Status:** Akzeptiert (2026-11-14)

**Kontext:** Das Projekt dient dazu, den Projektablauf zu planen und eine Demo zu erstellen. Eine Veröffentlichung ist nicht vorgesehen.

**Entscheidung:** Das Projekt wird nicht veröffentlicht oder gehostet. Ergebnis ist eine lokal lauffähige Demo des MVP. Der Fokus liegt auf dem MVP.

**Konsequenzen:**
- Hosting, Verteilung, App Stores, Installation durch Endnutzer und Offline-Fähigkeit sind keine Entscheidungskriterien.
- Entscheidungskriterien sind unter anderem: vollständige und zuverlässige Demonstrierbarkeit des Demo-Szenarios, geringes Setup-Risiko auf den Demo-Rechnern, Nachweisbarkeit der NFR1 bis NFR4.
- Erweiterbarkeit für spätere Ausbaustufen bleibt ein Kriterium (siehe ADR-003, ADR-004).

---

## ADR-003: Architekturvariante – lokales Frontend und lokales Backend

**Status:** Akzeptiert (2026-11-14)

**Kontext:** Es wurden mehrere Varianten betrachtet: eine reine Browser-App, ein Python-Monolith mit Streamlit, ein lokales Frontend mit lokalem Backend sowie (früh verworfen) eine native/mobile App, eine PWA und ein Cloud-Backend.

**Entscheidung:** Die Anwendung besteht aus einem **Frontend** (Oberfläche) und einem **Backend** (Fachlogik und Datenhaltung) als getrennte Teile, die beide lokal auf dem eigenen Rechner laufen.

**Begründung:** Diese Variante ist am besten für den langfristigen Ausbau geeignet und lässt sich konsequent nach Clean Architecture gestalten (ADR-004). Spätere Erweiterungen wie Bank-API oder Spritpreis-API gehören ins Backend, ohne die Oberfläche zu verändern.

**Betrachtete Alternativen:**
- *Reine Browser-App:* eine Codebasis, aber weniger klare Trennung von Oberfläche und Fachlogik.
- *Monolith mit Streamlit:* kürzester Weg zur Demo, aber Oberfläche und Anwendung sind enger verzahnt; spätere Ablösung der Oberfläche erforderte Umbau.
- *Native/mobile App und PWA:* ohne Veröffentlichung kein Vorteil, dafür zusätzlicher Aufwand.
- *Cloud-Backend:* widerspricht der lokalen Datenhaltung (ADR-006).

**Konsequenzen:**
- Zwei Teile und eine Schnittstelle zwischen ihnen müssen entworfen und betrieben werden; der MVP-Aufwand ist höher als bei einem Monolithen.
- Die Technologien beider Teile und die Schnittstelle sind in ADR-010 bis ADR-012 festgelegt.
- Die Nutzung auf dem Smartphone (Zielgruppe) wird durch diese Entscheidung nicht abgedeckt (siehe ADR-025).

---

## ADR-004: Clean Architecture als Architekturstil

**Status:** Akzeptiert (2026-11-14)

**Kontext:** Die Anwendung soll langfristig erweiterbar sein (Diagramm, Warnungen, Abo-Check, externe APIs). Fachlogik soll von Technologien unabhängig bleiben.

**Entscheidung:** Das Projekt folgt der Clean Architecture mit der **Abhängigkeitsregel**: Abhängigkeiten zeigen nur nach innen. Fachlogik (Entitäten und Anwendungsfälle) hängt nicht von Oberfläche, Datenbank, Dateiformaten, Frameworks oder Bibliotheken ab; der Zugriff nach außen erfolgt über Schnittstellen, die von den Adaptern umgesetzt werden.

**Konsequenzen:**
- Fachlogik ist ohne Oberfläche und Datenbank testbar.
- Speicher, Importformate und Kategorisierungsmethode lassen sich austauschen.
- Der MVP erfordert etwas mehr Struktur als ein direkter Aufbau.
- Die Einhaltung der Regel wird im Backend automatisch geprüft (ADR-017).
- Die konkrete Umsetzung im Backend regelt ADR-031.

---

## ADR-005: MVP-Umfang

**Status:** Akzeptiert (Quelle: `mvp.md`)

**Kontext:** Das MVP soll einen vollständigen, demonstrierbaren Anwendungsfall abdecken: Kontoauszüge mehrerer Konten importieren, automatisch kategorisieren, korrigieren und gefiltert nach Kategorie auswerten, bei lokaler verschlüsselter Speicherung.

**Entscheidung:**
- **Im MVP:** US-01 Import, US-02 Automatische Kategorisierung, US-03 Kategorie korrigieren, US-04 Filtern und Gruppieren, US-05 Lokale Speicherung ohne Duplikate (FR1 bis FR5); NFR1 bis NFR4.
- **Danach (Should):** US-06 Ausgabendiagramm, US-07 Warnung bei Mehrausgaben, US-08 Spartipps, US-09 App-Sperre.
- **Später (Could):** US-10 Abo-Check, US-11 Günstigster Spritpreis, US-12 Bankkonto verknüpfen.
- **Bewusst ausgeschlossen:** Benutzerkonten/Registrierung, Cloud-Speicherung und Geräte-Synchronisation, mehrere Nutzer bzw. geteilte Konten, Budgetplanung und Sparziele, mehrere Währungen (MVP nur EUR), Export von Auswertungen.

**Konsequenzen:**
- Die Architektur muss die Erweiterungen ermöglichen, ohne sie im MVP vorwegzunehmen.
- US-11 und US-12 benötigen Netzwerkzugriff und externe APIs; dann gilt der Netzwerkteil von NFR2 (ADR-006), und US-12 unterliegt zusätzlich regulatorischen Rahmenbedingungen (PSD2).
- Das Demo-Szenario aus `mvp.md` (Import von Girokonto und Kreditkarte, Kategorisierung, Korrektur, Filter auf Oktober, Neustart mit Re-Import) ist die Abnahmegrundlage.

---

## ADR-006: Lokale, verschlüsselte Datenhaltung ohne Cloud und Benutzerkonten

**Status:** Akzeptiert (Quelle: `mvp.md`, `requirements.md` NFR2, FR5)

**Kontext:** Es handelt sich um sensible Finanzdaten. Das MVP verspricht, dass die Daten verschlüsselt und lokal bleiben.

**Entscheidung:**
- Transaktionsdaten werden ausschließlich lokal gespeichert und sind verschlüsselt (aktueller, sicherer Algorithmus).
- Keine Cloud-Speicherung, keine Synchronisation zwischen Geräten, keine Benutzerkonten oder Registrierung.
- Für die Verschlüsselung wird eine bewährte Standardbibliothek eingesetzt, keine Eigenimplementierung.
- Werden später Daten über ein Netzwerk übertragen, dann nur verschlüsselt.
- Gespeicherte Daten bleiben zwischen den Programmstarts erhalten und werden bei jedem Start zusammen mit neu importierten Daten geladen.

**Betrachtete Alternativen (aus `mvp.md`):** Benutzerkonten und Cloud nur für eine spätere Geräte-Synchronisation; für das MVP nicht nötig.

**Konsequenzen:**
- Eine Schlüsselverwaltung ist erforderlich. Die Schlüsselquelle im MVP regelt ADR-018; ohne geheimen Nutzerbestandteil liegt der Schlüssel neben den Daten, der Schutz ist entsprechend schwach.
- Kein Zugriff von mehreren Geräten; Datenverlust bei Gerätewechsel ist möglich, da der Export im MVP ausgeschlossen ist.
- Die Verschlüsselung beeinflusst den Entwurf von Suche, Filterung und Duplikaterkennung (siehe ADR-009).
- Die Einordnung der Kommunikation zwischen lokalem Frontend und lokalem Backend unter NFR2 („Übertragung über das Netzwerk“) und ihre Absicherung regelt ADR-024.

---

## ADR-007: Kategoriemodell und manuelle Korrektur

**Status:** Akzeptiert (Quelle: `requirements.md` FR3, US-02, US-03)

**Kontext:** Transaktionen sollen automatisch kategorisiert werden. Kontoauszüge enthalten auch Einnahmen, und nicht jede Transaktion lässt sich erkennen.

**Entscheidung:**
- Jede Transaktion hat genau eine Kategorie: eine der 10 Ausgabenkategorien (Groceries, Restaurants & Cafés, Transport, Housing & Utilities, Insurance, Shopping, Entertainment & Leisure, Health & Pharmacy, Subscriptions & Digital Services, Cash & Financial Services), `Income` oder `UNKNOWN`.
- Eingänge werden als `Income` markiert und nicht in Ausgabenauswertungen mitgezählt.
- Nicht erkannte Transaktionen erhalten `UNKNOWN`.
- Nutzer:innen können jeder Transaktion manuell eine der 10 Ausgabenkategorien zuweisen; die Änderung ist sofort sichtbar und bleibt nach einem Neustart erhalten.
- Zielgenauigkeit der automatischen Kategorisierung: mindestens 80 % auf einem eigenen, anonymisierten Testdatensatz (NFR3). Fallback bei Fehlern ist die manuelle Korrektur.

**Konsequenzen:**
- Auswertungen müssen `Income` ausschließen.
- Der Testdatensatz muss früh erstellt werden, da er die Wahl der Kategorisierungsmethode wesentlich beeinflusst.
- Die Methode der Kategorisierung regelt ADR-015.
- Das Verhalten manueller Korrekturen bei erneutem Import regelt ADR-022, den Umgang mit Umbuchungen und Rückerstattungen ADR-023.

---

## ADR-008: Importkonzept im MVP

**Status:** Akzeptiert (Quelle: `requirements.md` FR1, US-01, NFR4; `mvp.md` Risikotabelle)

**Kontext:** Bankexporte unterscheiden sich je Bank in Format, Spalten, Datums- und Zahlenformaten. Die Zielgruppe nutzt mehrere Konten und Karten.

**Entscheidung:**
- Eingabeformate sind CSV und XLSX.
- Das MVP unterstützt das Format **einer** konkreten Bank; weitere Formate werden später ergänzt. Die Bank wird im Team festgelegt.
- Benötigte Angaben pro Transaktion: Datum, Betrag, Empfänger/Beschreibung.
- Jede Importdatei wird einem Konto zugeordnet, damit Transaktionen mehrerer Konten gemeinsam angezeigt werden können.
- Bei falschem Format oder fehlenden Pflichtspalten erscheint eine verständliche Fehlermeldung, und es werden keine Daten übernommen.
- Der Import einer Datei ist in höchstens 3 Klicks möglich; 1000 Transaktionen werden in höchstens 10 Sekunden importiert, verarbeitet und angezeigt (NFR1, NFR4).
- Währung im MVP: EUR.

**Betrachtete Alternative:** Mehrere Bankformate bereits im MVP. Verworfen wegen des Aufwands; das Risiko unterschiedlicher Formate wird durch die Beschränkung auf ein Format begrenzt.

**Konsequenzen:**
- Das Importformat ist erweiterbar zu gestalten; neue Bankformate sollen ohne Änderung der Fachlogik ergänzbar sein (ADR-004).
- Die Wahl der Bank bestimmt Beispieldateien, Testdaten und die Kategorisierungsregeln.
- Welche Bank konkret unterstützt wird, ist noch offen. Die Einschränkung auf österreichische Banken regelt ADR-020, die Import-Bibliotheken ADR-019.
- Die Validierung beim Import ist streng (ADR-029).

---

## ADR-009: Mindestregel für die Erkennung doppelter Transaktionen

**Status:** Akzeptiert (Quelle: `requirements.md` US-05); ergänzt durch ADR-021

**Kontext:** Beim erneuten Import eines überlappenden Auszugs dürfen Transaktionen nicht doppelt erscheinen.

**Entscheidung:** Bei einem erneuten Import werden neue Transaktionen ergänzt; bereits vorhandene Transaktionen mit gleichem Datum, gleichem Betrag und gleicher Beschreibung werden nicht doppelt angelegt.

**Konsequenzen:**
- Die Erkennung muss auch bei verschlüsselter Speicherung funktionieren; der technische Weg ist in ADR-021 festgelegt.
- Bekannte Schwäche der Mindestregel: Zwei tatsächlich getrennte, gleiche Buchungen am selben Tag (z. B. zwei gleiche Käufe) könnten als Duplikat gelten. Die Verfeinerung regelt ADR-021.

---

## ADR-010: Backend mit Python und FastAPI

**Status:** Akzeptiert (2026-11-15)

**Kontext:** Import und Kategorisierung der Kontodaten sind die Kernaufgaben des MVP.

**Entscheidung:** Das Backend wird in Python mit FastAPI umgesetzt. Pydantic (Schemas) und Uvicorn (Server) gehören dazu.

**Begründung:** Python bietet für Import und Kategorisierung das stärkste Ökosystem. FastAPI erzeugt das OpenAPI-Dokument aus den Schemas (ADR-012).

**Betrachtete Alternativen:** TypeScript mit Node, Kotlin, C# und Go. Sie bieten teils bessere Typisierung, haben aber ein schwächeres Ökosystem für die Kategorisierung oder verursachen mehr Setup-Aufwand.

**Konsequenzen:**
- Die Einhaltung der Schichten muss in Python aktiv geprüft werden (ADR-017).
- FastAPI und Pydantic gehören in die Adapter-Schicht, nicht in die Domäne (ADR-004).

---

## ADR-011: Frontend mit Vue 3, TypeScript, Vite und PrimeVue

**Status:** Akzeptiert (2026-11-15)

**Kontext:** Das MVP hat nur wenige Ansichten: Import-Dialog, Transaktionstabelle mit Filtern und Gruppierung, Kategorie-Korrektur und Summen pro Kategorie.

**Entscheidung:** Das Frontend nutzt Vue 3 mit TypeScript und Vite, ohne Nuxt. Als UI-Bibliothek dient PrimeVue; deren Tabelle (Sortieren, Filtern, Gruppieren) deckt US-04 ab.

**Begründung:** Für die wenigen Ansichten sind die großen Frameworks gleichwertig. Vue ist leicht erlernbar und bringt genug Struktur mit. PrimeVue liefert fertige Komponenten für Formulare, Dialoge und Tabellen.

**Betrachtete Alternativen:** React (größtes Ökosystem, aber freiheitsintensiv und für das Team anstrengend), Svelte, Angular; als UI-Bibliotheken Vuetify, Naive UI, Element Plus sowie Tailwind mit shadcn-vue.

**Konsequenzen:**
- Das Frontend ist über den generierten Client lose an das Backend gekoppelt und bleibt dadurch austauschbar.
- Router, Zustandsverwaltung und Formularlösung ergeben sich bei der Umsetzung aus den Vue-Standardmitteln; sie werden nicht vorab festgelegt.

---

## ADR-012: REST/JSON mit OpenAPI als Schnittstelle

**Status:** Akzeptiert (2026-11-15)

**Kontext:** Frontend und Backend sind getrennte Teile (ADR-003) und benötigen eine definierte Schnittstelle.

**Entscheidung:** Frontend und Backend kommunizieren über REST/JSON. Das OpenAPI-Dokument ist der Vertrag, daraus wird der TypeScript-Client generiert.

**Begründung:** Es gibt wenige, feste Ressourcen (Konten, Transaktionen, Auswertungen). FastAPI liefert OpenAPI ohnehin mit.

**Betrachtete Alternativen:** GraphQL und gRPC (Zusatzaufwand ohne Nutzen), tRPC (nur bei durchgängigem TypeScript sinnvoll).

**Konsequenzen:**
- Abweichungen zwischen Frontend und Backend fallen beim Übersetzen auf.
- Das OpenAPI-Dokument wird im Repository versioniert.

---

## ADR-013: SQLite mit Verschlüsselung im Anwendungscode

**Status:** Akzeptiert (2026-11-15)

**Kontext:** Die Daten sind lokal und verschlüsselt zu speichern (ADR-006).

**Entscheidung:** Die Daten liegen in SQLite. Verschlüsselt werden die einzelnen Datensätze im Anwendungscode, nicht die gesamte Datenbankdatei.

**Begründung:** Keine zusätzlichen nativen Abhängigkeiten und damit zuverlässiges Setup auf den Demo-Rechnern. Die erwartete Datenmenge (wenige tausend bis zehntausende Transaktionen) lässt sich im Speicher auswerten.

**Betrachtete Alternativen:** SQLite mit SQLCipher (Setup-Risiko durch native Builds, später möglich), DuckDB, PostgreSQL (überdimensioniert).

**Konsequenzen:**
- Filter und Gruppierung laufen auf entschlüsselten Daten im Speicher, nicht in SQL.
- Der Speicherzugriff liegt hinter einer Schnittstelle (ADR-004); ein Wechsel auf SQLCipher bleibt möglich.
- Die Duplikaterkennung (ADR-009, ADR-021) muss mit verschlüsselten Daten funktionieren.

---

## ADR-014: Verschlüsselung mit `cryptography`

**Status:** Akzeptiert (2026-11-15)

**Kontext:** ADR-006 verlangt eine bewährte Standardbibliothek und keine Eigenimplementierung.

**Entscheidung:** Die Datensätze werden mit der Bibliothek `cryptography` verschlüsselt (AES-256-GCM, aus dem Hauptschlüssel abgeleitete Teilschlüssel). Argon2id entfällt im MVP, weil es keine Passphrase gibt (ADR-018).

**Begründung:** Bewährte Standardbibliothek statt Eigenimplementierung.

**Betrachtete Alternativen:** SQLCipher für die ganze Datei (siehe ADR-013); Argon2id zur Schlüsselableitung aus einer Passphrase (später mit US-09).

**Konsequenzen:**
- Die Herkunft des Hauptschlüssels regelt ADR-018.
- Mit einer späteren Passphrase (US-09) kommt die Schlüsselableitung (z. B. Argon2id) hinzu.

---

## ADR-015: Kategorisierung mit Regeln und Händlerverzeichnis, lokal

**Status:** Akzeptiert (2026-11-15)

**Kontext:** Mindestens 80 % der Transaktionen eines Testdatensatzes sollen korrekt kategorisiert werden (NFR3); Finanzdaten sollen das Gerät nicht verlassen.

**Entscheidung:** Die automatische Kategorisierung nutzt Regeln und ein Händlerverzeichnis und läuft ausschließlich lokal. Ein Klassifikator mit scikit-learn wird nur eingeführt, wenn die Regeln die 80 % nicht erreichen.

**Begründung:** Regeln sind nachvollziehbar, schnell und lokal ausführbar.

**Betrachtete Alternativen:** Externe KI-/LLM-Dienste (Datenschutz), lokales Sprachmodell (für das MVP überdimensioniert).

**Konsequenzen:**
- Der Testdatensatz ist früh nötig, um die Genauigkeit zu messen.
- Ein lokaler Händlerverzeichnis muss gepflegt werden, das bekannte Händler bestimmten Identifikatoren zuordnet, die in der Transaktionsbeschreibung gefunden werden können.
- Ein Klassifikator würde bei Bedarf hinter einer Schnittstelle ergänzt, ohne die Fachlogik zu ändern (ADR-004).

---

## ADR-016: Betrieb als ein lokaler Prozess

**Status:** Akzeptiert (2026-11-15)

**Kontext:** Die Demo läuft lokal auf Team- und Präsentationsrechnern (ADR-002).

**Entscheidung:** In der Demo liefert das Backend das gebaute Frontend selbst aus; ein Befehl startet alles lokal. Docker ist optional.

**Begründung:** Geringstes Setup-Risiko auf dem Präsentationsrechner.

**Betrachtete Alternativen:** Zwei getrennte Prozesse auch in der Demo (mehr Startaufwand, nur für die Entwicklung mit Hot-Reload sinnvoll); Docker als Pflicht (zusätzliche Voraussetzung auf dem Demo-Rechner).

**Konsequenzen:**
- Das Frontend muss vor der Demo gebaut werden.
- Frontend und Backend liegen im selben Ursprung, was die Absicherung vereinfacht (ADR-024).

---

## ADR-017: Prüfung der Schichtenregeln mit `import-linter`

**Status:** Akzeptiert (2026-11-15)

**Kontext:** Python erzwingt Schichtengrenzen nicht von selbst; ohne Prüfung bleibt die Abhängigkeitsregel aus ADR-004 ein Wunsch.

**Entscheidung:** Die Abhängigkeitsregel aus ADR-004 wird im Backend automatisch mit `import-linter` geprüft.

**Begründung:** Die Regel wird als Vertrag formuliert und bei jedem Test- oder CI-Lauf kontrolliert.

**Betrachtete Alternativen:** Nur Code-Reviews (unzuverlässig).

**Konsequenzen:**
- Die konkreten Verträge ergeben sich aus der Modulstruktur (ADR-031) und werden beim Aufsetzen des Projekts formuliert.
- Die Prüfung läuft bei jedem Test- oder CI-Lauf mit.

---

## ADR-018: Schlüsselquelle im MVP – Umgebungsvariable oder Konfiguration, keine Passphrase

**Status:** Akzeptiert (2026-11-15)

**Kontext:** Die App-Sperre mit PIN oder Biometrie ist ein Should (US-09) und nicht Teil des MVP. Die Verschlüsselung benötigt dennoch einen Schlüssel.

**Entscheidung:** Der Schlüssel kommt in der Demo aus einer Umgebungsvariable oder der Konfiguration. Es gibt im MVP keine Passphrase und keinen Entsperrvorgang. Der Zugriff auf den Schlüssel liegt hinter einer Schnittstelle (`KeyProvider`).

**Begründung:** Geringster Aufwand für die Demo; die Schlüsselquelle lässt sich später austauschen.

**Betrachtete Alternativen:** Passphrase mit Argon2id (später mit US-09), Schlüsselbund des Betriebssystems (Setup-Risiko auf Demo-Rechnern), Schlüsseldatei neben den Daten (praktisch kein Schutz).

**Konsequenzen:**
- NFR2 ist formal erfüllt, der Schutz ist aber schwach, sobald der Schlüssel neben den Daten liegt. Das wird als bewusste Einschränkung der Demo dokumentiert, nicht als Sicherheitsmerkmal dargestellt.
- Die Umgebungsvariable ist der Konfigurationsdatei vorzuziehen; eine Konfigurationsdatei gehört nicht ins Repository und nicht in das Verzeichnis der Datenbank.
- Fehlt der Schlüssel beim Start, bricht das Backend mit einer klaren Meldung ab und erzeugt keinen neuen, da ein neuer Schlüssel vorhandene Daten unlesbar machen würde.
- Ein Hilfskommando erzeugt einen zufälligen 256-Bit-Schlüssel.
- Später können Schlüsselbund oder Passphrase mit Argon2id (US-09) die Schlüsselquelle ersetzen, ohne Speicher oder Fachlogik zu ändern.

---

## ADR-019: Import-Bibliotheken

**Status:** Akzeptiert (2026-11-15)

**Kontext:** Der Import liest CSV- und XLSX-Dateien (ADR-008) und soll hinter einer Parser-Schnittstelle liegen (ADR-004).

**Entscheidung:** Es werden die Standardbibliothek `csv`, `openpyxl` und `charset-normalizer` (Zeichenkodierung) verwendet. pandas gehört nicht zum Kern.

**Begründung:** Wenige Abhängigkeiten, passend zur Schichtentrennung.

**Betrachtete Alternativen:** `python-calamine` als schnellere Alternative für XLSX, falls NFR1 beim Import eng wird; pandas (große Abhängigkeit, für diese Datenmenge nicht nötig).

**Konsequenzen:**
- Die Bibliotheken sind hinter der Parser-Schnittstelle austauschbar.

---

## ADR-020: Zielmarkt Österreich

**Status:** Akzeptiert (2026-11-15)

**Kontext:** Bankexporte unterscheiden sich je Land und Bank (ADR-008).

**Entscheidung:** Das MVP richtet sich an österreichische Banken, EUR und deutschsprachige Exporte. Es wird weiterhin das Format einer konkreten Bank umgesetzt (ADR-008), nicht mehrerer.

**Konsequenzen:**
- Das Händlerverzeichnis und der Testdatensatz (NFR3) enthalten österreichische Händler.
- Formate (Trennzeichen, Dezimalkomma, Datumsformat, Zeichenkodierung) sind an echten Exportdateien zu prüfen.
- Welche Bank konkret unterstützt wird und ob Girokonto- und Kreditkartenexport dasselbe Schema nutzen, ist noch offen.

---

## ADR-021: Duplikaterkennung mit Konto und Vorkommens-Nummer

**Status:** Akzeptiert (2026-11-15); konkretisiert durch ADR-027

**Kontext:** Die Mindestregel aus ADR-009 (gleiches Datum, gleicher Betrag, gleiche Beschreibung) erkennt zwei tatsächlich getrennte, gleiche Buchungen am selben Tag fälschlich als Duplikat.

**Entscheidung:** Der Duplikat-Vergleich berücksichtigt zusätzlich Konto und Vorkommens-Nummer innerhalb der Datei. Die Prüfsumme wird mit einem aus dem Hauptschlüssel abgeleiteten Schlüssel gebildet, damit sie ohne Preisgabe der Inhalte gespeichert werden kann.

**Konsequenzen:**
- Ein erneuter Import derselben Datei erzeugt dieselben Prüfsummen und damit keine Duplikate.
- Verfeinert ADR-009.

---

## ADR-022: Manuelle Korrekturen werden nie überschrieben

**Status:** Akzeptiert (2026-11-15)

**Kontext:** Bei einem erneuten Import dürfen Korrekturen der Nutzer:innen (ADR-007) nicht verloren gehen.

**Entscheidung:** Jede Transaktion merkt sich die Herkunft ihrer Kategorie (automatisch, Regel oder manuell). Manuell gesetzte Kategorien werden bei einem erneuten Import nie von der automatischen Kategorisierung überschrieben.

**Konsequenzen:**
- Das Datenmodell muss die Herkunft der Kategorie enthalten.
- Die Bedeutung der Herkunftswerte regelt ADR-030.

---

## ADR-023: Umbuchungen und Rückerstattungen im MVP nicht behandelt

**Status:** Akzeptiert (2026-11-15)

**Kontext:** Umbuchungen zwischen eigenen Konten (z. B. Abbuchung einer Kreditkartenabrechnung vom Girokonto) und Rückerstattungen verfälschen die Ausgabensummen.

**Entscheidung:** Umbuchungen und Rückerstattungen werden im MVP nicht erkannt. Das ist eine bekannte Einschränkung. Der Demo-Datensatz zeigt sie bewusst.

**Betrachtete Alternativen:** Einfache Erkennung (gleicher Betrag, gegensätzliches Vorzeichen, ähnliches Datum, verschiedene Konten); als spätere Erweiterung vorgesehen.

**Konsequenzen:**
- Ausgabensummen können überhöht sein: Die Abrechnung erscheint auf dem Girokonto als Ausgabe, die Einzelkäufe zusätzlich auf der Kreditkarte.
- Die Gegenbuchung auf dem Girokonto kann keiner passenden Kategorie zugewiesen werden und wird in der Demo als bekannte Einschränkung benannt, nicht korrigiert.

---

## ADR-024: Absicherung der lokalen Kommunikation im MVP

**Status:** Akzeptiert (2026-11-15)

**Kontext:** Auch eine lokale Schnittstelle kann von anderen Programmen oder Webseiten im Browser angesprochen werden. NFR2 regelt die Übertragung „über das Netzwerk“.

**Entscheidung:** Das Backend bindet nur an `127.0.0.1`, prüft den `Host`-Header und erlaubt keine Cross-Origin-Zugriffe. Frontend und Backend liegen im selben Ursprung, weil das Backend das Frontend ausliefert (ADR-016). Ein Sitzungstoken wird ergänzt, sobald es einen Entsperrvorgang gibt (US-09).

**Einordnung zu NFR2:** Die Kommunikation zwischen Frontend und Backend läuft auf dem Gerät und gilt nicht als Netzwerkübertragung im Sinne von NFR2. Für externe Verbindungen (US-11, US-12) gilt Verschlüsselung.

**Konsequenzen:**
- Ohne Entsperrvorgang bleibt die Schnittstelle im MVP ohne Authentifizierung; der Schutz beruht auf der Bindung an `127.0.0.1` und den genannten Prüfungen.

---

## ADR-025: Smartphone-Nutzung kein Ziel von MVP und Demo

**Status:** Akzeptiert (2026-11-15)

**Kontext:** Die Zielgruppe nutzt das Smartphone, Frontend und Backend laufen im MVP aber lokal auf dem Rechner (ADR-003).

**Entscheidung:** Die Oberfläche wird im MVP nicht für Mobilgeräte optimiert. Die Smartphone-Nutzung bleibt ein Produktziel für später.

---

## ADR-026: Datenmodell – Konto, Transaktion, Kategorien

**Status:** Akzeptiert (2026-11-15)

**Kontext:** Das MVP importiert, kategorisiert, korrigiert und wertet Transaktionen mehrerer Konten aus (ADR-005, ADR-007, ADR-008).

**Entscheidung:**
- Das Modell besteht aus zwei Entitäten: **Account** (Konto: `id`, `name`, `createdAt`) und **Transaction** (`id`, `accountId`, `bookingDate`, `amountCents`, `counterparty`, `description`, `category`, `categorySource`, `importedAt`, `updatedAt`).
- Beträge werden als Ganzzahl in Cent mit Vorzeichen gespeichert (negativ = Ausgabe, positiv = Eingang); die Währung ist im MVP immer EUR.
- Kategorien haben stabile IDs (`GROCERIES`, `RESTAURANTS_CAFES`, `TRANSPORT`, `HOUSING_UTILITIES`, `INSURANCE`, `SHOPPING`, `ENTERTAINMENT_LEISURE`, `HEALTH_PHARMACY`, `SUBSCRIPTIONS_DIGITAL`, `CASH_FINANCIAL`, `INCOME`, `UNKNOWN`); die Anzeigenamen liefert das Backend.
- Invarianten: Jede Transaktion gehört zu einem existierenden Konto und hat genau eine Kategorie. `INCOME` wird nur automatisch bei positivem Betrag vergeben; eine manuelle Korrektur setzt immer eine der 10 Ausgabenkategorien. Kontonamen sind eindeutig (ohne Beachtung der Groß-/Kleinschreibung).

**Begründung:** Ein minimales Modell deckt alle MVP-Anforderungen ab. Ganzzahlen vermeiden Rundungsfehler bei Geldbeträgen.

**Betrachtete Alternativen:** Dezimal- oder Gleitkommazahlen für Beträge (Rundungsfehler, daher verworfen); eigene Import-Entität (ein Importverlauf ist nicht gefordert); Valutadatum, IBAN und Währung (nicht gefordert, im MVP nur EUR); Konto-Typ (relevant erst bei der Erkennung von Umbuchungen, ADR-023).

**Konsequenzen:**
- Das Frontend formatiert Beträge und holt die Kategorienamen von der API.
- Die Vollständigkeit der Konten-/Transaktionsbeziehung prüft die Anwendung, nicht die Datenbank (ADR-027).
- Die Details stehen in `architecture.md`.

---

## ADR-027: Verschlüsseltes Speicherschema und Duplikat-Fingerabdruck

**Status:** Akzeptiert (2026-11-15)

**Kontext:** Daten werden datensatzweise im Anwendungscode verschlüsselt (ADR-013, ADR-014); die Duplikaterkennung soll Konto und Vorkommens-Nummer berücksichtigen (ADR-021).

**Entscheidung:**
- SQLite-Tabellen: `meta` (`schema_version`, `key_check`), `accounts` und `transactions` (jeweils `id`, `nonce`, `ciphertext`; `transactions` zusätzlich `dedupe_key`, UNIQUE).
- Alle Felder außer der ID werden verschlüsselt, auch Kontonamen. Verfahren: AES-256-GCM mit zufälligem 12-Byte-Nonce pro Datensatz; Tabellenname und ID dienen als zusätzlich authentifizierte Daten, damit Datensätze nicht vertauscht werden können.
- Aus dem Hauptschlüssel (ADR-018) werden per HKDF zwei Teilschlüssel abgeleitet: einer für die Verschlüsselung, einer für den Duplikat-Fingerabdruck.
- `key_check` ist ein bekannter, mit dem Schlüssel verschlüsselter Text. Beim Start erkennt das Backend damit einen falschen Schlüssel und bricht mit klarer Meldung ab.
- `dedupe_key` ist ein HMAC-SHA-256 (hex) über `Konto-ID | Buchungsdatum (ISO) | Betrag in Cent | normalisierter Text | Vorkommens-Nr.`. Der normalisierte Text ist Empfänger und Beschreibung zusammengefügt, Unicode-normalisiert, in Kleinschreibung und mit zusammengefassten Leerzeichen. Die Vorkommens-Nr. zählt gleiche Kombinationen innerhalb einer Datei ab 1.

**Begründung:** Der Fingerabdruck erlaubt die Duplikatprüfung, ohne Inhalte im Klartext zu speichern. Einheitliche Verschlüsselung aller Felder kostet keinen Mehraufwand.

**Konsequenzen:**
- Dieselbe Datei erneut importiert ergibt dieselben Fingerabdrücke und damit keine Duplikate. Eine korrigierte Kategorie fließt nicht in den Fingerabdruck ein.
- Fremdschlüssel zwischen Transaktion und Konto kann die Datenbank wegen der Verschlüsselung nicht prüfen; das übernimmt die Anwendung.
- Annahme: Ein Auszug enthält die Buchungen eines Tages vollständig. Wird mitten am Tag geschnitten, kann die Vorkommens-Nr. verrutschen.
- Wie Daten für Filter und Gruppierung entschlüsselt werden, regelt ADR-032.

---

## ADR-028: API-Design – REST unter `/api/v1`

**Status:** Akzeptiert (2026-11-15)

**Kontext:** ADR-012 legt REST/JSON mit OpenAPI als Schnittstelle fest; Endpunkte und Konventionen sind zu bestimmen.

**Entscheidung:**
- Basis `/api/v1`, JSON in UTF-8; Datum als `2026-10-14`, Zeitstempel in UTC, Beträge als `amountCents`. Ausnahme: `GET /health` liegt ohne Versionspräfix.
- Endpunkte: `GET /health`, `GET /categories`, `GET /import-formats`, `GET /accounts`, `POST /accounts`, `POST /imports`, `GET /transactions`, `PATCH /transactions/{id}`, `GET /summary/categories`.
- Fehler werden einheitlich als RFC-9457-Problem-Details geliefert, mit stabilem `code` für das Frontend und einer verständlichen deutschen Meldung in `detail` (NFR4).
- Die Transaktionsliste unterstützt Filter (`categories`, `accountIds`, `dateFrom`, `dateTo`), Sortierung und seitenweisen Abruf (`limit`, `offset`; Standard 100, höchstens 500) und liefert `total`.
- Die Summen pro Kategorie kommen aus einem eigenen Endpunkt, der dieselben Filter wie die Liste akzeptiert. `INCOME` wird nicht gezählt, `UNKNOWN` erscheint als eigene Zeile.
- Konten können im MVP nur angelegt und aufgelistet werden, nicht umbenannt oder gelöscht.
- Keine Authentifizierung; der Schutz beruht auf ADR-024.

**Begründung:** Wenige, feste Ressourcen; Summen aus dem Backend stimmen immer mit der gefilterten Übersicht überein. Fehlermeldungen im Backend sind einfacher als Übersetzungstabellen im Frontend.

**Betrachtete Alternativen:** Fehlertexte im Frontend aus Codes erzeugen (Mehraufwand, Mehrsprachigkeit nicht gefordert); Summen im Frontend berechnen (Abweichungsrisiko, bei großen Datenmengen langsamer); Konten löschen (wegen der zugehörigen Transaktionen nicht trivial).

**Konsequenzen:**
- Mehrsprachigkeit der Fehlermeldungen wäre später ein größerer Umbau.
- Das OpenAPI-Dokument ist der Vertrag (ADR-012); der Frontend-Client wird daraus generiert.
- Die vollständige Beschreibung der Endpunkte und Fehlercodes steht in `architecture.md`.

---

## ADR-029: Strenge Validierung beim Import

**Status:** Akzeptiert (2026-11-15)

**Kontext:** ADR-008 verlangt, dass bei Formatfehlern nichts übernommen wird. Offen war, wie mit einzelnen ungültigen Zeilen umzugehen ist.

**Entscheidung:** Eine einzelne ungültige Zeile (fehlendes Datum, fehlender oder ungültiger Betrag, weder Empfänger noch Beschreibung) verwirft die gesamte Datei. Die Fehlermeldung nennt die betroffenen Zeilen und Felder. Ein erfolgreicher Import meldet die Zahl der empfangenen, importierten und als Duplikat übersprungenen Transaktionen sowie die Zahl der neuen Transaktionen ohne erkannte Kategorie.

**Begründung:** Der Datenbestand bleibt konsistent, und es entstehen keine stillen Lücken.

**Betrachtete Alternativen:** Fehlerhafte Zeilen überspringen und melden (stille Datenlücken, Auswertungen könnten unvollständig sein).

**Konsequenzen:**
- Nutzer:innen müssen eine fehlerhafte Datei korrigieren und erneut importieren.
- Dieselbe Datei erneut hochzuladen ergibt 0 importierte Transaktionen.

---

## ADR-030: Keine Benutzerregeln im MVP, Bedeutung der Kategorie-Herkunft

**Status:** Akzeptiert (2026-11-15)

**Kontext:** ADR-022 führt die Herkunft der Kategorie ein (automatisch, Regel, manuell). Zu klären war, ob Korrekturen auch Regeln für künftige Imports erzeugen.

**Entscheidung:** Im MVP erzeugt eine Korrektur keine Regel; sie betrifft nur die einzelne Transaktion (US-03). Die Herkunftswerte bedeuten: `manual` = vom Nutzer gesetzt, `rule` = Treffer des Händlerverzeichnisses (ADR-015), `auto` = übrige automatische Ergebnisse (z. B. Eingang erkannt oder `UNKNOWN`).

**Begründung:** US-03 verlangt nur die Korrektur einzelner Transaktionen; Regeln aus Korrekturen wären zusätzlicher Umfang.

**Betrachtete Alternativen:** Regeln aus Korrekturen („Händler X → Kategorie Y“); als spätere Erweiterung denkbar.

**Konsequenzen:**
- Wiederkehrende Händler müssen einzeln korrigiert werden.
- ADR-022 bleibt unverändert: Manuell gesetzte Kategorien werden nie überschrieben.

---

## ADR-031: Backend-Architektur – Schichten, Module und Ports

**Status:** Akzeptiert (2026-11-15)

**Kontext:** ADR-004 legt Clean Architecture fest, ADR-010 bis ADR-019 die Technologien. Zu bestimmen sind Schichten, Module und die Schnittstellen zwischen Fachlogik und Außenwelt.

**Entscheidung:**
- Das Backend besteht aus vier Schichten: `domain`, `application`, `adapters` (mit `inbound/http` sowie `outbound` mit `persistence`, `crypto`, `parsing` und `classification`) und `bootstrap`. Abhängigkeiten zeigen nur nach innen.
- Die Adapter importieren sich nicht gegenseitig. Sie sprechen nur über die Ports der Anwendungsschicht; verdrahtet wird in `bootstrap`.
- Pydantic, FastAPI, SQLite, `cryptography` und die Import-Bibliotheken bleiben in den Adaptern. Die Domäne besteht aus reinem Python.
- Die Domäne enthält die Entitäten (Konto, Transaktion, Kategorie) und reine Fachregeln: Kategorisierung, Textnormalisierung für den Fingerabdruck, Filter, Sortierung, Seitenbildung und Summenbildung.
- Die Anwendungsschicht enthält je einen Use Case pro Anwendungsfall: Konto anlegen und auflisten, Transaktionen importieren, Transaktionen auflisten, Kategorie ändern, Summe pro Kategorie, Referenzdaten (Kategorien, Importformate).
- Vier Ports genügen: Speicher (Konten und Transaktionen), Dateiparser, Verschlüsselung samt Fingerabdruck und Händlerverzeichnis. Der Speicher-Port liefert alle Transaktionen; Filter und Summen wenden die Use Cases mit den Funktionen der Domäne an. Der Persistence-Adapter erhält die Verschlüsselung über den entsprechenden Port, nicht über einen Import des Crypto-Adapters.
- Der Import läuft in fünf Schritten: Konto laden und Datei einlesen (ein Fehler bricht ab, nichts wird gespeichert), Fingerabdrücke berechnen und vorhandene überspringen, neue Zeilen kategorisieren, alle neuen Transaktionen atomar speichern, Ergebnis zurückgeben (ADR-008, ADR-015, ADR-027, ADR-029).
- Das Frontend enthält keine Fachregeln; es zeigt an und sendet Eingaben.

**Begründung:** Die Abhängigkeitsregel bleibt prüfbar (ADR-017), die Fachlogik ist ohne Datenbank und Oberfläche testbar, und Adapter lassen sich einzeln austauschen.

**Betrachtete Alternativen:**
- Filter und Summen in der Datenbank: Inhalte sind verschlüsselt, SQL-Filter auf den Feldern sind daher nicht möglich (ADR-013).
- Adapter greifen direkt aufeinander zu (z. B. Persistenz auf Verschlüsselung): verletzt die Abhängigkeitsregel und macht Adapter schwer austauschbar.

**Konsequenzen:**
- Die Verdrahtung der Adapter liegt zentral in `bootstrap`.
- Die konkreten Schichtenverträge für `import-linter` werden beim Aufsetzen des Projekts formuliert (ADR-017).
- Hilfsschnittstellen wie Zeit oder ID-Erzeugung ergeben sich bei der Umsetzung.
- Die Darstellung mit Diagrammen steht in `architecture.md`.

---

## ADR-032: Zugriffsstrategie auf entschlüsselte Daten

**Status:** Akzeptiert (2026-11-15)

**Kontext:** Datensätze sind verschlüsselt gespeichert (ADR-013, ADR-027); Filter, Sortierung und Summen laufen auf entschlüsselten Daten (ADR-031).

**Entscheidung:** Bei jeder Abfrage werden alle Transaktionen entschlüsselt. Die Duplikatprüfung beim Import nutzt den unverschlüsselten Fingerabdruck und braucht keine Entschlüsselung. Wird die Abfrage zu langsam, ergänzt ein Cache um den Speicher-Port die Strategie, ohne Use Cases oder Domäne zu ändern.

**Begründung:** Einfach, ohne Zustand und ohne Cache-Fehler. Bei 1000 bis wenigen tausend Transaktionen sollte der Aufwand klein sein; der Benchmark zu NFR1 zeigt, ob das stimmt.

**Betrachtete Alternativen:** Beim ersten Zugriff laden und im Speicher halten (Cache muss bei Import und Korrektur nachgeführt werden; Klartext dauerhaft im Speicher).

**Konsequenzen:**
- Jeder Filterwechsel entschlüsselt alle Datensätze neu.
- Der Benchmark zu NFR1 entscheidet, ob ein Cache nötig ist.

---

## Offene Entscheidungen (ADR-Kandidaten)

Für diese Punkte liegt noch keine Entscheidung vor.

| Thema | Betroffen |
|---|---|
| Konkrete Bank für das MVP-Importformat samt Aufbau der Export-Dateien (Girokonto, Kreditkarte) | ADR-008, ADR-020 |

---

## Vorlage für neue ADRs

```
## ADR-0xx: Titel

**Status:** Akzeptiert | Ersetzt durch ADR-xxx | Verworfen (Datum)

**Kontext:** Ausgangslage und Rahmenbedingungen, die die Entscheidung erfordern.

**Entscheidung:** Was wird entschieden (eindeutig und überprüfbar).

**Begründung:** Warum diese Entscheidung.

**Betrachtete Alternativen:** Was wurde erwogen und warum nicht gewählt.

**Konsequenzen:** Folgen, neue Pflichten, entstehende offene Punkte.
```
