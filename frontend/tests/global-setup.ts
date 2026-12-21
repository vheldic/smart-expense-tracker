// Läuft einmal im Hauptprozess, bevor Vitest die Test-Prozesse startet; diese erben die Umgebung.
// Zeitzone westlich von UTC: Würde ein Datum wie „2026-10-14“ als UTC-Mitternacht gelesen (new Date(iso)),
// zeigte die Oberfläche hier den 13.10. – genau diesen Fehler sollen die Datumstests aufdecken.
// Auf Rechnern und CI-Servern in UTC bliebe er sonst unsichtbar.

// Node-Typen (@types/node) sind bewusst nicht installiert; für diese eine Zeile genügt die Deklaration.
declare const process: { env: Record<string, string | undefined> }

export default function setup(): void {
  process.env.TZ = 'America/New_York'
}
