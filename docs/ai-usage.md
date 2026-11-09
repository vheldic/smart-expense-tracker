# AI-Einsatz und Reflexion – Phase 1

## Übersicht

| # | AI-Anwendung | Tool | Ergebnis |
|---|---|---|---|
| 1 | User Stories aus funktionalen Anforderungen generieren | Claude (Anthropic) | 11 User Stories mit Priorisierung und Akzeptanzkriterien als Entwurf |
| 2 | Anforderungen auf Widersprüche, Lücken und Unklarheiten prüfen | Claude (Anthropic) | 9 Befunde, davon 8 umgesetzt, 1 auf Phase 2 verschoben |
| 3 | MVP-Abgrenzung vorschlagen | Claude (Anthropic) | Entwurf für MVP-Scope, Ausschlüsse und Risiken |
| 4 | [Falls Aaron AI für die ersten Anforderungen genutzt hat: Tool und Zweck eintragen – sonst Zeile löschen] | | |

Die Projektidee, die Problemstellung, die Zielgruppe und die ersten funktionalen und nichtfunktionalen Anforderungen wurden vom Team erarbeitet. AI wurde danach zur Strukturierung, Ergänzung und Prüfung eingesetzt.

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
- Die Priorisierung der AI wurde im Team geprüft. [Team-Entscheidung eintragen, z. B.: „Das Ausgabendiagramm (US-06) wurde als Should belassen“ oder „… wurde zu Must hochgestuft, weil es für die Demo wichtig ist.“]
- Einige Ausschlüsse (z. B. „nur EUR“) stammen von der AI und wurden vom Team bestätigt.

## Reflexion

- **Wo AI geholfen hat:** Schnelle Strukturierung (User-Story-Format, Akzeptanzkriterien, Priorisierung) und vor allem das systematische Finden von Lücken, die uns selbst nicht aufgefallen sind.
- **Wo AI Grenzen hatte:** Die AI hat Annahmen getroffen, ohne sie klar als solche zu kennzeichnen – z. B. konkrete Schwellwerte oder die Annahme, dass die Abgabe über das Git-Repository erfolgt. Solche Annahmen mussten wir aktiv hinterfragen und mit der Aufgabenstellung abgleichen.
- **Verantwortung:** Alle AI-Vorschläge wurden im Team gelesen, diskutiert und gegebenenfalls angepasst. Entscheidungen über Scope und Prioritäten haben wir getroffen, nicht die AI.
- **Fazit:** „AI can generate requirements, but it cannot decide what your product should be.“ – Die AI war als Werkzeug zum Strukturieren und Prüfen sehr nützlich; was das Produkt sein soll, mussten wir selbst entscheiden.