# AI-Einsatz und Reflexion – Phase 1 und 2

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
