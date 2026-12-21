<script setup lang="ts">
// Dialog „Neues Konto“ (US-01): POST /accounts, 409 → „Name bereits vergeben“.
import { computed, ref, watch } from 'vue'
import Dialog from 'primevue/dialog'
import InputText from 'primevue/inputtext'
import Button from 'primevue/button'
import Message from 'primevue/message'
import { api, toApiError } from '../api/client'
import type { Account } from '../api/types'

const visible = defineModel<boolean>('visible', { required: true })
const emit = defineEmits<{ created: [account: Account] }>()

const name = ref('')
const saving = ref(false)
const error = ref<string | null>(null)

// Nur Eingabehilfe; die verbindliche Prüfung (1–60 Zeichen, eindeutig) macht das Backend.
const trimmed = computed(() => name.value.trim())
const canSave = computed(() => trimmed.value.length >= 1 && trimmed.value.length <= 60 && !saving.value)

watch(visible, (open) => {
  if (open) {
    name.value = ''
    error.value = null
  }
})

async function save(): Promise<void> {
  if (!canSave.value) return
  saving.value = true
  error.value = null
  try {
    const account = await api.createAccount({ name: trimmed.value })
    emit('created', account)
    visible.value = false
  } catch (e) {
    const err = toApiError(e)
    error.value = err.code === 'ACCOUNT_NAME_TAKEN' ? 'Name bereits vergeben.' : err.detail
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <Dialog v-model:visible="visible" modal header="Neues Konto anlegen" :style="{ width: '28rem' }">
    <form class="account-form" @submit.prevent="save">
      <label for="account-name">Name des Kontos</label>
      <InputText
        id="account-name"
        v-model="name"
        maxlength="60"
        placeholder="z. B. Girokonto Erste Bank"
        autofocus
        :invalid="!!error"
      />
      <small class="hint">1 bis 60 Zeichen, jeder Name nur einmal.</small>
      <Message v-if="error" severity="error" :closable="false">{{ error }}</Message>
    </form>
    <template #footer>
      <Button label="Abbrechen" severity="secondary" text @click="visible = false" />
      <Button label="Anlegen" icon="pi pi-check" :loading="saving" :disabled="!canSave" @click="save" />
    </template>
  </Dialog>
</template>

<style scoped>
.account-form {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}
.hint {
  color: var(--p-text-muted-color);
}
</style>
