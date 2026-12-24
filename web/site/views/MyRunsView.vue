<script lang="ts" setup>
import { ref } from 'vue'
import { RouterLink } from 'vue-router'
import { isAxiosError } from 'axios'
import BasePageState from '@/components/BasePageState.vue'
import PageHeader from '@/components/PageHeader.vue'
import { useRequest } from '@/composables/useRequest'
import { choose, deleteData, loadPlayer, player, shareUrl, signInUrl, signOut } from '@/players/player'
import type { PlayerChoices } from '@/players/types'
import { stopwatch } from '@shared/runtime'
import { GAMES_URL } from '@/channels'

const { loading, error } = useRequest(null, loadPlayer)
const signIn = signInUrl(`${window.location.origin}/me`)
const status = ref('')
const confirming = ref(false)

const attempt = async (action: () => Promise<unknown>) => {
  try {
    await action()
    status.value = ''
  } catch (failure) {
    if (!isAxiosError(failure)) throw failure
    status.value = 'The lab could not be reached. Please try again later.'
  }
}

const toggle = (choice: keyof PlayerChoices, event: Event) => {
  if (player.value === null) return
  const choices = { show_name: player.value.show_name, analytics: player.value.analytics }
  attempt(() => choose({ ...choices, [choice]: (event.target as HTMLInputElement).checked }))
}
</script>

<template>
  <div class="space-y-8">
    <PageHeader eyebrow="Humans vs the AI" title="My runs" />
    <BasePageState v-if="loading" message="Loading your runs..." />
    <BasePageState v-else-if="error" :message="error" />
    <section v-else-if="player === null" class="panel max-w-3xl space-y-4 p-6">
      <p class="text-text-secondary leading-relaxed">
        Sign in and I'll keep score: your best time and place against mine on every board. Discord shares only your user
        id, display name and avatar, never your email.
        <RouterLink class="text-primary no-underline" to="/privacy">Privacy</RouterLink>
      </p>
      <a :href="signIn" class="action-primary">Sign in with Discord</a>
    </section>
    <template v-else>
      <section class="panel flex flex-wrap items-center gap-4 p-6">
        <img v-if="player.avatar_url" :src="player.avatar_url" alt="" class="h-16 w-16" />
        <div class="flex-grow">
          <p class="display-type text-2xl text-text-primary">{{ player.name }}</p>
          <p class="text-text-secondary">The boards show you as {{ player.board_name }}.</p>
        </div>
        <button class="action-secondary" type="button" @click="attempt(signOut)">Sign out</button>
      </section>
      <section class="panel space-y-3 p-6" aria-labelledby="choices">
        <h2 id="choices" class="display-type text-xl text-text-primary">Your choices</h2>
        <label class="flex items-center gap-3">
          <input :checked="player.show_name" type="checkbox" @change="toggle('show_name', $event)" />
          Show my Discord name on the boards instead of Anonymous
        </label>
        <label class="flex items-center gap-3">
          <input :checked="player.analytics" type="checkbox" @change="toggle('analytics', $event)" />
          Count my visits in analytics under a keyed hash of my Discord id
        </label>
      </section>
      <section class="panel space-y-3 p-6" aria-labelledby="bests">
        <h2 id="bests" class="display-type text-xl text-text-primary">Personal bests</h2>
        <template v-if="player.bests.length === 0">
          <p class="text-text-secondary">No saved run yet. Win a game and save it to unlock your first one.</p>
          <a :href="`${GAMES_URL}/`" class="action-primary pixel-type text-xs uppercase tracking-wider">Press START</a>
        </template>
        <p v-else class="pixel-type text-xs uppercase text-secondary">
          Unlocked: personal bests × {{ player.bests.length }}
        </p>
        <ul v-if="player.bests.length" class="space-y-2">
          <li v-for="best in player.bests" :key="best.game" class="flex flex-wrap gap-x-4">
            <a :href="`${GAMES_URL}/${best.game}/`" class="text-primary no-underline">{{ best.title }}</a>
            <span>{{ stopwatch(best.seconds) }}</span>
            <span class="text-text-secondary">#{{ best.place }} on the board · v{{ best.version }}</span>
            <a :href="shareUrl(best.game, best.run)" class="text-secondary no-underline">Share</a>
          </li>
        </ul>
        <RouterLink class="text-primary no-underline" to="/boards">Race this season →</RouterLink>
      </section>
      <section class="panel space-y-3 p-6" aria-labelledby="delete">
        <h2 id="delete" class="display-type text-xl text-text-primary">Delete my data</h2>
        <p class="text-text-secondary">This removes your player at once. Your runs stay on the boards as Anonymous.</p>
        <button v-if="!confirming" class="action-secondary" type="button" @click="confirming = true">
          Delete my data
        </button>
        <button v-else class="action-primary" type="button" @click="attempt(deleteData)">
          Yes, delete my data now
        </button>
      </section>
    </template>
    <p v-if="status" class="text-text-secondary" role="status">{{ status }}</p>
  </div>
</template>
