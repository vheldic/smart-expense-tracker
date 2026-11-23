# ADR-032: Zugriffsstrategie auf entschlüsselte Daten

**Status:** Akzeptiert (2026-11-15)

**Kontext:** Datensätze sind verschlüsselt gespeichert ([ADR-013](ADR-013-sqlite-mit-verschluesselung-im-anwendungscode.md), [ADR-027](ADR-027-verschluesseltes-speicherschema-und-duplikat-fingerabdruck.md)); Filter, Sortierung und Summen laufen auf entschlüsselten Daten ([ADR-031](ADR-031-backend-architektur-schichten-module-und-ports.md)).

**Entscheidung:** Bei jeder Abfrage werden alle Transaktionen entschlüsselt. Die Duplikatprüfung beim Import nutzt den unverschlüsselten Fingerabdruck und braucht keine Entschlüsselung. Wird die Abfrage zu langsam, ergänzt ein Cache um den Speicher-Port die Strategie, ohne Use Cases oder Domäne zu ändern.

**Begründung:** Einfach, ohne Zustand und ohne Cache-Fehler. Bei 1000 bis wenigen tausend Transaktionen sollte der Aufwand klein sein; der Benchmark zu NFR1 zeigt, ob das stimmt.

**Betrachtete Alternativen:** Beim ersten Zugriff laden und im Speicher halten (Cache muss bei Import und Korrektur nachgeführt werden; Klartext dauerhaft im Speicher).

**Konsequenzen:**
- Jeder Filterwechsel entschlüsselt alle Datensätze neu.
- Der Benchmark zu NFR1 entscheidet, ob ein Cache nötig ist.

---

[← Übersicht aller ADRs](README.md)
