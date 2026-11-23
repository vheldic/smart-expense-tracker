# ADR-029: Strenge Validierung beim Import

**Status:** Akzeptiert (2026-11-15)

**Kontext:** [ADR-008](ADR-008-importkonzept-im-mvp.md) verlangt, dass bei Formatfehlern nichts übernommen wird. Offen war, wie mit einzelnen ungültigen Zeilen umzugehen ist.

**Entscheidung:** Eine einzelne ungültige Zeile (fehlendes Datum, fehlender oder ungültiger Betrag, weder Empfänger noch Beschreibung) verwirft die gesamte Datei. Die Fehlermeldung nennt die betroffenen Zeilen und Felder. Ein erfolgreicher Import meldet die Zahl der empfangenen, importierten und als Duplikat übersprungenen Transaktionen sowie die Zahl der neuen Transaktionen ohne erkannte Kategorie.

**Begründung:** Der Datenbestand bleibt konsistent, und es entstehen keine stillen Lücken.

**Betrachtete Alternativen:** Fehlerhafte Zeilen überspringen und melden (stille Datenlücken, Auswertungen könnten unvollständig sein).

**Konsequenzen:**
- Nutzer:innen müssen eine fehlerhafte Datei korrigieren und erneut importieren.
- Dieselbe Datei erneut hochzuladen ergibt 0 importierte Transaktionen.

---

[← Übersicht aller ADRs](README.md)
