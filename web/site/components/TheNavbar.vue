<script lang="ts" setup>
import { computed, onMounted, ref, watch } from 'vue'
import { isAxiosError } from 'axios'
import { RouterLink, useRoute } from 'vue-router'
import { Gamepad2, Menu, X } from 'lucide-vue-next'
import { useVariant } from '@/engagement/useVariant'
import { vViewOnce } from '@/engagement/viewOnce'
import { GAMES_URL } from '@/channels'
import { track } from '@/tracking/analytics'
import { loadPlayer, player } from '@/players/player'
import { callToAction } from './callToAction'

const route = useRoute()
const mobileMenuOpen = ref(false)

const SITE_LINKS = [
  { to: '/', label: 'Home' },
  { to: '/how-it-works', label: 'How it works' },
  { to: '/progress', label: 'The run' },
  { to: '/blog', label: 'Blog' },
]
const links = computed(() => [...SITE_LINKS, { to: '/me', label: player.value === null ? 'Sign in' : 'Your runs' }])

onMounted(() =>
  loadPlayer().catch((failure) => {
    if (!isAxiosError(failure)) throw failure
  }),
)

const cta = useVariant('cta_copy')
const action = computed(() => callToAction(cta.variant.value))

const acted = (source: string) => {
  track(action.value.event, { source })
  cta.goal('click')
}

const isActive = (path: string) => (path === '/' ? route.path === '/' : route.path.startsWith(path))

const linkClass = (path: string) => (isActive(path) ? 'text-primary' : 'text-text-secondary hover:text-text-primary')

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
            :aria-current="isActive(link.to) ? 'page' : undefined"
            :class="linkClass(link.to)"
            :to="link.to"
            class="menu-item pixel-type inline-flex min-h-11 items-center whitespace-nowrap px-2 text-xs uppercase tracking-wide no-underline"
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
            :href="cta.link(action.href)"
            v-view-once="cta.view"
            class="action-primary ml-2 gap-2 whitespace-nowrap"
            rel="noopener noreferrer"
            target="_blank"
            @click="acted('desktop-nav')"
          >
            <component :is="action.icon" aria-hidden="true" class="h-4 w-4" />
            {{ action.label }}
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
              :aria-current="isActive(link.to) ? 'page' : undefined"
              :class="linkClass(link.to)"
              :to="link.to"
              class="menu-item pixel-type flex min-h-11 items-center px-4 py-3 text-xs uppercase tracking-wider no-underline"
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
              :href="cta.link(action.href)"
              v-view-once="cta.view"
              class="action-primary flex w-full gap-2"
              rel="noopener noreferrer"
              target="_blank"
              @click="acted('mobile-nav')"
            >
              <component :is="action.icon" aria-hidden="true" class="h-4 w-4" />
              {{ action.label }}
            </a>
          </div>
        </div>
      </div>
    </div>
  </nav>
</template>
