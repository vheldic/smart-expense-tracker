// Referenzdaten (Kategorien, Konten, Importformate) und Backend-Status.
// Eine gemeinsame Instanz für die ganze Seite; Vue-Standardmittel statt Pinia (ADR-011).

import { computed, ref } from 'vue'
import { api, toApiError, type ApiError } from '../api/client'
import type { Account, Category, CategoryId, ImportFormat } from '../api/types'

const categories = ref<Category[]>([])
const accounts = ref<Account[]>([])
const importFormats = ref<ImportFormat[]>([])
const backendOk = ref<boolean | null>(null)
const loadError = ref<ApiError | null>(null)
const loading = ref(false)

const categoryLabels = computed(() => {
  const map = new Map<string, string>()
  for (const c of categories.value) map.set(c.id, c.label)
  return map
})

const accountNames = computed(() => {
  const map = new Map<string, string>()
  for (const a of accounts.value) map.set(a.id, a.name)
  return map
})

const assignableCategories = computed(() => categories.value.filter((c) => c.assignable))

function categoryLabel(id: CategoryId | string): string {
  return categoryLabels.value.get(id) ?? id
}

function accountName(id: string): string {
  return accountNames.value.get(id) ?? 'Unbekanntes Konto'
}

async function loadAccounts(): Promise<void> {
  accounts.value = await api.listAccounts()
}

async function loadAll(): Promise<void> {
  loading.value = true
  loadError.value = null
  try {
    await api.health()
    backendOk.value = true
    const [cats, accs, formats] = await Promise.all([
      api.listCategories(),
      api.listAccounts(),
      api.listImportFormats(),
    ])
    categories.value = cats
    accounts.value = accs
    importFormats.value = formats
  } catch (e) {
    const err = toApiError(e)
    if (err.code === 'NETWORK_ERROR' || err.status >= 500 || err.status === 0) backendOk.value = false
    loadError.value = err
  } finally {
    loading.value = false
  }
}

/** Hängt ein neues Konto an. Reihenfolge wie GET /accounts (Anlagereihenfolge), damit sie nach dem Neuladen
 * gleich bleibt (Phase 4, Review R6: vorher alphabetisch sortiert, nach dem Neuladen nicht). */
function addAccount(account: Account): void {
  accounts.value = [...accounts.value, account]
}

export function useReferenceData() {
  return {
    categories,
    accounts,
    importFormats,
    assignableCategories,
    backendOk,
    loadError,
    loading,
    categoryLabel,
    accountName,
    loadAll,
    loadAccounts,
    addAccount,
  }
}
