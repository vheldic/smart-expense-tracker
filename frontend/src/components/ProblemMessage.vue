<script setup lang="ts">
// Zeigt einen API-Fehler verständlich an: `detail` und – falls vorhanden – die Zeilenfehler.
// Nur Text-Interpolation, kein v-html (Serverdaten, XSS).
import { computed } from 'vue'
import Message from 'primevue/message'
import type { ApiError } from '../api/client'
import { fieldLabel } from '../format'

const props = withDefaults(defineProps<{ error: ApiError; maxRows?: number }>(), { maxRows: 20 })

const lines = computed(() =>
  props.error.errors.slice(0, props.maxRows).map((e) => {
    const parts: string[] = []
    if (e.row !== undefined && e.row !== null) parts.push(`Zeile ${e.row}`)
    const label = fieldLabel(e.field)
    const prefix = parts.length ? `${parts.join('')} – ` : ''
    return label ? `${prefix}${label}: ${e.message}` : `${prefix}${e.message}`
  }),
)

const hidden = computed(() => Math.max(0, props.error.errors.length - props.maxRows))
</script>

<template>
  <Message severity="error" :closable="false" class="problem">
    <div class="problem-detail">{{ error.detail }}</div>
    <ul v-if="lines.length" class="problem-rows">
      <li v-for="(line, i) in lines" :key="i">{{ line }}</li>
    </ul>
    <div v-if="hidden > 0" class="problem-more">… und {{ hidden }} weitere</div>
  </Message>
</template>

<style scoped>
.problem-detail {
  font-weight: 600;
}
.problem-rows {
  margin: 0.5rem 0 0;
  padding-left: 1.25rem;
}
.problem-more {
  margin-top: 0.25rem;
  font-style: italic;
}
</style>
