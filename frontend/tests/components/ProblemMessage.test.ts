// Fehleranzeige (NFR4: Fehler in verständlicher Sprache). Regression für Fehler G4 aus Phase 3.
import { describe, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'
import ProblemMessage from '../../src/components/ProblemMessage.vue'
import { ApiError } from '../../src/api/client'
import { globalConfig } from '../helpers'

function invalidRows(count: number): ApiError {
  return new ApiError(422, {
    code: 'IMPORT_INVALID_ROWS',
    detail: `Die Datei enthält ${count} fehlerhafte Zeilen. Es wurden keine Daten übernommen.`,
    errors: Array.from({ length: count }, (_, i) => ({ row: i + 2, field: 'amount', message: `Fehler ${i + 2}` })),
  })
}

describe('ProblemMessage', () => {
  it('zeigt Meldung und Zeilenfehler mit deutscher Feldbeschriftung (Demo-Schritt 8, Fehler G4)', () => {
    const error = new ApiError(422, {
      code: 'IMPORT_INVALID_ROWS',
      detail: 'Die Datei enthält 3 fehlerhafte Zeilen. Es wurden keine Daten übernommen.',
      errors: [
        { row: 4, field: 'amount', message: '„12,3x“ ist kein gültiger Betrag.' },
        { row: 6, field: 'date', message: '„31.02.2026“ ist kein gültiges Datum.' },
        { row: 8, field: 'text', message: 'Weder Partnername noch Buchungstext ist ausgefüllt.' },
      ],
    })
    const wrapper = mount(ProblemMessage, { props: { error }, global: globalConfig })
    expect(wrapper.text()).toContain('Es wurden keine Daten übernommen.')
    expect(wrapper.findAll('li').map((li) => li.text())).toEqual([
      'Zeile 4 – Betrag: „12,3x“ ist kein gültiger Betrag.',
      'Zeile 6 – Datum: „31.02.2026“ ist kein gültiges Datum.',
      'Zeile 8 – Partner/Buchungstext: Weder Partnername noch Buchungstext ist ausgefüllt.',
    ])
    expect(wrapper.text()).not.toMatch(/\btext:/) // kein internes Feld wie vor Fix G4
  })

  it('kürzt lange Fehlerlisten und nennt die Zahl der übrigen', () => {
    const wrapper = mount(ProblemMessage, { props: { error: invalidRows(25), maxRows: 20 }, global: globalConfig })
    expect(wrapper.findAll('li')).toHaveLength(20)
    expect(wrapper.text()).toContain('… und 5 weitere')
  })

  it('Fehler ohne Zeile und Feld zeigt nur die Meldung', () => {
    const error = new ApiError(415, { code: 'IMPORT_UNSUPPORTED_FILE_TYPE', detail: 'Der Dateityp „.pdf“ wird nicht unterstützt.' })
    const wrapper = mount(ProblemMessage, { props: { error }, global: globalConfig })
    expect(wrapper.find('ul').exists()).toBe(false)
    expect(wrapper.text()).toContain('„.pdf“')
  })

  it('zeigt Serverdaten nur als Text, nie als HTML (XSS über Dateiinhalt)', () => {
    const payload = '<img src=x onerror="alert(1)">'
    const error = new ApiError(422, {
      code: 'IMPORT_INVALID_ROWS',
      detail: payload,
      errors: [{ row: 2, field: payload, message: payload }],
    })
    const wrapper = mount(ProblemMessage, { props: { error }, global: globalConfig })
    expect(wrapper.find('img').exists()).toBe(false)
    expect(wrapper.text()).toContain(payload)
  })
})
