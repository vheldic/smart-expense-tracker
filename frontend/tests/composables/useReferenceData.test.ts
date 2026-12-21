// Referenzdaten (src/composables/useReferenceData.ts): Kontoreihenfolge, Beschriftungen, Backend-Status.
import { afterEach, describe, expect, it, vi } from 'vitest'
import { ApiError, api } from '../../src/api/client'
import { useReferenceData } from '../../src/composables/useReferenceData'
import { setReferenceData } from '../helpers'

afterEach(() => vi.restoreAllMocks())

describe('useReferenceData', () => {
  it('neues Konto steht dort, wo es nach dem Neuladen auch steht (Anlagereihenfolge wie GET /accounts)', () => {
    // Phase 4, Review R6: Vorher wurde nach dem Anlegen alphabetisch sortiert, nach dem Neuladen nicht –
    // die Reihenfolge im Auswahlfeld sprang.
    setReferenceData([{ id: '1', name: 'Zahlkonto' }])
    const { accounts, addAccount } = useReferenceData()
    addAccount({ id: '2', name: 'Anlagekonto' })
    expect(accounts.value.map((a) => a.name)).toEqual(['Zahlkonto', 'Anlagekonto'])
  })

  it('unbekannte IDs werden lesbar statt leer angezeigt', () => {
    setReferenceData([{ id: '1', name: 'Giro' }])
    const { categoryLabel, accountName } = useReferenceData()
    expect(categoryLabel('GROCERIES')).toBe('Groceries')
    expect(categoryLabel('NEU')).toBe('NEU')
    expect(accountName('1')).toBe('Giro')
    expect(accountName('weg')).toBe('Unbekanntes Konto')
  })

  it.each([
    [new ApiError(0, { code: 'NETWORK_ERROR', detail: 'nicht erreichbar' }), false],
    [new ApiError(500, { code: 'INTERNAL_ERROR', detail: 'Fehler' }), false],
    [new ApiError(400, { code: 'HOST_NOT_ALLOWED', detail: 'Host' }), null],
  ])('Fehler beim Start setzt den Backend-Status passend (%#)', async (error, expected) => {
    setReferenceData([])
    const state = useReferenceData()
    state.backendOk.value = null
    vi.spyOn(api, 'health').mockRejectedValue(error)
    await state.loadAll()
    expect(state.backendOk.value).toBe(expected)
    expect(state.loadError.value?.code).toBe(error.code)
    expect(state.loading.value).toBe(false)
  })
})
