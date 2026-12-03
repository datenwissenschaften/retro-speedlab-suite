<script setup lang="ts">
import { onBeforeUnmount, ref, watch } from 'vue'
import { freshRains, RAIN_MS, rainDrops, type Drop } from './emoteRain'
import type { Rain } from './types'

const props = defineProps<{ rains: Rain[] }>()

const drops = ref<Drop[]>([])
const caption = ref<string | null>(null)
const seen = new Set<string>()
const timers: number[] = []

watch(
  () => props.rains,
  (rains) => {
    for (const rain of freshRains(rains, seen, Date.now())) {
      seen.add(rain.id)
      const fallen = rainDrops(rain, Math.random)
      drops.value = [...drops.value, ...fallen]
      caption.value = `Emote rain from ${rain.viewer}`
      timers.push(
        window.setTimeout(() => {
          drops.value = drops.value.filter((drop) => !fallen.some((gone) => gone.key === drop.key))
          if (drops.value.length === 0) caption.value = null
        }, RAIN_MS),
      )
    }
  },
  { immediate: true },
)
onBeforeUnmount(() => timers.forEach((timer) => window.clearTimeout(timer)))
</script>

<template>
  <div class="emote-rain" aria-hidden="true">
    <img
      v-for="drop in drops"
      :key="drop.key"
      class="emote-drop"
      :src="drop.emote"
      alt=""
      :style="{ left: `${drop.left}%`, animationDelay: `${drop.delayMs}ms`, animationDuration: `${drop.fallMs}ms` }"
    />
    <Transition name="fade">
      <span v-if="caption" class="emote-rain-caption">{{ caption }}</span>
    </Transition>
  </div>
</template>
