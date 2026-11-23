# ADR-010: Backend mit Python und FastAPI

**Status:** Akzeptiert (2026-11-15)

**Kontext:** Import und Kategorisierung der Kontodaten sind die Kernaufgaben des MVP.

**Entscheidung:** Das Backend wird in Python mit FastAPI umgesetzt. Pydantic (Schemas) und Uvicorn (Server) gehören dazu.

**Begründung:** Python bietet für Import und Kategorisierung das stärkste Ökosystem. FastAPI erzeugt das OpenAPI-Dokument aus den Schemas ([ADR-012](ADR-012-rest-json-mit-openapi-als-schnittstelle.md)).

**Betrachtete Alternativen:** TypeScript mit Node, Kotlin, C# und Go. Sie bieten teils bessere Typisierung, haben aber ein schwächeres Ökosystem für die Kategorisierung oder verursachen mehr Setup-Aufwand.

**Konsequenzen:**
- Die Einhaltung der Schichten muss in Python aktiv geprüft werden ([ADR-017](ADR-017-pruefung-der-schichtenregeln-mit-import-linter.md)).
- FastAPI und Pydantic gehören in die Adapter-Schicht, nicht in die Domäne ([ADR-004](ADR-004-clean-architecture-als-architekturstil.md)).

---

[← Übersicht aller ADRs](README.md)
