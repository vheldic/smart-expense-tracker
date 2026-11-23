# ADR-022: Manuelle Korrekturen werden nie überschrieben

**Status:** Akzeptiert (2026-11-15)

**Kontext:** Bei einem erneuten Import dürfen Korrekturen der Nutzer:innen ([ADR-007](ADR-007-kategoriemodell-und-manuelle-korrektur.md)) nicht verloren gehen.

**Entscheidung:** Jede Transaktion merkt sich die Herkunft ihrer Kategorie (automatisch, Regel oder manuell). Manuell gesetzte Kategorien werden bei einem erneuten Import nie von der automatischen Kategorisierung überschrieben.

**Konsequenzen:**
- Das Datenmodell muss die Herkunft der Kategorie enthalten.
- Die Bedeutung der Herkunftswerte regelt [ADR-030](ADR-030-keine-benutzerregeln-im-mvp-bedeutung-der-kategorie-herkunft.md).

---

[← Übersicht aller ADRs](README.md)
