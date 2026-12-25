<script lang="ts" setup>
import { ref } from 'vue'
import { useRequest } from '@/composables/useRequest'
import { seasonLabel } from '@/highscores/seasons'
import { pickTheme } from '@/players/player'
import { speedlabApi } from '@/services/speedlab'

const props = defineProps<{ season: string }>()
const emit = defineEmits<{ picked: [season: string, theme: string] }>()
const { data: themes } = useRequest(null, speedlabApi.getThemes)
const theme = ref<string | null>(null)
const failed = ref(false)

const pick = async (chosen: string) => {
  const season = props.season
  failed.value = false
  try {
    await pickTheme(season, chosen)
    emit('picked', season, chosen)
  } catch (error) {
    console.error(error)
    failed.value = true
  }
}
</script>

<template>
  <form v-if="themes" class="flex flex-wrap items-center gap-3" @submit.prevent="theme !== null && pick(theme)">
    <label class="text-sm text-text-primary" for="bonus-theme">
      🏆 Champion of {{ seasonLabel(season) }}, pick my next bonus level's theme:
    </label>
    <select
      id="bonus-theme"
      v-model="theme"
      class="min-h-11 border border-primary/40 bg-transparent px-3 font-mono text-sm text-text-primary"
    >
      <option v-for="offered in themes" :key="offered" :value="offered">{{ offered }}</option>
    </select>
    <button :disabled="theme === null" class="action-primary" type="submit">Lock it in</button>
    <p v-if="failed" class="w-full text-sm text-text-secondary">The pick did not go through. Please try again.</p>
  </form>
</template>
