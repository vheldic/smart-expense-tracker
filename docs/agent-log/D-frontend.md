# Agent D – Frontend

**Ausgeführt von:** Claude (Agent D), parallel zu den Backend-Agents
**Datum:** 2026-12-09
**Bereich:** `frontend/`

## Auftrag (gekürzt)
Einseitiges Frontend mit Vue 3 + TypeScript + Vite + PrimeVue (ADR-011) gegen den API-Vertrag aus
`docs/architecture.md` 8, da das Backend (Agent E) parallel entsteht. Umfang: Import mit Kontoauswahl/-anlage (US-01, NFR4),
Filterleiste (US-04), Summen pro Kategorie (US-04), serverseitig paginierte Transaktionstabelle (US-04),
Kategorie-Korrektur pro Zeile (US-03), leerer Zustand, Ladezustände. Keine Fachlogik im Frontend, kein `v-html`,
Beträge nur formatieren. Handgeschriebener typisierter API-Client statt generiertem. `npm run build` muss fehlerfrei laufen.

## Was gebaut wurde

| Datei | Zweck |
|---|---|
| `package.json`, `package-lock.json` | Abhängigkeiten, Skripte `dev`, `build` (`vue-tsc --noEmit && vite build`), `typecheck`, `preview` |
| `vite.config.ts` | Dev-Server nur `127.0.0.1:5173`, Proxy `/api` und `/health` → `http://127.0.0.1:8000` (mit `changeOrigin`), Build nach `frontend/dist`, `base: '/'` |
| `tsconfig.json` | `strict`, `noUncheckedIndexedAccess`, `verbatimModuleSyntax`, Bundler-Auflösung |
| `src/api/types.ts` | Typen exakt nach architecture.md 8 (camelCase: `amountCents`, `bookingDate`, `categorySource` …), Fehlercodes aus 8.8, `ProblemDetails` |
| `src/api/client.ts` | `fetch`-Client mit Basis `/api/v1` (`/health` ohne Präfix), wiederholte Query-Parameter (`categories=A&categories=B`), Multipart-Import, einheitliche `ApiError` (`status`, `code`, `detail`, `errors[]`) |
| `src/format.ts` | Anzeige-Hilfen: `formatCents` (de-AT, EUR), `formatIsoDate`, `toIsoDate` (ohne `toISOString`), Labels für Herkunft und Feldnamen |
| `src/locale-de.ts` | Deutsche PrimeVue-Texte (DatePicker mit Montag als Wochenstart, „Jänner“) |
| `src/composables/useReferenceData.ts` | Kategorien, Konten, Importformate, Backend-Status als gemeinsamer Zustand (statt Pinia) |
| `src/App.vue` | Seite: Kopf mit Statuszeile, Laden von Liste und Summen mit denselben Filtern, PATCH-Ablauf, Toasts, leerer Zustand, Fehlerzustand „Backend nicht erreichbar“ |
| `src/components/ImportPanel.vue` | Konto wählen (Select), „Neues Konto“, Datei wählen, „Importieren“; Ergebniszeile „450 empfangen · 412 importiert · 38 Duplikate übersprungen · 17 unbekannt“; Formatauswahl nur bei > 1 Format |
| `src/components/CreateAccountDialog.vue` | `POST /accounts`, 409 `ACCOUNT_NAME_TAKEN` → „Name bereits vergeben.“ |
| `src/components/FilterBar.vue` | MultiSelect Kategorien (inkl. Income/UNKNOWN) und Konten, DatePicker von–bis, „Nur nicht erkannte“, „Zurücksetzen“ |
| `src/components/CategorySummary.vue` | Tabelle Kategorie · Summe · Anzahl + Gesamt aus `GET /summary/categories` (keine eigene Summenbildung) |
| `src/components/TransactionTable.vue` | PrimeVue DataTable `lazy`, Paginierung `limit`/`offset`/`total`, Sortierung nur Datum/Betrag über `sort`; Betrag rot/grün; Kategorie-Tag + Herkunfts-Badge (manuell/Regel/auto); Select pro Zeile nur mit `assignable`-Kategorien; UNKNOWN-Zeilen gelb hinterlegt mit Randmarkierung |
| `src/components/ProblemMessage.vue` | Fehleranzeige: `detail` + Zeilenfehler „Zeile 14 – Betrag: „12,3x“ ist kein gültiger Betrag.“ (max. 20, dann „… und N weitere“) |

## Entscheidungen
- **PrimeVue 4.5.5 statt 5.x:** npm liefert als `latest` PrimeVue 5.0.6. PrimeVue 5 und primeicons 8 stehen aber unter
  „SEE LICENSE IN LICENSE.md“ und ziehen `@primeui/license-manager` („Offline license verifier for PrimeUI and PrimeUI PRO“) mit.
  PrimeVue 4.5.5 (`v4-stable`) ist MIT-lizenziert und entspricht dem Auftrag. Passend dazu `@primeuix/themes@2.0.3`
  (hängt wie PrimeVue 4 an `@primeuix/styled ^0.7.x`; Themes 3.x gehören zu PrimeVue 5) und `primeicons@7.0.0`.
- **TypeScript 5.9.3 statt 7.0:** `latest` ist TypeScript 7 (native Neuimplementierung). `vue-tsc` nutzt die JS-API des Compilers;
  um Risiko zu vermeiden, auf `~5.9.3` festgelegt (erfüllt `vue-tsc`-Peer `>=5.0.0`).
- **Kein `@vue/tsconfig`:** zunächst installiert, wieder entfernt; `tsconfig.json` vollständig von Hand, um nur die vorgegebenen Pakete zu nutzen.
  `vite.config.ts` ist nicht im Typcheck (bräuchte `@types/node`); Vite lädt sie selbst.
- **Zustand:** gemeinsamer Modulzustand im Composable `useReferenceData`, Filter in `App.vue` per `v-model` an die `FilterBar`.
  Liste und Summen hängen am selben `computed`-Filterobjekt → passen immer zusammen. Laufnummern verwerfen veraltete Antworten
  (schnelles Umschalten von Filtern).
- **Datum:** DatePicker liefert lokale Mitternacht; `toIsoDate` nimmt `getFullYear/getMonth/getDate` statt `toISOString()`
  (das würde in Wien um 00:00 auf den Vortag in UTC springen). Anzeige erzeugt das Datum ebenfalls lokal.
- **Nach Kategorie-Korrektur** wird die Zeile durch die PATCH-Antwort ersetzt und bleibt sichtbar, auch wenn sie nicht mehr zum
  Kategorie-Filter passt (z. B. Filter „UNKNOWN“): So sieht man, was man geändert hat. Summen werden sofort neu vom Backend geladen.
  Beim nächsten Filter-/Seitenwechsel verschwindet die Zeile regulär.
- **NFR4 (≤ 3 Klicks):** Konto wählen · Datei wählen · Importieren. Gibt es genau ein Konto, ist es vorausgewählt; ein neu angelegtes
  Konto wird automatisch gewählt. Bei nur einem Importformat gibt es kein Auswahlfeld, seine `formatId` wird mitgesendet.
- **Komfort für die Demo (Schritt 3):** Knopf „Nur nicht erkannte“ setzt den Kategorie-Filter auf UNKNOWN.
- **Statuszeile:** „Verbunden · n Konten · n Transaktionen · Daten lokal verschlüsselt“ bzw. „Backend nicht erreichbar“ mit „Erneut versuchen“.
- **Bundle-Größe:** 946 kB (209 kB gzip), überwiegend PrimeVue DataTable/DatePicker und Vue selbst. Da lokal ausgeliefert (ADR-016),
  wurde `chunkSizeWarningLimit` auf 1200 kB angehoben statt Code-Splitting für eine einzige Seite einzubauen.
- **Sicherheit:** Serverdaten nur über Text-Interpolation (`{{ }}`); geprüft mit einem Buchungstext `<script>alert(1)</script>` → wird als Text angezeigt.

## Was nicht auf Anhieb funktionierte und wie es behoben wurde
1. **Paketversionen:** Der Auftrag nannte „PrimeVue 4 mit `@primeuix/themes`“. `npm view` zeigte, dass `latest` bereits PrimeVue 5 /
   Themes 3 / primeicons 8 ist – mit geänderter Lizenz. Ein blindes `npm install primevue @primeuix/themes` hätte eine unpassende
   Kombination (Themes 3 → `@primeuix/styled ^1.2`, PrimeVue 4 → `^0.7`) bzw. PrimeVue 5 ergeben. Behoben durch explizite Versionen
   nach Abgleich der `dependencies` per `npm view`.
2. **Typcheck prüfte die Tabellen-Templates nicht:** Ein absichtlich eingebauter Tippfehler (`data.totalCentsX`) im Slot der DataTable
   wurde von `vue-tsc` nicht erkannt, weil PrimeVue die Slot-Variable `data` als `any` typisiert. Behoben durch typisierte
   Slot-Destrukturierung `#body="{ data }: { data: Transaction }"` in `TransactionTable.vue` und `CategorySummary.vue`;
   Gegenprobe (`data.amountCentz`) meldet jetzt `TS2551`. Dadurch wurde auch ein überflüssiger Cast (`as CategorySource`) entfernt.
3. **„Backend nicht erreichbar“ wurde als Serverfehler angezeigt:** Läuft das Backend nicht, antwortet der Vite-Proxy mit `502`
   ohne JSON statt eines Netzwerkfehlers; angezeigt wurde „Im Server ist ein unerwarteter Fehler aufgetreten.“ Behoben in
   `parseProblem`: 502/503/504 ohne Problem-Details → `NETWORK_ERROR` mit „Das Backend ist nicht erreichbar. Läuft der Server auf 127.0.0.1:8000?“.
4. **Host-Prüfung im Dev-Betrieb:** Ohne `changeOrigin` würde der Proxy `Host: 127.0.0.1:5173` weiterreichen und die Host-Prüfung
   des Backends (ADR-024) könnte ablehnen. Mit `changeOrigin: true` kommt `Host: 127.0.0.1:8000` an (im Mock-Log bestätigt).
5. Kleinigkeit: Browser forderte `/favicon.ico` an (404 in der Konsole) → leeres Inline-Favicon in `index.html`.

## Abweichungen von der Architektur
- **Handgeschriebener statt generierter API-Client (ADR-012):** Das OpenAPI-Dokument entsteht erst mit dem Backend (Agent E).
  `src/api/types.ts` und `src/api/client.ts` bilden architecture.md 8 von Hand ab. Sobald `openapi.json` im Repo liegt, kann die
  Generierung nachgezogen werden (z. B. Typen aus OpenAPI erzeugen und `types.ts` ersetzen); die Komponenten nutzen nur das Objekt `api`
  und die Typen, der Austausch bleibt lokal. Bis dahin fallen Abweichungen nicht beim Übersetzen auf, sondern erst im Zusammenspiel.
- Keine weiteren Bibliotheken über die vorgegebenen hinaus.

## Annahmen über die API (für Agent E / Integration)
- Fehlerantworten mit `Content-Type` `application/problem+json` (oder `application/json`) und Feldern `code`, `detail`, optional `errors[]`
  mit `{ row?, field?, message }`. Feldnamen für Zeilenfehler werden übersetzt: `amount`, `date`/`bookingDate`, `description`, `counterparty`, `currency`.
- Wiederholte Query-Parameter `categories=…&categories=…` und `accountIds=…` (FastAPI: `list[str] = Query(None)`).
- `POST /imports` als Multipart mit Feldern `accountId`, `formatId` (wird mitgesendet, wenn genau ein Format existiert) und `file`.
- `GET /health` – Inhalt beliebig, nur Status 200 wird ausgewertet.
- `GET /accounts` liefert `id`, `name` (`createdAt` optional). `counterparty` darf `null` sein.
- `GET /categories` liefert alle 12 Kategorien inkl. INCOME/UNKNOWN mit `assignable`.
- Backend liefert `frontend/dist` unter `/` aus (Pfade der Assets beginnen mit `/assets/…`); `/api` und `/health` dürfen nicht vom Static-Handler verdeckt werden.

## Prüfung
- `npm run build` (inkl. `vue-tsc --noEmit`): **fehlerfrei**, 259 Module, `dist/` erzeugt.
- Keine Testinfrastruktur (folgt in Phase 4). Zusätzlich einmalige Rauchprobe außerhalb des Repos: kleiner Node-Mock auf
  `127.0.0.1:8000` mit Antworten exakt laut architecture.md 8, Vite-Dev-Server, Headless-Chrome (Playwright). Geprüft:
  Laden + Statuszeile, 3 Zeilen / 1 UNKNOWN hervorgehoben, Import-422 mit Zeilenfehler-Anzeige, PATCH → Zeile aktualisiert und
  Summen neu geladen, Konto-409 → „Name bereits vergeben.“, Datumsfilter sendet `dateFrom=2026-10-01` an Liste und Summen,
  leerer Zustand, Backend aus → Hinweis + „Erneut versuchen“. Mock und Skripte lagen in `/tmp` und sind nicht Teil des Repos.
