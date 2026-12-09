// Reine Anzeige-Hilfen. Keine Fachlogik: Beträge werden nur formatiert, nie verrechnet.
// Intl.NumberFormat: https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Intl/NumberFormat

import type { CategorySource } from './api/types'

const currency = new Intl.NumberFormat('de-AT', { style: 'currency', currency: 'EUR' })
const dateFormat = new Intl.DateTimeFormat('de-AT', { day: '2-digit', month: '2-digit', year: 'numeric' })
const integer = new Intl.NumberFormat('de-AT')

/** Cent → „-12,99 €“. Division nur für die Anzeige. */
export function formatCents(cents: number): string {
  return currency.format(cents / 100)
}

export function formatCount(n: number): string {
  return integer.format(n)
}

/**
 * „2026-10-14“ → „14.10.2026“. Das Datum wird als lokales Datum erzeugt,
 * damit keine Zeitzonenverschiebung (UTC-Mitternacht) einen Tag verschiebt.
 */
export function formatIsoDate(iso: string): string {
  const d = parseIsoDate(iso)
  return d ? dateFormat.format(d) : iso
}

export function parseIsoDate(iso: string): Date | null {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso)
  if (!m) return null
  return new Date(Number(m[1]), Number(m[2]) - 1, Number(m[3]))
}

/** Lokales Date (z. B. aus dem DatePicker) → „YYYY-MM-DD“, ohne toISOString (UTC-Falle). */
export function toIsoDate(date: Date): string {
  const y = String(date.getFullYear()).padStart(4, '0')
  const m = String(date.getMonth() + 1).padStart(2, '0')
  const d = String(date.getDate()).padStart(2, '0')
  return `${y}-${m}-${d}`
}

export const SOURCE_LABELS: Record<CategorySource, string> = {
  manual: 'manuell',
  rule: 'Regel',
  auto: 'auto',
}

/** Feldnamen aus `errors[].field` für Zeilenfehler beim Import. */
const FIELD_LABELS: Record<string, string> = {
  amount: 'Betrag',
  amountCents: 'Betrag',
  date: 'Datum',
  bookingDate: 'Datum',
  description: 'Buchungstext',
  text: 'Partner/Buchungstext',
  counterparty: 'Partner',
  currency: 'Währung',
  category: 'Kategorie',
  name: 'Name',
  file: 'Datei',
}

export function fieldLabel(field: string | null | undefined): string | null {
  if (!field) return null
  return FIELD_LABELS[field] ?? field
}
