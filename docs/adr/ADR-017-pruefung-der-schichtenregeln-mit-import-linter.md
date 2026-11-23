# ADR-017: Prüfung der Schichtenregeln mit `import-linter`

**Status:** Akzeptiert (2026-11-15)

**Kontext:** Python erzwingt Schichtengrenzen nicht von selbst; ohne Prüfung bleibt die Abhängigkeitsregel aus [ADR-004](ADR-004-clean-architecture-als-architekturstil.md) ein Wunsch.

**Entscheidung:** Die Abhängigkeitsregel aus [ADR-004](ADR-004-clean-architecture-als-architekturstil.md) wird im Backend automatisch mit `import-linter` geprüft.

**Begründung:** Die Regel wird als Vertrag formuliert und bei jedem Test- oder CI-Lauf kontrolliert.

**Betrachtete Alternativen:** Nur Code-Reviews (unzuverlässig).

**Konsequenzen:**
- Die konkreten Verträge ergeben sich aus der Modulstruktur ([ADR-031](ADR-031-backend-architektur-schichten-module-und-ports.md)) und werden beim Aufsetzen des Projekts formuliert.
- Die Prüfung läuft bei jedem Test- oder CI-Lauf mit.

---

[← Übersicht aller ADRs](README.md)
