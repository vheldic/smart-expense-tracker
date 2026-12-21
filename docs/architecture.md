# Architektur – Smart Expense Tracker

Status: lebendes Dokument, wird mit jeder getroffenen Entscheidung erweitert
Stand: 2026-11-14

**Dieses Dokument enthält nur bereits getroffene Entscheidungen.** Begründungen und Alternativen stehen in den ADRs unter [`adr/`](adr/README.md). Die gewählten Technologien stehen in Abschnitt 4.

Grundlage: `requirements.md`, `mvp.md`

---

## 1. Projektkontext

- Das Projekt wird nicht veröffentlicht oder gehostet.
- Ziel ist, den Projektablauf zu planen und eine **lokale Demo des MVP** zu erstellen.
- Fokus ist das MVP; die Architektur soll spätere Erweiterungen aber nicht verbauen (siehe ADR-002, ADR-005).

## 2. Systemüberblick

Die Anwendung besteht aus zwei getrennten Teilen, die beide lokal auf dem eigenen Rechner laufen (siehe ADR-003).

```mermaid
flowchart LR
    U[Nutzer:in] --> FE
    subgraph DEV["Eigener Rechner (lokal)"]
        FE[Frontend<br/>Oberfläche] <--> BE[Backend<br/>Fachlogik]
        BE --> ST[(Lokaler Speicher<br/>verschlüsselt)]
    end
```

| Teil | Verantwortung |
|---|---|
| Frontend | Darstellung und Interaktion (Import auslösen, Übersicht, Filter, Korrektur) |
| Backend | Fachlogik (Import, Kategorisierung, Auswertung) und Datenhaltung |
| Lokaler Speicher | Verschlüsselte, dauerhafte Ablage der Transaktionsdaten |

Die gewählten Technologien stehen in Abschnitt 4.

## 3. Architekturstil: Clean Architecture

Die Anwendung folgt der Clean Architecture (siehe ADR-004).

**Abhängigkeitsregel:** Abhängigkeiten zeigen nur von außen nach innen. Die Fachlogik kennt weder Benutzeroberfläche noch Datenbank, Dateiformate oder Bibliotheken.

| Schicht (innen nach außen) | Inhalt |
|---|---|
| Entitäten | Kernbegriffe der Fachlichkeit (z. B. Transaktion, Konto, Kategorie) und ihre Regeln |
| Anwendungsfälle | Abläufe der User Stories; greifen über Schnittstellen auf Außenwelt zu |
| Schnittstellen-Adapter | Übersetzen zwischen Anwendungsfällen und Außenwelt (z. B. Eingabeformate, Speicherzugriff, Schnittstelle zum Frontend) |
| Frameworks und Treiber | Konkrete Technologien (Web-Framework, Datenbank, Bibliotheken) |

Die konkrete Umsetzung im Backend steht in Abschnitt 9 (ADR-031).

Folgen:

- Fachlogik ist ohne Oberfläche und ohne Datenbank testbar.
- Technologien (Speicher, Importformate, Kategorisierungsmethode) sind austauschbar.
- Die Einhaltung der Abhängigkeitsregel wird im Backend automatisch mit `import-linter` geprüft (ADR-017).

## 4. Technologien

| Bereich | Entscheidung | ADR |
|---|---|---|
| Backend | Python mit FastAPI (inklusive Pydantic und Uvicorn) | ADR-010 |
| Frontend | Vue 3 mit TypeScript und Vite (ohne Nuxt), UI-Bibliothek PrimeVue | ADR-011 |
| Schnittstelle | REST/JSON, OpenAPI-Dokument als Vertrag, daraus generierter TypeScript-Client | ADR-012 |
| Speicher | SQLite; Datensätze werden im Anwendungscode verschlüsselt | ADR-013 |
| Verschlüsselung | Bibliothek `cryptography` (AES-256-GCM); Schlüssel aus Umgebungsvariable oder Konfiguration, keine Passphrase im MVP | ADR-014, ADR-018 |
| Import | Standardbibliothek `csv`, `openpyxl`, `charset-normalizer`; kein pandas im Kern | ADR-019 |
| Kategorisierung | Regeln und Händlerverzeichnis, ausschließlich lokal; scikit-learn nur bei Bedarf | ADR-015 |
| Betrieb | Ein lokaler Prozess (Backend liefert das gebaute Frontend aus); Docker optional | ADR-016 |
| Prüfung der Schichtenregeln | `import-linter` im Backend | ADR-017 |

Hinweise:

- Die Tabelle von PrimeVue (Sortieren, Filtern, Gruppieren) deckt US-04 ab; eine zusätzliche Tabellenbibliothek ist nicht vorgesehen.
- Router, Zustandsverwaltung und Formularlösung des Frontends ergeben sich bei der Umsetzung aus den Vue-Standardmitteln.
- FastAPI und Pydantic gehören in die Adapter-Schicht, nicht in die Domäne (ADR-004).

## 5. Datenhaltung und Sicherheit

Entschieden (siehe ADR-006, ADR-013, ADR-014, ADR-018, ADR-024):

- Transaktionsdaten werden **ausschließlich lokal** gespeichert, **verschlüsselt** (aktueller, sicherer Algorithmus).
- Keine Cloud-Speicherung, keine Synchronisation zwischen Geräten.
- Keine Benutzerkonten und keine Registrierung im MVP.
- Für die Verschlüsselung wird eine **bewährte Standardbibliothek** verwendet, keine Eigenimplementierung.
- Sollten später Daten über ein Netzwerk übertragen werden, dann nur verschlüsselt (NFR2).
- Daten bleiben nach dem Schließen der App erhalten und werden bei jedem Start zusammen mit neu importierten Daten geladen (FR5).
- Technische Umsetzung: SQLite mit Verschlüsselung der Datensätze im Anwendungscode (ADR-013), Bibliothek `cryptography` (ADR-014). Details zum Speicherschema stehen in Abschnitt 7 (ADR-027).
- Der Schlüssel stammt im MVP aus einer Umgebungsvariable oder der Konfiguration; es gibt keine Passphrase und keinen Entsperrvorgang (ADR-018). Der Schutz ist dadurch schwach, sobald der Schlüssel neben den Daten liegt. Fehlt der Schlüssel beim Start, bricht das Backend mit einer klaren Meldung ab und erzeugt keinen neuen. Der Zugriff liegt hinter einer Schnittstelle (`KeyProvider`), sodass später eine Passphrase (US-09) die Quelle ersetzen kann.
- Das Backend bindet nur an `127.0.0.1`, prüft den `Host`-Header und erlaubt keine Cross-Origin-Zugriffe (ADR-024).
- Die Kommunikation zwischen Frontend und Backend läuft auf dem Gerät und gilt nicht als Netzwerkübertragung im Sinne von NFR2 (ADR-024).

## 6. Fachliche Festlegungen

### 6.1 Import (siehe ADR-008)

- Eingabeformate: CSV und XLSX.
- Im MVP wird das Exportformat **einer** konkreten Bank unterstützt; weitere Formate kommen später hinzu. Das MVP richtet sich an österreichische Banken, EUR und deutschsprachige Exporte (ADR-020). Unterstützt wird der Export aus **George** (Erste Bank und Sparkassen), beschrieben als Konfiguration `formats/george-at.json` (ADR-034).
- Pro Transaktion werden Datum, Betrag und Empfänger/Beschreibung benötigt.
- Jede Importdatei wird einem Konto zugeordnet (z. B. „Girokonto“, „Kreditkarte“), sodass Transaktionen mehrerer Konten gemeinsam angezeigt werden können.
- Bei falschem Format oder fehlenden Pflichtspalten erscheint eine verständliche Fehlermeldung, und es werden **keine** Daten übernommen.
- Währung im MVP: ausschließlich EUR.
- Eingesetzte Bibliotheken: siehe Abschnitt 4 (ADR-019).

### 6.2 Kategorien (siehe ADR-007)

Jede Transaktion hat genau eine der folgenden Kategorien:

| Art | Werte |
|---|---|
| Ausgabenkategorien (10) | Groceries, Restaurants & Cafés, Transport, Housing & Utilities, Insurance, Shopping, Entertainment & Leisure, Health & Pharmacy, Subscriptions & Digital Services, Cash & Financial Services |
| Eingänge | `Income` (z. B. Gehalt); wird nicht in Ausgabenauswertungen mitgezählt |
| Nicht erkannt | `UNKNOWN` |

Die automatische Kategorisierung nutzt Regeln und ein Händlerverzeichnis und läuft ausschließlich lokal (ADR-015).

Manuelle Korrektur: Jeder Transaktion kann eine der 10 Ausgabenkategorien zugewiesen werden; die Änderung ist sofort in der Übersicht sichtbar und bleibt nach einem Neustart erhalten.

Jede Transaktion merkt sich die Herkunft ihrer Kategorie (automatisch, Regel oder manuell). Manuell gesetzte Kategorien werden bei einem erneuten Import nie von der automatischen Kategorisierung überschrieben (ADR-022).

Umbuchungen zwischen eigenen Konten und Rückerstattungen werden im MVP nicht erkannt; das ist eine bekannte Einschränkung, die der Demo-Datensatz bewusst zeigt (ADR-023).

### 6.3 Doppelte Transaktionen (siehe ADR-009)

Bei einem erneuten Import werden neue Transaktionen ergänzt; bereits vorhandene (gleiches Datum, gleicher Betrag, gleiche Beschreibung) werden nicht doppelt angelegt. Zusätzlich fließen Konto und Vorkommens-Nummer innerhalb der Datei in den Vergleich ein, damit zwei gleiche Buchungen am selben Tag nicht als Duplikat gelten; die Prüfsumme wird mit einem aus dem Hauptschlüssel abgeleiteten Schlüssel gebildet (ADR-021).

### 6.4 Übersicht und Auswertung

- Filter nach einer oder mehreren Kategorien, nach Zeitraum (von–bis) und nach Konto.
- Gruppierung nach Kategorie mit Summe der Ausgaben.

## 7. Datenmodell

Entschieden in ADR-026 und ADR-027.

### 7.1 Fachliches Modell

```mermaid
erDiagram
    ACCOUNT ||--o{ TRANSACTION : "enthält"
    ACCOUNT {
        uuid id PK
        text name
        timestamp createdAt
    }
    TRANSACTION {
        uuid id PK
        uuid accountId FK
        date bookingDate
        int amountCents
        text counterparty
        text description
        text category
        text categorySource
        timestamp importedAt
        timestamp updatedAt
    }
```

| Entität | Feld | Typ | Bedeutung |
|---|---|---|---|
| Account | `id` | UUID | Kennung |
| | `name` | Text | z. B. „Girokonto Erste Bank“, 1 bis 60 Zeichen, eindeutig (ohne Beachtung der Groß-/Kleinschreibung) |
| | `createdAt` | Zeitstempel (UTC) | Anlagezeitpunkt |
| Transaction | `id` | UUID | Kennung |
| | `accountId` | UUID | Zugehöriges Konto |
| | `bookingDate` | Datum | Buchungsdatum |
| | `amountCents` | Ganzzahl | Betrag in Cent mit Vorzeichen: negativ = Ausgabe, positiv = Eingang; Währung im MVP immer EUR |
| | `counterparty` | Text oder leer | Empfänger/Auftraggeber |
| | `description` | Text | Verwendungszweck/Buchungstext |
| | `category` | Kategorie-ID | siehe 7.2 |
| | `categorySource` | `auto`, `rule`, `manual` | Herkunft der Kategorie (ADR-022, ADR-030) |
| | `importedAt`, `updatedAt` | Zeitstempel (UTC) | Import- bzw. letzte Änderungszeit |

Herkunft der Kategorie: `manual` = vom Nutzer gesetzt, `rule` = Treffer des Händlerverzeichnisses, `auto` = übrige automatische Ergebnisse (z. B. Eingang erkannt oder `UNKNOWN`). Eine Korrektur erzeugt im MVP keine Regel (ADR-030).

### 7.2 Kategorien

Die IDs sind stabil; die Anzeigenamen liefert das Backend (`GET /categories`).

| ID | Anzeigename | Art | Manuell zuweisbar |
|---|---|---|---|
| `GROCERIES` | Groceries | Ausgabe | ja |
| `RESTAURANTS_CAFES` | Restaurants & Cafés | Ausgabe | ja |
| `TRANSPORT` | Transport | Ausgabe | ja |
| `HOUSING_UTILITIES` | Housing & Utilities | Ausgabe | ja |
| `INSURANCE` | Insurance | Ausgabe | ja |
| `SHOPPING` | Shopping | Ausgabe | ja |
| `ENTERTAINMENT_LEISURE` | Entertainment & Leisure | Ausgabe | ja |
| `HEALTH_PHARMACY` | Health & Pharmacy | Ausgabe | ja |
| `SUBSCRIPTIONS_DIGITAL` | Subscriptions & Digital Services | Ausgabe | ja |
| `CASH_FINANCIAL` | Cash & Financial Services | Ausgabe | ja |
| `INCOME` | Income | Eingang | nein |
| `UNKNOWN` | UNKNOWN | nicht erkannt | nein |

### 7.3 Invarianten

- Jede Transaktion gehört zu einem existierenden Konto und hat genau eine Kategorie.
- `INCOME` wird nur automatisch bei positivem Betrag vergeben. Eine manuelle Korrektur setzt immer eine der 10 Ausgabenkategorien und `categorySource = manual`.
- Eine Zeile ohne Datum, ohne gültigen Betrag oder ohne Text (weder Empfänger noch Beschreibung) ist ungültig und macht den ganzen Import ungültig (ADR-029).
- Zwei Transaktionen haben nie denselben Duplikat-Fingerabdruck.

### 7.4 Speicherung in SQLite

| Tabelle | Spalten |
|---|---|
| `meta` | `key`, `value`; enthält `schema_version` und `key_check` (verschlüsselter Prüfwert) |
| `accounts` | `id` (Klartext), `nonce`, `ciphertext` |
| `transactions` | `id` (Klartext), `dedupe_key` (UNIQUE, Klartext), `nonce`, `ciphertext` |

- Alle Felder außer der ID sind verschlüsselt, auch Kontonamen.
- Verfahren: AES-256-GCM mit zufälligem 12-Byte-Nonce pro Datensatz; Tabellenname und ID dienen als zusätzlich authentifizierte Daten, damit Datensätze nicht vertauscht werden können.
- Aus dem Hauptschlüssel (ADR-018) werden per HKDF zwei Teilschlüssel abgeleitet: einer für die Verschlüsselung, einer für den Duplikat-Fingerabdruck.
- `key_check` ist ein bekannter, mit dem Schlüssel verschlüsselter Text. Beim Start erkennt das Backend damit einen falschen Schlüssel und bricht mit klarer Meldung ab.
- Fremdschlüssel zwischen Transaktion und Konto kann die Datenbank wegen der Verschlüsselung nicht prüfen; das übernimmt die Anwendung.
- Filter und Gruppierung laufen auf entschlüsselten Daten im Speicher (ADR-013); entschlüsselt wird pro Anfrage (ADR-032, siehe Abschnitt 9.5).

### 7.5 Duplikat-Fingerabdruck

`dedupe_key` = HMAC-SHA-256 (hex) über `Konto-ID | Buchungsdatum (ISO) | Betrag in Cent | normalisierter Text | Vorkommens-Nr.`

- Normalisierter Text: Empfänger und Beschreibung zusammengefügt, Unicode-normalisiert, Kleinschreibung, mehrfache Leerzeichen zusammengefasst.
- Vorkommens-Nr.: zählt gleiche Kombinationen innerhalb einer Datei ab 1.
- Dieselbe Datei erneut importiert ergibt dieselben Fingerabdrücke; es kommt nichts doppelt hinein. Eine korrigierte Kategorie fließt nicht ein und bleibt unberührt.
- Annahme: Ein Auszug enthält die Buchungen eines Tages vollständig. Wird mitten am Tag geschnitten, kann die Vorkommens-Nr. verrutschen.

### 7.6 Bewusst nicht im Modell

- Eigene Import-Entität (kein Importverlauf gefordert)
- Valutadatum, IBAN, Währung
- Benutzerregeln aus Korrekturen (ADR-030)
- Konto-Typ (Giro/Kreditkarte); relevant erst bei der Erkennung von Umbuchungen (ADR-023)

---

## 8. Schnittstelle (API)

Entschieden in ADR-012, ADR-028, ADR-029 und ADR-030. Das OpenAPI-Dokument, das FastAPI erzeugt, ist der Vertrag; daraus wird der TypeScript-Client generiert.

### 8.1 Grundregeln

- Basis `/api/v1`, JSON in UTF-8. `GET /health` liegt ohne Versionspräfix.
- Datum `2026-10-14`, Zeitstempel in UTC (`2026-11-15T09:30:00Z`), Beträge als `amountCents` (Ganzzahl). Das Frontend formatiert Beträge und holt Kategorienamen von der API.
- Keine Authentifizierung; der Schutz beruht auf lokaler Bindung und Host-Prüfung (ADR-024).
- Fehler einheitlich als RFC-9457-Problem-Details mit stabilem `code`; `detail` enthält eine verständliche Meldung auf Deutsch (NFR4).

### 8.2 Endpunkte

| Methode und Pfad | Zweck | User Story |
|---|---|---|
| `GET /health` | Lebenszeichen, Schema-Version | – |
| `GET /categories` | Kategorien mit Name, Art und Zuweisbarkeit | US-02, US-03 |
| `GET /import-formats` | Unterstützte Importformate (im MVP eines) | US-01 |
| `GET /accounts` | Konten auflisten | US-01, US-04 |
| `POST /accounts` | Konto anlegen | US-01 |
| `POST /imports` | Datei importieren (multipart) | US-01, US-02, US-05 |
| `GET /transactions` | Gefilterte, sortierte, seitenweise Liste | US-04 |
| `PATCH /transactions/{id}` | Kategorie manuell ändern | US-03 |
| `GET /summary/categories` | Ausgabensumme pro Kategorie | US-04 |

### 8.3 Import: `POST /api/v1/imports`

Multipart-Formular mit `accountId`, `formatId` (optional, solange es nur ein Format gibt) und `file` (CSV oder XLSX). Größenlimit: 10 MB, einstellbar über `SET_MAX_UPLOAD_MB`.

Grenzen gegen übergroße Inhalte (ergänzt in Phase 4, siehe [`code-review.md`](code-review.md) R2/R3): höchstens 100 000 Datenzeilen und eine XLSX entpackt höchstens 100 MB (sonst `FILE_TOO_LARGE`, nichts gespeichert); Partnername und Buchungstext je höchstens 1 000 Zeichen (sonst Zeilenfehler in `IMPORT_INVALID_ROWS`).

Antwort `200`:

```json
{ "received": 450, "imported": 412, "skippedDuplicates": 38, "unknown": 17 }
```

`unknown` zählt die neu importierten Transaktionen ohne erkannte Kategorie. Der Import ist alles oder nichts (ADR-008, ADR-029): Bei einem Fehler wird nichts gespeichert. Dieselbe Datei erneut hochzuladen ergibt `imported: 0`.

Fehlerbeispiel `422`:

```json
{
  "type": "about:blank",
  "title": "Import fehlgeschlagen",
  "status": 422,
  "code": "IMPORT_INVALID_ROWS",
  "detail": "Die Datei enthält 1 fehlerhafte Zeile. Es wurden keine Daten übernommen.",
  "errors": [{ "row": 14, "field": "amount", "message": "„12,3x“ ist kein gültiger Betrag." }]
}
```

### 8.4 Transaktionen: `GET /api/v1/transactions`

| Parameter | Bedeutung |
|---|---|
| `categories` (wiederholbar) | Nur diese Kategorien, einschließlich `INCOME` und `UNKNOWN` |
| `accountIds` (wiederholbar) | Nur diese Konten |
| `dateFrom`, `dateTo` | Zeitraum, beide Grenzen inklusive |
| `sort` | `-bookingDate` (Standard), `bookingDate`, `amountCents`, `-amountCents` |
| `limit`, `offset` | Seitenweise Abruf (Standard 100, höchstens 500) |

Antwort:

```json
{
  "items": [{
    "id": "7c1e…", "accountId": "a3f2…", "bookingDate": "2026-10-14",
    "amountCents": -1299, "counterparty": "BILLA DANKT 1234",
    "description": "Bezahlung Karte", "category": "GROCERIES",
    "categorySource": "auto",
    "importedAt": "2026-11-15T09:30:00Z", "updatedAt": "2026-11-15T09:30:00Z"
  }],
  "total": 412
}
```

### 8.5 Kategorie ändern: `PATCH /api/v1/transactions/{id}`

Body `{ "category": "SHOPPING" }`. Setzt `categorySource = manual` und `updatedAt` und gibt die aktualisierte Transaktion zurück. `INCOME` und `UNKNOWN` werden abgelehnt (`CATEGORY_NOT_ASSIGNABLE`).

### 8.6 Summe pro Kategorie: `GET /api/v1/summary/categories`

Akzeptiert dieselben Filter wie die Transaktionsliste, damit die Summen immer zur gefilterten Übersicht passen.

```json
{
  "items": [
    { "category": "GROCERIES", "totalCents": 18420, "transactionCount": 31 },
    { "category": "UNKNOWN", "totalCents": 4500, "transactionCount": 3 }
  ],
  "totalCents": 94310
}
```

- `totalCents` ist der ausgegebene Betrag als positive Zahl (negierte Summe der Beträge). Eine Erstattung, die manuell einer Ausgabenkategorie zugewiesen wurde, mindert die Summe.
- `INCOME` wird nicht gezählt.
- `UNKNOWN` erscheint als eigene Zeile, weil es sich um Ausgaben ohne erkannte Kategorie handelt.
- Sortierung absteigend nach Betrag.

### 8.7 Konten und Referenzdaten

- `GET /accounts` gibt `[{ "id": "…", "name": "Girokonto Erste Bank" }]` zurück.
- `POST /accounts` mit `{ "name": "…" }` antwortet mit `201` und dem Konto, bei doppeltem Namen mit `409` (`ACCOUNT_NAME_TAKEN`).
- Umbenennen und Löschen von Konten gibt es im MVP nicht.
- `GET /categories` gibt `[{ "id": "GROCERIES", "label": "Groceries", "kind": "expense", "assignable": true }, …]` zurück.
- `GET /import-formats` gibt `[{ "id": "…", "label": "…", "fileTypes": ["csv", "xlsx"] }]` zurück. Im MVP gibt es genau einen Eintrag, `george-at` (ADR-034).

### 8.8 Fehlercodes

| Code | Status | Auslöser |
|---|---|---|
| `IMPORT_UNSUPPORTED_FILE_TYPE` | 415 | Weder CSV noch XLSX |
| `FILE_TOO_LARGE` | 413 | Datei über dem Limit |
| `IMPORT_FILE_UNREADABLE` | 422 | Datei beschädigt oder Kodierung nicht lesbar |
| `IMPORT_EMPTY_FILE` | 422 | Keine Datenzeilen |
| `IMPORT_MISSING_COLUMNS` | 422 | Pflichtspalten fehlen, die Meldung nennt sie |
| `IMPORT_INVALID_ROWS` | 422 | Zeilen mit ungültigem Datum, Betrag oder Text; Details in `errors` |
| `ACCOUNT_NOT_FOUND` | 404 | Unbekanntes Konto |
| `ACCOUNT_NAME_TAKEN` | 409 | Name bereits vergeben |
| `IMPORT_CONFLICT` | 409 | Gleichzeitiger Import derselben Buchungen; nichts gespeichert, erneut versuchen (Ergänzung Review F) |
| `TRANSACTION_NOT_FOUND` | 404 | Unbekannte Transaktion |
| `CATEGORY_NOT_ASSIGNABLE` | 422 | `INCOME` oder `UNKNOWN` per Hand gesetzt |
| `VALIDATION_ERROR` | 422 | Ungültige Parameter oder Body |
| `INTERNAL_ERROR` | 500 | Unerwarteter Fehler, ohne Interna in der Meldung |

---

## 9. Architektur des Backends

Entschieden in ADR-031 und ADR-032. Das Frontend enthält keine Fachregeln: Kategorisierung, Duplikaterkennung und Summenbildung kommen vom Backend.

### 9.1 Schichten und Module

| Schicht | Inhalt |
|---|---|
| `domain` | Entitäten (Konto, Transaktion, Kategorie) und reine Fachregeln: Kategorisierung, Textnormalisierung für den Fingerabdruck, Filter, Sortierung, Seitenbildung und Summenbildung |
| `application` | Use Cases und die Schnittstellen (Ports), die sie nach außen brauchen |
| `adapters` | `inbound/http` (FastAPI-Router, Schemas, Fehlerabbildung) und `outbound` mit `persistence` (SQLite), `crypto` (Verschlüsselung, Fingerabdruck, Schlüsselquelle), `parsing` (CSV, XLSX) und `classification` (Händlerverzeichnis) |
| `bootstrap` | Konfiguration, Verdrahtung der Adapter mit den Use Cases, Start |

Regeln:

- Abhängigkeiten zeigen nur nach innen.
- Die Adapter importieren sich nicht gegenseitig. Sie sprechen nur über die Ports der Anwendungsschicht; verdrahtet wird in `bootstrap`.
- Pydantic, FastAPI, SQLite, `cryptography` und die Import-Bibliotheken bleiben in den Adaptern. Die Domäne besteht aus reinem Python.
- Die Einhaltung wird mit `import-linter` geprüft (ADR-017); die konkreten Verträge werden beim Aufsetzen des Projekts formuliert.

```mermaid
flowchart TB
    FE[Frontend] -->|REST/JSON| HTTP
    BOOT["bootstrap<br/>Konfiguration · Verdrahtung · Start"]
    subgraph ADAPTERS["Adapter (außen)"]
        HTTP["inbound/http<br/>FastAPI-Router · Schemas"]
        PERS["persistence<br/>SQLite"]
        CRYP["crypto<br/>AES-GCM · HMAC · Schlüsselquelle"]
        PARS["parsing<br/>CSV · XLSX"]
        CLAS["classification<br/>Händlerverzeichnis"]
    end
    subgraph APPL["Anwendung"]
        UC["Use Cases"]
        subgraph PORTS["Ports (Schnittstellen)"]
            P1["Speicher"]
            P2["Dateiparser"]
            P3["Verschlüsselung und Fingerabdruck"]
            P4["Händlerverzeichnis"]
        end
    end
    subgraph DOMN["Domäne (innen)"]
        ENT["Entitäten<br/>Konto · Transaktion · Kategorie"]
        RULES["Fachregeln<br/>Kategorisierung · Fingerabdruck-Text · Filter · Summen"]
    end
    BOOT -.-> ADAPTERS
    HTTP --> UC
    UC --> P1 & P2 & P3 & P4
    UC --> ENT
    UC --> RULES
    PERS -.-> P1
    PARS -.-> P2
    CRYP -.-> P3
    CLAS -.-> P4
```

Legende: Durchgezogene Pfeile zeigen Aufrufe und Abhängigkeiten nach innen. Gestrichelte Pfeile zeigen, dass ein Adapter einen Port implementiert, beziehungsweise dass `bootstrap` die Adapter verdrahtet. Die Anwendung definiert, was sie braucht; die Adapter erfüllen es.

### 9.2 Use Cases

| Use Case | User Story | Endpunkt |
|---|---|---|
| Konto anlegen, Konten auflisten | US-01 | `POST /accounts`, `GET /accounts` |
| Transaktionen importieren | US-01, US-02, US-05 | `POST /imports` |
| Transaktionen auflisten | US-04 | `GET /transactions` |
| Kategorie ändern | US-03 | `PATCH /transactions/{id}` |
| Summe pro Kategorie | US-04 | `GET /summary/categories` |
| Referenzdaten (Kategorien, Importformate) | US-01, US-02, US-03 | `GET /categories`, `GET /import-formats` |

Ablauf des Imports:

1. Konto laden und Datei einlesen. Gibt es auch nur einen Fehler, bricht der Import ab, und nichts wird gespeichert (ADR-029).
2. Fingerabdrücke berechnen und bereits vorhandene Transaktionen überspringen (ADR-027).
3. Neue Zeilen kategorisieren (ADR-015).
4. Alle neuen Transaktionen auf einmal speichern, also ganz oder gar nicht.
5. Ergebnis zurückgeben: empfangen, importiert, übersprungen, unbekannt.

### 9.3 Ablauf des Imports

```mermaid
sequenceDiagram
    actor N as Nutzer
    participant FE as Frontend
    participant API as HTTP-Adapter
    participant UC as Use Case Import
    participant P as Dateiparser
    participant D as Domäne
    participant S as Speicher
    N->>FE: Datei und Konto wählen
    FE->>API: POST /api/v1/imports (multipart)
    API->>UC: Import anfordern
    UC->>S: Konto laden
    UC->>P: Datei einlesen
    alt mindestens eine ungültige Zeile
        P-->>UC: Fehler mit Zeilen und Feldern
        UC-->>API: Import-Fehler
        API-->>FE: 422 IMPORT_INVALID_ROWS
        Note over S: Nichts gespeichert
    else alle Zeilen gültig
        P-->>UC: Zeilen
        UC->>D: Fingerabdrücke berechnen
        UC->>S: Vorhandene Fingerabdrücke abfragen
        S-->>UC: Bereits bekannte Fingerabdrücke
        UC->>D: Neue Zeilen kategorisieren
        UC->>S: Neue Transaktionen atomar speichern
        UC-->>API: Ergebnis
        API-->>FE: 200 mit empfangen, importiert, übersprungen, unbekannt
    end
    FE-->>N: Ergebnis anzeigen
```

Unbekanntes Konto, falscher Dateityp und weitere Fehler werden ebenfalls als Fehlerantwort geliefert (siehe 8.8).

### 9.4 Ports

| Port | Aufgabe | Umgesetzt von |
|---|---|---|
| Speicher (Konten und Transaktionen) | Konten anlegen, finden und auflisten; Fingerabdrücke abfragen, mehrere Transaktionen atomar speichern, Transaktionen laden, ändern und alle liefern | `persistence` |
| Dateiparser | Datei lesen und in Zeilen umwandeln, alle Fehler einer Datei sammeln, verfügbare Formate nennen | `parsing` |
| Verschlüsselung und Fingerabdruck | Datensätze ver- und entschlüsseln; aus einer kanonischen Zeichenfolge den Fingerabdruck bilden | `crypto` |
| Händlerverzeichnis | Einträge des Händlerverzeichnisses liefern | `classification` |

- Der Speicher-Port liefert alle Transaktionen; Filter, Sortierung, Seitenbildung und Summen wenden die Use Cases mit den Funktionen der Domäne an. Inhalte sind verschlüsselt, daher kann die Datenbank nicht auf den Feldern filtern (ADR-013).
- Der Persistence-Adapter erhält die Verschlüsselung über den entsprechenden Port, nicht über einen Import des Crypto-Adapters.
- Weitere Hilfsschnittstellen (z. B. Zeit, ID-Erzeugung) ergeben sich bei der Umsetzung.

### 9.5 Zugriffsstrategie auf entschlüsselte Daten

- Bei jeder Abfrage werden alle Transaktionen entschlüsselt. Filter, Sortierung, Seitenbildung und Summen sind reine Funktionen der Domäne.
- Die Duplikatprüfung beim Import nutzt den unverschlüsselten Fingerabdruck und braucht keine Entschlüsselung.
- Wird die Abfrage zu langsam, ergänzt ein Cache um den Speicher-Port die Strategie, ohne Use Cases oder Domäne zu ändern. Ob das nötig ist, zeigt der Benchmark zu NFR1.

---

## 10. Qualitätsanforderungen im MVP

| ID | Anforderung | Messgröße |
|---|---|---|
| NFR1 | Performance | 1000 Transaktionen werden in höchstens 10 Sekunden importiert, verarbeitet und angezeigt |
| NFR2 | Sicherheit | Alle Transaktionsdaten sind lokal verschlüsselt gespeichert; Netzwerkübertragung nur verschlüsselt |
| NFR3 | Genauigkeit | Mindestens 80 % der Transaktionen eines eigenen, anonymisierten Testdatensatzes mit bekannten Kategorien werden automatisch korrekt kategorisiert |
| NFR4 | Bedienbarkeit | Import einer Datei in höchstens 3 Klicks; Fehler in verständlicher Sprache |

## 11. Umfang

| Bereich | Inhalt |
|---|---|
| Im MVP | US-01 Import, US-02 Automatische Kategorisierung, US-03 Manuelle Korrektur, US-04 Filtern und Gruppieren, US-05 Lokale Speicherung ohne Duplikate; NFR1 bis NFR4 |
| Nach dem MVP (Should) | US-06 Ausgabendiagramm, US-07 Warnung bei Mehrausgaben, US-08 Spartipps, US-09 App-Sperre |
| Später (Could) | US-10 Abo-Check, US-11 Günstigster Spritpreis, US-12 Bankkonto verknüpfen |
| Bewusst ausgeschlossen | Benutzerkonten/Registrierung, Cloud-Speicherung und Geräte-Synchronisation, mehrere Nutzer bzw. geteilte Konten, Budgetplanung und Sparziele, mehrere Währungen, Export von Auswertungen |

Details und Begründung: ADR-005.

Bekannte Einschränkungen des MVP:

| Einschränkung | ADR |
|---|---|
| Schwacher Schutz der Daten, da der Schlüssel aus Umgebungsvariable oder Konfiguration stammt; keine Passphrase, keine App-Sperre | ADR-018 |
| Nur das Importformat einer Bank (österreichisch, EUR) | ADR-008, ADR-020 |
| Umbuchungen zwischen eigenen Konten und Rückerstattungen werden nicht erkannt; Ausgabensummen können überhöht sein | ADR-023 |
| Keine Optimierung für Mobilgeräte | ADR-025 |

## 12. Noch nicht entschieden

Diese Punkte sind offen und werden nach einer Entscheidung hier ergänzt und als neuer ADR in `adr/` dokumentiert.

- Derzeit keine. Die Bankwahl ist mit ADR-034 entschieden; die genauen George-Spaltennamen sind noch mit einem echten Export zu bestätigen.

## 13. Änderungshistorie

| Datum | Änderung |
|---|---|
| 2026-11-14 | Erste Fassung mit den bisher getroffenen Entscheidungen (ADR-001 bis ADR-009) |
| 2026-11-15 | Technologieentscheidungen und weitere Festlegungen ergänzt (ADR-010 bis ADR-025) |
| 2026-11-15 | Datenmodell und Schnittstellen-Design ergänzt (ADR-026 bis ADR-030) |
| 2026-11-15 | Backend-Architektur mit Schichten, Ports, Diagrammen und Zugriffsstrategie ergänzt (ADR-031, ADR-032) |
| 2026-11-23 | ADRs in Einzeldateien unter `docs/adr/` aufgeteilt (ADR-033) |
| 2026-12-21 | Phase 4: Größenlimit und Grenzen gegen übergroße Inhalte beim Import in 8.3 festgehalten ([`testing.md`](testing.md), [`code-review.md`](code-review.md)) |
| 2026-12-09 | Importformat George festgelegt (ADR-034); Fehlercode `IMPORT_CONFLICT` ergänzt (Phase 3, siehe `implementation.md`) |
