# ADR-013: SQLite mit Verschlüsselung im Anwendungscode

**Status:** Akzeptiert (2026-11-15)

**Kontext:** Die Daten sind lokal und verschlüsselt zu speichern ([ADR-006](ADR-006-lokale-verschluesselte-datenhaltung-ohne-cloud-und-benutzerk.md)).

**Entscheidung:** Die Daten liegen in SQLite. Verschlüsselt werden die einzelnen Datensätze im Anwendungscode, nicht die gesamte Datenbankdatei.

**Begründung:** Keine zusätzlichen nativen Abhängigkeiten und damit zuverlässiges Setup auf den Demo-Rechnern. Die erwartete Datenmenge (wenige tausend bis zehntausende Transaktionen) lässt sich im Speicher auswerten.

**Betrachtete Alternativen:** SQLite mit SQLCipher (Setup-Risiko durch native Builds, später möglich), DuckDB, PostgreSQL (überdimensioniert).

**Konsequenzen:**
- Filter und Gruppierung laufen auf entschlüsselten Daten im Speicher, nicht in SQL.
- Der Speicherzugriff liegt hinter einer Schnittstelle ([ADR-004](ADR-004-clean-architecture-als-architekturstil.md)); ein Wechsel auf SQLCipher bleibt möglich.
- Die Duplikaterkennung ([ADR-009](ADR-009-mindestregel-fuer-die-erkennung-doppelter-transaktionen.md), [ADR-021](ADR-021-duplikaterkennung-mit-konto-und-vorkommens-nummer.md)) muss mit verschlüsselten Daten funktionieren.

---

[← Übersicht aller ADRs](README.md)
