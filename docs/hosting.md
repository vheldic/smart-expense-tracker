# Hosting-Optionen – Smart Expense Tracker

Stand der Recherche: 2026-11-17

**Status:** Informationsgrundlage. Das Projekt wird nicht gehostet (ADR-002); dieses Dokument enthält keine Entscheidungen und löst keine Änderung an `architecture.md` oder den ADRs in `adr/` aus.

**Zu den Preisen:** Alle Beträge sind eine Momentaufnahme in der Währung des Anbieters, meist ohne Umsatzsteuer, und stammen von den Preisseiten der Anbieter oder, wo vermerkt, aus Drittquellen. 2026 haben mehrere Anbieter ihre Preise geändert (siehe Abschnitt 4). Vor jeder Entscheidung die verlinkten Preisseiten prüfen.

---

## 1. Was die Anwendung vom Hosting braucht

Aus der bestehenden Architektur ergeben sich diese Anforderungen:

| Anforderung | Herkunft |
|---|---|
| Ein Prozess: Python-Backend, das das gebaute Frontend ausliefert; vermutlich als Container, da das Frontend vorab gebaut werden muss | ADR-010, ADR-011, ADR-016 |
| Dauerhafter Dateispeicher für die SQLite-Datei (kein flüchtiges Dateisystem) | ADR-013 |
| Geheimer Schlüssel aus Umgebungsvariable oder Secret-Speicher | ADR-018 |
| HTTPS für jede Verbindung über ein Netzwerk | NFR2 |
| Geringe Last: ein Nutzer bzw. kleines Team, Datenmenge im Bereich weniger tausend Transaktionen | ADR-005, ADR-032 |
| Datenstandort in der EU, möglichst Österreich oder Deutschland (Finanzdaten) | Projektkontext |

Annahme zur Größe: 0,5 bis 1 GB RAM und 1 GB Datenspeicher sollten genügen. Das ist **nicht gemessen**; der NFR1-Benchmark wäre der Anlass, es zu prüfen.

## 2. Was Hosting an der Architektur ändern würde

Die aktuelle Architektur ist bewusst für den lokalen Betrieb gebaut. Beim Hosting kollidieren mehrere Entscheidungen:

| Entscheidung | Problem beim Hosting |
|---|---|
| ADR-006: lokal, keine Cloud | Daten liegen dann beim Hoster. Der Betreiber der Plattform kann technisch auf Speicher und Secrets zugreifen. |
| ADR-018: Schlüssel aus Umgebungsvariable, keine Passphrase | Der Schlüssel liegt neben den Daten. Gegen Zugriff durch den Hoster oder gegen Angreifer mit Serverzugriff schützt die Verschlüsselung dann praktisch nicht. |
| ADR-024: keine Authentifizierung, nur `127.0.0.1` | Aus dem Internet erreichbar wäre die Anwendung ohne Login offen. Auch Host-Prüfung und Bindung müssten an die Domain angepasst werden. |
| ADR-005: keine Benutzerkonten, keine Mehrnutzer | Ein öffentlicher Betrieb für fremde Personen braucht Konten, Trennung der Daten pro Person und eigene Schlüssel pro Person. |
| ADR-013: SQLite | Eine Schreibverbindung, Datei muss auf zuverlässigem lokalem Datenträger liegen; nicht für mehrere Instanzen oder netzwerkbasierte Dateisysteme geeignet. |

Daraus ergeben sich drei Szenarien:

| Szenario | Zusätzlich nötig |
|---|---|
| **A: Lokal (Status quo)** | nichts |
| **B: Private Einzelinstanz** (nur Team, z. B. für Präsentationen aus der Ferne) | Container (Dockerfile), Authentifizierung oder Zugang nur per VPN, HTTPS, Schlüssel als Secret, Persistenz-Volume, Backups, Anpassung der Host-Prüfung |
| **C: Öffentlicher Mehrnutzerbetrieb** | alles aus B, außerdem Benutzerkonten, Passphrase bzw. Schlüssel pro Person, Mandantentrennung, wahrscheinlich eine andere Datenbank, Datenschutzpflichten |

Szenario C ist ein anderes Produkt und liegt weit außerhalb des MVP. Die folgenden Vergleiche beziehen sich auf **Szenario B**.

**Datenschutz:** Sobald fremde Personen ihre Kontodaten hochladen, gelten Pflichten nach der DSGVO (u. a. Verantwortlicher, Auftragsverarbeitung mit dem Hoster, Informationspflichten). Bei US-Anbietern bleiben Fragen zur Rechtslage auch bei einer EU-Region. Das ist hier nicht rechtlich geprüft und ersetzt keine Rechtsberatung. Bei reiner Eigennutzung im Team wiegt das deutlich weniger.

---

## 3. Optionen im Überblick

| Option | Typ | Kosten (Orientierung) | Persistenz für SQLite | Standort | Aufwand |
|---|---|---|---|---|---|
| Lokaler Rechner (Status quo) | – | 0 € | Datei auf dem Gerät | beim Nutzer | keiner |
| Eigener Kleinserver (z. B. Raspberry Pi, alter Laptop) | Selbstbetrieb | einmalig: Pi 5 mit 4 GB grob 85 bis 110 USD plus Zubehör; alter Laptop 0 € | lokaler Datenträger | zu Hause | hoch: Wartung, Netzwerk, Zugang von außen |
| Hetzner Cloud | VPS | CAX11 (Arm, 2 vCPU, 4 GB): 5,99 €/Monat; CX23: 5,49 €/Monat (netto, ohne IPv4-Aufschlag) | lokale Platte | Deutschland, Finnland | mittel: Server selbst einrichten und warten |
| Exoscale | VPS | Tiny (1 vCPU, 1 GB): ca. 10,50 USD/Monat laut Preisvergleichsseite, offizielle Preisliste prüfen | lokale Platte | Wien (AT-VIE-1, AT-VIE-2), weitere Zonen in der Region | mittel |
| Fly.io | PaaS (Container) | Maschine 256 MB: 2,19 USD/Monat; 1 GB: 6,70 USD/Monat; Volume 0,15 USD pro GB und Monat | Volume (Datenträger an die Maschine gebunden) | Regionen in Europa verfügbar, Details prüfen | niedrig bis mittel |
| Railway | PaaS | Hobby 5 USD/Monat inkl. 5 USD Nutzungsguthaben; danach 20 USD pro vCPU, 10 USD pro GB RAM, 0,15 USD pro GB Volume und Monat | Volume (bei Hobby bis 5 GB) | EU-Region prüfen | niedrig |
| Render | PaaS | Starter 7 USD/Monat (512 MB, 0,5 CPU); Disk 0,25 USD pro GB und Monat | Persistent Disk nur bei bezahlten Diensten | Frankfurt verfügbar | niedrig |
| Google Cloud Run | Serverless-Container | Free Tier: 2 Mio. Anfragen, 180.000 vCPU-Sekunden, 360.000 GiB-Sekunden pro Monat; danach nutzungsabhängig | **ungeeignet**: Dateisysteme sind flüchtig oder netzwerkbasiert | EU-Regionen verfügbar | mittel; Kreditkarte nötig |
| Studierenden-Guthaben (GitHub Student Developer Pack) | Guthaben bei Partnern | z. B. 100 USD Azure-Guthaben (ohne Kreditkarte ab 18 Jahren) | je nach gewähltem Azure-Dienst | je nach Dienst | mittel |

Zusätzliche Kosten bei allen öffentlichen Varianten: eine Domain (grob 10 bis 15 € pro Jahr, je nach Endung), HTTPS-Zertifikate sind bei den PaaS-Anbietern enthalten und bei einem VPS z. B. über Let's Encrypt kostenlos, und auf Preise in Euro kommt in Österreich 20 % Umsatzsteuer, wo die Anbieter netto angeben.

### Orientierungswerte pro Monat im Dauerbetrieb

Annahme: 24 Stunden täglich in Betrieb, 0,5 bis 1 GB RAM, 1 GB Datenspeicher, ohne USt und Domain.

| Option | Orientierung pro Monat |
|---|---|
| Fly.io, 1 GB | rund 6,85 USD (Maschine plus 1 GB Volume), Snapshot-Sicherungen werden extra berechnet |
| Railway Hobby | 5 USD Mindestbetrag, Nutzung bei 0,5 GB RAM und geringer CPU-Last vermutlich im Bereich bis ca. 8 USD (Schätzung) |
| Render Starter | rund 7,25 USD (Starter plus 1 GB Disk) |
| Hetzner CAX11 | 5,99 € netto, plus wenige Cent bis ca. 0,50 € für IPv4 |
| Exoscale Tiny | ca. 10,50 USD, jeweils 1 TiB ausgehender Datenverkehr inklusive |
| Raspberry Pi | keine laufenden Plattformkosten, nur Strom und eigener Aufwand |

Die Schätzung für Railway ist nur eine Rechnung aus den Mengenpreisen und nicht gemessen.

---

## 4. Einschätzung je Option

**Lokaler Rechner.** Passt vollständig zur Architektur und zu den Zielen (ADR-002, ADR-006). Kein Betrieb, keine Kosten, keine Datenschutzfragen. Für die Demo die richtige Wahl.

**Eigener Kleinserver.** Die Daten bleiben unter eigener Kontrolle, und es gibt keine Plattformgebühren. Der Zugriff von außen sollte nicht über offene Ports laufen, sondern über ein VPN oder einen Tunnel; ohne Login in der Anwendung (ADR-024) wäre alles andere riskant. Der Aufwand für Wartung und Updates liegt vollständig beim Team. Hardwarepreise schwanken derzeit stark, weil Speicherchips teurer geworden sind; Raspberry Pi hat 2026 mehrfach Preise erhöht, und die Angaben in den Quellen weichen je nach Zeitpunkt voneinander ab.

**Hetzner Cloud.** Sehr günstig und mit Standorten in Deutschland und Finnland. Preise wurden 2026 zweimal erhöht (April und 15. Juni). Laut einem Drittbericht waren die kostenoptimierten Tarife im September und Oktober 2026 zeitweise nicht bestellbar, daher die Verfügbarkeit vor der Planung prüfen. Man betreibt einen eigenen Server, das heißt: Docker, Reverse Proxy mit HTTPS, Firewall, Updates und Backups selbst einrichten.

**Exoscale.** Eigene Zonen in Wien; interessant, wenn der Datenstandort Österreich eine Rolle spielt. Teurer als Hetzner. Gleicher Betriebsaufwand wie ein anderer VPS.

**Fly.io.** Bequem mit Container-Deployments und einem Volume für die SQLite-Datei. Neue Konten haben kein dauerhaftes Gratisangebot; ältere Gratis-Kontingente gelten nur noch für Bestandskunden. Am 1. Oktober 2026 wurde der RAM-Preis von 5 auf 6 USD pro GB erhöht. Ein Volume ist an eine Maschine und eine Region gebunden, deshalb nur eine Instanz.

**Railway.** Einfachste Einrichtung, abgerechnet nach Verbrauch mit 5 USD Mindestbetrag. Der Preis ist eine Untergrenze und keine Obergrenze; die Kosten hängen vom tatsächlichen Verbrauch ab. Ein dauerhaft kostenloser Plan existiert nur mit sehr kleinem Guthaben und kleinem Volume. Vor der Wahl prüfen, ob eine EU-Region verfügbar ist.

**Render.** Frankfurt als Region. Der kostenlose Tarif scheidet aus: Dienste schlafen nach 15 Minuten Inaktivität, und an kostenlose Dienste kann kein Disk angehängt werden, die SQLite-Daten gingen also verloren. Mit einem angehängten Disk lässt sich ein Dienst nicht auf mehrere Instanzen skalieren, und Aktualisierungen laufen nicht unterbrechungsfrei.

**Google Cloud Run.** Großzügiges Gratisvolumen für Anfragen, aber für diese Architektur ungeeignet, weil das Dateisystem der Container nicht dauerhaft ist und SQLite auf netzwerkbasiertem Speicher nicht zuverlässig läuft. Der Einsatz würde einen Wechsel der Datenbank erfordern (ADR-013) und liegt damit außerhalb der aktuellen Entscheidungen.

**Studierenden-Guthaben.** Das GitHub Student Developer Pack enthält laut Drittquellen unter anderem 100 USD Azure-Guthaben. Das DigitalOcean-Angebot (zuvor 200 USD) ist nach diesen Quellen zum 31. Juli 2026 ausgelaufen; ältere Seiten nennen es noch. Ob die Teammitglieder berechtigt sind und welche Angebote aktuell gelten, auf der Seite des Programms prüfen. Guthaben sind zeitlich begrenzt und kein Dauerbetrieb.

---

## 5. Bewertung

Skala: ++ sehr gut, + gut, o mittel, – schwach.

| Kriterium | Lokal | Kleinserver | Hetzner | Exoscale | Fly.io | Railway | Render | Cloud Run |
|---|---|---|---|---|---|---|---|---|
| Kosten | ++ | + | ++ | o | + | + | + | + |
| Passung zu SQLite und Einprozess-Betrieb | ++ | ++ | ++ | ++ | + | + | + | – |
| Datenstandort EU/Österreich | ++ | ++ | + | ++ | o | o | + | o |
| Geringer Betriebsaufwand | ++ | – | o | o | + | ++ | + | o |
| Schutz der Daten vor dem Betreiber | ++ | ++ | o | o | o | o | o | o |
| Eignung für eine private Team-Instanz | – | o | ++ | + | + | + | + | – |

Die Zeile „Schutz der Daten vor dem Betreiber“ bleibt wegen ADR-018 überall außer lokal schwach, solange der Schlüssel beim Betreiber liegt.

---

## 6. Fazit (nicht verbindlich)

| Ziel | Naheliegende Wahl |
|---|---|
| Projekt und Demo | Lokal, wie bereits entschieden |
| Demo aus der Ferne, ohne Hosting aufzubauen | Zugriff über ein VPN auf den eigenen Rechner. Einen Tunnel ins offene Internet nur mit vorgeschalteter Anmeldung nutzen, da die Anwendung selbst keine Authentifizierung hat (ADR-024). |
| Dauerhafte private Team-Instanz, möglichst günstig | Kleiner VPS (Hetzner; Exoscale, wenn Österreich als Standort wichtig ist) mit Docker, Reverse Proxy und HTTPS; Zugang per VPN oder vorgeschaltetem Login |
| Dauerhafte private Team-Instanz, möglichst wenig Aufwand | Fly.io, Railway oder Render (bezahlter Tarif mit Disk) |
| Öffentlicher Betrieb für fremde Personen | Nicht ohne größeren Umbau (Szenario C); eigene Architekturentscheidungen nötig |

---

## 7. Quellen

Preise können sich ändern; maßgeblich sind jeweils die Seiten der Anbieter.

| Thema | Quelle |
|---|---|
| Hetzner, Preisanpassung 15. Juni 2026 | https://docs.hetzner.com/general/infrastructure-and-availability/price-adjustment/ |
| Hetzner, Verfügbarkeit der kostenoptimierten Tarife (Drittquelle) | https://www.bitdoze.com/hetzner-cloud-cost-optimized-plans/ |
| Fly.io, Preisupdate | https://fly.io/pricing-update/ |
| Fly.io, Preisübersicht | https://fly.io/docs/pricing/ |
| Railway, Pläne | https://docs.railway.com/pricing/plans |
| Railway, Verbrauchspreise (Drittquelle) | https://temps.sh/blog/railway-pricing-2026 |
| Render, Preise | https://render.com/pricing |
| Render, Kosten und Disk-Hinweise (Drittquelle) | https://render.com/articles/how-much-does-cloud-application-hosting-cost-for-small-businesses |
| Google Cloud Run, Preise | https://cloud.google.com/run/pricing |
| Exoscale, Preisliste | https://exoscale.com/pricing |
| Exoscale, Zonen | https://community.exoscale.com/platform/dc-zones |
| Exoscale, Preisvergleich (Drittquelle) | https://getdeploying.com/exoscale |
| GitHub Student Developer Pack | https://education.github.com/pack |
| Student Pack, aktuelle Angebote (Drittquelle) | https://capitalandcompute.net/blog/github-student-developer-pack-2026/ |
| Raspberry Pi, Preisentwicklung 2026 (Drittquelle) | https://www.tomshardware.com/raspberry-pi/component-shortages-drive-raspberry-pi-prices-up-by-up-to-23-percent-escalating-lpddr4-lpddr5-costs-trigger-the-third-price-hike-of-the-year |

Nicht in den Quellen belegt und daher als Schätzung oder Allgemeinwissen zu verstehen: Domainpreise, die Dauer eines Studierenden-Guthabens, der Ressourcenbedarf der Anwendung und die Verfügbarkeit von EU-Regionen bei Fly.io und Railway.
