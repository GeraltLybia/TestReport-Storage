import { createApp } from 'vue'
import PrimeVue from 'primevue/config'
import Aura from '@primeuix/themes/aura'
import './assets/style/global.css'
import './assets/style/ui.css'
import App from './App.vue'
import router from './router'

createApp(App)
  .use(router)
  .use(PrimeVue, {
    theme: { preset: Aura, options: { darkModeSelector: '[data-theme="dark"]' } },
  })
  .mount('#app')
