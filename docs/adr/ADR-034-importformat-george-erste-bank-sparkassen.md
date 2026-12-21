# ADR-034: Importformat George (Erste Bank und Sparkassen)

**Status:** Akzeptiert (2026-12-09)

**Kontext:** [ADR-008](ADR-008-importkonzept-im-mvp.md) und [ADR-020](ADR-020-zielmarkt-oesterreich.md) legen fest, dass das MVP das Exportformat **einer** österreichischen Bank unterstützt. Welche Bank, war bis zum Beginn der Implementierung offen (architecture.md, Abschnitt 12). Ohne konkretes Format lassen sich weder Parser noch Testdaten noch Kategorisierungsregeln bauen.

**Entscheidung:** Das MVP unterstützt den Export aus **George**, dem Online-Banking von Erste Bank und Sparkassen, als CSV und XLSX. Das Format ist als Konfiguration beschrieben (`backend/src/expense_tracker/adapters/outbound/parsing/formats/george-at.json`), nicht im Code. Spalten werden über ihren Namen zugeordnet, nicht über ihre Position, weil Spalten und Reihenfolge im George-Exportdialog frei wählbar sind. Pflichtspalten: Buchungsdatum, Betrag sowie Partnername oder Buchungstext.

**Begründung:** Erste Bank und Sparkassen sind in Österreich weit verbreitet, auch bei Studierenden. George exportiert sowohl CSV als auch XLSX und deckt damit beide geforderten Dateitypen ab. Das Format ist öffentlich nachvollziehbar dokumentiert: in der Importkonfiguration der Open-Source-Software Firefly III (https://github.com/firefly-iii/import-configurations/tree/main/at/erstebank). Daraus: Trennzeichen `;`, Datum `TT.MM.JJJJ`, Dezimalkomma, CSV in UTF-16LE.

**Betrachtete Alternativen:**
- Raiffeisen („Mein ELBA“): CSV ohne Kopfzeile und mit zusammengefasstem Buchungstext; schwerer robust zu lesen.
- easybank/BAWAG: ebenfalls CSV ohne Kopfzeile; geringere Verbreitung in der Zielgruppe.
- Ein generisches, frei konfigurierbares Spaltenmapping im MVP: zu großer Umfang ([ADR-005](ADR-005-mvp-umfang.md)); durch das JSON-Mapping aber später ohne Änderung der Fachlogik ergänzbar.

**Konsequenzen:**
- Die genauen Spaltenüberschriften stammen aus der Firefly-III-Konfiguration und nicht aus einem eigenen Export. Sie sind mit einem echten, anonymisierten George-Export zu bestätigen (offener Punkt für Phase 4). Abweichungen lassen sich über Aliase im JSON-Mapping beheben.
- Testdaten sind synthetisch (`samples/`, Generator mit festem Seed) im echten George-Format; echte Kontodaten fremder Personen werden aus Datenschutzgründen nicht verwendet.
- Weitere Bankformate entstehen als zusätzliche Datei unter `formats/`.

---

[← Übersicht aller ADRs](README.md)
