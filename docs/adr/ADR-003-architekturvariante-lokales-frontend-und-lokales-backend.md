# ADR-003: Architekturvariante – lokales Frontend und lokales Backend

**Status:** Akzeptiert (2026-11-14)

**Kontext:** Es wurden mehrere Varianten betrachtet: eine reine Browser-App, ein Python-Monolith mit Streamlit, ein lokales Frontend mit lokalem Backend sowie (früh verworfen) eine native/mobile App, eine PWA und ein Cloud-Backend.

**Entscheidung:** Die Anwendung besteht aus einem **Frontend** (Oberfläche) und einem **Backend** (Fachlogik und Datenhaltung) als getrennte Teile, die beide lokal auf dem eigenen Rechner laufen.

**Begründung:** Diese Variante ist am besten für den langfristigen Ausbau geeignet und lässt sich konsequent nach Clean Architecture gestalten ([ADR-004](ADR-004-clean-architecture-als-architekturstil.md)). Spätere Erweiterungen wie Bank-API oder Spritpreis-API gehören ins Backend, ohne die Oberfläche zu verändern.

**Betrachtete Alternativen:**
- *Reine Browser-App:* eine Codebasis, aber weniger klare Trennung von Oberfläche und Fachlogik.
- *Monolith mit Streamlit:* kürzester Weg zur Demo, aber Oberfläche und Anwendung sind enger verzahnt; spätere Ablösung der Oberfläche erforderte Umbau.
- *Native/mobile App und PWA:* ohne Veröffentlichung kein Vorteil, dafür zusätzlicher Aufwand.
- *Cloud-Backend:* widerspricht der lokalen Datenhaltung ([ADR-006](ADR-006-lokale-verschluesselte-datenhaltung-ohne-cloud-und-benutzerk.md)).

**Konsequenzen:**
- Zwei Teile und eine Schnittstelle zwischen ihnen müssen entworfen und betrieben werden; der MVP-Aufwand ist höher als bei einem Monolithen.
- Die Technologien beider Teile und die Schnittstelle sind in [ADR-010](ADR-010-backend-mit-python-und-fastapi.md) bis [ADR-012](ADR-012-rest-json-mit-openapi-als-schnittstelle.md) festgelegt.
- Die Nutzung auf dem Smartphone (Zielgruppe) wird durch diese Entscheidung nicht abgedeckt (siehe [ADR-025](ADR-025-smartphone-nutzung-kein-ziel-von-mvp-und-demo.md)).

---

[← Übersicht aller ADRs](README.md)
