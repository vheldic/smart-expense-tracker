# ADR-020: Zielmarkt Österreich

**Status:** Akzeptiert (2026-11-15)

**Kontext:** Bankexporte unterscheiden sich je Land und Bank ([ADR-008](ADR-008-importkonzept-im-mvp.md)).

**Entscheidung:** Das MVP richtet sich an österreichische Banken, EUR und deutschsprachige Exporte. Es wird weiterhin das Format einer konkreten Bank umgesetzt ([ADR-008](ADR-008-importkonzept-im-mvp.md)), nicht mehrerer.

**Konsequenzen:**
- Das Händlerverzeichnis und der Testdatensatz (NFR3) enthalten österreichische Händler.
- Formate (Trennzeichen, Dezimalkomma, Datumsformat, Zeichenkodierung) sind an echten Exportdateien zu prüfen.
- Welche Bank konkret unterstützt wird und ob Girokonto- und Kreditkartenexport dasselbe Schema nutzen, ist noch offen.

---

[← Übersicht aller ADRs](README.md)
