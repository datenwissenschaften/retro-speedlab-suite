<script setup lang="ts">
import { SPARKS, type Mood } from './jar'

defineProps<{ src: string; mood: Mood; beat: number }>()
</script>

<template>
  <div class="jar" :class="mood" :style="{ '--beat': beat % 2 }" aria-hidden="true">
    <span class="aura"></span>
    <img :src="src" alt="" class="face" draggable="false" />
    <span
      v-for="spark in SPARKS"
      :key="spark.x"
      class="spark"
      :class="spark.hue"
      :style="{ left: `${spark.x}%`, animationDelay: `${spark.delay}s` }"
    ></span>
  </div>
</template>

<style scoped src="./OracleJar.css"></style>
