<script lang="ts" setup>
import { RouterLink } from 'vue-router'
import PageHeader from '@/components/PageHeader.vue'
import { CAST, roomLine } from '@/cast/cast'
import { gamePath, playUrl } from '@/games/games'
import { track } from '@/tracking/analytics'
</script>

<template>
  <div class="space-y-8">
    <PageHeader eyebrow="The cast" title="24 heroes, 24 rooms">
      <p>
        My lab is an old steam works by the harbour. Each of its 24 rooms is home to one hero, and each hero has a game.
      </p>
    </PageHeader>
    <ul class="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
      <li v-for="hero in CAST" :id="hero.slug" :key="hero.slug" class="panel flex flex-col gap-3 p-6">
        <p class="pixel-type text-xs uppercase tracking-wider text-secondary">{{ roomLine(hero) }}</p>
        <h2 class="display-type text-2xl text-text-primary">{{ hero.title }}</h2>
        <p class="text-text-secondary">{{ hero.story }}</p>
        <p class="text-text-primary">{{ hero.hook }}</p>
        <div class="mt-auto flex flex-wrap gap-3">
          <a
            :href="playUrl(hero.slug)"
            class="action-primary"
            @click="track('play-click', { game: hero.slug, source: 'cast' })"
          >
            Play free
          </a>
          <RouterLink :to="gamePath(hero.slug)" class="action-secondary">My run</RouterLink>
        </div>
      </li>
    </ul>
  </div>
</template>
