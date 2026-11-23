# ADR-011: Frontend mit Vue 3, TypeScript, Vite und PrimeVue

**Status:** Akzeptiert (2026-11-15)

**Kontext:** Das MVP hat nur wenige Ansichten: Import-Dialog, Transaktionstabelle mit Filtern und Gruppierung, Kategorie-Korrektur und Summen pro Kategorie.

**Entscheidung:** Das Frontend nutzt Vue 3 mit TypeScript und Vite, ohne Nuxt. Als UI-Bibliothek dient PrimeVue; deren Tabelle (Sortieren, Filtern, Gruppieren) deckt US-04 ab.

**Begründung:** Für die wenigen Ansichten sind die großen Frameworks gleichwertig. Vue ist leicht erlernbar und bringt genug Struktur mit. PrimeVue liefert fertige Komponenten für Formulare, Dialoge und Tabellen.

**Betrachtete Alternativen:** React (größtes Ökosystem, aber freiheitsintensiv und für das Team anstrengend), Svelte, Angular; als UI-Bibliotheken Vuetify, Naive UI, Element Plus sowie Tailwind mit shadcn-vue.

**Konsequenzen:**
- Das Frontend ist über den generierten Client lose an das Backend gekoppelt und bleibt dadurch austauschbar.
- Router, Zustandsverwaltung und Formularlösung ergeben sich bei der Umsetzung aus den Vue-Standardmitteln; sie werden nicht vorab festgelegt.

---

[← Übersicht aller ADRs](README.md)
