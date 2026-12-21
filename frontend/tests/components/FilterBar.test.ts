// Filterleiste (US-04): „Nur nicht erkannte“ (Arbeitsablauf zu US-03), Zurücksetzen, Zeitraum von ≤ bis.
// Phase 4: In der ersten Messung die Datei mit der geringsten Abdeckung (59 % der Zeilen).
import { beforeEach, describe, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'
import DatePicker from 'primevue/datepicker'
import MultiSelect from 'primevue/multiselect'
import FilterBar, { type FilterState } from '../../src/components/FilterBar.vue'
import { buttonByText, globalConfig, setReferenceData } from '../helpers'

const EMPTY: FilterState = { categories: [], accountIds: [], dateFrom: null, dateTo: null }

function mountBar(filters: FilterState) {
  return mount(FilterBar, { props: { modelValue: filters }, global: globalConfig })
}

/** Letzter Wert, den die Komponente über v-model gemeldet hat. */
function lastModel(wrapper: ReturnType<typeof mountBar>): FilterState | undefined {
  return wrapper.emitted('update:modelValue')?.at(-1)?.[0] as FilterState | undefined
}

beforeEach(() => setReferenceData([{ id: 'giro', name: 'Girokonto' }, { id: 'card', name: 'Kreditkarte' }]))

describe('FilterBar', () => {
  it('„Nur nicht erkannte“ setzt den Kategorie-Filter auf UNKNOWN und lässt die übrigen Filter stehen', async () => {
    const wrapper = mountBar({ ...EMPTY, accountIds: ['giro'], categories: ['GROCERIES'] })
    await buttonByText(wrapper, 'Nur nicht erkannte').trigger('click')
    expect(lastModel(wrapper)).toEqual({ ...EMPTY, accountIds: ['giro'], categories: ['UNKNOWN'] })
  })

  it('„Zurücksetzen“ ist ohne aktiven Filter gesperrt und leert sonst alle Filter', async () => {
    expect(buttonByText(mountBar(EMPTY), 'Zurücksetzen').element.disabled).toBe(true)

    const active = { categories: ['SHOPPING' as const], accountIds: ['card'], dateFrom: new Date(2026, 9, 1), dateTo: null }
    const wrapper = mountBar(active)
    await buttonByText(wrapper, 'Zurücksetzen').trigger('click')
    expect(lastModel(wrapper)).toEqual(EMPTY)
  })

  it('Auswahl mehrerer Kategorien und Konten wird unverändert weitergegeben', () => {
    const wrapper = mountBar(EMPTY)
    const [categories, accounts] = wrapper.findAllComponents(MultiSelect)
    categories?.vm.$emit('update:modelValue', ['GROCERIES', 'SHOPPING'])
    expect(lastModel(wrapper)?.categories).toEqual(['GROCERIES', 'SHOPPING'])
    accounts?.vm.$emit('update:modelValue', ['giro', 'card'])
    expect(lastModel(wrapper)?.accountIds).toEqual(['giro', 'card'])
  })

  it('Zeitraum: „Von“ darf nicht nach „Bis“ liegen (Auswahl im Kalender begrenzt)', () => {
    const from = new Date(2026, 9, 1)
    const to = new Date(2026, 9, 31)
    const [fromPicker, toPicker] = mountBar({ ...EMPTY, dateFrom: from, dateTo: to }).findAllComponents(DatePicker)
    expect(fromPicker?.props('maxDate')).toEqual(to)
    expect(toPicker?.props('minDate')).toEqual(from)
  })

  it('geleertes Datum (Kalender „Leeren“) wird zu „kein Filter“', () => {
    const wrapper = mountBar({ ...EMPTY, dateFrom: new Date(2026, 9, 1) })
    wrapper.findAllComponents(DatePicker)[0]?.vm.$emit('update:modelValue', null)
    expect(lastModel(wrapper)?.dateFrom).toBeNull()
  })
})
