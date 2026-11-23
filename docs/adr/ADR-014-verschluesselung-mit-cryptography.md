# ADR-014: Verschlüsselung mit `cryptography`

**Status:** Akzeptiert (2026-11-15)

**Kontext:** [ADR-006](ADR-006-lokale-verschluesselte-datenhaltung-ohne-cloud-und-benutzerk.md) verlangt eine bewährte Standardbibliothek und keine Eigenimplementierung.

**Entscheidung:** Die Datensätze werden mit der Bibliothek `cryptography` verschlüsselt (AES-256-GCM, aus dem Hauptschlüssel abgeleitete Teilschlüssel). Argon2id entfällt im MVP, weil es keine Passphrase gibt ([ADR-018](ADR-018-schluesselquelle-im-mvp-umgebungsvariable-oder-konfiguration.md)).

**Begründung:** Bewährte Standardbibliothek statt Eigenimplementierung.

**Betrachtete Alternativen:** SQLCipher für die ganze Datei (siehe [ADR-013](ADR-013-sqlite-mit-verschluesselung-im-anwendungscode.md)); Argon2id zur Schlüsselableitung aus einer Passphrase (später mit US-09).

**Konsequenzen:**
- Die Herkunft des Hauptschlüssels regelt [ADR-018](ADR-018-schluesselquelle-im-mvp-umgebungsvariable-oder-konfiguration.md).
- Mit einer späteren Passphrase (US-09) kommt die Schlüsselableitung (z. B. Argon2id) hinzu.

---

[← Übersicht aller ADRs](README.md)
