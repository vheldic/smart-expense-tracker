// Anzeige-Hilfen (src/format.ts): Beträge, Datum, Feldnamen in Fehlermeldungen.
import { describe, expect, it } from 'vitest'
import { fieldLabel, formatCents, formatCount, formatIsoDate, parseIsoDate, toIsoDate } from '../src/format'

// Welches Leerzeichen Intl einsetzt (U+00A0 oder schmales U+202F), hängt von der ICU-Version ab:
// Node 22 liefert U+00A0, Chrome zeigte laut Agent-G-Log U+202F. Verglichen wird daher ohne diesen Unterschied.
const plain = (text: string): string => text.replace(/[\u00a0\u202f]/g, ' ')

describe('formatCents – Beträge kommen als ganze Cent (CLAUDE.md Regel 4)', () => {
  it.each([
    [-1299, '-€ 12,99'],
    [123456, '€ 1.234,56'],
    [0, '€ 0,00'],
    [-249005, '-€ 2.490,05'], // Summe „Gesamt“ aus dem Demo-Szenario (README)
    [1, '€ 0,01'],
  ])('%i Cent → %s', (cents, expected) => {
    expect(plain(formatCents(cents))).toBe(expected)
  })
})

describe('Datum ohne Zeitzonenverschiebung', () => {
  it('Tests laufen wirklich in einer Zeitzone westlich von UTC (sonst wäre der nächste Test wirkungslos)', () => {
    expect(Intl.DateTimeFormat().resolvedOptions().timeZone).toBe('America/New_York')
  })

  it('formatIsoDate zeigt den Buchungstag, nicht den Vortag', () => {
    // new Date('2026-10-14') wäre UTC-Mitternacht und in New York noch der 13.10.
    expect(formatIsoDate('2026-10-14')).toBe('14.10.2026')
    expect(formatIsoDate('2026-01-01')).toBe('01.01.2026')
  })

  it('toIsoDate nimmt den lokalen Kalendertag, auch spät am Abend', () => {
    // toISOString() würde 23:30 Ortszeit in den nächsten UTC-Tag schieben.
    expect(toIsoDate(new Date(2026, 9, 31, 23, 30))).toBe('2026-10-31')
    expect(toIsoDate(new Date(2026, 0, 5))).toBe('2026-01-05')
  })

  it('Rundreise DatePicker → API → Anzeige bleibt beim selben Tag (Zeitumstellung 25.10.)', () => {
    const picked = new Date(2026, 9, 25) // Tag der Zeitumstellung in Europa
    expect(formatIsoDate(toIsoDate(picked))).toBe('25.10.2026')
  })

  it.each(['', '14.10.2026', '2026-1-4', '2026-10-14T00:00:00Z'])('parseIsoDate(%j) → null', (value) => {
    expect(parseIsoDate(value)).toBeNull()
  })

  it('ungültiges Datum wird unverändert angezeigt statt „Invalid Date“', () => {
    expect(formatIsoDate('kaputt')).toBe('kaputt')
  })
})

describe('fieldLabel – Feldnamen aus Zeilenfehlern des Imports (NFR4)', () => {
  // Feldnamen, die der Parser im Backend meldet (adapters/outbound/parsing/mapped_file_parser.py, _parse_record).
  // Fehler G4 (Phase 3): „text“ fehlte und wurde roh angezeigt.
  it.each([
    ['date', 'Datum'],
    ['amount', 'Betrag'],
    ['text', 'Partner/Buchungstext'],
  ])('Backend-Feld %s → %s', (field, label) => {
    expect(fieldLabel(field)).toBe(label)
  })

  it('unbekannte Felder (z. B. Spaltenüberschrift „Währung“) bleiben lesbar', () => {
    expect(fieldLabel('Währung')).toBe('Währung')
  })

  it.each([null, undefined, ''])('kein Feld (%j) → keine Beschriftung', (field) => {
    expect(fieldLabel(field)).toBeNull()
  })
})

describe('formatCount', () => {
  it('gruppiert Tausender nach österreichischer Schreibweise (Leerzeichen statt Punkt)', () => {
    expect(plain(formatCount(1000))).toBe('1 000')
    expect(formatCount(85)).toBe('85')
  })
})
