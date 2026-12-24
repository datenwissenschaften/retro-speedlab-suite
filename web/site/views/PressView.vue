<script lang="ts" setup>
import { Download, Mail } from 'lucide-vue-next'
import PageHeader from '@/components/PageHeader.vue'
import PressBoilerplate from '@/components/press/PressBoilerplate.vue'
import PressFacts from '@/components/press/PressFacts.vue'
import PressLogos from '@/components/press/PressLogos.vue'
import PressMedia from '@/components/press/PressMedia.vue'
import { CONTACT_EMAIL } from '@/channels'
import { PRESS_KIT_PATH } from '@/press/press'
</script>

<template>
  <div class="space-y-8">
    <PageHeader eyebrow="For journalists and creators" title="Press kit">
      <p>Writing about me? Everything you need is here, and all of it in one download.</p>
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
    <PressMedia />
  </div>
</template>
