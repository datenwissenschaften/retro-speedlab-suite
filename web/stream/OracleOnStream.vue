<script setup lang="ts">
import { computed } from 'vue'
import OracleJar from '../ask/OracleJar.vue'
import { spoken } from '../ask/spoken'
import { useTypewriter } from '../ask/useTypewriter'
import { useFreshItem } from './freshItem'
import { useLivePoll } from './livePoll'
import type { OracleAnswers } from './types'

const POLL_MS = 5000
const SHOW_MS = 40000
const JAR = '/images/branding/logo-192.png'

const answers = useLivePoll<OracleAnswers>('oracle', POLL_MS)
const answer = useFreshItem(answers, (item) => `${item.at}:${item.question}`, SHOW_MS)
// The stream has its own sound; the Oracle types silently here.
const { typed, typing, shown } = useTypewriter(
  computed(() => (answer.value === null ? '' : spoken(answer.value.answer))),
  null,
)
</script>

<template>
  <Transition name="fade">
    <section v-if="answer" class="oracle-on-stream" aria-label="The Oracle answers a visitor">
      <div class="oracle-on-stream-jar">
        <OracleJar :src="JAR" :mood="typing ? 'speaking' : 'idle'" :beat="shown" />
      </div>
      <div class="oracle-on-stream-text">
        <span class="oracle-on-stream-kicker">A visitor asks the Oracle · ask.retrospeedlab.com</span>
        <strong>{{ answer.question }}</strong>
        <p>{{ typed }}</p>
      </div>
    </section>
  </Transition>
</template>
