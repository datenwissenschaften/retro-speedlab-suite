<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { type Mood, moodImage } from './mood'
import type { Commentary, Question } from './types'

const TYPE_MS = 28
const EARLIER_LINES = 3
const MOOD_LABELS: Record<Mood, string> = { focused: 'focused', stuck: 'puzzled', record: 'celebrating' }

const props = defineProps<{ commentary: Commentary | null; question: Question | null; mood: Mood }>()

const typed = ref(0)
let typeTimer: number | undefined

const lines = computed(() => props.commentary?.lines ?? [])
const latest = computed(() =>
  props.question
    ? { at: props.question.at, kind: 'question', text: props.question.answer }
    : (lines.value.at(-1) ?? null),
)
const earlier = computed(() =>
  (props.question ? lines.value.slice(-1) : lines.value.slice(-1 - EARLIER_LINES, -1)).reverse(),
)
const latestKey = computed(() => (latest.value ? `${latest.value.at}:${latest.value.text}` : ''))

watch(latestKey, () => {
  window.clearInterval(typeTimer)
  typed.value = 0
  typeTimer = window.setInterval(() => {
    typed.value += 1
    if (!latest.value || typed.value >= latest.value.text.length) window.clearInterval(typeTimer)
  }, TYPE_MS)
})

onBeforeUnmount(() => window.clearInterval(typeTimer))
</script>

<template>
  <section class="panel voice-panel">
    <Transition name="fade" mode="out-in">
      <img
        :key="mood"
        :alt="`The AI, ${MOOD_LABELS[mood]}`"
        :class="{ talking: latest && typed < latest.text.length }"
        :src="moodImage(mood)"
        class="mood-avatar"
      />
    </Transition>
    <div class="voice-body">
      <p v-if="question" class="voice-question">
        <b>{{ question.viewer }}</b> asks: {{ question.question }}
      </p>
      <Transition name="fade" mode="out-in">
        <p v-if="latest" :key="latestKey" class="bubble voice-bubble" :class="latest.kind">
          {{ latest.text.slice(0, typed) }}<i class="voice-caret"></i>
        </p>
        <p v-else class="voice-idle">AI speedruns its own 8-bit games. Every frame proven from power-on.</p>
      </Transition>
      <ol class="voice-earlier">
        <li v-for="line in earlier" :key="`${line.at}:${line.text}`">{{ line.text }}</li>
      </ol>
    </div>
  </section>
</template>
