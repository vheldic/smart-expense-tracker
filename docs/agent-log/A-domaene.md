# Agent A – Domäne

**Ausgeführt von:** Claude (Subagent „Agent A – Domäne“), parallel zu den Agents B–E
**Datum:** 2026-12-09

## Auftrag (gekürzt)
Stubs der Domäne füllen (`categorization.py`, `fingerprint.py`, `query.py`, `accounts.py`), ohne Signaturen zu ändern;
Classification-Adapter mit österreichischem Händlerverzeichnis (`merchants.json`, ≥ 80 Einträge, alle 10 Ausgabenkategorien)
und `JsonMerchantDirectory` (Port `MerchantDirectory`); Tests aus den Akzeptanzkriterien (US-02, US-04, NFR3) zuerst;
gelabelter NFR3-Datensatz (≥ 60 Zeilen) mit ehrlicher Messung ≥ 80 %; Prüfung mit pytest, `lint-imports`, `ruff`.

## Was gebaut wurde
| Datei | Inhalt |
|---|---|
| `domain/fingerprint.py` | `normalize_text` (Empfänger + Beschreibung, NFKC, casefold, Leerraum zusammengefasst), `canonical_fingerprint_input` (`id\|YYYY-MM-DD\|cent\|text\|nr`), `occurrence_numbers` (zählt gleiche (Datum, Betrag, normalisierter Text) ab 1) |
| `domain/categorization.py` | `categorize` mit Wortgrenzen-Matching, Umlaut-Faltung, „längstes Muster gewinnt“, Gehalts-Stichwörtern |
| `domain/query.py` | `apply_filter`, `sort_transactions`, `paginate`, `summarize_by_category` |
| `domain/accounts.py` | `validate_account_name` (trimmen, 1–60 Zeichen, keine Steuerzeichen; deutsche Meldungen), `account_name_key` (NFKC, trim, casefold) |
| `adapters/outbound/classification/merchants.json` | 301 Einträge, alle 10 Ausgabenkategorien, österreichischer Markt (ADR-020) |
| `adapters/outbound/classification/directory.py` | `JsonMerchantDirectory`: lädt per `importlib.resources`, prüft Struktur, Kategorien (nur Ausgabenkategorien) und doppelte Muster, hält das Ergebnis im Speicher; Fehler → `InvalidMerchantDirectory` |
| `adapters/outbound/classification/__init__.py` | exportiert `JsonMerchantDirectory` |
| `tests/domain/test_{accounts,fingerprint,query,categorization,nfr3_accuracy}.py` | Tests aus den Akzeptanzkriterien |
| `tests/domain/data/nfr3_labeled.csv` | 77 synthetische, gelabelte Buchungen im George-Stil |
| `tests/adapters/classification/test_directory.py` | Laden, Abdeckung, Caching, typische Texte, Validierung |

## Entscheidungen
**Kategorisierung (Reihenfolge der Regeln):**
1. Betrag > 0 **und** Gehalts-Stichwort (Gehalt, Lohn, Pension, Bezug, Familienbeihilfe, …) → `(INCOME, AUTO)`.
   Grund: Wer bei SPAR oder den Wiener Linien arbeitet, bekommt sein Gehalt von einem „Händler“ – das darf nicht Groceries/Transport werden.
2. Treffer im Händlerverzeichnis → `(Kategorie, RULE)` – **auch bei positivem Betrag**. Eine Erstattung/Retoure von BILLA oder Zalando
   ist kein Einkommen, sondern mindert die Ausgaben dieser Kategorie (passt zu 8.6 „Erstattung mindert die Summe“; Architektur 7.3
   „INCOME nur automatisch bei positivem Betrag“ bleibt erfüllt, weil INCOME weiterhin nur bei Betrag > 0 entsteht).
   Bekannte Einschränkung: Rückerstattungen werden laut ADR-023 im MVP nicht eigens erkannt; diese Regel ist nur die Grundeinstellung.
3. Kein Treffer, Betrag > 0 → `(INCOME, AUTO)`; sonst `(UNKNOWN, AUTO)`. Betrag 0 ohne Treffer → UNKNOWN.
4. Einträge mit Kategorie INCOME (falls je im Verzeichnis) werden bei Betrag ≤ 0 ignoriert (Docstring-Vertrag). Der Adapter lässt solche Einträge ohnehin nicht zu.

**Matching:**
- Muster und Text werden mit `normalize_text` normalisiert, für den Vergleich zusätzlich ä/ö/ü → ae/oe/ue (ß → ss macht casefold) und ohne Apostrophe.
  So trifft „ÖBB“ auch „OEBB-PERSONENVERKEHR“ und „mcdonalds“ auch „MCDONALD'S“. Der Fingerabdruck-Text bleibt davon unberührt.
- Wortgrenzen per Lookaround `(?<![^\W_])…(?![^\W_])` statt `\b`, damit auch Muster wie `disney+` oder `apple.com/bill` funktionieren.
  „spar“ trifft weder „sparkasse“ noch „interspar“ noch „sparbuch“.
- Erweiterung der Musterschreibweise: `*` am Anfang/Ende hebt die Wortgrenze auf dieser Seite auf (`*apotheke` trifft „Marienapotheke“,
  `kontoführung*` trifft „Kontoführungsentgelt“). Grund: deutsche Komposita. Der Vertrag (`MerchantEntry.pattern: str`) bleibt unverändert.
- Mehrere Treffer: längstes Muster gewinnt, dann früheste Fundstelle, dann Muster alphabetisch → unabhängig von der Reihenfolge im Verzeichnis.

**Zuordnungen im Händlerverzeichnis:**
- Handy/Internet (A1, Magenta, Drei, spusu, yesss, HoT) → **Housing & Utilities**: laufende Grundversorgung des Haushalts wie Strom und Gas;
  Subscriptions & Digital bleibt für Streaming, Software und Cloud-Dienste.
- dm, BIPA, Müller → **Shopping**: Drogerien verkaufen überwiegend Kosmetik und Haushaltswaren; Health & Pharmacy bleibt Apotheke, Arzt, Optiker.
- Bäckereien (Anker, Ströck, Felber, Der Mann) → Groceries; Fitnessstudios, Therme, Booking.com, Airbnb, Lotto → Entertainment & Leisure.
- Amazon → Shopping, Amazon Prime/Prime Video → Subscriptions (längeres Muster gewinnt); Uber → Transport, Uber Eats → Restaurants.
- Bewusst **nicht** aufgenommen, weil mehrdeutig: PayPal, „google“ allein (würde „Google Pay“ bei einer BILLA-Zahlung treffen), „Müller“ allein
  (häufiger Familienname), „Sparkasse“, „automat“ (würde „ÖBB Automat“ zu Cash machen), „depot“ (Wertpapierdepot).
- Liste aus eigenem Wissen über den österreichischen Markt zusammengestellt; keine Online-Quelle verwendet.

**Abfragen:**
- `apply_filter`: `None` = alle; eine **leere** Menge passt auf nichts (wörtliche Auslegung). Datumsgrenzen inklusive, umgekehrter Bereich → leer.
- `sort_transactions`: Gleichstand → `booking_date` absteigend, dann `str(id)` aufsteigend; Ergebnis unabhängig von der Eingangsreihenfolge.
- `paginate`: Offset hinter dem Ende → leere Seite mit korrektem `total`; `limit` außerhalb 1..500 oder `offset < 0` → `ValueError`.
- `summarize_by_category`: Gleichstand der Summen → Reihenfolge der Kategorien aus 7.2 (deterministisch).

**Konten:** Zusätzlich zur Länge werden Steuerzeichen (Unicode-Kategorie `Cc`, z. B. Zeilenumbruch) abgelehnt.
`account_name_key` normalisiert mit NFKC, damit z. B. zusammengesetzte und zerlegte Umlaute als gleich gelten.

## Was nicht auf Anhieb funktionierte und wie es behoben wurde
1. **Test-Hilfsfunktion über `conftest.py` importieren:** Ich hatte `make_tx` in `tests/domain/conftest.py` gelegt und in `test_query.py`
   mit `from conftest import make_tx` importiert. Vor dem ersten Lauf fiel auf, dass das mit `--import-mode=importlib` (pyproject) nicht
   zuverlässig funktioniert, weil das Testverzeichnis nicht auf `sys.path` liegt. Behoben: Hilfsfunktion direkt in `test_query.py`, `conftest.py` gelöscht.
2. **Ruff meldete 2 Funde** im ersten Lauf:
   `SIM103` in `query._matches` (Kette aus `if … return False` / `return True`) → als ein boolescher Ausdruck umgeschrieben;
   `UP017` in `test_query.py` (`timezone.utc`) → `datetime.UTC`.
3. **Händlerverzeichnis, erste Fassung zu gierig:** Beim Durchgehen typischer George-Texte zeigte sich, dass das Muster `google` eine
   BILLA-Zahlung „… GOOGLE PAY …“ wegen „längstes Muster gewinnt“ (6 > 5 Zeichen) zu Subscriptions gemacht hätte; `depot` hätte
   „Depot Gebühr“ zu Shopping gemacht. Beide entfernt, `google` durch `google play`, `google one`, `google storage`, `google cloud` ersetzt.
4. **Ein Adapter-Testfall hielt eine Fehlklassifikation fest** („UBER *EATS“ → Transport, weil `uber eats` wegen des `*` nicht trifft).
   Ein Test, der falsches Verhalten als richtig festschreibt, ist irreführend → Fall entfernt; die Lücke ist unten als offener Punkt vermerkt.
5. Die Domänen- und Adaptertests selbst waren nach der Implementierung beim ersten Lauf grün (102 bzw. 43); es gab keine roten Tests.
   Die NFR3-Quote lag beim ersten Lauf bei 90,9 % – die Fehlschläge waren genau die bewusst eingebauten.

## Abweichungen von der Architektur
- Keine Abweichung von Verträgen oder Signaturen.
- Ergänzungen innerhalb des Spielraums: `*`-Platzhalter in Mustern, Umlaut-Faltung nur fürs Matching, Gehalts-Stichwörter vor dem Verzeichnis,
  Verzeichnistreffer bei positivem Betrag → Händlerkategorie (siehe Entscheidungen). Zusätzliche Fehlerklasse `InvalidMerchantDirectory`
  (im Adapter, nicht im Vertrag) für ein kaputtes Verzeichnis – das ist ein Konfigurationsfehler beim Start, kein Nutzerfehler.

## Hinweise für andere Agents
- **Agent E (API):** Bei fehlendem Query-Parameter `categories` bitte `None` übergeben, nicht `frozenset()` – eine leere Menge liefert keine Treffer.
  `paginate` wirft `ValueError` bei ungültigem `limit`/`offset`; die Grenzen sollte schon das HTTP-Schema prüfen.
  `JsonMerchantDirectory()` einmal in `bootstrap` erzeugen; `entries()` lädt beim ersten Aufruf und cached.
- Gelabelter Datensatz liegt unter `backend/tests/domain/data/nfr3_labeled.csv` und kann für die Doku (Agent H) verwendet werden.

## Testergebnis
- `pytest tests/domain tests/adapters/classification`: **146 Tests, alle grün** (gesamte Suite zum Zeitpunkt des Laufs: 230 grün).
- `lint-imports`: 3 Verträge eingehalten. `ruff check` auf alle eigenen Pfade: keine Funde.
- **NFR3-Quote: 70/77 = 90,9 %** (Anforderung ≥ 80 %). Die 7 Fehlschläge sind ehrlich und erwartet:
  - 5 Händler nicht im Verzeichnis (Bäckerei Gruber, Gasthof Hirschen, Sushi Samurai, Buchhandlung Morawa, Haus des Meeres) → UNKNOWN,
  - „GOOGLE *YOUTUBEPREMIUM“: Wortgrenze verhindert Treffer von `youtube` in „youtubepremium“,
  - Überweisung an „Maria Hofer“ → Groceries, weil der Familienname dem Händler HOFER entspricht.

## Offene Punkte
- Zusammengeschriebene Händlertexte wie „YOUTUBEPREMIUM“ oder „UBER *EATS“ werden nicht erkannt; mögliche Erweiterung: zusätzliche Muster im Verzeichnis.
- Namensgleichheit Person/Händler (Hofer) lässt sich mit reinem Mustervergleich nicht auflösen; ein Hinweis „Kartenzahlung“ (POS) könnte später helfen.
