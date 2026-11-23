# ADR-031: Backend-Architektur – Schichten, Module und Ports

**Status:** Akzeptiert (2026-11-15)

**Kontext:** [ADR-004](ADR-004-clean-architecture-als-architekturstil.md) legt Clean Architecture fest, [ADR-010](ADR-010-backend-mit-python-und-fastapi.md) bis [ADR-019](ADR-019-import-bibliotheken.md) die Technologien. Zu bestimmen sind Schichten, Module und die Schnittstellen zwischen Fachlogik und Außenwelt.

**Entscheidung:**
- Das Backend besteht aus vier Schichten: `domain`, `application`, `adapters` (mit `inbound/http` sowie `outbound` mit `persistence`, `crypto`, `parsing` und `classification`) und `bootstrap`. Abhängigkeiten zeigen nur nach innen.
- Die Adapter importieren sich nicht gegenseitig. Sie sprechen nur über die Ports der Anwendungsschicht; verdrahtet wird in `bootstrap`.
- Pydantic, FastAPI, SQLite, `cryptography` und die Import-Bibliotheken bleiben in den Adaptern. Die Domäne besteht aus reinem Python.
- Die Domäne enthält die Entitäten (Konto, Transaktion, Kategorie) und reine Fachregeln: Kategorisierung, Textnormalisierung für den Fingerabdruck, Filter, Sortierung, Seitenbildung und Summenbildung.
- Die Anwendungsschicht enthält je einen Use Case pro Anwendungsfall: Konto anlegen und auflisten, Transaktionen importieren, Transaktionen auflisten, Kategorie ändern, Summe pro Kategorie, Referenzdaten (Kategorien, Importformate).
- Vier Ports genügen: Speicher (Konten und Transaktionen), Dateiparser, Verschlüsselung samt Fingerabdruck und Händlerverzeichnis. Der Speicher-Port liefert alle Transaktionen; Filter und Summen wenden die Use Cases mit den Funktionen der Domäne an. Der Persistence-Adapter erhält die Verschlüsselung über den entsprechenden Port, nicht über einen Import des Crypto-Adapters.
- Der Import läuft in fünf Schritten: Konto laden und Datei einlesen (ein Fehler bricht ab, nichts wird gespeichert), Fingerabdrücke berechnen und vorhandene überspringen, neue Zeilen kategorisieren, alle neuen Transaktionen atomar speichern, Ergebnis zurückgeben ([ADR-008](ADR-008-importkonzept-im-mvp.md), [ADR-015](ADR-015-kategorisierung-mit-regeln-und-haendlerverzeichnis-lokal.md), [ADR-027](ADR-027-verschluesseltes-speicherschema-und-duplikat-fingerabdruck.md), [ADR-029](ADR-029-strenge-validierung-beim-import.md)).
- Das Frontend enthält keine Fachregeln; es zeigt an und sendet Eingaben.

**Begründung:** Die Abhängigkeitsregel bleibt prüfbar ([ADR-017](ADR-017-pruefung-der-schichtenregeln-mit-import-linter.md)), die Fachlogik ist ohne Datenbank und Oberfläche testbar, und Adapter lassen sich einzeln austauschen.

**Betrachtete Alternativen:**
- Filter und Summen in der Datenbank: Inhalte sind verschlüsselt, SQL-Filter auf den Feldern sind daher nicht möglich ([ADR-013](ADR-013-sqlite-mit-verschluesselung-im-anwendungscode.md)).
- Adapter greifen direkt aufeinander zu (z. B. Persistenz auf Verschlüsselung): verletzt die Abhängigkeitsregel und macht Adapter schwer austauschbar.

**Konsequenzen:**
- Die Verdrahtung der Adapter liegt zentral in `bootstrap`.
- Die konkreten Schichtenverträge für `import-linter` werden beim Aufsetzen des Projekts formuliert ([ADR-017](ADR-017-pruefung-der-schichtenregeln-mit-import-linter.md)).
- Hilfsschnittstellen wie Zeit oder ID-Erzeugung ergeben sich bei der Umsetzung.
- Die Darstellung mit Diagrammen steht in `architecture.md`.

---

[← Übersicht aller ADRs](README.md)
