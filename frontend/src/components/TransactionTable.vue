<script setup lang="ts">
// Transaktionstabelle (US-04) mit Kategorie-Korrektur pro Zeile (US-03).
// Serverseitig paginiert und sortiert (lazy); nur Datum und Betrag sind sortierbar.
// PrimeVue DataTable lazy: https://primevue.org/datatable/#lazy_load
import DataTable, { type DataTablePageEvent, type DataTableSortEvent } from 'primevue/datatable'
import Column from 'primevue/column'
import Select from 'primevue/select'
import Tag from 'primevue/tag'
import type { CategoryId, CategorySource, Transaction, TransactionSort } from '../api/types'
import { useReferenceData } from '../composables/useReferenceData'
import { SOURCE_LABELS, formatCents, formatIsoDate } from '../format'

const props = defineProps<{
  items: Transaction[]
  total: number
  loading: boolean
  offset: number
  limit: number
  sort: TransactionSort
  pendingIds: ReadonlySet<string>
}>()

const emit = defineEmits<{
  page: [offset: number, limit: number]
  sort: [sort: TransactionSort]
  changeCategory: [transaction: Transaction, category: CategoryId]
}>()

const { categoryLabel, accountName, assignableCategories } = useReferenceData()

const sortField = (s: TransactionSort) => s.replace(/^-/, '')
const sortOrder = (s: TransactionSort) => (s.startsWith('-') ? -1 : 1)

function onPage(e: DataTablePageEvent): void {
  emit('page', e.first, e.rows)
}

function onSort(e: DataTableSortEvent): void {
  const field = e.sortField === 'amountCents' ? 'amountCents' : 'bookingDate'
  const desc = e.sortOrder === -1
  emit('sort', (desc ? `-${field}` : field) as TransactionSort)
}

function categorySeverity(category: CategoryId): string {
  if (category === 'UNKNOWN') return 'warn'
  if (category === 'INCOME') return 'success'
  return 'secondary'
}

function sourceSeverity(source: CategorySource): string {
  if (source === 'manual') return 'info'
  if (source === 'rule') return 'contrast'
  return 'secondary'
}

function rowClass(row: Transaction): string | undefined {
  return row.category === 'UNKNOWN' ? 'row-unknown' : undefined
}

function onSelect(row: Transaction, value: CategoryId | null): void {
  if (value && value !== row.category) emit('changeCategory', row, value)
}
</script>

<template>
  <DataTable
    :value="props.items"
    lazy
    paginator
    :first="props.offset"
    :rows="props.limit"
    :total-records="props.total"
    :rows-per-page-options="[25, 50, 100, 200]"
    :loading="props.loading"
    :sort-field="sortField(props.sort)"
    :sort-order="sortOrder(props.sort)"
    data-key="id"
    size="small"
    :row-class="rowClass"
    current-page-report-template="{first}–{last} von {totalRecords}"
    paginator-template="FirstPageLink PrevPageLink PageLinks NextPageLink LastPageLink RowsPerPageDropdown CurrentPageReport"
    class="tx-table"
    @page="onPage"
    @sort="onSort"
  >
    <template #empty>Keine Transaktionen passen zu den Filtern.</template>

    <Column field="bookingDate" header="Datum" sortable class="nowrap">
      <template #body="{ data }: { data: Transaction }">{{ formatIsoDate(data.bookingDate) }}</template>
    </Column>
    <Column header="Konto" class="nowrap">
      <template #body="{ data }: { data: Transaction }">{{ accountName(data.accountId) }}</template>
    </Column>
    <Column header="Partner">
      <template #body="{ data }: { data: Transaction }">{{ data.counterparty ?? '–' }}</template>
    </Column>
    <Column header="Buchungstext">
      <template #body="{ data }: { data: Transaction }">
        <span class="description">{{ data.description }}</span>
      </template>
    </Column>
    <Column field="amountCents" header="Betrag" sortable class="num">
      <template #body="{ data }: { data: Transaction }">
        <span :class="data.amountCents < 0 ? 'amount-out' : 'amount-in'">{{ formatCents(data.amountCents) }}</span>
      </template>
    </Column>
    <Column header="Kategorie" class="nowrap">
      <template #body="{ data }: { data: Transaction }">
        <div class="category-cell">
          <Tag :value="categoryLabel(data.category)" :severity="categorySeverity(data.category)" />
          <Tag
            :value="SOURCE_LABELS[data.categorySource] ?? data.categorySource"
            :severity="sourceSeverity(data.categorySource)"
            rounded
            class="source-badge"
          />
        </div>
      </template>
    </Column>
    <Column header="Korrigieren">
      <template #body="{ data }: { data: Transaction }">
        <Select
          :model-value="data.category"
          :options="assignableCategories"
          option-label="label"
          option-value="id"
          :placeholder="data.category === 'UNKNOWN' ? 'Kategorie wählen' : 'Ändern …'"
          :loading="props.pendingIds.has(data.id)"
          :disabled="props.pendingIds.has(data.id)"
          size="small"
          class="category-select"
          :aria-label="`Kategorie für ${data.counterparty ?? data.description} ändern`"
          @update:model-value="(v: CategoryId | null) => onSelect(data, v)"
        />
      </template>
    </Column>
  </DataTable>
</template>

<style scoped>
.tx-table :deep(.nowrap) {
  white-space: nowrap;
}
.tx-table :deep(td.num) {
  text-align: right;
  white-space: nowrap;
}
.tx-table :deep(th.num .p-datatable-column-header-content) {
  justify-content: flex-end;
}
.tx-table :deep(tr.row-unknown) {
  background: color-mix(in srgb, var(--p-amber-100) 70%, transparent);
}
.tx-table :deep(tr.row-unknown > td:first-child) {
  box-shadow: inset 4px 0 0 var(--p-amber-500);
}
.amount-out {
  color: var(--p-red-600);
  font-variant-numeric: tabular-nums;
}
.amount-in {
  color: var(--p-green-600);
  font-variant-numeric: tabular-nums;
}
.description {
  color: var(--p-text-muted-color);
}
.category-cell {
  display: flex;
  gap: 0.35rem;
  align-items: center;
}
.source-badge {
  font-size: 0.7rem;
  font-weight: 500;
}
.category-select {
  width: 15rem;
}
</style>
