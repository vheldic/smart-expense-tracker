# ADR-021: Duplikaterkennung mit Konto und Vorkommens-Nummer

**Status:** Akzeptiert (2026-11-15); konkretisiert durch [ADR-027](ADR-027-verschluesseltes-speicherschema-und-duplikat-fingerabdruck.md)

**Kontext:** Die Mindestregel aus [ADR-009](ADR-009-mindestregel-fuer-die-erkennung-doppelter-transaktionen.md) (gleiches Datum, gleicher Betrag, gleiche Beschreibung) erkennt zwei tatsächlich getrennte, gleiche Buchungen am selben Tag fälschlich als Duplikat.

**Entscheidung:** Der Duplikat-Vergleich berücksichtigt zusätzlich Konto und Vorkommens-Nummer innerhalb der Datei. Die Prüfsumme wird mit einem aus dem Hauptschlüssel abgeleiteten Schlüssel gebildet, damit sie ohne Preisgabe der Inhalte gespeichert werden kann.

**Konsequenzen:**
- Ein erneuter Import derselben Datei erzeugt dieselben Prüfsummen und damit keine Duplikate.
- Verfeinert [ADR-009](ADR-009-mindestregel-fuer-die-erkennung-doppelter-transaktionen.md).

---

[← Übersicht aller ADRs](README.md)
