# Agent L – Systematischer Code-Review

**Ausgeführt von:** Claude (Opus 5.5), sequenziell in einer Sitzung mit I, J und K (kein eigener Sub-Agent)
**Datum:** 2026-12-21

## Auftrag (gekürzt)
Mindestens einen systematischen AI-Code-Review durchführen: den gesamten Code (Backend, Frontend, Tests) gegen eine feste
Prüfliste lesen, jeden Verdacht mit Test oder Probe belegen oder widerlegen, belegte Fehler beheben (erst roter Test),
den Rest begründet einordnen. Ausdrücklich bewerten, ob der Review relevante Probleme findet oder nur plausibel klingt.

Ergebnis: [`docs/code-review.md`](../code-review.md) (Prüfliste, Abdeckung, Funde R1–R25, widerlegte Vermutungen V1–V4).

## Vorgehen
1. Prüfliste K1–K10 aus Anforderungen, ADRs, CLAUDE.md und OWASP-Grundsätzen festgelegt.
2. Jede Datei in `backend/src` und `frontend/src` gegen die Liste gelesen; Verdachtsfälle notiert.
3. Verdachtsfälle zuerst mit kleinen Proben gegen den echten Code geprüft (wie Agent F), dann Test → Fix → ganze Suite.
4. Ergebnisse aus I (Mutationsanalyse) und J (Testgenerierung) als zusätzliche Prüfaufträge übernommen.

## Wichtigste Ergebnisse
- **ZIP-Bombe (R2)**, in Phase 3 als theoretisch belassen, mit Zahlen belegt (154 KB → 150 MB, 300 MB Speicher) und behoben;
  dabei die fehlende Längengrenze für Texte gefunden (R3).
- **CSRF (R8)** systematisch geprüft: kein Fehler, mit vier Tests belegt; Empfehlung `Origin`-Prüfung.
- **Kontoreihenfolge (R6)**, toter Code (R7), Werkzeugfehler (R5).
- **Teamentscheidungen vorbereitet:** Kategoriedefinitionen (R14), NFR4 bei mehreren Konten (R18).

## Was nicht auf Anhieb funktionierte
- **Erste ZIP-Bomben-Probe griff still nicht:** Der Platzhalter wurde in `xl/sharedStrings.xml` gesucht, openpyxl schreibt ihn
  aber in `xl/worksheets/sheet1.xml`. Der Parser bekam die harmlose Datei; das Ergebnis („0 MB, 0,0 s“) sah wie „kein Problem“ aus.
  Erst die Kontrolle der Textlänge im Ergebnis (11 statt 150 Mio. Zeichen) zeigte den Fehler in der Probe.
- **Reihenfolge Fix vor Test bei R2/R3:** Nach der Probe zuerst behoben. Nachträglich belegt, dass die Tests ohne Fix rot sind
  (Mutanten M41, M42).
- **Eigene Behebung erhöhte die Komplexität:** Die Längenprüfung hob `_parse_record` von 8 auf 9 (ruff C901). In eine
  Hilfsfunktion ausgelagert.
- **Unbelegte Behauptung im eigenen Code:** Im Kommentar zur Größenprüfung stand, `zipfile` lese nie mehr als angegeben. Erst
  danach mit manipulierten ZIP-Headern geprüft (stimmt, „Bad CRC-32“) und als Test festgehalten.
- **Vermutung V1 (413 als Verbindungsabbruch)** klang plausibel und hätte Code für einen Fall erzeugt, den es nicht gibt.

## Abweichungen von der Architektur
- architecture.md 8.3: veraltete Angabe „Richtwert 10 MB, endgültiger Wert noch festzulegen“ ersetzt und die Grenzen aus R2/R3
  ergänzt (Änderungshistorie). Keine neue Entscheidung im Sinne eines ADR – die Grenzen setzen ADR-029 (strenge Validierung) um.
- Keine Vertragsdatei geändert; `lint-imports` 3/3.

## Testergebnis
Backend nach allen Phase-4-Schritten: siehe `testing.md` 5 (Endstand). Alle Funde mit Test belegt, außer R5 (manuell) und R7 (toter Code).
