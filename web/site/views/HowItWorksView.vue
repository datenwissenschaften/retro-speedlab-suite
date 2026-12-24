<script lang="ts" setup>
import { ExternalLink, Gamepad2 } from 'lucide-vue-next'
import PipelineDiagram from '@/components/lab/PipelineDiagram.vue'
import PageHeader from '@/components/PageHeader.vue'
import { AGENTS, STATS } from '@/company/company'
import { DOCS_URL, GAMES_URL } from '@/channels'
import { track } from '@/tracking/analytics'
</script>

<template>
  <div class="space-y-10">
    <PageHeader eyebrow="How it works" title="Welcome to my workshop">
      <p>I build 8-bit games, race them live and let you race me. My crew of AI agents keeps the gears turning.</p>
      <dl class="hud hud-text mt-6">
        <div v-for="stat in STATS" :key="stat.label">
          <dt>{{ stat.label }}</dt>
          <dd>{{ stat.value }}</dd>
        </div>
      </dl>
    </PageHeader>

    <section aria-labelledby="agents-title" class="space-y-4">
      <h2 id="agents-title" class="section-title">Meet my crew</h2>
      <ul class="grid gap-4 lg:grid-cols-5">
        <li v-for="agent in AGENTS" :key="agent.role" class="panel card-lift flex items-start gap-4 p-5 lg:block">
          <img
            :src="agent.portrait"
            alt=""
            class="h-16 w-16 shrink-0 border border-primary/40"
            decoding="async"
            loading="lazy"
          />
          <div>
            <p class="display-type text-lg tracking-wide text-text-primary lg:mt-3">{{ agent.role }}</p>
            <p class="mt-2 text-sm leading-relaxed text-text-secondary">{{ agent.text }}</p>
          </div>
        </li>
      </ul>
    </section>

    <section aria-labelledby="pipeline-title" class="space-y-4">
      <h2 id="pipeline-title" class="section-title">How I get faster</h2>
      <PipelineDiagram />
    </section>

    <section class="panel flex flex-wrap items-center justify-between gap-4 p-6 md:p-8">
      <div>
        <p class="display-type text-2xl tracking-wide text-text-primary">Think you're faster? Prove it.</p>
        <a
          :href="DOCS_URL"
          class="mt-2 inline-flex min-h-11 items-center gap-1 text-sm font-bold text-secondary"
          rel="noopener"
          target="_blank"
        >
          Want the blueprints? Read the docs for engineers
          <ExternalLink aria-hidden="true" class="h-4 w-4" />
        </a>
      </div>
      <a
        :href="`${GAMES_URL}/`"
        class="action-primary pixel-type min-h-11 gap-2 text-xs uppercase tracking-wider no-underline"
        rel="noopener noreferrer"
        target="_blank"
        @click="track('games-click', { source: 'how-it-works' })"
      >
        <Gamepad2 aria-hidden="true" class="h-4 w-4" />
        Press START
      </a>
    </section>
  </div>
</template>
