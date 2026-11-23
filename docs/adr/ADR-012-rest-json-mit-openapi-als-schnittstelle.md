# ADR-012: REST/JSON mit OpenAPI als Schnittstelle

**Status:** Akzeptiert (2026-11-15)

**Kontext:** Frontend und Backend sind getrennte Teile ([ADR-003](ADR-003-architekturvariante-lokales-frontend-und-lokales-backend.md)) und benötigen eine definierte Schnittstelle.

**Entscheidung:** Frontend und Backend kommunizieren über REST/JSON. Das OpenAPI-Dokument ist der Vertrag, daraus wird der TypeScript-Client generiert.

**Begründung:** Es gibt wenige, feste Ressourcen (Konten, Transaktionen, Auswertungen). FastAPI liefert OpenAPI ohnehin mit.

**Betrachtete Alternativen:** GraphQL und gRPC (Zusatzaufwand ohne Nutzen), tRPC (nur bei durchgängigem TypeScript sinnvoll).

**Konsequenzen:**
- Abweichungen zwischen Frontend und Backend fallen beim Übersetzen auf.
- Das OpenAPI-Dokument wird im Repository versioniert.

---

[← Übersicht aller ADRs](README.md)
