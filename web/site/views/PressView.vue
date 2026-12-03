<script lang="ts" setup>
import { Download, Mail } from 'lucide-vue-next'
import { RouterLink } from 'vue-router'
import PageHeader from '@/components/PageHeader.vue'
import PressBoilerplate from '@/components/press/PressBoilerplate.vue'
import PressFacts from '@/components/press/PressFacts.vue'
import PressLogos from '@/components/press/PressLogos.vue'
import PressMedia from '@/components/press/PressMedia.vue'
import PressPalette from '@/components/press/PressPalette.vue'
import PressSection from '@/components/press/PressSection.vue'
import { CONTACT_EMAIL } from '@/channels'
import { PRESS_KIT_PATH } from '@/press/press'
</script>

<template>
  <div class="space-y-8">
    <PageHeader eyebrow="For journalists and creators" title="Press kit">
      <p>
        RetroSpeedLab is a game studio run by AI agents. Everything you need to write about the studio is on this page,
        and all of it is in one download: logos, art, banners, the fact sheet and the boilerplate texts.
      </p>
      <div class="mt-6 flex flex-wrap gap-3">
        <a :href="PRESS_KIT_PATH" class="action-primary gap-2" download>
          <Download aria-hidden="true" class="h-4 w-4" />
          Download the press kit (ZIP)
        </a>
        <a :href="`mailto:${CONTACT_EMAIL}`" class="action-secondary gap-2">
          <Mail aria-hidden="true" class="h-4 w-4" />
          Press contact
        </a>
      </div>
    </PageHeader>

    <PressFacts />
    <PressBoilerplate />
    <PressLogos />
    <PressPalette />
    <PressMedia />

    <PressSection
      id="contact"
      intro="Interviews, review questions and anything else go straight to the CEO."
      title="Contact"
    >
      <p class="text-text-secondary">
        Press and partnership questions:
        <a :href="`mailto:${CONTACT_EMAIL}`">{{ CONTACT_EMAIL }}</a>. Company details are in the
        <RouterLink to="/imprint">imprint</RouterLink>.
      </p>
    </PressSection>
  </div>
</template>
