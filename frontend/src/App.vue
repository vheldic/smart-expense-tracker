<script setup lang="ts">
// Einzige Seite der Anwendung: Import, Filter, Summen, Transaktionen.
// Zustand mit Vue-Standardmitteln (ref/computed/watch), kein Router, kein Pinia (ADR-011).
import { computed, onMounted, ref, watch } from 'vue'
import Card from 'primevue/card'
import Button from 'primevue/button'
import Message from 'primevue/message'
import Toast from 'primevue/toast'
import { useToast } from 'primevue/usetoast'
import ImportPanel from './components/ImportPanel.vue'
import FilterBar, { type FilterState } from './components/FilterBar.vue'
import CategorySummaryCard from './components/CategorySummary.vue'
import TransactionTable from './components/TransactionTable.vue'
import ProblemMessage from './components/ProblemMessage.vue'
import { api, toApiError, type ApiError } from './api/client'
import type {
  CategoryId,
  CategorySummary,
  Transaction,
  TransactionFilter,
  TransactionSort,
} from './api/types'
import { useReferenceData } from './composables/useReferenceData'
import { formatCount, toIsoDate } from './format'

const toast = useToast()
const { backendOk, loadError, loadAll, accounts, categoryLabel, loading: refLoading } = useReferenceData()

// --- Filter (gemeinsam für Liste und Summen, damit beides immer zusammenpasst) ---
const filters = ref<FilterState>({ categories: [], accountIds: [], dateFrom: null, dateTo: null })

const apiFilter = computed<TransactionFilter>(() => ({
  categories: filters.value.categories.length ? filters.value.categories : undefined,
  accountIds: filters.value.accountIds.length ? filters.value.accountIds : undefined,
  dateFrom: filters.value.dateFrom ? toIsoDate(filters.value.dateFrom) : undefined,
  dateTo: filters.value.dateTo ? toIsoDate(filters.value.dateTo) : undefined,
}))

const filtersActive = computed(
  () =>
    !!apiFilter.value.categories ||
    !!apiFilter.value.accountIds ||
    !!apiFilter.value.dateFrom ||
    !!apiFilter.value.dateTo,
)

// --- Transaktionen ---
const items = ref<Transaction[]>([])
const total = ref(0)
const offset = ref(0)
const limit = ref(50)
const sort = ref<TransactionSort>('-bookingDate')
const txLoading = ref(false)
const txError = ref<ApiError | null>(null)
const pendingIds = ref<Set<string>>(new Set())
/** Gesamtzahl ohne Filter; steuert den leeren Zustand („noch keine Daten“). */
const hasAnyData = ref<boolean | null>(null)

// --- Summen ---
const summary = ref<CategorySummary | null>(null)
const summaryLoading = ref(false)
const summaryError = ref<ApiError | null>(null)

// Laufnummern verhindern, dass eine ältere, langsamere Antwort eine neuere überschreibt.
let txSeq = 0
let summarySeq = 0

async function loadTransactions(): Promise<void> {
  const seq = ++txSeq
  txLoading.value = true
  txError.value = null
  try {
    const page = await api.listTransactions({
      ...apiFilter.value,
      sort: sort.value,
      limit: limit.value,
      offset: offset.value,
    })
    if (seq !== txSeq) return
    items.value = page.items
    total.value = page.total
    if (!filtersActive.value) hasAnyData.value = page.total > 0
    else if (page.total > 0) hasAnyData.value = true
  } catch (e) {
    if (seq !== txSeq) return
    txError.value = toApiError(e)
  } finally {
    if (seq === txSeq) txLoading.value = false
  }
}

async function loadSummary(): Promise<void> {
  const seq = ++summarySeq
  summaryLoading.value = true
  summaryError.value = null
  try {
    const result = await api.categorySummary(apiFilter.value)
    if (seq !== summarySeq) return
    summary.value = result
  } catch (e) {
    if (seq !== summarySeq) return
    summaryError.value = toApiError(e)
  } finally {
    if (seq === summarySeq) summaryLoading.value = false
  }
}

function reloadAll(): void {
  void loadTransactions()
  void loadSummary()
}

// Filteränderung → erste Seite, Liste und Summen neu laden.
watch(apiFilter, () => {
  offset.value = 0
  reloadAll()
})

function onPage(newOffset: number, newLimit: number): void {
  offset.value = newOffset
  limit.value = newLimit
  void loadTransactions()
}

function onSort(newSort: TransactionSort): void {
  sort.value = newSort
  offset.value = 0
  void loadTransactions()
}

function onImported(): void {
  offset.value = 0
  reloadAll()
}

async function onChangeCategory(tx: Transaction, category: CategoryId): Promise<void> {
  pendingIds.value = new Set(pendingIds.value).add(tx.id)
  try {
    const updated = await api.updateCategory(tx.id, { category })
    // Zeile an Ort und Stelle ersetzen (bleibt sichtbar, auch wenn sie nicht mehr zum Filter passt,
    // damit die Korrektur nachvollziehbar ist); Summen neu vom Backend holen.
    items.value = items.value.map((t) => (t.id === updated.id ? updated : t))
    void loadSummary()
    toast.add({
      severity: 'success',
      summary: 'Kategorie geändert',
      detail: `Neu: ${categoryLabel(updated.category)}`,
      life: 2500,
    })
  } catch (e) {
    const err = toApiError(e)
    toast.add({ severity: 'error', summary: 'Änderung fehlgeschlagen', detail: err.detail, life: 6000 })
  } finally {
    const next = new Set(pendingIds.value)
    next.delete(tx.id)
    pendingIds.value = next
  }
}

async function start(): Promise<void> {
  await loadAll()
  if (backendOk.value) reloadAll()
}

onMounted(start)

const statusText = computed(() => {
  if (refLoading.value && backendOk.value === null) return 'Verbinde mit dem Backend …'
  if (backendOk.value === false) return 'Backend nicht erreichbar'
  if (backendOk.value === null) return ''
  const konten = accounts.value.length === 1 ? '1 Konto' : `${formatCount(accounts.value.length)} Konten`
  const tx = `${formatCount(total.value)} Transaktionen${filtersActive.value ? ' (gefiltert)' : ''}`
  return `Verbunden · ${konten} · ${tx} · Daten lokal verschlüsselt`
})

const showEmptyState = computed(() => backendOk.value === true && hasAnyData.value === false)
</script>

<template>
  <Toast position="top-right" />
  <div class="layout">
    <header class="app-header">
      <div class="brand">
        <i class="pi pi-wallet" aria-hidden="true" />
        <h1>Smart Expense Tracker</h1>
      </div>
      <div class="status" :class="{ error: backendOk === false, ok: backendOk === true }">
        <i
          class="pi"
          :class="backendOk === false ? 'pi-times-circle' : backendOk ? 'pi-check-circle' : 'pi-spin pi-spinner'"
          aria-hidden="true"
        />
        <span>{{ statusText }}</span>
      </div>
    </header>

    <main class="content">
      <template v-if="backendOk === false || (loadError && backendOk !== true)">
        <ProblemMessage v-if="loadError" :error="loadError" />
        <Button label="Erneut versuchen" icon="pi pi-refresh" class="retry" @click="start" />
      </template>

      <template v-else>
        <Message v-if="loadError" severity="warn" :closable="false">
          Referenzdaten konnten nicht vollständig geladen werden: {{ loadError.detail }}
        </Message>

        <ImportPanel @imported="onImported" />

        <Card v-if="showEmptyState" class="empty-state">
          <template #content>
            <div class="empty">
              <i class="pi pi-inbox" aria-hidden="true" />
              <h2>Noch keine Transaktionen</h2>
              <p>
                Lege oben ein Konto an, wähle einen Kontoauszug (CSV oder XLSX aus George) und klicke auf
                „Importieren“. Danach erscheinen hier Übersicht und Summen pro Kategorie.
              </p>
            </div>
          </template>
        </Card>

        <template v-else>
          <Card>
            <template #content>
              <FilterBar v-model="filters" />
            </template>
          </Card>

          <div class="grid">
            <section class="col-summary">
              <ProblemMessage v-if="summaryError" :error="summaryError" />
              <CategorySummaryCard :summary="summary" :loading="summaryLoading" />
            </section>

            <section class="col-table">
              <Card>
                <template #title>Transaktionen</template>
                <template #content>
                  <ProblemMessage v-if="txError" :error="txError" class="table-error" />
                  <TransactionTable
                    :items="items"
                    :total="total"
                    :loading="txLoading"
                    :offset="offset"
                    :limit="limit"
                    :sort="sort"
                    :pending-ids="pendingIds"
                    @page="onPage"
                    @sort="onSort"
                    @change-category="onChangeCategory"
                  />
                </template>
              </Card>
            </section>
          </div>
        </template>
      </template>
    </main>
  </div>
</template>

<style scoped>
.layout {
  max-width: 1680px;
  margin: 0 auto;
  padding: 1rem 1.5rem 2rem;
}
.app-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 1rem;
  padding: 0.5rem 0 1rem;
  border-bottom: 1px solid var(--p-content-border-color);
  margin-bottom: 1rem;
}
.brand {
  display: flex;
  align-items: center;
  gap: 0.6rem;
}
.brand .pi {
  font-size: 1.6rem;
  color: var(--p-primary-color);
}
.brand h1 {
  margin: 0;
  font-size: 1.5rem;
}
.status {
  display: flex;
  align-items: center;
  gap: 0.4rem;
  color: var(--p-text-muted-color);
  font-size: 0.9rem;
}
.status.ok .pi {
  color: var(--p-green-600);
}
.status.error {
  color: var(--p-red-600);
}
.content {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}
.retry {
  align-self: flex-start;
}
.grid {
  display: grid;
  grid-template-columns: minmax(20rem, 26rem) 1fr;
  gap: 1rem;
  align-items: start;
}
.col-summary {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  position: sticky;
  top: 1rem;
}
.table-error {
  margin-bottom: 0.75rem;
}
.empty {
  text-align: center;
  padding: 2rem 1rem;
}
.empty .pi {
  font-size: 2.5rem;
  color: var(--p-text-muted-color);
}
.empty p {
  max-width: 40rem;
  margin: 0.5rem auto 0;
  color: var(--p-text-muted-color);
}
@media (max-width: 1100px) {
  .grid {
    grid-template-columns: 1fr;
  }
  .col-summary {
    position: static;
  }
}
</style>
