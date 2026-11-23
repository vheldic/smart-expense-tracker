# ADR-001: Architekturentscheidungen als ADRs dokumentieren

**Status:** Ersetzt durch [ADR-033](ADR-033-adrs-als-einzeldateien-im-ordner-docs-adr.md) (2026-11-23); ursprünglich akzeptiert am 2026-11-14

**Kontext:** Entscheidungen entstehen in Gesprächen und Dokumenten und gehen sonst verloren. Das Team benötigt für die Projektdokumentation nachvollziehbare Begründungen.

**Entscheidung:** Alle Architekturentscheidungen werden als ADR in dieser einen Datei (`adr.md`) festgehalten, mit Kontext, Entscheidung, Alternativen und Konsequenzen. Der aktuelle Stand wird zusätzlich in `architecture.md` zusammengefasst; noch nicht getroffene Entscheidungen werden dort und am Ende dieser Datei als offen geführt.

**Konsequenzen:**
- Eine einzelne Datei ist für ein kleines Team übersichtlich. Bei vielen ADRs kann sie später in Einzeldateien aufgeteilt werden.
- `architecture.md` und `adr.md` müssen bei jeder neuen Entscheidung gemeinsam aktualisiert werden.

---

[← Übersicht aller ADRs](README.md)
