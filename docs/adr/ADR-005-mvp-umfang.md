# ADR-005: MVP-Umfang

**Status:** Akzeptiert (Quelle: `mvp.md`)

**Kontext:** Das MVP soll einen vollständigen, demonstrierbaren Anwendungsfall abdecken: Kontoauszüge mehrerer Konten importieren, automatisch kategorisieren, korrigieren und gefiltert nach Kategorie auswerten, bei lokaler verschlüsselter Speicherung.

**Entscheidung:**
- **Im MVP:** US-01 Import, US-02 Automatische Kategorisierung, US-03 Kategorie korrigieren, US-04 Filtern und Gruppieren, US-05 Lokale Speicherung ohne Duplikate (FR1 bis FR5); NFR1 bis NFR4.
- **Danach (Should):** US-06 Ausgabendiagramm, US-07 Warnung bei Mehrausgaben, US-08 Spartipps, US-09 App-Sperre.
- **Später (Could):** US-10 Abo-Check, US-11 Günstigster Spritpreis, US-12 Bankkonto verknüpfen.
- **Bewusst ausgeschlossen:** Benutzerkonten/Registrierung, Cloud-Speicherung und Geräte-Synchronisation, mehrere Nutzer bzw. geteilte Konten, Budgetplanung und Sparziele, mehrere Währungen (MVP nur EUR), Export von Auswertungen.

**Konsequenzen:**
- Die Architektur muss die Erweiterungen ermöglichen, ohne sie im MVP vorwegzunehmen.
- US-11 und US-12 benötigen Netzwerkzugriff und externe APIs; dann gilt der Netzwerkteil von NFR2 ([ADR-006](ADR-006-lokale-verschluesselte-datenhaltung-ohne-cloud-und-benutzerk.md)), und US-12 unterliegt zusätzlich regulatorischen Rahmenbedingungen (PSD2).
- Das Demo-Szenario aus `mvp.md` (Import von Girokonto und Kreditkarte, Kategorisierung, Korrektur, Filter auf Oktober, Neustart mit Re-Import) ist die Abnahmegrundlage.

---

[← Übersicht aller ADRs](README.md)
