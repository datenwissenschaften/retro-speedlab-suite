<script lang="ts" setup>
import LegalSections from '@/components/LegalSections.vue'
import PageIllustration from '@/components/PageIllustration.vue'

const termsSections = [
  {
    title: '1. Use of this Website',
    text: 'RetroSpeedLab shows how an AI speedruns its own 8-bit games. The website, games and streams are provided free of charge and as is, without warranty of availability or accuracy.',
  },
  {
    title: '2. Content',
    text: 'The content of this website is the intellectual property of Dr. Franke Datenwissenschaften OÜ, as set out in the imprint.',
  },
  {
    title: '3. YouTube',
    text: 'Our YouTube content and features use YouTube API Services and are subject to the YouTube Terms of Service and the Google Privacy Policy.',
    links: [
      { label: 'YouTube Terms of Service', href: 'https://www.youtube.com/t/terms' },
      { label: 'Google Privacy Policy', href: 'https://policies.google.com/privacy' },
    ],
  },
  {
    title: '4. Privacy',
    text: 'How we process data is described in our Privacy Statement.',
  },
]
</script>

<template>
  <div class="space-y-8">
    <section class="panel space-y-8 p-6 md:p-8">
      <div class="legal-hero">
        <div>
          <p class="eyebrow ornament-rule mb-4">House rules</p>
          <h1 class="display-type text-4xl tracking-wide text-text-primary md:text-5xl">Terms of Use</h1>
          <p class="mt-3 text-text-secondary leading-relaxed">
            By using www.retrospeedlab.com you agree to these terms of Dr. Franke Datenwissenschaften OÜ.
          </p>
        </div>
        <PageIllustration
          alt="A brass document vault containing sealed legal papers"
          loading="eager"
          src="/images/pages/page-legal.webp"
        />
      </div>

      <LegalSections :sections="termsSections" />

      <p class="text-sm text-text-secondary/70">Last updated: 19/11/26 · © 2026 Dr. Franke Datenwissenschaften OÜ</p>
    </section>
  </div>
</template>
