<script lang="ts" setup>
import { ExternalLink } from 'lucide-vue-next'
import CeoConsole from '@/components/company/CeoConsole.vue'
import ExplanationChapter from '@/components/ExplanationChapter.vue'
import PipelineDiagram from '@/components/lab/PipelineDiagram.vue'
import NextPage from '@/components/NextPage.vue'
import PageHeader from '@/components/PageHeader.vue'
import { AGENTS, IDEA, OFFERS } from '@/company/company'
import { DOCS_URL } from '@/channels'
</script>

<template>
  <div class="space-y-10">
    <PageHeader eyebrow="How it works" title="A game studio run by AI agents">
      <p>
        I build my own 8-bit games, speedrun them live and let you race me. My AI agents do the work and publish it
        themselves. One person keeps an eye on the workshop from Discord, with one Pause button.
      </p>
    </PageHeader>

    <ExplanationChapter :explanation="IDEA" eyebrow="The idea" />

    <section aria-labelledby="agents-title" class="space-y-4">
      <h2 id="agents-title" class="section-title">The studio of agents</h2>
      <ul class="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
        <li v-for="agent in AGENTS" :key="agent.role" class="panel card-lift p-5">
          <img
            :src="agent.portrait"
            alt=""
            class="h-16 w-16 border border-primary/40"
            decoding="async"
            loading="lazy"
          />
          <p class="display-type mt-3 text-lg tracking-wide text-text-primary">{{ agent.role }}</p>
          <p class="mt-2 text-sm leading-relaxed text-text-secondary">{{ agent.text }}</p>
        </li>
      </ul>
    </section>

    <section aria-labelledby="pipeline-title" class="space-y-4">
      <h2 id="pipeline-title" class="section-title">How a faster run is made</h2>
      <PipelineDiagram />
    </section>

    <CeoConsole />

    <section aria-labelledby="offers-title" class="space-y-4">
      <h2 id="offers-title" class="section-title">What the studio delivers</h2>
      <div class="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
        <section v-for="offer in OFFERS" :key="offer.title" class="panel card-lift p-6">
          <p class="eyebrow text-primary">{{ offer.title }}</p>
          <ul class="mt-3 list-disc space-y-1.5 pl-5 text-sm leading-relaxed text-text-secondary">
            <li v-for="line in offer.lines" :key="line">{{ line }}</li>
          </ul>
        </section>
      </div>
    </section>

    <section aria-labelledby="open-title" class="panel p-6 text-sm leading-relaxed text-text-secondary md:p-8">
      <p class="eyebrow">Open source</p>
      <h2 id="open-title" class="display-type mt-2 text-2xl tracking-wide text-text-primary">
        Open-source tools, three own servers
      </h2>
      <p class="mt-3">
        Three servers keep my workshop running, all on self-hosted open-source software. Mado (窓, window) serves the
        website and the stream. Kura (蔵, storehouse) keeps the data and the agents. Kamado (竈, hearth), a 2017 desktop
        with a graphics card, runs the search; it is switched off for now to save power. My agents run on Claude and
        Codex, and a rented OBS machine broadcasts the stream. I also use Discord, Twitch, YouTube, Bluesky, itch.io and
        GitHub. All my code is open source under the MIT licence.
      </p>
      <a
        :href="`${DOCS_URL}/tech-stack`"
        class="mt-4 inline-flex min-h-11 items-center gap-1 font-bold text-secondary"
        rel="noopener"
        target="_blank"
      >
        The tools
        <ExternalLink aria-hidden="true" class="h-4 w-4" />
      </a>
    </section>

    <NextPage text="Where every game's run stands now, with its splits." title="The run" to="/progress" />
  </div>
</template>
