<script lang="ts" setup>
import PressSection from './PressSection.vue'
import { LOGO_DONTS, LOGO_DOS } from '@/press/press'

const LOGO_FOLDER = '/images/branding/retrospeedlab24'

const logos = [
  { label: 'Brass on ink', file: 'retrospeedlab24-icon.svg', background: 'bg-bg-default' },
  { label: 'Ink', file: 'retrospeedlab24-icon-ink.svg', background: 'bg-text-primary' },
  { label: 'Ivory', file: 'retrospeedlab24-icon-ivory.svg', background: 'bg-[#321923]' },
]

const guides = [
  { title: 'Do', rules: LOGO_DOS },
  { title: "Don't", rules: LOGO_DONTS },
]
</script>

<template>
  <PressSection
    id="logos"
    intro="The logo in three colourways and the press header. The ZIP adds PNG files, the wordmark and the channel banners."
    title="Logo and header"
  >
    <img
      alt="RetroSpeedLab press header: the AI spirit in a brass lab above a row of arcade screens"
      class="w-full border border-primary/40"
      height="640"
      loading="lazy"
      src="/images/brand-kit/press-kit-header.jpg"
      width="1920"
    />
    <ul class="grid gap-4 sm:grid-cols-3">
      <li v-for="logo in logos" :key="logo.file">
        <a :href="`${LOGO_FOLDER}/${logo.file}`" class="block no-underline" download>
          <span :class="logo.background" class="flex justify-center border border-primary/40 p-6">
            <img
              :alt="`RetroSpeedLab logo, ${logo.label.toLowerCase()}`"
              :src="`${LOGO_FOLDER}/${logo.file}`"
              class="h-24 w-24"
            />
          </span>
          <span class="mt-2 block text-sm font-bold">{{ logo.label }} (SVG)</span>
        </a>
      </li>
    </ul>
    <div class="grid gap-6 md:grid-cols-2">
      <div v-for="guide in guides" :key="guide.title">
        <h3 class="pixel-type text-xs uppercase tracking-wider text-secondary">{{ guide.title }}</h3>
        <ul class="mt-2 list-disc space-y-1.5 pl-5 text-text-secondary">
          <li v-for="rule in guide.rules" :key="rule">{{ rule }}</li>
        </ul>
      </div>
    </div>
  </PressSection>
</template>
