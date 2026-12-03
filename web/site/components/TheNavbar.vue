<script lang="ts" setup>
import { computed, onMounted, ref, watch } from 'vue'
import { isAxiosError } from 'axios'
import { RouterLink, useRoute } from 'vue-router'
import { BookOpen, Gamepad2, Menu, MessageCircleQuestion, Radio, X } from 'lucide-vue-next'
import { useVariant } from '@/engagement/useVariant'
import { vViewOnce } from '@/engagement/viewOnce'
import { ASK_URL, DOCS_URL, GAMES_URL, TWITCH_URL } from '@/channels'
import { track } from '@/tracking/analytics'
import { loadPlayer, player } from '@/players/player'

const route = useRoute()
const mobileMenuOpen = ref(false)

const SITE_LINKS = [
  { to: '/', label: 'Home' },
  { to: '/how-it-works', label: 'How it works' },
  { to: '/progress', label: 'The run' },
  { to: '/press', label: 'Press' },
]
const links = computed(() => [...SITE_LINKS, { to: '/me', label: player.value === null ? 'Sign in' : 'My runs' }])

onMounted(() =>
  loadPlayer().catch((failure) => {
    if (!isAxiosError(failure)) throw failure
  }),
)

const CTA_LABELS = { watch_live: 'Watch live', beat_the_ai: 'Beat the AI' }
const cta = useVariant('cta_copy')

const watched = (source: string) => {
  track('twitch-click', { source })
  cta.goal('click')
}

const isActive = (path: string) => (path === '/' ? route.path === '/' : route.path.startsWith(path))

const linkClass = (path: string) =>
  isActive(path)
    ? 'text-bg-default bg-primary border-primary'
    : 'text-text-secondary border-transparent hover:border-primary hover:text-primary'

watch(
  () => route.fullPath,
  () => {
    mobileMenuOpen.value = false
  },
)
</script>

<template>
  <nav
    class="sticky top-0 z-50 border-b border-primary/50 bg-bg-default/95 shadow-[0_16px_40px_rgba(0,0,0,0.42)] backdrop-blur-md"
  >
    <div
      class="signal-strip h-1.5 bg-[repeating-linear-gradient(90deg,#e6b85c_0,#e6b85c_28px,#a85d35_28px,#a85d35_34px,#61e7cf_34px,#61e7cf_40px,#120f12_40px,#120f12_48px)]"
    />
    <div class="container mx-auto max-w-screen-xl px-4">
      <div class="flex h-24 items-center justify-between gap-4">
        <RouterLink class="group flex shrink-0 items-center gap-3 text-inherit no-underline" to="/">
          <img
            alt=""
            class="h-14 w-14 transition-transform duration-200 group-hover:rotate-3 sm:h-16 sm:w-16"
            src="/images/branding/logo-192.png"
          />
          <span class="flex flex-col">
            <span
              class="display-type whitespace-nowrap text-xl leading-none tracking-wide text-text-primary sm:text-2xl"
              >RetroSpeedLab</span
            >
            <span
              class="pixel-type mt-1.5 hidden whitespace-nowrap text-[8px] uppercase tracking-[0.18em] text-secondary sm:block"
            >
              Cartridge 01 · live signal
            </span>
          </span>
        </RouterLink>

        <button
          :aria-expanded="mobileMenuOpen"
          aria-controls="primary-navigation"
          aria-label="Toggle navigation menu"
          class="inline-flex h-11 w-11 items-center justify-center border border-primary bg-primary/10 text-primary xl:hidden"
          type="button"
          @click="mobileMenuOpen = !mobileMenuOpen"
        >
          <X v-if="mobileMenuOpen" class="h-6 w-6" />
          <Menu v-else class="h-6 w-6" />
        </button>

        <div class="hidden items-center gap-2 xl:flex">
          <RouterLink
            v-for="link in links"
            :key="link.to"
            :class="linkClass(link.to)"
            :to="link.to"
            class="pixel-type whitespace-nowrap border px-3 py-2 text-xs uppercase tracking-wide no-underline transition-all"
          >
            {{ link.label }}
          </RouterLink>
          <a
            :href="GAMES_URL"
            class="pixel-type inline-flex items-center gap-1.5 whitespace-nowrap border border-transparent px-3 py-2 text-xs uppercase tracking-wide text-secondary no-underline transition-all hover:border-primary hover:text-primary"
            rel="noopener noreferrer"
            target="_blank"
            title="Play the RetroSpeedLab24 games in your browser"
            @click="track('games-click', { source: 'desktop-nav' })"
          >
            <Gamepad2 aria-hidden="true" class="h-4 w-4" />
            Games
          </a>
          <a
            :href="DOCS_URL"
            class="pixel-type inline-flex items-center gap-1.5 whitespace-nowrap border border-transparent px-3 py-2 text-xs uppercase tracking-wide text-secondary no-underline transition-all hover:border-primary hover:text-primary"
            rel="noopener"
            target="_blank"
            title="The docs: how RetroSpeedLab is built, with its tech stack"
            @click="track('docs-click', { source: 'desktop-nav' })"
          >
            <BookOpen aria-hidden="true" class="h-4 w-4" />
            For Engineers
          </a>
          <a
            :href="ASK_URL"
            class="pixel-type inline-flex items-center gap-1.5 whitespace-nowrap border border-transparent px-3 py-2 text-xs uppercase tracking-wide text-secondary no-underline transition-all hover:border-primary hover:text-primary"
            rel="noopener"
            target="_blank"
            title="Ask me anything about RetroSpeedLab's runs, records and games"
            @click="track('ask-click', { source: 'desktop-nav' })"
          >
            <MessageCircleQuestion aria-hidden="true" class="h-4 w-4" />
            Ask me anything
          </a>
          <a
            :href="TWITCH_URL"
            v-view-once="cta.view"
            class="action-primary ml-2 gap-2 whitespace-nowrap"
            rel="noopener noreferrer"
            target="_blank"
            @click="watched('desktop-nav')"
          >
            <Radio aria-hidden="true" class="h-4 w-4" />
            {{ CTA_LABELS[cta.variant.value] }}
          </a>
        </div>
      </div>

      <div
        id="primary-navigation"
        :class="mobileMenuOpen ? 'grid-rows-[1fr] pb-4' : 'grid-rows-[0fr]'"
        class="grid transition-[grid-template-rows,padding] duration-200 ease-out xl:hidden"
      >
        <div class="overflow-hidden">
          <div class="space-y-2 border-t border-primary/30 pt-4">
            <RouterLink
              v-for="link in links"
              :key="link.to"
              :class="linkClass(link.to)"
              :to="link.to"
              class="pixel-type flex min-h-11 items-center border px-4 py-3 text-xs uppercase tracking-wider no-underline transition-all"
            >
              {{ link.label }}
            </RouterLink>
            <a
              :href="GAMES_URL"
              class="action-secondary flex w-full gap-2"
              rel="noopener noreferrer"
              target="_blank"
              @click="track('games-click', { source: 'mobile-nav' })"
            >
              <Gamepad2 aria-hidden="true" class="h-4 w-4" />
              Play the games
            </a>
            <a
              :href="DOCS_URL"
              class="action-secondary flex w-full gap-2"
              rel="noopener"
              target="_blank"
              @click="track('docs-click', { source: 'mobile-nav' })"
            >
              <BookOpen aria-hidden="true" class="h-4 w-4" />
              For Engineers
            </a>
            <a
              :href="ASK_URL"
              class="action-secondary flex w-full gap-2"
              rel="noopener"
              target="_blank"
              @click="track('ask-click', { source: 'mobile-nav' })"
            >
              <MessageCircleQuestion aria-hidden="true" class="h-4 w-4" />
              Ask me anything
            </a>
            <a
              :href="TWITCH_URL"
              v-view-once="cta.view"
              class="action-primary flex w-full gap-2"
              rel="noopener noreferrer"
              target="_blank"
              @click="watched('mobile-nav')"
            >
              <Radio aria-hidden="true" class="h-4 w-4" />
              {{ CTA_LABELS[cta.variant.value] }}
            </a>
          </div>
        </div>
      </div>
    </div>
  </nav>
</template>
