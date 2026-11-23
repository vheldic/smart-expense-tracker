# ADR-030: Keine Benutzerregeln im MVP, Bedeutung der Kategorie-Herkunft

**Status:** Akzeptiert (2026-11-15)

**Kontext:** [ADR-022](ADR-022-manuelle-korrekturen-werden-nie-ueberschrieben.md) führt die Herkunft der Kategorie ein (automatisch, Regel, manuell). Zu klären war, ob Korrekturen auch Regeln für künftige Imports erzeugen.

**Entscheidung:** Im MVP erzeugt eine Korrektur keine Regel; sie betrifft nur die einzelne Transaktion (US-03). Die Herkunftswerte bedeuten: `manual` = vom Nutzer gesetzt, `rule` = Treffer des Händlerverzeichnisses ([ADR-015](ADR-015-kategorisierung-mit-regeln-und-haendlerverzeichnis-lokal.md)), `auto` = übrige automatische Ergebnisse (z. B. Eingang erkannt oder `UNKNOWN`).

**Begründung:** US-03 verlangt nur die Korrektur einzelner Transaktionen; Regeln aus Korrekturen wären zusätzlicher Umfang.

**Betrachtete Alternativen:** Regeln aus Korrekturen („Händler X → Kategorie Y“); als spätere Erweiterung denkbar.

**Konsequenzen:**
- Wiederkehrende Händler müssen einzeln korrigiert werden.
- [ADR-022](ADR-022-manuelle-korrekturen-werden-nie-ueberschrieben.md) bleibt unverändert: Manuell gesetzte Kategorien werden nie überschrieben.

---

[← Übersicht aller ADRs](README.md)
