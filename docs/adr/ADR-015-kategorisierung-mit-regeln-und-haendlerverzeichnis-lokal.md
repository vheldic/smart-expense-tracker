# ADR-015: Kategorisierung mit Regeln und Händlerverzeichnis, lokal

**Status:** Akzeptiert (2026-11-15)

**Kontext:** Mindestens 80 % der Transaktionen eines Testdatensatzes sollen korrekt kategorisiert werden (NFR3); Finanzdaten sollen das Gerät nicht verlassen.

**Entscheidung:** Die automatische Kategorisierung nutzt Regeln und ein Händlerverzeichnis und läuft ausschließlich lokal. Ein Klassifikator mit scikit-learn wird nur eingeführt, wenn die Regeln die 80 % nicht erreichen.

**Begründung:** Regeln sind nachvollziehbar, schnell und lokal ausführbar.

**Betrachtete Alternativen:** Externe KI-/LLM-Dienste (Datenschutz), lokales Sprachmodell (für das MVP überdimensioniert).

**Konsequenzen:**
- Der Testdatensatz ist früh nötig, um die Genauigkeit zu messen.
- Ein lokales Händlerverzeichnis muss gepflegt werden, das bekannte Händler bestimmten Identifikatoren zuordnet, die in der Transaktionsbeschreibung gefunden werden können.
- Ein Klassifikator würde bei Bedarf hinter einer Schnittstelle ergänzt, ohne die Fachlogik zu ändern ([ADR-004](ADR-004-clean-architecture-als-architekturstil.md)).

---

[← Übersicht aller ADRs](README.md)
