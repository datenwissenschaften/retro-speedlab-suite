import { createApp } from 'vue'
import * as Sentry from '@sentry/vue'
import App from './App.vue'
import router from './router'
import './index.css'
import { loadUmami } from './tracking/analytics'
import { isAutomatedBrowser } from './tracking/automation'

loadUmami()

const app = createApp(App)
const release = `retrospeedlab-www@${import.meta.env.APP_VERSION}`
const chunkReloadKey = `chunk-reload:${release}`

Sentry.init({
  app,
  dsn: 'https://be02d7f9787a41b8ba7b8253f635fbec@bugs.datenwissenschaften.com/1',
  release,
  enabled: !isAutomatedBrowser(navigator),
  integrations: [],
  tracesSampleRate: 0,
})

router.onError((error) => {
  if (!/Failed to fetch dynamically imported module|Importing a module script failed/i.test(error.message)) {
    return
  }

  if (sessionStorage.getItem(chunkReloadKey)) {
    return
  }

  sessionStorage.setItem(chunkReloadKey, 'true')
  window.location.reload()
})

app.use(router)

app.mount('#app')
