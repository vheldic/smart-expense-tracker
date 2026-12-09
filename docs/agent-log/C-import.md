# Agent C – Import (Parsing-Adapter, Beispieldateien)

**Ausgeführt von:** Claude (Agent C), parallel zu den anderen Agents
**Datum:** 2026-12-09

## Auftrag (gekürzt)
„Implementiere `MappedFileParser` (Port `FileParser`) in `adapters/outbound/parsing/`: Formate aus `formats/*.json`,
Dateityp über Endung + Magic Bytes, CSV mit Kodierungs- und Trennzeichenerkennung, XLSX mit openpyxl, Zuordnung der
Spalten über Namen, strenge Validierung mit Sammlung **aller** Zeilenfehler (ADR-029), Beträge als int-Cent über `Decimal`.
Erzeuge synthetische George-Beispieldateien in `samples/` (Girokonto Okt./Nov. als UTF-16-CSV, Kreditkarte als XLSX,
fehlerhafte Datei, 1000-Zeilen-Benchmark) samt reproduzierbarem Generator. Tests, `lint-imports`, `ruff`, Protokoll.“

## Was gebaut wurde
| Datei | Inhalt |
|---|---|
| `backend/src/expense_tracker/adapters/outbound/parsing/format_spec.py` | `FormatSpec` + Laden aller `formats/*.json` über `importlib.resources`, Normalisierung von Spaltennamen |
| `…/parsing/values.py` | reine Funktionen: `parse_amount_cents`, `parse_date`, `cell_text` |
| `…/parsing/readers.py` | Dateityp-Erkennung, Kodierungserkennung, Trennzeichenwahl, CSV- und XLSX-Leser |
| `…/parsing/mapped_file_parser.py` | `MappedFileParser` (Port `FileParser`): Kopfzeile zuordnen, Zeilen prüfen, Fehler sammeln |
| `…/parsing/__init__.py` | exportiert `MappedFileParser`, `MAX_DATA_ROWS` |
| `samples/generate_samples.py` | Generator mit festem Seed, zitiert die Formatquelle |
| `samples/george-girokonto-2026-10.csv` | 60 Buchungen Oktober 2026 (Studentin, Wien), UTF-16LE mit BOM, `;` |
| `samples/george-girokonto-2026-11.csv` | 59 Buchungen November + 9 identische Buchungen vom 27.–31.10. (Überlappung) |
| `samples/george-kreditkarte-2026-10.xlsx` | 25 Kreditkartenbuchungen, echte Datums- und Zahlenzellen |
| `samples/fehlerhaft-george.csv` | 8 Datenzeilen, kaputt: Zeile 4 Betrag „12,3x“, Zeile 6 Datum „31.02.2026“, Zeile 8 ohne Text |
| `samples/benchmark-1000.csv` | 1000 Buchungen 2026 für NFR1 |
| `backend/tests/adapters/parsing/test_values.py`, `test_mapped_file_parser.py` | 94 Tests |

Inhalt der Girokonto-Dateien: Miete, Familienbeihilfe, Wien Energie, Magenta, UNIQA, Nebenjob-Gehalt, Spotify, Netflix,
2× Bankomat (ohne Partnername), 3× Mjam, Apotheke, dm, BIPA, Café, Restaurant, Wiener Linien, BILLA/SPAR/HOFER/LIDL/PENNY,
UNKNOWN-Fälle (Privatüberweisungen, Verein, „SQ *KAFFEEBOHNE“), eine Rückerstattung (MediaMarkt +49,99),
zwei identische SPAR-Buchungen am 08.10. (Duplikatlogik ADR-021). Personen, Vermieter, Arbeitgeber und IBANs sind
erfunden; IBANs haben gültige AT-Prüfziffern, aber die erfundene BLZ 19999.

## Entscheidungen
- **Unbekannte `format_id` → `ImportFailed("VALIDATION_ERROR", …)`** (422). `formatId` ist ein Request-Parameter, und
  8.8 definiert `VALIDATION_ERROR` als „ungültige Parameter“. Die `IMPORT_*`-Codes beschreiben Probleme mit dem
  Dateiinhalt und würden Nutzer:innen auf die falsche Fährte führen. Die Meldung nennt die verfügbaren Format-ids.
- **`format_id=None`:** Bei einem Format wird dieses verwendet. Bei mehreren werden die passenden Formate der Reihe nach
  probiert; genommen wird das erste, dessen Kopfzeile passt (sonst der Spaltenfehler des ersten Formats).
- **Dateityp:** `.xlsx` muss mit `PK\x03\x04` beginnen, sonst `IMPORT_FILE_UNREADABLE`. Eine `.csv`, die in Wahrheit ein ZIP ist
  (umbenannte Excel-Datei), wird als XLSX gelesen, denn der Inhalt zählt mehr als die Endung. Altes `.xls` (OLE-Signatur), PDF, Bilder
  und Archive → `IMPORT_UNSUPPORTED_FILE_TYPE`. Für `.xls` gibt es einen eigenen Hinweis, als CSV/XLSX zu exportieren.
- **Kodierung:** BOM (UTF-8/UTF-16LE/BE) → dann Encodings aus der JSON in deren Reihenfolge → dann `charset_normalizer`.
  UTF-16 ohne BOM wird nur genommen, wenn das Byte-Muster passt (jedes zweite Byte 0), denn ein UTF-16-Decode „gelingt“ bei
  fast jeder Datei gerader Länge. Jedes Ergebnis muss eine Plausibilitätsprüfung bestehen (kein NUL, < 1 % Steuerzeichen).
  So landen Binärdaten verlässlich bei `IMPORT_FILE_UNREADABLE` statt bei einem verwirrenden Spaltenfehler.
- **Trennzeichen:** Zuerst kommt der Kandidat von `csv.Sniffer` (eingeschränkt auf die erlaubten Zeichen), danach folgen die
  erlaubten in JSON-Reihenfolge. Genommen wird das erste Trennzeichen, mit dem die Kopfzeile alle Pflichtspalten ergibt.
- **Kopfzeile = erste nicht leere Zeile.** Spaltennamen werden ohne BOM, getrimmt, mit zusammengefasstem Leerraum und casefold verglichen.
  Fehlende Pflichtspalten werden mit dem ersten Alias als deutschem Namen gemeldet, z. B.
  „In der Datei fehlt die Pflichtspalte „Betrag“. Bitte beim Export in George diese Spalten auswählen. …“.
  Für `requireOneOf` heißt die Meldung „Partnername oder Buchungstext“.
- **Zeilennummer** = Datensatznummer in der Datei (Kopfzeile = 1, Leerzeilen zählen mit). Das entspricht der Zeile, die Excel
  beim Öffnen der Datei zeigt. Bei XLSX ist es die Excel-Zeilennummer (openpyxl füllt fehlende Zeilen im Read-only-Modus auf,
  geprüft).
- **Betrag:** Text mit regulärem Ausdruck, entweder ohne Tausendertrenner („1234,56“) oder korrekt gruppiert („1.234,56“).
  Erlaubt sind dazu optional `+`/`-`/`−` sowie normale, geschützte und schmale Leerzeichen. Danach folgt die Umrechnung `Decimal` → Cent.
  „12.34“ (Punkt als Dezimalzeichen) ist laut Konfiguration ein Fehler, nicht 1234 €. Mehr als zwei Nachkommastellen
  (ungleich 0) sind ein Fehler statt Rundung. XLSX-Zahlen laufen über `Decimal(str(value))`, damit 0,29 als 29 Cent ankommt
  und nicht als 28. NaN/∞/bool sind ungültig. Mehr als 20 Ziffern werden abgelehnt (siehe unten).
- **Datum:** XLSX-`datetime`/`date` direkt, Text über `dateFormats` aus der JSON. Eine reine Zahl in der Datumsspalte
  (Excel-Seriennummer ohne Datumsformat) gilt als ungültig, weil sie mehrdeutig ist.
- **Währung:** Ist die Spalte vorhanden und der Wert nicht leer, muss er EUR sein (Groß-/Kleinschreibung egal). Leere Werte werden
  akzeptiert. Als `field` im `RowError` steht der Spaltenname aus der Datei („Währung“), wie es der Vertrag für
  Nicht-Standardfelder vorsieht.
- **Fehler sammeln:** pro Zeile alle Felder prüfen (eine Zeile kann Datums- *und* Betragsfehler haben). `detail` zählt
  die betroffenen **Zeilen** und unterscheidet Singular und Plural („1 fehlerhafte Zeile“ / „3 fehlerhafte Zeilen“).
- **Sicherheit/Robustheit:** Zellwerte werden nur als Text behandelt. openpyxl läuft mit `data_only=True`, es werden also keine
  Formeln berechnet, sondern nur gespeicherte Werte gelesen. Steuerzeichen und Zeilenumbrüche in Texten werden zu Leerzeichen.
  Formelartiger Text wie `=cmd|…` bleibt unverändert Text (Test). Die Ausgabe-Escapes sind Sache von Frontend/Export.
  Fehlermeldungen zitieren Eingaben gekürzt auf 40 Zeichen. **Zeilenlimit `MAX_DATA_ROWS = 100 000`**: Ein Monatsauszug hat
  50–500 Buchungen, NFR1 verlangt 1000. 100 000 deckt mehrere Jahre ab und schützt vor Dateien, die unter dem Größenlimit liegen,
  aber extrem viele (fast leere) Zeilen haben. Überschreitung → `FILE_TOO_LARGE` (413), denn das ist inhaltlich „Datei über dem
  Limit“. Leerzeilen werden grob mitbegrenzt (2 × Limit). Die Bytegröße prüft die API.
- **Beispieldaten reproduzierbar:** fester Seed je Datei. Die XLSX wird nachträglich mit festen ZIP-Zeitstempeln und festem
  `dcterms:modified` neu gepackt, damit jeder Lauf byte-gleiche Dateien erzeugt (per md5 geprüft).

## Was nicht auf Anhieb funktionierte und wie es behoben wurde
1. **XLSX nicht byte-reproduzierbar.** Trotz festem Seed und `workbook.properties.modified = …` hatte die Datei bei jedem Lauf
   eine andere md5. Ursache laut `diff` der entpackten Dateien: openpyxl überschreibt `dcterms:modified` in
   `docProps/core.xml` beim Speichern mit „jetzt“, außerdem bekommen die ZIP-Einträge die aktuelle Uhrzeit. Lösung: Der Generator
   packt die Datei neu, mit festem `date_time` je Eintrag und per Regex gesetztem `dcterms:modified`. Danach sind zwei Läufe
   byte-gleich.
2. **Test zu XLSX-Zeilennummern schlug fehl** (erwartet 5/6, geliefert 4/5). Zuerst stand der Verdacht, openpyxl überspringe im
   Read-only-Modus leere Zeilen. Ein Experiment zeigte, dass openpyxl fehlende Zeilen korrekt auffüllt (`_cells_by_row`).
   Der Fehler lag in **meiner Testerwartung** (Zeilen falsch abgezählt). Der Test wurde korrigiert, der Code blieb unverändert.
3. **`ruff check`** meldete `TRY004` (ValueError bei Typprüfung `bool`) und 5× `UP012`. Die bool-Behandlung ist jetzt so
   umgebaut, dass `True` in den Textzweig fällt und dort als „kein gültiger Betrag“ abgelehnt wird. Die übrigen Funde hat `--fix` behoben.
4. **Generator, beim Durchlesen vor dem ersten Lauf bemerkt:** Die Bankomat- und Kaffee-Buchungstexte enthielten fest „07.10.“
   bzw. „08.10.“ und wären im November falsch gewesen. Jetzt wird der Monat eingesetzt.
5. **Selbstreview Betrag:** `Decimal` rechnet standardmäßig mit 28 Stellen. Bei sehr langen Eingaben hätte `amount * 100` runden
   und damit „mehr als zwei Nachkommastellen“ übersehen können. Behoben durch ein Limit von 20 Ziffern, darunter ist die
   Multiplikation exakt (Test `test_absurdly_long_amount_is_rejected`).
6. **Erste Fassung:** Die fehlerhafte Beispieldatei enthielt „-12,3x“. Für die Demo wurde exakt das Beispiel aus architecture.md 8.3
   („12,3x“) übernommen.

## Abweichungen von der Architektur / Hinweise an andere Agents
- **Keine Vertragsänderung.** `george-at.json` blieb unverändert.
- `ImportFailed` wird zusätzlich mit `VALIDATION_ERROR` (unbekannte formatId) verwendet. Der Docstring von `ImportFailed`
  nennt diesen Code nicht. **Agent E:** Die Fehlerabbildung muss `VALIDATION_ERROR` → 422 und `FILE_TOO_LARGE` → 413 auch für
  `ImportFailed` können, laut 8.8 ist das ohnehin so.
- `RowError.field` ist für Währungsfehler der Spaltenname („Währung“), sonst `date`/`amount`/`text`.
- Leistung: Der Parser ist synchron und CPU-gebunden (~16 ms für 1000 Zeilen, ~1,6 s für 100 000 Zeilen = 16 MB UTF-16).

## Testergebnis
- `pytest tests/adapters/parsing`: **94 Tests, alle grün** (0,3 s).
- Benchmark `benchmark-1000.csv` (UTF-16, 1000 Zeilen): Median **15,6 ms**, Maximum 28,7 ms über 20 Läufe (Testgrenze 1 s).
- `lint-imports`: 3 Verträge eingehalten (Parser importiert keinen anderen Adapter).
- `ruff check` auf `adapters/outbound/parsing`, `tests/adapters/parsing`, `samples/generate_samples.py`: keine Funde.

## Annahmen zum George-Format, die mit einem echten Export zu bestätigen sind
Quelle: https://github.com/firefly-iii/import-configurations/tree/main/at/erstebank (kein eigener Export verfügbar).
1. Genaue Spaltenüberschriften: „Buchungsdatum“, „Betrag“, „Partnername“, „Buchungstext“, „Währung“, „Partner IBAN“
   (mit oder ohne Bindestrich?). Bei Abweichungen reicht ein Alias in `george-at.json`.
2. CSV: UTF-16LE **mit** BOM, `;`, CRLF. Sind Felder immer in Anführungszeichen? (Der Parser kann beides.)
3. Betrag: Vorzeichen `-` vorne, Tausenderpunkt bei Beträgen ab 1000 €? Gibt es eine getrennte Soll/Haben-Spalte?
4. XLSX: Liegen die Daten auf dem ersten Tabellenblatt? Steht die Kopfzeile in Zeile 1 (oder gibt es Kopfzeilen mit
   Kontoinfo darüber)? Sind Datum und Betrag echte Datums- bzw. Zahlenzellen oder Text? (Der Parser kann beides.)
5. Kreditkarten-Export: Hat er dieselben Spaltennamen wie das Girokonto, oder z. B. „Umsatzdatum“ statt „Buchungsdatum“?
6. Kodierung von Sonderzeichen (ä, ö, ü, €) in Partnernamen sowie das Format des Buchungstexts bei Kartenzahlungen
   (in den Samples nur angenähert, z. B. „K1 08.10. 07:48 SPAR DANKT 5432 1040 WIEN“).
