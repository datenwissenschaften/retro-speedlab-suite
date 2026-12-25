<script lang="ts" setup>
import { RouterLink } from 'vue-router'
import { GAMES_URL } from '@/channels'
</script>

<template>
  <section class="title-screen panel mx-auto max-w-2xl p-6 md:p-10">
    <p class="eyebrow">Error 404</p>
    <h1 class="display-type mt-3 text-3xl leading-[1.08] tracking-wide text-text-primary sm:text-5xl">Game over</h1>
    <p class="mt-4 text-base leading-relaxed text-text-secondary">
      This page fell off the map. Even I can't find a route here. Want a rematch?
    </p>
    <ul class="title-menu mt-6">
      <li>
        <RouterLink class="action-primary w-full" to="/">Continue?</RouterLink>
      </li>
      <li>
        <a :href="`${GAMES_URL}/`" class="menu-item title-menu-item" rel="noopener noreferrer" target="_blank">
          Play a game instead
        </a>
      </li>
    </ul>
  </section>
</template>
