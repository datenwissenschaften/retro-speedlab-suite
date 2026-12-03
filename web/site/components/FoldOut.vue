<script lang="ts" setup>
import { ref } from 'vue'
import { ChevronDown } from 'lucide-vue-next'

defineProps<{ id: string; number: number; title: string; opened: boolean }>()
const emit = defineEmits<{ open: [] }>()

const details = ref<HTMLDetailsElement | null>(null)

const clicked = () => {
  if (details.value && !details.value.open) emit('open')
}
</script>

<template>
  <details ref="details" :id="id" :open="opened" class="story-chapter group panel">
    <summary
      class="flex cursor-pointer list-none items-start gap-4 p-5 md:p-6 [&::-webkit-details-marker]:hidden"
      @click="clicked"
    >
      <span class="pixel-type mt-1 shrink-0 text-xs text-primary" aria-hidden="true">
        {{ String(number).padStart(2, '0') }}
      </span>
      <span class="min-w-0 flex-1">
        <span aria-level="2" class="eyebrow block" role="heading">{{ title }}</span>
        <slot name="summary" />
      </span>
      <slot name="key" />
      <ChevronDown
        aria-hidden="true"
        class="mt-1 h-5 w-5 shrink-0 text-secondary transition-transform duration-200 group-open:rotate-180"
      />
    </summary>
    <div class="story-body border-t border-primary/25 p-5 md:p-6">
      <slot />
    </div>
  </details>
</template>

<style scoped>
.story-body {
  animation: story-in 220ms ease-out;
}

@keyframes story-in {
  from {
    opacity: 0;
    transform: translateY(-4px);
  }

  to {
    opacity: 1;
    transform: none;
  }
}
</style>
