<script lang="ts" setup>
import PressSection from './PressSection.vue'
import { FONTS, PALETTE } from '@/press/press'
</script>

<template>
  <PressSection
    id="brand"
    intro="Brass and mint on deep ink: a steampunk lab with an 8-bit signal. All three fonts are free on Google Fonts."
    title="Colours and fonts"
  >
    <ul class="grid grid-cols-2 gap-3 sm:grid-cols-4">
      <li v-for="colour in PALETTE" :key="colour.hex" class="border border-primary/30">
        <span :style="{ background: colour.hex }" aria-hidden="true" class="block h-16 border-b border-primary/30" />
        <span class="block p-3">
          <span class="block font-bold text-text-primary">{{ colour.name }}</span>
          <code class="pixel-type block text-xs text-secondary">{{ colour.hex }}</code>
          <span class="block text-xs text-text-secondary">{{ colour.use }}</span>
        </span>
      </li>
    </ul>
    <ul class="grid gap-3 md:grid-cols-3">
      <li v-for="font in FONTS" :key="font.name" class="border border-primary/30 p-4">
        <span :style="{ fontFamily: font.family }" class="block text-2xl text-text-primary">{{ font.name }}</span>
        <span class="block text-sm text-text-secondary">{{ font.role }}</span>
      </li>
    </ul>
  </PressSection>
</template>
