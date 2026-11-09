# MVP-Scope – Smart Expense Tracker

## Ziel des MVP
Das MVP deckt einen vollständigen, demonstrierbaren Anwendungsfall ab: Kontoauszüge mehrerer Konten importieren, automatisch kategorisieren lassen, falsche Kategorien korrigieren und die Ausgaben gefiltert und nach Kategorie summiert auswerten. Die Daten bleiben dabei verschlüsselt und lokal gespeichert.

## Demo-Szenario (End-to-End)
1. Eine Studentin importiert die CSV-Exporte ihres Girokontos und ihrer Kreditkarte und ordnet jede Datei einem Konto zu.
2. Alle Transaktionen werden automatisch kategorisiert; Eingänge werden als „Income“ markiert.
3. Sie korrigiert eine als „UNKNOWN“ markierte Transaktion manuell.
4. Sie filtert auf Oktober und sieht pro Kategorie, wie viel sie ausgegeben hat.
5. Sie schließt die App und importiert später einen neuen Auszug – die alten Daten sind noch vorhanden, Duplikate werden nicht doppelt angelegt.

## Im MVP enthalten (Must)

| ID | User Story | Anforderungen |
|---|---|---|
| US-01 | Transaktionen importieren (CSV/XLSX, Zuordnung zu Konto) | FR1 |
| US-02 | Automatische Kategorisierung (inkl. „Income“ und „UNKNOWN“) | FR3 |
| US-03 | Kategorie manuell korrigieren | FR3 |
| US-04 | Übersicht filtern und gruppieren (Kategorie, Zeitraum, Konto) | FR2, FR4 |
| US-05 | Daten bleiben lokal gespeichert (ohne Duplikate) | FR5 |

Nichtfunktionale Anforderungen im MVP: **NFR1** (Performance), **NFR2** (Verschlüsselung), **NFR3** (Kategorisierungsgenauigkeit ≥ 80 %), **NFR4** (Bedienbarkeit des Imports).

## Nicht im MVP – geplante Erweiterungen

### Should (nächste Ausbaustufe, falls Zeit bleibt)
- **US-06** Ausgabendiagramm
- **US-07** Warnung bei Mehrausgaben
- **US-08** Spartipps
- **US-09** App-Sperre (PIN/Biometrie)

### Could (spätere Versionen)
- **US-10** Abo-Check
- **US-11** Günstigster Spritpreis – abhängig von einer externen Spritpreis-API
- **US-12** Bankkonto verknüpfen – abhängig von Bank-APIs; der Zugriff auf Kontodaten ist in der EU (PSD2) regulierungspflichtig und daher nur über Anbieter mit Testumgebung realistisch

## Bewusst ausgeschlossen
- **Benutzerkonten/Registrierung:** nicht nötig, da die Daten lokal auf dem Gerät gespeichert werden (ggf. später für Geräte-Synchronisation)
- Cloud-Speicherung und Synchronisation zwischen Geräten
- Mehrere Nutzer bzw. geteilte Konten (z. B. WG)
- Budgetplanung und Sparziele
- Mehrere Währungen (MVP nur EUR)
- Export von Auswertungen

## Annahmen und offene Punkte
- Unterstütztes Importformat: CSV/XLSX-Export von mindestens einer konkreten Bank – welche Bank(en), wird im Team festgelegt.
- Für NFR3 wird ein eigener, anonymisierter Testdatensatz mit bekannten Kategorien erstellt.
- Plattform (z. B. Web-App) und Methode der Kategorisierung werden in Phase 2 (Architektur) entschieden.

## Risiken
| Risiko | Gegenmaßnahme |
|---|---|
| CSV-Formate unterscheiden sich je Bank | MVP auf ein Format beschränken, weitere später ergänzen |
| Kategorisierungsgenauigkeit unter 80 % | Manuelle Korrektur (US-03) als Fallback; Regeln/Modell iterativ verbessern |
| Aufwand der Verschlüsselung (NFR2) unterschätzt | Bewährte Standardbibliothek verwenden statt eigener Implementierung |