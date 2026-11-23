# ADR-016: Betrieb als ein lokaler Prozess

**Status:** Akzeptiert (2026-11-15)

**Kontext:** Die Demo läuft lokal auf Team- und Präsentationsrechnern ([ADR-002](ADR-002-projektkontext-lokale-demo-kein-hosting-fokus-mvp.md)).

**Entscheidung:** In der Demo liefert das Backend das gebaute Frontend selbst aus; ein Befehl startet alles lokal. Docker ist optional.

**Begründung:** Geringstes Setup-Risiko auf dem Präsentationsrechner.

**Betrachtete Alternativen:** Zwei getrennte Prozesse auch in der Demo (mehr Startaufwand, nur für die Entwicklung mit Hot-Reload sinnvoll); Docker als Pflicht (zusätzliche Voraussetzung auf dem Demo-Rechner).

**Konsequenzen:**
- Das Frontend muss vor der Demo gebaut werden.
- Frontend und Backend liegen im selben Ursprung, was die Absicherung vereinfacht ([ADR-024](ADR-024-absicherung-der-lokalen-kommunikation-im-mvp.md)).

---

[← Übersicht aller ADRs](README.md)
