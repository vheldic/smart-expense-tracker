// Gemeinsame Hilfen für Komponententests: PrimeVue wie in main.ts, aber ohne Theme (kein CSS nötig).
// Vue Test Utils: https://test-utils.vuejs.org/api/#global
import PrimeVue from 'primevue/config'
import ToastService from 'primevue/toastservice'
import type { Plugin } from 'vue'
import { flushPromises, type DOMWrapper, type VueWrapper } from '@vue/test-utils'
import { useReferenceData } from '../src/composables/useReferenceData'
import type { Account, Category, ImportFormat } from '../src/api/types'

export const globalConfig = {
  plugins: [[PrimeVue, { theme: 'none' }], ToastService] as [Plugin, ...unknown[]][],
}

export const CATEGORIES: Category[] = [
  { id: 'GROCERIES', label: 'Groceries', kind: 'expense', assignable: true },
  { id: 'RESTAURANTS_CAFES', label: 'Restaurants & Cafés', kind: 'expense', assignable: true },
  { id: 'SHOPPING', label: 'Shopping', kind: 'expense', assignable: true },
  { id: 'INCOME', label: 'Income', kind: 'income', assignable: false },
  { id: 'UNKNOWN', label: 'UNKNOWN', kind: 'unknown', assignable: false },
]

export const GEORGE: ImportFormat = { id: 'george-at', label: 'George', fileTypes: ['csv', 'xlsx'] }

/** Der Referenzdaten-Zustand ist modulweit geteilt (eine Instanz pro Seite) – vor jedem Test neu setzen. */
export function setReferenceData(accounts: Account[], formats: ImportFormat[] = [GEORGE]): void {
  const ref = useReferenceData()
  ref.categories.value = CATEGORIES
  ref.accounts.value = accounts
  ref.importFormats.value = formats
  ref.backendOk.value = true
  ref.loadError.value = null
}

export function buttonByText(wrapper: VueWrapper, text: string): DOMWrapper<HTMLButtonElement> {
  const button = wrapper.findAll('button').find((b) => b.text().includes(text))
  if (!button) throw new Error(`Button „${text}“ nicht gefunden`)
  return button as DOMWrapper<HTMLButtonElement>
}

/** Simuliert die Dateiauswahl im (versteckten) <input type="file">. */
export async function chooseFile(wrapper: VueWrapper, file: File): Promise<void> {
  const input = wrapper.find('input[type="file"]')
  Object.defineProperty(input.element, 'files', { value: [file], configurable: true })
  await input.trigger('change')
}

export { flushPromises }
