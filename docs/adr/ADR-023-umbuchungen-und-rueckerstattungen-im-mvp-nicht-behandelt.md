# ADR-023: Umbuchungen und Rückerstattungen im MVP nicht behandelt

**Status:** Akzeptiert (2026-11-15)

**Kontext:** Umbuchungen zwischen eigenen Konten (z. B. Abbuchung einer Kreditkartenabrechnung vom Girokonto) und Rückerstattungen verfälschen die Ausgabensummen.

**Entscheidung:** Umbuchungen und Rückerstattungen werden im MVP nicht erkannt. Das ist eine bekannte Einschränkung. Der Demo-Datensatz zeigt sie bewusst.

**Betrachtete Alternativen:** Einfache Erkennung (gleicher Betrag, gegensätzliches Vorzeichen, ähnliches Datum, verschiedene Konten); als spätere Erweiterung vorgesehen.

**Konsequenzen:**
- Ausgabensummen können überhöht sein: Die Abrechnung erscheint auf dem Girokonto als Ausgabe, die Einzelkäufe zusätzlich auf der Kreditkarte.
- Die Gegenbuchung auf dem Girokonto kann keiner passenden Kategorie zugewiesen werden und wird in der Demo als bekannte Einschränkung benannt, nicht korrigiert.

---

[← Übersicht aller ADRs](README.md)
