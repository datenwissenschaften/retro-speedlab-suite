<script lang="ts" setup>
import 'altcha'
import { computed, onMounted, provide, ref, useTemplateRef } from 'vue'
import { useVariant } from '@/engagement/useVariant'
import CabinetDecor from './CabinetDecor.vue'
import MusicToggle from './MusicToggle.vue'
import OracleAsk from './OracleAsk.vue'
import OracleJar from './OracleJar.vue'
import OracleScreen from './OracleScreen.vue'
import { ask, askApi } from './ask'
import { ANSWER_STYLE } from './answerStyle'
import { ASK_ORIGIN } from './origin'
import { blipper, type Blip } from './blips'
import { announcement, speech, type Exchange } from './exchange'
import { ProofFailed, proofOf, type ProofWidget } from './proof'
import type { Mood } from './jar'
import { loadStarters, startersOf, type Starters } from './starters'
import { useTypewriter } from './useTypewriter'
import { voiceOf } from './voice'

const FACE = `${ASK_ORIGIN}/images/branding/oracle-384.webp`
const CHALLENGE = `${ASK_ORIGIN}/api/challenge`
// Invisible: the browser solves the proof of work while I think; no checkbox, logo or footer.
const ALTCHA = JSON.stringify({ hideLogo: true, hideFooter: true, humanInteractionSignature: false })

defineProps<{ open: boolean }>()
defineEmits<{ close: [] }>()

const widget = useTemplateRef<ProofWidget>('altcha')
const form = useTemplateRef<InstanceType<typeof OracleAsk>>('form')
const exchanges = ref<Exchange[]>([])
// Starters show on opening and after "Ask another", never under a question in flight.
const starters = ref<string[]>([])
let found: Starters | null = null
let voice: Blip | null = null
const style = useVariant('answer_style')
provide(ANSWER_STYLE, style)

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
  starters.value = []
  exchanges.value.push({ id: exchanges.value.length, question, reply: null })
  const exchange = exchanges.value[exchanges.value.length - 1]
  exchange.reply = await ask(askApi, question, style.variant.value, prove)
  if (voiceOf(exchange.reply.outcome).answered) style.view()
}

function another(): void {
  starters.value = startersOf(found, Math.random)
  form.value?.focus()
}

onMounted(async () => {
  found = await loadStarters(askApi)
  if (exchanges.value.length === 0) starters.value = startersOf(found, Math.random)
})
</script>

<template>
  <article class="cabinet">
    <CabinetDecor />
    <header class="crown">
      <MusicToggle :open="open" class="corner left" />
      <button aria-label="Close" class="corner right" type="button" @click="$emit('close')">
        <svg aria-hidden="true" height="18" shape-rendering="crispEdges" viewBox="0 0 7 7" width="18">
          <path d="M0 0h2v1h1v1h1V1h1V0h2v2H6v1H5v1h1v1h1v2H5V6H4V5H3v1H2v1H0V5h1V4h1V3H1V2H0z" fill="currentColor" />
        </svg>
      </button>
      <div class="face"><OracleJar :src="FACE" :mood="mood" :beat="shown" /></div>
      <p class="tagline">Ask me about my games, my records, or how to beat me.</p>
    </header>
    <OracleScreen :exchanges="exchanges" :typed="typed" :typing="typing" @another="another" />
    <p class="sr-only" aria-live="polite">{{ reply === null ? '' : announcement(reply) }}</p>
    <OracleAsk ref="form" :asking="asking" :starters="starters" @ask="put" />
    <p class="footnote">I know everything up to last night. A few questions an hour, so make them count.</p>
    <altcha-widget ref="altcha" :challenge="CHALLENGE" :configuration="ALTCHA" auto="off" display="invisible" />
  </article>
</template>

<style scoped src="./OracleCabinet.css"></style>
