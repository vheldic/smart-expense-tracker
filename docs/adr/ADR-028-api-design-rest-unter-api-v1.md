# ADR-028: API-Design – REST unter `/api/v1`

**Status:** Akzeptiert (2026-11-15)

**Kontext:** [ADR-012](ADR-012-rest-json-mit-openapi-als-schnittstelle.md) legt REST/JSON mit OpenAPI als Schnittstelle fest; Endpunkte und Konventionen sind zu bestimmen.

**Entscheidung:**
- Basis `/api/v1`, JSON in UTF-8; Datum als `2026-10-14`, Zeitstempel in UTC, Beträge als `amountCents`. Ausnahme: `GET /health` liegt ohne Versionspräfix.
- Endpunkte: `GET /health`, `GET /categories`, `GET /import-formats`, `GET /accounts`, `POST /accounts`, `POST /imports`, `GET /transactions`, `PATCH /transactions/{id}`, `GET /summary/categories`.
- Fehler werden einheitlich als RFC-9457-Problem-Details geliefert, mit stabilem `code` für das Frontend und einer verständlichen deutschen Meldung in `detail` (NFR4).
- Die Transaktionsliste unterstützt Filter (`categories`, `accountIds`, `dateFrom`, `dateTo`), Sortierung und seitenweisen Abruf (`limit`, `offset`; Standard 100, höchstens 500) und liefert `total`.
- Die Summen pro Kategorie kommen aus einem eigenen Endpunkt, der dieselben Filter wie die Liste akzeptiert. `INCOME` wird nicht gezählt, `UNKNOWN` erscheint als eigene Zeile.
- Konten können im MVP nur angelegt und aufgelistet werden, nicht umbenannt oder gelöscht.
- Keine Authentifizierung; der Schutz beruht auf [ADR-024](ADR-024-absicherung-der-lokalen-kommunikation-im-mvp.md).

**Begründung:** Wenige, feste Ressourcen; Summen aus dem Backend stimmen immer mit der gefilterten Übersicht überein. Fehlermeldungen im Backend sind einfacher als Übersetzungstabellen im Frontend.

**Betrachtete Alternativen:** Fehlertexte im Frontend aus Codes erzeugen (Mehraufwand, Mehrsprachigkeit nicht gefordert); Summen im Frontend berechnen (Abweichungsrisiko, bei großen Datenmengen langsamer); Konten löschen (wegen der zugehörigen Transaktionen nicht trivial).

**Konsequenzen:**
- Mehrsprachigkeit der Fehlermeldungen wäre später ein größerer Umbau.
- Das OpenAPI-Dokument ist der Vertrag ([ADR-012](ADR-012-rest-json-mit-openapi-als-schnittstelle.md)); der Frontend-Client wird daraus generiert.
- Die vollständige Beschreibung der Endpunkte und Fehlercodes steht in `architecture.md`.

---

[← Übersicht aller ADRs](README.md)
