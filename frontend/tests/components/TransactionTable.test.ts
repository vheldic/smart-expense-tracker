// Transaktionstabelle (US-03, US-04): Anzeige, Hervorhebung von UNKNOWN, Korrektur löst genau ein Ereignis aus.
import { beforeEach, describe, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'
import Select from 'primevue/select'
import TransactionTable from '../../src/components/TransactionTable.vue'
import type { Transaction } from '../../src/api/types'
import { globalConfig, setReferenceData } from '../helpers'

function tx(id: string, category: Transaction['category'], amountCents: number): Transaction {
  return {
    id,
    accountId: 'giro',
    bookingDate: '2026-10-14',
    amountCents,
    counterparty: id === 't1' ? 'FIGLMUELLER' : null,
    description: 'POS 24,50 AT K1 14.10.',
    category,
    categorySource: category === 'UNKNOWN' ? 'auto' : 'rule',
    importedAt: '2026-12-01T10:00:00Z',
    updatedAt: '2026-12-01T10:00:00Z',
  }
}

const ITEMS = [tx('t1', 'UNKNOWN', -2450), tx('t2', 'GROCERIES', -1299)]

function mountTable(pendingIds: Set<string> = new Set()) {
  return mount(TransactionTable, {
    props: { items: ITEMS, total: 2, loading: false, offset: 0, limit: 50, sort: '-bookingDate', pendingIds },
    global: globalConfig,
  })
}

beforeEach(() => setReferenceData([{ id: 'giro', name: 'Girokonto' }]))

describe('TransactionTable', () => {
  it('zeigt Datum ohne Zeitzonenverschiebung, Konto, Betrag und hebt UNKNOWN hervor', () => {
    const wrapper = mountTable()
    const rows = wrapper.findAll('tbody tr')
    expect(rows).toHaveLength(2)
    expect(rows[0]?.text()).toContain('14.10.2026')
    expect(rows[0]?.text()).toContain('Girokonto')
    expect(rows[0]?.text()).toContain('FIGLMUELLER')
    expect(rows[0]?.classes()).toContain('row-unknown')
    expect(rows[1]?.classes()).not.toContain('row-unknown')
    expect(rows[1]?.text()).toContain('–') // ohne Partnername
  })

  it('Korrektur auf eine andere Kategorie meldet genau eine Änderung (US-03)', async () => {
    const wrapper = mountTable()
    const select = wrapper.findAllComponents(Select)[0]
    select?.vm.$emit('update:modelValue', 'RESTAURANTS_CAFES')
    expect(wrapper.emitted('changeCategory')).toEqual([[ITEMS[0], 'RESTAURANTS_CAFES']])
  })

  it('dieselbe Kategorie oder Leeren löst keine Änderung aus', async () => {
    const wrapper = mountTable()
    const select = wrapper.findAllComponents(Select)[1]
    select?.vm.$emit('update:modelValue', 'GROCERIES')
    select?.vm.$emit('update:modelValue', null)
    expect(wrapper.emitted('changeCategory')).toBeUndefined()
  })

  it('bietet nur die zuweisbaren Kategorien an, nicht INCOME/UNKNOWN', () => {
    const wrapper = mountTable()
    const options = wrapper.findAllComponents(Select)[0]?.props('options') as { id: string }[]
    expect(options.map((o) => o.id)).toEqual(['GROCERIES', 'RESTAURANTS_CAFES', 'SHOPPING'])
  })

  it('während eine Änderung gespeichert wird, ist die Auswahl der Zeile gesperrt', () => {
    const wrapper = mountTable(new Set(['t1']))
    const selects = wrapper.findAllComponents(Select)
    expect(selects[0]?.props('disabled')).toBe(true)
    expect(selects[1]?.props('disabled')).toBe(false)
  })
})
