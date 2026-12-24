<script lang="ts" setup>
import PressSection from './PressSection.vue'

const LOGO_FOLDER = '/images/branding/retrospeedlab24'

const logos = [
  { label: 'Brass on ink', file: 'retrospeedlab24-icon.svg', background: 'bg-bg-default' },
  { label: 'Ink', file: 'retrospeedlab24-icon-ink.svg', background: 'bg-text-primary' },
  { label: 'Ivory', file: 'retrospeedlab24-icon-ivory.svg', background: 'bg-[#321923]' },
]
</script>

<template>
  <PressSection
    id="logos"
    intro="Three colourways and the press header. The ZIP adds PNGs, the wordmark, banners and the logo rules."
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
  </PressSection>
</template>
