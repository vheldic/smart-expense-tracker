# Agent-Log – Phase 3

Hier protokolliert jeder AI-Agent-Lauf, was er gebaut hat, was nicht funktioniert hat und was korrigiert wurde.
Die Protokolle sind die Grundlage für `docs/ai-usage.md` (Phase 3) und machen jeden Schritt nachvollziehbar.

## Vorgehen
1. **Schritt 0 – Gerüst und Verträge** (Claude, sequenziell): Projektstruktur, `CLAUDE.md`, Entitäten, Ports,
   Stub-Signaturen, Schichtenregeln, Importformat-Mapping. Ziel: Mehrere Agents können parallel arbeiten,
   ohne sich in die Quere zu kommen.
2. **Welle 1 – parallel:** A Domäne · B Speicher · C Import · D Frontend
3. **Welle 2:** E Use Cases, HTTP-API, Verdrahtung
4. **Welle 3:** F unabhängiger Review (Refactoring, Sicherheit) · G Integration und Fehlerbehebung · H Doku

Jeder Agent-Lauf endet mit einem eigenen Commit (`[Agent X]` in der Nachricht) und einem Protokoll in diesem Ordner.
Die Agents arbeiten nach den Regeln in [`CLAUDE.md`](../../CLAUDE.md); Grundlage ist die Architektur aus Phase 2.

| Datei | Agent |
|---|---|
| `0-geruest.md` | Schritt 0 |
| `A-domaene.md` | Agent A |
| `B-speicher.md` | Agent B |
| `C-import.md` | Agent C |
| `D-frontend.md` | Agent D |
| `E-api.md` | Agent E |
| `F-review.md` | Agent F |
| `G-integration.md` | Agent G |
| – (kein eigenes Protokoll; Ergebnis: `README.md`, [`docs/implementation.md`](../implementation.md), [`docs/ai-usage.md`](../ai-usage.md#phase-3--ai-assisted-implementation)) | Agent H – Dokumentation |
