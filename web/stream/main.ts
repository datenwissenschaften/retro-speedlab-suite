import { createApp } from 'vue'
import StreamView from './StreamView.vue'
import { keepStreamKey } from './liveApi'

const FAILURE_STYLE = 'margin:0;padding:48px;background:#120f12;color:#fff8e8;font:32px sans-serif'

try {
  keepStreamKey()
} catch (error) {
  document.body.style.cssText = FAILURE_STYLE
  document.body.textContent = `${error}`
  throw error
}
createApp(StreamView).mount('#app')
