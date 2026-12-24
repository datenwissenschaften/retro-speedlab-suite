<script lang="ts" setup>
import { RouterView, useRoute } from 'vue-router'
import HudBar from './components/HudBar.vue'
import TheNavbar from './components/TheNavbar.vue'
import TheFooter from './components/TheFooter.vue'
import LivePlayer from './components/LivePlayer.vue'

const route = useRoute()
</script>

<template>
  <div class="min-h-screen flex flex-col text-text-primary">
    <template v-if="!route.meta.bare">
      <TheNavbar />
      <HudBar />
    </template>
    <main class="container mx-auto max-w-screen-xl flex-grow px-4 py-10 md:py-14">
      <RouterView v-slot="{ Component }">
        <Transition mode="out-in" name="wipe">
          <component :is="Component" />
        </Transition>
      </RouterView>
    </main>
    <template v-if="!route.meta.bare">
      <TheFooter />
      <LivePlayer />
    </template>
  </div>
</template>
