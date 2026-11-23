# ADR-027: Verschlüsseltes Speicherschema und Duplikat-Fingerabdruck

**Status:** Akzeptiert (2026-11-15)

**Kontext:** Daten werden datensatzweise im Anwendungscode verschlüsselt ([ADR-013](ADR-013-sqlite-mit-verschluesselung-im-anwendungscode.md), [ADR-014](ADR-014-verschluesselung-mit-cryptography.md)); die Duplikaterkennung soll Konto und Vorkommens-Nummer berücksichtigen ([ADR-021](ADR-021-duplikaterkennung-mit-konto-und-vorkommens-nummer.md)).

**Entscheidung:**
- SQLite-Tabellen: `meta` (`schema_version`, `key_check`), `accounts` und `transactions` (jeweils `id`, `nonce`, `ciphertext`; `transactions` zusätzlich `dedupe_key`, UNIQUE).
- Alle Felder außer der ID werden verschlüsselt, auch Kontonamen. Verfahren: AES-256-GCM mit zufälligem 12-Byte-Nonce pro Datensatz; Tabellenname und ID dienen als zusätzlich authentifizierte Daten, damit Datensätze nicht vertauscht werden können.
- Aus dem Hauptschlüssel ([ADR-018](ADR-018-schluesselquelle-im-mvp-umgebungsvariable-oder-konfiguration.md)) werden per HKDF zwei Teilschlüssel abgeleitet: einer für die Verschlüsselung, einer für den Duplikat-Fingerabdruck.
- `key_check` ist ein bekannter, mit dem Schlüssel verschlüsselter Text. Beim Start erkennt das Backend damit einen falschen Schlüssel und bricht mit klarer Meldung ab.
- `dedupe_key` ist ein HMAC-SHA-256 (hex) über `Konto-ID | Buchungsdatum (ISO) | Betrag in Cent | normalisierter Text | Vorkommens-Nr.`. Der normalisierte Text ist Empfänger und Beschreibung zusammengefügt, Unicode-normalisiert, in Kleinschreibung und mit zusammengefassten Leerzeichen. Die Vorkommens-Nr. zählt gleiche Kombinationen innerhalb einer Datei ab 1.

**Begründung:** Der Fingerabdruck erlaubt die Duplikatprüfung, ohne Inhalte im Klartext zu speichern. Einheitliche Verschlüsselung aller Felder kostet keinen Mehraufwand.

**Konsequenzen:**
- Dieselbe Datei erneut importiert ergibt dieselben Fingerabdrücke und damit keine Duplikate. Eine korrigierte Kategorie fließt nicht in den Fingerabdruck ein.
- Fremdschlüssel zwischen Transaktion und Konto kann die Datenbank wegen der Verschlüsselung nicht prüfen; das übernimmt die Anwendung.
- Annahme: Ein Auszug enthält die Buchungen eines Tages vollständig. Wird mitten am Tag geschnitten, kann die Vorkommens-Nr. verrutschen.
- Wie Daten für Filter und Gruppierung entschlüsselt werden, regelt [ADR-032](ADR-032-zugriffsstrategie-auf-entschluesselte-daten.md).

---

[← Übersicht aller ADRs](README.md)
