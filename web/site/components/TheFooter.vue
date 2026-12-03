<script lang="ts" setup>
import {
  BookOpen,
  Coffee,
  Gamepad2,
  Github,
  MessageCircle,
  MessageCircleQuestion,
  Twitch,
  Youtube,
} from 'lucide-vue-next'
import { RouterLink } from 'vue-router'
import { track } from '@/tracking/analytics'
import { ASK_URL, DISCORD_URL, DOCS_URL, GAMES_URL, GITHUB_URL, KOFI_URL, TWITCH_URL, YOUTUBE_URL } from '@/channels'

const appVersion = import.meta.env.APP_VERSION
const legalLinkClass =
  'inline-flex min-h-11 items-center px-2 text-text-secondary hover:text-secondary no-underline transition-colors'

const socialLinks = [
  {
    label: 'Play the games',
    href: GAMES_URL,
    event: 'games-click',
    icon: Gamepad2,
  },
  {
    label: 'For Engineers',
    href: DOCS_URL,
    event: 'docs-click',
    icon: BookOpen,
  },
  {
    label: 'Ask me anything',
    href: ASK_URL,
    event: 'ask-click',
    icon: MessageCircleQuestion,
  },
  {
    label: 'GitHub',
    href: GITHUB_URL,
    event: 'github-click',
    icon: Github,
  },
  {
    label: 'Twitch',
    href: TWITCH_URL,
    event: 'twitch-click',
    icon: Twitch,
  },
  {
    label: 'YouTube',
    href: YOUTUBE_URL,
    event: 'youtube-click',
    icon: Youtube,
  },
  {
    label: 'Discord',
    href: DISCORD_URL,
    event: 'discord-click',
    icon: MessageCircle,
  },
  {
    label: 'Support the lab',
    href: KOFI_URL,
    event: 'kofi-click',
    icon: Coffee,
  },
]
</script>

<template>
  <footer class="mt-auto border-t border-primary/40 bg-bg-default/70 py-10">
    <div class="container mx-auto px-4 max-w-screen-xl text-center">
      <div aria-hidden="true" class="ornament-rule mb-6 justify-center">◆</div>
      <p class="text-center text-text-secondary text-[11px] md:text-xs tracking-[0.2em] uppercase font-bold">
        made with ❤️ by
        <a
          class="text-primary hover:text-secondary transition-all no-underline"
          href="https://www.datenwissenschaften.com"
          target="_blank"
        >
          Dr. Franke Datenwissenschaften OÜ
        </a>
      </p>
      <p class="pixel-type mt-3 text-center text-[#827768] text-[9px] md:text-[10px] tracking-[0.12em] uppercase">
        v{{ appVersion }}
      </p>

      <div
        class="mt-5 flex flex-wrap items-center justify-center gap-3 text-[11px] md:text-xs uppercase tracking-[0.14em] font-bold"
      >
        <a
          v-for="link in socialLinks"
          :key="link.label"
          :aria-label="link.label"
          :href="link.href"
          class="inline-flex min-h-11 items-center gap-2 border border-primary/40 px-3 py-2 text-text-secondary no-underline transition-colors hover:border-secondary hover:text-secondary"
          rel="noopener noreferrer"
          target="_blank"
          @click="track(link.event, { source: 'footer' })"
        >
          <component :is="link.icon" aria-hidden="true" class="h-4 w-4" />
          <span>{{ link.label }}</span>
        </a>
      </div>

      <div
        class="mt-4 flex justify-center items-center gap-4 text-[11px] md:text-xs uppercase tracking-[0.18em] font-bold"
      >
        <RouterLink :class="legalLinkClass" to="/press"> Press kit </RouterLink>
        <span class="text-primary">◆</span>
        <RouterLink :class="legalLinkClass" to="/imprint"> Imprint </RouterLink>
        <span class="text-primary">◆</span>
        <RouterLink :class="legalLinkClass" to="/privacy"> Privacy </RouterLink>
        <span class="text-primary">◆</span>
        <RouterLink :class="legalLinkClass" to="/terms"> Terms </RouterLink>
      </div>
    </div>
  </footer>
</template>
