<script lang="ts" setup>
import 'altcha'
import { computed, ref, useTemplateRef } from 'vue'
import CabinetDecor from './CabinetDecor.vue'
import MusicToggle from './MusicToggle.vue'
import OracleAsk from './OracleAsk.vue'
import OracleJar from './OracleJar.vue'
import OracleScreen from './OracleScreen.vue'
import { ask, askApi } from './ask'
import { ASK_ORIGIN } from './origin'
import { blipper, type Blip } from './blips'
import { announcement, speech, type Exchange } from './exchange'
import { ProofFailed, proofOf, type ProofWidget } from './proof'
import type { Mood } from './jar'
import { useTypewriter } from './useTypewriter'

const FACE = `${ASK_ORIGIN}/images/branding/oracle-384.webp`
const CHALLENGE = `${ASK_ORIGIN}/api/challenge`
// Invisible: the browser solves the proof of work while the spirit thinks; no checkbox, logo or footer.
const ALTCHA = JSON.stringify({ hideLogo: true, hideFooter: true, humanInteractionSignature: false })

defineProps<{ open: boolean; closable: boolean }>()
defineEmits<{ close: [] }>()

const widget = useTemplateRef<ProofWidget>('altcha')
const exchanges = ref<Exchange[]>([])
let voice: Blip | null = null

const latest = computed(() => exchanges.value.at(-1) ?? null)
const reply = computed(() => (latest.value === null ? null : latest.value.reply))
const { typed, typing, shown } = useTypewriter(
  computed(() => (reply.value === null ? '' : speech(reply.value))),
  (char) => voice?.(char),
)
const asking = computed(() => latest.value !== null && reply.value === null)
const mood = computed<Mood>(() => (asking.value ? 'thinking' : typing.value ? 'speaking' : 'idle'))

function prove(): Promise<string> {
  if (widget.value === null) throw new ProofFailed()
  return proofOf(widget.value)
}

async function put(question: string): Promise<void> {
  // Browsers allow sound only after a click; the question is one.
  voice ??= blipper(new AudioContext())
  exchanges.value.push({ id: exchanges.value.length, question, reply: null })
  const exchange = exchanges.value[exchanges.value.length - 1]
  exchange.reply = await ask(askApi, question, prove)
}
</script>

<template>
  <article class="cabinet">
    <CabinetDecor />
    <header class="crown">
      <MusicToggle :open="open" class="corner left" />
      <button v-if="closable" aria-label="Close the Oracle" class="corner right" type="button" @click="$emit('close')">
        <svg aria-hidden="true" height="18" shape-rendering="crispEdges" viewBox="0 0 7 7" width="18">
          <path d="M0 0h2v1h1v1h1V1h1V0h2v2H6v1H5v1h1v1h1v2H5V6H4V5H3v1H2v1H0V5h1V4h1V3H1V2H0z" fill="currentColor" />
        </svg>
      </button>
      <div class="face"><OracleJar :src="FACE" :mood="mood" :beat="shown" /></div>
      <h2 class="title">The Oracle</h2>
      <p class="tagline">Ask about RetroSpeedLab's runs, records, games, highscores and docs.</p>
    </header>
    <OracleScreen :exchanges="exchanges" :typed="typed" :typing="typing" />
    <p class="sr-only" aria-live="polite">{{ reply === null ? '' : announcement(reply) }}</p>
    <OracleAsk :asking="asking" :first="exchanges.length === 0" @ask="put" />
    <p class="footnote">
      From a nightly snapshot of RetroSpeedLab's public data and its docs. A few questions an hour.
    </p>
    <altcha-widget ref="altcha" :challenge="CHALLENGE" :configuration="ALTCHA" auto="off" display="invisible" />
  </article>
</template>

<style scoped src="./OracleCabinet.css"></style>
