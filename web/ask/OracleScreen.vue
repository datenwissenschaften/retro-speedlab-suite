<script lang="ts" setup>
import { nextTick, useTemplateRef, watch } from 'vue'
import GameCards from './GameCards.vue'
import SourceCards from './SourceCards.vue'
import type { Exchange } from './exchange'
import { speech } from './exchange'
import { voiceOf } from './voice'

const props = defineProps<{ exchanges: Exchange[]; typed: string; typing: boolean }>()
defineEmits<{ another: [] }>()

const screen = useTemplateRef<HTMLDivElement>('screen')

watch(
  () => [props.typed, props.exchanges.length],
  async () => {
    await nextTick()
    if (screen.value !== null) screen.value.scrollTop = screen.value.scrollHeight
  },
)

const latest = (index: number) => index === props.exchanges.length - 1
</script>

<template>
  <div class="glass">
    <div ref="screen" class="crt" tabindex="0" aria-label="Answers">
      <p v-if="exchanges.length === 0" class="line idle">
        I have watched every run, every record and every page of my docs. Ask me anything.
      </p>
      <section v-for="(exchange, index) in exchanges" :key="exchange.id" class="exchange">
        <p class="asked"><span class="prompt" aria-hidden="true">&gt;</span> {{ exchange.question }}</p>
        <p v-if="exchange.reply === null" class="line thinking">Let me think<span class="dots"></span></p>
        <template v-else>
          <p class="line" :class="{ omen: !voiceOf(exchange.reply.outcome).answered }">
            {{ latest(index) ? typed : speech(exchange.reply) }}<i v-if="latest(index) && typing" class="caret"></i>
          </p>
          <template v-if="!latest(index) || !typing">
            <p v-if="!voiceOf(exchange.reply.outcome).answered" class="fact">{{ exchange.reply.text }}</p>
            <GameCards :games="exchange.reply.games" />
            <SourceCards :pages="exchange.reply.pages" />
            <button v-if="latest(index)" class="card another" type="button" @click="$emit('another')">
              Ask another
            </button>
          </template>
        </template>
      </section>
    </div>
    <span class="scanlines" aria-hidden="true"></span>
  </div>
</template>

<style scoped src="./OracleScreen.css"></style>
<style scoped src="./cards.css"></style>
