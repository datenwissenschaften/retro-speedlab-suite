<script setup lang="ts">
import { defineAsyncComponent, onMounted, ref, useTemplateRef } from 'vue'
import OracleJar from './OracleJar.vue'
import { ASK_ORIGIN } from './origin'
import { warp, type Direction } from './warp'
import { warpSound } from './warpSound'

// The cabinet, its music and ALTCHA load only when a visitor opens the Oracle.
const OracleCabinet = defineAsyncComponent(() => import('./OracleCabinet.vue'))
const JAR = `${ASK_ORIGIN}/images/branding/logo-192.png`
const LESS_MOTION = '(prefers-reduced-motion: reduce)'

const props = defineProps<{ page: boolean }>()

const dialog = useTemplateRef<HTMLDialogElement>('dialog')
const stage = useTemplateRef<HTMLDivElement>('stage')
const launcher = useTemplateRef<HTMLButtonElement>('launcher')
const noise = useTemplateRef<SVGFETurbulenceElement>('noise')
const shift = useTemplateRef<SVGFEDisplacementMapElement>('shift')
const opened = ref(props.page)
const visible = ref(props.page)
const warping = ref<Direction | null>(null)
let audio: AudioContext | null = null

async function warped(sheet: HTMLElement | null, direction: Direction, heard: boolean): Promise<void> {
  if (sheet === null || noise.value === null || shift.value === null) return
  if (heard) {
    // Browsers allow sound only after a click; opening and closing are one.
    audio ??= new AudioContext()
    warpSound(audio, direction)
  }
  warping.value = direction
  await warp({ sheet, noise: noise.value, shift: shift.value }, direction, window.matchMedia(LESS_MOTION).matches)
  warping.value = null
}

function open(): void {
  opened.value = true
  visible.value = true
  dialog.value?.showModal()
  void warped(dialog.value, 'in', true)
}

async function close(): Promise<void> {
  if (warping.value !== null) return
  await warped(dialog.value, 'out', true)
  dialog.value?.close()
}

function closed(): void {
  visible.value = false
  launcher.value?.focus()
}

function escaped(event: Event): void {
  event.preventDefault()
  void close()
}

function backdrop(event: MouseEvent): void {
  if (event.target === dialog.value) void close()
}

onMounted(() => {
  if (props.page) void warped(stage.value, 'in', false)
})
</script>

<template>
  <svg aria-hidden="true" class="warp-filter" height="0" width="0">
    <filter id="oracle-warp" color-interpolation-filters="sRGB" height="140%" width="140%" x="-20%" y="-20%">
      <feTurbulence
        ref="noise"
        baseFrequency="0.004 0.012"
        numOctaves="2"
        result="noise"
        seed="0"
        type="fractalNoise"
      />
      <feDisplacementMap
        ref="shift"
        in="SourceGraphic"
        in2="noise"
        scale="0"
        xChannelSelector="R"
        yChannelSelector="G"
      />
    </filter>
  </svg>
  <div v-if="page" ref="stage" class="stage">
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
    <dialog
      ref="dialog"
      :class="['sheet', warping === null ? '' : `warp-${warping}`]"
      aria-label="Ask me anything"
      @cancel="escaped"
      @click="backdrop"
      @close="closed"
    >
      <OracleCabinet v-if="opened" :open="visible" :closable="true" @close="close" />
    </dialog>
  </template>
</template>

<style src="./OracleElement.css"></style>
