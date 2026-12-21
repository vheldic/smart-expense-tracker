// Seite als Ganzes (US-03, US-04): Liste und Summen hängen am selben Filter, Korrektur aktualisiert die Summen,
// eine verspätete ältere Antwort überschreibt keine neuere. Das Backend wird über den API-Client ersetzt.
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { mount } from '@vue/test-utils'
import App from '../src/App.vue'
import { ApiError, api } from '../src/api/client'
import type { CategorySummary, Transaction, TransactionPage, TransactionQuery } from '../src/api/types'
import { CATEGORIES, GEORGE, flushPromises, globalConfig } from './helpers'

const ACCOUNTS = [{ id: 'giro', name: 'Girokonto' }]

function tx(id: string, category: Transaction['category'] = 'UNKNOWN'): Transaction {
  return {
    id, accountId: 'giro', bookingDate: '2026-10-14', amountCents: -2450, counterparty: id, description: 'x',
    category, categorySource: 'auto', importedAt: '2026-12-01T10:00:00Z', updatedAt: '2026-12-01T10:00:00Z',
  }
}

const SUMMARY: CategorySummary = { items: [{ category: 'UNKNOWN', totalCents: 2450, transactionCount: 1 }], totalCents: 2450 }

function stubBackend(page: TransactionPage = { items: [tx('t1')], total: 1 }) {
  vi.spyOn(api, 'health').mockResolvedValue({ status: 'ok' })
  vi.spyOn(api, 'listCategories').mockResolvedValue(CATEGORIES)
  vi.spyOn(api, 'listAccounts').mockResolvedValue(ACCOUNTS)
  vi.spyOn(api, 'listImportFormats').mockResolvedValue([GEORGE])
  return {
    list: vi.spyOn(api, 'listTransactions').mockResolvedValue(page),
    summary: vi.spyOn(api, 'categorySummary').mockResolvedValue(SUMMARY),
  }
}

async function mountApp() {
  const wrapper = mount(App, { global: globalConfig })
  await flushPromises()
  return wrapper
}

/** Filter ohne Seiten-/Sortierparameter – so, wie die Summen ihn bekommen. */
function filterOf(query: TransactionQuery | undefined) {
  if (!query) return undefined
  const { sort: _sort, limit: _limit, offset: _offset, ...filter } = query
  return filter
}

beforeEach(() => vi.restoreAllMocks())
afterEach(() => vi.restoreAllMocks())

describe('App', () => {
  it('lädt beim Start Liste und Summen mit identischem Filter (US-04)', async () => {
    const backend = stubBackend()
    const wrapper = await mountApp()
    expect(backend.list).toHaveBeenCalledTimes(1)
    expect(filterOf(backend.list.mock.calls[0]?.[0])).toEqual(backend.summary.mock.calls[0]?.[0])
    expect(wrapper.text()).toContain('Verbunden · 1 Konto · 1 Transaktionen · Daten lokal verschlüsselt')
  })

  it('Filteränderung lädt beide neu, mit demselben Filter und ab Seite 1', async () => {
    const backend = stubBackend()
    const wrapper = await mountApp()
    const vm = wrapper.vm as unknown as { filters: object; offset: number }
    vm.offset = 50
    vm.filters = { categories: ['UNKNOWN'], accountIds: ['giro'], dateFrom: new Date(2026, 9, 1), dateTo: new Date(2026, 9, 31) }
    await flushPromises()

    const listQuery = backend.list.mock.calls.at(-1)?.[0]
    const summaryFilter = backend.summary.mock.calls.at(-1)?.[0]
    expect(summaryFilter).toEqual({ categories: ['UNKNOWN'], accountIds: ['giro'], dateFrom: '2026-10-01', dateTo: '2026-10-31' })
    expect(filterOf(listQuery)).toEqual(summaryFilter)
    expect(listQuery?.offset).toBe(0)
  })

  it('Kategorie-Korrektur ersetzt die Zeile und holt die Summen neu (US-03 „sofort sichtbar“)', async () => {
    const backend = stubBackend()
    vi.spyOn(api, 'updateCategory').mockResolvedValue({ ...tx('t1', 'RESTAURANTS_CAFES'), categorySource: 'manual' })
    const wrapper = await mountApp()
    const summaryCalls = backend.summary.mock.calls.length

    const vm = wrapper.vm as unknown as { onChangeCategory: (t: Transaction, c: string) => Promise<void> }
    await vm.onChangeCategory(tx('t1'), 'RESTAURANTS_CAFES')
    await flushPromises()

    expect(api.updateCategory).toHaveBeenCalledWith('t1', { category: 'RESTAURANTS_CAFES' })
    expect(backend.summary.mock.calls.length).toBe(summaryCalls + 1)
    expect(wrapper.text()).toContain('manuell')
  })

  it('eine verspätete ältere Antwort überschreibt die neuere nicht', async () => {
    const backend = stubBackend()
    const wrapper = await mountApp()
    let answerOld: (page: TransactionPage) => void = () => {}
    backend.list
      .mockImplementationOnce(() => new Promise((resolve) => { answerOld = resolve })) // alt, langsam
      .mockResolvedValueOnce({ items: [tx('neu')], total: 1 }) // neu, schnell
    const vm = wrapper.vm as unknown as { filters: object }
    vm.filters = { categories: ['GROCERIES'], accountIds: [], dateFrom: null, dateTo: null }
    await flushPromises()
    vm.filters = { categories: ['SHOPPING'], accountIds: [], dateFrom: null, dateTo: null }
    await flushPromises()
    answerOld({ items: [tx('alt')], total: 1 })
    await flushPromises()

    expect(wrapper.text()).toContain('neu')
    expect(wrapper.text()).not.toContain('alt')
  })

  it('ohne Daten erscheint die Anleitung statt einer leeren Tabelle', async () => {
    stubBackend({ items: [], total: 0 })
    const wrapper = await mountApp()
    expect(wrapper.text()).toContain('Noch keine Transaktionen')
  })

  it('Backend nicht erreichbar → Meldung und „Erneut versuchen“', async () => {
    vi.spyOn(api, 'health').mockRejectedValue(
      new ApiError(0, { code: 'NETWORK_ERROR', detail: 'Das Backend ist nicht erreichbar. Läuft die Anwendung?' }),
    )
    const wrapper = await mountApp()
    expect(wrapper.text()).toContain('Backend nicht erreichbar')
    expect(wrapper.text()).toContain('Erneut versuchen')
  })
})
