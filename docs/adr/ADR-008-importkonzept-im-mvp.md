# ADR-008: Importkonzept im MVP

**Status:** Akzeptiert (Quelle: `requirements.md` FR1, US-01, NFR4; `mvp.md` Risikotabelle)

**Kontext:** Bankexporte unterscheiden sich je Bank in Format, Spalten, Datums- und Zahlenformaten. Die Zielgruppe nutzt mehrere Konten und Karten.

**Entscheidung:**
- Eingabeformate sind CSV und XLSX.
- Das MVP unterstützt das Format **einer** konkreten Bank; weitere Formate werden später ergänzt. Die Bank wird im Team festgelegt.
- Benötigte Angaben pro Transaktion: Datum, Betrag, Empfänger/Beschreibung.
- Jede Importdatei wird einem Konto zugeordnet, damit Transaktionen mehrerer Konten gemeinsam angezeigt werden können.
- Bei falschem Format oder fehlenden Pflichtspalten erscheint eine verständliche Fehlermeldung, und es werden keine Daten übernommen.
- Der Import einer Datei ist in höchstens 3 Klicks möglich; 1000 Transaktionen werden in höchstens 10 Sekunden importiert, verarbeitet und angezeigt (NFR1, NFR4).
- Währung im MVP: EUR.

**Betrachtete Alternative:** Mehrere Bankformate bereits im MVP. Verworfen wegen des Aufwands; das Risiko unterschiedlicher Formate wird durch die Beschränkung auf ein Format begrenzt.

**Konsequenzen:**
- Das Importformat ist erweiterbar zu gestalten; neue Bankformate sollen ohne Änderung der Fachlogik ergänzbar sein ([ADR-004](ADR-004-clean-architecture-als-architekturstil.md)).
- Die Wahl der Bank bestimmt Beispieldateien, Testdaten und die Kategorisierungsregeln.
- Welche Bank konkret unterstützt wird, ist noch offen. Die Einschränkung auf österreichische Banken regelt [ADR-020](ADR-020-zielmarkt-oesterreich.md), die Import-Bibliotheken [ADR-019](ADR-019-import-bibliotheken.md).
- Die Validierung beim Import ist streng ([ADR-029](ADR-029-strenge-validierung-beim-import.md)).

---

[← Übersicht aller ADRs](README.md)
