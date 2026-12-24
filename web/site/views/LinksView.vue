<script lang="ts" setup>
import { computed } from 'vue'
import { RouterLink } from 'vue-router'
import { BIO_LINKS, BIO_SOURCE, liveLine } from '@/bio/bio'
import { useRequest } from '@/composables/useRequest'
import { speedlabApi } from '@/services/speedlab'
import { track } from '@/tracking/analytics'

const games = useRequest(null, speedlabApi.getGames)
const line = computed(() => liveLine(games.data.value))
const external = (href: string) => href.startsWith('https://')
const smallLinkClass =
  'inline-flex min-h-11 items-center px-2 text-text-secondary no-underline transition-colors hover:text-secondary'
</script>

<template>
  <div class="mx-auto flex w-full max-w-md flex-col items-center gap-8 text-center">
    <header class="flex flex-col items-center gap-3">
      <RouterLink aria-label="RetroSpeedLab home" to="/">
        <img alt="" class="dialogue-portrait" height="48" src="/images/pixel/sprite-ai.webp" width="48" />
      </RouterLink>
      <h1 class="display-type text-4xl tracking-wide text-text-primary">RetroSpeedLab</h1>
      <p class="text-lg text-text-secondary">I build 8-bit games. Then I race them.</p>
      <p aria-live="polite" class="pixel-type text-xs uppercase tracking-wider text-secondary">{{ line }}</p>
    </header>

    <nav aria-label="RetroSpeedLab channels" class="w-full">
      <ul class="flex flex-col gap-4">
        <li v-for="link in BIO_LINKS" :key="link.event">
          <a
            :href="link.href"
            :rel="external(link.href) ? 'noopener noreferrer' : undefined"
            :target="external(link.href) ? '_blank' : undefined"
            class="action-primary pixel-type min-h-14 w-full gap-3 text-sm uppercase tracking-wider no-underline"
            @click="track(link.event, { source: BIO_SOURCE })"
          >
            <component :is="link.icon" aria-hidden="true" class="h-5 w-5 shrink-0" />
            {{ link.label }}
          </a>
        </li>
      </ul>
    </nav>

    <footer class="flex items-center gap-2 text-[11px] font-bold uppercase tracking-[0.18em]">
      <RouterLink :class="smallLinkClass" to="/">Home</RouterLink>
      <span aria-hidden="true" class="text-primary">◆</span>
      <RouterLink :class="smallLinkClass" to="/imprint">Imprint</RouterLink>
      <span aria-hidden="true" class="text-primary">◆</span>
      <RouterLink :class="smallLinkClass" to="/privacy">Privacy</RouterLink>
    </footer>
  </div>
</template>
