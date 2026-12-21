// Einstieg: Vue + PrimeVue 4 (styled mode) mit Aura-Preset.
// PrimeVue-Setup: https://primevue.org/vite/
// Theming: https://primevue.org/theming/styled/
import { createApp } from 'vue'
import PrimeVue from 'primevue/config'
import ToastService from 'primevue/toastservice'
import Aura from '@primeuix/themes/aura'
import 'primeicons/primeicons.css'
import './style.css'
import App from './App.vue'
import { localeDe } from './locale-de'

const app = createApp(App)
app.use(PrimeVue, {
  theme: {
    preset: Aura,
    options: { darkModeSelector: false },
  },
  locale: localeDe,
})
app.use(ToastService)
app.mount('#app')
