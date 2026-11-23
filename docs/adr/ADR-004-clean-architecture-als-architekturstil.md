# ADR-004: Clean Architecture als Architekturstil

**Status:** Akzeptiert (2026-11-14)

**Kontext:** Die Anwendung soll langfristig erweiterbar sein (Diagramm, Warnungen, Abo-Check, externe APIs). Fachlogik soll von Technologien unabhängig bleiben.

**Entscheidung:** Das Projekt folgt der Clean Architecture mit der **Abhängigkeitsregel**: Abhängigkeiten zeigen nur nach innen. Fachlogik (Entitäten und Anwendungsfälle) hängt nicht von Oberfläche, Datenbank, Dateiformaten, Frameworks oder Bibliotheken ab; der Zugriff nach außen erfolgt über Schnittstellen, die von den Adaptern umgesetzt werden.

**Konsequenzen:**
- Fachlogik ist ohne Oberfläche und Datenbank testbar.
- Speicher, Importformate und Kategorisierungsmethode lassen sich austauschen.
- Der MVP erfordert etwas mehr Struktur als ein direkter Aufbau.
- Die Einhaltung der Regel wird im Backend automatisch geprüft ([ADR-017](ADR-017-pruefung-der-schichtenregeln-mit-import-linter.md)).
- Die konkrete Umsetzung im Backend regelt [ADR-031](ADR-031-backend-architektur-schichten-module-und-ports.md).

---

[← Übersicht aller ADRs](README.md)
