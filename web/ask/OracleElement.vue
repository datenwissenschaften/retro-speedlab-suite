<script setup lang="ts">
import { defineAsyncComponent, ref, useTemplateRef } from 'vue'
import OracleJar from './OracleJar.vue'
import { musicWanted } from './music'
import { ASK_ORIGIN } from './origin'
import { warp, type Direction } from './warp'
import { warpSound } from './warpSound'

// The cabinet, its music and ALTCHA load only when a visitor opens the Oracle.
const OracleCabinet = defineAsyncComponent(() => import('./OracleCabinet.vue'))
const JAR = `${ASK_ORIGIN}/images/branding/logo-192.png`
const LESS_MOTION = '(prefers-reduced-motion: reduce)'

const dialog = useTemplateRef<HTMLDialogElement>('dialog')
const launcher = useTemplateRef<HTMLButtonElement>('launcher')
const noise = useTemplateRef<SVGFETurbulenceElement>('noise')
const shift = useTemplateRef<SVGFEDisplacementMapElement>('shift')
const opened = ref(false)
const visible = ref(false)
const warping = ref<Direction | null>(null)
let audio: AudioContext | null = null

async function warped(sheet: HTMLElement | null, direction: Direction): Promise<void> {
  if (sheet === null || noise.value === null || shift.value === null) return
  // The warp sounds only for visitors who turned the speaker on; opening and closing are clicks, so browsers allow it.
  if (musicWanted(window.localStorage)) {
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
  void warped(dialog.value, 'in')
}

async function close(): Promise<void> {
  if (warping.value !== null) return
  await warped(dialog.value, 'out')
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
    <OracleCabinet v-if="opened" :open="visible" @close="close" />
  </dialog>
</template>

<style src="./OracleElement.css"></style>
