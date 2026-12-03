<script lang="ts" setup>
import { nextTick, useTemplateRef, watch } from 'vue'
import SourceCards from './SourceCards.vue'
import type { Exchange } from './exchange'
import { speech } from './exchange'
import { voiceOf } from './voice'

const props = defineProps<{ exchanges: Exchange[]; typed: string; typing: boolean }>()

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
    <div ref="screen" class="crt" tabindex="0" aria-label="The Oracle's screen">
      <p v-if="exchanges.length === 0" class="line idle">
        The spirit in the jar has watched every run, every record and every page of the docs. Ask, and it answers.
      </p>
      <section v-for="(exchange, index) in exchanges" :key="exchange.id" class="exchange">
        <p class="asked"><span class="prompt" aria-hidden="true">&gt;</span> {{ exchange.question }}</p>
        <p v-if="exchange.reply === null" class="line thinking">The spirit reads the data<span class="dots"></span></p>
        <template v-else>
          <p class="line" :class="{ omen: !voiceOf(exchange.reply.outcome).answered }">
            {{ latest(index) ? typed : speech(exchange.reply) }}<i v-if="latest(index) && typing" class="caret"></i>
          </p>
          <template v-if="!latest(index) || !typing">
            <p v-if="!voiceOf(exchange.reply.outcome).answered" class="fact">{{ exchange.reply.text }}</p>
            <SourceCards :pages="exchange.reply.pages" :queries="exchange.reply.queries" />
          </template>
        </template>
      </section>
    </div>
    <span class="scanlines" aria-hidden="true"></span>
  </div>
</template>

<style scoped src="./OracleScreen.css"></style>
