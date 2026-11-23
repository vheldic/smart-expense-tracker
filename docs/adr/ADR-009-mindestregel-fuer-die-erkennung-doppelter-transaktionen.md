# ADR-009: Mindestregel für die Erkennung doppelter Transaktionen

**Status:** Akzeptiert (Quelle: `requirements.md` US-05); ergänzt durch [ADR-021](ADR-021-duplikaterkennung-mit-konto-und-vorkommens-nummer.md)

**Kontext:** Beim erneuten Import eines überlappenden Auszugs dürfen Transaktionen nicht doppelt erscheinen.

**Entscheidung:** Bei einem erneuten Import werden neue Transaktionen ergänzt; bereits vorhandene Transaktionen mit gleichem Datum, gleichem Betrag und gleicher Beschreibung werden nicht doppelt angelegt.

**Konsequenzen:**
- Die Erkennung muss auch bei verschlüsselter Speicherung funktionieren; der technische Weg ist in [ADR-021](ADR-021-duplikaterkennung-mit-konto-und-vorkommens-nummer.md) festgelegt.
- Bekannte Schwäche der Mindestregel: Zwei tatsächlich getrennte, gleiche Buchungen am selben Tag (z. B. zwei gleiche Käufe) könnten als Duplikat gelten. Die Verfeinerung regelt [ADR-021](ADR-021-duplikaterkennung-mit-konto-und-vorkommens-nummer.md).

---

[← Übersicht aller ADRs](README.md)
