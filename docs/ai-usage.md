# AI-Einsatz und Reflexion – Phase 1 bis 4

## Übersicht

**Phase 1 – Requirements:**

| # | AI-Anwendung | Tool | Ergebnis |
|---|---|---|---|
| 1 | User Stories aus funktionalen Anforderungen generieren | Claude (Anthropic) | 11 User Stories mit Priorisierung und Akzeptanzkriterien als Entwurf |
| 2 | Anforderungen auf Widersprüche, Lücken und Unklarheiten prüfen | Claude (Anthropic) | 9 Befunde, davon 8 umgesetzt, 1 auf Phase 2 verschoben |
| 3 | MVP-Abgrenzung vorschlagen | Claude (Anthropic) | Entwurf für MVP-Scope, Ausschlüsse und Risiken |

Die Projektidee, die Problemstellung, die Zielgruppe und die ersten funktionalen und nichtfunktionalen Anforderungen wurden vom Team erarbeitet. AI wurde danach zur Strukturierung, Ergänzung und Prüfung eingesetzt.

**Phase 2 – Architektur:**

| # | AI-Anwendung | Tool | Ergebnis |
|---|---|---|---|
| 4 | Architekturrelevante Treiber und offene Punkte aus Anforderungen und MVP ableiten | Claude (Anthropic) | Zusammenfassung, Treiber und 9 offene Punkte bzw. Auffälligkeiten |
| 5 | Architekturvarianten und Technologien vergleichen (Brainstorming) | Claude (Anthropic) | Drei Varianten, zweimal überarbeitet, Technologievergleich je Entscheidung |
| 6 | Technologieentscheidungen vorbereiten | Claude (Anthropic) | 8 Technologieentscheidungen (ADR-010 bis ADR-017) und 8 weitere Festlegungen (ADR-018 bis ADR-025) |
| 7 | Architektur- und ADR-Dokumentation aufbauen und pflegen | Claude (Anthropic) | [`architecture.md`](architecture.md) und [`adr/`](adr/README.md) mit ADR-001 bis ADR-032 |
| 8 | Datenmodell und API-Design entwerfen | Claude (Anthropic) | Konto und Transaktion, 12 Kategorie-IDs, verschlüsseltes Speicherschema, 9 Endpunkte (ADR-026 bis ADR-030) |
| 9 | Backend-Architektur entwerfen | Claude (Anthropic) | Vier Schichten, vier Ports, Zugriffsstrategie, Schichten- und Sequenzdiagramm (ADR-031, ADR-032) |
| 10 | Hosting-Optionen vergleichen (inkl. Websuche) | Claude (Anthropic) | [`hosting.md`](hosting.md) mit Kosten, Eignung und Auswirkungen auf die Architektur |

In Phase 2 (Architektur) wurde AI für Analyse, Optionsvergleiche, Entwürfe und das Schreiben der Dokumentation eingesetzt. Jede Entscheidung wurde zuerst als Vorschlag besprochen und erst nach Bestätigung und ausdrücklicher Freigabe in [`architecture.md`](architecture.md) und [`adr/`](adr/README.md) eingetragen.

## 1. User Stories generieren

**Prompt (sinngemäß):**
> Erstelle aus diesen funktionalen Anforderungen 8–10 User Stories im Format „Als … möchte ich …, damit …“. Priorisiere sie nach Must/Should/Could und formuliere für jede Must-Story überprüfbare Akzeptanzkriterien.

**Ergebnis:** 11 User Stories (5 Must, 3 Should, 3 Could) mit Akzeptanzkriterien im Given/When/Then-Stil.

**Kritische Bewertung und Änderungen:**
- **Schwellwert 80 % hinterfragt:** Die AI hat für die Kategorisierung „≥ 80 % korrekt“ vorgeschlagen. Wir haben geprüft, ob das zu niedrig ist. Begründung für die Beibehaltung: Buchungstexte sind oft mehrdeutig (z. B. „Amazon“ = Shopping oder Abo), 100 % wären nicht realistisch testbar; die manuelle Korrektur (US-03) dient als Fallback.
- **Registrierung bewusst nicht aufgenommen:** Wir haben hinterfragt, ob eine Registrierung nötig ist. Ergebnis: Da die Daten lokal gespeichert werden, ist sie für das MVP nicht notwendig – als bewusster Ausschluss in `mvp.md` dokumentiert.
- **Sicherheit ergänzt:** Bei der Diskussion über die Bank-Verknüpfung haben wir festgestellt, dass die Finanzdaten trotz fehlender Registrierung schützenswert sind. Daraufhin wurden NFR2 (lokale Verschlüsselung) erweitert und eine zusätzliche Story US-09 (App-Sperre) aufgenommen.
- Formulierungen, Nummerierung und Tippfehler wurden überarbeitet.

## 2. Anforderungen auf Widersprüche und Lücken prüfen

**Prompt (sinngemäß):**
> Prüfe diese Anforderungen und User Stories auf Widersprüche, Lücken, Überschneidungen und nicht messbare Formulierungen. Begründe jeden Befund.

**Ergebnis:** 9 Befunde, dokumentiert in [`requirements.md`](requirements.md#prüfung-der-anforderungen-auf-widersprüche-lücken-und-unklarheiten).

**Kritische Bewertung:**
- **Besonders wertvoll:** Der Widerspruch zwischen Problemstellung („Übersicht über alle Konten“) und den Anforderungen, in denen mehrere Konten gar nicht vorkamen. Ohne diesen Befund hätte das MVP das eigentliche Problem nicht gelöst.
- Ebenfalls übernommen: fehlende Kategorie für Einnahmen („Income“), fehlende Duplikatbehandlung beim Import, nicht messbare Formulierungen in FR8/FR10.
- **Nicht direkt umgesetzt:** Die Plattformfrage (Smartphone vs. Laptop) wurde bewusst auf Phase 2 verschoben, da sie eine Architekturentscheidung ist.
- **Fehler der AI:** Nach dem Umnummerieren der User Stories hat die AI-generierte Prüfliste auf die falsche Story verwiesen (US-12 statt US-09). Der Fehler wurde bei der Durchsicht gefunden und korrigiert.

## 3. MVP-Abgrenzung

**Prompt (sinngemäß):**
> Leite aus den priorisierten User Stories einen realistischen MVP-Scope für ein Semesterprojekt ab, inklusive Demo-Szenario, ausgeschlossener Funktionen und Risiken.

**Ergebnis:** Entwurf für [`mvp.md`](mvp.md).

**Kritische Bewertung:**
- Die von der AI vorgeschlagene Priorisierung haben wir im Team geprüft und weitgehend übernommen. Ergänzt haben wir die App-Sperre (US-09) als Should-Story, weil die Finanzdaten trotz fehlender Registrierung schützenswert sind. Im MVP bleiben damit 5 Must-Stories.
- Einige Ausschlüsse (z. B. „nur EUR“) stammen von der AI und wurden vom Team bestätigt.

*Die folgenden Abschnitte 4 bis 10 gehören zu Phase 2 (Architektur).*

## 4. Architekturrelevante Punkte ableiten

**Prompt (sinngemäß):**
> Gehe die Dokumente (Anforderungen und MVP-Scope) durch, wir werden gleich die Architektur planen.

**Ergebnis:** Zusammenfassung des Projekts, architekturrelevante Treiber (lokale Verschlüsselung, Performance, Kategorisierung, Import, Erweiterbarkeit) und neun offene Punkte bzw. Auffälligkeiten, unter anderem Plattform, Schlüsselverwaltung, Logik der Duplikaterkennung, Umbuchungen und Rückerstattungen, Testdaten sowie kleine Inkonsistenzen zwischen den Dokumenten.

**Kritische Bewertung:**
- Mehrere Punkte führten später zu Entscheidungen: Schlüsselquelle (ADR-018), Verfeinerung der Duplikaterkennung (ADR-021), Umbuchungen (ADR-023), Smartphone-Nutzung (ADR-025).
- Nicht alles wurde gelöst: Umbuchungen und Rückerstattungen bleiben eine bekannte Einschränkung des MVP, die die Demo bewusst zeigt.

## 5. Architekturvarianten und Technologien vergleichen

**Prompt (sinngemäß):**
> Schlage mir drei Architekturvarianten vor, wähle welche Technologien am besten geeignet sind und begründe diese. 
>
> Das Projekt wird nicht gehostet, es geht um Projektplanung und eine Demo, der Fokus liegt auf dem MVP.
>
> Ich bevorzuge lokales Frontend und Backend wegen der Langzeitperspektive und Clean Architecture, aber lege dich bei den Technologien noch nicht fest.

**Ergebnis:** Ein Brainstorming mit Varianten, Bewertungskriterien und einem Technologievergleich je Entscheidung (Backend, Frontend, Speicher, Verschlüsselung, Import, Kategorisierung, Schnittstelle, Werkzeuge, Betrieb). Das Brainstorming ist nicht Teil der Projektdokumentation; dokumentiert wurden nur bestätigte Entscheidungen.

**Kritische Bewertung:**
- **Falsche Annahme der AI:** Die erste Fassung ging von einer veröffentlichten App aus (PWA, App-Store-Variante, Hosting als Kriterium). Das passte nicht zur Aufgabe. Wir haben das korrigiert, die Varianten wurden neu bewertet.
- **Entscheidung gegen die Empfehlung der AI:** Die AI empfahl nach der Korrektur den Python-Monolithen mit Streamlit, weil er am schnellsten zur Demo führt. Wir haben uns für getrennte Teile (Frontend und Backend) entschieden, weil sie langfristig besser ausbaubar sind und Clean Architecture besser abbilden (ADR-003, ADR-004).
- Die AI hat ihre Annahmen (z. B. Kenntnisse im Team) genannt; die Entscheidung lag beim Team.

## 6. Technologieentscheidungen vorbereiten

**Prompt (sinngemäß):**
> Schlage mir nun die Technologien vor, welche am besten geeignet sind.
>
> Für das Backend scheint Python und FastAPI am besten zu passen, beim Frontend Vue.

**Ergebnis:** Vorschläge je Bereich und danach bestätigte Entscheidungen: Python mit FastAPI, Vue 3 mit TypeScript, Vite und PrimeVue, REST mit OpenAPI, SQLite mit Verschlüsselung im Anwendungscode, `cryptography`, Regeln und Händlerverzeichnis (lokal), Betrieb als ein Prozess, `import-linter` (ADR-010 bis ADR-017). Weitere Festlegungen folgten im Gespräch (ADR-018 bis ADR-025), etwa Schlüsselquelle, Zielmarkt Österreich und Umgang mit Umbuchungen.

**Kritische Bewertung:**
- **AI relativierte ihr eigenes Argument:** Der Ökosystemvorteil von React ist für dieses MVP klein. Wir haben uns für Vue 3 entschieden, weil es leichter zu erlernen ist und React als anstrengend empfunden wurde.
- **Zu feinkörnig:** Die erste Liste offener Technologieentscheidungen war „overkill“. Wir haben sie auf Entscheidungen reduziert, die später schwer änderbar sind oder die Struktur bestimmen. Router, Formularbibliothek, Test- und Hilfswerkzeuge entscheidet die Umsetzung.
- **Folge einer Teamentscheidung:** Kein Passwort im MVP bedeutet, dass Argon2id entfällt und der Schlüssel aus einer Umgebungsvariable kommt. Der Schutz ist dadurch schwach; das ist in ADR-018 als bewusste Einschränkung der Demo festgehalten.
- Die Einschränkung auf österreichische Banken und die Entscheidung, Umbuchungen in der Demo bewusst zu zeigen, stammen vom Team.

## 7. Architektur- und ADR-Dokumentation

**Prompt (sinngemäß):**
> Erstelle eine architecture.md mit allen entschiedenen Dingen und ein ADR-File mit allen Entscheidungen. Neue Einträge erst nach Bestätigung und nach meiner Erlaubnis.

**Ergebnis:** [`architecture.md`](architecture.md) als Stand der Entscheidungen und [`adr/`](adr/README.md) mit ADR-001 bis ADR-032 (Status, Begründung, Alternativen, Konsequenzen) sowie einer Liste offener Entscheidungen.

**Kritische Bewertung:**
- **Prozessregel:** Vorschlag, Bestätigung, ausdrückliche Freigabe, Eintrag. Die AI zeigte Entwürfe und trug nichts ohne Freigabe ein.
- **Interpretationen der AI wurden gekennzeichnet und bestätigt:** z. B. die Aufteilung der Verantwortung zwischen Frontend und Backend und die Einordnung der lokalen Kommunikation unter NFR2 (kein Netzwerk im Sinne der Anforderung).

## 8. und 9. Datenmodell, API-Design und Backend-Architektur

**Prompt (sinngemäß):**
> Definiere das Datenmodell und erstelle ein Schnittstellen- und API-Design.

**Ergebnis:** Zwei Entitäten (Konto, Transaktion), zwölf Kategorie-IDs, Beträge als Ganzzahl in Cent, verschlüsseltes Speicherschema mit Duplikat-Fingerabdruck und ein REST-API mit neun Endpunkten und einheitlichem Fehlerformat (ADR-026 bis ADR-030). Zusätzlich eine Backend-Architektur mit vier Schichten (Domäne, Anwendung, Adapter, Bootstrap), vier Ports, Use Cases, Zugriffsstrategie auf entschlüsselte Daten sowie ein Schichtendiagramm und ein Sequenzdiagramm des Imports (ADR-031, ADR-032).

**Kritische Bewertung:**
- **Zu detailliert:** Der erste Entwurf enthielt Ordnerstruktur, sieben Ports, vollständige `import-linter`-Verträge und Teststrategie. Das haben wir auf das Wesentliche gekürzt; die Verträge entstehen beim Aufsetzen des Projekts.
- Fünf offene Detailentscheidungen wurden einzeln vorgelegt und bestätigt: keine Benutzerregeln im MVP, strenger Import (eine ungültige Zeile verwirft die Datei), Fehlertexte im Backend, Kontonamen mitverschlüsselt, seitenweiser Abruf.
- Die Diagramme sind in Mermaid geschrieben. Die AI konnte nicht prüfen, wie sie gerendert werden; das muss das Team in der Vorschau kontrollieren.
- Die Zugriffsstrategie (bei jeder Abfrage alles entschlüsseln) ist eine Annahme. Ob sie schnell genug ist, zeigt erst der Benchmark zu NFR1.
- Nicht überprüft: Der Entwurf wurde nicht als Prototyp getestet. Das Größenlimit für Importdateien ist nur ein Richtwert, und die Performance (NFR1) ist nicht gemessen.

## 10. Hosting-Optionen vergleichen

**Prompt (sinngemäß):**
> Auch wenn das Projekt nicht gehostet wird, sollen Hosting-Möglichkeiten in einem eigenen hosting.md verglichen werden (Kosten etc.).

**Ergebnis:** [`hosting.md`](hosting.md): Anforderungen ans Hosting, Auswirkungen auf die Architektur, sieben Optionen mit Kosten, Bewertung und Quellen. Die Preise wurden per Websuche recherchiert.

**Kritische Bewertung:**
- **Preise sind Momentaufnahmen:** Mehrere Anbieter haben 2026 ihre Preise geändert, und Quellen widersprachen sich teilweise (z. B. Hardwarepreise, Studierenden-Angebote). Drittquellen und Schätzungen sind in der Datei gekennzeichnet; vor einer Entscheidung müssen die Anbieterseiten geprüft werden.
- Ressourcenbedarf, Domainpreise und manche Regionen sind nicht belegt, sondern geschätzt (siehe Hinweis am Ende der Datei).
- **Wichtigster Befund:** Hosting kollidiert mit mehreren bestehenden Entscheidungen (ADR-005, 006, 013, 018, 024). Deshalb steht der Vergleich bewusst getrennt von den Architekturdokumenten und löst keine Änderung aus.
- Zum Datenschutz enthält die Datei nur einen Hinweis auf die DSGVO; sie ist keine Rechtsberatung.

## Reflexion – Phase 1

- **Wo AI geholfen hat:** Schnelle Strukturierung (User-Story-Format, Akzeptanzkriterien, Priorisierung) und vor allem das systematische Finden von Lücken, die uns selbst nicht aufgefallen sind.
- **Wo AI Grenzen hatte:** Die AI hat Annahmen getroffen, ohne sie klar als solche zu kennzeichnen – z. B. konkrete Schwellwerte oder die Annahme, dass die Abgabe über das Git-Repository erfolgt. Solche Annahmen mussten wir aktiv hinterfragen und mit der Aufgabenstellung abgleichen.
- **Verantwortung:** Alle AI-Vorschläge wurden im Team gelesen, diskutiert und gegebenenfalls angepasst. Entscheidungen über Scope und Prioritäten haben wir getroffen, nicht die AI.
- **Fazit:** „AI can generate requirements, but it cannot decide what your product should be.“ – Die AI war als Werkzeug zum Strukturieren und Prüfen sehr nützlich; was das Produkt sein soll, mussten wir selbst entscheiden.

## Reflexion – Phase 2

- **Wo AI geholfen hat:** Optionen strukturiert vergleichen, Folgen von Entscheidungen sichtbar machen (z. B. kein Passwort bedeutet kein Argon2id; Hosting kollidiert mit mehreren ADRs) und Entwürfe für Dokumentation, Datenmodell, API und Diagramme schnell erstellen. Die Dokumente blieben konsistent, weil Entscheidungen über Querverweise zwischen ADRs verbunden wurden.
- **Wo AI Grenzen hatte:** Die AI ging zunächst von einer falschen Annahme aus (veröffentlichte App), neigte mehrfach zur Überdetaillierung (zu viele Entscheidungen, zu viel Struktur) und konnte Diagramme und Preise nicht selbst überprüfen. Auch ihre Empfehlung (Streamlit-Monolith) passte nicht zu unseren langfristigen Zielen.
- **Verantwortung:** Alle Entscheidungen wurden einzeln bestätigt und erst nach ausdrücklicher Freigabe dokumentiert. Technologie- und Strukturentscheidungen (lokales Frontend und Backend, Clean Architecture, Vue, Zielmarkt Österreich, Umgang mit Umbuchungen) haben wir getroffen, nicht die AI.
- **Fazit:** Die AI war für Vergleiche, Entwürfe und Dokumentation sehr nützlich. Sie braucht aber klare Rahmenbedingungen (hier: kein Hosting, MVP-Fokus), eine Begrenzung auf das Wesentliche und eine Kontrolle der Ergebnisse. Welche Architektur zu uns passt, mussten wir selbst entscheiden.

---

# Phase 3 – AI-assisted Implementation

## Werkzeug und Vorgehen

**Werkzeug:** Claude (Anthropic) als Orchestrator, der spezialisierte Sub-Agents (A–H) mit jeweils eigenem Auftrag startet. Jeder Agent hat einen festen Bereich im Repository (Zuständigkeitstabelle in [`CLAUDE.md`](../CLAUDE.md)).

**Ablauf:**

| Schritt | Inhalt | Commit |
|---|---|---|
| Plan und Visualisierung | Auftrag an den Orchestrator: „Wir machen einen Plan, visualisieren ihn und lassen dann Agents bauen, sodass man jeden Arbeitsschritt verfolgen kann.“ Ergebnis: Wellen und Zuständigkeiten ([`agent-log/README.md`](agent-log/README.md)) | – |
| Schritt 0 – Verträge | `CLAUDE.md` (Regeln), Entitäten, Ports, Fehlerklassen, Stub-Signaturen, import-linter-Verträge, Format-Mapping | `84263ee` |
| Welle 1 (parallel) | A Domäne · B Speicher · C Import · D Frontend | `838e479`, `9d92cad`, `1a3f5c8`, `ab8a18d` |
| Welle 2 | E Use Cases, REST-API, Verdrahtung – App lauffähig | `003c780` |
| Welle 3 | F unabhängiger Review · G Integration und Fehlerbehebung | `a92c3fa`, `c374189` |
| Doku | H: `README.md`, [`implementation.md`](implementation.md), dieser Abschnitt | – |

Jeder Schritt endet mit einem eigenen Commit (`[Agent X]` in der Nachricht) und einem Protokoll in [`agent-log/`](agent-log/README.md) mit Auftrag, Entscheidungen, **was nicht auf Anhieb funktionierte** und Testergebnis.

**Warum feste Verträge vor der parallelen Generierung?** Vier Agents haben gleichzeitig Code geschrieben, ohne den Code der anderen zu sehen. Ohne vorher festgelegte Schnittstellen (Entitäten, Ports, Fehlercodes, Signaturen) hätte jeder Agent eigene Annahmen getroffen, z. B. Beträge als `float` statt Cent, andere Feldnamen oder eigene Fehlerklassen. Die Teile hätten erst bei der Integration nicht zusammengepasst. Deshalb hat Schritt 0 die Verträge sequenziell festgelegt, und `CLAUDE.md` verbietet stille Vertragsänderungen: Ein Agent, der eine Änderung braucht, beschreibt sie im Log. Das hat funktioniert: B und E haben den Wunsch nach einem eigenen Konfliktfehler gemeldet statt ihn einzubauen; F hat ihn danach begründet und additiv ergänzt.

**Warum ein eigener Review-Agent?** Ein Agent, der den Code geschrieben hat, prüft gegen seine eigenen Annahmen und schreibt Tests, die genau diese Annahmen bestätigen. Agent F hatte den Code von A–E nicht geschrieben und bekam den Auftrag, „wie ein Reviewer, der für das Ergebnis geradesteht“, zuerst den Code (nicht nur die Tests) zu lesen und jeden Verdacht mit einem roten Test zu belegen. Agent G hat zusätzlich aus Sicht einer Nutzerin in einem frischen Klon getestet. Beide fanden Fehler, die bei grünen Tests übersehen worden waren (siehe unten).

## Übersicht der AI-Anwendungsfälle

| # | Anwendungsfall | Agent(s) | Ergebnis |
|---|---|---|---|
| 11 | **Generierung neuer Funktionen und APIs** | A, B, C, D, E | Domänenlogik, verschlüsselter Speicher, CSV/XLSX-Parser, Vue-Oberfläche, 9 REST-Endpunkte; 376 Tests nach Welle 2 |
| 12 | **Fehleranalyse und -behebung** (Symptom → Ursache → Fix → Test) | G (G1–G5), F (F3, F4) | 5 Fehler aus dem Integrationstest, 2 aus dem Review; je ein Test, der vor dem Fix rot war |
| 13 | **Refactoring** | F (R1, R2) | Musterübersetzung in der Kategorisierung gebündelt; Import-Use-Case zeigt die 5 Schritte aus architecture.md 9.3 auf einen Blick |
| 14 | **Code-Review und Sicherheitsprüfung** | F | 10 Funde (F1–F10), davon 5 behoben, 2 Refactorings, 3 bewusst belassen; Krypto, Upload-Limit, Pfad-Traversal ohne Befund |
| 15 | **Testdatengenerierung** | C, A | Synthetische George-Dateien (Generator mit festem Seed), 77 gelabelte Buchungen für NFR3, 1000-Zeilen-Benchmark für NFR1 |
| 16 | **Dokumentation** | H | README (Schnellstart), [`implementation.md`](implementation.md), dieser Abschnitt – aus den Agent-Logs und der Git-Historie |

## Ausgewählte Prompts und Ergebnisse

Die Aufträge an die Agents hat der Orchestrator formuliert; sie stehen gekürzt am Anfang jedes Protokolls. Hier sinngemäß und weiter gekürzt.

### 11. Neue Funktion: Import-Parser (Agent C)

**Prompt (sinngemäß):**
> Implementiere `MappedFileParser` (Port `FileParser`): Formate aus `formats/*.json`, Dateityp über Endung und Magic Bytes, CSV mit Kodierungs- und Trennzeichenerkennung, XLSX mit openpyxl, Zuordnung der Spalten über Namen, strenge Validierung mit Sammlung **aller** Zeilenfehler (ADR-029), Beträge als int-Cent über `Decimal`. Erzeuge synthetische George-Beispieldateien samt reproduzierbarem Generator.

**Ergebnis:** Parser in vier Modulen, 94 Tests, 5 Beispieldateien und Generator. 1000 Zeilen in ca. 16 ms.

**Kritische Bewertung:**
- Gut: Der Agent hat eigene Annahmen zum George-Format als Liste offener Fragen dokumentiert (Spaltennamen, Kodierung, Kreditkarten-Export), statt sie als gesichert darzustellen.
- Ein Test zu XLSX-Zeilennummern schlug fehl. Der erste Verdacht (Fehler in openpyxl) war falsch; ein Experiment zeigte, dass die **Testerwartung** falsch abgezählt war.
- Die Beispieldateien sind synthetisch. Ob der Parser mit echten George-Exporten funktioniert, ist **nicht geprüft**.

### 12. Fehleranalyse: Integrationstest im frischen Klon (Agent G)

**Prompt (sinngemäß):**
> Prüfe die fertige App aus Sicht einer Nutzerin und einer Entwicklerin, die das Repository frisch klont: frischer Setup-Test nur mit Standardbefehlen, Demo-Szenario aus `mvp.md` Ende-zu-Ende im Browser inkl. Screenshots, NFR1 Ende-zu-Ende. Behebe jeden Fehler nach dem Muster **Symptom → Ursachenanalyse → Fix → Test** (Ursache statt Symptom).

**Ergebnis:** Fünf Fehler (G1–G5), geprüfte Befehlsfolge für die README, Screenshots, NFR1 im Browser 1,2–1,5 s. Tests 443 → 457.

| Nr. | Symptom | Ursache | Fix |
|---|---|---|---|
| G1 | Nach Start aus anderem Ordner sind die Daten „weg“ | Ohne `SET_DB_PATH` wurde der DB-Pfad relativ zum Arbeitsverzeichnis aufgelöst; ein Test hatte genau das festgeschrieben | Fester Standardort `<Repository>/data/expenses.db` |
| G2 | `.env` aus Windows PowerShell → Traceback bzw. „Kein Schlüssel“ | Lesen nur als UTF-8 ohne BOM; `load_environment()` stand außerhalb des `try` | UTF-16/BOM erkennen, Fehler als deutsche Meldung mit Exit 2 |
| G3 | Frischer Klon: 2 Tests rot (`nfr3_labeled.csv` fehlt) | `.gitignore`-Muster `data/` traf auch `tests/domain/data/` | Muster verankert (`/data/`, `/backend/data/`), Hygiene-Test |
| G4 | Fehlermeldung zeigt internes Feld „text“ | Feldname fehlte in der Übersetzungstabelle des Frontends | Beschriftung ergänzt |
| G5 | Ohne Frontend-Build nur JSON-404 im Browser | Für `/` gab es ohne `dist` keine Route | Hinweisseite mit den Build-Befehlen |

### 13. Refactoring und 14. Review (Agent F)

**Prompt (sinngemäß):**
> Prüfe den von A–E erzeugten Code kritisch, wie ein Reviewer, der für das Ergebnis geradesteht. Schwerpunkte: die bekannte Fehlklassifikation „Maria Hofer“ → Groceries und dieselbe Fehlerklasse bei anderen Händlern; Sicherheit (Krypto, Fehlermeldungen, Host-Header, Upload-Limit, Pfad-Traversal, Geheimnisse); Meldungen von Agent E; 1–3 gezielte Refactorings. Für jeden echten Fund erst einen roten Test, dann den Fix.

**Ergebnis:** 10 Funde, Tests 376 → 443, NFR3 90,9 % → 92,2 %. Refactorings R1 (Musterparsing an einer Stelle, `_CompiledPattern`) und R2 (`ImportTransactions.execute` mit Hilfsmethode `_new_transaction`).

**Kritische Bewertung:**
- Der Agent hat bewusst **kein** drittes Refactoring gemacht, weil die übrigen Kandidaten nur Kosmetik waren, und bei R1 ausdrücklich keinen Geschwindigkeitsgewinn behauptet (gemessen: unverändert).
- Zwei Funde (XLSX-ZIP-Bombe, Parser-Komplexität) wurden bewusst nicht behoben und als offene Punkte notiert, statt kurz vor der Abgabe riskant umzubauen.

### 15. Testdaten für NFR3 (Agent A)

**Prompt (sinngemäß):**
> Erstelle einen gelabelten NFR3-Datensatz (≥ 60 Zeilen) im George-Stil und miss die Genauigkeit ehrlich (≥ 80 %).

**Ergebnis:** 77 Buchungen, erste Messung 70/77 = 90,9 %. Der Agent hat die 7 Fehlschläge einzeln aufgelistet, darunter „Maria Hofer“ → Groceries, statt den Datensatz an den Algorithmus anzupassen.

**Kritische Bewertung:** Den Datensatz hat dieselbe AI erstellt, die auch das Händlerverzeichnis geschrieben hat. Die Quote ist daher eher optimistisch; ein unabhängiger Datensatz (z. B. echte, anonymisierte Buchungen aus dem Team) wäre aussagekräftiger.

## Beispiele, in denen AI-generierter Code korrigiert werden musste

### Beispiel 1: „Maria Hofer“ wird zu Groceries (Agent A → Agent F)

**AI-Vorschlag (Agent A):** Jedes Muster aus dem Händlerverzeichnis wird als ganzes Wort im Text „Partnername + Buchungstext“ gesucht. Alle Tests waren grün, NFR3 lag bei 90,9 %.

**Problem:** Für das Muster `hofer` ist „maria **hofer** rueckzahlung konzertkarten“ ein korrekter Treffer. Agent A hat den Fall im Log genannt, aber nicht gelöst. Agent F zeigte, dass es kein Einzelfall ist:
```
Maria Hofer     | Rueckzahlung Konzertkarten  (-45,00) -> GROCERIES, rule
Maria Hofer     | Rueckzahlung                (+45,00) -> GROCERIES, rule   ← mindert die Groceries-Summe!
Anna Doppler    | Geschenk                             -> TRANSPORT, rule
Aida Kovac      | Babysitting                          -> RESTAURANTS_CAFES, rule
Michael Douglas | Anteil Urlaub                        -> SHOPPING, rule
```
Bei einem Eingang zählte die Rückzahlung einer Person sogar als Erstattung und **senkte** die Ausgaben – ein fachlicher Fehler, den kein Test bemerkt hatte.

**Korrektur (Agent F):** Ein `~` vor dem Muster kennzeichnet 14 Händlernamen, die auch Familiennamen sind. Sie treffen nur mit Händlerkontext (Kartenzahlung, Rechtsform, Filialzusatz oder Partnername ist nur der Name). Vorher/Nachher in `domain/categorization.py`:
```python
# vorher
found = regex.search(text)
if found is None:
    continue
rank = (-_pattern_length(entry), found.start(), entry.pattern)
```
```python
# nachher
found = compiled.regex.search(text)
if found is None:
    continue
if compiled.needs_context and not _has_merchant_context(compiled, text, found.end(), counterparty):
    continue
rank = (-compiled.length, found.start(), entry.pattern)
```
Verworfen wurden „Muster präzisieren“ (verliert echte Kartenzahlungen) und eine allgemeine Personennamen-Heuristik (hätte „Wiener Linien“ ausgeschlossen). **NFR3: 70/77 (90,9 %) → 71/77 (92,2 %)**, Datensatz unverändert.

### Beispiel 2: Die Korrektur brach zuerst den Demo-Test (Agent F)

Die erste Fassung der Kontextregel kannte nur Kartenzahlung, Rechtsform und Filialzusatz. Danach schlug der **Demo-Szenario-Test von Agent E** fehl: Kreditkarte `unknown` 2 statt 0. Ursache: In der Kreditkarten-XLSX stehen Zeilen wie „THALIA | Thalia Wien Mitte“ ohne `POS`/`K1`, weil auf einer Kreditkartenabrechnung jede Zeile eine Kartenzahlung ist. Ergänzt wurde der Hinweis „Partnername ist nur der Name“, der „Hofer Maria“ (Nachname zuerst) weiterhin als Person erkennt. Ohne den Integrationstest eines anderen Agents wäre die Verschlechterung nicht aufgefallen.

### Beispiel 3: `.gitignore` versteckte die Testdaten (Agent G, G3)

Im Arbeitsbereich der Agents waren alle Tests grün. Erst im **frischen Klon** fehlte `backend/tests/domain/data/nfr3_labeled.csv`: Das Muster `data/` (gedacht für die Laufzeit-Datenbank) traf jeden Ordner namens `data`. Die Datei war daher nie committet, und der zentrale Nachweis für NFR3 fehlte für alle, die das Repository klonen. Im eigenen Arbeitsbereich war der Fehler nicht sichtbar, weil die Datei dort lokal existierte. Korrektur: verankerte Muster und ein Test (`test_repository_hygiene.py`), der mit dem alten `.gitignore` rot ist.

### Weitere Korrekturen aus den Protokollen

- **Host-Prüfung (Agent E → F, F4):** `value.rsplit(":", 1)[0]` akzeptierte `localhost:8000@evil.example`. Ersetzt durch strenges Parsen nach RFC 9110.
- **Test schrieb falsches Verhalten fest (Agent E → G, G1):** `test_defaults_without_anything` hielt fest, dass die Datenbank im Arbeitsverzeichnis liegt – genau der Fehler, der nach einem Neustart wie Datenverlust aussah.
- **500 statt 409 (Agent B/E → F, F3):** Ein gleichzeitiger Import ergab „unerwarteter Fehler“, obwohl nichts kaputt war.
- **Selbstkorrekturen der Agents:** A entfernte einen eigenen Test, der „UBER *EATS“ → Transport als richtig festschrieb; E bemerkte erst im exportierten `openapi.json`, dass der Pfadparameter `{transaction_id}` statt `{id}` hieß; D stellte fest, dass `vue-tsc` Tippfehler in Tabellen-Slots nicht erkannte, und typisierte die Slots.

## Unterschiede zwischen AI-Vorschlag und finaler Implementierung

| Stelle | Erster AI-Vorschlag | Finale Implementierung | Gefunden durch |
|---|---|---|---|
| Kategorisierung (`categorization.py`) | Jeder Wortgrenzen-Treffer zählt | `~`-Muster nur mit Händlerkontext | Review F (F1) |
| Freizeit-Muster (`merchants.json`) | `*bad` | `*hallenbad`, `*freibad`, `*strandbad` … (Ortsname „Bad Ischl“) | Review F (F2) |
| Konflikt beim Speichern (`sqlite_repository.py`) | `DuplicateFingerprintError` mit `INTERNAL_ERROR` → 500 | `ImportConflict` → 409 mit Hinweis „erneut starten“ | B/E gemeldet, F behoben (F3) |
| Host-Header (`middleware.py`) | Alles nach letztem `:` abschneiden | Strenges Parsen, ungültig → abgelehnt | Review F (F4) |
| Meldung bei fehlendem Schlüssel (`key_provider.py`) | Python-Einzeiler zum Erzeugen | Verweis auf `python -m expense_tracker.bootstrap.keygen` | E gemeldet, F behoben (F5) |
| DB-Standardpfad (`config.py`) | relativ zum Arbeitsverzeichnis | `<Repository>/data/expenses.db` | Integration G (G1) |
| `.env` lesen (`config.py`) | nur UTF-8 | UTF-8, UTF-8 mit BOM, UTF-16 | Integration G (G2) |
| `.gitignore` | `data/` | `/data/`, `/backend/data/` | Integration G (G3) |
| Fehlende Frontend-Build (`app.py`) | JSON-404 | Hinweisseite (503) mit Befehlen | Integration G (G5) |
| PrimeVue-Version (`package.json`) | „latest“ wäre PrimeVue 5 (andere Lizenz) | PrimeVue 4.5.5 (MIT) | Agent D selbst (`npm view`) |

## Kritische Bewertung und Reflexion – Phase 3

**Kennzahlen (aus Git-Historie und Logs):**
- 8 Commits für Phase 3 (Schritt 0 und Agents A–G), 117 geänderte bzw. neue Dateien.
- Tests: 0 nach Schritt 0 → 376 nach Welle 2 → 443 nach Review → **457** nach Integration.
- NFR1: 0,19–0,27 s im HTTP-Test, 1,2–1,5 s im Browser (Grenze 10 s).
- NFR3: 90,9 % → 92,2 % (Grenze 80 %).
- `lint-imports`: 3 Verträge über alle Wellen eingehalten.

**Wo AI geholfen hat:**
- **Tempo und Parallelität:** Durch die festen Verträge konnten vier Agents gleichzeitig arbeiten, und die Teile passten bei der Integration zusammen. Der Demo-Szenario-Test lief beim ersten Lauf grün.
- **Testabdeckung:** Die Agents haben Tests aus den Akzeptanzkriterien geschrieben, auch für Randfälle, an die wir selbst kaum gedacht hätten (UTF-16 ohne BOM, AAD-Tausch, Klartext in der WAL-Datei, Host-Header-Varianten).
- **Nachvollziehbarkeit:** Jede Entscheidung und jeder Fehler steht mit Ursache im Protokoll. Die Protokolle sind ehrlich, auch über eigene Fehler (falsche Testerwartungen, zu gierige Muster).

**Wo AI Grenzen hatte:**
- **Fachliche Fehler trotz grüner Tests:** „Maria Hofer“ und die Summenverfälschung durch Rückzahlungen fielen keinem Test auf, weil die Tests dieselben Annahmen hatten wie der Code. Gefunden hat sie erst ein unabhängiger Review.
- **Tests können falsches Verhalten festschreiben:** G1 und der „UBER *EATS“-Test von A zeigen, dass ein grüner Test nicht beweist, dass das Verhalten richtig ist.
- **Ungeprüfte Annahmen:** Das George-Format stammt aus einer öffentlichen Importkonfiguration, nicht aus einem echten Export. Die AI hat das offen dokumentiert, prüfen kann es aber nur das Team.
- **Umgebung:** Der Arbeitsbereich der Agents war nicht repräsentativ (G3 nur im frischen Klon sichtbar, kein Test auf echtem macOS/Windows).
- **Gefahr unverstandenen Codes:** Der Code ist zu großen Teilen AI-generiert (rund 3 250 Zeilen Python, ein Vue-Frontend). Wer ihn nicht versteht, kann ihn im Code-Review nicht verteidigen. Deshalb listet [`implementation.md`](implementation.md#11-neuralgische-punkte-für-das-code-review) die neuralgischen Stellen, die das Team erklären können muss.

**Verantwortung:**
- Geprüft wurde der Code durch automatische Tests, `import-linter`, `ruff`, einen unabhängigen Review-Agent, einen Integrationstest im Browser und eine Sichtprüfung der Ergebnisse durch das Team.
- **Offen:** Das Team muss den Code – mindestens die neuralgischen Punkte in `implementation.md` – vor dem Code-Review selbst durchgehen und erklären können. Das ist zum Zeitpunkt dieser Dokumentation **noch nicht abgeschlossen**.
- Ebenfalls offen: Bestätigung des George-Formats mit einem echten Export und ein Durchlauf der README-Befehle auf macOS und Windows.

**Fazit:** AI hat in Phase 3 den Großteil des Codes geschrieben und dabei schnell und gründlich gearbeitet. Die wichtigsten Fehler hat aber nicht die generierende AI gefunden, sondern ein unabhängiger Prüfschritt mit anderer Perspektive (Review, frischer Klon, echter Browser). Feste Verträge, kleine nachvollziehbare Schritte und getrennte Prüfung waren deshalb wichtiger als die Generierung selbst. Für das Ergebnis verantwortlich bleibt das Team.

---

# Phase 4 – Quality Assurance & Testing

## Werkzeug und Vorgehen

**Werkzeug:** Claude (Anthropic, Modell Opus 5.5) in Claude Code. Anders als in Phase 3 liefen die vier Arbeitsschritte nicht als getrennte Sub-Agents, sondern nacheinander in einer Sitzung; die Protokolle behalten trotzdem die Gliederung je Schritt bei.

**Auftrag (sinngemäß):**
> Phase 4 (Aufgabenstellung eingefügt). Prüfe das Repository, lerne das Projekt und unsere Arbeitsweise und mache für Phase 4 genauso weiter.

Ergänzt während der Arbeit: „Nichts committen oder pushen, bevor ich es geprüft habe.“ Alle Änderungen liegen daher als nicht committete Änderungen zur Durchsicht vor.

| Schritt | Inhalt | Protokoll |
|---|---|---|
| I – Teststrategie und Messung | Werkzeuge, Ausgangsmessung (Abdeckung, Mutationsanalyse), Lücken schließen | [`I-teststrategie.md`](agent-log/I-teststrategie.md) |
| J – Testfallgenerierung | Rückverfolgbarkeit, AI-generierte Tests, Integrationstests, unabhängiger NFR3-Datensatz | [`J-testgenerierung.md`](agent-log/J-testgenerierung.md) |
| K – Frontend-Tests | Vitest-Infrastruktur, 68 Tests, Mutationsanalyse im Frontend | [`K-frontend-tests.md`](agent-log/K-frontend-tests.md) |
| L – Code-Review | Prüfliste, Funde R1–R25, widerlegte Vermutungen V1–V4 | [`L-code-review.md`](agent-log/L-code-review.md), [`code-review.md`](code-review.md) |

**Leitfrage der Phase:** Erkennen die – größtenteils AI-generierten – Tests überhaupt relevante Fehler? Deshalb wurde nicht nur weiterer Test-Code erzeugt, sondern die Wirksamkeit der Tests objektiv gemessen (Mutationsanalyse) und die Kategorisierung mit einem unabhängigen Datensatz gegengeprüft.

## Übersicht der AI-Anwendungsfälle

| # | Anwendungsfall | Schritt | Ergebnis |
|---|---|---|---|
| 17 | **Teststrategie und Rückverfolgbarkeit** | I, J | [`testing.md`](testing.md): Teststufen, Matrix Akzeptanzkriterium → Tests, Definition of Done |
| 18 | **Wirksamkeit der Tests messen** (Mutationsanalyse) | I, K | Skript mit 43 Backend- und 16 Frontend-Mutanten; Ausgangsstand 36/40, Endstand 43/43 und 16/16 |
| 19 | **Testfallgenerierung aus Akzeptanzkriterien** | J, K | 5 neue Integrationstest-Dateien, 8 Randfälle, 68 Frontend-Tests; 3 echte Fehler gefunden (R1, R4, R6) |
| 20 | **Unabhängige Testdaten** | J | 85 gelabelte Buchungen, ohne Kenntnis des Händlerverzeichnisses: NFR3 87,1 % statt 92,2 % |
| 21 | **Systematischer Code-Review** | L | Prüfliste K1–K10, 25 Funde, davon 12 behoben; 4 widerlegte Vermutungen |
| 22 | **Fehleranalyse mit Proben** | L | ZIP-Bombe mit Zahlen belegt (154 KB → 150 MB, 300 MB Speicher), CSRF geprüft, gefälschte ZIP-Größen geprüft |

## Ausgewählte Prompts und Ergebnisse

### 18. Mutationsanalyse

**Prompt (sinngemäß, Teilauftrag I):**
> Die Abdeckung liegt bei 94 %. Prüfe, ob die Tests Fehler auch *bemerken*: Baue an den neuralgischen Stellen aus implementation.md 11 jeweils einen typischen Fehler ein, nenne die verletzte Anforderung und lass die Tests laufen. Arbeite in einer Kopie, nie im Arbeitsbereich.

**Ergebnis:** 36 von 40 Fehlern erkannt. Die vier unbemerkten zeigen typische Schwächen AI-generierter Tests: ein Test, dessen Name mehr verspricht, als er prüft (M03); ein Test, der nur das Endergebnis 413 prüft, nicht den Schutzmechanismus (M31); zwei Pfade, die nie ausgeführt wurden (M34, M40).

**Kritische Bewertung:**
- Ohne die Mutationsanalyse wären die Lücken nicht aufgefallen: Die betroffenen Stellen waren laut Abdeckung „getestet“, und die Testnamen klangen richtig.
- Die Mutanten wählt dieselbe AI aus, die auch Tests schreibt. Für das Backend wurden sie deshalb festgelegt, bevor neue Tests entstanden; im Frontend stammen beide aus derselben Sitzung – dort ist 100 % nur eine Obergrenze.

### 19. Testfallgenerierung aus Akzeptanzkriterien

**Prompt (sinngemäß, Teilauftrag J):**
> Ordne jedes Akzeptanzkriterium von US-01 bis US-05 den vorhandenen Tests zu und erzeuge Tests für die Lücken. Gleiche jeden Vorschlag mit den vorhandenen Tests ab, lege vor dem Lauf die Erwartung aus den Anforderungen fest und bewerte jedes Rot: Fehler im Code oder falsche Erwartung?

**Ergebnis:** Von 24 Vorschlägen für Randfälle waren 13 schon abgedeckt, 2 ohne Grundlage in den Anforderungen und 1 trivial. Von den 8 übernommenen war einer rot und deckte einen echten Fehler auf: Ein von Excel berechneter Betrag (`0.30000000000000004`) ließ den ganzen Import scheitern (R1). Der neue Vertragstest fand drei fehlende Fehlercodes im Frontend (R4). Der eigenschaftsbasierte Konsistenztest (60 zufällige Filterkombinationen) fand keinen Fehler, erkennt aber allein alle 8 Filter-/Summen-Mutanten.

**Kritische Bewertung:**
- **Masse ist kein Ziel:** Mehr als die Hälfte der Vorschläge war überflüssig. Ohne Abgleich wären doppelte Tests entstanden, die nichts zusätzlich prüfen.
- **Fokus auf den Erfolgsfall:** Der Korrekturtest prüfte alle erlaubten Kategorien, aber nicht das Verbot von INCOME/UNKNOWN (Mutante M36 überlebte in der Einzelprüfung).

### 20. Unabhängiger NFR3-Datensatz

**Prompt (sinngemäß):**
> Erstelle 80+ gelabelte Buchungen einer Studentin in Österreich, ohne merchants.json oder den ersten Datensatz anzusehen. Passe das Verzeichnis danach nicht an.

**Ergebnis:** 74/85 = 87,1 % (ohne mehrdeutige Zeilen 90,1 %) gegenüber 92,2 % auf dem Datensatz aus Phase 3. NFR3 bleibt erfüllt.

**Kritische Bewertung:** Der Abstand bestätigt die Vermutung aus Phase 3, dass die erste Quote optimistisch war. Wertvoller als die Zahl waren die Fehlschläge: Drei mehrdeutige Fälle (Drogerie, Handyvertrag) zeigen, dass die Anforderungen die Kategorien nicht definieren (R14) – eine Lücke aus Phase 1, die erst jetzt sichtbar wurde.

### 21. Systematischer Code-Review

**Prompt (sinngemäß, Teilauftrag L):**
> Lies den gesamten Code gegen eine feste Prüfliste (Korrektheit, Fehlermeldungen, Validierung, Sicherheit, Integrität, Architektur, Wartbarkeit, Testqualität, Performance, Konsistenz). Zähle einen Fund erst, wenn ein Test oder eine Probe ihn belegt; liste widerlegte Vermutungen getrennt.

**Ergebnis:** [`code-review.md`](code-review.md) – 25 Funde (12 behoben, darunter die ZIP-Bombe aus Phase 3 und eine fehlende Längengrenze), 4 widerlegte Vermutungen.

## Beispiele, in denen AI-Ergebnisse korrigiert werden mussten

### Beispiel 1: Ein Test, der nicht prüft, was sein Name sagt (Phase 3 → Phase 4)

`test_fingerprint_key_differs_from_encryption_key` (Agent B, Phase 3) sollte belegen, dass Verschlüsselung und Fingerabdruck verschiedene Teilschlüssel nutzen (ADR-027). Geprüft wurde nur der Unterschied zum Hauptschlüssel:
```python
# vorher
plain_hmac = hmac.new(key, b"x", hashlib.sha256).hexdigest()
assert _cipher(key).fingerprint("x") != plain_hmac
```
```python
# nachher
assert fingerprint == hmac.new(dedupe_key, b"x", hashlib.sha256).hexdigest()
assert fingerprint != hmac.new(enc_key, b"x", hashlib.sha256).hexdigest()
```
Gefunden hat das kein Review des Testcodes, sondern die Mutante M03, die beide Teilschlüssel gleich macht – alle 457 Tests blieben grün.

### Beispiel 2: Falsche Erwartung aus einem Protokoll übernommen (Phase 4)

Für die Zahl 1000 erwartete der neue Frontend-Test „1 000“ mit schmalem Leerzeichen (U+202F), weil das Protokoll von Agent G das für Chrome beschrieb. Node liefert U+00A0. Das Zeichen hängt von der ICU-Version ab; der Test vergleicht jetzt ohne diesen Unterschied. Lehre: Erwartungen nachmessen statt übernehmen – auch aus eigenen früheren Protokollen.

### Beispiel 3: Plausible Vermutung, die nicht stimmte (Phase 4)

Der Review vermutete, dass der Browser bei einer zu großen Datei statt der 413-Meldung „Backend nicht erreichbar“ zeigt, weil der Server früh antwortet, ohne den Upload zu lesen (V1). Mit einem echten Server und httpx kam die Meldung in allen Läufen korrekt an. Ohne Probe wäre Code für einen Fall entstanden, den es nicht gibt. Der Test bleibt als Regressionstest.

### Beispiel 4: Eine Probe, die still nicht griff (Phase 4)

Die erste Probe zur ZIP-Bombe ersetzte einen Platzhalter in der falschen XML-Datei der XLSX. Der Parser bekam eine harmlose Datei, das Ergebnis („0 MB, 0,0 s“) sah wie „kein Problem“ aus. Erst die Kontrolle, ob der lange Text überhaupt ankam, deckte den Fehler in der Probe auf. Die korrigierte Probe zeigte 150 MB und 300 MB Speicher – Anlass für die Behebung R2.

### Beispiel 5: Fehlerfall, der keiner ist (Phase 4)

Ein neuer Test sollte zeigen, dass zwei identische Buchungen eines Tages in zwei verschiedenen Dateien zu einer verlorenen Buchung führen. Beim Ausformulieren zeigte sich: Für die App ist die zweite Datei nicht von einem erneuten Import der ersten zu unterscheiden – das Überspringen ist richtig (US-05). Statt die Duplikatregel zu „reparieren“ (und echte Re-Importe doppelt anzulegen), ist der Fall jetzt als Grenze von ADR-021 dokumentiert (R17).

### Weitere Korrekturen aus den Protokollen
- **Eigener Fix erhöhte die Komplexität** von `_parse_record` über die Grenze → in eine Hilfsfunktion ausgelagert (L-Log).
- **Unbelegte Behauptung im eigenen Code-Kommentar** (zipfile und gefälschte Größen) → nachträglich geprüft und als Test festgehalten.
- **Fix vor Test** bei R2/R3 → Rot-Nachweis über Mutanten nachgeholt.
- **Werkzeugfehler:** Das eigene Mutationsskript meldete zuerst Logzeilen als rote Tests und las Vitest-Ausgaben vom falschen Kanal; beides erkannt, weil die Spalte „erkannt durch“ leer oder unplausibel war.

## Kritische Bewertung und Reflexion – Phase 4

**Kennzahlen:**
- Tests: 457 → **497** im Backend, 0 → **68** im Frontend.
- Abdeckung Backend (Zeilen): 95,6 % → 96,2 %; Frontend: 90,6 % der Zeilen.
- Mutationswert Backend: 90 % (36/40) → 100 % (43/43); Frontend 16/16.
- NFR3: 92,2 % (eigener Datensatz) und 87,1 % (unabhängiger Datensatz).
- Gefundene und behobene Fehler im Code: 6 (R1–R6), dazu 4 Testlücken (R9–R12); erstmals auf Windows geprüft.

**Wo AI geholfen hat:**
- **Breite:** Rückverfolgbarkeit über alle Akzeptanzkriterien, ein Frontend-Testgerüst mit 68 Tests und eine Mutationsanalyse waren in einer Sitzung möglich.
- **Ideen für Randfälle,** auf die wir selbst kaum gekommen wären: Rechenrauschen in Excel-Zellen, Zeitzone westlich von UTC für Datumstests, gefälschte ZIP-Größen, CSRF über „einfache“ Anfragen.
- **Messbarkeit:** Die AI hat ihre eigenen Tests einer objektiven Prüfung unterzogen, statt sie nur zu behaupten.

**Wo AI Grenzen hatte:**
- **AI-Tests bestätigen gern, was der Code tut.** Der irreführende Test aus Phase 3 (Beispiel 1) und die Lücken R10–R12 waren grün und sahen richtig aus. Erst eine Messung von außen (Mutanten) zeigte sie.
- **Plausibel ist nicht richtig:** V1 und V4 klangen überzeugend und waren falsch. Ohne die Regel „erst belegen, dann zählen“ hätte der Review Fehlalarme gemeldet und „behoben“.
- **Überflüssiges:** Mehr als die Hälfte der vorgeschlagenen Randfälle war schon abgedeckt.
- **Fachliche Lücken kann AI nur sichtbar machen, nicht entscheiden:** Welche Kategorie eine Drogerie hat (R14) und ob NFR4 bei mehreren Konten erfüllt sein muss (R18), entscheidet das Team.
- **Prüfung derselben Quelle:** Mutanten, Tests und Testdaten stammen von AI. Die Gegenmaßnahmen (Mutanten vor neuen Tests festgelegt, Datensatz ohne Kenntnis des Verzeichnisses) mindern das, ersetzen aber keine echten Daten.

**Verantwortung:**
- Alle Änderungen liegen als nicht committete Änderungen zur Durchsicht durch das Team vor.
- **Offen für das Team:** Entscheidungen zu R14 (Kategoriedefinitionen), R18 (NFR4 bei mehreren Konten) und R8 (`Origin`-Prüfung); Prüfung mit einem echten George-Export; Durchsicht der Änderung an architecture.md 8.3.

**Fazit:** „AI can generate code, tests and reviews, but it cannot guarantee software quality.“ – In Phase 4 hat AI viele Tests geschrieben, aber den größten Erkenntnisgewinn brachten die Prüfungen *der* Tests: Mutationsanalyse, unabhängige Daten und belegte statt vermutete Funde. Die AI-generierten Tests aus Phase 3 hatten trotz 94 % Abdeckung Lücken; die in Phase 4 generierten haben welche dort, wo sie nur den Erfolgsfall prüfen. Qualität entstand nicht durch mehr Tests, sondern durch die systematische Prüfung gegen die Anforderungen.
