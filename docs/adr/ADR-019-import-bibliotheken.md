# ADR-019: Import-Bibliotheken

**Status:** Akzeptiert (2026-11-15)

**Kontext:** Der Import liest CSV- und XLSX-Dateien ([ADR-008](ADR-008-importkonzept-im-mvp.md)) und soll hinter einer Parser-Schnittstelle liegen ([ADR-004](ADR-004-clean-architecture-als-architekturstil.md)).

**Entscheidung:** Es werden die Standardbibliothek `csv`, `openpyxl` und `charset-normalizer` (Zeichenkodierung) verwendet. pandas gehört nicht zum Kern.

**Begründung:** Wenige Abhängigkeiten, passend zur Schichtentrennung.

**Betrachtete Alternativen:** `python-calamine` als schnellere Alternative für XLSX, falls NFR1 beim Import eng wird; pandas (große Abhängigkeit, für diese Datenmenge nicht nötig).

**Konsequenzen:**
- Die Bibliotheken sind hinter der Parser-Schnittstelle austauschbar.

---

[← Übersicht aller ADRs](README.md)
