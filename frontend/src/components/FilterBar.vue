<script setup lang="ts">
// Filterleiste (US-04): Kategorien, Konten, Zeitraum von–bis.
import { computed } from 'vue'
import MultiSelect from 'primevue/multiselect'
import DatePicker from 'primevue/datepicker'
import Button from 'primevue/button'
import type { CategoryId } from '../api/types'
import { useReferenceData } from '../composables/useReferenceData'

export interface FilterState {
  categories: CategoryId[]
  accountIds: string[]
  dateFrom: Date | null
  dateTo: Date | null
}

const filters = defineModel<FilterState>({ required: true })
const { categories, accounts } = useReferenceData()

const isActive = computed(
  () =>
    filters.value.categories.length > 0 ||
    filters.value.accountIds.length > 0 ||
    filters.value.dateFrom !== null ||
    filters.value.dateTo !== null,
)

function update(patch: Partial<FilterState>): void {
  filters.value = { ...filters.value, ...patch }
}

function reset(): void {
  filters.value = { categories: [], accountIds: [], dateFrom: null, dateTo: null }
}

function onlyUnknown(): void {
  update({ categories: ['UNKNOWN'] })
}
</script>

<template>
  <div class="filter-bar">
    <div class="field">
      <label for="filter-categories">Kategorien</label>
      <MultiSelect
        input-id="filter-categories"
        :model-value="filters.categories"
        :options="categories"
        option-label="label"
        option-value="id"
        placeholder="Alle Kategorien"
        display="chip"
        :max-selected-labels="3"
        selected-items-label="{0} Kategorien"
        filter
        class="filter-wide"
        @update:model-value="(v: CategoryId[]) => update({ categories: v ?? [] })"
      />
    </div>
    <div class="field">
      <label for="filter-accounts">Konten</label>
      <MultiSelect
        input-id="filter-accounts"
        :model-value="filters.accountIds"
        :options="accounts"
        option-label="name"
        option-value="id"
        placeholder="Alle Konten"
        :max-selected-labels="2"
        selected-items-label="{0} Konten"
        class="filter-medium"
        @update:model-value="(v: string[]) => update({ accountIds: v ?? [] })"
      />
    </div>
    <div class="field">
      <label for="filter-from">Von</label>
      <DatePicker
        input-id="filter-from"
        :model-value="filters.dateFrom"
        date-format="dd.mm.yy"
        show-icon
        show-button-bar
        :max-date="filters.dateTo ?? undefined"
        placeholder="TT.MM.JJJJ"
        class="filter-date"
        @update:model-value="(v) => update({ dateFrom: v instanceof Date ? v : null })"
      />
    </div>
    <div class="field">
      <label for="filter-to">Bis</label>
      <DatePicker
        input-id="filter-to"
        :model-value="filters.dateTo"
        date-format="dd.mm.yy"
        show-icon
        show-button-bar
        :min-date="filters.dateFrom ?? undefined"
        placeholder="TT.MM.JJJJ"
        class="filter-date"
        @update:model-value="(v) => update({ dateTo: v instanceof Date ? v : null })"
      />
    </div>
    <div class="field actions">
      <Button
        label="Nur nicht erkannte"
        icon="pi pi-question-circle"
        severity="warn"
        outlined
        @click="onlyUnknown"
      />
      <Button label="Zurücksetzen" icon="pi pi-filter-slash" severity="secondary" text :disabled="!isActive" @click="reset" />
    </div>
  </div>
</template>

<style scoped>
.filter-bar {
  display: flex;
  flex-wrap: wrap;
  gap: 1rem;
  align-items: flex-end;
}
.field {
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
}
.field label {
  font-weight: 600;
  font-size: 0.875rem;
}
.actions {
  flex-direction: row;
  gap: 0.5rem;
}
.filter-wide {
  width: 22rem;
}
.filter-medium {
  width: 16rem;
}
.filter-date {
  width: 11rem;
}
</style>
