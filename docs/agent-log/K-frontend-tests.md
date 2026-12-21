# Agent K – Frontend-Tests (Vitest)

**Ausgeführt von:** Claude (Opus 5.5), sequenziell in einer Sitzung mit I, J und L (kein eigener Sub-Agent)
**Datum:** 2026-12-21

## Auftrag (gekürzt)
Offener Punkt aus Phase 3 (G-Log, implementation.md 12): Das Frontend hatte keine Tests; Fehler G4 (internes Feld „text“ in
der Fehlermeldung) hätte ein Komponententest gefunden. Testinfrastruktur einrichten und die Anforderungen prüfen, die im
Frontend umgesetzt sind: Anzeige (Datum, Beträge), Filter und Summen mit demselben Filter (US-04), Korrektur sofort sichtbar
(US-03), Import-Ablauf (US-01, NFR4), verständliche Fehler (NFR4), keine HTML-Ausgabe von Serverdaten.

## Was gebaut wurde
| Datei | Prüft |
|---|---|
| `frontend/vitest.config.ts`, `tests/global-setup.ts` | Vitest mit happy-dom; Zeitzone America/New_York für alle Tests |
| `tests/format.test.ts` | Cent → €, Datum ohne UTC-Verschiebung (auch an der Zeitumstellung), Feldbeschriftungen (G4) |
| `tests/api/client.test.ts` | Query-Aufbau, Liste und Summen mit identischem Filter, Multipart-Upload, Fehler → ApiError |
| `tests/components/ProblemMessage.test.ts` | Zeilenfehler mit deutscher Beschriftung, Kürzung langer Listen, kein HTML (XSS) |
| `tests/components/ImportPanel.test.ts` | Kontovorauswahl, Freigabe des Buttons, Ergebnistext, Fehler, kein doppelter Upload |
| `tests/components/CreateAccountDialog.test.ts` | Trimmen, 409 → „Name bereits vergeben.“ |
| `tests/components/TransactionTable.test.ts` | UNKNOWN hervorgehoben, Korrektur löst genau ein Ereignis aus |
| `tests/components/FilterBar.test.ts` | „Nur nicht erkannte“, Zurücksetzen, Mehrfachauswahl, Zeitraum von ≤ bis |
| `tests/composables/useReferenceData.test.ts` | Kontoreihenfolge (Fix R6), Beschriftungen, Backend-Status |
| `tests/App.test.ts` | Seite als Ganzes: gleicher Filter, Seite 1 nach Filterwechsel, Summen nach Korrektur, verspätete Antworten |
| `src/composables/useReferenceData.ts` | Fix R6: neues Konto in Anlagereihenfolge statt alphabetisch |
| `package.json`, `tsconfig.json` | Skripte `test`, `test:watch`, `coverage`; Tests werden von `vue-tsc` mitgeprüft |

## Entscheidungen
- **Vitest 4.1 statt 5, happy-dom statt jsdom.** Vitest 5 verlangt Node ≥ 22.12, jsdom 31 Node ≥ 22.22. Das Projekt nennt
  Node ^20.19 als Mindestversion (Vorgabe von Vite 8); die Testwerkzeuge sollen sie nicht anheben. Vitest 4.1 unterstützt
  Vite 8 und Node 20. Alle vier Pakete MIT-lizenziert.
- **Tests in `frontend/tests/`** (spiegeln `src/`), wie im Backend. `tsconfig` schließt sie ein, damit `npm run build` sie mit
  typprüft – das fand gleich einen Fehler (siehe unten).
- **Zeitzone westlich von UTC fest eingestellt.** Ein Rückfall auf `new Date('2026-10-14')` (UTC-Mitternacht) fällt nur
  westlich von UTC auf; auf CI-Servern in UTC wäre der Test sonst wirkungslos. Ein eigener Test prüft, dass die Zeitzone greift.
- **Backend über den API-Client ersetzen** (`vi.spyOn(api, …)`), nicht über `fetch`: Die Komponenten werden mit realistischen
  Antworten geprüft, der Client hat eigene Tests mit ersetztem `fetch`.
- **Keine E2E-Tests mit Playwright:** bräuchte zusätzliche Browser-Downloads; den Ablauf im echten Browser hat Agent G in Phase 3
  geprüft. `App.test.ts` und der Echtserver-Test (J) decken die Nahtstellen ab. Empfehlung für später in `testing.md`.

## Prüfung der Tests: Mutationsanalyse im Frontend
16 gezielte Fehler (u. a. Datum über `toISOString`, nur die erste Kategorie gesendet, Summen ohne Filter, verspätete Antwort
überschreibt neuere, `v-html` in der Fehlermeldung): **16/16 erkannt**, jeweils durch den dafür gedachten Test (nicht durch
Übersetzungsfehler). Einschränkung: Tests und Mutanten stammen aus derselben Sitzung – 100 % ist eine Obergrenze, kein
unabhängiger Nachweis.

## Was nicht auf Anhieb funktionierte
- **Falsche Erwartung (AI):** Für die Tausendergruppe „1 000“ nahm ich das schmale Leerzeichen U+202F an (aus dem G-Log über
  Chrome). Node liefert U+00A0. Die Zeichen hängen von der ICU-Version ab; die Tests vergleichen jetzt ohne diesen Unterschied.
  Lehre: eine Erwartung nachmessen, statt sie aus einem Protokoll zu übernehmen.
- **Unsauberer Testaufbau (AI):** Der Test „Backend nicht erreichbar“ verwendete zuerst einen umbenannten `Error` statt eines
  echten `ApiError` mit `NETWORK_ERROR`. Er war grün, prüfte aber einen Fall, den es so nicht gibt. Korrigiert.
- **`vue-tsc` rot:** `tests/global-setup.ts` nutzt `process`, `@types/node` ist nicht installiert. Statt einer weiteren
  Abhängigkeit eine einzeilige Deklaration.
- **npm-Fehler beim Installieren** von Vitest (siehe I-Log).
- **Vite-Warnung** zum Import von `./vite.config` ohne Endung → `./vite.config.ts`.

## Abweichungen von der Architektur
Fix R6 ändert die Reihenfolge im Kontoauswahlfeld nach dem Anlegen: jetzt wie `GET /accounts` (Anlagereihenfolge, E-Log),
vorher alphabetisch bis zum Neuladen.

## Testergebnis
- `npm test`: **68 passed** (9 Dateien), ca. 5 s. Abdeckung 90,6 % der Zeilen, 81,6 % der Zweige (vorher keine Tests).
- `npm run build` (inkl. `vue-tsc` über `src/` und `tests/`): grün.
