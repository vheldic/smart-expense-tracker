# ADR-018: Schlüsselquelle im MVP – Umgebungsvariable oder Konfiguration, keine Passphrase

**Status:** Akzeptiert (2026-11-15)

**Kontext:** Die App-Sperre mit PIN oder Biometrie ist ein Should (US-09) und nicht Teil des MVP. Die Verschlüsselung benötigt dennoch einen Schlüssel.

**Entscheidung:** Der Schlüssel kommt in der Demo aus einer Umgebungsvariable oder der Konfiguration. Es gibt im MVP keine Passphrase und keinen Entsperrvorgang. Der Zugriff auf den Schlüssel liegt hinter einer Schnittstelle (`KeyProvider`).

**Begründung:** Geringster Aufwand für die Demo; die Schlüsselquelle lässt sich später austauschen.

**Betrachtete Alternativen:** Passphrase mit Argon2id (später mit US-09), Schlüsselbund des Betriebssystems (Setup-Risiko auf Demo-Rechnern), Schlüsseldatei neben den Daten (praktisch kein Schutz).

**Konsequenzen:**
- NFR2 ist formal erfüllt, der Schutz ist aber schwach, sobald der Schlüssel neben den Daten liegt. Das wird als bewusste Einschränkung der Demo dokumentiert, nicht als Sicherheitsmerkmal dargestellt.
- Die Umgebungsvariable ist der Konfigurationsdatei vorzuziehen; eine Konfigurationsdatei gehört nicht ins Repository und nicht in das Verzeichnis der Datenbank.
- Fehlt der Schlüssel beim Start, bricht das Backend mit einer klaren Meldung ab und erzeugt keinen neuen, da ein neuer Schlüssel vorhandene Daten unlesbar machen würde.
- Ein Hilfskommando erzeugt einen zufälligen 256-Bit-Schlüssel.
- Später können Schlüsselbund oder Passphrase mit Argon2id (US-09) die Schlüsselquelle ersetzen, ohne Speicher oder Fachlogik zu ändern.

---

[← Übersicht aller ADRs](README.md)
