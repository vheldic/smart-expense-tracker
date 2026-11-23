# ADR-026: Datenmodell – Konto, Transaktion, Kategorien

**Status:** Akzeptiert (2026-11-15)

**Kontext:** Das MVP importiert, kategorisiert, korrigiert und wertet Transaktionen mehrerer Konten aus ([ADR-005](ADR-005-mvp-umfang.md), [ADR-007](ADR-007-kategoriemodell-und-manuelle-korrektur.md), [ADR-008](ADR-008-importkonzept-im-mvp.md)).

**Entscheidung:**
- Das Modell besteht aus zwei Entitäten: **Account** (Konto: `id`, `name`, `createdAt`) und **Transaction** (`id`, `accountId`, `bookingDate`, `amountCents`, `counterparty`, `description`, `category`, `categorySource`, `importedAt`, `updatedAt`).
- Beträge werden als Ganzzahl in Cent mit Vorzeichen gespeichert (negativ = Ausgabe, positiv = Eingang); die Währung ist im MVP immer EUR.
- Kategorien haben stabile IDs (`GROCERIES`, `RESTAURANTS_CAFES`, `TRANSPORT`, `HOUSING_UTILITIES`, `INSURANCE`, `SHOPPING`, `ENTERTAINMENT_LEISURE`, `HEALTH_PHARMACY`, `SUBSCRIPTIONS_DIGITAL`, `CASH_FINANCIAL`, `INCOME`, `UNKNOWN`); die Anzeigenamen liefert das Backend.
- Invarianten: Jede Transaktion gehört zu einem existierenden Konto und hat genau eine Kategorie. `INCOME` wird nur automatisch bei positivem Betrag vergeben; eine manuelle Korrektur setzt immer eine der 10 Ausgabenkategorien. Kontonamen sind eindeutig (ohne Beachtung der Groß-/Kleinschreibung).

**Begründung:** Ein minimales Modell deckt alle MVP-Anforderungen ab. Ganzzahlen vermeiden Rundungsfehler bei Geldbeträgen.

**Betrachtete Alternativen:** Dezimal- oder Gleitkommazahlen für Beträge (Rundungsfehler, daher verworfen); eigene Import-Entität (ein Importverlauf ist nicht gefordert); Valutadatum, IBAN und Währung (nicht gefordert, im MVP nur EUR); Konto-Typ (relevant erst bei der Erkennung von Umbuchungen, [ADR-023](ADR-023-umbuchungen-und-rueckerstattungen-im-mvp-nicht-behandelt.md)).

**Konsequenzen:**
- Das Frontend formatiert Beträge und holt die Kategorienamen von der API.
- Die Vollständigkeit der Konten-/Transaktionsbeziehung prüft die Anwendung, nicht die Datenbank ([ADR-027](ADR-027-verschluesseltes-speicherschema-und-duplikat-fingerabdruck.md)).
- Die Details stehen in `architecture.md`.

---

[← Übersicht aller ADRs](README.md)
