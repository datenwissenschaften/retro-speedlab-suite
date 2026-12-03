<script lang="ts" setup>
import { ref } from 'vue'
import PressSection from './PressSection.vue'
import { BOILERPLATES } from '@/press/press'

const copied = ref<string | null>(null)

const copy = async (label: string, text: string) => {
  await navigator.clipboard.writeText(text)
  copied.value = label
}
</script>

<template>
  <PressSection
    id="boilerplate"
    intro="Ready-to-use descriptions of RetroSpeedLab in three lengths. Use them as they are or shorten them."
    title="Boilerplate"
  >
    <article v-for="boilerplate in BOILERPLATES" :key="boilerplate.label" class="border border-primary/30 p-4">
      <div class="flex flex-wrap items-center justify-between gap-3">
        <h3 class="pixel-type text-xs uppercase tracking-wider text-primary">{{ boilerplate.label }}</h3>
        <button class="action-secondary" type="button" @click="copy(boilerplate.label, boilerplate.text)">
          {{ copied === boilerplate.label ? 'Copied' : 'Copy' }}
        </button>
      </div>
      <p class="mt-3 leading-relaxed text-text-secondary">{{ boilerplate.text }}</p>
    </article>
    <p aria-live="polite" class="sr-only">{{ copied === null ? '' : `${copied} boilerplate copied` }}</p>
  </PressSection>
</template>
