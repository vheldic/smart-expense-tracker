# ADR-007: Kategoriemodell und manuelle Korrektur

**Status:** Akzeptiert (Quelle: `requirements.md` FR3, US-02, US-03)

**Kontext:** Transaktionen sollen automatisch kategorisiert werden. Kontoauszüge enthalten auch Einnahmen, und nicht jede Transaktion lässt sich erkennen.

**Entscheidung:**
- Jede Transaktion hat genau eine Kategorie: eine der 10 Ausgabenkategorien (Groceries, Restaurants & Cafés, Transport, Housing & Utilities, Insurance, Shopping, Entertainment & Leisure, Health & Pharmacy, Subscriptions & Digital Services, Cash & Financial Services), `Income` oder `UNKNOWN`.
- Eingänge werden als `Income` markiert und nicht in Ausgabenauswertungen mitgezählt.
- Nicht erkannte Transaktionen erhalten `UNKNOWN`.
- Nutzer:innen können jeder Transaktion manuell eine der 10 Ausgabenkategorien zuweisen; die Änderung ist sofort sichtbar und bleibt nach einem Neustart erhalten.
- Zielgenauigkeit der automatischen Kategorisierung: mindestens 80 % auf einem eigenen, anonymisierten Testdatensatz (NFR3). Fallback bei Fehlern ist die manuelle Korrektur.

**Konsequenzen:**
- Auswertungen müssen `Income` ausschließen.
- Der Testdatensatz muss früh erstellt werden, da er die Wahl der Kategorisierungsmethode wesentlich beeinflusst.
- Die Methode der Kategorisierung regelt [ADR-015](ADR-015-kategorisierung-mit-regeln-und-haendlerverzeichnis-lokal.md).
- Das Verhalten manueller Korrekturen bei erneutem Import regelt [ADR-022](ADR-022-manuelle-korrekturen-werden-nie-ueberschrieben.md), den Umgang mit Umbuchungen und Rückerstattungen [ADR-023](ADR-023-umbuchungen-und-rueckerstattungen-im-mvp-nicht-behandelt.md).

---

[← Übersicht aller ADRs](README.md)
