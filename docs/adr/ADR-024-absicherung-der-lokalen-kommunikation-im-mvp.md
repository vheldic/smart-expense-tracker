# ADR-024: Absicherung der lokalen Kommunikation im MVP

**Status:** Akzeptiert (2026-11-15)

**Kontext:** Auch eine lokale Schnittstelle kann von anderen Programmen oder Webseiten im Browser angesprochen werden. NFR2 regelt die Übertragung „über das Netzwerk“.

**Entscheidung:** Das Backend bindet nur an `127.0.0.1`, prüft den `Host`-Header und erlaubt keine Cross-Origin-Zugriffe. Frontend und Backend liegen im selben Ursprung, weil das Backend das Frontend ausliefert ([ADR-016](ADR-016-betrieb-als-ein-lokaler-prozess.md)). Ein Sitzungstoken wird ergänzt, sobald es einen Entsperrvorgang gibt (US-09).

**Einordnung zu NFR2:** Die Kommunikation zwischen Frontend und Backend läuft auf dem Gerät und gilt nicht als Netzwerkübertragung im Sinne von NFR2. Für externe Verbindungen (US-11, US-12) gilt Verschlüsselung.

**Konsequenzen:**
- Ohne Entsperrvorgang bleibt die Schnittstelle im MVP ohne Authentifizierung; der Schutz beruht auf der Bindung an `127.0.0.1` und den genannten Prüfungen.

---

[← Übersicht aller ADRs](README.md)
