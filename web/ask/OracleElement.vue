<script setup lang="ts">
import { defineAsyncComponent, ref, useTemplateRef } from 'vue'
import OracleJar from './OracleJar.vue'
import { ASK_ORIGIN } from './origin'

// The cabinet, its music and ALTCHA load only when a visitor opens the Oracle.
const OracleCabinet = defineAsyncComponent(() => import('./OracleCabinet.vue'))
const JAR = `${ASK_ORIGIN}/images/branding/logo-192.png`

const props = defineProps<{ page: boolean }>()

const dialog = useTemplateRef<HTMLDialogElement>('dialog')
const launcher = useTemplateRef<HTMLButtonElement>('launcher')
const opened = ref(props.page)
const visible = ref(props.page)

function open(): void {
  opened.value = true
  visible.value = true
  dialog.value?.showModal()
}

function close(): void {
  dialog.value?.close()
}

function closed(): void {
  visible.value = false
  launcher.value?.focus()
}

function backdrop(event: MouseEvent): void {
  if (event.target === dialog.value) close()
}
</script>

<template>
  <div v-if="page" class="stage">
    <OracleCabinet :open="true" :closable="false" />
  </div>
  <template v-else>
    <button
      ref="launcher"
      class="launcher"
      type="button"
      aria-label="Ask me anything"
      aria-haspopup="dialog"
      @click="open"
    >
      <OracleJar :src="JAR" mood="idle" :beat="0" />
    </button>
    <dialog ref="dialog" class="sheet" aria-label="Ask me anything" @close="closed" @click="backdrop">
      <OracleCabinet v-if="opened" :open="visible" :closable="true" @close="close" />
    </dialog>
  </template>
</template>

<style src="./OracleElement.css"></style>
