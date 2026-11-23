# ADR-006: Lokale, verschlüsselte Datenhaltung ohne Cloud und Benutzerkonten

**Status:** Akzeptiert (Quelle: `mvp.md`, `requirements.md` NFR2, FR5)

**Kontext:** Es handelt sich um sensible Finanzdaten. Das MVP verspricht, dass die Daten verschlüsselt und lokal bleiben.

**Entscheidung:**
- Transaktionsdaten werden ausschließlich lokal gespeichert und sind verschlüsselt (aktueller, sicherer Algorithmus).
- Keine Cloud-Speicherung, keine Synchronisation zwischen Geräten, keine Benutzerkonten oder Registrierung.
- Für die Verschlüsselung wird eine bewährte Standardbibliothek eingesetzt, keine Eigenimplementierung.
- Werden später Daten über ein Netzwerk übertragen, dann nur verschlüsselt.
- Gespeicherte Daten bleiben zwischen den Programmstarts erhalten und werden bei jedem Start zusammen mit neu importierten Daten geladen.

**Betrachtete Alternativen (aus `mvp.md`):** Benutzerkonten und Cloud nur für eine spätere Geräte-Synchronisation; für das MVP nicht nötig.

**Konsequenzen:**
- Eine Schlüsselverwaltung ist erforderlich. Die Schlüsselquelle im MVP regelt [ADR-018](ADR-018-schluesselquelle-im-mvp-umgebungsvariable-oder-konfiguration.md); ohne geheimen Nutzerbestandteil liegt der Schlüssel neben den Daten, der Schutz ist entsprechend schwach.
- Kein Zugriff von mehreren Geräten; Datenverlust bei Gerätewechsel ist möglich, da der Export im MVP ausgeschlossen ist.
- Die Verschlüsselung beeinflusst den Entwurf von Suche, Filterung und Duplikaterkennung (siehe [ADR-009](ADR-009-mindestregel-fuer-die-erkennung-doppelter-transaktionen.md)).
- Die Einordnung der Kommunikation zwischen lokalem Frontend und lokalem Backend unter NFR2 („Übertragung über das Netzwerk“) und ihre Absicherung regelt [ADR-024](ADR-024-absicherung-der-lokalen-kommunikation-im-mvp.md).

---

[← Übersicht aller ADRs](README.md)
