<script setup lang="ts">
// Import (US-01, NFR4): Konto wählen → Datei wählen → „Importieren“ (≤ 3 Klicks).
import { computed, ref, watch } from 'vue'
import Card from 'primevue/card'
import Select from 'primevue/select'
import Button from 'primevue/button'
import Message from 'primevue/message'
import CreateAccountDialog from './CreateAccountDialog.vue'
import ProblemMessage from './ProblemMessage.vue'
import { api, toApiError, type ApiError } from '../api/client'
import type { Account, ImportResult } from '../api/types'
import { useReferenceData } from '../composables/useReferenceData'
import { formatCount } from '../format'

const emit = defineEmits<{ imported: [result: ImportResult] }>()

const { accounts, importFormats, addAccount } = useReferenceData()

const accountId = ref<string | null>(null)
const formatId = ref<string | null>(null)
const file = ref<File | null>(null)
const fileInput = ref<HTMLInputElement | null>(null)
const importing = ref(false)
const result = ref<ImportResult | null>(null)
const error = ref<ApiError | null>(null)
const showCreate = ref(false)

// Gibt es genau ein Konto, ist es vorausgewählt (spart einen Klick).
watch(
  accounts,
  (list) => {
    if (accountId.value && !list.some((a) => a.id === accountId.value)) accountId.value = null
    if (!accountId.value && list.length === 1) accountId.value = list[0]?.id ?? null
  },
  { immediate: true },
)

// Ein Format → kein Auswahlfeld, das Format wird automatisch gesendet.
watch(
  importFormats,
  (list) => {
    if (list.length === 1) formatId.value = list[0]?.id ?? null
    else if (formatId.value && !list.some((f) => f.id === formatId.value)) formatId.value = null
  },
  { immediate: true },
)

const accept = computed(() => {
  const types = new Set<string>()
  const selected = importFormats.value.find((f) => f.id === formatId.value)
  for (const f of selected ? [selected] : importFormats.value) for (const t of f.fileTypes) types.add(t)
  if (types.size === 0) {
    types.add('csv')
    types.add('xlsx')
  }
  return [...types].map((t) => `.${t.replace(/^\./, '')}`).join(',')
})

const needsFormatChoice = computed(() => importFormats.value.length > 1)
const canImport = computed(
  () => !!accountId.value && !!file.value && !importing.value && (!needsFormatChoice.value || !!formatId.value),
)

function onFileChange(event: Event): void {
  const input = event.target as HTMLInputElement
  file.value = input.files?.[0] ?? null
  result.value = null
  error.value = null
}

function onAccountCreated(account: Account): void {
  addAccount(account)
  accountId.value = account.id
}

async function runImport(): Promise<void> {
  if (!canImport.value || !accountId.value || !file.value) return
  importing.value = true
  result.value = null
  error.value = null
  try {
    const res = await api.importFile(accountId.value, file.value, formatId.value ?? undefined)
    result.value = res
    file.value = null
    if (fileInput.value) fileInput.value.value = ''
    emit('imported', res)
  } catch (e) {
    error.value = toApiError(e)
  } finally {
    importing.value = false
  }
}

const resultText = computed(() => {
  const r = result.value
  if (!r) return ''
  return [
    `${formatCount(r.received)} empfangen`,
    `${formatCount(r.imported)} importiert`,
    `${formatCount(r.skippedDuplicates)} Duplikate übersprungen`,
    `${formatCount(r.unknown)} unbekannt`,
  ].join(' · ')
})
</script>

<template>
  <Card class="import-panel">
    <template #title>Kontoauszug importieren</template>
    <template #content>
      <div class="import-row">
        <div class="field">
          <label for="import-account">Konto</label>
          <div class="account-select">
            <Select
              v-model="accountId"
              input-id="import-account"
              :options="accounts"
              option-label="name"
              option-value="id"
              placeholder="Konto wählen"
              class="account-dropdown"
              :empty-message="'Noch kein Konto – bitte anlegen'"
            />
            <Button
              icon="pi pi-plus"
              label="Neues Konto"
              severity="secondary"
              outlined
              @click="showCreate = true"
            />
          </div>
        </div>

        <div v-if="needsFormatChoice" class="field">
          <label for="import-format">Format</label>
          <Select
            v-model="formatId"
            input-id="import-format"
            :options="importFormats"
            option-label="label"
            option-value="id"
            placeholder="Format wählen"
          />
        </div>

        <div class="field">
          <label for="import-file">Datei (CSV oder XLSX)</label>
          <div class="file-select">
            <input
              id="import-file"
              ref="fileInput"
              type="file"
              class="file-input"
              :accept="accept"
              @change="onFileChange"
            />
            <Button
              icon="pi pi-file"
              :label="file ? 'Andere Datei' : 'Datei wählen'"
              severity="secondary"
              outlined
              @click="fileInput?.click()"
            />
            <span class="file-name" :class="{ muted: !file }">{{ file ? file.name : 'Keine Datei gewählt' }}</span>
          </div>
        </div>

        <div class="field action">
          <Button
            icon="pi pi-upload"
            label="Importieren"
            :loading="importing"
            :disabled="!canImport"
            @click="runImport"
          />
        </div>
      </div>

      <Message v-if="result" severity="success" class="import-feedback" :closable="false">
        Import abgeschlossen: {{ resultText }}
      </Message>
      <ProblemMessage v-if="error" :error="error" class="import-feedback" />
    </template>
  </Card>

  <CreateAccountDialog v-model:visible="showCreate" @created="onAccountCreated" />
</template>

<style scoped>
.import-row {
  display: flex;
  flex-wrap: wrap;
  gap: 1.25rem;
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
.account-select,
.file-select {
  display: flex;
  gap: 0.5rem;
  align-items: center;
}
.account-dropdown {
  min-width: 16rem;
}
.file-input {
  display: none;
}
.file-name {
  max-width: 18rem;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.muted {
  color: var(--p-text-muted-color);
}
.import-feedback {
  margin-top: 1rem;
}
</style>
