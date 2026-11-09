# Anforderungen – Smart Expense Tracker

## Funktionale Anforderungen (nach Priorität sortiert)

| ID | Anforderung |
|---|---|
| FR1 | Der Nutzer muss seine Kontotransaktionen als CSV oder XLSX importieren können. |
| FR2 | Der Nutzer muss seine Kontotransaktionen in Form einer interaktiven Übersicht mit Filter- und Gruppierungsmöglichkeiten dargestellt bekommen. |
| FR3 | Die Kategorie jeder Transaktion muss automatisch erkannt und in der Übersicht angezeigt oder mit UNKNOWN markiert werden, falls sie nicht erkannt werden kann. Kategorien: Groceries, Restaurants & Cafés, Transport, Housing & Utilities, Insurance, Shopping, Entertainment & Leisure, Health & Pharmacy, Subscriptions & Digital Services, Cash & Financial Services. |
| FR4 | Der Nutzer muss seine Transaktionen nach Kategorie filtern können. |
| FR5 | Transaktionsdaten müssen zwischen Imports lokal gespeichert und jedes Mal zusammen mit den neu importierten Daten geladen werden. |
| FR6 | Dem Nutzer muss ein Diagramm angezeigt werden, das die Höhe aller Ausgaben im benutzerdefinierten Zeitraum nach Kategorie vergleicht. |
| FR7 | Falls Tankstellenzahlungen erkannt werden, muss dem Nutzer eine Meldung mit dem günstigsten verfügbaren Kraftstoffpreis sowie den Tankstellen, die diesen Preis anbieten, angezeigt werden. |
| FR8 | Der Nutzer kann in der interaktiven Übersicht Tipps bekommen, bei welchen Ausgaben er in Zukunft sparen kann. |
| FR9 | Der Nutzer kann sein Bankkonto mit der App verknüpfen, sofern die Bank eine öffentliche API zum Abrufen von Transaktionen in maschinenlesbarer Form anbietet. Bank-Zugangsdaten werden nie in der App gespeichert; der Zugriff erfolgt ausschließlich über die offizielle Bank-API mit Freigabe durch den Nutzer. |
| FR10 | Der Nutzer kann in der interaktiven Übersicht Meldungen bekommen, falls er in letzter Zeit in einer bestimmten Kategorie (z. B. Kleidung) mehr ausgegeben hat als in der Vergangenheit. |
| FR11 | Der Nutzer kann gefragt werden, ob er jedes Abo nutzt, für das im vergangenen Monat ein Betrag abgebucht wurde; daraus wird das Sparpotenzial durch Kündigung nicht genutzter Abos berechnet und angezeigt. |

## Nichtfunktionale Anforderungen (nach Priorität sortiert)

| ID | Kategorie | Anforderung |
|---|---|---|
| NFR1 | Performance | Die App muss innerhalb von 10 Sekunden mindestens 1000 Transaktionen importieren, verarbeiten und in der Übersicht darstellen können. |
| NFR2 | Sicherheit | Alle Transaktionsdaten müssen lokal verschlüsselt gespeichert werden und dürfen nur verschlüsselt (aktueller, sicherer Algorithmus) über das Netzwerk übertragen werden. |
| NFR3 | Genauigkeit | Bei einem Testdatensatz mit bekannten Kategorien müssen mindestens 80 % der Transaktionen automatisch korrekt kategorisiert werden. |
| NFR4 | Bedienbarkeit | Der Import einer Datei muss in maximal 3 Klicks möglich sein; Fehler werden in verständlicher Sprache angezeigt. |

## User Stories

### MUST (MVP)

#### US-01: Transaktionen importieren
Als Nutzer:in möchte ich meine Kontoauszüge als CSV- oder XLSX-Datei importieren, damit ich meine Ausgaben nicht manuell eintippen muss.

**Akzeptanzkriterien:**
- Gegeben eine gültige CSV/XLSX-Datei, wenn ich sie importiere, dann erscheinen alle Transaktionen (Datum, Betrag, Empfänger/Beschreibung) in der Übersicht.
- Gegeben eine Datei mit falschem Format oder fehlenden Pflichtspalten, wenn ich sie importiere, dann erhalte ich eine verständliche Fehlermeldung und es werden keine Daten übernommen.
- 1000 Transaktionen werden in weniger als 10 s importiert und angezeigt (NFR1).
- Beim Import wird die Datei einem Konto zugeordnet (z. B. „Girokonto Erste Bank“), sodass Transaktionen mehrerer Konten gemeinsam angezeigt werden können.

#### US-02: Automatische Kategorisierung
Als Nutzer:in möchte ich, dass jede Transaktion automatisch einer Kategorie zugeordnet wird, damit ich nicht alles selbst sortieren muss.

**Akzeptanzkriterien:**
- Jede importierte Transaktion hat genau eine der 10 Ausgabenkategorien, „Income“ oder „UNKNOWN“.
- Bei einem Testdatensatz mit bekannten Kategorien werden mindestens 80 % korrekt zugeordnet (NFR3).
- Eingänge (z. B. Gehalt) werden als „Income“ markiert und nicht in Ausgabenauswertungen mitgezählt.

#### US-03: Kategorie manuell korrigieren
Als Nutzer:in möchte ich die Kategorie einer Transaktion ändern können, damit falsch erkannte oder „UNKNOWN“-Transaktionen korrekt zugeordnet sind.

**Akzeptanzkriterien:**
- Ich kann jeder Transaktion eine der 10 Kategorien zuweisen.
- Die Änderung ist sofort in Übersicht und Diagramm sichtbar.
- Die Änderung bleibt nach einem Neustart erhalten.

#### US-04: Übersicht filtern und gruppieren
Als Nutzer:in möchte ich meine Transaktionen nach Kategorie und Zeitraum filtern und gruppieren, damit ich schnell sehe, wofür ich Geld ausgebe.

**Akzeptanzkriterien:**
- Filter nach einer oder mehreren Kategorien zeigt nur passende Transaktionen.
- Filter nach einem Zeitraum (von–bis) zeigt nur Transaktionen in diesem Zeitraum.
- Filter nach Konto zeigt nur Transaktionen des gewählten Kontos.
- Gruppierung nach Kategorie zeigt pro Kategorie die Summe der Ausgaben.

#### US-05: Daten bleiben gespeichert
Als Nutzer:in möchte ich, dass meine Transaktionen lokal gespeichert bleiben, damit ich beim nächsten Öffnen und bei neuen Importen meine ganze Historie sehe.

**Akzeptanzkriterien:**
- Nach einem Neustart der App sind alle bisher importierten Transaktionen vorhanden.
- Bei einem erneuten Import werden neue Transaktionen ergänzt; bereits vorhandene (gleiches Datum, Betrag und Beschreibung) werden nicht doppelt angelegt.
- Die gespeicherten Daten sind verschlüsselt (NFR2).

### SHOULD

#### US-06: Ausgabendiagramm
Als Nutzer:in möchte ich ein Diagramm sehen, das meine Ausgaben pro Kategorie in einem gewählten Zeitraum vergleicht, damit ich meine größten Ausgabenposten erkenne.

**Akzeptanzkriterien:**
- Das Diagramm zeigt pro Kategorie die Summe im gewählten Zeitraum.
- Die Summen stimmen mit der gefilterten Übersicht überein.

#### US-07: Warnung bei Mehrausgaben
Als Nutzer:in möchte ich benachrichtigt werden, wenn ich in einer Kategorie deutlich mehr ausgebe als üblich, damit ich rechtzeitig gegensteuern kann.

**Akzeptanzkriterien:**
- Wenn die Ausgaben einer Kategorie im aktuellen Monat mindestens 20 % über dem Durchschnitt der letzten 3 Monate liegen, wird ein Hinweis angezeigt.

#### US-08: Spartipps
Als Studierende:r möchte ich konkrete Spartipps zu meinen Ausgaben bekommen, damit ich mit meinem Budget besser auskomme.

**Akzeptanzkriterien:**
- Für die 3 Kategorien mit den höchsten Ausgaben wird je mindestens ein Tipp angezeigt.

#### US-09: App-Sperre
Als Nutzer:in möchte ich die App mit PIN oder Biometrie (Fingerabdruck/Face ID) sperren, damit niemand mit Zugriff auf mein Gerät meine Finanzdaten sehen kann.

**Akzeptanzkriterien:**
- Beim Öffnen der App wird PIN oder Biometrie abgefragt, wenn die Sperre aktiviert ist.
- Ohne erfolgreiche Entsperrung sind keine Transaktionsdaten sichtbar.

### COULD (nach MVP)

#### US-10: Abo-Check
Als Nutzer:in möchte ich meine wiederkehrenden Abos sehen und angeben, ob ich sie nutze, damit ich weiß, wie viel ich durch Kündigen sparen könnte.

**Akzeptanzkriterien:**
- Regelmäßige monatliche Abbuchungen der Kategorie „Subscriptions“ werden als Abo gelistet.
- Für als „nicht genutzt“ markierte Abos wird das monatliche und jährliche Sparpotenzial angezeigt.

#### US-11: Günstigster Spritpreis
Als Autofahrer:in möchte ich bei erkannten Tankstellenzahlungen den aktuell günstigsten Spritpreis und passende Tankstellen sehen, damit ich beim nächsten Tanken spare.

**Akzeptanzkriterien:**
- Bei Transaktionen von Tankstellen wird ein Hinweis mit günstigstem Preis und Tankstellen angezeigt (Datenquelle: externe Spritpreis-API).

#### US-12: Bankkonto verknüpfen
Als Nutzer:in möchte ich mein Bankkonto direkt verbinden, damit Transaktionen ohne manuellen Export geladen werden.

**Akzeptanzkriterien:**
- Nur für Banken mit öffentlicher API; Transaktionen werden automatisch geladen und wie beim Import verarbeitet.
- Bank-Zugangsdaten werden nie in der App gespeichert, nur ein zeitlich begrenzter Zugriffstoken, der sicher im Gerät abgelegt wird.

## Zuordnung Anforderungen ↔ User Stories

| User Story | Priorität | Funktionale Anforderungen |
|---|---|---|
| US-01 | Must | FR1 |
| US-02 | Must | FR3 |
| US-03 | Must | FR3 (Ergänzung) |
| US-04 | Must | FR2, FR4 |
| US-05 | Must | FR5 |
| US-06 | Should | FR6 |
| US-07 | Should | FR10 |
| US-08 | Should | FR8 |
| US-09 | Should | NFR2 (Ergänzung) |
| US-10 | Could | FR11 |
| US-11 | Could | FR7 |
| US-12 | Could | FR9 |

## Prüfung der Anforderungen auf Widersprüche, Lücken und Unklarheiten

Die Anforderungen wurden mit AI-Unterstützung auf Widersprüche, Lücken und nicht messbare Formulierungen geprüft. Die Ergebnisse wurden im Team bewertet und wie folgt umgesetzt:

1. **FR3 – unvollständige Formulierung**
   Problem: Satz unvollständig („Die Kategorie jeder muss …“).
   Lösung: Korrigiert zu „Die Kategorie jeder Transaktion …“.

2. **FR3 – Lücke bei „UNKNOWN“**
   Problem: Nicht erkannte Transaktionen werden als UNKNOWN markiert, es gibt aber keine Möglichkeit, das aufzulösen.
   Lösung: Neue User Story US-03 (Kategorie manuell korrigieren).

3. **FR2 / FR4 – Überschneidung**
   Problem: FR2 enthält bereits Filtern, FR4 beschreibt Filtern nach Kategorie erneut.
   Lösung: In US-04 zusammengefasst.

4. **FR5 – Duplikate bei erneutem Import**
   Problem: Unklar, was passiert, wenn dieselben Transaktionen nochmal importiert werden.
   Lösung: Akzeptanzkriterium in US-05: gleiche Transaktionen (Datum, Betrag, Beschreibung) werden nicht doppelt angelegt.

5. **FR8 / FR10 – nicht messbar**
   Problem: Formulierungen wie „in letzter Zeit“ und „mehr als in der Vergangenheit“ sind nicht testbar.
   Lösung: Konkreter Schwellwert in US-07 (≥ 20 % über dem Durchschnitt der letzten 3 Monate) und in US-08 (Tipps für die 3 Kategorien mit den höchsten Ausgaben).

6. **NFR2 – Sicherheitslücke**
   Problem: Nur die Übertragung über das Netzwerk war geregelt, nicht die lokal gespeicherten Daten.
   Lösung: NFR2 um lokale Verschlüsselung erweitert, zusätzlich US-09 (App-Sperre) und Ergänzung bei FR9/US-12, dass Bank-Zugangsdaten nie gespeichert werden.

7. **Problemstellung vs. Anforderungen – mehrere Konten**
   Problem: Die Problemstellung lautet „Übersicht über alle Karten und Konten gleichzeitig“, aber keine Anforderung erwähnte mehrere Konten.
   Lösung: Umgesetzt in US-01 (Zuordnung jeder Importdatei zu einem Konto) und US-04 (Filter nach Konto).

8. **Kategorien – Einnahmen fehlen**
   Problem: Kontoauszüge enthalten auch Einnahmen (Gehalt, Überweisungen), die Kategorien decken aber nur Ausgaben ab.
   Lösung: Umgesetzt in US-02: Eingänge werden als „Income“ markiert und nicht in Ausgabenauswertungen mitgezählt.

9. **Plattform unklar**
   Problem: Die Zielgruppe nutzt das Smartphone, der Import von CSV/XLSX-Dateien ist am Laptop aber deutlich einfacher.
   Lösung: Offen – Plattform (z. B. Web-App, die auch am Smartphone nutzbar ist) wird in Phase 2 (Architektur) festgelegt.