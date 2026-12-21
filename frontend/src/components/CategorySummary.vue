<script setup lang="ts">
// Summen pro Kategorie (US-04) – reine Anzeige von GET /summary/categories.
// Keine eigene Summenbildung: Zeilen und Gesamtsumme kommen vom Backend.
import Card from 'primevue/card'
import DataTable from 'primevue/datatable'
import Column from 'primevue/column'
import Tag from 'primevue/tag'
import type { CategorySummary, CategorySummaryItem } from '../api/types'
import { useReferenceData } from '../composables/useReferenceData'
import { formatCents, formatCount } from '../format'

defineProps<{ summary: CategorySummary | null; loading: boolean }>()
const { categoryLabel } = useReferenceData()
</script>

<template>
  <Card class="summary">
    <template #title>Ausgaben pro Kategorie</template>
    <template #subtitle>passend zu den aktuellen Filtern · Eingänge (Income) werden nicht gezählt</template>
    <template #content>
      <DataTable
        :value="summary?.items ?? []"
        :loading="loading"
        size="small"
        data-key="category"
        striped-rows
      >
        <template #empty>Keine Ausgaben im gewählten Bereich.</template>
        <Column header="Kategorie">
          <template #body="{ data }: { data: CategorySummaryItem }">
            <Tag
              v-if="data.category === 'UNKNOWN'"
              :value="categoryLabel(data.category)"
              severity="warn"
            />
            <span v-else>{{ categoryLabel(data.category) }}</span>
          </template>
        </Column>
        <Column header="Summe" class="num">
          <template #body="{ data }: { data: CategorySummaryItem }">{{ formatCents(data.totalCents) }}</template>
        </Column>
        <Column header="Anzahl" class="num">
          <template #body="{ data }: { data: CategorySummaryItem }">{{ formatCount(data.transactionCount) }}</template>
        </Column>
      </DataTable>
      <div v-if="summary" class="summary-total">
        <span>Gesamt</span>
        <strong>{{ formatCents(summary.totalCents) }}</strong>
      </div>
    </template>
  </Card>
</template>

<style scoped>
.summary :deep(.num) {
  text-align: right;
  white-space: nowrap;
}
.summary :deep(th.num .p-datatable-column-header-content) {
  justify-content: flex-end;
}
.summary-total {
  display: flex;
  justify-content: space-between;
  padding: 0.75rem 0.5rem 0;
  margin-top: 0.5rem;
  border-top: 2px solid var(--p-content-border-color);
  font-size: 1.05rem;
}
</style>
