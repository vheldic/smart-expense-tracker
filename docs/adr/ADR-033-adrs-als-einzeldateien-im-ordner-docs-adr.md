# ADR-033: ADRs als Einzeldateien im Ordner `docs/adr/`

**Status:** Akzeptiert (2026-11-23), ersetzt [ADR-001](ADR-001-architekturentscheidungen-als-adrs-dokumentieren.md)

**Kontext:** [ADR-001](ADR-001-architekturentscheidungen-als-adrs-dokumentieren.md) sah eine einzelne Datei `adr.md` vor und nannte als Konsequenz, dass sie bei vielen ADRs aufgeteilt werden kann. Mit 32 ADRs war die Datei rund 670 Zeilen lang und schwer lesbar. Außerdem nennt die Aufgabenstellung für Phase 2 einen Ordner `docs/adr/`.

**Entscheidung:** Jeder ADR steht in einer eigenen Datei `docs/adr/ADR-xxx-titel.md`. Die Übersicht, die Regeln, die offenen Entscheidungen und die Vorlage stehen in `docs/adr/README.md`. Alle übrigen Festlegungen aus [ADR-001](ADR-001-architekturentscheidungen-als-adrs-dokumentieren.md) (Aufbau eines ADR, Zusammenfassung in `architecture.md`) gelten unverändert weiter.

**Begründung:** Einzelne Dateien sind leichter zu lesen, zu verlinken und im Review zu besprechen; Änderungen an einem ADR sind in der Git-Historie eindeutig zuzuordnen. Die Struktur entspricht der Aufgabenstellung.

**Betrachtete Alternativen:** Eine Datei beibehalten (übersichtlich in der Anfangsphase, bei 32 ADRs aber zu lang).

**Konsequenzen:**
- Neue ADRs werden als eigene Datei angelegt und in der Übersicht in `docs/adr/README.md` eingetragen.
- Verweise in anderen Dokumenten zeigen auf `docs/adr/` statt auf `adr.md`.

---

[← Übersicht aller ADRs](README.md)
