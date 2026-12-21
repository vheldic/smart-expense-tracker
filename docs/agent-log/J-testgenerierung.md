# Agent J – AI-gestützte Testfallgenerierung und Integrationstests

**Ausgeführt von:** Claude (Opus 5.5), sequenziell in einer Sitzung mit I, K und L (kein eigener Sub-Agent)
**Datum:** 2026-12-21

## Auftrag (gekürzt)
Aus den Akzeptanzkriterien (US-01 bis US-05, NFR1–NFR4) und den ADRs Testfälle mit AI erzeugen, mit den vorhandenen
Tests abgleichen, **vor** dem Lauf eine Erwartung festlegen und danach jedes Ergebnis bewerten: echter Fehler im Code,
falsche Erwartung des Tests, überflüssig oder ohne Grundlage in den Anforderungen. Mindestens zwei neue Integrationstests.

## Vorgehen
1. Rückverfolgbarkeit: jedes Akzeptanzkriterium den vorhandenen Tests zugeordnet (Matrix in `testing.md` 4). Lücken:
   US-03 nur mit einer Kategorie geprüft; US-04 nur mit einem Filter; US-05 nur mit einer Überlappung; keine Prüfung über ein
   echtes Socket; kein Abgleich der handgeschriebenen Frontend-Typen mit dem Backend.
2. Vorschläge erzeugen, gegen vorhandene Tests abgleichen, Überflüssiges und Unbegründetes verwerfen.
3. Tests mit Erwartung aus den Anforderungen schreiben, laufen lassen, jedes Rot einzeln bewerten.
4. Die neuen Integrationstests **einzeln** gegen passende Mutanten laufen lassen: Erkennen sie die Fehler, für die sie
   gedacht sind, auch allein?

## Was gebaut wurde
| Datei | Inhalt | Akzeptanzkriterium |
|---|---|---|
| `tests/integration/test_list_summary_consistency.py` | 60 zufällige, reproduzierbare Filter/Sortierungen/Seitengrößen gegen ein Orakel im Test | US-04 (Liste = Summen, lückenlose Seiten) |
| `tests/integration/test_reimport_overlaps.py` | Auszug in überlappende Teile zerlegt, zufällige Reihenfolge; Grenzfall Duplikat über zwei Dateien | US-05 |
| `tests/integration/test_category_correction.py` | alle 10 Kategorien per API, nur die Kategorie ändert sich; Eingang → Ausgabenkategorie | US-03 |
| `tests/integration/test_real_server.py` | uvicorn auf freiem Port, httpx über TCP: Import, Host-Prüfung, 413 kommt beim Client an | US-01, ADR-024 |
| `tests/integration/test_contract.py` | `docs/openapi.json` = App; Frontend-Typen = Backend-Enums und -Fehlercodes | ADR-012 |
| `tests/domain/data/nfr3_holdout.csv`, `tests/domain/test_nfr3_holdout.py` | 85 unabhängig erstellte, gelabelte Buchungen | NFR3 |
| `tests/adapters/parsing/test_values.py` (Ergänzung) | 9 neue Randfälle zu Betrag und Datum | US-01, ADR-029 |
| `src/.../parsing/values.py` | Fix R1 (Binär-Rauschen berechneter Excel-Beträge) | US-01 |
| `frontend/src/api/types.ts` | Fix R4 (fehlende Fehlercodes) | ADR-012 |
| `backend/scripts/export_openapi.py` | Fix R5 (`--help` legte eine Datei an) | – |

## Bewertung der AI-generierten Testfälle

### Randfälle zu Betrag und Datum (`test_values.py`)
| | Anzahl |
|---|---|
| Vorschläge | 24 |
| schon durch vorhandene Tests abgedeckt (verworfen) | 13 – z. B. „1.234.567,89“ (wie „1.000.000,00“), „-0,01“, „12,345“, `True` |
| ohne Grundlage in den Anforderungen (verworfen) | 2 – „unplausible“ Daten wie 01.01.2999 ablehnen; „01.10.2026 00:00“ als Datum akzeptieren |
| trivial, ohne Mehrwert (verworfen) | 1 – Betrag „0“ |
| neu aufgenommen | 8 |
| davon grün beim ersten Lauf | 7 (Code war korrekt) |
| davon rot → **echter Fehler** | 1: Von Excel berechneter Betrag `0.30000000000000004` → ganzer Import abgelehnt (R1, behoben) |

### Unabhängiger NFR3-Datensatz
Der erste Datensatz stammt von derselben AI wie das Händlerverzeichnis (Phase-3-Reflexion). Der neue wurde erstellt,
**ohne** `merchants.json` oder den ersten Datensatz einzusehen (nur dessen Spaltenformat): typische Buchungen einer
Studentin in Österreich. Ergebnis **74/85 = 87,1 %** (ohne 4 mehrdeutige Zeilen 73/81 = 90,1 %) – NFR3 erfüllt, aber
5 Prozentpunkte unter den 92,2 % des eigenen Datensatzes. Fehlschläge: lokale Geschäfte (erwartbar), Studentenwohnheim
und Gemeindegebühren (für die Zielgruppe relevant), Habenzinsen als Erstattung statt Eingang, und 3 von 4 mehrdeutigen
Zeilen (Drogerie, Handyvertrag): Dort hat das Verzeichnis anders entschieden – die Anforderungen legen es nicht fest (R14).
**Das Verzeichnis wurde bewusst nicht an diesen Datensatz angepasst**, sonst würde er nichts mehr messen.

### Neue Integrationstests einzeln gegen Mutanten
| Test | Erkannte Mutanten allein | Nicht erkannt (und warum) |
|---|---|---|
| Liste/Summen-Konsistenz | 8/8 (M11–M18) | – |
| Re-Import überlappender Teile | 2/4 | M08 (nur ein Konto im Test), M10 (Testdaten ohne doppelte Leerzeichen) |
| Kategorie-Korrektur | 1/2 | M36: Der Test prüft nur, was erlaubt ist, nicht das Verbot von INCOME/UNKNOWN |
| Echter Server | 1/4 | M30 (Host-Sonderfälle nicht im Test), M31/M32 (der Test sieht nur „413“, nicht wo es entsteht) |
| Manipulierte Datenbank | 1/2 | M05 (Schlüsselprüfung beim Start, anderer Zweck) |

Lesart: Jeder neue Test ist stark für die Eigenschaft, die er prüft, und blind daneben. Typisch für die AI-Vorschläge war
der Fokus auf den Erfolgsfall (M36). Abgedeckt sind alle Mutanten erst durch das Zusammenspiel mit den vorhandenen Tests.

## Was nicht auf Anhieb funktionierte
- **Fehlannahme beim Re-Import-Grenzfall:** Der Test „zwei identische Buchungen eines Tages in zwei Dateien“ war zuerst als
  Fehlernachweis gedacht (die zweite Buchung wird übersprungen). Beim Ausformulieren zeigte sich: Datei b ist für die App nicht
  von einem erneuten Import von Datei a zu unterscheiden – das Überspringen ist richtig. Test umbenannt und als festgehaltene
  Grenze von ADR-021 dokumentiert, nicht als Fehler.
- **`export_openapi.py --help`** schrieb das OpenAPI-Dokument in eine Datei namens `--help` (Argument als Zielpfad).
  Datei entfernt, Optionen werden jetzt erkannt (R5).
- **Vertragstest zuerst rot – zu Recht:** Im Frontend-Typ `ErrorCode` fehlten `HOST_NOT_ALLOWED`, `NOT_FOUND`,
  `METHOD_NOT_ALLOWED`, die das Backend seit Phase 3 liefert (R4). Ergänzt.
- **Kopie für die Mutationsanalyse** enthielt die vom Vertragstest gelesenen Dateien nicht (siehe I-Log).

## Abweichungen von der Architektur
Keine. R1 ändert das Verhalten des Parsers nur für XLSX-Zahlen mit Rechenrauschen; echte dritte Nachkommastellen bleiben ein Fehler.

## Testergebnis
- +14 Integrationstests in 5 neuen Dateien (dazu aus Schritt I `test_tampered_database.py`, aus Schritt L `test_csrf.py`),
  +2 NFR3-Tests, +8 Wertetests; alle grün.
- Mutanten M01–M40 weiterhin erkannt; M43 (Fix R1) wird vom neuen Test erkannt.
