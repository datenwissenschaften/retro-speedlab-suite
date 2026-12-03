<script lang="ts" setup>
import { Share2 } from 'lucide-vue-next'
import { ref } from 'vue'
import { shareLink } from './share'

const props = defineProps<{ url: string; title: string }>()
const emit = defineEmits<{ shared: [] }>()

const COPIED_MS = 2500
const copied = ref(false)

const share = async () => {
  const outcome = await shareLink(props.url, props.title, navigator)
  if (outcome === 'cancelled') return
  emit('shared')
  if (outcome !== 'copied') return
  copied.value = true
  setTimeout(() => (copied.value = false), COPIED_MS)
}
</script>

<template>
  <button
    class="inline-flex min-h-11 items-center gap-2 text-sm font-bold text-secondary hover:underline"
    type="button"
    @click="share"
  >
    <Share2 aria-hidden="true" class="h-4 w-4" />
    <span aria-live="polite">{{ copied ? 'Link copied' : 'Share' }}</span>
  </button>
</template>
