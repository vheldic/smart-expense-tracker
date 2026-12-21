// Importbereich (US-01, NFR4): Kontovorauswahl, Freigabe des Buttons, Ergebnis- und Fehleranzeige.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { mount } from '@vue/test-utils'
import ImportPanel from '../../src/components/ImportPanel.vue'
import { ApiError, api } from '../../src/api/client'
import { buttonByText, chooseFile, flushPromises, globalConfig, setReferenceData } from '../helpers'

const GIRO = { id: 'giro', name: 'Girokonto' }
const CARD = { id: 'card', name: 'Kreditkarte' }
const FILE = new File(['Buchungsdatum;Betrag'], 'george-girokonto-2026-10.csv', { type: 'text/csv' })

function mountPanel() {
  return mount(ImportPanel, { global: globalConfig })
}

beforeEach(() => setReferenceData([GIRO]))
afterEach(() => vi.restoreAllMocks())

describe('ImportPanel', () => {
  it('mit genau einem Konto: Datei wählen + „Importieren“ genügt (NFR4, 3 Klicks inkl. Dateidialog)', async () => {
    const importFile = vi.spyOn(api, 'importFile').mockResolvedValue({
      received: 60, imported: 60, skippedDuplicates: 0, unknown: 4,
    })
    const wrapper = mountPanel()
    expect(buttonByText(wrapper, 'Importieren').element.disabled).toBe(true) // noch keine Datei

    await chooseFile(wrapper, FILE)
    expect(wrapper.text()).toContain('george-girokonto-2026-10.csv')
    await buttonByText(wrapper, 'Importieren').trigger('click')
    await flushPromises()

    expect(importFile).toHaveBeenCalledWith('giro', FILE, 'george-at') // Konto vorausgewählt, Format automatisch
    expect(wrapper.text()).toContain(
      'Import abgeschlossen: 60 empfangen · 60 importiert · 0 Duplikate übersprungen · 4 unbekannt',
    )
    expect(wrapper.emitted('imported')).toHaveLength(1)
    expect(wrapper.text()).toContain('Keine Datei gewählt') // Auswahl zurückgesetzt für den nächsten Auszug
  })

  it('mit mehreren Konten ist kein Konto vorausgewählt – Import erst nach Kontowahl (NFR4 nur teilweise erfüllt)', async () => {
    setReferenceData([GIRO, CARD])
    const wrapper = mountPanel()
    await chooseFile(wrapper, FILE)
    expect(buttonByText(wrapper, 'Importieren').element.disabled).toBe(true)
  })

  it('Fehler des Backends wird angezeigt, die Datei bleibt für einen neuen Versuch gewählt', async () => {
    vi.spyOn(api, 'importFile').mockRejectedValue(
      new ApiError(422, {
        code: 'IMPORT_MISSING_COLUMNS',
        detail: 'In der Datei fehlt die Pflichtspalte „Betrag“. Es wurden keine Daten übernommen.',
      }),
    )
    const wrapper = mountPanel()
    await chooseFile(wrapper, FILE)
    await buttonByText(wrapper, 'Importieren').trigger('click')
    await flushPromises()

    expect(wrapper.text()).toContain('fehlt die Pflichtspalte „Betrag“')
    expect(wrapper.text()).not.toContain('Import abgeschlossen')
    expect(wrapper.emitted('imported')).toBeUndefined()
    expect(buttonByText(wrapper, 'Importieren').element.disabled).toBe(false)
  })

  it('während des Imports ist ein zweiter Klick wirkungslos (kein doppelter Upload)', async () => {
    let finish: (value: { received: number; imported: number; skippedDuplicates: number; unknown: number }) => void =
      () => {}
    const importFile = vi.spyOn(api, 'importFile').mockImplementation(
      () => new Promise((resolve) => { finish = resolve }),
    )
    const wrapper = mountPanel()
    await chooseFile(wrapper, FILE)
    await buttonByText(wrapper, 'Importieren').trigger('click')
    await buttonByText(wrapper, 'Importieren').trigger('click')
    finish({ received: 1, imported: 1, skippedDuplicates: 0, unknown: 0 })
    await flushPromises()
    expect(importFile).toHaveBeenCalledTimes(1)
  })

  it('Dateiauswahl bietet nur die Endungen der Formate an', () => {
    const wrapper = mountPanel()
    expect(wrapper.find('input[type="file"]').attributes('accept')).toBe('.csv,.xlsx')
  })
})
